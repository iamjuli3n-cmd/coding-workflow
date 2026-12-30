"""Réglages d'un projet à coder, lus dans un fichier TOML. Voir `mini-repo/projet.toml`."""

import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path

from orchestrateur.modele import Refus

_TEXTES = ("depot", "tests", "destination_tests", "modele")
_FACULTATIFS = ("test_relecteur", "commande_test_relecteur")
_LISTES = ("proteges", "controles", "commandes_agent", "opencode", "regles", "regles_erreurs")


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
    # Où écrire le test proposé par le relecteur, et comment le lancer. Le code de sortie 1
    # veut dire « le test échoue ». Vides : le relecteur donne son avis, sans pouvoir bloquer.
    test_relecteur: str = ""
    commande_test_relecteur: str = ""
    regles: tuple[Path, ...] = ()  # toujours données au codeur
    regles_erreurs: tuple[Path, ...] = ()  # données seulement après un échec

    def source_tests(self, numero: int) -> Path:
        return Path(self.tests.format(numero=numero))


def lire_projet(chemin: Path) -> Projet:
    try:
        brut = tomllib.loads(chemin.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as erreur:
        raise Refus(f"Projet illisible : {erreur}") from erreur

    if inconnues := brut.keys() - {*_TEXTES, *_FACULTATIFS, *_LISTES, "minutes"}:
        raise Refus(f"Projet : réglage inconnu « {min(inconnues)} »")
    for nom in (*_TEXTES, "controles"):
        if not brut.get(nom):
            raise Refus(f"Projet : réglage « {nom} » manquant")
    for nom in (*_TEXTES, *_FACULTATIFS):
        if not isinstance(brut.get(nom, ""), str):
            raise Refus(f"Projet : « {nom} » doit être un texte")
    if bool(brut.get("test_relecteur")) != bool(brut.get("commande_test_relecteur")):
        raise Refus("Projet : test_relecteur et commande_test_relecteur vont ensemble")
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
    commande_test = brut.get("commande_test_relecteur", "").replace("{python}", python)

    base = chemin.resolve().parent
    depot = base / brut["depot"]
    if not depot.is_dir():
        raise Refus(f"Projet : dossier introuvable {depot}")
    regles = {
        nom: tuple(base / x for x in brut.pop(nom, ())) for nom in ("regles", "regles_erreurs")
    }
    for chemin_regles in (*regles["regles"], *regles["regles_erreurs"]):
        if not chemin_regles.is_file():
            raise Refus(f"Projet : règles introuvables {chemin_regles}")
    return Projet(
        depot=depot,
        tests=str(base / brut["tests"]),
        destination_tests=brut["destination_tests"],
        modele=brut["modele"],
        minutes=minutes,
        test_relecteur=brut.get("test_relecteur", ""),
        commande_test_relecteur=commande_test,
        **{nom: tuple(brut.get(nom, ())) for nom in _LISTES if nom not in regles},
        **regles,
    )
