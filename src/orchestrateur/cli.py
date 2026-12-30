"""Commande `orchestrateur`.

Codes de sortie : 0 terminé, 1 au moins un ticket bloqué, 2 refus, 130 pause.
"""

import argparse
import io
import os
import signal
import sys
import threading
from collections.abc import Callable, Sequence
from dataclasses import replace
from pathlib import Path
from typing import NoReturn

from orchestrateur.atelier import Atelier
from orchestrateur.bilan import ecrire_bilan
from orchestrateur.boucle import executer_lot, rapport_blocage
from orchestrateur.etat import Etat, EtatIllisible
from orchestrateur.faux import FauxAgent, FauxControles, lire_scenario
from orchestrateur.github import Miroir
from orchestrateur.lecture import lire_dossier
from orchestrateur.livraison import Livreur
from orchestrateur.lot import Choix
from orchestrateur.mesure import lire_mesure, mesurer, relever, tableau
from orchestrateur.modele import Agent, Controles, Refus, Statut
from orchestrateur.opencode import AgentOpenCode
from orchestrateur.projet import lire_projet
from orchestrateur.relecture_tickets import questions_ouvertes, relire_tickets


def main(arguments: Sequence[str] | None = None) -> int:
    for flux in (sys.stdout, sys.stderr):
        if isinstance(flux, io.TextIOWrapper):
            flux.reconfigure(encoding="utf-8")  # Windows n'est pas en UTF-8 par défaut
    options = _analyseur().parse_args(arguments)
    try:
        if options.commande == "interface":
            return _ouvrir_interface(options)
        if options.commande == "mesurer":
            return _mesurer(options)
        if options.commande == "verifier":
            return _verifier_tickets(options)
        return _lancer(options)
    except (Refus, EtatIllisible) as erreur:
        print(erreur, file=sys.stderr)
        return 2


def _analyseur() -> argparse.ArgumentParser:
    analyseur = argparse.ArgumentParser(prog="orchestrateur")
    commandes = analyseur.add_subparsers(dest="commande", required=True)
    lancer = commandes.add_parser("lancer", help="exécuter des tickets (tout par défaut)")
    choix = lancer.add_mutually_exclusive_group()
    choix.add_argument("--ticket", type=int, help="un seul ticket")
    choix.add_argument("--nombre", type=int, help="au plus N tickets")
    choix.add_argument("--feature", help="tous les tickets d'une feature")
    interface = commandes.add_parser("interface", help="ouvrir l'interface")
    verifier = commandes.add_parser("verifier", help="chercher ce que les tickets oublient")
    for commande in (lancer, interface, verifier):
        commande.add_argument("--tickets", type=Path, required=True, help="dossier des tickets")
        agent = commande.add_mutually_exclusive_group(required=True)
        agent.add_argument("--scenario", type=Path, help="scénario du faux agent")
        agent.add_argument("--projet", type=Path, help="projet à coder par un vrai agent")
        commande.add_argument(
            "--etat",
            type=Path,
            default=Path(".orchestrateur"),
            help="dossier de l'état et des logs",
        )
        if commande is not verifier:
            commande.add_argument(
                "--livrer", metavar="NOM/REPO", help="ouvrir une PR par feature terminée"
            )
        commande.add_argument("--github", metavar="NOM/REPO", help="copier le suivi en issues")
    mesure = commandes.add_parser("mesurer", help="comparer des configurations sur un examen")
    mesure.add_argument("fichier", type=Path, help="la mesure à faire (mesure.toml)")
    mesure.add_argument("--passages", type=int, help="remplace le nombre écrit dans le fichier")
    mesure.add_argument("--etat", type=Path, required=True, help="dossier des résultats")
    return analyseur


def _choisir_agent(
    options: argparse.Namespace, couper: Callable[[], NoReturn]
) -> tuple[Agent, Controles]:
    if options.projet is None:
        scenario = lire_scenario(options.scenario, couper)
        return FauxAgent(scenario), FauxControles(scenario)
    projet = lire_projet(options.projet)
    atelier = Atelier(options.etat / "atelier", projet)
    return AgentOpenCode(atelier, projet, options.etat / "agent"), atelier


def _lancer(options: argparse.Namespace) -> int:
    choix = Choix(options.ticket, options.nombre, options.feature)
    tickets = lire_dossier(options.tickets)
    agent, controles = _choisir_agent(options, _tuer_le_programme)

    lances: set[int] = set()

    def afficher(numero: int, message: str) -> None:
        lances.add(numero)
        print(f"  [{numero}] {message}", file=sys.stderr, flush=True)

    etat = Etat(options.etat, afficher)
    livreur = _creer_livreur(options, controles, lambda x: print(f"  {x}", file=sys.stderr))
    miroir = _ouvrir_miroir(options, etat, lambda x: print(f"  {x}", file=sys.stderr, flush=True))
    pause = threading.Event()

    def demander_pause(*_: object) -> None:
        pause.set()
        print("  pause demandée : fin de l'étape en cours", file=sys.stderr, flush=True)

    ancien = signal.signal(signal.SIGINT, demander_pause)
    try:
        executer_lot(tickets, choix, agent, controles, etat, pause)
        if livreur is not None and not pause.is_set():
            livreur.livrer(tickets, etat, pause)
    finally:
        signal.signal(signal.SIGINT, ancien)
        chemin_bilan = ecrire_bilan(tickets, etat)
        if miroir is not None:
            miroir.fermer()

    concernes = [
        t for t in tickets if (t.numero in lances if choix.nombre is not None else choix.retient(t))
    ]
    for ticket in concernes:
        print(f"Ticket {ticket.numero} : {etat.statut(ticket.numero)}")
        for signalement in etat.suivi(ticket.numero).signalements:
            print(f"  Signalé par l'agent : {signalement}")
    bloques = [t for t in concernes if etat.statut(t.numero) is Statut.BLOQUE]
    for ticket in bloques:
        print(f"\n{rapport_blocage(ticket, etat)}")
    print(f"\nBilan : {chemin_bilan}")
    if pause.is_set():
        print("En pause : relancer la même commande pour reprendre")
        return 130
    return 1 if bloques else 0


def _verifier_tickets(options: argparse.Namespace) -> int:
    tickets = lire_dossier(options.tickets)
    agent, _ = _choisir_agent(options, _tuer_le_programme)
    etat = Etat(options.etat, lambda n, x: print(f"  [{n}] {x}", file=sys.stderr, flush=True))
    miroir = _ouvrir_miroir(options, etat, lambda x: print(f"  {x}", file=sys.stderr, flush=True))
    try:
        relire_tickets(tickets, agent, etat, threading.Event())
    finally:
        if miroir is not None:
            miroir.fermer()
    questions = {t.numero: questions_ouvertes(t, etat) for t in tickets}
    for numero, posees in questions.items():
        for question in posees:
            print(f"Ticket {numero}. {question}")
    if not any(questions.values()):
        print("Aucune question")
    return 0


def _mesurer(options: argparse.Namespace) -> int:
    mesure = lire_mesure(options.fichier)
    if options.passages is not None:
        if options.passages < 1:
            raise Refus("Il faut au moins un passage")
        mesure = replace(mesure, passages=options.passages)
    complete = mesurer(mesure, options.etat, lambda x: print(f"\n{x}", file=sys.stderr, flush=True))
    tickets = lire_dossier(mesure.tickets)
    print(f"\n{tableau(tickets, relever(mesure, tickets, options.etat))}")
    return 0 if complete else 130


def _ouvrir_interface(options: argparse.Namespace) -> int:
    from orchestrateur.interface import Interface  # Textual est inutile pour `lancer`

    agent, controles = _choisir_agent(options, _tuer_l_interface)
    etat = Etat(options.etat)
    messages: list[str] = []
    miroir = _ouvrir_miroir(options, etat, messages.append)
    atelier = controles if isinstance(controles, Atelier) else None
    livreur = _creer_livreur(options, controles, messages.append)
    Interface(options.tickets, agent, controles, etat, atelier, messages, livreur).run()
    if miroir is not None:
        print("Dernières mises à jour sur GitHub…")
        miroir.fermer()
    for message in messages:
        print(message, file=sys.stderr)
    return 0


def _creer_livreur(
    options: argparse.Namespace, controles: Controles, prevenir: Callable[[str], None]
) -> Livreur | None:
    if options.livrer is None:
        return None
    if not isinstance(controles, Atelier):
        raise Refus("--livrer demande un vrai projet, pas un scénario")
    return Livreur(options.livrer, controles, options.etat, prevenir)


def _ouvrir_miroir(
    options: argparse.Namespace, etat: Etat, prevenir: Callable[[str], None]
) -> Miroir | None:
    if options.github is None:
        return None
    miroir = Miroir(options.github, options.tickets, etat, prevenir)
    miroir.demarrer()
    return miroir


def _tuer_l_interface() -> NoReturn:
    # Rend le terminal utilisable : écran normal, curseur visible, souris libérée.
    if sys.__stdout__ is not None:
        sys.__stdout__.write("\x1b[?1049l\x1b[?25h\x1b[?1000l\x1b[?1003l\x1b[?1006l")
        sys.__stdout__.flush()
    _tuer_le_programme()


def _tuer_le_programme() -> NoReturn:
    os._exit(9)  # aucun nettoyage, comme une vraie coupure
