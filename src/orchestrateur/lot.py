"""Dépendances entre tickets et choix du prochain à lancer."""

from collections.abc import Sequence, Set
from dataclasses import dataclass
from graphlib import CycleError, TopologicalSorter

from orchestrateur.etat import Etat
from orchestrateur.modele import Refus, Statut, Ticket


@dataclass(frozen=True)
class Choix:
    """Ce que l'utilisateur veut lancer. Tout à None : tout ce qui est débloqué."""

    ticket: int | None = None
    nombre: int | None = None
    feature: str | None = None

    def __post_init__(self) -> None:
        if sum(x is not None for x in (self.ticket, self.nombre, self.feature)) > 1:
            raise Refus("Choisir soit un ticket, soit un nombre, soit une feature")
        if self.nombre is not None and self.nombre < 1:
            raise Refus("Le nombre de tickets doit être au moins 1")

    def retient(self, ticket: Ticket) -> bool:
        if self.ticket is not None:
            return ticket.numero == self.ticket
        return self.feature is None or ticket.feature == self.feature


def verifier_dependances(tickets: Sequence[Ticket]) -> None:
    connus = {t.numero for t in tickets}
    for ticket in tickets:
        for dependance in ticket.dependances:
            if dependance not in connus:
                raise Refus(f"Ticket {ticket.numero} : dépendance inconnue #{dependance}")
    try:
        TopologicalSorter({t.numero: t.dependances for t in tickets}).prepare()
    except CycleError as erreur:
        # graphlib donne le cycle dans le sens « est requis par » : on l'inverse.
        boucle = " → ".join(str(n) for n in reversed(erreur.args[1]))
        raise Refus(f"Dépendances en boucle : {boucle}") from erreur


def dependances_manquantes(ticket: Ticket, etat: Etat) -> list[int]:
    return [n for n in ticket.dependances if etat.statut(n) is not Statut.VALIDE]


def verifier_choix(tickets: Sequence[Ticket], etat: Etat, choix: Choix) -> None:
    retenus = [t for t in tickets if choix.retient(t)]
    if choix.feature is not None and not retenus:
        raise Refus(f"Feature inconnue : {choix.feature}")
    if choix.ticket is None:
        return
    if not retenus:
        raise Refus(f"Ticket {choix.ticket} inconnu")
    ticket = retenus[0]
    if etat.statut(ticket.numero) is Statut.BLOQUE:
        raise Refus(f"Ticket {ticket.numero} bloqué : il attend une décision de l'utilisateur")
    if manquantes := dependances_manquantes(ticket, etat):
        liste = ", ".join(f"#{n}" for n in manquantes)
        raise Refus(f"Ticket {ticket.numero} non débloqué : attend {liste}")


def prochain_ticket(
    tickets: Sequence[Ticket], etat: Etat, choix: Choix, deja_lances: Set[int]
) -> Ticket | None:
    complet = choix.nombre is not None and len(deja_lances) >= choix.nombre
    candidats = [
        t
        for t in tickets
        if choix.retient(t)
        and (
            # L'arbitre revient sur un ticket déjà lancé dans ce lot.
            etat.statut(t.numero) is Statut.A_VERIFIER
            and (not complet or t.numero in deja_lances)
            or (
                etat.statut(t.numero) in (Statut.A_FAIRE, Statut.EN_COURS)
                and not complet
                and t.numero not in deja_lances
            )
        )
        and not dependances_manquantes(t, etat)
    ]

    def priorite(ticket: Ticket) -> tuple[int, int]:
        statut = etat.statut(ticket.numero)
        if statut is Statut.EN_COURS:
            return 0, ticket.numero  # interrompu : on le finit d'abord
        if statut is Statut.A_VERIFIER:
            # L'arbitre passe à la fin du lot, sauf si d'autres tickets attendent celui-ci.
            attendu = any(choix.retient(t) for t in tickets_en_attente(ticket, tickets, etat))
            return 1 if attendu else 3, ticket.numero
        return 2, ticket.numero

    return min(candidats, key=priorite, default=None)


def tickets_en_attente(ticket: Ticket, tickets: Sequence[Ticket], etat: Etat) -> list[Ticket]:
    """Les tickets non validés qui dépendent de celui-ci, directement ou non."""
    touches = {ticket.numero}
    while nouveaux := {
        t.numero for t in tickets if t.numero not in touches and touches & set(t.dependances)
    }:
        touches |= nouveaux
    return [
        t
        for t in tickets
        if t.numero in touches - {ticket.numero} and etat.statut(t.numero) is not Statut.VALIDE
    ]
