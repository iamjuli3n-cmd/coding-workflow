from pathlib import Path

import pytest
from conftest import Banc, ticket

from orchestrateur.etat import EtatIllisible
from orchestrateur.faux import CoupureSimulee
from orchestrateur.lot import Choix
from orchestrateur.modele import Statut


@pytest.mark.parametrize(
    ("etape", "refaites"),
    [
        ("codage", ["codage", "contrôles", "relecture"]),
        ("controles", ["contrôles", "relecture"]),
        ("relecture", ["relecture"]),
    ],
)
def test_coupure_a_chaque_etape(banc: Banc, etape: str, refaites: list[str]) -> None:
    with pytest.raises(CoupureSimulee):
        banc.ticket(ticket(1), f'[ticket-1.tentative-0]\n{etape} = "coupure"')
    assert banc.etat().statut(1) is Statut.EN_COURS
    banc.etapes.clear()

    assert banc.ticket(ticket(1)) is Statut.VALIDE
    assert banc.etapes == [f"1 {e} 0" for e in refaites]
    assert banc.etat().suivi(1).corrections == 0


def test_coupure_pendant_la_deuxieme_correction(banc: Banc) -> None:
    echecs = "".join(f'[ticket-1.tentative-{n}]\ncontroles = "echec : c{n}"\n' for n in (0, 1))
    with pytest.raises(CoupureSimulee):
        banc.ticket(ticket(1), echecs + '[ticket-1.tentative-2]\ncodage = "coupure"')
    interrompue = banc.demandes[-1]
    assert banc.etat().suivi(1).corrections == 2

    banc.demandes.clear()
    assert banc.ticket(ticket(1), echecs) is Statut.VALIDE
    reprise = banc.demandes[0]
    assert banc.etat().suivi(1).corrections == 2
    assert reprise.session != interrompue.session
    assert reprise.remarques == interrompue.remarques
    assert reprise.remarques == ("Échec 1, contrôles : c0", "Échec 2, contrôles : c1")
    assert reprise.de_zero and interrompue.de_zero


def test_le_ticket_interrompu_passe_avant(banc: Banc) -> None:
    tickets = [ticket(1), ticket(2)]
    with pytest.raises(CoupureSimulee):
        banc.lot(tickets, Choix(ticket=2), '[ticket-2.tentative-0]\ncontroles = "coupure"')
    banc.etapes.clear()
    banc.lot(tickets, Choix())
    assert banc.ordre() == [2, 1]


def test_pause_entre_deux_etapes(banc: Banc) -> None:
    banc.pause_pendant = "1 codage 0"
    assert banc.ticket(ticket(1)) is Statut.EN_COURS
    assert banc.etapes == ["1 codage 0"]

    banc.pause.clear()
    banc.pause_pendant = None
    assert banc.ticket(ticket(1)) is Statut.VALIDE
    assert banc.etapes == ["1 codage 0", "1 contrôles 0", "1 relecture 0"]


def test_pause_entre_deux_tickets(banc: Banc) -> None:
    banc.pause_pendant = "1 relecture 0"
    banc.lot([ticket(1), ticket(2)], Choix())
    assert banc.ordre() == [1]
    assert banc.etat().statut(1) is Statut.VALIDE
    assert banc.etat().statut(2) is Statut.A_FAIRE


@pytest.mark.parametrize("contenu", ["{", "[]", "", '{"tickets": {"1": {}}}', "\x00"])
def test_etat_corrompu_jamais_efface(banc: Banc, contenu: str) -> None:
    banc.dossier.mkdir()
    fichier = banc.dossier / "etat.json"
    fichier.write_text(contenu, encoding="utf-8")
    with pytest.raises(EtatIllisible, match="Rien n'a été effacé"):
        banc.etat()
    assert fichier.read_text(encoding="utf-8") == contenu


def test_verrou_passager_de_windows(banc: Banc, monkeypatch: pytest.MonkeyPatch) -> None:
    banc.ticket(ticket(1))
    lire = Path.read_text
    refus = [PermissionError("antivirus")] * 2

    def lire_apres_deux_refus(chemin: Path, encoding: str) -> str:
        if refus:
            raise refus.pop()
        return lire(chemin, encoding=encoding)

    monkeypatch.setattr(Path, "read_text", lire_apres_deux_refus)
    assert banc.etat().statut(1) is Statut.VALIDE
    assert not refus
