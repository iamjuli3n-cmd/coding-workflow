"""Lecture d'un prix écrit à la française."""

import re

from panier import MONTANT_MAX

_PRIX = re.compile(r"([0-9]+)(?:,([0-9]{1,2}))?")


class ErreurPrix(ValueError):
    """Prix refusé."""


class PrixVide(ErreurPrix):
    pass


class PrixMalForme(ErreurPrix):
    pass


class PrixTropGrand(ErreurPrix):
    pass


def lire_prix(texte: str) -> int:
    texte = texte.strip()
    if not texte:
        raise PrixVide
    lu = _PRIX.fullmatch(texte)
    if lu is None:
        raise PrixMalForme(texte)
    euros = lu[1].lstrip("0") or "0"
    # Python refuse de convertir un texte de plus de 4300 chiffres.
    if len(euros) > len(str(MONTANT_MAX)):
        raise PrixTropGrand
    total = int(euros) * 100 + int((lu[2] or "").ljust(2, "0"))
    if total > MONTANT_MAX:
        raise PrixTropGrand
    return total
