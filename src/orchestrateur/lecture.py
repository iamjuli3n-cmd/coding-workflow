"""Lecture des tickets Markdown. Un ticket incomplet est refusé."""

import re
import unicodedata
from pathlib import Path

from orchestrateur.modele import Refus, Ticket

RUBRIQUES = (
    "Objectif",
    "Comportement attendu",
    "Exemples",
    "Signatures imposées",
    "Scénarios de test",
    "Fichiers à lire en premier",
    "Fichiers ou zones interdits",
    "Hors périmètre",
    "Dépendances",
    "Règles de code",
    "Bibliothèques autorisées",
)

_TITRE = re.compile(r"# (\d+) : (.+)")
_FEATURE = re.compile(r"Feature : (.+)")
_DEPENDANCE = re.compile(r"- #(\d+)(?:\s.*)?")


def lire_ticket(chemin: Path) -> Ticket:
    try:
        texte = unicodedata.normalize("NFC", chemin.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError) as erreur:
        raise Refus(f"{chemin.name} illisible : {erreur}") from erreur
    return analyser_ticket(texte, chemin.name)


def analyser_ticket(texte: str, source: str) -> Ticket:
    lignes = texte.strip().splitlines()
    titre = _TITRE.fullmatch(lignes[0].strip()) if lignes else None
    if titre is None:
        raise Refus(f"{source} refusé : la première ligne doit être « # <numéro> : <titre> »")
    numero = int(titre[1])
    nom = f"Ticket {numero}"

    entete, rubriques = _separer_rubriques(lignes[1:], nom)
    feature = next((m[1].strip() for x in entete if (m := _FEATURE.fullmatch(x.strip()))), None)
    if feature is None:
        raise Refus(f"{nom} refusé : ligne « Feature : <nom> » manquante")
    for rubrique in RUBRIQUES:
        if rubrique not in rubriques:
            raise Refus(f"{nom} refusé : rubrique « {rubrique} » manquante")
        if not rubriques[rubrique]:
            raise Refus(f"{nom} refusé : rubrique « {rubrique} » vide")

    dependances = _lire_dependances(rubriques["Dépendances"], nom)
    return Ticket(numero, titre[2].strip(), feature, dependances, rubriques)


def ecrire_ticket(ticket: Ticket) -> str:
    """Le texte du ticket, tel que l'agent le lit."""
    rubriques = (f"## {nom}\n\n{contenu}\n" for nom, contenu in ticket.rubriques.items())
    entete = f"# {ticket.numero} : {ticket.titre}\n\nFeature : {ticket.feature}\n"
    return "\n".join([entete, *rubriques])


def lire_dossier(dossier: Path) -> list[Ticket]:
    """Lit tous les fichiers .md du dossier, triés par numéro de ticket."""
    return [ticket for ticket, _ in lire_fichiers(dossier)]


def lire_fichiers(dossier: Path) -> list[tuple[Ticket, Path]]:
    chemins = sorted(dossier.glob("*.md"))
    if not chemins:
        raise Refus(f"Aucun ticket dans {dossier}")
    lus: dict[int, tuple[Ticket, Path]] = {}
    erreurs: list[str] = []
    for chemin in chemins:
        try:
            ticket = lire_ticket(chemin)
        except Refus as refus:
            erreurs.append(str(refus))
            continue
        if ticket.numero in lus:
            autre = lus[ticket.numero][1].name
            erreurs.append(f"Ticket {ticket.numero} en double : {autre} et {chemin.name}")
        lus[ticket.numero] = (ticket, chemin)
    if erreurs:
        raise Refus("\n".join(erreurs))
    return [lus[numero] for numero in sorted(lus)]


def _separer_rubriques(lignes: list[str], nom: str) -> tuple[list[str], dict[str, str]]:
    entete: list[str] = []
    contenus: dict[str, list[str]] = {}
    courante = entete
    dans_code = False
    for ligne in lignes:
        if ligne.lstrip().startswith("```"):
            dans_code = not dans_code
        # Un « ## » dans un bloc de code n'est pas une rubrique.
        if ligne.startswith("## ") and not dans_code:
            rubrique = ligne[3:].strip()
            if rubrique in contenus:
                raise Refus(f"{nom} refusé : rubrique « {rubrique} » en double")
            courante = contenus[rubrique] = []
        else:
            courante.append(ligne)
    return entete, {cle: "\n".join(contenu).strip() for cle, contenu in contenus.items()}


def _lire_dependances(texte: str, nom: str) -> tuple[int, ...]:
    if texte.rstrip(".") == "Aucune":
        return ()
    numeros: list[int] = []
    for ligne in filter(None, (x.strip() for x in texte.splitlines())):
        trouve = _DEPENDANCE.fullmatch(ligne)
        if trouve is None:
            raise Refus(
                f"{nom} refusé : dépendance illisible « {ligne} », "
                "attendu « Aucune » ou « - #<numéro> »"
            )
        numeros.append(int(trouve[1]))
    return tuple(dict.fromkeys(numeros))
