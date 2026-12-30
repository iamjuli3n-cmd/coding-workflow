"""Le relecteur prouve par un test, l'arbitre tranche, l'essai de zéro reçoit une note."""

from conftest import Banc, ticket

from orchestrateur.lot import Choix
from orchestrateur.modele import Demande, Resultat, Statut, Verdict


def rates(numero: int, etape: str, *tentatives: int) -> str:
    return "".join(
        f'[ticket-{numero}.tentative-{n}]\n{etape} = "echec : cause {n}"\n' for n in tentatives
    )


def test_deuxieme_echec_repart_de_zero_avec_une_note(banc: Banc) -> None:
    assert banc.ticket(ticket(1), rates(1, "controles", 0, 1, 2)) is Statut.VALIDE
    essai, correction, de_zero, derniere, _ = banc.demandes
    assert [d.de_zero for d in (essai, correction, de_zero, derniere)] == [0, 0, 1, 0]
    assert essai.session == correction.session != de_zero.session == derniere.session
    assert de_zero.ancienne_session == essai.session
    assert de_zero.remarques == ("Échec 1, contrôles : cause 0", "Échec 2, contrôles : cause 1")
    assert derniere.remarques == ("cause 2",)


def test_arbitre_donne_tort_au_test(banc: Banc) -> None:
    assert banc.ticket(ticket(1), rates(1, "relecture", 0, 1)) is Statut.A_VERIFIER
    assert banc.integres == []
    banc.etapes.clear()
    assert banc.ticket(ticket(1)) is Statut.VALIDE
    # Le code est revérifié avec les tickets validés entre-temps.
    assert banc.etapes == ["1 arbitrage 1", "1 contrôles 1"]
    assert banc.integres == [1]
    assert banc.gardes == ()  # jugé faux
    assert len({d.session for d in banc.demandes}) == 3  # codeur, relecteur, arbitre


def test_arbitre_donne_tort_au_code(banc: Banc) -> None:
    scenario = rates(1, "relecture", 0) + (
        '[ticket-1.tentative-1]\nrelecture = "echec : x"\narbitrage = "echec : seuil inclus"\n'
    )
    banc.ticket(ticket(1), scenario)
    banc.demandes.clear()
    assert banc.ticket(ticket(1), scenario) is Statut.VALIDE
    arbitrage, correction = banc.demandes  # pas de nouvelle relecture : le test suffit
    assert banc.gardes == ("test du relecteur",)
    assert "test du relecteur" in arbitrage.remarques[0]
    assert correction.remarques[-1] == "seuil inclus"


def test_derniere_correction_ratee_bloque(banc: Banc) -> None:
    scenario = (
        rates(1, "relecture", 0, 2)
        + '[ticket-1.tentative-1]\nrelecture = "echec : x"\narbitrage = "echec : y"\n'
    )
    banc.ticket(ticket(1), scenario)
    assert banc.ticket(ticket(1), scenario) is Statut.BLOQUE
    assert "arbitre" in banc.etat().suivi(1).motif_blocage


def test_conflit_apres_l_arbitre(banc: Banc) -> None:
    """Le test écarté par l'arbitre ne doit pas revenir bloquer le ticket."""
    banc.ticket(ticket(1), rates(1, "relecture", 0, 1))
    assert banc.ticket(ticket(1), rates(1, "controles", 1) + rates(1, "relecture", 2)) is (
        Statut.VALIDE
    )
    assert banc.etat().suivi(1).tentative == 2


def test_l_arbitre_passe_en_fin_de_lot(banc: Banc) -> None:
    banc.lot([ticket(1), ticket(2)], Choix(), rates(1, "relecture", 0, 1))
    assert banc.etapes.index("1 arbitrage 1") > banc.etapes.index("2 relecture 0")
    assert banc.etat().statut(1) is Statut.VALIDE


def test_l_arbitre_passe_tout_de_suite_si_un_ticket_attend(banc: Banc) -> None:
    banc.lot([ticket(1), ticket(2), ticket(3, 1)], Choix(), rates(1, "relecture", 0, 1))
    assert banc.etapes.index("1 arbitrage 1") < banc.etapes.index("2 codage 0")
    assert banc.integres == [1, 2, 3]


def test_l_arbitre_ne_compte_pas_dans_le_nombre(banc: Banc) -> None:
    banc.lot([ticket(1), ticket(2)], Choix(nombre=1), rates(1, "relecture", 0, 1))
    assert banc.etat().statut(1) is Statut.VALIDE
    assert banc.ordre() == [1]


def test_remarque_sans_preuve_ne_bloque_pas(banc: Banc) -> None:
    from orchestrateur.boucle import _relire
    from orchestrateur.etat import Suivi
    from orchestrateur.faux import FauxControles, analyser_scenario
    from orchestrateur.modele import Etape

    class SansTest:
        def executer(self, demande: Demande) -> Resultat:
            return Resultat(Verdict.ECHEC, ("je n'aime pas",))

    demande = Demande(ticket(1), Etape.RELECTURE, "s", 0, ())
    controles = FauxControles(analyser_scenario(""))
    resultat = _relire(demande, Suivi(), SansTest(), controles)
    assert resultat.verdict is Verdict.OK
    assert "non prouvée" in resultat.signalements[0]
