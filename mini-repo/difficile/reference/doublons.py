"""Recherche des opérations saisies deux fois."""

from collections import defaultdict
from collections.abc import Sequence

from depenses.operation import Operation

ECART_MAX = 3  # jours


def trouver_doublons(operations: Sequence[Operation]) -> list[tuple[int, int]]:
    """Paires de positions (i, j), avec i < j, dans l'ordre croissant.

    Deux opérations sont en double si elles ont le même montant, le même libellé sans tenir
    compte des majuscules ni des blancs autour, et au plus ECART_MAX jours d'écart.
    """
    groupes: dict[tuple[int, str], list[tuple[int, int]]] = defaultdict(list)
    for position, o in enumerate(operations):
        cle = (o.montant, o.libelle.strip().casefold())
        groupes[cle].append((o.jour.toordinal(), position))

    paires = []
    for groupe in groupes.values():
        groupe.sort()
        for rang, (jour, i) in enumerate(groupe):
            # Triés par jour : on s'arrête dès que l'écart est trop grand.
            for suivant in range(rang + 1, len(groupe)):
                autre_jour, j = groupe[suivant]
                if autre_jour - jour > ECART_MAX:
                    break
                paires.append((min(i, j), max(i, j)))
    return sorted(paires)
