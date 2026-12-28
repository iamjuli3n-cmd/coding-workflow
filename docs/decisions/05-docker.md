# 05. Un conteneur par ticket, sans Internet

**Origine** : ton choix, le 2026-12-28 : « j'ai pas envie qu'il se balade sur mon PC ».

## Problème

L'agent lance des commandes sans surveillance. Une erreur ne doit pas pouvoir toucher tes fichiers.

## Options

| Option | Pour | Contre |
|---|---|---|
| **Docker** | Isolé, neuf à chaque ticket, très utilisé en entreprise. | Un peu de RAM et de disque. |
| Machine virtuelle | Isolation plus forte. | Plus lourde : son propre système et sa propre RAM. |
| Utilisateur Linux limité | Très léger. | Voit davantage la machine, et garde des restes d'un ticket à l'autre. |

## Choix

Docker sous Ubuntu, avec trois règles :

- le conteneur ne voit que le dossier du ticket ;
- il ne contient aucun identifiant Claude ou GitHub, ni clé d'API ;
- il n'a pas Internet, seulement accès au moteur.

Plus tard, on pourra ouvrir une courte liste de sites autorisés. Cette limite sera imposée par le réseau du conteneur, car un prompt système est une consigne que le modèle peut ignorer.

## À vérifier sur la tour

Le moteur, Docker et les tests tiennent-ils ensemble dans 32 Go de RAM ?

## Mini-cours

Un conteneur est un programme lancé avec une vue limitée de la machine : ses propres fichiers, son propre réseau. Il partage le cœur du système avec Ubuntu, donc il démarre vite et consomme peu. C'est aussi sa limite : l'isolation est bonne contre les erreurs, moins forte qu'une machine virtuelle contre un attaquant.
