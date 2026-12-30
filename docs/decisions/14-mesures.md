# 14. Cinq passages, un seul changement à la fois

**Origine** : recommandation acceptée le 2026-12-28.

## Problème

Beaucoup de choix attendent une mesure : moteur, harness, testeur, relecture, méthode de correction. Un modèle ne répond pas toujours pareil, donc un seul essai ne prouve rien.

## Options

| Option | Pour | Contre |
|---|---|---|
| Un passage | Rapide. | Le hasard peut décider. |
| **Cinq passages** | Montre les gros écarts. | 25 tickets par configuration. |
| Vingt passages ou plus | Montre aussi de petits écarts. | Très long sur une seule carte. |

## Choix

Cinq passages des cinq exercices par configuration, en ne changeant qu'une chose à la fois. On note pour chacun :

- les tickets réussis, et les tentatives avec la cause de chaque échec ;
- le temps total et le temps par étape ;
- les appels d'outils ratés ;
- les signalements, justifiés ou non.

**Ordre proposé** : moteur, harness, testeur, méthode de correction, relecture. Chaque choix sert de base au suivant.

## Mini-cours

Si on change le moteur et le harness ensemble et que le résultat s'améliore, on ne sait pas lequel a aidé.

Avec 25 tickets, un écart de 15 à 20 réussites est encourageant, un écart de 19 à 20 ne veut rien dire. Dans ce cas, on garde le plus simple ou le plus rapide.

## 2026-12-30 : un second examen, plus difficile

**Origine** : recommandation acceptée.

DeepSeek a réussi les 5 exercices du premier coup. Avec une note déjà maximale, aucune amélioration ne se verrait. Le second examen (`mini-repo/difficile/`) part d'un petit projet existant : un bug à trouver, une modification sur plusieurs fichiers, un traitement lent, du code à réutiliser et un ticket dont deux autres dépendent.

Le premier examen reste une vérification rapide. On repasse le second après chaque évolution du workflow, et on ne garde que ce qui aide.

## Codé le 2026-12-30

`orchestrateur mesurer mini-repo/difficile/mesure.toml --etat .essais/mesure-difficile` passe l'examen avec chaque configuration et écrit un tableau dans `resultats.md`.

- **Une configuration** : un `projet.toml` (modèle, règles, contrôles) et une version du workflow, prise dans Git. La mesure livrée compare « avant » (`3a03594`) et « apres ». Elle change plusieurs choses à la fois : elle dit si l'ensemble aide, pas quelle nouveauté aide.
- **Les configurations alternent**, pour qu'un ralentissement passager gêne tout le monde.
- **Une mesure interrompue reprend** où elle en était. Une panne ou la limite gratuite ne compte pas comme un échec.
- **Le hasard est calculé** : le tableau prévient quand l'écart est trop petit pour conclure (test de Fisher). C'est une aide, pas une preuve : les cinq passages d'un même ticket se ressemblent.
