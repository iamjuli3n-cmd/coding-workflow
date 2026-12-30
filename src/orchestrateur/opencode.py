"""Le vrai agent : OpenCode, lancé une fois par étape. Il propose, l'atelier vérifie."""

import json
import os
import re
import shutil
import subprocess
import threading
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from orchestrateur.atelier import DIFF, GROUPE_A_PART, REGLAGES, SIGNALEMENT, Atelier, arreter
from orchestrateur.modele import Demande, Etape, Panne, Refus, Resultat, Verdict
from orchestrateur.projet import Projet

CODER = f"""\
Réalise le ticket décrit dans TICKET.md. Lis-le en entier avant de commencer.

- Respecte-le à la lettre, y compris les signatures imposées et le hors périmètre.
- Ne modifie ni les tests d'acceptation, ni les fichiers interdits par le ticket.
- N'utilise pas Git et n'installe rien.
- Si une action t'est refusée, ne la contourne pas, même par du code : signale-le.
- Si le ticket permet plusieurs lectures, ou si un test te paraît faux, écris-le avec ta
  raison dans {SIGNALEMENT}. Ne devine jamais en silence : signale, puis continue avec la
  lecture la plus probable.

Pour explorer le projet, utilise tes outils de lecture et de recherche, pas le shell.

Avant de terminer, lance ces commandes, une par une et exactement comme écrites. Ce sont les
seules que le shell accepte :
"""

RELIRE = f"""\
Tu relis le travail d'un autre développeur. Compare {DIFF} au ticket TICKET.md. Tu peux lire
les autres fichiers du projet. Les tests et le lint passent déjà : ne les refais pas.

Les tests d'acceptation du ticket sont fournis par l'orchestrateur, pas par le développeur.

Seul un critère du ticket non respecté est bloquant. Un avis de style ne l'est jamais.

Termine par une de ces deux lignes, seule :
VERDICT : CONFORME
VERDICT : BLOQUANT

Si c'est bloquant, écris juste avant une ligne par problème, commençant par « - », avec le
critère du ticket et le fichier concerné.
"""

_VERDICT = re.compile(r"^\W*VERDICT\s*:\s*(CONFORME|BLOQUANT)\b", re.MULTILINE)


class AgentOpenCode:
    def __init__(self, atelier: Atelier, projet: Projet, journaux: Path) -> None:
        self._atelier = atelier
        self._projet = projet
        self._journaux = journaux
        self._commande = projet.opencode or (_chercher_opencode(),)

    def executer(self, demande: Demande) -> Resultat:
        ticket = demande.ticket
        premier = demande.etape is Etape.CODAGE and demande.tentative == 0
        dossier = self._atelier.preparer(ticket, premier)
        (dossier / REGLAGES).write_text(self._reglages(), encoding="utf-8", newline="\n")
        self._atelier.ecrire_changements(ticket)
        if demande.etape is Etape.RELECTURE:
            return self._relire(demande, dossier)
        return self._coder(demande, dossier)

    def _coder(self, demande: Demande, dossier: Path) -> Resultat:
        remarques = "\n".join(demande.remarques)
        if self._session(demande.session):
            consigne = f"Le travail est refusé. Corrige, puis relance les commandes.\n\n{remarques}"
        else:
            commandes = "\n".join(f"- {x}" for x in self._projet.controles)
            consigne = f"{CODER}\n{commandes}\n"
            if remarques:
                consigne += (
                    f"\nLe ticket est déjà codé en partie, voir {DIFF}. Pars de ce code et "
                    f"corrige ces problèmes :\n\n{remarques}\n"
                )
        texte = self._demander(demande, dossier, "codeur", consigne)
        signalements = self._atelier.prendre_signalements(demande.ticket)
        if texte is None:
            message = f"Arrêté après {self._projet.minutes:g} minutes, travail inachevé"
            return Resultat(Verdict.ECHEC, (message,), signalements)
        return Resultat(Verdict.OK, (), signalements)

    def _relire(self, demande: Demande, dossier: Path) -> Resultat:
        texte = self._demander(demande, dossier, "relecteur", RELIRE)
        if texte is not None and not _VERDICT.search(texte):
            rappel = "Il manque ton verdict. Écris-le maintenant, dans le format demandé."
            texte = self._demander(demande, dossier, "relecteur", rappel)
        verdicts = _VERDICT.findall(texte or "")
        if not verdicts:
            raise Panne(f"Ticket {demande.ticket.numero} : le relecteur n'a pas rendu de verdict")
        if verdicts[-1] == "CONFORME":
            self._atelier.integrer(demande.ticket)
            return Resultat(Verdict.OK)
        lignes = [x.strip() for x in (texte or "").splitlines()]
        remarques = tuple(x for x in lignes if x.startswith("- "))
        return Resultat(Verdict.ECHEC, remarques or (texte or "",))

    def _demander(self, demande: Demande, dossier: Path, role: str, consigne: str) -> str | None:
        """Ce que l'agent a écrit, ou None s'il a dépassé le temps permis."""
        commande = [
            *(*self._commande, "run", "--format", "json"),
            *("--model", self._projet.modele, "--agent", role),
        ]
        if session := self._session(demande.session):
            commande += ["--session", session]
        self._journaux.mkdir(parents=True, exist_ok=True)
        nom = f"ticket-{demande.ticket.numero}-{demande.tentative}-{role}"
        erreurs = self._journaux / f"{nom}.erreurs.txt"
        textes: list[str] = []
        pannes: list[str] = []
        trop_long = threading.Event()

        with (
            (self._journaux / f"{nom}.jsonl").open("a", encoding="utf-8") as journal,
            erreurs.open("w", encoding="utf-8") as sortie_erreurs,
        ):
            try:
                processus = subprocess.Popen(
                    [*commande, consigne],
                    cwd=dossier,
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.PIPE,
                    stderr=sortie_erreurs,
                    encoding="utf-8",
                    errors="replace",
                    creationflags=GROUPE_A_PART,
                )
            except OSError as erreur:
                raise Refus(f"OpenCode impossible à lancer : {erreur}") from erreur

            def couper() -> None:
                trop_long.set()
                self._interrompre(self._session(demande.session), dossier)
                arreter(processus)

            minuteur = threading.Timer(self._projet.minutes * 60, couper)
            minuteur.start()
            try:
                assert processus.stdout is not None
                for ligne in processus.stdout:
                    journal.write(ligne)
                    evenement = _lire(ligne)
                    if identifiant := evenement.get("sessionID"):
                        self._retenir(demande.session, identifiant)
                    if evenement.get("type") == "text":
                        textes.append(evenement.get("part", {}).get("text", ""))
                    elif evenement.get("type") == "error":
                        pannes.append(_decrire(evenement.get("error", {})))
                code = processus.wait()
            finally:
                minuteur.cancel()

        if trop_long.is_set():
            return None
        if code:
            detail = pannes[-1] if pannes else erreurs.read_text(encoding="utf-8")[-500:].strip()
            raise Panne(
                f"Panne d'OpenCode, sans rapport avec le code : {detail or f'code {code}'}\n"
                "Relancer la même commande plus tard reprendra à cette étape."
            )
        return "\n".join(textes)

    def _interrompre(self, session: str | None, dossier: Path) -> None:
        # OpenCode travaille dans un service à part : fermer la commande ne l'arrête pas.
        if session:
            chemin = f"/api/session/{session}/interrupt"
            subprocess.run(
                [*self._commande, "api", "POST", chemin],
                cwd=dossier,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                timeout=30,
            )

    def _reglages(self) -> str:
        """Tout est refusé, sauf ce qui est listé. Les commandes permises sont exactes."""

        def regle(action: str, ressource: str = "*", effet: str = "allow") -> dict[str, str]:
            return {"action": action, "resource": ressource, "effect": effet}

        lire = [regle("*", effet="deny"), *(regle(x) for x in ("read", "glob", "grep"))]
        coder = [*lire, regle("edit")]
        proteges = (f"{self._projet.destination_tests}/*", *self._projet.proteges)
        coder += [regle("edit", x, "deny") for x in (*proteges, "TICKET.md", REGLAGES)]
        permises = dict.fromkeys((*self._projet.controles, *self._projet.commandes_agent))
        coder += [regle("shell", x) for x in permises]
        reglages = {
            "$schema": "https://opencode.ai/config.json",
            "agents": {
                "codeur": {"mode": "primary", "permissions": coder},
                "relecteur": {"mode": "primary", "permissions": lire},
            },
        }
        return json.dumps(reglages, ensure_ascii=False, indent=2)

    # --- Correspondance entre nos sessions et celles d'OpenCode ---

    def _sessions(self) -> dict[str, str]:
        try:
            return json.loads((self._journaux / "sessions.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}  # au pire, l'agent repart dans une session neuve

    def _session(self, nom: str) -> str | None:
        return self._sessions().get(nom)

    def _retenir(self, nom: str, identifiant: str) -> None:
        sessions = self._sessions()
        if sessions.get(nom) != identifiant:
            sessions[nom] = identifiant
            texte = json.dumps(sessions, indent=2)
            (self._journaux / "sessions.json").write_text(texte, encoding="utf-8")


def _lire(ligne: str) -> dict[str, Any]:
    try:
        evenement = json.loads(ligne)
    except ValueError:
        return {}
    return evenement if isinstance(evenement, dict) else {}


def _decrire(erreur: dict[str, Any]) -> str:
    message = erreur.get("message", "sans détail")
    if not (attente := erreur.get("retryAfterMs")):
        return message
    heure = datetime.now() + timedelta(milliseconds=attente)
    return f"{message} (à nouveau possible vers {heure:%H:%M})"


def _chercher_opencode() -> str:
    """La version terminale, sinon celle fournie avec l'application de bureau."""
    if trouve := shutil.which("opencode"):
        return trouve
    dossier = Path(os.environ.get("APPDATA", "")) / "rune-opencode.stable" / "cli"
    versions = sorted(dossier.glob("*/opencode-cli.exe"), key=lambda x: x.stat().st_mtime)
    if not versions:
        raise Refus("OpenCode introuvable : l'installer, ou remplir « opencode » dans le projet")
    return str(versions[-1])
