---
name: nouveau-projet
description: Concevoir une application de l'idée jusqu'aux tickets. À utiliser quand l'utilisateur veut démarrer ou refaire un projet, ou quand `docs/CONCEPTION.md` indique une étape de conception en cours.
argument-hint: "[ton idée en quelques mots]"
---

# Nouveau projet

Tu conduis l'utilisateur de son idée jusqu'aux premiers tickets. Il parle, tu fais avancer les étapes : il n'a aucune commande à retenir.

Idée donnée au lancement : $ARGUMENTS

## Reprendre ou commencer

Lis `docs/CONCEPTION.md` s'il existe, et reprends à l'étape qu'il indique, sans reposer une question déjà tranchée. Sinon, commence à l'étape 1.

`docs/CONCEPTION.md` est la mémoire du projet. Après chaque étape, mets-le à jour avant de continuer :

```markdown
# Conception : <nom>

**Étape en cours** : <numéro et nom> · **Prochaine action** : <une phrase>

## Problème
## Vocabulaire
## Direction choisie
## Décisions            (une ligne par décision, avec sa raison)
## Directions écartées  (et pourquoi)
## Architecture
## Features             (dans l'ordre ; seule la première est détaillée)
## Questions ouvertes
```

À la création, ajoute au `CLAUDE.md` du projet : « Lire `docs/CONCEPTION.md` au début de chaque session. Si une étape de conception est en cours, appeler le skill `nouveau-projet`. »

## Règles de toutes les étapes

- Français simple, un terme technique expliqué à sa première apparition.
- Une étape se termine par l'accord de l'utilisateur, pas par ton impression que c'est clair.
- Distingue ce que tu as vérifié, avec sa source, de ce que tu supposes.
- Dis franchement quand une idée est mauvaise, déjà bien faite ailleurs ou trop grosse, et propose mieux.
- Les agents neufs reçoivent leur consigne et les textes prévus, **collés dans le message**. Dis-leur de ne pas lire le dossier du projet : ils y trouveraient l'idée de l'utilisateur, et ils sont là pour penser sans elle.
- Rien n'est codé avant la validation des tickets. Une maquette jetable est permise à l'étape 4.

## Session 1 : explorer

### 1. Écouter
Fais raconter le problème : qui le vit, quand, comment on fait aujourd'hui, ce qui agace, à quoi on verrait que c'est réussi, les contraintes (temps, argent, machines, données). Pose quelques questions à la fois. **Ne propose encore aucune solution** : ta première idée limiterait la suite.

Écris deux textes et fais-les valider :
- **Le problème**, sans aucune solution dedans, dans `docs/CONCEPTION.md` ;
- **L'idée de départ** de l'utilisateur, telle quelle, dans `docs/idee-de-depart.md`.

### 2. Chercher
Lance un agent neuf, modèle `sonnet`, avec la consigne de [CHERCHER.md](CHERCHER.md) et le problème seul. Enregistre son rapport dans `docs/recherche.md`. Ouvre toi-même les sources des deux ou trois faits qui pèseront le plus.

### 3. Ouvrir
Lance un autre agent neuf, modèle `opus`, avec la consigne de [OUVRIR.md](OUVRIR.md), le problème et le rapport de recherche.

Présente ensuite toutes les directions, **y compris l'idée de départ**, avec les mêmes critères pour chacune : ce que l'utilisateur obtient, le plus gros risque, l'effort, ce qui existe déjà. Donne ta recommandation. Il peut choisir, mélanger, ou demander un autre tour.

S'il existe une ancienne version du projet, c'est maintenant que tu la lis : ce qu'elle a appris, et ce qui mérite d'être repris.

→ Fin de session.

## Session 2 : décider

### 4. Creuser
Appelle le skill `grilling` sur la direction choisie. Couvre au moins : première version utile, ce qu'on ne fera pas, données et leur source, cas d'erreur, sécurité et vie privée, coût, façon de vérifier que ça marche.

Quand une question se tranche mal avec des mots (un écran, un enchaînement), fabrique une maquette jetable, dans un dossier `maquettes/`, et fais réagir l'utilisateur.

### 5. Chasser les oublis
Lance un agent neuf, modèle `opus`, avec la consigne de [OUBLIS.md](OUBLIS.md), le problème, la direction et les décisions. Trie ce qu'il trouve : écarte ce qui ne change rien, et pose à l'utilisateur seulement les vraies décisions.

→ Fin de session.

## Session 3 : construire

### 6. Architecture
Appelle le skill `codebase-design` pour son vocabulaire. Écris deux ou trois architectures **vraiment différentes**, dont la plus simple qui puisse marcher. Compare-les sur : simplicité, facilité à tester, ce qui se passe si une source ou un outil change, taille des tickets pour un modèle local. Recommande, l'utilisateur choisit.

Liste ensuite les features dans l'ordre. La première doit donner quelque chose d'utilisable de bout en bout, même minuscule.

### 7. Spec et tickets
Suis [SPEC-ET-TICKETS.md](SPEC-ET-TICKETS.md) pour la **première feature seulement**. Les autres attendent ce qu'on aura appris.

Pour terminer, passe `docs/CONCEPTION.md` à « Étape en cours : conception terminée », et indique que la suite se fait avec `/nouvelle-feature`.

## Fin de session

Une session neuve coûte moins cher et n'est pas enfermée dans la discussion précédente. Mets `docs/CONCEPTION.md` à jour : quelqu'un qui n'a pas suivi la discussion doit pouvoir continuer avec ce seul fichier. Puis dis à l'utilisateur, mot pour mot :

> Tape `/clear`, puis écris « on continue ».
