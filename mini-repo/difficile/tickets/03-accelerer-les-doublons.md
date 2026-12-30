# 3 : Accélérer la recherche de doublons

Feature : depenses

## Objectif

`trouver_doublons` prend beaucoup trop de temps sur un gros relevé. La rendre rapide sans changer son résultat.

## Comportement attendu

- Le résultat est exactement le même qu'aujourd'hui, ordre des paires compris.
- **Volume : 20 000 opérations en moins de 2 secondes.** Cela vaut aussi quand toutes ont le même libellé et le même montant à des dates différentes.
- La signature et la définition d'un doublon ne changent pas.

## Exemples

| Opérations | Résultat |
|---|---|
| Café le 5, ` CAFÉ ` le 8, Café le 9, même montant | `[(0, 1), (1, 2)]` |
| 20 000 fois le même achat, tous les 2 jours | 19 999 paires, en moins de 2 secondes |

## Signatures imposées

```python
def trouver_doublons(operations: Sequence[Operation]) -> list[tuple[int, int]]: ...
```

## Scénarios de test

- Même résultat que la définition sur des données tirées au hasard, avec une graine fixe
- Opérations qui ne sont pas dans l'ordre des dates
- Liste vide
- Les deux volumes de 20 000 opérations

## Fichiers à lire en premier

- `depenses/doublons.py`
- `tests/test_existant.py`

## Fichiers ou zones interdits

À lire librement, mais à ne pas modifier :

- `pyproject.toml`
- Le dossier `tests/`
- Les autres modules de `depenses/`

## Hors périmètre

- Changer la définition d'un doublon
- Calcul en parallèle

## Dépendances

Aucune

## Règles de code

- `ruff`, `mypy` en mode strict et `pytest` sans erreur, tests existants compris
- Pas de `Any`, `cast`, `# type: ignore` ni `# noqa`
- Pas de `float` ni de `Decimal` : les montants sont des `int` en centimes
- Réutiliser les fonctions existantes au lieu de les recopier
- Tests unitaires dans `tests_unitaires/test_doublons.py`

## Bibliothèques autorisées

Aucune, seulement la bibliothèque standard, et `pytest` pour les tests.
