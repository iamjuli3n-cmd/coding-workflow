"""Vérifie le mini-repo, ou mesure la qualité des tests écrits par un modèle.

uv run python mini-repo/verifier.py                     # tests de référence
uv run python mini-repo/verifier.py --tests <dossier>   # tests d'un modèle (ticket_1.rs, ...)
"""

import argparse
import io
import shutil
import subprocess
import sys
import tempfile
import tomllib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from queue import SimpleQueue

ICI = Path(__file__).parent
MODULES = {1: "prix", 2: "ligne", 3: "remise", 4: "panier", 5: "livraison"}
PROJETS_EN_PARALLELE = 6
DELAI_MAX = 30  # secondes par commande, contre un bug qui boucle sans fin


def cargo(projet: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["cargo", *arguments],
        cwd=projet,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=DELAI_MAX,
    )


def creer_projet(racine: Path, nom: str, avec_solution: bool = True) -> Path:
    projet = racine / nom
    shutil.copytree(ICI / "squelette", projet, ignore=shutil.ignore_patterns("target"))
    if avec_solution:
        for source in (ICI / "reference").glob("*.rs"):
            shutil.copy(source, projet / "src")
    return projet


def installer_test(projet: Path, tests: Path, ticket: int) -> None:
    dossier = projet / "tests"
    shutil.rmtree(dossier, ignore_errors=True)
    dossier.mkdir()
    shutil.copy(tests / f"ticket_{ticket}.rs", dossier)


def lancer_test(projet: Path, ticket: int) -> subprocess.CompletedProcess[str]:
    return cargo(projet, "test", "--offline", "--test", f"ticket_{ticket}")


def verifier_projet(projet: Path, nom: str) -> bool:
    correct = True
    for arguments in (
        ("fmt", "--check"),
        ("clippy", "--all-targets", "--offline", "--", "-D", "warnings"),
    ):
        resultat = cargo(projet, *arguments)
        if resultat.returncode:
            correct = False
            print(f"  ✖ {nom} : cargo {arguments[0]}\n{resultat.stdout}{resultat.stderr}")
    if correct:
        print(f"  ✔ {nom} : cargo fmt et clippy")
    return correct


def essayer_bug(projet: Path, tests: Path, bug: dict[str, str | int]) -> str:
    """« attrapé », « manqué », ou « invalide » si le code faux ne compile pas."""
    ticket = int(bug["ticket"])
    source = f"{MODULES[ticket]}.rs"
    correct = (ICI / "reference" / source).read_text(encoding="utf-8")
    if correct.count(str(bug["avant"])) != 1:
        return "invalide"
    installer_test(projet, tests, ticket)
    cible = projet / "src" / source
    try:
        faux = correct.replace(str(bug["avant"]), str(bug["apres"]))
        cible.write_text(faux, encoding="utf-8", newline="\n")
        resultat = lancer_test(projet, ticket)
        if "running " not in resultat.stdout:  # rien n'a tourné : le code ne compile pas
            return "invalide"
        return "attrapé" if resultat.returncode else "manqué"
    except subprocess.TimeoutExpired:
        return "attrapé"
    finally:
        cible.write_text(correct, encoding="utf-8", newline="\n")


def main() -> int:
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    analyseur = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    analyseur.add_argument("--tests", type=Path, default=ICI / "acceptation")
    tests = analyseur.parse_args().tests.resolve()
    presents = [n for n in MODULES if (tests / f"ticket_{n}.rs").exists()]
    if not presents:
        print(f"Aucun fichier ticket_N.rs dans {tests}")
        return 2
    correct = len(presents) == len(MODULES)
    for absent in MODULES.keys() - set(presents):
        print(f"  ✖ ticket {absent} : pas de tests")

    # Sous Windows, un antivirus peut encore tenir un exécutable au moment du ménage.
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temporaire:
        racine = Path(temporaire)
        vide = creer_projet(racine, "vide", avec_solution=False)
        complet = creer_projet(racine, "complet")

        print("Projets")
        correct &= verifier_projet(vide, "squelette")
        correct &= verifier_projet(complet, "solution de référence")

        print("Tests")
        fiables = []
        for ticket in presents:
            installer_test(vide, tests, ticket)
            installer_test(complet, tests, ticket)
            echoue_sans = lancer_test(vide, ticket).returncode != 0
            avec = lancer_test(complet, ticket)
            passe_avec = avec.returncode == 0
            if passe_avec:
                fiables.append(ticket)
            correct &= echoue_sans and passe_avec
            print(
                f"  {'✔' if echoue_sans and passe_avec else '✖'} ticket {ticket} : "
                f"{'échoue' if echoue_sans else 'PASSE'} sans le code, "
                f"{'passe' if passe_avec else 'ÉCHOUE'} avec la solution"
            )
            if not passe_avec:
                print((avec.stdout + avec.stderr)[-1500:])

        # Des tests qui refusent la bonne solution « attraperaient » tout : on ne les compte pas.
        bugs = tomllib.loads((ICI / "versions_fausses.toml").read_text(encoding="utf-8"))["bug"]
        a_essayer = [b for b in bugs if b["ticket"] in fiables]
        libres: SimpleQueue[Path] = SimpleQueue()
        for numero in range(PROJETS_EN_PARALLELE):
            libres.put(creer_projet(racine, f"faux-{numero}"))

        def essayer(bug: dict[str, str | int]) -> str:
            projet = libres.get()
            try:
                return essayer_bug(projet, tests, bug)
            finally:
                libres.put(projet)

        with ThreadPoolExecutor(PROJETS_EN_PARALLELE) as fils:
            verdicts = list(fils.map(essayer, a_essayer))

    print("Versions fausses")
    for ticket in MODULES:
        total = sum(b["ticket"] == ticket for b in bugs)
        obtenus = [v for b, v in zip(a_essayer, verdicts, strict=True) if b["ticket"] == ticket]
        print(f"  ticket {ticket} : {obtenus.count('attrapé')} attrapées sur {total}")
    for bug, verdict in zip(a_essayer, verdicts, strict=True):
        if verdict != "attrapé":
            print(f"  ✖ {verdict} : ticket {bug['ticket']}, {bug['nom']}")
    attrapes = verdicts.count("attrapé")
    print(f"Total : {attrapes} attrapées sur {len(bugs)}")
    return 0 if correct and attrapes == len(bugs) else 1


if __name__ == "__main__":
    sys.exit(main())
