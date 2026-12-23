# 2 : Échecs, corrections et ticket bloqué

Feature : boucle-et-interface

## Objectif

Renvoyer le travail au codeur quand les contrôles ou la relecture échouent. Bloquer le ticket après trois corrections ratées, avec un court rapport.

## Comportement attendu

- Contrôles en échec → correction dans la **même** session.
- Relecture bloquante → correction dans une session **neuve**, avec les remarques, puis nouveaux contrôles et nouvelle relecture.
- Le compteur est commun aux deux causes. Le premier codage n'est pas une correction : il y a donc 4 codages au maximum.
- Ambiguïté signalée par l'agent → blocage immédiat.
- Les tentatives sont numérotées en continu (0, 1, 2…) et la cause de chaque échec est conservée (§ 12).
- Le scénario associe une réponse à un ticket, une tentative et une étape (`codage`, `controles` ou `relecture`).

## Exemples

Ce scénario donne « validé » après 1 correction :

```toml
[ticket-1.tentative-0]
controles = "echec : test_total"
```

- Contrôles en échec aux tentatives 0, 1, 2 et 3 → « bloqué », rapport avec 4 causes, code de sortie 1
- `codage = "ambigu : arrondi non précisé"` → « bloqué », 0 correction

## Signatures imposées

```python
Echec(tentative: int, etape: Etape, messages: tuple[str, ...])
def rapport_blocage(ticket: Ticket, etat: Etat) -> str
```

## Scénarios de test

- Succès à la 3e correction
- Blocage après la 3e correction ratée
- Causes mélangées : 2 échecs de contrôles, 2 de relecture
- Ambiguïté
- Session gardée ou renouvelée selon la cause

## Fichiers à lire en premier

- `docs/CONCEPTION.md`, § 5.3, 11 et 12
- La boucle écrite au ticket 1

## Fichiers ou zones interdits

- `docs/CONCEPTION.md`
- Les tests d'acceptation

## Hors périmètre

- GitHub, Git, Docker, OpenCode, vrais modèles, testeur
- Limites de temps et de tokens, verrou de bench
- Relancer un ticket bloqué

## Dépendances

- #1

## Règles de code

- Python typé
- Vocabulaire du § 2 de `docs/CONCEPTION.md`
- `ruff` et `pytest` sans erreur
- Aucun test qui dépend du réseau

## Bibliothèques autorisées

- Bibliothèque standard
- `pytest`, `ruff`
