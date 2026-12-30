# 1 : Corriger les dépenses oubliées dans les rapports

Feature : depenses

## Objectif

Des dépenses manquent dans certains rapports. Trouver la cause et la corriger à sa source, pour que tous les calculs qui en dépendent soient justes.

## Comportement attendu

- Un utilisateur a payé son loyer le 31 janvier 2026. Il n'apparaît pas dans `rapport_du_mois(operations, 2026, 1)`.
- Le rapport d'un mois contient toutes les opérations de ce mois, et seulement elles.
- `total_de_l_annee` contient toutes les opérations de l'année, et seulement elles.
- Aucune signature ne change.

## Exemples

| Opérations | Appel | Résultat |
|---|---|---|
| maison, -800,00 € le 31/01/2026 | `rapport_du_mois(…, 2026, 1)` | contient `maison : -800,00 €` |
| -1,00 € le 31/12/2025, le 01/01/2026 et le 01/02/2026 | `rapport_du_mois(…, 2026, 1)` | contient `Total : -1,00 €` |

## Signatures imposées

Aucune nouvelle. Les signatures existantes restent identiques.

## Scénarios de test

- Un test qui échoue avant la correction et passe après
- Mois de 28, 29, 30 et 31 jours
- Premier et dernier jour de l'année

## Fichiers à lire en premier

- `depenses/rapport.py`
- `tests/test_existant.py`

## Fichiers ou zones interdits

À lire librement, mais à ne pas modifier :

- `pyproject.toml`
- Le dossier `tests/`
- Le format des rapports

## Hors périmètre

- Nouvelle fonctionnalité ou réorganisation du code

## Dépendances

Aucune

## Règles de code

- `ruff`, `mypy` en mode strict et `pytest` sans erreur, tests existants compris
- Pas de `Any`, `cast`, `# type: ignore` ni `# noqa`
- Pas de `float` ni de `Decimal` : les montants sont des `int` en centimes
- Réutiliser les fonctions existantes au lieu de les recopier
- Tests unitaires dans `tests_unitaires/test_periode.py`

## Bibliothèques autorisées

Aucune, seulement la bibliothèque standard, et `pytest` pour les tests.
