"""Remise en pourcentage."""


class PourcentageInvalide(ValueError):
    pass


def appliquer_remise(montant: int, pourcentage: int) -> int:
    if not 0 <= pourcentage <= 100:
        raise PourcentageInvalide
    remise = (montant * pourcentage + 50) // 100
    return montant - remise
