import json
import sys
from contextlib import nullcontext
from pathlib import Path
from typing import Any

import pytest
from conftest import Banc, attendre, messages, ouvrir, statuts, texte_ticket, ticket

from orchestrateur import claude
from orchestrateur.bilan import bilan, ecrire_bilan, erreurs_repetees
from orchestrateur.deblocage import reprendre_apres_claude
from orchestrateur.etat import Etat
from orchestrateur.github import Miroir, nettoyer
from orchestrateur.interface import Interface, Lecture
from orchestrateur.lot import Choix
from orchestrateur.modele import Refus, Statut

QUATRE_ECHECS = "".join(
    f'[ticket-1.tentative-{n}]\ncontroles = "echec : E501 trop long {n}"\n' for n in range(4)
)

# --- Bilan ---


def test_bilan_commence_par_ce_qu_il_faut_decider(banc: Banc) -> None:
    tickets = [ticket(1), ticket(2, 1), ticket(3, 2), ticket(4)]
    banc.lot(tickets, Choix(), QUATRE_ECHECS + '[ticket-4.tentative-0]\ncodage = "ambigu : flou"')
    lu = bilan(tickets, banc.etat())
    assert "1 validés sur 4, 1 bloqués" in lu
    assert lu.index("## À décider") < lu.index("## À savoir") < lu.index("## Validés")
    assert "Tickets qui attendent : 2." in lu and "E501 trop long 3" in lu
    assert "**Ticket 4** : flou" in lu
    assert "Ticket 3, Ticket 3 : à faire, attend le ticket 2" in lu
    assert erreurs_repetees(tickets, banc.etat()) == [("E501", 4)]


# --- GitHub ---


class Depot:
    def __init__(self, racine: Path) -> None:
        self.racine = racine
        self.etat = Etat(racine / "etat")
        self.pannes: list[str] = []

    def miroir(self) -> Miroir:
        commande = (sys.executable, str(Path(__file__).parent / "faux_gh.py"), str(self.racine))
        return Miroir("moi/essai", self.racine / "tickets", self.etat, self.pannes.append, commande)

    def lire(self) -> dict[str, Any]:
        return json.loads((self.racine / "github.json").read_text(encoding="utf-8"))

    def issue(self, titre: str) -> dict[str, Any]:
        [trouvee] = [x for x in self.lire()["issues"] if x["title"] == titre]
        return trouvee


@pytest.fixture
def depot(dossier: Path) -> Depot:
    return Depot(dossier)


def test_copie_complete(depot: Depot) -> None:
    miroir = depot.miroir()
    miroir.synchroniser()
    assert [x["number"] for x in depot.lire()["issues"]] == [11, 12, 13]
    assert "- #11" in depot.issue("2 : Ticket 2")["body"]  # le numéro de l'issue, pas du ticket
    assert depot.issue("1 : Ticket 1")["labels"] == ["orchestrateur", "état : à faire"]

    banc = Banc(depot.racine / "etat")
    banc.ticket(ticket(1), '[ticket-1.tentative-0]\ncontroles = "echec : @ruff refuse"')
    depot.etat = banc.etat()
    ecrire_bilan([ticket(1)], depot.etat)
    depot.miroir().synchroniser()  # programme relancé : rien n'est créé en double
    issue = depot.issue("1 : Ticket 1")
    assert (issue["state"], issue["labels"]) == ("CLOSED", ["orchestrateur", "état : validé"])
    assert len(issue["comments"]) == 1 and "~~~~\n@ruff refuse\n~~~~" in issue["comments"][0]
    assert "1 validés sur 1" in depot.issue("Bilan : demo")["body"]
    assert len(depot.lire()["issues"]) == 4

    avant = len(depot.lire()["appels"])
    depot.miroir().synchroniser()
    assert depot.lire()["appels"][avant:] == ["label list", "issue list"]  # rien à changer


def test_ticket_modifie_recopie(depot: Depot) -> None:
    depot.miroir().synchroniser()
    fichier = depot.racine / "tickets" / "1.md"
    fichier.write_text(texte_ticket(1, Objectif="Nouveau"), encoding="utf-8")
    depot.miroir().synchroniser()
    assert "Nouveau" in depot.issue("1 : Ticket 1")["body"]


def test_panne_internet_n_arrete_rien_puis_se_rattrape(depot: Depot) -> None:
    (depot.racine / "coupure").touch()
    miroir = depot.miroir()
    miroir.demarrer()
    depot.etat.enregistrer()
    miroir.fermer()
    assert len(depot.pannes) == 1 and "le lot continue" in depot.pannes[0]
    (depot.racine / "coupure").unlink()
    miroir = depot.miroir()
    miroir.demarrer()
    miroir.fermer()
    assert len(depot.lire()["issues"]) == 3 and len(depot.pannes) == 1


def test_rien_de_personnel_sur_github() -> None:
    maison = Path.home()
    lu = nettoyer(f"{maison}\\projet {maison.as_posix()}/x C:\\\\{maison.name}")
    assert maison.name.lower() not in lu.lower()


def test_nom_de_repo_invalide(depot: Depot) -> None:
    with pytest.raises(Refus, match="nom/repo"):
        Miroir("essai", depot.racine, depot.etat, print)


# --- Claude ---


def test_deux_essais_de_claude_au_plus(banc: Banc) -> None:
    tout_rate = "".join(
        f'[ticket-1.tentative-{n}]\ncontroles = "echec : cause {n}"\n' for n in range(9)
    )
    banc.ticket(ticket(1), tout_rate)
    for essai in (1, 2):
        banc.etapes.clear()
        reprendre_apres_claude(ticket(1), banc.etat(), ("seuil flou",))
        assert banc.ticket(ticket(1), tout_rate) is Statut.BLOQUE
        # Le modèle local donne son avis, mais ne reprend pas la main.
        assert banc.etapes == [f"1 contrôles {3 + essai}", f"1 diagnostic {3 + essai}"]
        assert "Claude" in banc.etat().suivi(1).motif_blocage
    with pytest.raises(Refus, match="déjà fait"):
        reprendre_apres_claude(ticket(1), banc.etat())
    assert banc.etat().suivi(1).signalements == ("seuil flou",) * 2


async def test_bouton_claude_et_bilan(dossier: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    ouverts: list[list[str]] = []
    travail = dossier / "ticket-1"
    travail.mkdir()

    class FauxAtelier:
        def dossier(self, _: object) -> Path:
            return travail

        def prendre_signalements(self, _: object) -> tuple[str, ...]:
            return ()

    monkeypatch.setattr(claude.shutil, "which", lambda _: "claude")
    monkeypatch.setattr(claude.subprocess, "run", lambda commande, cwd: ouverts.append(commande))
    monkeypatch.setattr(Interface, "suspend", lambda _: nullcontext())
    app = ouvrir(dossier, QUATRE_ECHECS)
    async with app.run_test(size=(110, 30)) as pilote:
        await pilote.press("l")
        await attendre(pilote, lambda: statuts(dossier)[0] == "bloqué" and not app._en_marche)
        await pilote.press("b")
        await pilote.pause()
        assert isinstance(app.screen, Lecture)
        await pilote.press("escape")
        await pilote.press("g")  # sans vrai projet : refusé, rien ne s'ouvre
        await pilote.pause()
        assert "vrai projet" in messages(app) and not ouverts

        app._atelier = FauxAtelier()  # type: ignore[assignment]
        await pilote.press("g")
        await attendre(pilote, lambda: statuts(dossier)[0] == "validé")
    assert ouverts == [["claude", "--model", "opus", ouverts[0][-1]]]
    consigne = (travail / "POUR_CLAUDE.md").read_text(encoding="utf-8")
    assert "E501 trop long 3" in consigne and "jamais le ticket" in consigne
