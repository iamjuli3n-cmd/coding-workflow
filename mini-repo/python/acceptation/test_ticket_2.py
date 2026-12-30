import pytest

from panier import MONTANT_MAX
from panier.ligne import ErreurLigne, Ligne, LigneTropGrande, QuantiteInvalide, total_ligne


@pytest.mark.parametrize(
    ("prix", "quantite", "total"),
    [
        (1250, 3, 3750),
        (1250, 1, 1250),
        (0, 5, 0),
        (MONTANT_MAX, 1, MONTANT_MAX),
        (MONTANT_MAX // 4, 4, MONTANT_MAX),
        (1, 99_999_999, 99_999_999),
    ],
)
def test_totaux(prix: int, quantite: int, total: int) -> None:
    assert total_ligne(Ligne(prix, quantite)) == total


@pytest.mark.parametrize("prix", [0, 1250, MONTANT_MAX])
@pytest.mark.parametrize("quantite", [0, -1])
def test_quantite_invalide(prix: int, quantite: int) -> None:
    with pytest.raises(QuantiteInvalide):
        total_ligne(Ligne(prix, quantite))


@pytest.mark.parametrize(("prix", "quantite"), [(MONTANT_MAX // 4 + 1, 4), (MONTANT_MAX, 2)])
def test_trop_grand(prix: int, quantite: int) -> None:
    with pytest.raises(LigneTropGrande):
        total_ligne(Ligne(prix, quantite))


def test_types() -> None:
    assert Ligne(prix_unitaire=1, quantite=2) == Ligne(1, 2)
    assert issubclass(ErreurLigne, ValueError)
    assert all(issubclass(x, ErreurLigne) for x in (QuantiteInvalide, LigneTropGrande))
