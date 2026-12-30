"""Vocabulaire partagé : tickets, étapes, et contrats de l'agent et des contrôles."""

from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol


class Statut(StrEnum):
    A_FAIRE = "à faire"
    EN_COURS = "en cours"
    A_VERIFIER = "à vérifier"  # attend l'arbitre
    VALIDE = "validé"
    BLOQUE = "bloqué"


class Etape(StrEnum):
    CODAGE = "codage"
    CONTROLES = "contrôles"
    RELECTURE = "relecture"
    ARBITRAGE = "arbitrage"
    DIAGNOSTIC = "diagnostic"
    TICKET = "relecture du ticket"  # avant le lot, hors de la boucle


class Verdict(StrEnum):
    OK = "ok"
    ECHEC = "échec"


@dataclass(frozen=True)
class Ticket:
    numero: int
    titre: str
    feature: str
    dependances: tuple[int, ...]
    rubriques: dict[str, str]


@dataclass(frozen=True)
class Demande:
    ticket: Ticket
    etape: Etape
    session: str
    tentative: int
    remarques: tuple[str, ...]  # la note : ce qui a échoué avant
    de_zero: bool = False  # repartir du code validé, sans l'ancien code
    ancienne_session: str | None = None  # celle qui a échoué, pour lui demander un résumé


@dataclass(frozen=True)
class Resultat:
    verdict: Verdict
    messages: tuple[str, ...] = ()
    # Doutes de l'agent (ticket ambigu, test faux). Ils n'arrêtent pas le travail.
    signalements: tuple[str, ...] = ()
    test: str = ""  # la preuve du relecteur


@dataclass(frozen=True)
class Echec:
    tentative: int
    etape: Etape
    messages: tuple[str, ...]


@dataclass(frozen=True)
class Essai:
    """Un test du relecteur, lancé par l'orchestrateur."""

    echoue: bool  # faux aussi si le test est inutilisable : il ne prouve alors rien
    sortie: str = ""


class Agent(Protocol):
    def executer(self, demande: Demande) -> Resultat: ...


class Controles(Protocol):
    def verifier(self, ticket: Ticket, tentative: int) -> Resultat: ...

    def essayer(self, ticket: Ticket, tentative: int, test: str) -> Essai: ...

    def integrer(self, ticket: Ticket, tests: tuple[str, ...]) -> tuple[str, ...]:
        """Ajoute le ticket au code validé, avec les tests du relecteur. Rend ce qui a été fait."""


class Refus(Exception):
    """Demande impossible à satisfaire : rien n'a été lancé."""


class Panne(Refus):
    """L'agent n'a pas pu travailler (réseau, limite). L'étape sera reprise, sans correction."""
