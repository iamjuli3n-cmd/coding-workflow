from datetime import date

import pytest

from depenses.doublons import trouver_doublons
from depenses.fichier import FichierInvalide, ecrire_operations, lire_operations
from depenses.montant import MontantInvalide, afficher_montant, ecrire_montant, lire_montant
from depenses.operation import Operation
from depenses.rapport import rapport_du_mois, total_de_l_annee

RELEVE = """jour;libelle;categorie;montant
2026-01-05;Boulangerie;courses;-12,50
2026-01-10;Salaire;revenus;1850
2026-01-12;Marché;courses;-30,2
2026-02-03;Cinéma;loisirs;-9,00
"""


def test_montants() -> None:
    assert [lire_montant(x) for x in ("12,5", "-3", " 0,05 ")] == [1250, -300, 5]
    assert ecrire_montant(-123450) == "-1234,50"
    assert afficher_montant(-123450) == "-1 234,50 €"
    with pytest.raises(MontantInvalide):
        lire_montant("12.50")


def test_relecture_de_ce_qui_est_ecrit() -> None:
    operations = lire_operations(RELEVE)
    assert lire_operations(ecrire_operations(operations)) == operations


@pytest.mark.parametrize("ligne", ["2026-01-05;a;b", "2026-13-05;a;b;1", "2026-01-05;a;b;x"])
def test_ligne_invalide(ligne: str) -> None:
    with pytest.raises(FichierInvalide) as recue:
        lire_operations(RELEVE + ligne)
    assert recue.value.ligne == 6


def test_rapport() -> None:
    operations = lire_operations(RELEVE)
    assert rapport_du_mois(operations, 2026, 1).splitlines() == [
        "Rapport 01/2026",
        "courses : -42,70 €",
        "revenus : 1 850,00 €",
        "Total : 1 807,30 €",
    ]
    assert total_de_l_annee(operations, 2026) == 179_830


def test_doublons() -> None:
    a = Operation(date(2026, 1, 5), "Café", "loisirs", -250)
    b = Operation(date(2026, 1, 8), " CAFÉ ", "loisirs", -250)
    c = Operation(date(2026, 1, 9), "Café", "loisirs", -250)
    assert trouver_doublons([a, b, c]) == [(0, 1), (1, 2)]
