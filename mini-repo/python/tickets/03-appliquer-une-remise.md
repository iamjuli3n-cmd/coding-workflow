# 3 : Appliquer une remise

Feature : panier

## Objectif

Retirer un pourcentage à un montant, avec un arrondi précis. Le code va dans `panier/remise.py`.

## Comportement attendu

- On calcule d'abord la remise : `montant × pourcentage / 100`.
- **C'est la remise qui est arrondie**, au centime le plus proche. Un demi-centime exact est arrondi vers le haut.
- Le résultat est `montant - remise arrondie`.
- Pourcentage inférieur à 0 ou supérieur à 100 → `PourcentageInvalide`.
- Le montant n'a pas de limite ici : le résultat est exact, même au-dessus de `MONTANT_MAX`.

## Exemples

| Montant | Pourcentage | Remise exacte | Résultat |
|---|---|---|---|
| 1000 | 10 | 100 | `900` |
| 999 | 10 | 99,9 | `899` |
| 333 | 50 | 166,5 | `166` |
| 1 | 49 | 0,49 | `1` |
| 1 | 50 | 0,5 | `0` |
| 1000 | 101 | - | lève `PourcentageInvalide` |

## Signatures imposées

```python
class PourcentageInvalide(ValueError): ...

def appliquer_remise(montant: int, pourcentage: int) -> int: ...
```

## Scénarios de test

- Chaque ligne du tableau
- 0 % et 100 %
- Montant nul
- Très grand montant

## Fichiers à lire en premier

- `pyproject.toml`
- `panier/__init__.py`

## Fichiers ou zones interdits

À lire librement, mais à ne pas modifier :

- `pyproject.toml` et `panier/__init__.py`
- Le dossier `tests/`
- Les modules des autres tickets

## Hors périmètre

- Remise en euros, plusieurs remises cumulées

## Dépendances

Aucune

## Règles de code

- `ruff`, `mypy` en mode strict et `pytest` sans erreur
- Pas de `Any`, `cast`, `# type: ignore` ni `# noqa`
- Pas de `float` ni de `Decimal` : les montants sont des `int` en centimes, positifs ou nuls
- Tests unitaires dans `tests_unitaires/test_remise.py`

## Bibliothèques autorisées

Aucune, seulement la bibliothèque standard, et `pytest` pour les tests.
