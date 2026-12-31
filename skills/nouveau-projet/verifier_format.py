"""Vérifie le format et les dépendances d'un dossier de tickets, sans appeler de modèle."""

import sys
from io import TextIOWrapper
from pathlib import Path

from orchestrateur.lecture import lire_dossier
from orchestrateur.lot import verifier_dependances
from orchestrateur.modele import Refus

for flux in (sys.stdout, sys.stderr):
    if isinstance(flux, TextIOWrapper):
        flux.reconfigure(encoding="utf-8")  # accents lisibles sous Windows

if len(sys.argv) != 2:
    sys.exit("Usage : verifier_format.py <dossier des tickets>")
try:
    tickets = lire_dossier(Path(sys.argv[1]))
    verifier_dependances(tickets)
except Refus as refus:
    sys.exit(str(refus))
print(f"Format correct : {len(tickets)} ticket(s)")
