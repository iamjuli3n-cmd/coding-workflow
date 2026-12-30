"""Lecture et écriture d'un relevé, en texte séparé par des points-virgules."""

from collections.abc import Iterable
from datetime import date

from depenses.montant import ecrire_montant, lire_montant
from depenses.operation import COMPTE_PRINCIPAL, Operation

ENTETE = "jour;libelle;categorie;montant;compte"
ANCIEN_ENTETE = "jour;libelle;categorie;montant"


class FichierInvalide(ValueError):
    def __init__(self, ligne: int) -> None:
        super().__init__(f"ligne {ligne} invalide")
        self.ligne = ligne


def lire_operations(texte: str) -> list[Operation]:
    lignes = texte.splitlines()
    if not lignes or lignes[0] not in (ENTETE, ANCIEN_ENTETE):
        raise FichierInvalide(1)
    colonnes = lignes[0].count(";") + 1
    return [
        _lire_ligne(numero, ligne, colonnes)
        for numero, ligne in enumerate(lignes[1:], 2)
        if ligne.strip()
    ]


def _lire_ligne(numero: int, ligne: str, colonnes: int) -> Operation:
    champs = ligne.split(";")
    if len(champs) != colonnes:
        raise FichierInvalide(numero)
    jour, libelle, categorie, montant = champs[:4]
    compte = "".join(champs[4:]).strip() or COMPTE_PRINCIPAL
    try:
        return Operation(
            date.fromisoformat(jour), libelle, categorie, lire_montant(montant), compte
        )
    except ValueError as erreur:
        raise FichierInvalide(numero) from erreur


def ecrire_operations(operations: Iterable[Operation]) -> str:
    lignes = [ENTETE]
    lignes += [
        ";".join((o.jour.isoformat(), o.libelle, o.categorie, ecrire_montant(o.montant), o.compte))
        for o in operations
    ]
    return "\n".join(lignes) + "\n"
