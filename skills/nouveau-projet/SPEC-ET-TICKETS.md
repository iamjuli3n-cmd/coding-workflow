# Écrire la spec et les tickets d'une feature

Repris des skills `to-spec` et `to-tickets` de Matt Pocock, adapté au format de l'orchestrateur `coding-workflow`. Les tickets seront codés par un modèle local, sans personne à qui poser une question.

## 1. La spec

Dans `docs/features/<feature>.md`, une page environ. Elle dit **quoi et pourquoi** ; les tickets disent le détail. Ne répète pas l'un dans l'autre.

- **But** : ce que l'utilisateur pourra faire, en deux phrases.
- **Cas d'usage** : seulement ceux qui changent quelque chose au code. D'abord les cas normaux, puis les cas limites et les erreurs.
- **Décisions** : modules touchés, contrats entre eux, format des données.
- **Tests** : par quelles entrées publiques on vérifie la feature, le moins nombreuses possible.
- **Hors périmètre**.

Fais-la valider. Réponds toi-même à ce que le code ou les documents disent déjà.

## 2. Le découpage

3 à 8 tickets. Au-delà, coupe la feature en deux.

- Chaque ticket traverse tout ce qu'il faut pour donner un résultat vérifiable seul, plutôt qu'une couche technique entière.
- Un ticket tient dans une session d'un modèle local : peu de fichiers à lire, un seul sujet.
- Un rangement nécessaire du code existant passe en premier, dans son propre ticket.
- Une dépendance est déclarée dès qu'un ticket utilise ce qu'un autre ajoute **ou corrige**.

Montre d'abord la liste : titre, dépendances, ce que chaque ticket apporte. Écris les fichiers après accord.

## 3. Les fichiers

Un fichier par ticket, `tickets/NN-titre-court.md`. La numérotation continue celle des tickets existants. Toutes les rubriques sont obligatoires, avec ces titres exacts et jamais vides :

```markdown
# 1 : Titre court

Feature : nom-de-la-feature

## Objectif
Deux phrases : le résultat et sa raison.

## Comportement attendu
- Une règle par ligne, avec ses cas limites.

## Exemples
| Entrée | Résultat |
|---|---|

## Signatures imposées
Fonctions, types et erreurs publics, écrits exactement. « Aucune nouvelle » si rien ne change.

## Scénarios de test
- Décrits, pas codés : cas normal, chaque limite, chaque erreur.

## Fichiers à lire en premier
- `chemin/fichier.py`

## Fichiers ou zones interdits
- `pyproject.toml`

## Hors périmètre
- Ce qu'un développeur serait tenté d'ajouter.

## Dépendances
Aucune

## Règles de code
- Seulement ce que les outils du projet ne vérifient pas.

## Bibliothèques autorisées
Aucune, seulement la bibliothèque standard.
```

Avec des dépendances, écris une ligne `- #N` pour chacune à la place de « Aucune ».

Fixe le contrat, laisse libre l'intérieur des fonctions.

## 4. Relire avant de rendre

Pour chaque règle, prends une valeur à la limite (le seuil exact, une liste vide, deux règles en même temps) : le ticket doit donner **un seul** résultat possible. Calcule chaque exemple à la main ou avec un petit script, jamais de tête. Vérifie que chaque nom de fichier et de signature est le même d'un ticket à l'autre.

Puis vérifie le format, depuis le dossier du projet :

```bash
uv run --system-certs --project ~/Desktop/LABO/coding_workflow python ~/.claude/skills/nouveau-projet/verifier_format.py tickets
```

Corrige jusqu'à ce qu'il réponde « Format correct ».
