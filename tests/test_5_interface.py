import threading
from pathlib import Path

import pytest
from conftest import attendre, colonne, messages, ouvrir, statuts, texte
from textual.widgets import RichLog

from orchestrateur.boucle import executer_ticket
from orchestrateur.etat import Etat
from orchestrateur.faux import CoupureSimulee, FauxAgent, FauxControles, Scenario, analyser_scenario
from orchestrateur.lecture import lire_dossier
from orchestrateur.modele import Demande, Refus, Resultat, Statut, Verdict

TAILLE = (110, 28)


class AgentLent:
    """Reste dans l'étape tant que le test ne libère pas la porte."""

    def __init__(self) -> None:
        self.porte = threading.Event()

    def executer(self, demande: Demande) -> Resultat:
        assert self.porte.wait(10)
        return FauxAgent(Scenario()).executer(demande)


class AgentCasse:
    def executer(self, demande: Demande) -> Resultat:
        raise RuntimeError("serveur [absent]")


async def test_affichage_initial(dossier: Path) -> None:
    app = ouvrir(dossier)
    async with app.run_test(size=TAILLE) as pilote:
        await pilote.pause()
        assert colonne(app, "Statut") == ["○ débloqué", "· attend #1", "○ débloqué"]
        assert colonne(app, "Dépend") == ["-", "#1", "-"]
        assert colonne(app, "Corr.") == ["0/3"] * 3
        assert "à l'arrêt" in texte(app, "#haut")
        assert "Objectif" in texte(app, "#texte-infos")


@pytest.mark.parametrize(
    ("touches", "attendus"),
    [
        (["l"], ["validé", "à faire", "à faire"]),
        (["down", "down", "f"], ["à faire", "à faire", "validé"]),
        (["n", "2", "enter"], ["validé", "validé", "à faire"]),
        (["t"], ["validé", "validé", "validé"]),
    ],
)
async def test_les_quatre_lancements(
    dossier: Path, touches: list[str], attendus: list[str]
) -> None:
    app = ouvrir(dossier)
    async with app.run_test(size=TAILLE) as pilote:
        await pilote.press(*touches)
        await attendre(pilote, lambda: statuts(dossier) == attendus and not app._en_marche)
        assert ["✔" in s for s in colonne(app, "Statut")] == [a == "validé" for a in attendus]


class AgentQuiDoute:
    def executer(self, demande: Demande) -> Resultat:
        return Resultat(Verdict.OK, signalements=("seuil [flou]",))


async def test_signalement_affiche_sur_un_ticket_valide(dossier: Path) -> None:
    app = ouvrir(dossier, agent=AgentQuiDoute())
    async with app.run_test(size=TAILLE) as pilote:
        await pilote.press("l")
        await attendre(pilote, lambda: statuts(dossier)[0] == "validé" and not app._en_marche)
        assert "signalé" in colonne(app, "Statut")[0]
        assert "seuil [flou]" in texte(app, "#texte-infos")


async def test_pause_second_lancement_et_navigation(dossier: Path) -> None:
    agent = AgentLent()
    app = ouvrir(dossier, agent=agent)
    async with app.run_test(size=TAILLE) as pilote:
        await pilote.press("t")
        await attendre(pilote, lambda: "▶ codage" in colonne(app, "Statut"))

        await pilote.press("t")
        assert "déjà en marche" in messages(app)

        await pilote.press("down")  # l'interface répond pendant l'étape
        await pilote.pause()
        assert "2 : Ticket 2" in texte(app, "#detail")

        await pilote.press("p")
        await pilote.pause(0.25)
        assert "pause demandée" in texte(app, "#haut")
        agent.porte.set()
        await attendre(pilote, lambda: not app._en_marche)
        assert "en pause" in texte(app, "#haut")
        assert colonne(app, "Statut")[0] == "‖ interrompu"

        await pilote.press("r")
        await attendre(pilote, lambda: statuts(dossier)[0] == "validé" and not app._en_marche)
        assert statuts(dossier)[1] == "à faire"


async def test_quitter_attend_la_fin_de_l_etape(dossier: Path) -> None:
    agent = AgentLent()
    app = ouvrir(dossier, agent=agent)
    async with app.run_test(size=TAILLE) as pilote:
        await pilote.press("l")
        await attendre(pilote, lambda: "▶ codage" in colonne(app, "Statut"))
        await pilote.press("q")
        await pilote.pause(0.3)
        assert not app._exit
        agent.porte.set()
        await attendre(pilote, lambda: app._exit, marge=0)
    suivi = Etat(dossier / "etat").suivi(1)
    assert (suivi.statut, suivi.etape_commencee) == (Statut.EN_COURS, False)


async def test_ticket_interrompu_signale_au_demarrage(dossier: Path) -> None:
    coupe = analyser_scenario('[ticket-1.tentative-0]\ncontroles = "coupure"')
    ticket = lire_dossier(dossier / "tickets")[0]
    etat = Etat(dossier / "etat")
    with pytest.raises(CoupureSimulee):
        executer_ticket(ticket, FauxAgent(coupe), FauxControles(coupe), etat, threading.Event())

    app = ouvrir(dossier)
    async with app.run_test(size=TAILLE) as pilote:
        await pilote.pause()
        assert "Ticket 1 interrompu" in messages(app)
        await pilote.press("r")
        await attendre(pilote, lambda: statuts(dossier)[0] == "validé")


async def test_log_du_ticket_selectionne(dossier: Path) -> None:
    app = ouvrir(dossier, '[ticket-1.tentative-0]\ncontroles = "echec : [rouge] cassé"')
    async with app.run_test(size=TAILLE) as pilote:
        await pilote.press("l")
        await attendre(pilote, lambda: statuts(dossier)[0] == "validé" and not app._en_marche)
        lignes = "\n".join(ligne.text for ligne in app.query_one(RichLog).lines)
        assert "[rouge]" in lignes  # les crochets ne sont pas pris pour du style
        await pilote.press("down")
        await pilote.pause(0.25)
        assert not app.query_one(RichLog).lines


async def test_erreur_de_l_agent_affichee(dossier: Path) -> None:
    app = ouvrir(dossier, agent=AgentCasse())
    async with app.run_test(size=TAILLE) as pilote:
        await pilote.press("l")
        await attendre(pilote, lambda: "serveur [absent]" in messages(app))
        assert app.is_running


async def test_ticket_modifie_ailleurs_est_relu(dossier: Path) -> None:
    app = ouvrir(dossier)
    async with app.run_test(size=TAILLE) as pilote:
        (dossier / "tickets" / "1.md").write_text("cassé", encoding="utf-8")
        await pilote.press("t")
        await pilote.pause()
        assert "1.md refusé" in messages(app)
        assert statuts(dossier) == ["à faire"] * 3


async def test_rafraichissement_pendant_la_fermeture(dossier: Path) -> None:
    app = ouvrir(dossier)
    async with app.run_test(size=TAILLE) as pilote:
        await pilote.pause()
    app._rafraichir()  # le minuteur peut encore passer une fois, sans écran


def test_dossier_invalide_refuse_au_demarrage(dossier: Path) -> None:
    (dossier / "tickets" / "1.md").write_text("cassé", encoding="utf-8")
    with pytest.raises(Refus):
        ouvrir(dossier)
