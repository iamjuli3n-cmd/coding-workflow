# 12. Une PR par feature, avec des arrêts choisis

**Origine** : recommandation acceptée le 2026-12-28.

## Problème

Un ticket validé par la machine sert de base aux suivants avant que tu l'aies relu.

## Options

| Option | Pour | Contre |
|---|---|---|
| Une PR par feature | Tout avance sans toi. | Une mauvaise base contamine la suite. |
| Une PR par ticket | Facile à relire. | Les tickets dépendants t'attendent. |
| **Une PR par feature, avec des arrêts** | Tu ne freines que sur les tickets risqués. | Il faut penser à les marquer. |

## Choix

Une PR par feature. Un ticket marqué **« à relire avant de continuer »** retient ceux qui en dépendent jusqu'à ton accord. Les autres avancent.

Tu es seul à fusionner dans `main`.

## Mini-cours

- **Feature** : ce que tu veux obtenir. Exemple : « calculer le total d'un panier ».
- **Ticket** : un morceau faisable en une session d'agent. Exemple : « lire un prix ».
- **PR** : la demande de fusion du code dans `main`, où tu relis tout avant d'accepter.

Marque surtout les tickets dont beaucoup d'autres dépendent. « Lire un prix » en est un, puisque tout le panier s'appuie dessus.
