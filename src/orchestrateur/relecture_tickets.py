"""Avant de coder : un autre modèle que l'auteur cherche ce que le ticket laisse deviner.

Rien n'est bloqué ni modifié. L'utilisateur lit les questions et précise ses tickets, ou lance.
"""

import hashlib
import re
import threading
from collections.abc import Sequence

from orchestrateur.etat import Etat
from orchestrateur.lecture import ecrire_ticket
from orchestrateur.modele import Agent, Demande, Etape, Refus, Statut, Ticket

_DEPENDANCE = re.compile(r"dépendance\s*:\s*#?(\d+)", re.IGNORECASE)


def tickets_a_relire(tickets: Sequence[Ticket], etat: Etat) -> list[Ticket]:
    """Les tickets pas encore commencés, nouveaux ou modifiés depuis leur dernière relecture."""
    return [
        t
        for t in tickets
        if etat.statut(t.numero) is Statut.A_FAIRE
        and etat.suivi(t.numero).ticket_relu != _empreinte(t)
    ]


def relire_tickets(
    tickets: Sequence[Ticket], agent: Agent, etat: Etat, pause: threading.Event
) -> None:
    for ticket in tickets_a_relire(tickets, etat):
        if pause.is_set():
            return
        suivi = etat.suivi(ticket.numero)
        suivi.sessions_ouvertes += 1
        session = f"ticket-{ticket.numero}-ticket-{suivi.sessions_ouvertes}"
        autres = tuple(
            f"- #{t.numero}, {t.titre} : {' '.join(t.rubriques['Objectif'].split())}"
            for t in tickets
            if t.numero != ticket.numero
        )
        etat.noter(ticket.numero, str(Etape.TICKET))
        try:
            avis = agent.executer(Demande(ticket, Etape.TICKET, session, 0, autres))
        except Refus as refus:
            etat.noter(ticket.numero, f"{Etape.TICKET} interrompue : {refus}")
            raise
        connus = {t.numero for t in tickets} - {ticket.numero, *ticket.dependances}
        suivi.questions = tuple(x for x in avis.signalements if _utile(x, connus))
        suivi.ticket_relu = _empreinte(ticket)
        suivi.evenements += tuple(f"Question sur le ticket\n{x}" for x in suivi.questions)
        etat.enregistrer()
        etat.noter(ticket.numero, f"{Etape.TICKET} → {len(suivi.questions)} question(s)")


def questions_ouvertes(ticket: Ticket, etat: Etat) -> tuple[str, ...]:
    """Vide si le ticket a été modifié depuis, ou s'il est déjà commencé."""
    suivi = etat.suivi(ticket.numero)
    if suivi.statut is not Statut.A_FAIRE or suivi.ticket_relu != _empreinte(ticket):
        return ()
    return suivi.questions


def _utile(question: str, connus: set[int]) -> bool:
    """Écarte une dépendance déjà déclarée, ou vers un ticket qui n'existe pas."""
    trouve = _DEPENDANCE.match(question)
    return trouve is None or int(trouve[1]) in connus


def _empreinte(ticket: Ticket) -> str:
    return hashlib.sha256(ecrire_ticket(ticket).encode()).hexdigest()
