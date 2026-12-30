# 2 : Gérer plusieurs comptes

Feature : depenses

## Objectif

Associer chaque opération à un compte bancaire, dans les données, les fichiers et le rapport du mois. Les anciens fichiers doivent rester lisibles.

## Comportement attendu

- `Operation` reçoit un dernier champ `compte`, qui vaut `"principal"` par défaut.
- Lecture : deux entêtes sont acceptés, l'ancien `jour;libelle;categorie;montant` et le nouveau `jour;libelle;categorie;montant;compte`.
- Ancien entête : toutes les opérations sont sur `"principal"`.
- Nouveau entête : les blancs autour du compte sont ignorés. Un compte vide devient `"principal"`.
- Chaque ligne a exactement autant de colonnes que l'entête, sinon `FichierInvalide` avec son numéro.
- Écriture : toujours le nouveau format.
- `rapport_du_mois` reçoit un paramètre facultatif `compte`. S'il est donné, seules les opérations de ce compte sont retenues, et la première ligne devient `Rapport 01/2026, compte livret`.
- Sans ce paramètre, le rapport est identique à aujourd'hui.

## Exemples

| Entrée | Résultat |
|---|---|
| Ancien entête, `2026-01-05;x;y;-1` | compte `"principal"` |
| Nouveau entête, `2026-01-05;x;y;-1;livret` | compte `"livret"` |
| Nouveau entête, `2026-01-05;x;y;-1;` | compte `"principal"` |
| Nouveau entête, `2026-01-05;x;y;-1` | lève `FichierInvalide`, ligne 2 |
| Écriture de -1,50 € sur `livret` | `2026-01-05;x;y;-1,50;livret` |

## Signatures imposées

```python
@dataclass(frozen=True)
class Operation:
    jour: date
    libelle: str
    categorie: str
    montant: int
    compte: str = "principal"

def rapport_du_mois(
    operations: Iterable[Operation], annee: int, mois: int, compte: str | None = None
) -> str: ...
```

## Scénarios de test

- Ancien et nouveau format, en lecture
- Entête et nombre de colonnes en désaccord
- Écrire puis relire donne les mêmes opérations
- Rapport d'un compte, de tous les comptes, d'un compte inconnu

## Fichiers à lire en premier

- `depenses/operation.py`
- `depenses/fichier.py`
- `depenses/rapport.py`

## Fichiers ou zones interdits

À lire librement, mais à ne pas modifier :

- `pyproject.toml`
- Le dossier `tests/`
- `depenses/doublons.py` et `depenses/montant.py`

## Hors périmètre

- Solde d'un compte, virements entre comptes
- Prendre en compte le compte dans la recherche de doublons

## Dépendances

Aucune

## Règles de code

- `ruff`, `mypy` en mode strict et `pytest` sans erreur, tests existants compris
- Pas de `Any`, `cast`, `# type: ignore` ni `# noqa`
- Pas de `float` ni de `Decimal` : les montants sont des `int` en centimes
- Réutiliser les fonctions existantes au lieu de les recopier
- Tests unitaires dans `tests_unitaires/test_comptes.py`

## Bibliothèques autorisées

Aucune, seulement la bibliothèque standard, et `pytest` pour les tests.
