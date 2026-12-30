import random
from datetime import date, timedelta
from time import perf_counter

from depenses.doublons import trouver_doublons
from depenses.operation import Operation

DEBUT = date(2000, 1, 1)


def operation(jour: int, libelle: str = "Café", montant: int = -250) -> Operation:
    return Operation(DEBUT + timedelta(days=jour), libelle, "loisirs", montant)


def reference(operations: list[Operation]) -> list[tuple[int, int]]:
    """La définition, appliquée à toutes les paires."""
    return [
        (i, j)
        for i, a in enumerate(operations)
        for j, b in enumerate(operations)
        if i < j
        and a.montant == b.montant
        and a.libelle.strip().casefold() == b.libelle.strip().casefold()
        and abs((a.jour - b.jour).days) <= 3
    ]


def test_meme_resultat_qu_avant() -> None:
    hasard = random.Random(0)
    for _ in range(20):
        operations = [
            operation(hasard.randrange(25), hasard.choice(["Café", " CAFÉ", "Pain"]), montant)
            for montant in hasard.choices([-250, -100, 250], k=60)
        ]
        assert trouver_doublons(operations) == reference(operations)


def test_vide() -> None:
    assert trouver_doublons([]) == []


def test_vingt_mille_operations_differentes() -> None:
    operations = [operation(n % 3000, f"achat {n}") for n in range(20_000)]
    debut = perf_counter()
    assert trouver_doublons(operations) == []
    assert perf_counter() - debut < 2


def test_vingt_mille_operations_identiques_sauf_la_date() -> None:
    operations = [operation(n * 2) for n in range(20_000)]
    debut = perf_counter()
    assert trouver_doublons(operations) == [(n, n + 1) for n in range(19_999)]
    assert perf_counter() - debut < 2
