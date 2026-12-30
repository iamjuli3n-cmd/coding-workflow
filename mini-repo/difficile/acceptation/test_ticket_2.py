from datetime import date

import pytest

from depenses.fichier import FichierInvalide, ecrire_operations, lire_operations
from depenses.operation import Operation
from depenses.rapport import rapport_du_mois

ANCIEN = "jour;libelle;categorie;montant\n"
NOUVEAU = "jour;libelle;categorie;montant;compte\n"


def test_compte_par_defaut() -> None:
    assert Operation(date(2026, 1, 5), "x", "y", -1).compte == "principal"
    [ancienne] = lire_operations(ANCIEN + "2026-01-05;x;y;-1")
    assert ancienne.compte == "principal"


def test_lecture_du_compte() -> None:
    texte = NOUVEAU + "2026-01-05;x;y;-1;livret\n2026-01-05;x;y;-1;\n2026-01-05;x;y;-1; livret \n"
    assert [o.compte for o in lire_operations(texte)] == ["livret", "principal", "livret"]


@pytest.mark.parametrize(
    "texte", [ANCIEN + "2026-01-05;x;y;-1;livret", NOUVEAU + "2026-01-05;x;y;-1"]
)
def test_colonnes_et_entete_d_accord(texte: str) -> None:
    with pytest.raises(FichierInvalide) as recue:
        lire_operations(texte)
    assert recue.value.ligne == 2


def test_ecriture_toujours_au_nouveau_format() -> None:
    operations = [
        Operation(date(2026, 1, 5), "x", "y", -150, "livret"),
        Operation(date(2026, 1, 6), "x", "y", 200),
    ]
    texte = ecrire_operations(operations)
    assert texte == NOUVEAU + "2026-01-05;x;y;-1,50;livret\n2026-01-06;x;y;2,00;principal\n"
    assert lire_operations(texte) == operations


def test_rapport_d_un_compte() -> None:
    operations = [
        Operation(date(2026, 1, 5), "x", "courses", -100),
        Operation(date(2026, 1, 6), "x", "épargne", 500, "livret"),
    ]
    assert rapport_du_mois(operations, 2026, 1, compte="livret").splitlines() == [
        "Rapport 01/2026, compte livret",
        "épargne : 5,00 €",
        "Total : 5,00 €",
    ]
    assert rapport_du_mois(operations, 2026, 1).splitlines()[0] == "Rapport 01/2026"
    assert "Total : 4,00 €" in rapport_du_mois(operations, 2026, 1)
    assert "Total : 0,00 €" in rapport_du_mois(operations, 2026, 1, "inconnu")
