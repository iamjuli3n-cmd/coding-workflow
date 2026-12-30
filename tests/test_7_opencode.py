"""La vraie boucle, un vrai dépôt Git et de vrais contrôles. Seul OpenCode est remplacé."""

import json
import subprocess
import sys
import threading
from dataclasses import dataclass, replace
from pathlib import Path

import pytest
from conftest import ticket

from orchestrateur.atelier import Atelier
from orchestrateur.boucle import executer_ticket
from orchestrateur.deblocage import reprendre_aux_controles
from orchestrateur.etat import Etat
from orchestrateur.modele import Demande, Etape, Panne, Refus, Statut
from orchestrateur.opencode import AgentOpenCode
from orchestrateur.projet import Projet, lire_projet

PYTHON = Path(sys.executable).as_posix()
PAS_DE_CAUSE = "dire('Rien à dire.\\nVERDICT : DÉVELOPPEUR')"
CONFORME = "dire('Rien à redire.\\nVERDICT : CONFORME')"


def ecrire(chemin: str, contenu: str) -> str:
    return f"Path({chemin!r}).write_text({contenu!r}, encoding='utf-8')"


@dataclass
class Chantier:
    racine: Path
    projet: Projet

    def lancer(self, numero: int, *actions: str) -> Statut:
        """Une action par appel attendu à OpenCode."""
        (self.racine / "appels.jsonl").unlink(missing_ok=True)
        (self.racine / "actions.json").write_text(json.dumps(actions), encoding="utf-8")
        atelier = Atelier(self.racine / "atelier", self.projet)
        agent = AgentOpenCode(atelier, self.projet, self.racine / "agent")
        statut = executer_ticket(ticket(numero), agent, atelier, self.etat(), threading.Event())
        assert len(self.appels()) == len(actions)
        return statut

    def etat(self) -> Etat:
        return Etat(self.racine / "etat")

    def appels(self) -> list[list[str]]:
        lignes = (self.racine / "appels.jsonl").read_text(encoding="utf-8").splitlines()
        return [json.loads(x) for x in lignes]

    def dossier(self, numero: int) -> Path:
        return self.racine / "atelier" / f"ticket-{numero}"

    def valide(self, chemin: str) -> str:
        return (self.racine / "atelier" / "valide" / chemin).read_text(encoding="utf-8")

    def commits(self) -> list[str]:
        return subprocess.run(
            ["git", "log", "--format=%s", "valide"],
            cwd=self.racine / "atelier" / "valide",
            capture_output=True,
            encoding="utf-8",
        ).stdout.splitlines()


@pytest.fixture
def chantier(tmp_path: Path) -> Chantier:
    depot = tmp_path / "depot"
    depot.mkdir()
    (depot / "commun.py").write_text("debut = 0\n", encoding="utf-8")
    (depot / "reglages.txt").write_text("strict\n", encoding="utf-8")
    acceptation = tmp_path / "acceptation"
    acceptation.mkdir()
    for n in (1, 2):
        texte = f"import commun\nassert commun.valeur_{n} == {n}, 'valeur fausse'\n"
        (acceptation / f"ticket_{n}.py").write_text(texte, encoding="utf-8")
    verifier = tmp_path / "verifier.py"
    verifier.write_text(
        "import runpy, sys\nfrom pathlib import Path\n"
        "sys.dont_write_bytecode = True\nsys.path.insert(0, '.')\n"
        "for t in sorted(Path('tests').glob('*.py')): runpy.run_path(str(t))\n",
        encoding="utf-8",
    )
    lanceur = tmp_path / "lanceur.py"  # comme pytest : 1 si le test échoue, 2 s'il est illisible
    lanceur.write_text(
        "import sys, traceback\nsys.path.insert(0, '.')\n"
        "try: code = compile(open('essai_relecteur.py').read(), 'essai', 'exec')\n"
        "except SyntaxError: sys.exit(2)\n"
        "try: exec(code)\nexcept Exception: traceback.print_exc(); sys.exit(1)\n",
        encoding="utf-8",
    )
    projet = Projet(
        depot=depot,
        tests=str(acceptation / "ticket_{numero}.py"),
        destination_tests="tests",
        modele="essai/modele",
        controles=(f'"{PYTHON}" "{verifier.as_posix()}"',),
        proteges=("reglages.txt",),
        test_relecteur="essai_relecteur.py",
        commande_test_relecteur=f'"{PYTHON}" -B "{lanceur.as_posix()}"',
        opencode=(sys.executable, str(Path(__file__).parent / "faux_opencode.py"), str(tmp_path)),
    )
    return Chantier(tmp_path, projet)


def test_deux_tickets_qui_s_enchainent(chantier: Chantier) -> None:
    assert chantier.lancer(1, ecrire("commun.py", "valeur_1 = 1\n"), CONFORME) is Statut.VALIDE
    suite = "p = Path('commun.py'); p.write_text(p.read_text() + 'valeur_2 = 2\\n')"
    assert chantier.lancer(2, suite, CONFORME) is Statut.VALIDE
    assert chantier.valide("commun.py") == "valeur_1 = 1\nvaleur_2 = 2\n"
    assert chantier.commits() == ["Ticket 2 : Ticket 2", "Ticket 1 : Ticket 1", "Code de départ"]
    assert (chantier.projet.depot / "commun.py").read_text(encoding="utf-8") == "debut = 0\n"
    assert not (chantier.racine / "atelier" / "valide" / "TICKET.md").exists()


def test_correction_dans_la_meme_session(chantier: Chantier) -> None:
    faux, juste = ecrire("commun.py", "valeur_1 = 9\n"), ecrire("commun.py", "valeur_1 = 1\n")
    assert chantier.lancer(1, faux, juste, CONFORME) is Statut.VALIDE
    premier, correction, relecture = chantier.appels()
    assert "--session" not in premier and "--session" not in relecture
    assert correction[correction.index("--session") + 1] == "ses_0"
    assert "valeur fausse" in correction[-1]
    assert [a[a.index("--agent") + 1] for a in chantier.appels()] == [
        "codeur",
        "codeur",
        "relecteur",
    ]


def bloquant(test: str) -> str:
    texte = f"CRITÈRE : c\nPROBLÈME : le nom manque\n```python\n{test}\n```\nVERDICT : BLOQUANT"
    return f"dire({texte!r})"


def test_relecteur_prouve_puis_correction(chantier: Chantier) -> None:
    juste = ecrire("commun.py", "valeur_1 = 1\n")
    complet = ecrire("commun.py", "valeur_1 = 1\nnom = 'x'\n")
    avis = bloquant("import commun\ncommun.nom")
    assert chantier.lancer(1, juste, avis, complet, CONFORME) is Statut.VALIDE
    correction = chantier.appels()[2]
    assert correction[correction.index("--session") + 1] == "ses_0"
    assert "le nom manque" in correction[-1] and "AttributeError" in correction[-1]
    assert not (chantier.racine / "atelier" / "valide" / "essai_relecteur.py").exists()
    # Le test a révélé un vrai bug : il rejoint les tests du projet.
    assert "commun.nom" in chantier.valide("tests/test_relecteur_ticket_1_1.py")
    assert "ajouté au projet" in chantier.etat().suivi(1).evenements[-1]
    assert not (chantier.dossier(1) / "essai_relecteur.py").exists()


@pytest.mark.parametrize("test", ["import commun", "pas du python ("])
def test_relecteur_sans_vraie_preuve(chantier: Chantier, test: str) -> None:
    """Un test qui passe, ou qui ne se lance pas, ne prouve rien."""
    juste = ecrire("commun.py", "valeur_1 = 1\n")
    assert chantier.lancer(1, juste, bloquant(test)) is Statut.VALIDE
    assert "non prouvée" in chantier.etat().suivi(1).signalements[0]


@pytest.mark.parametrize("tort", ["TEST FAUX", "CODE FAUX"])
def test_arbitre(chantier: Chantier, tort: str) -> None:
    juste = ecrire("commun.py", "valeur_1 = 1\n")
    complet = ecrire("commun.py", "valeur_1 = 1\nnom = 'x'\n")
    avis = bloquant("import commun\ncommun.nom")
    assert chantier.lancer(1, juste, avis, "pass") is Statut.A_VERIFIER
    decision = f"dire('Le ticket dit ceci.\\nVERDICT : {tort}')"
    suite = (complet,) if tort == "CODE FAUX" else ()
    assert chantier.lancer(1, decision, *suite) is Statut.VALIDE
    arbitrage = chantier.appels()[0]
    assert "commun.nom" in arbitrage[-1] and "--session" not in arbitrage
    if suite:
        assert "Le ticket dit ceci." in chantier.appels()[1][-1]
    else:
        assert "Le ticket dit ceci." in chantier.etat().suivi(1).signalements[0]


def test_test_garde_seulement_s_il_passe_les_controles(chantier: Chantier) -> None:
    refuse = (
        "import commun, sys\ncommun.nom\nif len(sys.argv) != 1 or 'runpy' in sys.modules: 1 / 0"
    )
    juste = ecrire("commun.py", "valeur_1 = 1\n")
    complet = ecrire("commun.py", "valeur_1 = 1\nnom = 'x'\n")
    assert chantier.lancer(1, juste, bloquant(refuse), complet, CONFORME) is Statut.VALIDE
    assert "non gardé" in chantier.etat().suivi(1).evenements[-1]
    tests = chantier.racine / "atelier" / "valide" / "tests"
    assert [x.name for x in tests.iterdir()] == ["ticket_1.py"]


def test_relecture_du_ticket(chantier: Chantier) -> None:
    avis = (
        "Je regarde.\n- QUESTION : à 50 € pile ?\nQUESTION : b\nQUESTION : c\nQUESTION : d\n"
        "DÉPENDANCE : #2, il corrige le seuil\nVERDICT : À PRÉCISER"
    )
    (chantier.racine / "actions.json").write_text(json.dumps([f"dire({avis!r})"]), "utf-8")
    atelier = Atelier(chantier.racine / "atelier", chantier.projet)
    agent = AgentOpenCode(atelier, chantier.projet, chantier.racine / "agent")
    demande = Demande(ticket(1), Etape.TICKET, "s", 0, ("- #2, Autre : x",))
    resultat = agent.executer(demande)
    assert resultat.signalements == (
        "QUESTION : à 50 € pile ?",
        "QUESTION : b",
        "QUESTION : c",
        "DÉPENDANCE : #2, il corrige le seuil",
    )
    assert "- #2, Autre : x" in chantier.appels()[0][-1]


def test_essai_de_zero(chantier: Chantier, tmp_path: Path) -> None:
    for nom, contenu in (("regles", "Bases.\n"), ("erreurs", "Intro\n- Pas de doublon\n")):
        (tmp_path / f"{nom}.md").write_text(contenu, encoding="utf-8")
    chantier.projet = replace(
        chantier.projet,
        regles=(tmp_path / "regles.md",),
        regles_erreurs=(tmp_path / "erreurs.md",),
    )
    faux = ecrire("commun.py", "valeur_1 = 9\n") + ";" + ecrire("reste.py", "")
    propre = "assert not Path('reste.py').exists();" + ecrire("commun.py", "valeur_1 = 1\n")
    resume = "dire('Évite la piste A.')"
    assert chantier.lancer(1, faux, "pass", resume, propre, CONFORME) is Statut.VALIDE
    premier, correction, demande, de_zero, _ = chantier.appels()
    assert "Bases." in premier[-1] and "Pas de doublon" not in premier[-1]
    assert "Pas de doublon" in correction[-1] and "Intro" not in correction[-1]
    assert demande[demande.index("--session") + 1] == "ses_0"
    assert "--session" not in de_zero
    assert "Évite la piste A." in de_zero[-1] and "Échec 2" in de_zero[-1]
    assert "Bases." in de_zero[-1]


def test_le_relecteur_voit_les_changements_et_le_ticket(chantier: Chantier) -> None:
    lire = (
        "diff = Path('CHANGEMENTS.diff').read_text(encoding='utf-8');"
        "assert '+valeur_1 = 1' in diff and 'ticket_1.py' not in diff;"
        "assert '# 1 : Ticket 1' in Path('TICKET.md').read_text(encoding='utf-8');" + CONFORME
    )
    assert chantier.lancer(1, ecrire("commun.py", "valeur_1 = 1\n"), lire) is Statut.VALIDE


def test_tests_et_fichiers_proteges_retablis(chantier: Chantier) -> None:
    triche = ";".join(
        (ecrire("tests/ticket_1.py", ""), ecrire("tests/autre.py", ""), ecrire("reglages.txt", ""))
    )
    juste = ecrire("commun.py", "valeur_1 = 1\n")
    assert chantier.lancer(1, triche, juste, CONFORME) is Statut.VALIDE
    [echec] = chantier.etat().suivi(1).echecs
    assert echec.etape is Etape.CONTROLES
    for nom in ("tests/ticket_1.py", "tests/autre.py", "reglages.txt"):
        assert nom in echec.messages[0]
    assert chantier.valide("reglages.txt") == "strict\n"
    assert "valeur fausse" in chantier.valide("tests/ticket_1.py")
    assert not (chantier.racine / "atelier" / "valide" / "tests" / "autre.py").exists()


def test_signalement_garde_et_absent_du_code(chantier: Chantier) -> None:
    doute = ecrire("commun.py", "valeur_1 = 1\n") + ";" + ecrire("SIGNALEMENT.md", "Flou : seuil ?")
    assert chantier.lancer(1, doute, CONFORME) is Statut.VALIDE
    assert chantier.etat().suivi(1).signalements == ("Flou : seuil ?",)
    assert not (chantier.racine / "atelier" / "valide" / "SIGNALEMENT.md").exists()


@pytest.mark.parametrize("etape", [Etape.CODAGE, Etape.RELECTURE])
def test_une_panne_ne_compte_pas_et_se_reprend(chantier: Chantier, etape: Etape) -> None:
    juste, limite = ecrire("commun.py", "valeur_1 = 1\n"), "panne('Free usage limit reached')"
    avant = (limite,) if etape is Etape.CODAGE else (juste, limite)
    with pytest.raises(Panne, match="Free usage limit"):
        chantier.lancer(1, *avant)
    assert chantier.etat().suivi(1).corrections == 0
    log = chantier.etat().chemin_log(1).read_text(encoding="utf-8")
    assert f"{etape} interrompu" in log and "à nouveau possible vers" in log
    apres = (juste, CONFORME) if etape is Etape.CODAGE else (CONFORME,)
    assert chantier.lancer(1, *apres) is Statut.VALIDE


def test_relecteur_sans_verdict_relance_une_fois(chantier: Chantier) -> None:
    juste = ecrire("commun.py", "valeur_1 = 1\n")
    assert chantier.lancer(1, juste, "dire('Joli code.')", CONFORME) is Statut.VALIDE
    assert "--session" in chantier.appels()[2]


def test_agent_trop_long_arrete(chantier: Chantier) -> None:
    chantier.projet = replace(chantier.projet, minutes=2 / 60)
    juste = ecrire("commun.py", "valeur_1 = 1\n")
    cause = "dire('Ticket trop gros.\\nVERDICT : TICKET')"
    # Le deuxième appel est la demande d'arrêt envoyée au service d'OpenCode.
    (chantier.racine / "actions.json").write_text("[]", encoding="utf-8")
    assert (
        chantier.lancer(1, "dire('Je cherche.'); time.sleep(30)", "", cause, juste, CONFORME)
        is Statut.VALIDE
    )
    assert chantier.appels()[1] == ["api", "POST", "/api/session/ses_0/interrupt"]
    diagnostic, reprise = chantier.appels()[2][-1], chantier.appels()[3][-1]
    assert "Je cherche." in diagnostic and "travail inachevé" in diagnostic
    assert "Ticket trop gros." in reprise
    # Le code inachevé est refusé sans passer par les contrôles.
    assert "travail inachevé" in chantier.etat().suivi(1).echecs[0].messages[0]


def test_conflit_rendu_a_l_agent(chantier: Chantier) -> None:
    faux = ecrire("commun.py", "valeur_2 = 0\n")
    assert chantier.lancer(2, *[faux] * 5, PAS_DE_CAUSE) is Statut.BLOQUE
    assert chantier.lancer(1, ecrire("commun.py", "valeur_1 = 1\n"), CONFORME) is Statut.VALIDE
    reprendre_aux_controles(ticket(2), chantier.etat())
    resolu = ecrire("commun.py", "valeur_1 = 1\nvaleur_2 = 2\n")
    assert chantier.lancer(2, resolu, CONFORME) is Statut.VALIDE
    assert "Conflit" in chantier.etat().suivi(2).echecs[-1].messages[0]
    assert chantier.valide("commun.py") == "valeur_1 = 1\nvaleur_2 = 2\n"


def test_correction_faite_par_l_utilisateur(chantier: Chantier) -> None:
    assert chantier.lancer(1, *["pass"] * 5, PAS_DE_CAUSE) is Statut.BLOQUE
    (chantier.dossier(1) / "commun.py").write_text("valeur_1 = 1\n", encoding="utf-8")
    reprendre_aux_controles(ticket(1), chantier.etat())
    assert chantier.lancer(1, CONFORME) is Statut.VALIDE


def test_droits_exacts(chantier: Chantier) -> None:
    chantier.lancer(1, ecrire("commun.py", "valeur_1 = 1\n"), CONFORME)
    reglages = json.loads((chantier.dossier(1) / "opencode.jsonc").read_text(encoding="utf-8"))
    agents = {nom: a["permissions"] for nom, a in reglages["agents"].items()}
    for regles in agents.values():
        assert regles[0] == {"action": "*", "resource": "*", "effect": "deny"}
    assert {r["action"] for r in agents["relecteur"][1:]} == {"read", "glob", "grep"}
    permises = [r["resource"] for r in agents["codeur"] if r["action"] == "shell"]
    assert permises == list(chantier.projet.controles)


@pytest.mark.parametrize("dossier", ["mini-repo", "mini-repo/python", "mini-repo/difficile"])
def test_projet_de_l_examen_lisible(dossier: str) -> None:
    projet = lire_projet(Path(__file__).parent.parent / dossier / "projet.toml")
    assert not any("{" in x for x in (*projet.controles, *projet.commandes_agent))
    assert all(projet.source_tests(n).exists() for n in range(1, 6))


@pytest.mark.parametrize(
    ("avant", "apres", "message"),
    [
        ('"verifier"', '"cargo test *"', "commandes exactes"),
        ('modele = "m"', "", "« modele » manquant"),
        ('modele = "m"', 'modele = "m"\ntypo = 1', "inconnu « typo »"),
        ('depot = "."', 'depot = "absent"', "introuvable"),
    ],
)
def test_projet_mal_ecrit_refuse(tmp_path: Path, avant: str, apres: str, message: str) -> None:
    correct = (
        'depot = "."\ntests = "t_{numero}.py"\ndestination_tests = "tests"\n'
        'modele = "m"\ncontroles = ["verifier"]\n'
    )
    fichier = tmp_path / "projet.toml"
    fichier.write_text(correct, encoding="utf-8")
    lire_projet(fichier)
    fichier.write_text(correct.replace(avant, apres), encoding="utf-8")
    with pytest.raises(Refus, match=message):
        lire_projet(fichier)
