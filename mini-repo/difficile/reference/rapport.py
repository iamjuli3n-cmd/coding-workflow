"""Totaux et rapports."""

from collections.abc import Iterable
from datetime import date

from depenses.montant import afficher_montant
from depenses.operation import Operation
from depenses.periode import bornes_du_mois, operations_entre


def totaux_par_categorie(operations: Iterable[Operation]) -> dict[str, int]:
    """Total de chaque catégorie, par ordre alphabétique."""
    totaux: dict[str, int] = {}
    for operation in operations:
        totaux[operation.categorie] = totaux.get(operation.categorie, 0) + operation.montant
    return dict(sorted(totaux.items()))


def rapport_du_mois(
    operations: Iterable[Operation], annee: int, mois: int, compte: str | None = None
) -> str:
    if compte is not None:
        operations = [o for o in operations if o.compte == compte]
    totaux = totaux_par_categorie(operations_entre(operations, *bornes_du_mois(annee, mois)))
    titre = f"Rapport {mois:02}/{annee}"
    lignes = [titre if compte is None else f"{titre}, compte {compte}"]
    lignes += [f"{categorie} : {afficher_montant(total)}" for categorie, total in totaux.items()]
    lignes.append(f"Total : {afficher_montant(sum(totaux.values()))}")
    return "\n".join(lignes)


def total_de_l_annee(operations: Iterable[Operation], annee: int) -> int:
    retenues = operations_entre(operations, date(annee, 1, 1), date(annee, 12, 31))
    return sum(o.montant for o in retenues)
