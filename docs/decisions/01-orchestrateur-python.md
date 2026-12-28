# 01. Un script Python décide, pas un modèle

**Origine** : ton choix, confirmé le 2026-12-28. Les frameworks ci-dessous seront rediscutés pendant la session sur l'architecture.

## Problème

Il faut quelqu'un pour choisir le prochain ticket, lancer les vérifications et dire si le travail est fini.

## Options

| Option | Pour | Contre |
|---|---|---|
| **Script Python écrit par nous** | Même entrée, même décision. Ne coûte aucun token. Tu peux tout lire. | Il faut l'écrire. |
| Un modèle chef d'équipe | S'adapte aux imprévus. | Peut se tromper ou déclarer fini un travail raté. Occupe la carte graphique. |
| Un framework | Beaucoup de choses déjà prêtes. | Une couche de plus à apprendre, pour une boucle de trois étapes. |

## Les frameworks possibles

Liste écrite de mémoire, à vérifier avant d'en choisir un.

| Famille | Exemples | Ce que ça apporte |
|---|---|---|
| Étapes reliées en graphe | LangGraph | Étapes, reprise après arrêt, pause pour demander un avis humain. Le plus proche de notre script. |
| Équipe d'agents | CrewAI, Microsoft Agent Framework | Des agents avec des rôles, qui se parlent. Moins prévisible. |
| Construire un agent | Pydantic AI, OpenAI Agents SDK | La boucle modèle et outils. Concerne plutôt un futur harness maison. |
| Tâches longues, sans IA | Temporal, Prefect | Reprise, nouvelles tentatives et suivi très solides. Lourd pour un seul PC. |

## Choix

Le script Python. Il est écrit et testé avec un faux agent.

## Mini-cours

Un modèle ne répond pas toujours pareil à la même question. C'est utile pour écrire du code, gênant pour décider qu'il est bon. On sépare donc les rôles : **le modèle propose, le programme vérifie et décide**.

Notre script est une « machine à états ». Un ticket est toujours dans une étape précise (codage, contrôles ou relecture), et chaque résultat mène à une seule étape suivante. L'étape est enregistrée sur le disque, donc on peut éteindre la tour et reprendre.
