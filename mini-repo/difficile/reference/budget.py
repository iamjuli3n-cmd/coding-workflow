"""Comparaison des dépenses d'un mois à un budget."""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from depenses.operation import Operation
from depenses.periode import bornes_du_mois, operations_entre
from depenses.rapport import totaux_par_categorie


@dataclass(frozen=True)
class Depassement:
    categorie: str
    budget: int
    depense: int


def trouver_depassements(
    operations: Iterable[Operation],
    budgets: Mapping[str, int],
    annee: int,
    mois: int,
    compte: str | None = None,
) -> list[Depassement]:
    retenues = [o for o in operations if compte is None or o.compte == compte]
    totaux = totaux_par_categorie(operations_entre(retenues, *bornes_du_mois(annee, mois)))
    depassements = [
        Depassement(categorie, budgets[categorie], -total)
        for categorie, total in totaux.items()
        if categorie in budgets and -total > budgets[categorie]
    ]
    return sorted(depassements, key=lambda d: (d.budget - d.depense, d.categorie))
