"""Remplace OpenCode dans les tests : même ligne de commande, mêmes événements.

Chaque appel exécute la prochaine entrée de `actions.py` (une liste de textes Python),
dans le dossier du ticket. `dire(...)` envoie un texte, `panne(...)` simule une limite.
"""

import json
import sys
import time
from pathlib import Path
from typing import NoReturn

ICI = Path(sys.argv[1])
arguments = sys.argv[2:]


def evenement(genre: str, **contenu: object) -> None:
    print(json.dumps({"type": genre, "sessionID": session, **contenu}), flush=True)


def dire(texte: str) -> None:
    evenement("text", part={"text": texte})


def panne(message: str) -> NoReturn:
    evenement("error", error={"message": message, "retryAfterMs": 60_000})
    sys.exit(1)


appels = ICI / "appels.jsonl"
rang = len(appels.read_text(encoding="utf-8").splitlines()) if appels.exists() else 0
with appels.open("a", encoding="utf-8") as fichier:
    fichier.write(json.dumps(arguments) + "\n")
if arguments[0] == "run":
    reprise = "--session" in arguments
    session = arguments[arguments.index("--session") + 1] if reprise else f"ses_{rang}"
    evenement("step_start")
    actions = json.loads((ICI / "actions.json").read_text(encoding="utf-8"))
    exec(actions[rang], {"dire": dire, "panne": panne, "Path": Path, "time": time})
