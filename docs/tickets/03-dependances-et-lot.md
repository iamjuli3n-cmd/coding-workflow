# 3 : Dépendances et choix du lot

Feature : boucle-et-interface

## Objectif

Enchaîner plusieurs tickets en respectant leurs dépendances. L'utilisateur choisit un ticket, N tickets, une feature ou tout ce qui est débloqué.

## Comportement attendu

- Un ticket est débloqué quand toutes ses dépendances sont validées. À égalité, le plus petit numéro passe d'abord.
- Le choix est recalculé après chaque ticket : une validation peut en débloquer d'autres.
- Un ticket bloqué n'arrête que ceux qui dépendent de lui, même indirectement.
- Dépendance inconnue ou en boucle → tout est refusé avant le lancement.
- Demander un ticket non débloqué → refus qui nomme les dépendances manquantes.

## Exemples

Avec 2 et 3 qui dépendent de 1, et 4 qui dépend de 2 :

- `lancer --feature demo` → 1, 2, 3, 4
- Même commande, 2 se bloque → 1 validé, 2 bloqué, 3 validé, 4 à faire
- `lancer --nombre 2` → 1, 2

## Signatures imposées

```python
Choix(ticket: int | None, nombre: int | None, feature: str | None)  # tout à None = tout
def verifier_dependances(tickets: Sequence[Ticket]) -> None
def prochain_ticket(tickets: Sequence[Ticket], etat: Etat,
                    choix: Choix, deja_lances: Set[int]) -> Ticket | None
def executer_lot(tickets: Sequence[Ticket], choix: Choix, agent: Agent,
                 controles: Controles, etat: Etat) -> None
```

## Scénarios de test

- Les trois exemples ci-dessus
- Boucle 1 → 2 → 1
- Dépendance inconnue
- Ticket demandé non débloqué
- Rien à lancer

## Fichiers à lire en premier

- `docs/CONCEPTION.md`, § 2, 5.3 et 9
- Le code des tickets 1 et 2

## Fichiers ou zones interdits

- `docs/CONCEPTION.md`
- Les tests d'acceptation

## Hors périmètre

- GitHub, Git, Docker, OpenCode, vrais modèles, testeur
- Limites de temps et de tokens, verrou de bench
- Exécution en parallèle, PR de fin de feature

## Dépendances

- #2

## Règles de code

- Python typé
- Vocabulaire du § 2 de `docs/CONCEPTION.md`
- `ruff` et `pytest` sans erreur
- Aucun test qui dépend du réseau

## Bibliothèques autorisées

- Bibliothèque standard
- `pytest`, `ruff`
