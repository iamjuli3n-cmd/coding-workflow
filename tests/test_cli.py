"""La vraie commande, dans un vrai processus."""

import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest
from conftest import texte_ticket


@pytest.fixture
def dossier(tmp_path: Path) -> Path:
    (tmp_path / "demo").mkdir()
    for numero, dependances in ((1, "Aucune"), (2, "- #1"), (3, "- #1"), (4, "- #2")):
        contenu = texte_ticket(numero, dependances)
        (tmp_path / "demo" / f"{numero}.md").write_text(contenu, encoding="utf-8")
    return tmp_path


def commande(dossier: Path, scenario: str, *options: str) -> list[str]:
    (dossier / "s.toml").write_text(scenario, encoding="utf-8")
    fixes = ["--tickets", "demo", "--scenario", "s.toml"]
    return [sys.executable, "-m", "orchestrateur", "lancer", *options, *fixes]


def lancer(dossier: Path, scenario: str, *options: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        commande(dossier, scenario, *options),
        cwd=dossier,
        capture_output=True,
        encoding="utf-8",
        timeout=30,
    )


def test_un_ticket_valide(dossier: Path) -> None:
    fini = lancer(dossier, "", "--ticket", "1")
    assert fini.returncode == 0
    assert fini.stdout.splitlines()[0] == "Ticket 1 : validé"
    assert "1 validés sur" in (dossier / ".orchestrateur" / "bilan.md").read_text(encoding="utf-8")


def test_ticket_incomplet(dossier: Path) -> None:
    fichier = dossier / "demo" / "1.md"
    fichier.write_text(texte_ticket().replace("## Exemples\n", ""), encoding="utf-8")
    fini = lancer(dossier, "", "--ticket", "1")
    assert fini.returncode == 2
    assert fini.stderr.strip() == "Ticket 1 refusé : rubrique « Exemples » manquante"
    assert not (dossier / ".orchestrateur").exists()


def test_feature_avec_un_ticket_bloque(dossier: Path) -> None:
    rate = "\n".join(f'[ticket-2.tentative-{n}]\ncontroles = "echec : flou"' for n in range(4))
    fini = lancer(dossier, rate, "--feature", "demo")
    assert fini.returncode == 1
    assert fini.stdout.splitlines()[:4] == [
        "Ticket 1 : validé",
        "Ticket 2 : bloqué",
        "Ticket 3 : validé",
        "Ticket 4 : à faire",
    ]
    assert "Tentative 0, contrôles : flou" in fini.stdout


def test_programme_tue_puis_relance(dossier: Path) -> None:
    coupe = lancer(dossier, '[ticket-1.tentative-0]\ncontroles = "coupure"', "--ticket", "1")
    assert (coupe.returncode, coupe.stdout) == (9, "")
    fini = lancer(dossier, "", "--ticket", "1")
    assert fini.returncode == 0
    assert "contrôles interrompu" in fini.stderr
    assert "codage" not in fini.stderr


def test_ctrl_c_met_en_pause(dossier: Path) -> None:
    windows = sys.platform == "win32"
    # CTRL_BREAK est le seul signal envoyable à un seul processus sous Windows ;
    # le lanceur le redirige vers le même traitement que Ctrl+C.
    lanceur = (
        "import signal, sys\n"
        "from orchestrateur.cli import main\n"
        "if sys.platform == 'win32':\n"
        "    signal.signal(signal.SIGBREAK, lambda *_: signal.raise_signal(signal.SIGINT))\n"
        "sys.exit(main(sys.argv[1:]))\n"
    )
    arguments = commande(dossier, "duree_etape = 1", "--ticket", "1")[3:]
    processus = subprocess.Popen(
        [sys.executable, "-c", lanceur, *arguments],
        cwd=dossier,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        encoding="utf-8",
        env={**os.environ, "PYTHONUNBUFFERED": "1"},
        creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if windows else 0,
    )
    try:
        assert processus.stdout is not None
        assert "codage" in processus.stdout.readline()
        time.sleep(0.2)
        processus.send_signal(signal.CTRL_BREAK_EVENT if windows else signal.SIGINT)
        sortie, _ = processus.communicate(timeout=20)
    finally:
        processus.kill()
    assert processus.returncode == 130
    assert "codage → ok" in sortie
    assert "contrôles →" not in sortie
    assert "En pause" in sortie
