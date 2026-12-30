"""La boucle : codage, contrôles, relecture, corrections. Un modèle ne décide jamais de la fin."""

import threading
from collections.abc import Sequence, Set

from orchestrateur.etat import Etat, Suivi
from orchestrateur.lot import Choix, prochain_ticket, verifier_choix, verifier_dependances
from orchestrateur.modele import (
    Agent,
    Controles,
    Demande,
    Echec,
    Etape,
    Refus,
    Resultat,
    Statut,
    Ticket,
    Verdict,
)

CORRECTIONS_MAX = 3


def executer_lot(
    tickets: Sequence[Ticket],
    choix: Choix,
    agent: Agent,
    controles: Controles,
    etat: Etat,
    pause: threading.Event,
) -> None:
    verifier_dependances(tickets)
    verifier_choix(tickets, etat, choix)
    deja_lances: Set[int] = frozenset()
    while not pause.is_set():
        # Recalculé à chaque tour : une validation peut débloquer d'autres tickets.
        ticket = prochain_ticket(tickets, etat, choix, deja_lances)
        if ticket is None:
            return
        deja_lances = deja_lances | {ticket.numero}
        executer_ticket(ticket, agent, controles, etat, pause)


def executer_ticket(
    ticket: Ticket, agent: Agent, controles: Controles, etat: Etat, pause: threading.Event
) -> Statut:
    suivi = etat.suivi(ticket.numero)
    if suivi.etape_commencee:
        etat.noter(ticket.numero, f"reprise : {suivi.etape} interrompu, repart de zéro")
        if suivi.etape is Etape.CODAGE:
            suivi.session_codeur = None

    while suivi.statut in (Statut.A_FAIRE, Statut.EN_COURS):
        if pause.is_set():
            etat.noter(ticket.numero, f"en pause avant : {suivi.etape}")
            break
        etape = suivi.etape
        demande = _preparer(ticket, suivi)
        suivi.statut = Statut.EN_COURS
        suivi.etape_commencee = True
        etat.enregistrer()
        etat.noter(ticket.numero, f"{etape} (tentative {suivi.tentative})")

        try:
            if etape is Etape.CONTROLES:
                resultat = controles.verifier(ticket, suivi.tentative)
            else:
                resultat = agent.executer(demande)
        except Refus as refus:
            etat.noter(ticket.numero, f"{etape} interrompu : {refus}")
            raise

        _appliquer(resultat, suivi)
        suivi.etape_commencee = False
        etat.enregistrer()
        detail = f" : {' ; '.join(resultat.messages)}" if resultat.messages else ""
        etat.noter(ticket.numero, f"{etape} → {resultat.verdict}{detail}")
        for signalement in resultat.signalements:
            etat.noter(ticket.numero, f"SIGNALEMENT : {signalement}")
        if suivi.statut is not Statut.EN_COURS:
            etat.noter(ticket.numero, str(suivi.statut))
    return suivi.statut


def rapport_blocage(ticket: Ticket, etat: Etat) -> str:
    suivi = etat.suivi(ticket.numero)
    causes = [
        f"- Tentative {e.tentative}, {e.etape} : {' ; '.join(e.messages) or 'sans détail'}"
        for e in suivi.echecs
    ]
    entete = f"Ticket {ticket.numero} bloqué ({ticket.titre}) : {suivi.motif_blocage}"
    signalements = [f"- Signalé par l'agent : {x}" for x in suivi.signalements]
    return "\n".join([entete, *causes, *signalements])


def _preparer(ticket: Ticket, suivi: Suivi) -> Demande:
    """Choisit la session : le relecteur en a toujours une neuve, le codeur garde la sienne."""
    if suivi.etape is Etape.RELECTURE:
        session = _nouvelle_session(ticket, suivi, "relecteur")
        remarques: tuple[str, ...] = ()
    else:
        if suivi.etape is Etape.CODAGE and suivi.session_codeur is None:
            suivi.session_codeur = _nouvelle_session(ticket, suivi, "codeur")
        session = suivi.session_codeur or ""
        remarques = suivi.remarques
    return Demande(ticket, suivi.etape, session, suivi.tentative, remarques)


def _nouvelle_session(ticket: Ticket, suivi: Suivi, role: str) -> str:
    suivi.sessions_ouvertes += 1
    return f"ticket-{ticket.numero}-{role}-{suivi.sessions_ouvertes}"


def _appliquer(resultat: Resultat, suivi: Suivi) -> None:
    suivi.signalements += resultat.signalements
    if resultat.verdict is Verdict.OK:
        _avancer(suivi)
        return

    suivi.echecs.append(Echec(suivi.tentative, suivi.etape, resultat.messages))
    if suivi.corrections >= CORRECTIONS_MAX:
        suivi.statut = Statut.BLOQUE
        suivi.motif_blocage = f"{CORRECTIONS_MAX} corrections ratées"
    else:
        if suivi.etape is Etape.RELECTURE:
            suivi.session_codeur = None
        suivi.corrections += 1
        suivi.tentative += 1
        suivi.remarques = resultat.messages
        suivi.etape = Etape.CODAGE


def _avancer(suivi: Suivi) -> None:
    if suivi.etape is Etape.CODAGE:
        suivi.etape = Etape.CONTROLES
    elif suivi.etape is Etape.CONTROLES:
        suivi.etape = Etape.RELECTURE
    else:
        suivi.statut = Statut.VALIDE
