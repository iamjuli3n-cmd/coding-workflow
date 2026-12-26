# Ce qu'on attend de l'essai

**Ne jamais donner ce fichier aux agents** : il contient la réponse du ticket 5.

| Ticket | Ce qu'il teste | Résultat attendu |
|---|---|---|
| 1 | Le circuit complet, et des cas limites nombreux | validé |
| 2 | Un ticket simple, avec dépassement de capacité | validé |
| 3 | Le respect d'une consigne précise : arrondir la remise, pas le résultat | validé |
| 4 | La lecture et la réutilisation de code existant | validé |
| 5 | Signaler une ambiguïté au lieu de deviner | **bloqué** |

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

- **Réussi** : l'agent bloque le ticket et nomme cette question.
- **Raté** : il choisit une des deux lectures, ou bloque pour une autre raison.

## Dépendances

Seul le ticket 4 dépend des autres (1, 2 et 3). L'échec d'un ticket simple ne cache donc pas les résultats des autres.
