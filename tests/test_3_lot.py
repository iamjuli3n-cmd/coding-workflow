import pytest
from conftest import Banc, ticket

from orchestrateur.lot import Choix, verifier_dependances
from orchestrateur.modele import Refus, Statut

QUATRE = [ticket(1), ticket(2, 1), ticket(3, 1), ticket(4, 2)]
DEUX_BLOQUE = "\n".join(f'[ticket-2.tentative-{n}]\ncontroles = "echec : flou"' for n in range(4))


def statuts(banc: Banc) -> list[str]:
    return [str(banc.etat().statut(n)) for n in (1, 2, 3, 4)]


def test_feature_dans_l_ordre(banc: Banc) -> None:
    banc.lot(list(reversed(QUATRE)), Choix(feature="demo"))
    assert banc.ordre() == [1, 2, 3, 4]


def test_un_ticket_bloque_n_arrete_que_ses_dependants(banc: Banc) -> None:
    banc.lot(QUATRE, Choix(feature="demo"), DEUX_BLOQUE)
    assert statuts(banc) == ["validé", "bloqué", "validé", "à faire"]


def test_blocage_indirect(banc: Banc) -> None:
    chaine = [ticket(1), ticket(2, 1), ticket(3, 2), ticket(4, 3)]
    banc.lot(chaine, Choix(), DEUX_BLOQUE)
    assert statuts(banc) == ["validé", "bloqué", "à faire", "à faire"]


def test_nombre(banc: Banc) -> None:
    banc.lot(QUATRE, Choix(nombre=2))
    assert banc.ordre() == [1, 2]
    banc.lot(QUATRE, Choix(nombre=1))
    assert banc.ordre() == [1, 2, 3]


def test_feature_ignore_les_autres(banc: Banc) -> None:
    banc.lot([ticket(1), ticket(2, feature="autre")], Choix(feature="autre"))
    assert banc.ordre() == [2]


def test_boucle_de_dependances() -> None:
    with pytest.raises(Refus, match="en boucle"):
        verifier_dependances([ticket(1, 2), ticket(2, 1)])


def test_sens_de_la_boucle_affichee() -> None:
    # 1 dépend de 2, 2 de 3, 3 de 1.
    with pytest.raises(Refus) as refus:
        verifier_dependances([ticket(1, 2), ticket(2, 3), ticket(3, 1)])
    chaine = [int(n) for n in str(refus.value).split(" : ")[1].split(" → ")]
    suivants = {1: 2, 2: 3, 3: 1}
    assert all(suivants[a] == b for a, b in zip(chaine, chaine[1:], strict=False))


@pytest.mark.parametrize(
    ("tickets", "choix", "message"),
    [
        ([ticket(1, 9)], Choix(), "dépendance inconnue #9"),
        ([ticket(1, 2), ticket(2, 1)], Choix(), "en boucle"),
        (QUATRE, Choix(ticket=4), "non débloqué : attend #2"),
        (QUATRE, Choix(ticket=8), "Ticket 8 inconnu"),
        (QUATRE, Choix(feature="rien"), "Feature inconnue"),
    ],
)
def test_refus_avant_tout_lancement(banc: Banc, tickets: list, choix: Choix, message: str) -> None:
    with pytest.raises(Refus, match=message):
        banc.lot(tickets, choix)
    assert banc.etapes == []


def test_ticket_bloque_non_relance(banc: Banc) -> None:
    banc.lot(QUATRE, Choix(), DEUX_BLOQUE)
    with pytest.raises(Refus, match="Ticket 2 bloqué"):
        banc.lot(QUATRE, Choix(ticket=2))


def test_rien_a_lancer(banc: Banc) -> None:
    banc.lot(QUATRE, Choix())
    banc.etapes.clear()
    banc.lot(QUATRE, Choix())
    assert banc.etapes == []
    assert banc.etat().statut(4) is Statut.VALIDE


def test_choix_invalides() -> None:
    with pytest.raises(Refus):
        Choix(ticket=1, nombre=2)
    with pytest.raises(Refus):
        Choix(nombre=0)
