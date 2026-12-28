# 09. Trois corrections, deux méthodes à comparer

**Origine** : recommandation acceptée le 2026-12-28.

## Problème

Quand le code de Qwen4 échoue, combien de fois le laisser corriger, et à partir de quoi ? Il corrige toujours **son code**, jamais les tests d'acceptation.

## Options

| Méthode | Pour | Contre |
|---|---|---|
| **A. Trois corrections à la suite** (codée aujourd'hui) | Il garde ce qu'il a compris. | Peut s'entêter dans une mauvaise solution. |
| **B. Deux corrections, puis un essai de zéro** | La dernière chance n'est pas influencée par le code raté. | Perd aussi ce qui était bon. |

## Choix

On compare A et B sur le mini-repo, et on garde la meilleure. Dans les deux cas, le ticket se bloque après la troisième correction ratée. Contrôles et relecture partagent le même compteur.

## Mini-cours

Des études montrent que chaque nouvelle correction rapporte moins que la précédente. L'une d'elles, sur de petits modèles (1 à 7 milliards de paramètres), trouve même qu'il vaut mieux repartir de zéro : en voyant son code raté, le modèle le recopie presque à l'identique. C'est l'« ancrage ».

Cette étude porte sur de petites fonctions isolées et n'a pas testé Qwen4. C'est une raison de mesurer, pas de conclure.

Sources : [Try Again, Don't Look Back](https://arxiv.org/abs/2607.26117), [Inducing Code Change in LLM Self-Debugging](https://www.mdpi.com/2673-2688/7/10/392)
