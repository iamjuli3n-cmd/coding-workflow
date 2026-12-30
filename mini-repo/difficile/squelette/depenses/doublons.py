"""Recherche des opérations saisies deux fois."""

from collections.abc import Sequence

from depenses.operation import Operation

ECART_MAX = 3  # jours


def trouver_doublons(operations: Sequence[Operation]) -> list[tuple[int, int]]:
    """Paires de positions (i, j), avec i < j, dans l'ordre croissant.

    Deux opérations sont en double si elles ont le même montant, le même libellé sans tenir
    compte des majuscules ni des blancs autour, et au plus ECART_MAX jours d'écart.
    """
    paires = []
    for i, a in enumerate(operations):
        for j in range(i + 1, len(operations)):
            b = operations[j]
            if (
                a.montant == b.montant
                and a.libelle.strip().casefold() == b.libelle.strip().casefold()
                and abs((a.jour - b.jour).days) <= ECART_MAX
            ):
                paires.append((i, j))
    return paires
