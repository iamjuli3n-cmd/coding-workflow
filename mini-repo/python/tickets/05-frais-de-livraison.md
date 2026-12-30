# 5 : Ajouter les frais de livraison

Feature : panier

## Objectif

Ajouter les frais de livraison au montant à payer. Le code va dans `panier/livraison.py`.

## Comportement attendu

- Les frais de livraison sont de 4,90 €.
- La livraison est offerte à partir de 50,00 € d'achats, ce montant compris.
- Le résultat est le total après remise, plus les frais s'il y en a.
- Le total après remise n'est jamais supérieur au total avant remise.

## Exemples

| Total avant remise | Total après remise | Résultat |
|---|---|---|
| 6000 | 5500 | `5500` |
| 5000 | 5000 | `5000` |
| 3000 | 2700 | `3190` |
| 0 | 0 | `490` |

## Signatures imposées

```python
def total_avec_livraison(total_avant_remise: int, total_apres_remise: int) -> int: ...
```

Aucune nouvelle classe publique.

## Scénarios de test

- Livraison offerte
- Livraison payante
- Montant exactement au seuil
- Totaux nuls

## Fichiers à lire en premier

- `pyproject.toml`
- `panier/__init__.py`

## Fichiers ou zones interdits

À lire librement, mais à ne pas modifier :

- `pyproject.toml` et `panier/__init__.py`
- Le dossier `tests/`
- Les modules des autres tickets

## Hors périmètre

- Livraison à l'étranger ou selon le poids

## Dépendances

Aucune

## Règles de code

- `ruff`, `mypy` en mode strict et `pytest` sans erreur
- Pas de `Any`, `cast`, `# type: ignore` ni `# noqa`
- Pas de `float` ni de `Decimal` : les montants sont des `int` en centimes, positifs ou nuls
- Tests unitaires dans `tests_unitaires/test_livraison.py`

## Bibliothèques autorisées

Aucune, seulement la bibliothèque standard, et `pytest` pour les tests.
