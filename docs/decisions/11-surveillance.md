# 11. Surveiller l'agent pendant son travail

**Origine** : ton choix, le 2026-12-28. L'idée d'interroger l'agent en cours de tâche est la tienne.

## Problème

Un agent peut tourner en rond. Attendre une limite de 30 minutes fait perdre du temps.

## Options

| Option | Pour | Contre |
|---|---|---|
| Une limite de temps seule | Très simple. | Attend jusqu'au bout, et coupe un travail qui avance. |
| Demander son avis à l'agent | Donne la cause possible. | Un modèle bloqué peut répondre que tout va bien. |
| **Les faits, plus son avis** | Décision fiable et explication. | Plus de code. |

## Choix

1. L'orchestrateur cherche en continu des signes de blocage : même erreur ou même commande trois fois de suite, aucun fichier modifié.
2. Au premier signe, ou au bout de 10 minutes, il demande à l'agent où il en est.
3. Si les faits montrent un blocage, l'essai est arrêté et compte comme raté. Si seul l'agent dit qu'il a du mal, on le note et il continue.
4. À 30 minutes, l'essai est arrêté dans tous les cas.

Ces nombres sont arbitraires, à régler après les premières mesures.

## À vérifier sur la tour

- OpenCode permet de suivre les actions, d'envoyer un message et de poser une question sans l'ajouter à la conversation. Sa documentation ne dit pas à quel moment exact un message est lu.
- Il n'y a qu'une carte graphique : la question peut ralentir le travail en cours.

## Mini-cours

Le modèle ne « travaille » pas en continu. Le harness l'appelle, il répond, le harness agit, puis le rappelle. On peut donc glisser un message **entre deux appels**, pas au milieu d'une réponse.

La question posée à part s'appuie sur une copie de la conversation. Sinon, elle resterait dans le contexte de l'agent et pourrait l'influencer.

Source : [documentation des extensions d'OpenCode](https://opencode.ai/docs/build/plugins/server/)

## 2026-12-30 : observation seule pour commencer

**Origine** : ton choix. On regarde d'abord comment les modèles se comportent, et si c'est propre à un modèle ou à OpenCode.

- Un script lit le journal de l'agent et repère : la même action avec le même résultat 4 fois, la même erreur 3 fois, deux actions en alternance 6 fois. Ce sont les [seuils d'OpenHands](https://docs.openhands.dev/sdk/guides/agent-stuck-detector).
- **Rien n'est coupé**, sauf la limite de 30 minutes. Le bilan et le tableau de mesure montrent les répétitions et le plus long silence.
- On ne demande plus à l'agent où il en est : un modèle bloqué ne s'en rend souvent pas compte.

Sur les 39 journaux de nos essais avec DeepSeek : aucune répétition, et 30 secondes de silence au plus.
