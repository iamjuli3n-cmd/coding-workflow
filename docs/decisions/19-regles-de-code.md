# 19. Deux fichiers de règles : les bases et les erreurs fréquentes

**Origine** : ton idée, le 2026-12-30. Je proposais un seul fichier.

## Problème

Un agent peut écrire du code qui passe les tests sans être de bonne qualité. Mais chaque règle ajoutée prend de la place dans sa mémoire.

## Options

| Option | Pour | Contre |
|---|---|---|
| Un seul gros fichier | Tout au même endroit. | Lu en entier à chaque ticket, même inutilement. |
| **Des bases courtes, et les erreurs à part** | Contexte léger au premier essai, aide ciblée ensuite. | Deux fichiers à tenir. |
| Aucun fichier | Rien à écrire. | Mêmes erreurs à chaque ticket. |

## Choix

- `python.md`, une page maximum : les bases d'un code professionnel. Toujours lu.
- `python-erreurs.md` : les erreurs fréquentes du modèle. Lu seulement après un échec.
- Une erreur y entre si elle est revenue au moins deux fois **et** que tu l'acceptes.
- Ce qu'un outil comme `ruff` peut vérifier devient un contrôle, pas une règle écrite.
- **Vitesse** : si le volume de données compte, le ticket donne un objectif, par exemple « 20 000 lignes en moins de 2 secondes ». Il devient un test d'acceptation.

## Mini-cours

**O(n²)** veut dire que doubler les données multiplie le travail par quatre. Avec 100 lignes, personne ne le voit. Avec 20 000, le programme passe de l'instant à plusieurs secondes, voire minutes. Un test avec peu de données ne le montre pas, d'où l'objectif de vitesse.

Source, lue en résumé : [Evaluating AGENTS.md](https://arxiv.org/html/2602.11988v1). Les fichiers de consignes n'ont pas amélioré la réussite et ont coûté plus de 20 % en plus. Les auteurs conseillent le strict minimum.

## Codé le 2026-12-30

`regles/python.md` et `regles/python-erreurs.md`, désignés dans `projet.toml`. Le premier est **à valider par toi**. Le second est vide. Le bilan propose les erreurs revenues au moins deux fois, et c'est toi qui les ajoutes.

`ruff` vérifie en plus la complexité des fonctions (`C90`), les boucles inutiles (`PERF`) et les constructions maladroites (`C4`).

**En anglais**, ton choix du 2026-12-30 : ces fichiers s'adressent au modèle, qui comprend sans doute mieux l'anglais. Ce n'est pas mesuré. Les tickets et les consignes restent en français.
