from datetime import date

import pytest

from depenses.operation import Operation
from depenses.periode import operations_entre
from depenses.rapport import rapport_du_mois, total_de_l_annee


def operation(annee: int, mois: int, jour: int, montant: int = -100) -> Operation:
    return Operation(date(annee, mois, jour), "x", "maison", montant)


@pytest.mark.parametrize(
    ("annee", "mois", "dernier"), [(2026, 1, 31), (2028, 2, 29), (2026, 4, 30)]
)
def test_dernier_jour_du_mois_compte(annee: int, mois: int, dernier: int) -> None:
    rapport = rapport_du_mois([operation(annee, mois, dernier, -80_000)], annee, mois)
    assert "maison : -800,00 €" in rapport


def test_mois_voisins_exclus() -> None:
    operations = [operation(2025, 12, 31), operation(2026, 1, 1), operation(2026, 2, 1)]
    assert "Total : -1,00 €" in rapport_du_mois(operations, 2026, 1)


def test_annee_complete() -> None:
    dates = [(2025, 12, 31), (2026, 1, 1), (2026, 12, 31), (2027, 1, 1)]
    assert total_de_l_annee([operation(*x) for x in dates], 2026) == -200


def test_periode_d_un_seul_jour() -> None:
    operations = [operation(2026, 3, jour) for jour in (4, 5, 6)]
    jour = date(2026, 3, 5)
    assert operations_entre(operations, jour, jour) == [operations[1]]
