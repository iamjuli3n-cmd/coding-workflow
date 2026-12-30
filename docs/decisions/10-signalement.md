# 10. L'agent signale un problème et continue

**Origine** : ton choix, le 2026-12-28. Je proposais de bloquer le ticket tout de suite.

## Problème

Qwen4 peut trouver le ticket ambigu, ou croire qu'un test est faux. Sans moyen de le dire, il devine en silence ou triche.

## Options

| Option | Pour | Contre |
|---|---|---|
| Bloquer tout de suite | Aucun code fondé sur une supposition. | Arrête le travail, même pour une fausse alerte. |
| **Signaler et continuer** | Le travail avance, et tu gardes la trace. | Le code peut reposer sur une supposition. |
| Ne rien prévoir | Rien à écrire. | Tu ne sais jamais pourquoi il a échoué. |

## Choix

L'agent reçoit un outil « signaler un problème », avec deux motifs : ticket ambigu ou test qui paraît faux. Il donne sa raison, puis continue ses essais.

| Résultat | Ce que tu vois |
|---|---|
| Le ticket échoue | Bloqué, avec le signalement |
| Le ticket réussit | Validé, avec le signalement dans l'interface et dans la PR |

Dans les deux cas, un résumé est prêt à donner à Opus. On compte aussi les signalements injustifiés.

**Codé le 2026-12-30** : l'agent écrit son doute dans `SIGNALEMENT.md`, que l'orchestrateur relève après chaque codage. Restent à faire : les deux motifs séparés, la PR et le résumé pour Opus quand le ticket réussit.

## Mini-cours

Un **outil** est une action que le modèle choisit d'appeler. Un **hook** est une action que le harness déclenche tout seul à un moment fixé. Ici c'est un outil, car seul le modèle sait qu'il a un doute.

Donner une porte de sortie réduit la triche. Dans une étude, elle passe de 54 % à 9 % pour GPT-5 sur des tâches impossibles. Mais le signalement y arrêtait l'agent. Chez nous il continue, donc l'effet peut être plus faible : à mesurer.

Source : [ImpossibleBench](https://arxiv.org/abs/2510.20270)
