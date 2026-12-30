# 13. Python puis Rust, avec un examen d'entrée

**Origine** : Python pour le projet d'investissement est ton choix, le 2026-12-28. L'examen dans les deux langages est une recommandation acceptée.

## Problème

Le document du 23 décembre imposait Rust sans dire pourquoi. Et il faut savoir si l'ensemble fonctionne avant de lui confier un vrai projet.

## Options

| Langage | Pour | Contre |
|---|---|---|
| **Python** | Bibliothèques pour les API et la finance. Rapide à écrire. | Beaucoup d'erreurs n'apparaissent qu'à l'exécution. |
| Rust | Le compilateur attrape beaucoup d'erreurs. | Plus long à écrire et à compiler. |

## Choix

- **Premier vrai projet** : l'outil d'analyse d'entreprises selon la méthode de Warren Buffett, en Python, avec une vérification stricte des types.
- **Rust** ensuite, pour d'autres projets.
- **L'examen** (`mini-repo/`) existera dans les deux langages : la version Python sera créée et passée en premier, la version Rust est prête.

## À quoi sert l'examen

Cinq petits exercices sur un panier d'achat. Il ne revérifie pas la qualité de Qwen4 ni du moteur : il teste l'ensemble **modèle + harness + workflow**. Qwen4 utilise-t-il bien les outils ? Respecte-t-il un ticket ? Signale-t-il une ambiguïté ?

Il est réussi avec au moins 4 exercices bien traités sur 5, en moyenne sur 5 passages. Pour l'exercice 5, piégé, « bien traité » veut dire que l'ambiguïté est signalée.

En cas d'échec, on change une seule chose à la fois : le harness, puis la taille des tickets, puis le modèle.

## Mini-cours

Un vérificateur de types lit le code Python sans l'exécuter et repère, par exemple, un texte passé là où un nombre est attendu. C'est une partie de ce que fait le compilateur Rust, et l'agent a une réponse en quelques secondes.

## 2026-12-30 : tout en Python pour l'instant

**Origine** : ton choix. Sur le portable, l'antivirus analyse chaque programme que Rust compile, ce qui ralentit tous les essais. L'examen Python est prêt et devient la version de travail. La version Rust est gardée pour plus tard.

**Vérificateur de types** (à valider) :

| Option | Pour | Contre |
|---|---|---|
| **mypy** | S'installe comme les autres outils Python, mode strict éprouvé. | Plus lent que les nouveaux sur un gros projet. |
| Pyright | Rapide, très complet. | A besoin de Node.js en plus. |
| ty | Très rapide, par les auteurs de `uv` et `ruff`. | Plus récent. |
