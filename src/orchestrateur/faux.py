"""Faux agent et faux contrôles : ils rejouent un scénario TOML, sans aucun modèle.

    duree_etape = 0.5            # facultatif, en secondes

    [ticket-1.tentative-0]
    controles = "echec : test_total"

Valeurs : "ok", "echec : <message>", "ambigu : <message>", "coupure".
« ambigu » signale un doute, et l'étape réussit.
Ce qui n'est pas précisé réussit.

Un « echec » en relecture fournit un test, qui échoue tant que la relecture échoue.
Un « echec » en arbitrage donne tort au code, « ok » donne tort au test.
« ticket » pose une question avant le lot, « diagnostic » explique un blocage : « ambigu : … ».
"""

import re
import time
import tomllib
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from typing import NoReturn

from orchestrateur.modele import Demande, Essai, Etape, Refus, Resultat, Ticket, Verdict

_ETAPES = {
    "codage": Etape.CODAGE,
    "controles": Etape.CONTROLES,
    "relecture": Etape.RELECTURE,
    "arbitrage": Etape.ARBITRAGE,
    "diagnostic": Etape.DIAGNOSTIC,
    "ticket": Etape.TICKET,
}


class CoupureSimulee(BaseException):
    """Arrêt brutal. BaseException pour qu'aucun `except Exception` ne la rattrape."""


def _lever_coupure() -> NoReturn:
    raise CoupureSimulee


class Scenario:
    def __init__(
        self,
        reponses: dict[tuple[int, int, Etape], Resultat | None] | None = None,
        duree_etape: float = 0.0,
        couper: Callable[[], NoReturn] = _lever_coupure,
    ) -> None:
        self._reponses = reponses or {}  # None signifie « coupure »
        self._duree_etape = duree_etape
        self._couper = couper

    def jouer(self, numero: int, tentative: int, etape: Etape) -> Resultat:
        time.sleep(self._duree_etape)
        reponse = self._reponses.get((numero, tentative, etape), Resultat(Verdict.OK))
        if reponse is None:
            self._couper()
        return reponse

    def prevoit_echec(self, numero: int, tentative: int, etape: Etape) -> bool:
        reponse = self._reponses.get((numero, tentative, etape))
        return reponse is not None and reponse.verdict is Verdict.ECHEC


class FauxAgent:
    def __init__(self, scenario: Scenario) -> None:
        self._scenario = scenario

    def executer(self, demande: Demande) -> Resultat:
        resultat = self._scenario.jouer(demande.ticket.numero, demande.tentative, demande.etape)
        if demande.etape is Etape.RELECTURE and resultat.verdict is Verdict.ECHEC:
            return replace(resultat, test="test du relecteur")
        if demande.etape is Etape.DIAGNOSTIC and resultat.signalements:
            return Resultat(Verdict.OK, resultat.signalements)
        return resultat


class FauxControles:
    def __init__(self, scenario: Scenario) -> None:
        self._scenario = scenario

    def verifier(self, ticket: Ticket, tentative: int) -> Resultat:
        return self._scenario.jouer(ticket.numero, tentative, Etape.CONTROLES)

    def essayer(self, ticket: Ticket, tentative: int, test: str) -> Essai:
        return Essai(self._scenario.prevoit_echec(ticket.numero, tentative, Etape.RELECTURE))

    def integrer(self, ticket: Ticket, tests: tuple[str, ...]) -> tuple[str, ...]:
        return ()


def lire_scenario(chemin: Path, couper: Callable[[], NoReturn] = _lever_coupure) -> Scenario:
    try:
        return analyser_scenario(chemin.read_text(encoding="utf-8-sig"), couper)
    except (OSError, UnicodeDecodeError) as erreur:
        raise Refus(f"Scénario illisible : {erreur}") from erreur


def analyser_scenario(texte: str, couper: Callable[[], NoReturn] = _lever_coupure) -> Scenario:
    try:
        brut = tomllib.loads(texte)
    except tomllib.TOMLDecodeError as erreur:
        raise Refus(f"Scénario illisible : {erreur}") from erreur

    duree = brut.pop("duree_etape", 0)
    if not isinstance(duree, int | float) or duree < 0:
        raise Refus("Scénario : duree_etape doit être un nombre positif")
    reponses: dict[tuple[int, int, Etape], Resultat | None] = {}
    for cle_ticket, tentatives in brut.items():
        numero = _numero(cle_ticket, "ticket")
        if not isinstance(tentatives, dict):
            raise Refus(f"Scénario : [{cle_ticket}.tentative-N] attendu")
        for cle_tentative, etapes in tentatives.items():
            tentative = _numero(cle_tentative, "tentative")
            if not isinstance(etapes, dict):
                raise Refus(f"Scénario : [{cle_ticket}.{cle_tentative}] doit être une table")
            for nom, valeur in etapes.items():
                if nom not in _ETAPES:
                    raise Refus(f"Scénario : étape inconnue « {nom} »")
                etape = _ETAPES[nom]
                reponses[numero, tentative, etape] = _reponse(valeur, etape)
    return Scenario(reponses, float(duree), couper)


def _numero(cle: str, prefixe: str) -> int:
    trouve = re.fullmatch(rf"{prefixe}-(\d+)", cle)
    if trouve is None:
        raise Refus(f"Scénario : « {prefixe}-N » attendu, trouvé « {cle} »")
    return int(trouve[1])


def _reponse(valeur: object, etape: Etape) -> Resultat | None:
    texte = str(valeur).strip()
    if texte == "ok":
        return Resultat(Verdict.OK)
    if texte == "coupure":
        return None
    genre, separateur, message = (x.strip() for x in texte.partition(":"))
    if not separateur or not message or genre not in ("echec", "ambigu"):
        raise Refus(f"Scénario : réponse inconnue « {texte} »")
    if genre == "echec":
        return Resultat(Verdict.ECHEC, (message,))
    if etape is Etape.CONTROLES:
        raise Refus("Scénario : seul l'agent peut signaler une ambiguïté")
    return Resultat(Verdict.OK, signalements=(message,))
