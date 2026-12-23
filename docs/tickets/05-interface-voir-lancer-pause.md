# 5 : Interface : voir, lancer, mettre en pause

Feature : boucle-et-interface

## Objectif

Suivre et piloter la boucle depuis une interface Textual utilisable en SSH. Elle ne contient aucune règle de décision.

## Comportement attendu

- Affiche les tickets, leur statut, leurs dépendances, l'étape en cours, le nombre de corrections et le log du ticket sélectionné.
- Propose les quatre lancements du ticket 3 et la pause.
- Reste réactive pendant une étape. Un seul lot à la fois.
- Tout se fait au clavier.
- Quitter pendant un lot demande une pause, puis ferme à la fin de l'étape.
- Au démarrage, un ticket interrompu est signalé et peut être repris.

## Exemples

- `orchestrateur interface --tickets demo/ --scenario s.toml` → ouvre l'interface
- Lancer la feature de démonstration → les statuts changent sans rien rafraîchir
- Pause → « pause demandée », puis « en pause »

## Signatures imposées

```python
class Interface(App[None]):
    def __init__(self, dossier_tickets: Path, agent: Agent,
                 controles: Controles, etat: Etat) -> None: ...
```

## Scénarios de test

- Affichage initial
- Chaque type de lancement
- Pause
- Second lancement refusé pendant un lot
- Reprise d'un ticket interrompu
- Navigation pendant une étape lente

## Fichiers à lire en premier

- `docs/CONCEPTION.md`, § 9
- La maquette validée par l'utilisateur (à faire avant ce ticket)
- Le code des tickets 3 et 4

## Fichiers ou zones interdits

- `docs/CONCEPTION.md`
- Les tests d'acceptation

## Hors périmètre

- GitHub, Git, Docker, OpenCode, vrais modèles, testeur
- Limites de temps et de tokens, verrou de bench
- Actions sur un ticket bloqué, page web

## Dépendances

- #4

## Règles de code

- Python typé
- Vocabulaire du § 2 de `docs/CONCEPTION.md`
- `ruff` et `pytest` sans erreur
- Aucun test qui dépend du réseau

## Bibliothèques autorisées

- Bibliothèque standard
- `pytest`, `ruff`
- `textual`, `pytest-asyncio`
