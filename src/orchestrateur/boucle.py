"""La boucle : codage, contrôles, relecture, corrections. Un modèle ne décide jamais de la fin."""

import threading
import time
from collections.abc import Sequence, Set
from dataclasses import replace

from orchestrateur.etat import Etat, Suivi
from orchestrateur.lot import Choix, prochain_ticket, verifier_choix, verifier_dependances
from orchestrateur.modele import (
    Agent,
    Controles,
    Demande,
    Echec,
    Essai,
    Etape,
    Refus,
    Resultat,
    Statut,
    Ticket,
    Verdict,
)

CORRECTIONS_MAX = 3
_ECHECS_DIAGNOSTIC = 6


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

    a_faire = suivi.statut in (Statut.A_FAIRE, Statut.EN_COURS, Statut.A_VERIFIER)
    while a_faire:
        if pause.is_set():
            etat.noter(ticket.numero, f"en pause avant : {suivi.etape}")
            break
        etape = suivi.etape
        demande = _preparer(ticket, suivi)
        suivi.statut = Statut.EN_COURS
        suivi.etape_commencee = True
        etat.enregistrer()
        etat.noter(ticket.numero, f"{etape} (tentative {suivi.tentative})")

        debut = time.monotonic()
        try:
            if etape is Etape.CONTROLES:
                resultat = controles.verifier(ticket, suivi.tentative)
            elif etape is Etape.RELECTURE:
                resultat = _relire(demande, suivi, agent, controles)
            elif etape is Etape.ARBITRAGE:
                resultat = _arbitrer(demande, suivi, agent, controles)
            else:
                resultat = agent.executer(demande)
            if etape in (Etape.RELECTURE, Etape.ARBITRAGE) and resultat.verdict is Verdict.OK:
                faits = controles.integrer(ticket, suivi.tests_gardes)
                suivi.evenements += faits
                for fait in faits:
                    etat.noter(ticket.numero, fait)
        except Refus as refus:
            etat.noter(ticket.numero, f"{etape} interrompu : {refus}")
            raise

        suivi.secondes += time.monotonic() - debut
        _appliquer(resultat, suivi)
        suivi.etape_commencee = False
        etat.enregistrer()
        detail = f" : {' ; '.join(resultat.messages)}" if resultat.messages else ""
        etat.noter(ticket.numero, f"{etape} → {resultat.verdict}{detail}")
        for signalement in resultat.signalements:
            etat.noter(ticket.numero, f"SIGNALEMENT : {signalement}")
        if suivi.de_zero:
            etat.noter(ticket.numero, "deuxième échec : nouvel essai de zéro, avec une note")
        a_faire = suivi.statut is Statut.EN_COURS
        if not a_faire:
            etat.noter(ticket.numero, str(suivi.statut))
    return suivi.statut


def _relire(demande: Demande, suivi: Suivi, agent: Agent, controles: Controles) -> Resultat:
    """Le relecteur ne bloque que s'il fournit un test, et si ce test échoue vraiment."""
    ticket, tentative = demande.ticket, demande.tentative
    # Un bug déjà corrigé peut revenir, surtout après un essai de zéro.
    for test in dict.fromkeys((*suivi.tests_gardes, suivi.test_relecteur)):
        if not test:
            continue
        essai = controles.essayer(ticket, tentative, test)
        if essai.echoue:
            message = _preuve("Le test du relecteur échoue encore.", test, essai)
            return Resultat(Verdict.ECHEC, (message,), test=test)
    if suivi.test_relecteur and suivi.test_relecteur not in suivi.tests_gardes:
        suivi.tests_gardes += (suivi.test_relecteur,)
    suivi.test_relecteur = ""
    if suivi.arbitre_passe:
        return Resultat(Verdict.OK)  # le seul point contesté est réglé

    avis = agent.executer(demande)
    if avis.verdict is Verdict.OK:
        return avis
    remarque = "\n".join(avis.messages)
    essai = controles.essayer(ticket, tentative, avis.test) if avis.test else Essai(False)
    if essai.echoue:
        message = _preuve(remarque, avis.test, essai)
        return Resultat(Verdict.ECHEC, (message,), avis.signalements, avis.test)
    doute = f"Remarque du relecteur, non prouvée par un test : {remarque}"
    return Resultat(Verdict.OK, (), (*avis.signalements, doute))


def _arbitrer(demande: Demande, suivi: Suivi, agent: Agent, controles: Controles) -> Resultat:
    avis = agent.executer(demande)
    if avis.verdict is Verdict.ECHEC:
        return avis
    suivi.tests_gardes = tuple(x for x in suivi.tests_gardes if x != suivi.test_relecteur)
    suivi.test_relecteur = ""
    # D'autres tickets ont pu être validés depuis les contrôles : il faut les refaire avec eux.
    resultat = controles.verifier(demande.ticket, demande.tentative)
    return replace(resultat, signalements=avis.signalements)


def _preuve(remarque: str, test: str, essai: Essai) -> str:
    return f"{remarque}\n\nTest du relecteur :\n{test}\n\nRésultat :\n{essai.sortie}".strip()


def rapport_blocage(ticket: Ticket, etat: Etat) -> str:
    suivi = etat.suivi(ticket.numero)
    causes = [
        f"- Tentative {e.tentative}, {e.etape} : {' ; '.join(e.messages) or 'sans détail'}"
        for e in suivi.echecs
    ]
    entete = f"Ticket {ticket.numero} bloqué ({ticket.titre}) : {suivi.motif_blocage}"
    signalements = [f"- Signalé par l'agent : {x}" for x in suivi.signalements]
    diagnostic = [f"Diagnostic : {suivi.diagnostic}"] if suivi.diagnostic else []
    return "\n".join([entete, *diagnostic, *causes, *signalements])


def _preparer(ticket: Ticket, suivi: Suivi) -> Demande:
    """Relecteur et arbitre ont toujours une session neuve, le codeur garde la sienne."""
    if suivi.etape is Etape.RELECTURE:
        session = _nouvelle_session(ticket, suivi, "relecteur")
        return Demande(ticket, suivi.etape, session, suivi.tentative, ())
    if suivi.etape is Etape.ARBITRAGE:
        session = _nouvelle_session(ticket, suivi, "arbitre")
        return Demande(ticket, suivi.etape, session, suivi.tentative, suivi.remarques)
    if suivi.etape is Etape.DIAGNOSTIC:
        session = _nouvelle_session(ticket, suivi, "diagnostic")
        echecs = tuple(
            f"Tentative {e.tentative}, {e.etape} : {' ; '.join(e.messages)}"
            for e in suivi.echecs[-_ECHECS_DIAGNOSTIC:]
        )
        return Demande(ticket, suivi.etape, session, suivi.tentative, echecs)
    if suivi.etape is Etape.CODAGE and suivi.session_codeur is None:
        suivi.session_codeur = _nouvelle_session(ticket, suivi, "codeur")
    return Demande(
        ticket,
        suivi.etape,
        suivi.session_codeur or "",
        suivi.tentative,
        suivi.remarques,
        suivi.de_zero,
        suivi.ancienne_session if suivi.de_zero else None,
    )


def _nouvelle_session(ticket: Ticket, suivi: Suivi, role: str) -> str:
    suivi.sessions_ouvertes += 1
    return f"ticket-{ticket.numero}-{role}-{suivi.sessions_ouvertes}"


def _appliquer(resultat: Resultat, suivi: Suivi) -> None:
    etape = suivi.etape
    suivi.signalements += resultat.signalements
    suivi.evenements += tuple(f"Signalement\n{x}" for x in resultat.signalements)
    if etape is Etape.CODAGE:
        suivi.de_zero = False
    if etape is Etape.DIAGNOSTIC:
        _retenir_diagnostic(suivi, "\n".join(resultat.messages))
        return
    if resultat.verdict is Verdict.OK:
        _avancer(suivi)
        return

    suivi.echecs.append(Echec(suivi.tentative, etape, resultat.messages))
    detail = "\n".join(resultat.messages)
    suivi.evenements += (f"Échec, étape {etape}, tentative {suivi.tentative}\n{detail}",)
    deja_vu = etape is Etape.RELECTURE and resultat.test == suivi.test_relecteur
    if etape is Etape.RELECTURE:
        suivi.test_relecteur = resultat.test

    if etape is Etape.ARBITRAGE:
        # Une dernière correction, en plus des autres : l'arbitre a donné raison au relecteur.
        suivi.arbitre_passe = True
        suivi.tentative += 1
        suivi.remarques += resultat.messages
        suivi.etape = Etape.CODAGE
    elif suivi.essais_claude:
        _bloquer(suivi, f"essai {suivi.essais_claude} de Claude raté", resultat)
    elif suivi.arbitre_passe:
        _bloquer(suivi, "dernière correction ratée, après l'avis de l'arbitre", resultat)
    elif etape is Etape.RELECTURE and (deja_vu or suivi.corrections >= CORRECTIONS_MAX):
        # Tout passe sauf le test du relecteur : est-ce le test qui est faux ?
        suivi.remarques = resultat.messages
        suivi.etape = Etape.ARBITRAGE
        suivi.statut = Statut.A_VERIFIER
    elif suivi.corrections >= CORRECTIONS_MAX:
        _bloquer(suivi, f"{CORRECTIONS_MAX} corrections ratées", resultat)
    else:
        _corriger(suivi, resultat)
        if etape is Etape.CODAGE:  # le temps est dépassé : comprendre avant de réessayer
            suivi.etape = Etape.DIAGNOSTIC


def _retenir_diagnostic(suivi: Suivi, avis: str) -> None:
    """Il informe l'utilisateur et l'essai suivant, il ne décide de rien."""
    suivi.diagnostic = avis
    if avis:
        suivi.evenements += (f"Diagnostic\n{avis}",)
    if suivi.motif_blocage:
        suivi.statut = Statut.BLOQUE
        suivi.etape = suivi.echecs[-1].etape
    else:
        suivi.etape = Etape.CODAGE
        suivi.remarques += (f"Diagnostic d'un autre développeur : {avis}",) if avis else ()


def _corriger(suivi: Suivi, resultat: Resultat) -> None:
    suivi.remarques = resultat.messages
    # Un code qui passe les contrôles n'est pas jeté pour une remarque du relecteur.
    if suivi.corrections >= 1 and not suivi.zero_fait and suivi.etape is not Etape.RELECTURE:
        recents = suivi.echecs[-(suivi.corrections + 1) :]
        suivi.remarques = tuple(
            f"Échec {rang}, {e.etape} : {' ; '.join(e.messages)}"
            for rang, e in enumerate(recents, 1)
        )
        suivi.ancienne_session = suivi.session_codeur
        suivi.session_codeur = None
        suivi.de_zero = suivi.zero_fait = True
    suivi.corrections += 1
    suivi.tentative += 1
    suivi.etape = Etape.CODAGE


def _bloquer(suivi: Suivi, motif: str, resultat: Resultat) -> None:
    """Le ticket ne sera plus corrigé. Il reste à dire pourquoi."""
    suivi.motif_blocage = motif
    suivi.remarques = resultat.messages
    suivi.etape = Etape.DIAGNOSTIC


def _avancer(suivi: Suivi) -> None:
    if suivi.etape is Etape.CODAGE:
        suivi.etape = Etape.CONTROLES
    elif suivi.etape is Etape.CONTROLES:
        suivi.etape = Etape.RELECTURE
    else:
        suivi.statut = Statut.VALIDE
        suivi.test_relecteur = ""
