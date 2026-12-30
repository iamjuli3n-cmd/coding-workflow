"""Le vrai agent : OpenCode, lancé une fois par étape. Il propose, l'atelier vérifie."""

import json
import os
import re
import shutil
import subprocess
import threading
from dataclasses import replace
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from orchestrateur.atelier import DIFF, GROUPE_A_PART, REGLAGES, SIGNALEMENT, Atelier, arreter
from orchestrateur.modele import Demande, Etape, Panne, Refus, Resultat, Ticket, Verdict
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

Cherche seulement un critère du ticket qui n'est pas respecté. Un avis de style n'en est pas un.
Du code correct est le cas le plus fréquent : dans ce cas, dis-le.

Termine par une de ces deux lignes, seule :
VERDICT : CONFORME
VERDICT : BLOQUANT
"""

PROUVER = """
Si c'est bloquant, choisis le problème le plus grave et prouve-le. Écris avant le verdict :

CRITÈRE : la phrase du ticket, recopiée
PROBLÈME : ce que le code fait à la place, et dans quel fichier
puis un seul bloc de code avec un fichier de test complet, imports compris, qui échoue avec ce
code et réussirait avec un code conforme. L'orchestrateur le lancera. Sans test qui échoue, ta
remarque ne bloque rien. S'il révèle un vrai bug, il rejoindra les tests du projet : écris-le
proprement, types compris.
"""

ARBITRER = f"""\
Deux développeurs ne sont pas d'accord. L'un a réalisé le ticket TICKET.md, voir {DIFF}. Tous les
tests d'acceptation passent. L'autre affirme qu'un critère n'est pas respecté, avec un test qui
échoue. Tranche à partir du ticket seul : le test demande-t-il vraiment ce que dit le ticket ?

Explique ta décision en quelques phrases, en citant le ticket. Si le code est faux, dis au
développeur ce qui ne va pas et où regarder.

Termine par une de ces deux lignes, seule :
VERDICT : TEST FAUX
VERDICT : CODE FAUX

Voici le désaccord :
"""

RESUMER = """\
Ton essai s'arrête ici, un autre développeur va repartir de zéro. N'utilise aucun outil. En cinq
lignes au plus et sans code, dis-lui quelle approche tu as suivie, pourquoi elle a échoué et quelle
piste éviter.
"""

VERIFIER_TICKET = """\
Tu vérifies le ticket TICKET.md avant qu'un autre développeur le code. N'écris pas de code.

Pour chaque règle du ticket, choisis un cas précis à la limite : la valeur exacte d'un seuil, une
liste vide, deux règles qui s'appliquent en même temps. Cherche dans le ticket seul le résultat
attendu. Pose une question seulement si le ticket permet deux résultats, ou aucun. Un ticket clair
est le cas le plus fréquent : dans ce cas, ne pose aucune question.

Regarde aussi si ce ticket a besoin de ce qu'un autre ticket ajoute ou corrige.

Une ligne par point, trois questions au plus, les plus importantes :
QUESTION : le cas précis, les deux résultats possibles, et la phrase du ticket en cause
DÉPENDANCE : #numéro, ce qui manquerait sans lui

Termine par une de ces deux lignes, seule :
VERDICT : CLAIR
VERDICT : À PRÉCISER

Les autres tickets :
"""

DIAGNOSTIQUER = f"""\
Un autre développeur n'a pas réussi le ticket TICKET.md. Son code est dans ce dossier, voir {DIFF}.
Ne corrige rien : trouve la cause la plus probable, à partir des échecs et de ses dernières actions.

Explique-la en cinq lignes au plus, en citant la phrase du ticket ou le fichier en cause. Termine
par une de ces trois lignes, seule :
VERDICT : TICKET      (le ticket est ambigu, faux ou incomplet, ou contredit un test)
VERDICT : PROJET      (le code existant ou la structure du projet empêche d'y arriver)
VERDICT : DÉVELOPPEUR (le ticket est faisable, c'est son travail qui est en cause)
"""

_CAUSES = {
    "TICKET": "Le ticket semble mal posé.",
    "PROJET": "Le problème semble venir du projet lui-même.",
    "DÉVELOPPEUR": "Le ticket semble correct : à découper, ou à confier à un modèle plus fort.",
}

NOTE = """
## Note sur les essais précédents

Tu dois tenir compte de cette note. Elle complète le ticket sans le remplacer : si elle le
contredit, c'est le ticket qui a raison.

"""

_CONSIGNE_MAX = 24_000
_VERDICT = re.compile(
    r"^[^\w\n]*VERDICT\s*:\s*(CONFORME|BLOQUANT|TEST FAUX|CODE FAUX"
    r"|CLAIR|À PRÉCISER|TICKET|PROJET|DÉVELOPPEUR)\b.*$",
    re.MULTILINE,
)
_QUESTION = re.compile(r"^[^\w\n]*((?:QUESTION|DÉPENDANCE)\s*:\s*\S.*)$", re.MULTILINE)
_QUESTIONS_MAX = 3
_ACTIONS_MAX = 15
_BLOC_DE_CODE = re.compile(r"^```\w*\n(.*?)^```", re.MULTILINE | re.DOTALL)


class AgentOpenCode:
    def __init__(self, atelier: Atelier, projet: Projet, journaux: Path) -> None:
        self._atelier = atelier
        self._projet = projet
        self._journaux = journaux
        self._commande = projet.opencode or (_chercher_opencode(),)

    def executer(self, demande: Demande) -> Resultat:
        ticket = demande.ticket
        codage = demande.etape is Etape.CODAGE
        resume = self._resumer(demande) if codage and demande.de_zero else ""
        de_zero = demande.etape is Etape.TICKET or (
            codage and (demande.tentative == 0 or demande.de_zero)
        )
        dossier = self._atelier.preparer(ticket, de_zero)
        self._ecrire_reglages(dossier)
        self._atelier.ecrire_changements(ticket)
        if demande.etape is Etape.RELECTURE:
            return self._relire(demande, dossier)
        if demande.etape is Etape.ARBITRAGE:
            return self._arbitrer(demande, dossier)
        if demande.etape is Etape.TICKET:
            return self._verifier_ticket(demande, dossier)
        if demande.etape is Etape.DIAGNOSTIC:
            return self._diagnostiquer(demande, dossier)
        return self._coder(demande, dossier, resume)

    def _resumer(self, demande: Demande) -> str:
        """Demande à la session qui a échoué ce que la suivante doit savoir."""
        dossier = self._atelier.dossier(demande.ticket)
        if not self._session(demande.ancienne_session or "") or not dossier.exists():
            return ""
        self._ecrire_reglages(dossier)
        ancienne = replace(demande, session=demande.ancienne_session or "")
        return self._demander(ancienne, dossier, "codeur", RESUMER) or ""

    def _coder(self, demande: Demande, dossier: Path, resume: str) -> Resultat:
        note = "\n\n".join(demande.remarques)
        if resume:
            note += f"\n\nCe qu'en dit le développeur précédent :\n{resume.strip()}"
        if note:
            note = NOTE + note + _lire_erreurs_frequentes(self._projet.regles_erreurs)
        if self._session(demande.session):
            consigne = f"Le travail est refusé. Corrige, puis relance les commandes.\n{note}"
        else:
            commandes = "\n".join(f"- {x}" for x in self._projet.controles)
            regles = "".join(f"\n{_lire_regles(x)}\n" for x in self._projet.regles)
            consigne = f"{CODER}\n{commandes}\n{regles}{note}"
            if note and not demande.de_zero:
                consigne += f"\n\nLe ticket est déjà codé en partie, voir {DIFF}. Pars de ce code."
        texte = self._demander(demande, dossier, "codeur", consigne)
        signalements = self._atelier.prendre_signalements(demande.ticket)
        if texte is None:
            message = f"Arrêté après {self._projet.minutes:g} minutes, travail inachevé"
            return Resultat(Verdict.ECHEC, (message,), signalements)
        return Resultat(Verdict.OK, (), signalements)

    def _relire(self, demande: Demande, dossier: Path) -> Resultat:
        consigne = RELIRE + (PROUVER if self._projet.test_relecteur else "")
        verdict, avis = self._juger(demande, dossier, consigne)
        if verdict is None:
            doute = "Relecture sans verdict : le ticket passe ses tests, mais n'a pas été relu"
            return Resultat(Verdict.OK, (), (doute,))
        if verdict != "BLOQUANT":
            return Resultat(Verdict.OK)
        blocs = _BLOC_DE_CODE.findall(avis)
        remarque = _BLOC_DE_CODE.sub("", avis).strip()
        return Resultat(Verdict.ECHEC, (remarque,), test=blocs[-1] if blocs else "")

    def _arbitrer(self, demande: Demande, dossier: Path) -> Resultat:
        desaccord = "\n\n".join(demande.remarques)
        verdict, avis = self._juger(demande, dossier, f"{ARBITRER}\n{desaccord}")
        if verdict == "CODE FAUX":
            return Resultat(Verdict.ECHEC, (f"L'arbitre donne tort au code :\n{avis}",))
        if verdict is None:
            doute = f"À vérifier toi-même, l'arbitre n'a pas tranché :\n{desaccord}"
            return Resultat(Verdict.OK, (), (doute,))
        return Resultat(Verdict.OK, (), (f"L'arbitre a écarté le test du relecteur :\n{avis}",))

    def _verifier_ticket(self, demande: Demande, dossier: Path) -> Resultat:
        autres = "\n".join(demande.remarques) or "Aucun"
        verdict, avis = self._juger(demande, dossier, VERIFIER_TICKET + autres)
        if verdict is None:
            raise Panne(f"Ticket {demande.ticket.numero} : relecture du ticket sans verdict")
        lignes = [x.strip() for x in _QUESTION.findall(avis)]
        questions = [x for x in lignes if x.startswith("QUESTION")][:_QUESTIONS_MAX]
        dependances = [x for x in lignes if not x.startswith("QUESTION")]
        return Resultat(Verdict.OK, (), (*questions, *dependances))

    def _diagnostiquer(self, demande: Demande, dossier: Path) -> Resultat:
        echecs = "\n\n".join(demande.remarques)
        consigne = (
            f"{DIAGNOSTIQUER}\n## Échecs\n\n{echecs}\n\n"
            f"## Ses dernières actions\n\n{self._dernieres_actions(demande.ticket)}\n"
        )
        verdict, avis = self._juger(demande, dossier, consigne)
        cause = _CAUSES.get(verdict or "", "Diagnostic sans conclusion.")
        return Resultat(Verdict.OK, (f"{cause}\n{avis}".strip(),))

    def _dernieres_actions(self, ticket: Ticket) -> str:
        """Lues dans le journal du codeur : il existe encore, même si l'agent a été coupé."""
        journaux = self._journaux.glob(f"ticket-{ticket.numero}-*-codeur.jsonl")
        dernier = max(journaux, key=lambda x: x.stat().st_mtime, default=None)
        if dernier is None:
            return "Aucune"
        lignes = []
        for ligne in dernier.read_text(encoding="utf-8", errors="replace").splitlines():
            evenement = _lire(ligne)
            partie = evenement.get("part", {})
            if evenement.get("type") == "text":
                lignes.append(f"- dit : {_couper(partie.get('text', ''))}")
            elif evenement.get("type") == "tool_use":
                etat = partie.get("state", {})
                entree = json.dumps(etat.get("input", {}), ensure_ascii=False)
                erreur = f" → erreur : {_couper(str(etat['error']))}" if etat.get("error") else ""
                lignes.append(f"- {partie.get('tool')} {_couper(entree)}{erreur}")
        return "\n".join(lignes[-_ACTIONS_MAX:]) or "Aucune"

    def _juger(self, demande: Demande, dossier: Path, consigne: str) -> tuple[str | None, str]:
        """Le verdict, et l'explication qui le précède. None si aucun n'est rendu."""
        texte = self._demander(demande, dossier, "relecteur", consigne)
        if texte is not None and not _VERDICT.search(texte):
            rappel = "Il manque ton verdict. Écris-le maintenant, dans le format demandé."
            suite = self._demander(demande, dossier, "relecteur", rappel)
            texte = f"{texte}\n{suite or ''}"
        verdicts = _VERDICT.findall(texte or "")
        avis = _VERDICT.sub("", texte or "").strip()
        return (verdicts[-1] if verdicts else None), avis

    def _ecrire_reglages(self, dossier: Path) -> None:
        (dossier / REGLAGES).write_text(self._reglages(), encoding="utf-8", newline="\n")

    def _demander(self, demande: Demande, dossier: Path, role: str, consigne: str) -> str | None:
        """Ce que l'agent a écrit, ou None s'il a dépassé le temps permis."""
        if len(consigne) > _CONSIGNE_MAX:  # Windows refuse une ligne de commande trop longue
            moitie = _CONSIGNE_MAX // 2
            consigne = f"{consigne[:moitie]}\n(…)\n{consigne[-moitie:]}"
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


def _couper(texte: str, largeur: int = 300) -> str:
    ligne = " ".join(texte.split())
    return ligne if len(ligne) <= largeur else ligne[: largeur - 1] + "…"


def _lire_regles(chemin: Path) -> str:
    try:
        return chemin.read_text(encoding="utf-8").strip()
    except (OSError, UnicodeDecodeError) as erreur:
        raise Refus(f"Règles illisibles : {erreur}") from erreur


def _lire_erreurs_frequentes(chemins: tuple[Path, ...]) -> str:
    lignes = [x for chemin in chemins for x in _lire_regles(chemin).splitlines()]
    erreurs = [x for x in lignes if x.startswith("- ")]
    return "\n\nErreurs fréquentes à éviter :\n" + "\n".join(erreurs) if erreurs else ""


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
