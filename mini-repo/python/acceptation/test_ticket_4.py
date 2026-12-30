import pytest

from panier import MONTANT_MAX
from panier.ligne import LigneTropGrande, QuantiteInvalide
from panier.panier import Article, ErreurArticle, PanierTropGrand, total_panier
from panier.prix import PrixMalForme, PrixVide
from panier.remise import PourcentageInvalide

MAXIMUM = "1000000,00"
Saisie = list[tuple[str, int]]


def total(articles: Saisie, remise: int = 0) -> int:
    return total_panier([Article(prix, quantite) for prix, quantite in articles], remise)


def test_somme_puis_remise() -> None:
    articles = [("12,50", 2), ("3,33", 1)]
    assert [total(articles, remise) for remise in (0, 10, 100)] == [2833, 2550, 0]


def test_remise_appliquee_une_seule_fois_sur_la_somme() -> None:
    assert total([("0,05", 1), ("0,05", 1)], 10) == 9


def test_panier_vide() -> None:
    assert total([], 10) == 0
    with pytest.raises(PourcentageInvalide):
        total([], 101)


@pytest.mark.parametrize(
    ("articles", "position", "erreur"),
    [
        ([("2,00", 1), ("abc", 0)], 1, PrixMalForme),
        ([("1,00", 0), ("abc", 1)], 0, QuantiteInvalide),
        ([("1,00", 1), ("", 1), ("abc", 1)], 1, PrixVide),
        ([("1", 1), (MAXIMUM, 2)], 1, LigneTropGrande),
    ],
)
def test_premiere_erreur(articles: Saisie, position: int, erreur: type[Exception]) -> None:
    # 101 % : le pourcentage est vérifié en dernier.
    with pytest.raises(ErreurArticle) as recue:
        total(articles, 101)
    assert recue.value.article == position
    assert isinstance(recue.value.erreur, erreur)


def test_panier_trop_grand() -> None:
    assert total([(MAXIMUM, 1)]) == MONTANT_MAX
    # Le dépassement est rencontré avant l'article suivant et avant la remise.
    for articles in ([(MAXIMUM, 1), ("0,01", 1)], [(MAXIMUM, 1), ("0,01", 1), ("abc", 1)]):
        with pytest.raises(PanierTropGrand):
            total(articles, 101)
