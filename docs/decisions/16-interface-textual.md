# 16. Une interface dans le terminal, avec Textual

**Origine** : la disposition « tableau » est ton choix. Textual est une recommandation acceptée le 2026-12-28. Tu comptes surtout suivre l'avancement sur GitHub (voir [06](06-tickets.md)).

## Problème

Tu dois voir l'avancement, lancer des tickets et débloquer ceux qui sont coincés, sur la tour ou depuis le portable.

## Options

| Option | Pour | Contre |
|---|---|---|
| **Textual** (terminal) | Fonctionne à distance par SSH. Même langage que l'orchestrateur. | Moins beau et moins libre qu'une page web. |
| Page web | Plus agréable, utilisable sur téléphone. | Un serveur à sécuriser, plus de code. |
| Commandes seules | Le plus simple. | Difficile de suivre plusieurs tickets. |

## Choix

Textual. L'interface affiche et transmet tes demandes, mais ne décide rien. Une page web pourrait donc la remplacer ou s'ajouter sans toucher à la boucle.

## Mini-cours

SSH ouvre un terminal sur un autre PC. Une interface dessinée avec du texte y passe sans rien installer de plus : tu peux suivre la tour depuis le portable, si les deux sont sur le même réseau.
