# 4 : Pause, coupure et reprise

Feature : boucle-et-interface

## Objectif

S'arrêter proprement à la demande, et repartir correctement après un arrêt brutal.

## Comportement attendu

- Pause (Ctrl+C dans la commande) : l'étape en cours se termine, est enregistrée, puis tout s'arrête.
- Coupure : l'étape interrompue repart de zéro, les étapes terminées ne sont pas refaites.
- Une coupure ne compte pas comme une correction ratée.
- Un codage interrompu repart dans une session neuve, avec les remarques précédentes.
- Le ticket interrompu passe avant les autres.
- État illisible → arrêt avec un message clair, jamais d'effacement automatique.
- Dans un scénario, la valeur `coupure` tue le programme pendant l'étape.

## Exemples

- `controles = "coupure"` tue le programme. Relancé avec un scénario sans coupure, il reprend aux contrôles, sans nouveau codage.
- Pause pendant le codage → codage enregistré, contrôles non lancés

## Signatures imposées

`executer_ticket` et `executer_lot` reçoivent un paramètre de plus :

```python
pause: threading.Event
```

## Scénarios de test

- Coupure à chacune des 3 étapes
- Coupure pendant la 2e correction : compteur conservé
- Pause entre deux étapes, et entre deux tickets
- État corrompu

## Fichiers à lire en premier

- `docs/CONCEPTION.md`, § 5.3, 9 et 11
- Le code de l'état et de la boucle

## Fichiers ou zones interdits

- `docs/CONCEPTION.md`
- Les tests d'acceptation

## Hors périmètre

- GitHub, Git, Docker, OpenCode, vrais modèles, testeur
- Limites de temps et de tokens, verrou de bench
- Deux orchestrateurs lancés en même temps

## Dépendances

- #3

## Règles de code

- Python typé
- Vocabulaire du § 2 de `docs/CONCEPTION.md`
- `ruff` et `pytest` sans erreur
- Aucun test qui dépend du réseau

## Bibliothèques autorisées

- Bibliothèque standard
- `pytest`, `ruff`
