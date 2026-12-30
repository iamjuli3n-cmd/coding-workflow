from datetime import date, timedelta
from time import perf_counter

import pytest

from depenses.operation import Operation
from depenses.virements import trouver_virements


def operation(jour: int, montant: int, compte: str) -> Operation:
    return Operation(date(2000, 1, 1) + timedelta(days=jour), "x", "y", montant, compte)


@pytest.mark.parametrize(("ecart", "trouve"), [(-1, False), (0, True), (3, True), (4, False)])
def test_delai(ecart: int, trouve: bool) -> None:
    operations = [operation(10, -100, "a"), operation(10 + ecart, 100, "b")]
    assert trouver_virements(operations) == ([(0, 1)] if trouve else [])


def test_montant_et_compte() -> None:
    assert trouver_virements([operation(1, -100, "a"), operation(1, 100, "a")]) == []
    assert trouver_virements([operation(1, -100, "a"), operation(1, 101, "b")]) == []
    assert trouver_virements([operation(1, 0, "a"), operation(1, 0, "b")]) == []
    assert trouver_virements([]) == []


def test_entree_placee_avant_dans_la_liste() -> None:
    assert trouver_virements([operation(2, 100, "b"), operation(1, -100, "a")]) == [(1, 0)]


def test_entree_du_meme_compte_ignoree_mais_gardee_pour_une_autre_sortie() -> None:
    operations = [
        operation(1, -100, "a"),
        operation(1, 100, "a"),
        operation(2, 100, "b"),
        operation(1, -100, "b"),
    ]
    assert trouver_virements(operations) == [(0, 2), (3, 1)]


def test_chaque_operation_sert_une_seule_fois() -> None:
    operations = [operation(1, -100, "a"), operation(1, -100, "a"), operation(2, 100, "b")]
    assert trouver_virements(operations) == [(0, 2)]


def test_la_sortie_la_plus_ancienne_choisit_en_premier() -> None:
    operations = [
        operation(3, -100, "a"),
        operation(5, 100, "b"),
        operation(4, 100, "b"),
        operation(2, -100, "a"),
    ]
    assert trouver_virements(operations) == [(0, 1), (3, 2)]


def test_quarante_mille_operations() -> None:
    operations = []
    for n in range(20_000):
        operations += [operation(n * 5, -100, "a"), operation(n * 5 + 1, 100, "b")]
    debut = perf_counter()
    assert trouver_virements(operations) == [(2 * n, 2 * n + 1) for n in range(20_000)]
    assert perf_counter() - debut < 2
