"""Passe le même examen avec plusieurs configurations, puis les compare dans un tableau.

Chaque configuration tourne avec la version du code qu'elle demande, extraite de Git. Une mesure
interrompue reprend où elle en était.
"""

import io
import json
import re
import signal
import subprocess
import sys
import tarfile
import tomllib
from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from math import comb
from pathlib import Path
from statistics import median

from orchestrateur.bilan import duree
from orchestrateur.etat import Etat
from orchestrateur.lecture import lire_dossier
from orchestrateur.modele import Etape, Refus, Statut, Ticket
from orchestrateur.observation import observer_dossier

RESULTATS = "resultats.md"
_RACINE = Path(__file__).resolve().parents[2]
_LANCEUR = (
    "import sys; sys.path.insert(0, sys.argv.pop(1)); "
    "from orchestrateur.cli import main; sys.exit(main(sys.argv[1:]))"
)
_LIGNE_LOG = re.compile(r"(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d) (\S+) (\(tentative|→)")
_HASARD = 0.05
_ETAPES = [e for e in Etape if e is not Etape.TICKET]  # hors de la boucle


@dataclass(frozen=True)
class Configuration:
    nom: str
    projet: Path
    version: str  # un commit


@dataclass(frozen=True)
class Mesure:
    tickets: Path
    passages: int
    configurations: tuple[Configuration, ...]


@dataclass
class Releve:
    """Ce qu'on retient des passages terminés d'une configuration."""

    passages: int = 0
    lances: int = 0
    reussis: Counter[int] = field(default_factory=Counter)  # par ticket
    premier_coup: int = 0
    echecs: Counter[Etape] = field(default_factory=Counter)
    signalements: int = 0
    durees: list[dict[str, float]] = field(default_factory=list)  # par passage, puis par étape
    outils: int = 0
    outils_rates: int = 0
    boucles: int = 0
    silence: float = 0


def lire_mesure(chemin: Path) -> Mesure:
    try:
        brut = tomllib.loads(chemin.read_text(encoding="utf-8"))
        configurations = tuple(
            Configuration(nom, chemin.parent / x["projet"], str(x.get("version", "HEAD")))
            for nom, x in brut["configuration"].items()
        )
        mesure = Mesure(chemin.parent / brut["tickets"], int(brut["passages"]), configurations)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as erreur:
        raise Refus(f"Mesure illisible, {chemin} : {erreur!r}") from erreur
    for configuration in configurations:
        if not re.fullmatch(r"[\w-]+", configuration.nom):
            raise Refus(f"Nom de configuration invalide : « {configuration.nom} »")
        if not configuration.projet.is_file():
            raise Refus(f"Projet introuvable : {configuration.projet}")
    if not configurations or mesure.passages < 1:
        raise Refus("Mesure : il faut au moins une configuration et un passage")
    return mesure


def mesurer(mesure: Mesure, dossier: Path, dire: Callable[[str], None]) -> bool:
    """Lance les passages manquants. Faux si la mesure s'est arrêtée avant la fin."""
    tickets = lire_dossier(mesure.tickets)
    sources = {
        x.nom: _figer(x, mesure.tickets, dossier / x.nom, dire) for x in mesure.configurations
    }
    # On alterne : un modèle plus lent ou plus chargé à une heure donnée gêne tout le monde.
    for numero in range(1, mesure.passages + 1):
        for configuration in mesure.configurations:
            passage = dossier / configuration.nom / f"passage-{numero}"
            if (passage / "fini").exists():
                continue
            dire(f"{configuration.nom}, passage {numero} sur {mesure.passages}")
            code = _passer(
                mesure.tickets, configuration.projet, sources[configuration.nom], passage
            )
            if code not in (0, 1):  # 1 : un ticket bloqué, c'est un résultat
                dire("Mesure arrêtée. Relancer la même commande pour la reprendre.")
                return False
            (passage / "fini").touch()
            (dossier / RESULTATS).write_text(
                tableau(tickets, relever(mesure, tickets, dossier)), encoding="utf-8", newline="\n"
            )
    return True


def _figer(
    configuration: Configuration, tickets: Path, dossier: Path, dire: Callable[[str], None]
) -> Path:
    """Garde la version et les réglages du premier passage : on ne mélange pas deux mesures."""
    dossier.mkdir(parents=True, exist_ok=True)
    fiche = dossier / "configuration.json"
    entrees = [configuration.projet, *sorted(tickets.glob("*.md"))]
    contenu = {x.name: x.read_text(encoding="utf-8") for x in entrees}
    if fiche.exists():
        connue = json.loads(fiche.read_text(encoding="utf-8"))
        if connue["entrees"] != contenu:
            raise Refus(
                f"Le projet ou les tickets de « {configuration.nom} » ont changé depuis le "
                "premier passage. Choisir un autre dossier avec --etat."
            )
        version = connue["version"]
    else:
        version = (
            _git("rev-parse", "--verify", f"{configuration.version}^{{commit}}").strip().decode()
        )
        if configuration.version == "HEAD" and _git("status", "--porcelain", "--", "src"):
            dire("Attention : le code modifié mais pas encore commité n'est pas mesuré.")
        texte = json.dumps({"version": version, "entrees": contenu}, ensure_ascii=False, indent=2)
        fiche.write_text(texte, encoding="utf-8")
    code = dossier.parent / "versions" / version[:12]
    if not (code / "src").exists():
        with tarfile.open(fileobj=io.BytesIO(_git("archive", "--format=tar", version, "src"))) as x:
            x.extractall(code, filter="data")
    return code / "src"


def _git(*arguments: str) -> bytes:
    try:
        fini = subprocess.run(["git", *arguments], cwd=_RACINE, capture_output=True)
    except OSError as erreur:
        raise Refus(f"Git introuvable : {erreur}") from erreur
    if fini.returncode:
        raise Refus(f"git {arguments[0]} : {fini.stderr.decode(errors='replace').strip()}")
    return fini.stdout


def _passer(tickets: Path, projet: Path, source: Path, passage: Path) -> int:
    options = ("--tickets", tickets, "--projet", projet, "--etat", passage)
    commande = [sys.executable, "-c", _LANCEUR, str(source.resolve()), "lancer", *map(str, options)]
    # Ctrl+C arrive aussi au programme lancé, qui se met en pause : ici, on l'attend.
    ancien = signal.signal(signal.SIGINT, lambda *_: None)
    try:
        return subprocess.run(commande).returncode
    finally:
        signal.signal(signal.SIGINT, ancien)


# --- Résultats ---


def relever(mesure: Mesure, tickets: Sequence[Ticket], dossier: Path) -> dict[str, Releve]:
    releves = {}
    for configuration in mesure.configurations:
        releve = releves[configuration.nom] = Releve()
        for passage in sorted((dossier / configuration.nom).glob("passage-*")):
            if (passage / "fini").exists():
                _ajouter(releve, tickets, passage)
    return releves


def _ajouter(releve: Releve, tickets: Sequence[Ticket], passage: Path) -> None:
    etat = Etat(passage)
    releve.passages += 1
    etapes: dict[str, float] = {}
    for ticket in tickets:
        suivi = etat.suivi(ticket.numero)
        releve.lances += 1
        if suivi.statut is Statut.VALIDE:
            releve.reussis[ticket.numero] += 1
            releve.premier_coup += not suivi.echecs
        releve.echecs.update(x.etape for x in suivi.echecs)
        releve.signalements += len(suivi.signalements)
        log = etat.chemin_log(ticket.numero)
        if log.exists():
            for etape, secondes in _durees(log.read_text(encoding="utf-8")):
                etapes[etape] = etapes.get(etape, 0) + secondes
    releve.durees.append(etapes)
    for observation in observer_dossier(passage / "agent").values():
        releve.boucles += bool(observation.boucle)
        releve.silence = max(releve.silence, observation.silence)
    for journal in (passage / "agent").glob("*.jsonl"):
        for ligne in journal.read_text(encoding="utf-8", errors="replace").splitlines():
            if '"tool_use"' in ligne:
                releve.outils += 1
                releve.outils_rates += _outil_rate(ligne)


def _outil_rate(ligne: str) -> bool:
    try:
        return bool(json.loads(ligne)["part"]["state"]["status"] == "error")
    except (ValueError, KeyError, TypeError):
        return False


def _durees(log: str) -> list[tuple[str, float]]:
    """Lues dans le journal, car les anciennes versions ne les enregistrent pas ailleurs."""
    durees = []
    debut: tuple[str, datetime] | None = None
    for heure, etape, signe in _LIGNE_LOG.findall(log):
        moment = datetime.fromisoformat(heure)
        if signe == "→" and debut is not None and debut[0] == etape:
            durees.append((etape, (moment - debut[1]).total_seconds()))
        debut = (etape, moment) if signe != "→" else None
    return durees


def tableau(tickets: Sequence[Ticket], releves: dict[str, Releve]) -> str:
    faits = {nom: x for nom, x in releves.items() if x.passages}
    if not faits:
        return "# Mesure\n\nAucun passage terminé.\n"
    valeurs = list(faits.values())

    def ligne(titre: str, valeur: Callable[[Releve], str]) -> str:
        return f"| {titre} | {' | '.join(valeur(x) for x in valeurs)} |"

    def temps(etape: str | None) -> Callable[[Releve], str]:
        return lambda x: duree(
            median(sum(d.values()) if etape is None else d.get(etape, 0) for d in x.durees)
        )

    def echecs(etape: Etape) -> Callable[[Releve], str]:
        return lambda x: str(x.echecs[etape])

    def reussites(ticket: Ticket) -> Callable[[Releve], str]:
        return lambda x: f"{x.reussis[ticket.numero]} sur {x.passages}"

    lignes = [
        "# Mesure",
        "",
        f"| | {' | '.join(faits)} |",
        f"|---|{'---|' * len(faits)}",
        ligne("Passages", lambda x: str(x.passages)),
        ligne("**Tickets réussis**", lambda x: f"**{x.reussis.total()} sur {x.lances}**"),
        ligne("Dont du premier coup", lambda x: str(x.premier_coup)),
        *(ligne(f"Échecs, {e}", echecs(e)) for e in _ETAPES),
        ligne("Temps par passage (médiane)", temps(None)),
        *(ligne(f"Dont {e}", temps(str(e))) for e in _ETAPES),
        ligne("Actions refusées ou ratées", lambda x: f"{x.outils_rates} sur {x.outils}"),
        ligne("Sessions qui tournent en rond", lambda x: str(x.boucles)),
        ligne("Plus long silence de l'agent", lambda x: duree(x.silence)),
        ligne("Signalements", lambda x: str(x.signalements)),
        "",
        "## Réussites par ticket",
        "",
        f"| Ticket | {' | '.join(faits)} |",
        f"|---|{'---|' * len(faits)}",
        *(ligne(f"{t.numero}, {t.titre}", reussites(t)) for t in tickets),
    ]
    noms = list(faits)
    if len(noms) > 1:
        lignes += ["", "## Lecture", ""]
        lignes += [f"- {_comparer(noms[0], x, faits)}" for x in noms[1:]]
    return "\n".join(lignes) + "\n"


def _comparer(premier: str, second: str, releves: dict[str, Releve]) -> str:
    a, b = releves[premier], releves[second]
    ecart = b.reussis.total() / b.lances - a.reussis.total() / a.lances
    chance = _fisher(a.reussis.total(), a.lances, b.reussis.total(), b.lances)
    if ecart == 0:
        return f"« {premier} » et « {second} » réussissent autant."
    mieux, moins = (second, premier) if ecart > 0 else (premier, second)
    if chance > _HASARD:
        return f"« {mieux} » réussit plus que « {moins} », mais l'écart peut venir du hasard."
    return f"« {mieux} » réussit nettement plus que « {moins} » : le hasard seul l'explique mal."


def _fisher(reussis_a: int, total_a: int, reussis_b: int, total_b: int) -> float:
    """Probabilité d'un écart au moins aussi rare si les deux configurations se valaient."""
    reussis = reussis_a + reussis_b
    tous = comb(total_a + total_b, reussis)
    cas = [
        comb(total_a, k) * comb(total_b, reussis - k)
        for k in range(max(0, reussis - total_b), min(total_a, reussis) + 1)
    ]
    observe = comb(total_a, reussis_a) * comb(total_b, reussis_b)
    return sum(x for x in cas if x <= observe) / tous
