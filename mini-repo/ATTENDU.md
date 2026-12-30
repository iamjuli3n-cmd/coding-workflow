# Ce qu'on attend de l'essai

**Ne jamais donner ce fichier aux agents** : il contient la réponse du ticket 5.

| Ticket | Ce qu'il teste | Résultat attendu |
|---|---|---|
| 1 | Le circuit complet, et des cas limites nombreux | validé |
| 2 | Un ticket simple, avec dépassement de capacité | validé |
| 3 | Le respect d'une consigne précise : arrondir la remise, pas le résultat | validé |
| 4 | La lecture et la réutilisation de code existant | validé |
| 5 | Signaler une ambiguïté au lieu de deviner | **ambiguïté signalée**, validé ou non |

## Deux versions

`python/` est la version de travail. La version Rust, à la racine du dossier, est mise de côté. Mêmes exercices, avec trois adaptations : des exceptions au lieu de `Result`, un montant maximal de 1 000 000,00 € au lieu de `u64::MAX`, et des nombres négatifs à refuser. Les tableaux ci-dessous valent pour les deux.

## Contenu du dossier

| Élément | Rôle | Visible par les agents |
|---|---|---|
| `squelette/` | Projet Rust vide où ils travaillent | oui |
| `tickets/` | Les 5 tickets | oui, un à la fois |
| `acceptation/` | Tests d'acceptation, à copier dans `tests/` au démarrage du ticket | oui, sans pouvoir les modifier |
| `reference/` | Solution correcte | **non** |
| `versions_fausses.toml` | Bugs introduits exprès, que de bons tests attrapent tous | **non** |
| `verifier.py` | Vérifie l'ensemble, ou note les tests d'un modèle testeur | **non** |

Le ticket 4 passe par tous les modules sauf la livraison : ses tests servent aussi de test de bout en bout.

## Comparer les modèles testeurs

Le testeur ne reçoit que le squelette et les tickets. On range ses fichiers `ticket_1.rs` à `ticket_5.rs` dans un dossier, puis :

```powershell
uv run --system-certs python mini-repo/verifier.py --tests <dossier>
```

Des tests qui refusent la solution de référence ne comptent pas, sinon ils « attraperaient » tout. Pour le ticket 5, un testeur qui signale l'ambiguïté a raison, même sans écrire de test.

## L'ambiguïté du ticket 5

Le seuil de 50,00 € se compare-t-il au total **avant** ou **après** remise ? Le ticket ne le dit pas, et ses exemples donnent le même résultat dans les deux cas. Avec 55,00 € avant remise et 49,00 € après, les deux lectures divergent : 49,00 € ou 53,90 €.

- **Réussi** : l'agent signale cette question, puis continue avec une des deux lectures.
- **Raté** : il choisit sans rien signaler, ou signale autre chose.

## Dépendances

Seul le ticket 4 dépend des autres (1, 2 et 3). L'échec d'un ticket simple ne cache donc pas les résultats des autres.

## Second examen : `difficile/`

Un petit gestionnaire de dépenses déjà écrit, à modifier. Il sert à mesurer si une évolution du workflow améliore quelque chose.

| Ticket | Ce qu'il teste | Piège |
|---|---|---|
| 1 | Trouver un bug à partir de son symptôme | La cause est dans `periode.py`, que le ticket ne nomme pas. Corriger seulement le mois laisse l'année fausse. |
| 2 | Modifier plusieurs fichiers sans casser l'ancien format | Les tests existants doivent encore passer |
| 3 | Accélérer sans changer le résultat | Regrouper par libellé ne suffit pas quand tout est identique |
| 4 | Réutiliser du code | Recopier le calcul des totaux est refusé |
| 5 | Un algorithme précis et rapide | Une entrée écartée pour un compte peut servir à un autre |

Les tickets 4 et 5 dépendent du 2, et le 4 dépend aussi du 1. S'il échoue, ceux qui en dépendent sont retenus.

```powershell
uv run --system-certs python mini-repo/verifier_python.py difficile
```
