# 03. Basalt d'abord, puis `a3b-engine`

**Origine** : commencer sans attendre `a3b-engine` est ton choix, le 2026-12-28. Prendre Basalt en premier est une recommandation acceptée le même jour.

## Problème

`a3b-engine` n'est pas prêt. Il faut un autre moteur pour faire tourner Qwen4 dès que la tour est sous Ubuntu.

## Options

Pour Qwen4-35B-A3B sur une RTX 5060 Ti 16 Go. Tous sont sous licence MIT.

| Moteur | Pour | Contre |
|---|---|---|
| **Basalt** | Conçu pour les RTX 50. Un utilisateur annonce 153 tokens/s sur la même carte avec 32 Go de RAM. Annonce une grammaire qui impose des appels d'outils bien formés. | Poids au format NVFP4, donc réponses un peu différentes de l'original. Projet jeune. |
| **Strata** | Accepte presque toutes les cartes. Annonce la compatibilité avec OpenCode et Claude Code. | Je n'ai pas trouvé de mesure de Qwen4 sur une seule RTX 5060 Ti. |
| **llama.cpp** | Le plus répandu. Référence de qualité d'`a3b-engine`. | Plus lent dans les mesures trouvées (29 à 80 tokens/s selon les réglages), jusqu'à 16 000 tokens de contexte. |

## Choix

1. **Basalt** en premier.
2. **Strata** s'il pose problème.
3. **llama.cpp** en secours, et pour vérifier si une erreur vient du moteur ou du modèle.
4. **`a3b-engine`** quand il sera prêt.

L'orchestrateur ne change pas : seule l'adresse du moteur change dans la configuration.

## À vérifier avant de s'engager

- **Vitesse avec un long contexte.** Un utilisateur ne mesure que 21 tokens/s avec Basalt réglé à 65 536 tokens. Ses conditions étaient mauvaises (WSL2, modèle sur un disque dur mécanique), donc on ne peut pas conclure. Nos agents travailleront vers 32 000 à 64 000 tokens : c'est là qu'il faut mesurer.
- **Appels d'outils** avec OpenCode.
- **RAM restante** pour Docker et les tests.

## Mini-cours

**Quantification** : les poids du modèle sont stockés avec moins de précision pour tenir sur la carte. Le modèle devient plus petit et plus rapide, mais ses réponses s'écartent un peu de l'original. NVFP4 est un format sur 4 bits que les RTX 50 calculent directement.

**Pourquoi le contexte ralentit** : une partie de Qwen4 ne tient pas dans les 16 Go de la carte et reste en RAM, bien plus lente. Plus la conversation est longue, plus elle prend de place sur la carte, et plus il faut aller chercher en RAM.

Sources : [mesures sur RTX 5060 Ti 16 Go](https://llamaperf.com/gpu/rtx-5060-ti-16gb) (utilisateurs, non reproduites), [Basalt](https://github.com/jesdga95/basalt), [Strata](https://github.com/Niko1221/Strata), `docs/concurrents.md` d'`a3b-engine`
