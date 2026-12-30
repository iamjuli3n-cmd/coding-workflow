import json
import threading
from pathlib import Path

import pytest
from conftest import Banc, attendre, messages, ouvrir, texte, texte_ticket, ticket
from textual.widgets import TextArea

from orchestrateur.bilan import bilan
from orchestrateur.faux import FauxAgent, analyser_scenario
from orchestrateur.modele import Statut
from orchestrateur.observation import observer
from orchestrateur.relecture_tickets import questions_ouvertes, relire_tickets, tickets_a_relire

QUESTION = '[ticket-1.tentative-0]\nticket = "ambigu : QUESTION, seuil inclus ?"\n'
QUATRE_ECHECS = "".join(
    f'[ticket-1.tentative-{n}]\ncontroles = "echec : cause {n}"\n' for n in range(4)
)

# --- Relecture des tickets ---


def test_questions_avant_de_coder(banc: Banc) -> None:
    tickets = [ticket(1), ticket(2)]
    etat = banc.etat()
    relire_tickets(tickets, FauxAgent(analyser_scenario(QUESTION)), etat, threading.Event())
    assert questions_ouvertes(tickets[0], etat) == ("QUESTION, seuil inclus ?",)
    assert "pas encore codé** : QUESTION, seuil" in bilan(tickets, etat)
    assert tickets_a_relire(tickets, banc.etat()) == []  # retenu sur le disque

    tickets[0].rubriques["Objectif"] = "Précisé"
    assert tickets_a_relire(tickets, etat) == [tickets[0]]
    assert questions_ouvertes(tickets[0], etat) == ()

    assert banc.ticket(tickets[0], QUESTION) is Statut.VALIDE  # une question ne bloque pas


@pytest.mark.parametrize(("numero", "gardee"), [(2, False), (3, True), (1, False), (9, False)])
def test_dependance_deja_connue_ou_inventee_ecartee(banc: Banc, numero: int, gardee: bool) -> None:
    scenario = f'[ticket-1.tentative-0]\nticket = "ambigu : DÉPENDANCE : #{numero}, le seuil"\n'
    tickets, etat = [ticket(1, 2), ticket(2), ticket(3)], banc.etat()
    relire_tickets(tickets, FauxAgent(analyser_scenario(scenario)), etat, threading.Event())
    assert bool(questions_ouvertes(tickets[0], etat)) is gardee


async def test_interface_verifier_puis_modifier(dossier: Path) -> None:
    app = ouvrir(dossier, QUESTION)
    async with app.run_test(size=(120, 30)) as pilote:
        await pilote.press("v")
        await attendre(pilote, lambda: "seuil inclus ?" in texte(app, "#texte-infos"))
        await pilote.press("m")
        await pilote.pause()
        app.screen.query_one(TextArea).text = texte_ticket(1, Objectif="Seuil inclus")
        await pilote.press("ctrl+s")
        await attendre(pilote, lambda: "Seuil inclus" in texte(app, "#texte-infos"))
        assert "À préciser" not in texte(app, "#texte-infos")
        assert not app._en_marche  # modifier ne lance rien
        await pilote.press("v")
        await attendre(pilote, lambda: not app._en_marche and "question(s)" in messages(app))


# --- Diagnostic ---


def test_diagnostic_d_un_ticket_bloque(banc: Banc) -> None:
    scenario = QUATRE_ECHECS + 'diagnostic = "ambigu : le ticket contredit son test"\n'
    assert banc.ticket(ticket(1), scenario) is Statut.BLOQUE
    assert banc.etapes[-1] == "1 diagnostic 3"
    assert "cause 3" in banc.demandes[-1].remarques[-1]
    assert "Diagnostic : le ticket contredit" in bilan([ticket(1)], banc.etat())
    assert banc.etat().suivi(1).evenements[-1].startswith("Diagnostic\n")


def test_diagnostic_coupe_puis_repris(banc: Banc) -> None:
    banc.pause_pendant = "1 contrôles 3"
    assert banc.ticket(ticket(1), QUATRE_ECHECS) is Statut.EN_COURS
    banc.pause.clear()
    banc.etapes.clear()
    assert banc.ticket(ticket(1), QUATRE_ECHECS) is Statut.BLOQUE
    assert banc.etapes == ["1 diagnostic 3"]


# --- Observation ---


def action(commande: str, resultat: str = "x", erreur: bool = False, heure: int = 0) -> str:
    etat = {"input": {"c": commande}, "status": "error" if erreur else "completed"}
    partie = {"tool": "shell", "state": etat | {"output": resultat}}
    evenement = {"type": "tool_use", "sessionID": "s", "timestamp": heure * 1000, "part": partie}
    return json.dumps(evenement)


@pytest.mark.parametrize(
    ("lignes", "attendu"),
    [
        ([action("a")] * 3, ""),
        ([action("a")] * 4, "même action 4 fois"),
        ([action("a", str(n)) for n in range(9)], ""),  # le résultat change : il avance
        ([action("a", erreur=True)] * 2, ""),
        ([action("a", erreur=True)] * 3, "même erreur 3 fois"),
        ([action("a"), action("b")] * 5, ""),
        ([action("a"), action("b")] * 6, "alternance"),
        ([action("a"), "pas du json", "[]"], ""),
    ],
)
def test_agent_qui_tourne_en_rond(lignes: list[str], attendu: str) -> None:
    boucle = observer(lignes).boucle
    assert attendu in boucle if attendu else boucle == ""


def test_silence_sans_compter_les_pannes() -> None:
    panne = json.dumps({"type": "error", "sessionID": "s", "timestamp": 45_000})
    lignes = [action("a", heure=10), action("b", heure=40), panne, action("c", heure=9000)]
    assert observer(lignes).silence == 30
