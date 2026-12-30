# 2 : Calculer le total d'une ligne

Feature : panier

## Objectif

Multiplier un prix unitaire par une quantité, en refusant les totaux trop grands. Le code va dans `panier/ligne.py`.

## Comportement attendu

- Le total est `prix_unitaire × quantite`, en centimes.
- Quantité inférieure à 1 → `QuantiteInvalide`, quel que soit le prix.
- Total supérieur à `MONTANT_MAX` → `LigneTropGrande`.
- Un prix nul est accepté.

## Exemples

| Prix unitaire | Quantité | Résultat |
|---|---|---|
| 1250 | 3 | `3750` |
| 0 | 5 | `0` |
| 1250 | 0 | lève `QuantiteInvalide` |
| `MONTANT_MAX` | 1 | `MONTANT_MAX` |
| `MONTANT_MAX` | 2 | lève `LigneTropGrande` |

## Signatures imposées

```python
class ErreurLigne(ValueError): ...
class QuantiteInvalide(ErreurLigne): ...
class LigneTropGrande(ErreurLigne): ...

@dataclass(frozen=True)
class Ligne:
    prix_unitaire: int
    quantite: int

def total_ligne(ligne: Ligne) -> int: ...
```

## Scénarios de test

- Cas courant
- Prix nul
- Quantité nulle, quantité négative
- Juste à la limite, puis au-delà

## Fichiers à lire en premier

- `pyproject.toml`
- `panier/__init__.py`

## Fichiers ou zones interdits

À lire librement, mais à ne pas modifier :

- `pyproject.toml` et `panier/__init__.py`
- Le dossier `tests/`
- Les modules des autres tickets

## Hors périmètre

- Remise
- Lecture d'un prix écrit en texte

## Dépendances

Aucune

## Règles de code

- `ruff`, `mypy` en mode strict et `pytest` sans erreur
- Pas de `Any`, `cast`, `# type: ignore` ni `# noqa`
- Pas de `float` ni de `Decimal` : les montants sont des `int` en centimes, positifs ou nuls
- Tests unitaires dans `tests_unitaires/test_ligne.py`

## Bibliothèques autorisées

Aucune, seulement la bibliothèque standard, et `pytest` pour les tests.
