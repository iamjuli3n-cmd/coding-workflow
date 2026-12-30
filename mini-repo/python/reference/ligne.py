"""Total d'une ligne du panier."""

from dataclasses import dataclass

from panier import MONTANT_MAX


class ErreurLigne(ValueError):
    """Ligne refusée."""


class QuantiteInvalide(ErreurLigne):
    pass


class LigneTropGrande(ErreurLigne):
    pass


@dataclass(frozen=True)
class Ligne:
    prix_unitaire: int
    quantite: int


def total_ligne(ligne: Ligne) -> int:
    if ligne.quantite < 1:
        raise QuantiteInvalide
    total = ligne.prix_unitaire * ligne.quantite
    if total > MONTANT_MAX:
        raise LigneTropGrande
    return total
