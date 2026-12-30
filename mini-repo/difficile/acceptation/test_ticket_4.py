import ast
from datetime import date
from pathlib import Path

import depenses.budget
from depenses.budget import Depassement, trouver_depassements
from depenses.operation import Operation


def depense(categorie: str, montant: int, jour: int = 5, compte: str = "principal") -> Operation:
    return Operation(date(2026, 1, jour), "x", categorie, montant, compte)


def test_exemple() -> None:
    operations = [
        depense("courses", -30_000),
        depense("courses", -15_000, 31),
        depense("loisirs", -8_000),
        depense("maison", -80_000),
    ]
    budgets = {"courses": 40_000, "loisirs": 5_000, "maison": 80_000}
    assert trouver_depassements(operations, budgets, 2026, 1) == [
        Depassement("courses", 40_000, 45_000),
        Depassement("loisirs", 5_000, 8_000),
    ]


def test_remboursement_deduit() -> None:
    operations = [depense("santé", -6_000), depense("santé", 2_000)]
    assert trouver_depassements(operations, {"santé": 4_000}, 2026, 1) == []
    assert trouver_depassements(operations, {"santé": 3_999}, 2026, 1) == [
        Depassement("santé", 3_999, 4_000)
    ]


def test_ce_qui_n_est_pas_un_depassement() -> None:
    operations = [depense("sans budget", -100), depense("revenus", 100)]
    assert trouver_depassements(operations, {"revenus": 0, "voyages": 0}, 2026, 1) == []


def test_autre_mois_et_autre_compte() -> None:
    fevrier = Operation(date(2026, 2, 1), "x", "courses", -100)
    operations = [fevrier, depense("courses", -100, compte="livret"), depense("courses", -20)]
    budgets = {"courses": 10}
    assert trouver_depassements(operations, budgets, 2026, 1)[0].depense == 120
    assert trouver_depassements(operations, budgets, 2026, 1, compte="principal")[0].depense == 20


def test_ordre_a_egalite() -> None:
    operations = [depense(x, -200) for x in ("b", "c", "a")]
    resultat = trouver_depassements(operations, {"a": 100, "b": 100, "c": 0}, 2026, 1)
    assert [d.categorie for d in resultat] == ["c", "a", "b"]


def test_fonctions_existantes_reutilisees() -> None:
    code = ast.parse(Path(depenses.budget.__file__).read_text(encoding="utf-8"))
    noms = {n.id for n in ast.walk(code) if isinstance(n, ast.Name)}
    noms |= {n.attr for n in ast.walk(code) if isinstance(n, ast.Attribute)}
    assert {"totaux_par_categorie", "operations_entre"} <= noms
