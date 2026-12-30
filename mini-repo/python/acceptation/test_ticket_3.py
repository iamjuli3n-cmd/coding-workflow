import pytest

from panier.remise import PourcentageInvalide, appliquer_remise

GRAND = 9_007_199_254_740_993  # un nombre à virgule perdrait le dernier chiffre


@pytest.mark.parametrize(
    ("montant", "pourcentage", "resultat"),
    [
        (1000, 10, 900),
        (2000, 25, 1500),
        (999, 10, 899),  # remise de 99,9
        (1, 49, 1),  # remise de 0,49
        (101, 1, 100),  # remise de 1,01
        (333, 50, 166),  # remise de 166,5
        (1, 50, 0),  # remise de 0,5
        (50, 1, 49),  # remise de 0,5
        (GRAND, 0, GRAND),
        (GRAND, 100, 0),
        (1_000_000_000_000_000_001, 10, 900_000_000_000_000_001),
    ],
)
def test_remises(montant: int, pourcentage: int, resultat: int) -> None:
    assert appliquer_remise(montant, pourcentage) == resultat


@pytest.mark.parametrize("montant", [0, 1, 999])
def test_zero_et_cent_pour_cent(montant: int) -> None:
    assert appliquer_remise(montant, 0) == montant
    assert appliquer_remise(montant, 100) == 0


@pytest.mark.parametrize(("montant", "pourcentage"), [(1000, 101), (1000, -1), (0, 101)])
def test_pourcentage_invalide(montant: int, pourcentage: int) -> None:
    with pytest.raises(PourcentageInvalide):
        appliquer_remise(montant, pourcentage)


def test_type_de_l_erreur() -> None:
    assert issubclass(PourcentageInvalide, ValueError)
