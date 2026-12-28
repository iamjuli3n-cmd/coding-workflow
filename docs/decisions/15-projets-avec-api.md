# 15. Coder avec des réponses d'API enregistrées

**Origine** : recommandation acceptée le 2026-12-28.

## Problème

Le projet d'investissement récupère des données par des API, mais les agents n'ont pas Internet.

## Options

| Option | Pour | Contre |
|---|---|---|
| **Réponses enregistrées** | Tests stables, aucune clé donnée à l'agent. | Il faut les mettre à jour si l'API change. |
| Internet limité à l'API | Essais réels. | Clé exposée, quota d'API consommé, tests instables. |
| Opus et toi codez cette partie | Contrôle total. | Consomme ton quota Claude. |

## Choix

1. Opus et toi choisissez l'API et enregistrez quelques vraies réponses.
2. **Qwen4 code tout**, y compris l'appel à l'API, à partir de ces copies.
3. Toi ou Opus remplissez les vraies clés et lancez les essais réels.

Les clés restent hors du repo et hors des conteneurs. Ouvrir Internet aux agents pourra être étudié plus tard, avec une liste de sites autorisés (voir [05](05-docker.md)).

## Mini-cours

Une API renvoie du texte structuré. Pour tester le code qui le lit, il suffit d'une copie : le résultat est le même chaque jour, même si le site est en panne. L'essai réel reste nécessaire, car lui seul montre une clé refusée ou un format qui a changé.
