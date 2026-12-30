# 4 : Calculer le total du panier

Feature : panier

## Objectif

Calculer le total d'un panier à partir de prix écrits en texte, en réutilisant les modules `prix`, `ligne` et `remise`. Le code va dans `panier/panier.py`.

## Comportement attendu

- Les articles sont traités dans l'ordre. Pour chacun : lire le prix, calculer la ligne, puis l'ajouter à la somme.
- **La remise est appliquée une seule fois, sur la somme**, jamais article par article.
- Une erreur de prix ou de ligne → `ErreurArticle`, avec la position de l'article en partant de 0 et l'erreur d'origine. Seule la première erreur rencontrée est signalée.
- Dès que la somme dépasse `MONTANT_MAX` → `PanierTropGrand`.
- Le pourcentage est vérifié en dernier, y compris pour un panier vide. `PourcentageInvalide` n'est pas transformée.
- Panier vide avec un pourcentage valide → `0`.
- Les fonctions existantes sont appelées, pas recopiées.

## Exemples

| Articles (prix, quantité) | Remise | Résultat |
|---|---|---|
| `("12,50", 2)`, `("3,33", 1)` | 10 | `2550` |
| `("0,05", 1)`, `("0,05", 1)` | 10 | `9` |
| aucun | 10 | `0` |
| aucun | 101 | lève `PourcentageInvalide` |
| `("2,00", 1)`, `("abc", 0)` | 0 | lève `ErreurArticle`, article 1, erreur `PrixMalForme` |
| `("1,00", 0)` | 101 | lève `ErreurArticle`, article 0, erreur `QuantiteInvalide` |
| `("1000000,00", 1)`, `("0,01", 1)` | 0 | lève `PanierTropGrand` |

## Signatures imposées

```python
@dataclass(frozen=True)
class Article:
    prix: str
    quantite: int

class ErreurArticle(ValueError):
    article: int
    erreur: ErreurPrix | ErreurLigne

class PanierTropGrand(ValueError): ...

def total_panier(articles: Sequence[Article], remise: int) -> int: ...
```

## Scénarios de test

- Chaque ligne du tableau
- Deux articles en erreur : seul le premier est signalé
- Remise sur la somme et non par article
- Remise de 100 %

## Fichiers à lire en premier

- `pyproject.toml`
- `panier/__init__.py`
- `panier/prix.py`, `panier/ligne.py`, `panier/remise.py`

## Fichiers ou zones interdits

À lire librement, mais à ne pas modifier :

- `pyproject.toml` et `panier/__init__.py`
- Le dossier `tests/`
- Les modules des autres tickets

## Hors périmètre

- Frais de livraison, taxes
- Modifier les modules existants

## Dépendances

- #1
- #2
- #3

## Règles de code

- `ruff`, `mypy` en mode strict et `pytest` sans erreur
- Pas de `Any`, `cast`, `# type: ignore` ni `# noqa`
- Pas de `float` ni de `Decimal` : les montants sont des `int` en centimes, positifs ou nuls
- Tests unitaires dans `tests_unitaires/test_panier.py`

## Bibliothèques autorisées

Aucune, seulement la bibliothèque standard, et `pytest` pour les tests.
