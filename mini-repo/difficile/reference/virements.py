"""Recherche des virements entre deux comptes de l'utilisateur."""

from collections import defaultdict, deque
from collections.abc import Sequence

from depenses.operation import Operation

DELAI_MAX = 3  # jours


def trouver_virements(operations: Sequence[Operation]) -> list[tuple[int, int]]:
    ordre = sorted(range(len(operations)), key=lambda i: (operations[i].jour, i))
    # Entrées en attente, par montant puis par compte, de la plus ancienne à la plus récente.
    entrees: dict[int, dict[str, deque[int]]] = defaultdict(lambda: defaultdict(deque))
    for i in ordre:
        if operations[i].montant > 0:
            entrees[operations[i].montant][operations[i].compte].append(i)

    virements = []
    for i in ordre:
        sortie = operations[i]
        if sortie.montant >= 0:
            continue
        candidates = []
        for compte, file in entrees[-sortie.montant].items():
            # Les sorties avancent dans le temps : une entrée trop ancienne ne servira plus.
            while file and operations[file[0]].jour < sortie.jour:
                file.popleft()
            if compte == sortie.compte or not file:
                continue
            if (operations[file[0]].jour - sortie.jour).days <= DELAI_MAX:
                candidates.append((operations[file[0]].jour, file[0], file))
        if candidates:
            _, j, file = min(candidates, key=lambda c: c[:2])
            file.popleft()
            virements.append((i, j))
    return sorted(virements)
