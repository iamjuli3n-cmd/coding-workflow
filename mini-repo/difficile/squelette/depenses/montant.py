"""Lecture et écriture des montants à la française."""

import re

_MONTANT = re.compile(r"(-?)([0-9]+)(?:,([0-9]{1,2}))?")


class MontantInvalide(ValueError):
    pass


def lire_montant(texte: str) -> int:
    lu = _MONTANT.fullmatch(texte.strip())
    if lu is None:
        raise MontantInvalide(texte)
    centimes = int(lu[2]) * 100 + int((lu[3] or "").ljust(2, "0"))
    return -centimes if lu[1] else centimes


def ecrire_montant(centimes: int) -> str:
    """Forme relue par `lire_montant` : « -1234,50 »."""
    euros, reste = divmod(abs(centimes), 100)
    return f"{'-' if centimes < 0 else ''}{euros},{reste:02}"


def afficher_montant(centimes: int) -> str:
    """Forme lisible : « -1 234,50 € »."""
    euros, reste = divmod(abs(centimes), 100)
    milliers = f"{euros:,}".replace(",", " ")
    return f"{'-' if centimes < 0 else ''}{milliers},{reste:02} €"
