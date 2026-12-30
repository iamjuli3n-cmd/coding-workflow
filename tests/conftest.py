import threading
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path

import pytest
from textual.pilot import Pilot
from textual.widgets import DataTable, Static

from orchestrateur.boucle import executer_lot, executer_ticket
from orchestrateur.etat import Etat
from orchestrateur.faux import FauxAgent, FauxControles, analyser_scenario
from orchestrateur.interface import Interface
from orchestrateur.lecture import RUBRIQUES
from orchestrateur.lot import Choix
from orchestrateur.modele import Agent, Demande, Essai, Resultat, Statut, Ticket


def texte_ticket(
    numero: int = 1, dependances: str = "Aucune", feature: str = "demo", **remplace: str
) -> str:
    contenus = dict.fromkeys(RUBRIQUES, "Aucune") | {"Dépendances": dependances} | remplace
    corps = "\n\n".join(f"## {nom}\n\n{contenu}" for nom, contenu in contenus.items())
    return f"# {numero} : Ticket {numero}\n\nFeature : {feature}\n\n{corps}\n"


def ticket(numero: int, *dependances: int, feature: str = "demo") -> Ticket:
    return Ticket(numero, f"Ticket {numero}", feature, dependances, {"Objectif": "Tester"})


@dataclass
class Banc:
    """Lance la vraie boucle avec un scénario, et retient les appels reçus."""

    dossier: Path
    pause: threading.Event = field(default_factory=threading.Event)
    demandes: list[Demande] = field(default_factory=list)
    etapes: list[str] = field(default_factory=list)
    pause_pendant: str | None = None
    integres: list[int] = field(default_factory=list)
    gardes: tuple[str, ...] = ()

    def etat(self) -> Etat:
        return Etat(self.dossier)  # toujours relu depuis le disque

    def _noter(self, etape: str) -> None:
        self.etapes.append(etape)
        if etape == self.pause_pendant:
            self.pause.set()

    def _espions(self, scenario: str) -> tuple["_Agent", "_Controles"]:
        analyse = analyser_scenario(scenario)
        return _Agent(self, FauxAgent(analyse)), _Controles(self, FauxControles(analyse))

    def ticket(self, un_ticket: Ticket, scenario: str = "") -> Statut:
        return executer_ticket(un_ticket, *self._espions(scenario), self.etat(), self.pause)

    def lot(self, tickets: Sequence[Ticket], choix: Choix, scenario: str = "") -> None:
        executer_lot(tickets, choix, *self._espions(scenario), self.etat(), self.pause)

    def ordre(self) -> list[int]:
        """Les tickets dans l'ordre où ils ont été touchés."""
        return list(dict.fromkeys(int(e.split()[0]) for e in self.etapes))


@dataclass
class _Agent:
    banc: Banc
    faux: FauxAgent

    def executer(self, demande: Demande) -> Resultat:
        self.banc.demandes.append(demande)
        self.banc._noter(f"{demande.ticket.numero} {demande.etape} {demande.tentative}")
        return self.faux.executer(demande)


@dataclass
class _Controles:
    banc: Banc
    faux: FauxControles

    def verifier(self, ticket: Ticket, tentative: int) -> Resultat:
        self.banc._noter(f"{ticket.numero} contrôles {tentative}")
        return self.faux.verifier(ticket, tentative)

    def essayer(self, ticket: Ticket, tentative: int, test: str) -> Essai:
        return self.faux.essayer(ticket, tentative, test)

    def integrer(self, ticket: Ticket, tests: tuple[str, ...]) -> tuple[str, ...]:
        self.banc.integres.append(ticket.numero)
        self.banc.gardes += tests
        return ()


@pytest.fixture
def banc(tmp_path: Path) -> Banc:
    return Banc(tmp_path / "etat")


# --- Interface ---


@pytest.fixture
def dossier(tmp_path: Path) -> Path:
    (tmp_path / "tickets").mkdir()
    for numero, dependances, feature in (
        (1, "Aucune", "demo"),
        (2, "- #1", "demo"),
        (3, "Aucune", "autre"),
    ):
        contenu = texte_ticket(numero, dependances, feature)
        (tmp_path / "tickets" / f"{numero}.md").write_text(contenu, encoding="utf-8")
    return tmp_path


def ouvrir(dossier: Path, scenario: str = "", agent: Agent | None = None) -> Interface:
    analyse = analyser_scenario(scenario)
    return Interface(
        dossier / "tickets",
        agent or FauxAgent(analyse),
        FauxControles(analyse),
        Etat(dossier / "etat"),
    )


async def attendre(pilote: Pilot, condition: Callable[[], bool], marge: float = 0.25) -> None:
    """Attend la condition, puis laisse passer un rafraîchissement de l'affichage."""
    for _ in range(100):
        if condition():
            if marge:
                await pilote.pause(marge)
            return
        await pilote.pause(0.05)
    raise AssertionError("condition jamais atteinte")


def statuts(dossier: Path) -> list[str]:
    return [str(Etat(dossier / "etat").statut(n)) for n in (1, 2, 3)]


def colonne(app: Interface, nom: str) -> list[str]:
    table = app.screen_stack[0].query_one(DataTable)
    return [str(cellule) for cellule in table.get_column(nom)]


def texte(app: Interface, identifiant: str) -> str:
    return str(app.screen_stack[0].query_one(identifiant, Static).render())


def messages(app: Interface) -> str:
    return "\n".join(n.message for n in app._notifications)
