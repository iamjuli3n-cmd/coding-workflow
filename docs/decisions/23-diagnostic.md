# 23. Un diagnostic quand un ticket bloque

**Origine** : ton idée, le 2026-12-30 : récupérer ce qu'a fait l'agent et le confier à quelqu'un d'autre.

## Problème

Après quatre échecs, on sait **que** le ticket a raté, pas **pourquoi** : mauvais ticket, mauvais projet ou mauvais agent ?

## Choix

Une session neuve lit le ticket, le code, les échecs et les quinze dernières actions de l'agent. Elle choisit une cause :

- **ticket** mal posé ;
- **projet** : le code existant ou sa structure empêche d'y arriver ;
- **développeur** : le ticket est faisable, à découper ou à confier à un modèle plus fort.

Elle passe quand un ticket se bloque, et quand l'agent dépasse son temps. Dans ce second cas, son avis rejoint la note de l'essai suivant.

**Son avis ne décide de rien.** Il va dans le bilan, sur l'issue et dans le résumé donné à Claude.

## Codé le 2026-12-30

OpenCode garde les réflexions, les actions et leurs résultats après une coupure : vérifié sur une session arrêtée par la limite gratuite. Un morceau de réflexion coupé en plein milieu peut être perdu : pas encore vérifié.

## Mini-cours

Séparer celui qui travaille de celui qui juge évite qu'un modèle défende sa propre erreur. C'est la même idée que la relecture par une session neuve.
