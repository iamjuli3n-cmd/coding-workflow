"""Fait coder un ticket de l'examen par un agent OpenCode dans un conteneur jetable.

uv run python essais/essayer.py --ticket 1

L'agent ne voit que le squelette, son ticket et les tests de ce ticket. Les contrôles
finaux tournent dans un second conteneur, sans Internet : son avis ne compte pas.
"""

import argparse
import io
import json
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
EXAMEN = RACINE / "mini-repo"
IMAGE = "coding-workflow-opencode"
MODELE = "opencode/deepseek-v4.1-flash-free"
# Facultatif : certificat d'un antivirus qui inspecte les connexions (Norton, par exemple).
CERTIFICAT = RACINE / ".essais" / "certificat.pem"
CONSIGNE = "Réalise le ticket décrit dans TICKET.md. Termine quand la commande verifier passe."


def preparer(dossier: Path, ticket: int) -> None:
    travail = dossier / "travail"
    shutil.copytree(EXAMEN / "squelette", travail, ignore=shutil.ignore_patterns("target"))
    (travail / "tests").mkdir()
    shutil.copy(EXAMEN / "acceptation" / f"ticket_{ticket}.rs", travail / "tests")
    source = next((EXAMEN / "tickets").glob(f"{ticket:02}-*.md"))
    shutil.copy(source, travail / "TICKET.md")
    (dossier / "sortie").mkdir()


def commande(dossier: Path, nom: str, *arguments: str, internet: bool) -> list[str]:
    travail = dossier / "travail"
    montages = [f"{travail}:/travail", f"{dossier / 'sortie'}:/sortie"]
    montages += [f"{travail / x}:/travail/{x}:ro" for x in ("tests", "TICKET.md", "Cargo.toml")]
    options = [] if internet else ["--network", "none"]
    if internet and CERTIFICAT.exists():
        montages.append(f"{CERTIFICAT}:/etc/certificat.pem:ro")
        options += ["-e", "NODE_EXTRA_CA_CERTS=/etc/certificat.pem"]
    return [
        "docker", "run", "--rm", "--name", nom,
        "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
        "--memory", "1500m", "--cpus", "2", "--pids-limit", "256",
        *options,
        *(x for m in montages for x in ("-v", m)),
        IMAGE, *arguments,
    ]  # fmt: skip


def main() -> int:
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    analyseur = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    analyseur.add_argument("--ticket", type=int, choices=(1, 2, 3, 5), default=1)
    analyseur.add_argument("--modele", default=MODELE)
    analyseur.add_argument("--minutes", type=float, default=30)
    choix = analyseur.parse_args()

    nom = f"{datetime.now():%Y%m%d-%H%M%S}-ticket-{choix.ticket}"
    dossier = RACINE / ".essais" / nom
    preparer(dossier, choix.ticket)
    print(f"Ticket {choix.ticket} confié à {choix.modele}")

    agent = commande(
        dossier, f"agent-{nom}", "opencode", "run", "--standalone", "--auto",
        "--format", "json", "--model", choix.modele, CONSIGNE,
        internet=True,
    )  # fmt: skip
    debut = time.monotonic()
    with (
        (dossier / "actions.jsonl").open("wb") as actions,
        (dossier / "erreurs.txt").open("wb") as erreurs,
    ):
        try:
            code = subprocess.run(
                agent, stdin=subprocess.DEVNULL, stdout=actions, stderr=erreurs,
                timeout=choix.minutes * 60,
            ).returncode  # fmt: skip
        except subprocess.TimeoutExpired:
            subprocess.run(["docker", "kill", f"agent-{nom}"], capture_output=True)
            code = None
    duree = time.monotonic() - debut
    lignes = (dossier / "actions.jsonl").read_text(encoding="utf-8").splitlines()
    pannes = [e["error"] for e in map(json.loads, lignes) if e["type"] == "error"]

    controles = subprocess.run(
        commande(dossier, f"controles-{nom}", "verifier", internet=False),
        capture_output=True, encoding="utf-8", errors="replace", timeout=400,
    )  # fmt: skip
    signalements = dossier / "sortie" / "signalements.txt"
    bilan = {
        "ticket": choix.ticket,
        "modele": choix.modele,
        "agent": "délai dépassé" if code is None else f"code {code}",
        "secondes": round(duree),
        "pannes": pannes,
        "reussi": controles.returncode == 0,
        "controles": controles.stdout + controles.stderr,
        "signalements": signalements.read_text(encoding="utf-8") if signalements.exists() else "",
    }
    texte = json.dumps(bilan, ensure_ascii=False, indent=2)
    (dossier / "bilan.json").write_text(texte, encoding="utf-8")
    print(f"Agent : {bilan['agent']}, {bilan['secondes']} s")
    if pannes:
        print(f"ESSAI NON VALABLE, panne hors du modèle : {pannes[-1].get('message')}")
    print(f"Contrôles : {'réussis' if bilan['reussi'] else 'ratés'}\n{bilan['controles']}")
    print(f"Signalements : {bilan['signalements'] or 'aucun'}")
    print(f"Détails : {dossier}")
    if pannes:
        return 2
    return 0 if bilan["reussi"] else 1


if __name__ == "__main__":
    sys.exit(main())
