from pathlib import Path

import pytest
from conftest import Banc, texte_ticket, ticket

from orchestrateur.lecture import RUBRIQUES, analyser_ticket, lire_dossier, lire_ticket
from orchestrateur.modele import Refus, Statut

RACINE = Path(__file__).parent.parent


def test_parcours_reussi_dans_l_ordre(banc: Banc) -> None:
    assert banc.ticket(ticket(1)) is Statut.VALIDE
    assert banc.etapes == ["1 codage 0", "1 contrôles 0", "1 relecture 0"]
    assert banc.etat().statut(1) is Statut.VALIDE
    assert "validé" in banc.etat().chemin_log(1).read_text(encoding="utf-8")


def test_codeur_et_relecteur_ont_des_sessions_distinctes(banc: Banc) -> None:
    banc.ticket(ticket(1))
    codeur, relecteur = (d.session for d in banc.demandes)
    assert codeur and relecteur and codeur != relecteur


def test_etat_relu_identique(banc: Banc) -> None:
    banc.ticket(ticket(1), '[ticket-1.tentative-0]\ncontroles = "echec : é"')
    etat = banc.etat()
    etat.enregistrer()
    assert banc.etat().suivi(1) == etat.suivi(1)
    assert not list(banc.dossier.glob("*.tmp"))


@pytest.mark.parametrize("rubrique", RUBRIQUES)
def test_rubrique_absente_ou_vide_refusee(rubrique: str) -> None:
    complet = texte_ticket(**{rubrique: "CONTENU"})
    absente = complet.replace(f"## {rubrique}\n\nCONTENU", "")
    with pytest.raises(Refus, match=f"Ticket 1 refusé : rubrique « {rubrique} » manquante"):
        analyser_ticket(absente, "t.md")
    with pytest.raises(Refus, match=f"Ticket 1 refusé : rubrique « {rubrique} » vide"):
        analyser_ticket(complet.replace("CONTENU", "  "), "t.md")


def test_titre_dans_un_bloc_de_code_n_est_pas_une_rubrique() -> None:
    exemple = "```md\n## Objectif\n```"
    assert analyser_ticket(texte_ticket(Exemples=exemple), "t").rubriques["Exemples"] == exemple


@pytest.mark.parametrize("texte", ["", "bonjour", "# sans numéro"])
def test_titre_invalide(texte: str) -> None:
    with pytest.raises(Refus, match="t.md refusé"):
        analyser_ticket(texte, "t.md")


def test_dependances_lues() -> None:
    lu = analyser_ticket(texte_ticket(3, "- #1\n- #2 pour la boucle"), "t")
    assert lu.dependances == (1, 2)
    with pytest.raises(Refus, match="dépendance illisible"):
        analyser_ticket(texte_ticket(3, "le ticket 2"), "t")


def test_numero_en_double(tmp_path: Path) -> None:
    for nom in ("a.md", "b.md"):
        (tmp_path / nom).write_text(texte_ticket(1), encoding="utf-8")
    with pytest.raises(Refus, match="en double"):
        lire_dossier(tmp_path)


def test_fichier_avec_bom_windows(tmp_path: Path) -> None:
    (tmp_path / "a.md").write_text(texte_ticket(1), encoding="utf-8-sig")
    assert lire_ticket(tmp_path / "a.md").numero == 1


def test_les_vrais_tickets_du_projet_sont_lisibles() -> None:
    tickets = lire_dossier(RACINE / "docs" / "tickets")
    assert [t.dependances for t in tickets] == [(), (1,), (2,), (3,), (4,), (5,)]
