# 02. OpenCode d'abord, Claude Code pour comparer

**Origine** : ton choix, le 2026-12-28. L'absence de MCP au départ est une recommandation acceptée le même jour, à rediscuter pendant la session sur l'architecture.

## Problème

Qwen4 ne produit que du texte. Il lui faut un programme qui lit les fichiers, les modifie et lance les commandes à sa place : le harness.

## Options

| Option | Pour | Contre |
|---|---|---|
| **OpenCode** | Fait pour accepter n'importe quel modèle. Pilotable par un programme. | Moins de contrôle qu'un harness maison. |
| **Claude Code** | Très abouti, et tu le connais. | Usage avec d'autres modèles non pris en charge par Anthropic. Ses consignes de départ prennent environ 18 500 tokens (mesuré dans `a3b-engine`). |
| Harness maison | Le plus formateur. Adapté à Qwen4. | À écrire et à fiabiliser. |

## Choix

- **OpenCode** pour travailler.
- **Claude Code** seulement pour comparer, sur le mini-repo. Il ne deviendra pas l'agent définitif : une mise à jour pourrait casser son usage avec Qwen4.
- **Harness maison** plus tard, à partir de ce que les mesures auront montré.

## MCP : aucun au départ

Un MCP est une prise standard pour brancher un outil extérieur (base de données, navigateur…). Chaque outil ajouté prend de la place dans le contexte et donne au modèle une occasion de plus de mal choisir. Lire, écrire et lancer une commande suffisent pour coder un petit ticket. On en ajoutera un si un besoin précis apparaît, avec sa fiche.

## Mini-cours

Un harness répète quatre actions :

1. envoyer au modèle la conversation et la liste des outils ;
2. recevoir sa réponse, par exemple « lis `prix.py` » ;
3. exécuter cette action ;
4. ajouter le résultat à la conversation, puis recommencer.

La qualité dépend donc du modèle **et** du harness : outils clairs, erreurs compréhensibles, contexte pas trop rempli. Le même modèle peut réussir avec l'un et échouer avec l'autre.

Source : [passerelles et modèles non-Claude, documentation de Claude Code](https://code.claude.com/docs/en/llm-gateway)
