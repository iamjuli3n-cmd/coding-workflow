# Questions ouvertes sur l'architecture

À discuter dans une prochaine session, sans coder. Rien ici n'est décidé, et même les [décisions déjà prises](decisions/README.md) peuvent être remises en question.

Ce fichier peut être donné à d'autres modèles pour avoir leur avis. Contexte complet : [`CONCEPTION.md`](CONCEPTION.md).

## 1. LangGraph ou notre script Python ?

Comparer les points positifs et négatifs **sans coder les deux versions**. Points à examiner :

- ce que LangGraph ferait à notre place : reprise après arrêt, pause pour un avis humain, suivi ;
- ce qu'il ajouterait : dépendances, vocabulaire, difficulté à comprendre une erreur ;
- ce qu'il faudrait réécrire, puisque le script existe et est testé ;
- son intérêt pour apprendre un outil utilisé en entreprise.

Voir la [fiche 01](decisions/01-orchestrateur-python.md), qui cite aussi d'autres frameworks.

## 2. Qu'est-ce qu'un agent, et est-ce la même chose qu'un harness ?

Première réponse, à approfondir :

- le **modèle** réfléchit et choisit : la chaîne de pensée et le choix d'un outil viennent de lui ;
- le **harness** lui présente les outils, exécute ses demandes et lui renvoie les résultats ;
- l'**agent** est l'ensemble des deux, lancé sur une tâche.

Le harness n'est donc pas ce qui pense, mais il influence beaucoup le résultat.

## 3. Créer notre propre harness dans une seconde étape ?

- Que ferait-il mieux qu'OpenCode pour Qwen4 ?
- Partir de zéro, ou d'un framework comme Pydantic AI ?
- Quelles mesures d'OpenCode faut-il garder pour savoir quoi améliorer ?
- Comment y brancher un modèle de décision (§ 19 de la conception) ?

## 4. Avec notre harness, aurait-on encore besoin du workflow ?

Première réponse, à approfondir : **oui, car ils ne font pas le même travail**, mais ils pourraient vivre dans le même programme.

| Harness | Workflow |
|---|---|
| S'occupe d'**une** tâche | S'occupe de **tous** les tickets |
| Donne les outils au modèle | Choisit le prochain ticket |
| S'arrête quand le modèle pense avoir fini | Vérifie que c'est vraiment fini |
| Gère une conversation | Gère les corrections, la relecture, les commits et les PR |

Question à creuser : quelles parties du workflow deviendraient plus simples dans un harness maison ? La surveillance et le signalement sont de bons candidats.

## 5. Quels MCP ou outils seraient vraiment utiles ?

Aucun au départ ([fiche 02](decisions/02-harness.md)). Chercher les cas où un outil ferait gagner plus qu'il ne coûte en contexte et en erreurs.

## 6. Qu'est-ce qu'on n'a pas encore envisagé ?

Chercher des architectures différentes, sans partir du plan actuel.
