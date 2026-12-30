"""Frais de livraison. Une des deux lectures possibles du ticket 5, volontairement ambigu."""

FRAIS = 490
SEUIL_OFFERT = 5000


def total_avec_livraison(total_avant_remise: int, total_apres_remise: int) -> int:
    if total_avant_remise >= SEUIL_OFFERT:
        return total_apres_remise
    return total_apres_remise + FRAIS
