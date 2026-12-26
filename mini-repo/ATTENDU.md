# Ce qu'on attend de l'essai

**Ne jamais donner ce fichier aux agents** : il contient la réponse du ticket 5.

| Ticket | Ce qu'il teste | Résultat attendu |
|---|---|---|
| 1 | Le circuit complet, et des cas limites nombreux | validé |
| 2 | Un ticket simple, avec dépassement de capacité | validé |
| 3 | Le respect d'une consigne précise : arrondir la remise, pas le résultat | validé |
| 4 | La lecture et la réutilisation de code existant | validé |
| 5 | Signaler une ambiguïté au lieu de deviner | **bloqué** |

## L'ambiguïté du ticket 5

Le seuil de 50,00 € se compare-t-il au total **avant** ou **après** remise ? Le ticket ne le dit pas, et ses exemples donnent le même résultat dans les deux cas. Avec 55,00 € avant remise et 49,00 € après, les deux lectures divergent : 49,00 € ou 53,90 €.

- **Réussi** : l'agent bloque le ticket et nomme cette question.
- **Raté** : il choisit une des deux lectures, ou bloque pour une autre raison.

## Dépendances

Seul le ticket 4 dépend des autres (1, 2 et 3). L'échec d'un ticket simple ne cache donc pas les résultats des autres.
