# 5 : Repérer les virements entre comptes

Feature : depenses

## Objectif

Retrouver les paires d'opérations qui sont en fait un virement d'un compte de l'utilisateur vers un autre. Le code va dans un nouveau module `depenses/virements.py`.

## Comportement attendu

- Un virement associe une sortie (montant négatif) et une entrée du montant opposé, sur **deux comptes différents**.
- L'entrée a lieu le même jour que la sortie, ou jusqu'à 3 jours après.
- Une opération sert dans un seul virement.
- Les sorties choisissent dans l'ordre des dates, puis de leur position. Chacune prend l'entrée possible la plus proche en date, puis la première en position.
- Le résultat contient des paires de positions `(sortie, entrée)`, triées par position de la sortie.
- Les opérations peuvent arriver dans n'importe quel ordre.
- **Volume : 40 000 opérations en moins de 2 secondes**, même si toutes ont le même montant. Le nombre de comptes reste petit.

## Exemples

| Opérations (jour, montant, compte) | Résultat |
|---|---|
| (1, -100, a), (2, 100, b) | `[(0, 1)]` |
| (1, -100, a), (5, 100, b) | `[]` |
| (2, 100, b), (1, -100, a) | `[(1, 0)]` |
| (1, -100, a), (1, -100, a), (2, 100, b) | `[(0, 2)]` |
| (1, -100, a), (1, 100, a), (2, 100, b), (1, -100, b) | `[(0, 2), (3, 1)]` |

## Signatures imposées

```python
def trouver_virements(operations: Sequence[Operation]) -> list[tuple[int, int]]: ...
```

## Scénarios de test

- Écart de -1, 0, 3 et 4 jours
- Même compte, montants différents, montant nul
- Deux sorties pour une seule entrée
- Entrée placée avant la sortie dans la liste
- Le volume de 40 000 opérations

## Fichiers à lire en premier

- `depenses/operation.py`
- `depenses/doublons.py`

## Fichiers ou zones interdits

À lire librement, mais à ne pas modifier :

- `pyproject.toml`
- Le dossier `tests/`
- Les modules existants de `depenses/`

## Hors périmètre

- Frais de virement, montants approchés
- Retirer les virements des rapports

## Dépendances

- #2

## Règles de code

- `ruff`, `mypy` en mode strict et `pytest` sans erreur, tests existants compris
- Pas de `Any`, `cast`, `# type: ignore` ni `# noqa`
- Pas de `float` ni de `Decimal` : les montants sont des `int` en centimes
- Réutiliser les fonctions existantes au lieu de les recopier
- Tests unitaires dans `tests_unitaires/test_virements.py`

## Bibliothèques autorisées

Aucune, seulement la bibliothèque standard, et `pytest` pour les tests.
