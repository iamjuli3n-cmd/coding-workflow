---
name: nouvelle-feature
description: Concevoir une nouvelle feature dans un projet existant, de l'idée jusqu'aux tickets. À utiliser quand l'utilisateur veut ajouter ou repenser une feature, ou quand un fichier de `docs/features/` indique une conception en cours.
argument-hint: "[la feature en quelques mots]"
---

# Nouvelle feature

Même esprit que le skill `nouveau-projet`, dans un projet qui existe déjà : tu challenges l'idée avec ce qui se fait ailleurs **et** avec ce que ce projet permet.

Feature demandée : $ARGUMENTS

Les consignes des agents neufs sont dans le dossier voisin : `${CLAUDE_SKILL_DIR}/../nouveau-projet/`.

## Reprendre ou commencer

Lis `docs/CONCEPTION.md`, puis le code et les décisions qui touchent à la feature. S'il n'y a pas de `docs/CONCEPTION.md`, lis le `README.md`, le `CLAUDE.md` et les documents du projet.

La mémoire de cette conception est `docs/features/<feature>.md`, qui deviendra la spec. Écris en tête « **Étape en cours** » et « **Prochaine action** », et mets-les à jour après chaque étape. S'il existe déjà, reprends à cette étape.

Règles : français simple ; chaque étape se termine par l'accord de l'utilisateur ; sépare ce qui est vérifié de ce qui est supposé ; dis franchement quand une idée est mauvaise ou inutile ; aucun code avant la validation des tickets.

## 1. Écouter
Quel problème, pour qui, à quoi on verrait que c'est réussi. Écris le besoin **sans solution**, et à part l'idée de l'utilisateur.

Dis ensuite quelle profondeur tu conseilles, et pourquoi :
- **complète** : la feature change ce que le projet sait faire, ou le domaine est nouveau. Toutes les étapes ;
- **courte** : elle prolonge ce qui existe. Passe les étapes 2 et 3.

## 2. Chercher
Agent neuf, modèle `sonnet`, consigne `CHERCHER.md`, avec le besoin et deux lignes sur le projet. Enregistre son rapport dans `docs/features/<feature>-recherche.md`.

## 3. Ouvrir
Agent neuf, modèle `opus`, consigne `OUVRIR.md`, avec le besoin, la recherche et les contraintes du projet.

Classe toi-même chaque direction, idée de l'utilisateur comprise, d'après le code réel : **possible maintenant**, **possible après un changement** (lequel), **impossible ou déconseillé** (pourquoi). Dis ce que fait l'industrie et ce qu'elle évite. Recommande, l'utilisateur choisit.

## 4. Creuser
Appelle le skill `grilling` sur la direction choisie. Signale toute contradiction avec une décision déjà prise : c'est l'utilisateur qui décide de la rouvrir.

## 5. Chasser les oublis
En profondeur complète : agent neuf, modèle `opus`, consigne `OUBLIS.md`, avec le besoin, la direction, les décisions et un résumé de ce que fait déjà le projet. Pose à l'utilisateur seulement les vraies décisions.

En profondeur complète, propose ici une session neuve : mets le fichier à jour, puis dis « Tape `/clear`, puis `/nouvelle-feature on continue` ».

## 6. Architecture, si la structure change
Seulement si la feature ajoute un module, une source de données ou une dépendance, ou modifie un contrat existant. Compare deux solutions, dont celle qui touche le moins au code. Mets `docs/CONCEPTION.md` à jour après le choix.

## 7. Spec et tickets
Suis `SPEC-ET-TICKETS.md`. Pour terminer, remplace l'étape en cours par « conception terminée ».
