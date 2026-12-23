# 1 : Un ticket va au bout avec le faux agent

Feature : boucle-et-interface

## Objectif

Lire un ticket dans un fichier Markdown et lui faire suivre codage → contrôles → relecture → validé. L'état est enregistré après chaque étape.

## Comportement attendu

- Le ticket suit la forme du présent fichier : `# <numéro> : <titre>`, une ligne `Feature : <nom>`, puis les 11 rubriques du § 6 en titres `##`.
- S'il manque une rubrique ou si elle est vide, le ticket est refusé avant tout lancement et le message nomme la rubrique. « Aucune » est une valeur acceptée.
- La rubrique « Dépendances » contient « Aucune » ou une liste de lignes `- #<numéro>`, éventuellement suivies d'un commentaire.
- Codeur et relecteur ont des sessions différentes.
- L'état est dans `.orchestrateur/etat.json`, remplacé d'un seul coup pour ne jamais être à moitié écrit. Chaque ticket a son log.
- Le faux agent et les faux contrôles lisent leurs réponses dans un fichier de scénario TOML. Ce que le scénario ne précise pas réussit.
- `orchestrateur` est un nom de paquet provisoire.

## Exemples

- `orchestrateur lancer --ticket 1 --tickets demo/ --scenario vide.toml` → `Ticket 1 : validé`, code de sortie 0
- Ticket sans « Exemples » → `Ticket 1 refusé : rubrique « Exemples » manquante`, code de sortie 2

## Signatures imposées

Pseudo-code pour les énumérations et les structures de données. Les attributs et méthodes de `Etat` sont libres.

```python
class Statut(StrEnum):  A_FAIRE, EN_COURS, VALIDE, BLOQUE
class Etape(StrEnum):   CODAGE, CONTROLES, RELECTURE
class Verdict(StrEnum): OK, ECHEC, AMBIGU

Ticket(numero: int, titre: str, feature: str,
       dependances: tuple[int, ...], rubriques: dict[str, str])
Demande(ticket: Ticket, etape: Etape, session: str,
        tentative: int, remarques: tuple[str, ...])
Resultat(verdict: Verdict, messages: tuple[str, ...])

class Agent(Protocol):
    def executer(self, demande: Demande) -> Resultat: ...
class Controles(Protocol):
    def verifier(self, ticket: Ticket, tentative: int) -> Resultat: ...

def lire_ticket(chemin: Path) -> Ticket
def executer_ticket(ticket: Ticket, agent: Agent,
                    controles: Controles, etat: Etat) -> Statut
```

## Scénarios de test

- Parcours réussi, étapes dans l'ordre
- Rubrique absente
- Rubrique vide
- Sessions du codeur et du relecteur distinctes
- État relu identique après écriture

## Fichiers à lire en premier

- `docs/CONCEPTION.md`, § 2, 5.3 et 6

## Fichiers ou zones interdits

- `docs/CONCEPTION.md`
- Les tests d'acceptation

## Hors périmètre

- GitHub, Git, Docker, OpenCode, vrais modèles, testeur
- Limites de temps et de tokens, verrou de bench
- Échecs, plusieurs tickets, reprise

## Dépendances

Aucune

## Règles de code

- Python typé
- Vocabulaire du § 2 de `docs/CONCEPTION.md`
- `ruff` et `pytest` sans erreur
- Aucun test qui dépend du réseau

## Bibliothèques autorisées

- Bibliothèque standard
- `pytest`, `ruff`
