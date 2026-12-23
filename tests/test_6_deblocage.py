from pathlib import Path

import pytest
from conftest import Banc, attendre, messages, ouvrir, statuts, texte, texte_ticket, ticket
from textual.widgets import Input, TextArea

from orchestrateur.deblocage import relancer, reprendre_aux_controles, resume_pour_opus
from orchestrateur.etat import Etat
from orchestrateur.interface import Editeur
from orchestrateur.modele import Echec, Etape, Refus, Statut

TAILLE = (110, 28)
QUATRE_ECHECS = "".join(
    f'[ticket-1.tentative-{n}]\ncontroles = "echec : cause {n}"\n' for n in range(4)
)


def test_indice(banc: Banc) -> None:
    banc.ticket(ticket(1), QUATRE_ECHECS)
    sessions = {d.session for d in banc.demandes}
    banc.demandes.clear()
    relancer(ticket(1), banc.etat(), "arrondir au centime")
    assert banc.etat().suivi(1).corrections == 0

    assert banc.ticket(ticket(1), QUATRE_ECHECS) is Statut.VALIDE
    codage = banc.demandes[0]
    assert codage.tentative == 4
    assert codage.session not in sessions
    assert codage.remarques == ("cause 3", "Indice de l'utilisateur : arrondir au centime")
    assert len(banc.etat().suivi(1).echecs) == 4


def test_corriger_soi_meme_saute_le_codage(banc: Banc) -> None:
    banc.ticket(ticket(1), QUATRE_ECHECS)
    banc.etapes.clear()
    reprendre_aux_controles(ticket(1), banc.etat())
    assert banc.ticket(ticket(1), QUATRE_ECHECS) is Statut.VALIDE
    assert banc.etapes == ["1 contrôles 4", "1 relecture 4"]


def test_refus(banc: Banc) -> None:
    with pytest.raises(Refus, match="n'est pas bloqué"):
        relancer(ticket(1), banc.etat(), "x")
    with pytest.raises(Refus, match="n'est pas bloqué"):
        reprendre_aux_controles(ticket(1), banc.etat())
    banc.ticket(ticket(1), QUATRE_ECHECS)
    with pytest.raises(Refus, match="vide"):
        relancer(ticket(1), banc.etat(), "  ")
    assert banc.etat().statut(1) is Statut.BLOQUE


def test_resume_limite_a_60_lignes(banc: Banc) -> None:
    un_ticket = ticket(1)
    un_ticket.rubriques["Objectif"] = "ligne\n" * 100
    etat = banc.etat()
    suivi = etat.suivi(1)
    suivi.echecs = [Echec(n, Etape.CONTROLES, ("long\n" * 500,)) for n in range(100)]
    suivi.remarques = ("remarque\n" * 50,) * 100
    lignes = resume_pour_opus(un_ticket, etat).splitlines()
    assert len(lignes) <= 60
    assert any("Tentative 99" in x for x in lignes)
    assert "## Dernières remarques transmises au codeur" in lignes
    assert max(map(len, lignes)) <= 300


async def test_interface_indice_puis_dependants(dossier: Path) -> None:
    app = ouvrir(dossier, QUATRE_ECHECS)
    async with app.run_test(size=TAILLE) as pilote:
        await pilote.press("i")  # ticket pas encore bloqué : action absente
        assert len(app.screen_stack) == 1
        assert "indice" not in texte(app, "#texte-infos")

        await pilote.press("t")
        await attendre(pilote, lambda: statuts(dossier)[0] == "bloqué" and not app._en_marche)
        assert statuts(dossier) == ["bloqué", "à faire", "validé"]
        assert "cause 3" in texte(app, "#texte-infos")
        assert "[i] relancer avec un indice" in texte(app, "#texte-infos")

        await pilote.press("i", "enter")
        await pilote.pause()
        assert "vide" in messages(app)
        assert statuts(dossier)[0] == "bloqué"

        await pilote.press("i")
        await pilote.pause()
        app.screen.query_one(Input).value = "arrondir"
        await pilote.press("enter")
        await attendre(pilote, lambda: statuts(dossier)[0] == "validé" and not app._en_marche)
        await pilote.press("t")
        await attendre(pilote, lambda: statuts(dossier) == ["validé"] * 3)


async def test_interface_corrige_et_resume(dossier: Path) -> None:
    app = ouvrir(dossier, QUATRE_ECHECS)
    async with app.run_test(size=TAILLE) as pilote:
        await pilote.press("l")
        await attendre(pilote, lambda: statuts(dossier)[0] == "bloqué" and not app._en_marche)
        await pilote.press("o")
        resume = dossier / "etat" / "resumes" / "ticket-1.md"
        assert "cause 3" in resume.read_text(encoding="utf-8")
        await pilote.press("c")
        await attendre(pilote, lambda: statuts(dossier)[0] == "validé")


async def test_interface_modifier(dossier: Path) -> None:
    fichier = dossier / "tickets" / "1.md"
    avant = fichier.read_text(encoding="utf-8")
    app = ouvrir(dossier, QUATRE_ECHECS)
    async with app.run_test(size=TAILLE) as pilote:
        await pilote.press("l")
        await attendre(pilote, lambda: statuts(dossier)[0] == "bloqué" and not app._en_marche)

        await pilote.press("m")
        await pilote.pause()
        for invalide in ("cassé", texte_ticket(9), texte_ticket(1, "- #2")):
            app.screen.query_one(TextArea).text = invalide
            await pilote.press("ctrl+s")
            await pilote.pause()
            assert isinstance(app.screen, Editeur)  # reste ouvert, rien n'est écrit
            assert fichier.read_text(encoding="utf-8") == avant
            assert statuts(dossier)[0] == "bloqué"

        app.screen.query_one(TextArea).text = avant.replace("# 1 : Ticket 1", "# 1 : Précisé")
        await pilote.press("ctrl+s")
        await attendre(pilote, lambda: statuts(dossier)[0] == "validé")
        assert "Précisé" in texte(app, "#detail")
    suivi = Etat(dossier / "etat").suivi(1)
    assert (suivi.tentative, len(suivi.echecs)) == (4, 4)
