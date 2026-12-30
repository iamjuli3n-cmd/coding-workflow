"""Une PR par feature, vers un vrai dépôt Git local. Seul `gh` est remplacé."""

import json
import subprocess
import sys
import threading
from pathlib import Path
from typing import Any

import pytest
from conftest import ticket

from orchestrateur.atelier import Atelier
from orchestrateur.bilan import bilan
from orchestrateur.etat import Etat
from orchestrateur.livraison import Livreur, _simplifier, lire_livraisons
from orchestrateur.modele import Statut, Ticket
from orchestrateur.projet import Projet


def git(dossier: Path, *arguments: str) -> str:
    identite = ("-c", "user.name=essai", "-c", "user.email=essai@localhost")
    commande = ["git", *identite, *arguments]
    fini = subprocess.run(commande, cwd=dossier, capture_output=True, encoding="utf-8")
    assert fini.returncode == 0, fini.stderr
    return fini.stdout


class Usine:
    def __init__(self, racine: Path) -> None:
        self.racine = racine
        (racine / "depot").mkdir()
        (racine / "depot" / "a.py").write_text("a = 0\n", encoding="utf-8")
        (racine / "tests").mkdir()
        (racine / "distant").mkdir()
        git(racine / "distant", "init", "-q", "--bare", "-b", "main")
        git(racine, "clone", "-q", "distant", "source")
        (racine / "source" / "a.py").write_text("a = 0\n", encoding="utf-8")
        git(racine / "source", "add", "-A")
        git(racine / "source", "commit", "-q", "-m", "Départ")
        git(racine / "source", "push", "-q", "origin", "HEAD:main")
        projet = Projet(racine / "depot", str(racine / "tests" / "{numero}.py"), "tests", "m", ())
        self.atelier = Atelier(racine / "atelier", projet)
        self.etat = Etat(racine / "etat")
        self.messages: list[str] = []

    def coder(self, un_ticket: Ticket, fichier: str, contenu: str) -> None:
        (self.racine / "tests" / f"{un_ticket.numero}.py").write_text("", encoding="utf-8")
        dossier = self.atelier.preparer(un_ticket, True)
        (dossier / fichier).write_text(contenu, encoding="utf-8")
        self.atelier.verifier(un_ticket, 0)
        self.atelier.integrer(un_ticket, ())
        self.etat.suivi(un_ticket.numero).statut = Statut.VALIDE

    def livrer(self, *tickets: Ticket) -> None:
        livreur = Livreur(
            "moi/essai",
            self.atelier,
            self.etat.dossier,
            self.messages.append,
            (sys.executable, str(Path(__file__).parent / "faux_gh.py"), str(self.racine)),
            str(self.racine / "distant"),
            0.01,
        )
        livreur.livrer(tickets, self.etat, threading.Event())

    def ci(self, *reponses: str) -> None:
        (self.racine / "ci.json").write_text(json.dumps(reponses), encoding="utf-8")

    def prs(self) -> list[dict[str, Any]]:
        fichier = self.racine / "github.json"
        if not fichier.exists():
            return []
        return json.loads(fichier.read_text(encoding="utf-8")).get("prs", [])

    def distant(self, *arguments: str) -> str:
        return git(self.racine / "distant", *arguments)

    def accepter(self, branche: str) -> None:
        self.distant("update-ref", "refs/heads/main", f"refs/heads/{branche}")
        donnees = json.loads((self.racine / "github.json").read_text(encoding="utf-8"))
        for pr in donnees["prs"]:
            pr["state"] = "MERGED" if pr["head"] == branche else pr["state"]
        (self.racine / "github.json").write_text(json.dumps(donnees), encoding="utf-8")


@pytest.fixture
def usine(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Usine:
    for role in ("AUTHOR", "COMMITTER"):  # la machine de CI n'a pas d'identité Git
        monkeypatch.setenv(f"GIT_{role}_NAME", "moi")
        monkeypatch.setenv(f"GIT_{role}_EMAIL", "moi@localhost")
    return Usine(tmp_path)


def test_une_pr_par_feature_terminee(usine: Usine) -> None:
    un, deux, trois = ticket(1), ticket(2), ticket(3, feature="autre")
    usine.ci("pending", "pass")
    usine.coder(un, "b.py", "b = 1\n")
    usine.livrer(un, deux, trois)
    assert usine.prs() == []  # la feature n'est pas finie

    usine.coder(deux, "c.py", "c = 1\n")
    usine.livrer(un, deux, trois)
    [pr] = usine.prs()
    assert (pr["head"], pr["base"]) == ("feature/demo", "main")
    journal = usine.distant("log", "--format=%an %s", "main..feature/demo").splitlines()
    assert journal == ["moi Ticket 2 : Ticket 2", "moi Ticket 1 : Ticket 1"]
    assert "CI réussie, à toi de l'accepter" in bilan([un, deux, trois], usine.etat)
    assert not usine.atelier.dossier(un).exists()  # dossier de travail rangé
    assert usine.atelier.valide.exists()

    usine.livrer(un, deux, trois)
    assert len(usine.prs()) == 1
    usine.accepter("feature/demo")
    usine.livrer(un, deux, trois)
    assert "à toi de l'accepter" not in bilan([un, deux, trois], usine.etat)


def test_ci_en_echec_signalee(usine: Usine) -> None:
    usine.ci("fail")
    usine.coder(ticket(1), "b.py", "b = 1\n")
    usine.livrer(ticket(1))
    assert "CI échouée, à regarder" in bilan([ticket(1)], usine.etat)


def test_une_feature_attend_celle_dont_elle_depend(usine: Usine) -> None:
    un, deux = ticket(1), ticket(2, 1, feature="suite")
    usine.coder(un, "b.py", "b = 1\n")
    usine.coder(deux, "b.py", "b = 2\n")
    usine.livrer(un, deux)
    assert [x["head"] for x in usine.prs()] == ["feature/demo"]
    assert "attend que la PR de « demo »" in bilan([un, deux], usine.etat)
    usine.accepter("feature/demo")
    usine.livrer(un, deux)
    assert usine.prs()[1]["head"] == "feature/suite"
    assert usine.distant("show", "feature/suite:b.py") == "b = 2\n"


def test_conflit_avec_le_repo(usine: Usine) -> None:
    (usine.racine / "source" / "a.py").write_text("a = 5\n", encoding="utf-8")
    git(usine.racine / "source", "commit", "-qam", "Ailleurs")
    git(usine.racine / "source", "push", "-q", "origin", "HEAD:main")
    usine.coder(ticket(1), "a.py", "a = 1\n")
    usine.livrer(ticket(1))
    assert "conflit" in lire_livraisons(usine.etat.dossier)["demo"].probleme
    assert usine.prs() == [] and usine.atelier.dossier(ticket(1)).exists()


def test_rien_de_personnel_ne_part(usine: Usine) -> None:
    usine.coder(ticket(1), "b.py", f"b = {str(Path.home())!r}\n")
    usine.livrer(ticket(1))
    assert "ton nom" in lire_livraisons(usine.etat.dossier)["demo"].probleme
    assert "feature" not in usine.distant("branch")


def test_panne_internet(usine: Usine) -> None:
    usine.coder(ticket(1), "b.py", "b = 1\n")
    (usine.racine / "coupure").touch()
    usine.livrer(ticket(1))
    assert "impossible pour l'instant" in usine.messages[0]
    (usine.racine / "coupure").unlink()
    usine.livrer(ticket(1))
    assert len(usine.prs()) == 1
    assert "CI absente" in bilan([ticket(1)], usine.etat)


def test_branche_d_un_autre_jamais_ecrasee(usine: Usine) -> None:
    usine.distant("branch", "feature/demo", "main")
    usine.coder(ticket(1), "b.py", "b = 1\n")
    usine.livrer(ticket(1))
    assert "existe déjà" in lire_livraisons(usine.etat.dossier)["demo"].probleme
    assert usine.distant("rev-parse", "feature/demo") == usine.distant("rev-parse", "main")


def test_nom_de_branche() -> None:
    assert _simplifier("Dépenses & budgets") == "depenses-budgets"
    assert _simplifier("…") == "sans-nom"
