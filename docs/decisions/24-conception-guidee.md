# 24. Deux skills guident la conception, du besoin aux tickets

**Origine** : ton choix, le 2026-12-31. Tu voulais une méthode pour tous tes projets, sans commandes à retenir.

## Problème

Le grilling creuse bien une idée, mais il part de celle qu'on lui donne. Rien n'oblige à regarder ce qui existe, ni à proposer autre chose. Dans une étude, sept modèles trouvent moins de la moitié des besoins que l'utilisateur n'a pas dits.

## Options

| Option | Pour | Contre |
|---|---|---|
| Lancer chaque skill de Matt Pocock à la main | Rien à écrire. | Il faut se souvenir de l'ordre. |
| Un fichier de méthode copié dans chaque projet | Simple. | Dix projets, dix versions. |
| **Un skill commun, et l'avancement dans chaque projet** | Une seule méthode à améliorer. | Un skill à entretenir. |

## Choix

- `/nouveau-projet` : écouter, chercher, ouvrir, creuser, chasser les oublis, architecture, puis spec et tickets.
- `/nouvelle-feature` : la même chose dans un projet existant. Une petite feature saute la recherche.
- L'avancement est dans `docs/CONCEPTION.md` du projet. Après `/clear`, « on continue » suffit.
- **Tu parles à un seul agent.** Il en lance d'autres pour chercher, ouvrir et trouver les oublis. Ils ne voient pas ton idée, ou pas la discussion, pour ne pas être enfermés dedans.
- Sonnet cherche. Opus fait le reste.
- `to-spec` et `to-tickets` ne sont pas appelés : ils n'acceptent d'être lancés que par toi, et leurs tickets n'ont pas nos rubriques. Leurs bonnes idées sont dans `SPEC-ET-TICKETS.md`.
- `grilling` et `codebase-design` sont appelés sans être modifiés.

## À vérifier

Aucun essai pour l'instant. Au premier projet, noter : une direction ou un oubli que tu n'aurais pas trouvé, les étapes inutiles, et le quota consommé.

## Mini-cours

Un **skill** est un dossier avec un fichier `SKILL.md`. En haut, un nom et une description, que Claude voit toujours. En dessous, les instructions, qu'il ne lit qu'au moment de s'en servir. Un long skill ne coûte donc presque rien tant qu'il ne sert pas.

Dire « tu es un expert » ne rend en général pas les réponses plus justes. Donner de vraies informations et une tâche précise est plus prometteur.

Sources : [besoins non dits](https://arxiv.org/abs/2602.18306), [diversité des idées](https://arxiv.org/abs/2602.20408), [rôle d'expert](https://arxiv.org/abs/2512.05858), les deux premières lues en résumé, la dernière dans un compte rendu de recherche. [Documentation des skills](https://code.claude.com/docs/en/skills).
