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

## 2026-12-30 : la méthode avec essai de zéro passe en premier

**Origine** : ton choix.

Un ticket a quatre chances : un essai, une correction, un essai de zéro, une correction. L'essai de zéro arrive plus tôt que dans la méthode B. On compare avec la méthode A sur l'examen difficile.

**Une note à chaque boucle** : le test raté, le résultat attendu, le résultat obtenu. À l'essai de zéro, elle résume aussi les échecs précédents et la piste à éviter. L'agent doit la respecter, mais elle complète le ticket sans le remplacer : si elle contredit le ticket, le ticket gagne.

Source, lue en résumé : [When Does Feedback Help?](https://arxiv.org/abs/2612.02313) À budget égal, plusieurs essais indépendants battent les corrections successives sur les problèmes difficiles.

## Codé le 2026-12-30

L'essai de zéro arrive après deux échecs, si le second vient des contrôles. Quand il vient du relecteur, le code passe déjà tous les tests d'acceptation : on le corrige, on ne le jette pas.

Avant l'essai de zéro, l'ancienne session écrit en cinq lignes ce qu'elle a tenté et la piste à éviter. L'ancienne version, avec trois corrections à la suite, est dans le commit `3a03594`. Elle sert de point de comparaison.
