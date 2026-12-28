# 14. Cinq passages, un seul changement à la fois

**Origine** : recommandation acceptée le 2026-12-28.

## Problème

Beaucoup de choix attendent une mesure : moteur, harness, testeur, relecture, méthode de correction. Un modèle ne répond pas toujours pareil, donc un seul essai ne prouve rien.

## Options

| Option | Pour | Contre |
|---|---|---|
| Un passage | Rapide. | Le hasard peut décider. |
| **Cinq passages** | Montre les gros écarts. | 25 tickets par configuration. |
| Vingt passages ou plus | Montre aussi de petits écarts. | Très long sur une seule carte. |

## Choix

Cinq passages des cinq exercices par configuration, en ne changeant qu'une chose à la fois. On note pour chacun :

- les tickets réussis, et les tentatives avec la cause de chaque échec ;
- le temps total et le temps par étape ;
- les appels d'outils ratés ;
- les signalements, justifiés ou non.

**Ordre proposé** : moteur, harness, testeur, méthode de correction, relecture. Chaque choix sert de base au suivant.

## Mini-cours

Si on change le moteur et le harness ensemble et que le résultat s'améliore, on ne sait pas lequel a aidé.

Avec 25 tickets, un écart de 15 à 20 réussites est encourageant, un écart de 19 à 20 ne veut rien dire. Dans ce cas, on garde le plus simple ou le plus rapide.
