import json
import sys
from pathlib import Path

import pytest
from conftest import texte_ticket, ticket

from orchestrateur.cli import main
from orchestrateur.mesure import Releve, _durees, _fisher, lire_mesure, tableau
from orchestrateur.modele import Etape, Refus

# Un agent qui réussit toujours, sauf si le projet demande le modèle « nul ».
AGENT = """
import json, sys
from pathlib import Path
if Path(__file__).with_name("panne").exists(): sys.exit("limite")
def dire(genre, **x): print(json.dumps({"type": genre, "sessionID": "s", **x}))
dire("tool_use", part={"state": {"status": "error"}})
if "relecteur" in sys.argv: dire("text", part={"text": "VERDICT : CONFORME"})
elif "nul" not in sys.argv: Path("code.py").write_text("x = 1\\n")
"""


@pytest.fixture
def examen(tmp_path: Path) -> Path:
    for nom in ("depot", "tests", "tickets"):
        (tmp_path / nom).mkdir()
    (tmp_path / "depot" / "code.py").write_text("x = 0\n", encoding="utf-8")
    (tmp_path / "tests" / "t_1.py").write_text("assert True\n", encoding="utf-8")
    (tmp_path / "tickets" / "1.md").write_text(texte_ticket(1), encoding="utf-8")
    (tmp_path / "agent.py").write_text(AGENT, encoding="utf-8")
    (tmp_path / "verifier.py").write_text(
        "import sys; sys.exit(open('code.py').read() != 'x = 1\\n')\n", encoding="utf-8"
    )
    python = Path(sys.executable).as_posix()
    for nom in ("bon", "nul"):
        (tmp_path / f"{nom}.toml").write_text(
            f'depot = "depot"\ntests = "tests/t_{{numero}}.py"\ndestination_tests = "tests"\n'
            f'modele = "{nom}"\ncontroles = ["{python} {(tmp_path / "verifier.py").as_posix()}"]\n'
            f'opencode = ["{python}", "{(tmp_path / "agent.py").as_posix()}"]\n',
            encoding="utf-8",
        )
    (tmp_path / "mesure.toml").write_text(
        'tickets = "tickets"\npassages = 1\n'
        '[configuration.avant]\nprojet = "nul.toml"\nversion = "3a03594"\n'
        '[configuration.apres]\nprojet = "bon.toml"\n',
        encoding="utf-8",
    )
    return tmp_path


def test_deux_versions_comparees(examen: Path, capsys: pytest.CaptureFixture[str]) -> None:
    commande = ["mesurer", str(examen / "mesure.toml"), "--etat", str(examen / "etat")]
    (examen / "panne").touch()
    assert main(commande) == 130  # la limite gratuite n'est pas un résultat
    assert "Aucun passage terminé" in capsys.readouterr().out
    (examen / "panne").unlink()

    assert main(commande) == 0
    lu = capsys.readouterr().out
    assert "| | avant | apres |" in lu
    assert "| **Tickets réussis** | **0 sur 1** | **1 sur 1** |" in lu
    assert "| Échecs, contrôles | 4 | 0 |" in lu
    assert "hasard" in lu
    versions = [
        json.loads((examen / "etat" / x / "configuration.json").read_text(encoding="utf-8"))
        for x in ("avant", "apres")
    ]
    assert versions[0]["version"].startswith("3a03594") and versions[0] != versions[1]

    assert main(commande) == 0  # rien n'est relancé
    assert "passage" not in capsys.readouterr().err
    projet = examen / "bon.toml"
    projet.write_text(projet.read_text(encoding="utf-8") + "minutes = 5\n", encoding="utf-8")
    assert main(commande) == 2  # on ne mélange pas deux réglages
    assert "ont changé" in capsys.readouterr().err


def test_durees_lues_dans_le_journal() -> None:
    log = (
        "2026-12-30 10:00:00 codage (tentative 0)\n"
        "2026-12-30 10:00:30 codage interrompu : limite\n"
        "2026-12-30 12:00:00 codage (tentative 0)\n"
        "2026-12-30 12:01:05 codage → ok\n"
        "2026-12-30 12:01:05 contrôles (tentative 0)\n"
        "2026-12-30 12:01:09 contrôles → échec : codage → x\n"
    )
    assert _durees(log) == [("codage", 65), ("contrôles", 4)]


def test_un_petit_ecart_ne_prouve_rien() -> None:
    assert _fisher(3, 4, 1, 4) == pytest.approx(34 / 70)

    def releve(reussis: int) -> Releve:
        x = Releve(passages=25, lances=25, durees=[{"codage": 60}])
        x.reussis[1] = reussis
        x.echecs[Etape.CONTROLES] = 25 - reussis
        return x

    assert "peut venir du hasard" in tableau([ticket(1)], {"a": releve(19), "b": releve(20)})
    assert "nettement plus" in tableau([ticket(1)], {"a": releve(10), "b": releve(20)})
    assert "autant" in tableau([ticket(1)], {"a": releve(20), "b": releve(20)})


@pytest.mark.parametrize("dossier", ["python", "difficile"])
def test_mesures_de_l_examen_lisibles(dossier: str) -> None:
    mesure = lire_mesure(Path(__file__).parent.parent / "mini-repo" / dossier / "mesure.toml")
    assert [x.nom for x in mesure.configurations] == ["avant", "apres"]


def test_mesure_mal_ecrite(tmp_path: Path) -> None:
    (tmp_path / "m.toml").write_text("passages = 1", encoding="utf-8")
    with pytest.raises(Refus, match="illisible"):
        lire_mesure(tmp_path / "m.toml")
