"""Vocabulaire partagé : tickets, étapes, et contrats de l'agent et des contrôles."""

from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol


class Statut(StrEnum):
    A_FAIRE = "à faire"
    EN_COURS = "en cours"
    VALIDE = "validé"
    BLOQUE = "bloqué"


class Etape(StrEnum):
    CODAGE = "codage"
    CONTROLES = "contrôles"
    RELECTURE = "relecture"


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
    remarques: tuple[str, ...]


@dataclass(frozen=True)
class Resultat:
    verdict: Verdict
    messages: tuple[str, ...] = ()
    # Doutes de l'agent (ticket ambigu, test faux). Ils n'arrêtent pas le travail.
    signalements: tuple[str, ...] = ()


@dataclass(frozen=True)
class Echec:
    tentative: int
    etape: Etape
    messages: tuple[str, ...]


class Agent(Protocol):
    def executer(self, demande: Demande) -> Resultat: ...


class Controles(Protocol):
    def verifier(self, ticket: Ticket, tentative: int) -> Resultat: ...


class Refus(Exception):
    """Demande impossible à satisfaire : rien n'a été lancé."""


class Panne(Refus):
    """L'agent n'a pas pu travailler (réseau, limite). L'étape sera reprise, sans correction."""
