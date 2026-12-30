# 22. Un autre modèle vérifie les tickets avant de coder

**Origine** : ton choix, le 2026-12-30. Je proposais deux lectures séparées, tu as jugé cela trop lourd.

## Problème

Un ticket ambigu fait échouer un bon agent. Et l'auteur du ticket ne voit pas ce qu'il a oublié.

## Options

| Option | Pour | Contre |
|---|---|---|
| Demander « est-ce clair ? » | Simple. | Marche mal : 25 à 44 % des ambiguïtés repérées selon leur type, et des fausses alertes. |
| Deux lectures séparées, comparées par un script | Trouve ce qu'une seule lecture devine en silence. | Deux fois plus long. |
| **Une lecture, sur des cas précis** | Oblige à chercher la réponse dans le ticket. | Une seule lecture peut rater quelque chose. |

## Choix

- Opus écrit les tickets, le modèle local les vérifie : ce n'est déjà pas le même modèle.
- Pour chaque règle, il prend un cas à la limite, comme « 50 € pile », et cherche le résultat dans le ticket. S'il y en a deux, ou aucun, il pose la question.
- Trois questions au plus par ticket. Il signale aussi une dépendance oubliée.
- **Rien n'est bloqué** : tu précises le ticket, ou tu lances.
- Un ticket n'est revérifié que s'il change.

## Codé le 2026-12-30

Touche `v` dans l'interface, ou `orchestrateur verifier`. Les questions sont dans le bilan et sur l'issue. Efficacité pas encore mesurée.

## Mini-cours

Deux relectures par le même modèle partagent leurs angles morts. Dans une étude, une relecture par le même modèle plus une par un autre trouvent 57 % des erreurs, contre 43 % pour deux relectures du même.

Sources : [Clarity Is Not Assumed](https://arxiv.org/html/2604.21505), [When Does a Second Model Help?](https://arxiv.org/html/2610.01471), cette dernière lue en partie.
