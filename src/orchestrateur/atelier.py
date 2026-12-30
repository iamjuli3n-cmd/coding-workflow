"""L'atelier : un dépôt Git local où chaque ticket a son dossier.

La branche `valide` ne reçoit que les tickets validés et sert de base aux suivants.
L'atelier lance aussi les vrais contrôles. Le projet d'origine n'est jamais modifié.
"""

import os
import shlex
import shutil
import signal
import subprocess
import sys
from contextlib import suppress
from pathlib import Path
from typing import Any

from orchestrateur.lecture import ecrire_ticket
from orchestrateur.modele import Essai, Refus, Resultat, Ticket, Verdict
from orchestrateur.projet import Projet

TICKET = "TICKET.md"
SIGNALEMENT = "SIGNALEMENT.md"
DIFF = "CHANGEMENTS.diff"
REGLAGES = "opencode.jsonc"
POUR_CLAUDE = "POUR_CLAUDE.md"
_FICHIERS = (TICKET, SIGNALEMENT, DIFF, REGLAGES, POUR_CLAUDE)  # jamais dans le code du projet
_IGNORES = shutil.ignore_patterns(".git", "target", ".venv", "node_modules", "__pycache__")
_LIGNES_MAX = 60
_DELAI_CONTROLE = 300  # secondes
_TROP_LONG = 124

# Ctrl+C demande une pause à l'orchestrateur : il ne doit pas tuer l'étape en cours.
# Et aucune étape ne doit ouvrir de fenêtre noire sous Windows.
A_PART: dict[str, Any] = {"start_new_session": True}
if sys.platform == "win32":
    A_PART = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW}


class Atelier:
    def __init__(self, dossier: Path, projet: Projet) -> None:
        self._projet = projet
        self._racine = dossier.resolve()
        self._valide = self._racine / "valide"

    @property
    def valide(self) -> Path:
        return self._valide

    def commits_valides(self) -> list[tuple[str, str]]:
        """Identifiant et sujet, du plus ancien au plus récent."""
        if not (self._racine / "pret").exists():
            return []
        lignes = self._git(self._valide, "log", "--reverse", "--format=%H %s", "valide")
        return [(x[:40], x[41:]) for x in lignes.splitlines()]

    def ranger(self, ticket: Ticket) -> None:
        """Supprime le dossier de travail d'un ticket dont le code est déjà livré."""
        if self.dossier(ticket).exists():
            chemin = str(self.dossier(ticket))
            self._git(self._valide, "worktree", "remove", "--force", chemin)
            self._git(self._valide, "branch", "-q", "-D", f"ticket-{ticket.numero}")
            self._temoin(ticket).unlink(missing_ok=True)

    def dossier(self, ticket: Ticket) -> Path:
        return self._racine / f"ticket-{ticket.numero}"

    def preparer(self, ticket: Ticket, de_zero: bool) -> Path:
        """Le dossier où l'agent code. `de_zero` : il repart du code validé."""
        self._creer_depot()
        dossier, branche = self.dossier(ticket), f"ticket-{ticket.numero}"
        if de_zero and dossier.exists():
            self._git(self._valide, "worktree", "remove", "--force", str(dossier))
        if not dossier.exists():
            self._git(self._valide, "worktree", "prune")
            self._git(self._valide, "worktree", "add", "-q", "-B", branche, str(dossier), "valide")
        self._poser_tests(ticket)
        (dossier / TICKET).write_text(ecrire_ticket(ticket), encoding="utf-8", newline="\n")
        return dossier

    def ecrire_changements(self, ticket: Ticket) -> None:
        dossier = self.dossier(ticket)
        self._git(dossier, "add", "-A")
        # Les tests posés par l'atelier ne sont pas un changement de l'agent.
        sauf_tests = f":(exclude){self._chemin_tests(ticket)}"
        changements = self._git(dossier, "diff", "--cached", "valide", "--", ".", sauf_tests)
        (dossier / DIFF).write_text(changements, encoding="utf-8", newline="\n")

    def prendre_signalements(self, ticket: Ticket) -> tuple[str, ...]:
        fichier = self.dossier(ticket) / SIGNALEMENT
        if not fichier.exists():
            return ()
        texte = fichier.read_text(encoding="utf-8", errors="replace").strip()
        fichier.unlink()
        return (texte,) if texte else ()

    def verifier(self, ticket: Ticket, tentative: int) -> Resultat:
        dossier = self.dossier(ticket)
        if not dossier.exists():
            raise Refus(f"Dossier du ticket {ticket.numero} introuvable : {dossier}")
        self._enregistrer(dossier, f"Ticket {ticket.numero}, tentative {tentative}")
        if conflits := self._reprendre_valide(dossier):
            return _echec(
                "Conflit avec le code d'un ticket validé entre-temps. Garde les deux "
                f"changements et retire les marqueurs <<<<<<< dans : {', '.join(conflits)}"
            )
        if touches := self._retablir_proteges(ticket):
            return _echec(f"Fichiers interdits modifiés, et rétablis : {', '.join(touches)}")
        if erreur := self._controler(dossier):
            return _echec(erreur)
        self._enregistrer(dossier, f"Ticket {ticket.numero}, tentative {tentative}, contrôlé")
        return Resultat(Verdict.OK)

    def _controler(self, dossier: Path) -> str:
        """La première erreur trouvée, vide si tout passe."""
        for commande in self._projet.controles:
            code, sortie = _lancer(commande, dossier)
            if code:
                return f"{commande}\n{sortie}"
        return ""

    def essayer(self, ticket: Ticket, tentative: int, test: str) -> Essai:
        """Lance le test proposé par le relecteur, sans le laisser dans le code."""
        if not self._projet.test_relecteur:
            return Essai(False)
        fichier = self.dossier(ticket) / self._projet.test_relecteur
        fichier.parent.mkdir(parents=True, exist_ok=True)
        fichier.write_text(test, encoding="utf-8", newline="\n")
        try:
            code, sortie = _lancer(self._projet.commande_test_relecteur, self.dossier(ticket))
        finally:
            fichier.unlink(missing_ok=True)
        return Essai(code == 1, sortie)

    def integrer(self, ticket: Ticket, tests: tuple[str, ...]) -> tuple[str, ...]:
        """Ajoute le ticket au code validé, en un seul commit."""
        dossier = self.dossier(ticket)
        base = f"{self._projet.destination_tests}/test_relecteur_ticket_{ticket.numero}"
        sauf_gardes = f":(exclude){base}*"  # restes d'un arrêt pendant cette fonction
        if self._git(dossier, "status", "--porcelain", "--", ".", sauf_gardes):
            raise Refus(f"Ticket {ticket.numero} : le code a changé depuis les contrôles")
        faits = tuple(self._garder(dossier, base, n, x) for n, x in enumerate(tests, 1))
        self._enregistrer(dossier, f"Ticket {ticket.numero}, tests du relecteur")
        self._git(self._valide, "reset", "-q", "--hard")  # restes d'un arrêt brutal
        self._git(self._valide, "merge", "-q", "--squash", f"ticket-{ticket.numero}")
        if self._git(self._valide, "status", "--porcelain"):
            message = f"Ticket {ticket.numero} : {ticket.titre}"
            self._git(self._valide, "commit", "-q", "-m", message)
        return faits

    def _garder(self, dossier: Path, base: str, rang: int, test: str) -> str:
        """Ajoute au projet un test du relecteur qui a révélé un vrai bug."""
        nom = f"{base}_{rang}{Path(self._projet.test_relecteur).suffix}"
        fichier = dossier / nom
        fichier.write_text(test, encoding="utf-8", newline="\n")
        for commande in self._projet.commandes_agent:  # mise en forme
            _lancer(commande, dossier)
        if erreur := self._controler(dossier):
            fichier.unlink()
            return f"Test du relecteur non gardé, il ne passe pas les contrôles\n{erreur}"
        return f"Test du relecteur ajouté au projet : {nom}"

    # --- Dépôt ---

    def _creer_depot(self) -> None:
        if (self._racine / "pret").exists():
            self._exclure()
            return
        if (self._projet.depot / REGLAGES).exists():
            raise Refus(f"Le projet contient déjà un fichier {REGLAGES}")
        if self._valide.exists():
            shutil.rmtree(self._valide)  # création interrompue : rien n'y a encore été codé
        shutil.copytree(self._projet.depot, self._valide, ignore=_IGNORES)
        self._git(self._valide, "init", "-q", "-b", "valide")
        # Une identité locale : ce dépôt de travail ne reprend pas celle de l'utilisateur.
        for cle, valeur in (
            ("user.name", "orchestrateur"),
            ("user.email", "orchestrateur@localhost"),
            ("core.autocrlf", "false"),
            ("commit.gpgsign", "false"),
        ):
            self._git(self._valide, "config", cle, valeur)
        self._exclure()
        self._enregistrer(self._valide, "Code de départ")
        (self._racine / "pret").touch()

    def _exclure(self) -> None:
        exclus = self._valide / ".git" / "info" / "exclude"
        exclus.parent.mkdir(exist_ok=True)
        noms = filter(None, (*_FICHIERS, self._projet.test_relecteur))
        exclus.write_text("".join(f"/{nom}\n" for nom in noms), encoding="utf-8")

    def _enregistrer(self, dossier: Path, message: str) -> None:
        self._git(dossier, "add", "-A")
        self._git(dossier, "commit", "-q", "--allow-empty", "-m", message)

    def _reprendre_valide(self, dossier: Path) -> list[str]:
        """Ajoute au ticket le code validé depuis. Rend les fichiers en conflit."""
        essai = _executer(["git", "merge", "-q", "--no-edit", "valide"], dossier)
        if essai.returncode == 0:
            return []
        conflits = self._git(dossier, "diff", "--name-only", "--diff-filter=U").splitlines()
        if not conflits:
            raise Refus(f"Fusion impossible : {essai.stderr.strip()}")
        return conflits

    def _git(self, dossier: Path, *arguments: str) -> str:
        fini = _executer(["git", "-c", "core.quotepath=false", *arguments], dossier)
        if fini.returncode:
            raise Refus(f"git {arguments[0]} a échoué : {(fini.stderr or fini.stdout).strip()}")
        return fini.stdout

    # --- Tests et fichiers protégés ---

    def _chemin_tests(self, ticket: Ticket) -> str:
        nom = self._projet.source_tests(ticket.numero).name
        return f"{self._projet.destination_tests}/{nom}"

    def _lire_tests(self, ticket: Ticket) -> bytes:
        source = self._projet.source_tests(ticket.numero)
        try:
            return source.read_bytes()
        except OSError as erreur:
            raise Refus(f"Tests du ticket {ticket.numero} illisibles : {erreur}") from erreur

    def _poser_tests(self, ticket: Ticket) -> None:
        contenu = self._lire_tests(ticket)
        for cible in (self.dossier(ticket) / self._chemin_tests(ticket), self._temoin(ticket)):
            cible.parent.mkdir(parents=True, exist_ok=True)
            cible.write_bytes(contenu)

    def _temoin(self, ticket: Ticket) -> Path:
        return self._racine / "temoins" / f"ticket-{ticket.numero}"

    def _retablir_proteges(self, ticket: Ticket) -> list[str]:
        """Compare les fichiers protégés à l'original. Rend ceux que l'agent a changés."""
        dossier, tests = self.dossier(ticket), self._chemin_tests(ticket)
        present = (dossier / tests).read_bytes() if (dossier / tests).exists() else None
        temoin = self._temoin(ticket)
        touches = [] if temoin.exists() and present == temoin.read_bytes() else [tests]
        # Le témoin dit ce que l'agent a reçu : l'utilisateur a pu corriger ses tests depuis.
        self._poser_tests(ticket)

        chemins = (self._projet.destination_tests, *self._projet.proteges)
        self._git(dossier, "add", "-A")
        changes = self._git(dossier, "diff", "--cached", "--name-only", "valide", "--", *chemins)
        connus = self._git(dossier, "ls-tree", "-r", "--name-only", "valide").splitlines()
        for chemin in changes.splitlines():
            if chemin == tests:
                continue
            touches.append(chemin)
            if chemin in connus:
                self._git(dossier, "checkout", "-q", "valide", "--", chemin)
            else:
                (dossier / chemin).unlink(missing_ok=True)
        return touches


def _echec(message: str) -> Resultat:
    return Resultat(Verdict.ECHEC, (message,))


def _executer(commande: list[str], dossier: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        commande,
        cwd=dossier,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        **A_PART,
    )


def _lancer(commande: str, dossier: Path) -> tuple[int, str]:
    """Le code de sortie, 0 si tout va bien, et la fin de ce qui a été affiché."""
    try:
        processus = subprocess.Popen(
            shlex.split(commande),
            cwd=dossier,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            encoding="utf-8",
            errors="replace",
            **A_PART,
        )
    except OSError as erreur:
        raise Refus(f"Contrôle impossible à lancer « {commande} » : {erreur}") from erreur
    try:
        sortie, _ = processus.communicate(timeout=_DELAI_CONTROLE)
    except subprocess.TimeoutExpired:
        arreter(processus)
        return _TROP_LONG, f"Arrêté après {_DELAI_CONTROLE} secondes"
    lignes = [x.rstrip() for x in sortie.splitlines() if x.strip()]
    return processus.returncode, "\n".join(lignes[-_LIGNES_MAX:])


def arreter(processus: subprocess.Popen[str]) -> None:
    """Arrête le programme et ceux qu'il a lancés."""
    if sys.platform == "win32":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(processus.pid)], capture_output=True)
    else:
        with suppress(ProcessLookupError):
            os.killpg(processus.pid, signal.SIGKILL)
    processus.wait()
