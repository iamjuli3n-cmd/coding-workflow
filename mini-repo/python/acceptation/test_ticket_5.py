import pytest

from panier.livraison import total_avec_livraison


@pytest.mark.parametrize(
    ("avant", "apres", "a_payer"),
    [
        (6000, 5500, 5500),
        (5000, 5000, 5000),
        (4999, 4999, 5489),
        (3000, 2700, 3190),
        (0, 0, 490),
    ],
)
def test_total_a_payer(avant: int, apres: int, a_payer: int) -> None:
    assert total_avec_livraison(avant, apres) == a_payer
