"""Réglages d'un projet à coder, lus dans un fichier TOML. Voir `mini-repo/projet.toml`."""

import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path

from orchestrateur.modele import Refus

_TEXTES = ("depot", "tests", "destination_tests", "modele")
_LISTES = ("proteges", "controles", "commandes_agent", "opencode")


@dataclass(frozen=True)
class Projet:
    depot: Path  # code de départ, jamais modifié
    tests: str  # tests d'acceptation d'un ticket, avec {numero}
    destination_tests: str  # dossier des tests dans le projet
    modele: str
    controles: tuple[str, ...]
    proteges: tuple[str, ...] = ()
    commandes_agent: tuple[str, ...] = ()  # permises à l'agent en plus des contrôles
    opencode: tuple[str, ...] = ()  # vide : cherché sur la machine
    minutes: float = 30

    def source_tests(self, numero: int) -> Path:
        return Path(self.tests.format(numero=numero))


def lire_projet(chemin: Path) -> Projet:
    try:
        brut = tomllib.loads(chemin.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as erreur:
        raise Refus(f"Projet illisible : {erreur}") from erreur

    if inconnues := brut.keys() - {*_TEXTES, *_LISTES, "minutes"}:
        raise Refus(f"Projet : réglage inconnu « {min(inconnues)} »")
    for nom in (*_TEXTES, "controles"):
        if not brut.get(nom):
            raise Refus(f"Projet : réglage « {nom} » manquant")
    if any(not isinstance(brut[nom], str) for nom in _TEXTES):
        raise Refus("Projet : depot, tests, destination_tests et modele sont des textes")
    for nom in _LISTES:
        valeurs = brut.get(nom, [])
        if not isinstance(valeurs, list) or any(not isinstance(x, str) for x in valeurs):
            raise Refus(f"Projet : « {nom} » doit être une liste de textes")
    # Une étoile autoriserait « commande permise && n'importe quoi ».
    if any("*" in x or "?" in x for x in (*brut["controles"], *brut.get("commandes_agent", []))):
        raise Refus("Projet : écrire des commandes exactes, sans * ni ?")
    minutes = brut.get("minutes", 30)
    if isinstance(minutes, bool) or not isinstance(minutes, int | float) or minutes <= 0:
        raise Refus("Projet : minutes doit être un nombre positif")

    # Le Python de l'orchestrateur : OpenCode ne connaît pas notre environnement.
    python = Path(sys.executable).as_posix()
    if " " in python and any("{python}" in x for x in brut["controles"]):
        raise Refus(f"Projet : le chemin de Python contient un espace : {python}")
    for nom in ("controles", "commandes_agent"):
        brut[nom] = [x.replace("{python}", python) for x in brut.get(nom, [])]

    base = chemin.resolve().parent
    depot = base / brut["depot"]
    if not depot.is_dir():
        raise Refus(f"Projet : dossier introuvable {depot}")
    return Projet(
        depot=depot,
        tests=str(base / brut["tests"]),
        destination_tests=brut["destination_tests"],
        modele=brut["modele"],
        minutes=minutes,
        **{nom: tuple(brut.get(nom, ())) for nom in _LISTES},
    )
