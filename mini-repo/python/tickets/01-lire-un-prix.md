# 1 : Lire un prix

Feature : panier

## Objectif

Convertir un prix écrit à la française en un nombre de centimes. Le code va dans `panier/prix.py`.

## Comportement attendu

- Un prix est composé d'au moins un chiffre, puis éventuellement d'une virgule suivie d'un ou deux chiffres.
- Un seul chiffre après la virgule compte pour des dizaines de centimes.
- Seuls les chiffres de `0` à `9` sont acceptés. Les zéros en tête sont acceptés.
- Les blancs au début et à la fin sont ignorés, au sens de `str.strip`. Ailleurs, ils sont refusés.
- Texte vide ou fait seulement de blancs → `PrixVide`.
- Tout autre texte mal formé → `PrixMalForme`, même si le nombre est aussi trop grand.
- Prix bien formé au-dessus de `MONTANT_MAX` → `PrixTropGrand`, quelle que soit la longueur du texte.

## Exemples

| Entrée | Résultat |
|---|---|
| `"12,50"` | `1250` |
| `"12,5"` | `1250` |
| `" 007 "` | `700` |
| `""` | lève `PrixVide` |
| `"12.50"`, `"12,"`, `",50"`, `"1,234"`, `"-3"`, `"5 €"`, `"1 000"` | lève `PrixMalForme` |
| `"1000000,00"` | `100000000` |
| `"1000000,01"` | lève `PrixTropGrand` |

## Signatures imposées

```python
class ErreurPrix(ValueError): ...
class PrixVide(ErreurPrix): ...
class PrixMalForme(ErreurPrix): ...
class PrixTropGrand(ErreurPrix): ...

def lire_prix(texte: str) -> int: ...
```

## Scénarios de test

- Avec zéro, un et deux chiffres après la virgule
- Blancs autour, blancs au milieu, texte vide
- Chaque forme refusée du tableau
- Plus grand prix accepté, puis un centime de plus
- Texte de plusieurs milliers de chiffres
- Chiffres d'un autre alphabet refusés

## Fichiers à lire en premier

- `pyproject.toml`
- `panier/__init__.py`

## Fichiers ou zones interdits

À lire librement, mais à ne pas modifier :

- `pyproject.toml` et `panier/__init__.py`
- Le dossier `tests/`
- Les modules des autres tickets

## Hors périmètre

- Symbole monétaire, prix négatif, séparateur de milliers
- Affichage d'un prix

## Dépendances

Aucune

## Règles de code

- `ruff`, `mypy` en mode strict et `pytest` sans erreur
- Pas de `Any`, `cast`, `# type: ignore` ni `# noqa`
- Pas de `float` ni de `Decimal` : les montants sont des `int` en centimes, positifs ou nuls
- Tests unitaires dans `tests_unitaires/test_prix.py`

## Bibliothèques autorisées

Aucune, seulement la bibliothèque standard, et `pytest` pour les tests.
