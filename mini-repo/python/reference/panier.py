"""Total d'un panier."""

from collections.abc import Sequence
from dataclasses import dataclass

from panier import MONTANT_MAX
from panier.ligne import ErreurLigne, Ligne, total_ligne
from panier.prix import ErreurPrix, lire_prix
from panier.remise import appliquer_remise


@dataclass(frozen=True)
class Article:
    prix: str
    quantite: int


class ErreurArticle(ValueError):
    def __init__(self, article: int, erreur: ErreurPrix | ErreurLigne) -> None:
        super().__init__(article, erreur)
        self.article = article
        self.erreur = erreur


class PanierTropGrand(ValueError):
    pass


def total_panier(articles: Sequence[Article], remise: int) -> int:
    somme = 0
    for position, article in enumerate(articles):
        try:
            prix = lire_prix(article.prix)
            total = total_ligne(Ligne(prix, article.quantite))
        except (ErreurPrix, ErreurLigne) as erreur:
            raise ErreurArticle(position, erreur) from erreur
        somme += total
        if somme > MONTANT_MAX:
            raise PanierTropGrand
    return appliquer_remise(somme, remise)
