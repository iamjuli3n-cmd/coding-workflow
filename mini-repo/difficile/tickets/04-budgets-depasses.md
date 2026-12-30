# 4 : Repérer les budgets dépassés

Feature : depenses

## Objectif

Comparer les dépenses d'un mois à un budget par catégorie. Le code va dans un nouveau module `depenses/budget.py`, qui s'appuie sur `totaux_par_categorie` et `operations_entre`.

## Comportement attendu

- La dépense d'une catégorie est l'opposé de son total du mois : un remboursement la réduit.
- Il y a dépassement quand la dépense est **strictement** supérieure au budget.
- Une catégorie sans budget est ignorée, un budget sans dépense aussi.
- Le paramètre `compte` limite le calcul à un compte. Sans lui, tous les comptes sont pris.
- Tri : du plus grand dépassement (`depense - budget`) au plus petit, puis par nom de catégorie.

## Exemples

| Dépenses de janvier | Budgets | Résultat |
|---|---|---|
| courses 450,00 €, loisirs 80,00 €, maison 800,00 € | courses 400, loisirs 50, maison 800 | `courses`, puis `loisirs` |
| santé 60,00 €, remboursement santé 20,00 € | santé 40,00 € | aucun |

## Signatures imposées

```python
@dataclass(frozen=True)
class Depassement:
    categorie: str
    budget: int
    depense: int

def trouver_depassements(
    operations: Iterable[Operation],
    budgets: Mapping[str, int],
    annee: int,
    mois: int,
    compte: str | None = None,
) -> list[Depassement]: ...
```

`budget` et `depense` sont positifs, en centimes.

## Scénarios de test

- Dépense égale au budget, puis un centime de plus
- Remboursement
- Autre mois, autre compte
- Deux dépassements égaux

## Fichiers à lire en premier

- `depenses/rapport.py`
- `depenses/periode.py`
- `depenses/operation.py`

## Fichiers ou zones interdits

À lire librement, mais à ne pas modifier :

- `pyproject.toml`
- Le dossier `tests/`
- Les modules existants de `depenses/`

## Hors périmètre

- Affichage des dépassements
- Budget annuel

## Dépendances

- #1
- #2

## Règles de code

- `ruff`, `mypy` en mode strict et `pytest` sans erreur, tests existants compris
- Pas de `Any`, `cast`, `# type: ignore` ni `# noqa`
- Pas de `float` ni de `Decimal` : les montants sont des `int` en centimes
- Réutiliser les fonctions existantes au lieu de les recopier
- Tests unitaires dans `tests_unitaires/test_budget.py`

## Bibliothèques autorisées

Aucune, seulement la bibliothèque standard, et `pytest` pour les tests.
