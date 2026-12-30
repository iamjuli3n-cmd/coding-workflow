"""Vérifie un examen Python, ou mesure la qualité des tests écrits par un modèle.

uv run python mini-repo/verifier_python.py python                      # tests de référence
uv run python mini-repo/verifier_python.py difficile                   # second examen
uv run python mini-repo/verifier_python.py python --tests <dossier>    # tests d'un modèle

Une seule commande à la fois, pour ne pas ralentir le PC : environ une minute.
"""

import argparse
import io
import os
import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

ICI = Path(__file__).parent
TICKETS = range(1, 6)
DELAI_MAX = 30  # secondes par commande, contre un bug qui boucle sans fin


def lancer(projet: Path, *arguments: str) -> tuple[int, str]:
    try:
        fini = subprocess.run(
            [sys.executable, "-m", *arguments],
            cwd=projet,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=DELAI_MAX,
            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"},
        )
    except subprocess.TimeoutExpired:
        return 1, "arrêté : trop long"
    return fini.returncode, fini.stdout + fini.stderr


def lancer_test(projet: Path, ticket: int) -> tuple[int, str]:
    return lancer(
        projet, "pytest", "-x", "-p", "no:cacheprovider", f"tests/test_ticket_{ticket}.py"
    )


def creer_projet(projet: Path, examen: Path, tests: Path, avec_solution: bool) -> Path:
    sans_cache = shutil.ignore_patterns("__pycache__")
    shutil.copytree(examen / "squelette", projet, ignore=sans_cache)
    shutil.copytree(tests, projet / "tests", ignore=sans_cache, dirs_exist_ok=True)
    if avec_solution:
        for source in (examen / "reference").glob("*.py"):
            shutil.copy(source, projet / _paquet(examen))
    return projet


def _paquet(examen: Path) -> str:
    config = (examen / "squelette" / "pyproject.toml").read_text(encoding="utf-8")
    return str(tomllib.loads(config)["project"]["name"])


def essayer_bug(paquet: Path, bug: dict[str, str | int]) -> str:
    """« attrapé », « manqué », ou « invalide » si le code faux ne s'importe pas."""
    ticket = int(bug["ticket"])
    cible = paquet / f"{bug['module']}.py"
    correct = cible.read_text(encoding="utf-8")
    if correct.count(str(bug["avant"])) != 1:
        return "invalide"
    faux = correct.replace(str(bug["avant"]), str(bug["apres"]))
    cible.write_text(faux, encoding="utf-8", newline="\n")
    try:
        code, sortie = lancer_test(paquet.parent, ticket)
    finally:
        cible.write_text(correct, encoding="utf-8", newline="\n")
    if "error during collection" in sortie or "errors during collection" in sortie:
        return "invalide"
    return "attrapé" if code else "manqué"


def main() -> int:
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    analyseur = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    analyseur.add_argument("examen", choices=("python", "difficile"))
    analyseur.add_argument("--tests", type=Path)
    options = analyseur.parse_args()
    examen = ICI / options.examen
    tests = (options.tests or examen / "acceptation").resolve()
    presents = [n for n in TICKETS if (tests / f"test_ticket_{n}.py").exists()]
    if not presents:
        print(f"Aucun fichier test_ticket_N.py dans {tests}")
        return 2
    correct = len(presents) == len(TICKETS)
    for absent in sorted(set(TICKETS) - set(presents)):
        print(f"  ✖ ticket {absent} : pas de tests")

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temporaire:
        vide = creer_projet(Path(temporaire) / "vide", examen, tests, avec_solution=False)
        complet = creer_projet(Path(temporaire) / "complet", examen, tests, avec_solution=True)

        print("Solution de référence")
        for controle in (("ruff", "format", "--check", "."), ("ruff", "check", "."), ("mypy",)):
            code, sortie = lancer(complet, *controle)
            correct &= code == 0
            print(f"  {'✖' if code else '✔'} {controle[0]}" + (f"\n{sortie}" if code else ""))

        print("Tests")
        fiables = []
        for ticket in presents:
            echoue_sans = lancer_test(vide, ticket)[0] != 0
            code, sortie = lancer_test(complet, ticket)
            if code == 0:
                fiables.append(ticket)
            correct &= echoue_sans and code == 0
            print(
                f"  {'✔' if echoue_sans and code == 0 else '✖'} ticket {ticket} : "
                f"{'échoue' if echoue_sans else 'PASSE'} sans le code, "
                f"{'ÉCHOUE' if code else 'passe'} avec la solution"
            )
            if code:
                print(sortie[-1500:])

        # Des tests qui refusent la bonne solution « attraperaient » tout : on ne les compte pas.
        bugs = tomllib.loads((examen / "versions_fausses.toml").read_text(encoding="utf-8"))["bug"]
        print("Versions fausses")
        attrapes = 0
        for bug in bugs:
            verdict = (
                essayer_bug(complet / _paquet(examen), bug)
                if bug["ticket"] in fiables
                else "non essayé"
            )
            attrapes += verdict == "attrapé"
            if verdict != "attrapé":
                print(f"  ✖ {verdict} : ticket {bug['ticket']}, {bug['nom']}")
    print(f"Total : {attrapes} attrapées sur {len(bugs)}")
    return 0 if correct and attrapes == len(bugs) else 1


if __name__ == "__main__":
    sys.exit(main())
