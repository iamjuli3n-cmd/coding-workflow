import pytest

from panier import MONTANT_MAX
from panier.prix import ErreurPrix, PrixMalForme, PrixTropGrand, PrixVide, lire_prix


@pytest.mark.parametrize(
    ("texte", "centimes"),
    [
        ("12", 1200),
        ("12,5", 1250),
        ("12,50", 1250),
        ("12,05", 1205),
        ("0", 0),
        ("007", 700),
        ("0" * 5000 + "1,20", 120),
        (" 007 ", 700),
        ("\t3,20\n", 320),
    ],
)
def test_prix_acceptes(texte: str, centimes: int) -> None:
    assert lire_prix(texte) == centimes


@pytest.mark.parametrize("texte", ["", " ", "\t\n"])
def test_texte_vide(texte: str) -> None:
    with pytest.raises(PrixVide):
        lire_prix(texte)


FORMES = [
    "12.50",
    "12,",
    ",50",
    ",",
    "1,234",
    "1,2,3",
    "-3",
    "+3",
    "3,-5",
    "5 €",
    "abc",
    "1a",
    "1,a",
    "1_000",
]
BLANCS = ["1 000", "12 ,50", "12, 50", "12,5 0"]
# Chiffres arabes orientaux et exposants : des chiffres pour Python, pas pour le ticket.
ALPHABETS = ["\u0661\u0662", "1,\u0665", "1\u00b2", "1,\u00b2"]


@pytest.mark.parametrize("texte", [*FORMES, *BLANCS, *ALPHABETS])
def test_prix_mal_formes(texte: str) -> None:
    with pytest.raises(PrixMalForme):
        lire_prix(texte)


def test_plus_grand_prix() -> None:
    assert lire_prix("1000000,00") == MONTANT_MAX
    for texte in ("1000000,01", "1000001", "9" * 5000):
        with pytest.raises(PrixTropGrand):
            lire_prix(texte)


@pytest.mark.parametrize("texte", ["99999999999,", "99999999999,123"])
def test_mal_forme_passe_avant_trop_grand(texte: str) -> None:
    with pytest.raises(PrixMalForme):
        lire_prix(texte)


def test_famille_d_erreurs() -> None:
    assert issubclass(ErreurPrix, ValueError)
    assert all(issubclass(x, ErreurPrix) for x in (PrixVide, PrixMalForme, PrixTropGrand))
