# 6 : Interface : traiter un ticket bloqué

Feature : boucle-et-interface

## Objectif

Montrer pourquoi un ticket est bloqué et proposer les quatre actions du § 9.

## Comportement attendu

- **Relancer avec un indice** : session neuve qui reçoit l'indice, compteur de corrections remis à zéro.
- **Modifier le ticket** : ouvre l'éditeur, revérifie le format, puis permet de relancer. Un ticket invalide reste bloqué.
- **Corriger soi-même** : repart aux contrôles puis à la relecture, sans codage.
- **Résumé pour Opus** : fichier Markdown de 60 lignes au maximum, avec objectif, causes d'échec et dernières remarques, sans log brut.
- L'historique des échecs est toujours conservé et la numérotation des tentatives continue.

## Exemples

- Ticket bloqué après la tentative 3, indice « arrondir au centime » → tentative 4, indice dans les remarques
- « Corriger soi-même » avec contrôles réussis → relecture, puis validé

## Signatures imposées

`indice` vaut `None` pour une relance après modification du ticket.

```python
def relancer(ticket: Ticket, etat: Etat, indice: str | None) -> None
def reprendre_aux_controles(ticket: Ticket, etat: Etat) -> None
def resume_pour_opus(ticket: Ticket, etat: Etat) -> str
```

## Scénarios de test

- Chacune des quatre actions
- Indice vide refusé
- Ticket modifié devenu invalide
- Actions absentes si le ticket n'est pas bloqué
- Résumé limité à 60 lignes
- Tickets dépendants débloqués après validation

## Fichiers à lire en premier

- `docs/CONCEPTION.md`, § 9 et 12
- Le code des tickets 2 et 5

## Fichiers ou zones interdits

- `docs/CONCEPTION.md`
- Les tests d'acceptation

## Hors périmètre

- GitHub, Git, Docker, OpenCode, vrais modèles, testeur
- Limites de temps et de tokens, verrou de bench
- Envoyer le résumé à Opus

## Dépendances

- #5

## Règles de code

- Python typé
- Vocabulaire du § 2 de `docs/CONCEPTION.md`
- `ruff` et `pytest` sans erreur
- Aucun test qui dépend du réseau

## Bibliothèques autorisées

- Bibliothèque standard
- `pytest`, `ruff`
- `textual`, `pytest-asyncio`
