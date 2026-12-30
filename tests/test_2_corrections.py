import pytest
from conftest import Banc, ticket

from orchestrateur.boucle import rapport_blocage
from orchestrateur.faux import analyser_scenario
from orchestrateur.modele import Etape, Refus, Statut


def scenario(*echecs: tuple[int, str]) -> str:
    return "\n".join(f'[ticket-1.tentative-{n}]\n{e} = "echec : cause {n}"' for n, e in echecs)


def test_exemple_du_ticket(banc: Banc) -> None:
    assert banc.ticket(ticket(1), scenario((0, "controles"))) is Statut.VALIDE
    assert banc.etat().suivi(1).corrections == 1


def test_succes_a_la_troisieme_correction(banc: Banc) -> None:
    rates = scenario(*((n, "controles") for n in range(3)))
    assert banc.ticket(ticket(1), rates) is Statut.VALIDE
    assert banc.etat().suivi(1).corrections == 3


def test_blocage_apres_trois_corrections_ratees(banc: Banc) -> None:
    rates = scenario(*((n, "controles") for n in range(4)))
    assert banc.ticket(ticket(1), rates) is Statut.BLOQUE
    assert len([e for e in banc.etapes if "codage" in e]) == 4
    rapport = rapport_blocage(ticket(1), banc.etat())
    assert rapport.count("cause ") == 4
    assert "3 corrections ratées" in rapport


def test_causes_melangees_partagent_le_compteur(banc: Banc) -> None:
    rates = scenario((0, "controles"), (1, "relecture"), (2, "controles"), (3, "controles"))
    assert banc.ticket(ticket(1), rates) is Statut.BLOQUE
    assert [e.etape for e in banc.etat().suivi(1).echecs] == [
        Etape.CONTROLES,
        Etape.RELECTURE,
        Etape.CONTROLES,
        Etape.CONTROLES,
    ]


@pytest.mark.parametrize("etape", ["codage", "relecture"])
def test_ambiguite_signalee_sans_arreter_le_travail(banc: Banc, etape: str) -> None:
    ambigu = f'[ticket-1.tentative-0]\n{etape} = "ambigu : arrondi non précisé"'
    assert banc.ticket(ticket(1), ambigu) is Statut.VALIDE
    suivi = banc.etat().suivi(1)
    assert suivi.corrections == 0
    assert suivi.echecs == []
    assert suivi.signalements == ("arrondi non précisé",)
    assert "SIGNALEMENT : arrondi" in banc.etat().chemin_log(1).read_text(encoding="utf-8")


def test_signalement_visible_si_le_ticket_bloque(banc: Banc) -> None:
    rates = scenario(*((n, "controles") for n in range(4)))
    rates = rates.replace("[ticket-1.tentative-0]", '[ticket-1.tentative-0]\ncodage = "ambigu : x"')
    assert banc.ticket(ticket(1), rates) is Statut.BLOQUE
    assert "Signalé par l'agent : x" in rapport_blocage(ticket(1), banc.etat())


def test_controles_en_echec_gardent_la_session(banc: Banc) -> None:
    banc.ticket(ticket(1), scenario((0, "controles")))
    premier, correction, _ = banc.demandes
    assert correction.session == premier.session
    assert correction.remarques == ("cause 0",)


def test_relecture_prouvee_corrige_dans_la_meme_session(banc: Banc) -> None:
    banc.ticket(ticket(1), scenario((0, "relecture")))
    codage, relecture, correction, seconde_relecture = banc.demandes
    assert correction.session == codage.session
    assert len({d.session for d in banc.demandes}) == 3
    assert "cause 0" in correction.remarques[0] and "test du relecteur" in correction.remarques[0]
    assert banc.etapes[-3:] == ["1 codage 1", "1 contrôles 1", "1 relecture 1"]


@pytest.mark.parametrize(
    "texte",
    [
        '[ticket-1.tentative-0]\ncontrole = "ok"',
        '[ticket-1.tentative-0]\ncodage = "raté"',
        '[ticket-1.tentative-0]\ncontroles = "ambigu : x"',
        '[ticket-1]\ncodage = "ok"',
        '[billet-1.tentative-0]\ncodage = "ok"',
        "duree_etape = -1",
        "pas du toml",
    ],
)
def test_scenario_mal_ecrit_refuse(texte: str) -> None:
    with pytest.raises(Refus, match="Scénario"):
        analyser_scenario(texte)
