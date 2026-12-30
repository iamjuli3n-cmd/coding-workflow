"""Confier un ticket bloqué à Claude Code. Seul l'utilisateur le demande, depuis l'interface."""

import shutil
import subprocess
from pathlib import Path

from orchestrateur.atelier import POUR_CLAUDE, SIGNALEMENT
from orchestrateur.deblocage import resume_pour_opus, verifier_essai_claude
from orchestrateur.etat import Etat
from orchestrateur.modele import Refus, Ticket

_DETAIL_MAX = 6000
_CONSIGNE = f"""
## Ce que tu dois faire

Finis ce ticket dans ce dossier. `TICKET.md` contient le ticket complet.

- Corrige le code, jamais le ticket, les tests d'acceptation ou les fichiers interdits.
- N'utilise pas Git : l'orchestrateur s'en charge.
- Si le ticket ou un test te paraît faux, écris-le dans `{SIGNALEMENT}`.
- Quand tu as fini, dis à l'utilisateur de taper `/exit` : l'orchestrateur relance alors les
  contrôles et la relecture.
"""


def lancer_claude(dossier: Path, ticket: Ticket, etat: Etat) -> None:
    """Ouvre Claude Code dans le dossier du ticket et attend que l'utilisateur le ferme."""
    verifier_essai_claude(ticket, etat)
    programme = shutil.which("claude")
    if programme is None:
        raise Refus("Claude Code introuvable")
    if not dossier.is_dir():
        raise Refus(f"Dossier du ticket introuvable : {dossier}")
    echecs = etat.suivi(ticket.numero).echecs
    dernier = "\n".join(echecs[-1].messages)[-_DETAIL_MAX:] if echecs else "sans détail"
    texte = (
        f"{resume_pour_opus(ticket, etat)}\n## Dernier échec en entier\n\n{dernier}\n{_CONSIGNE}"
    )
    (dossier / POUR_CLAUDE).write_text(texte, encoding="utf-8", newline="\n")
    demande = f"Lis {POUR_CLAUDE}, puis fais ce qu'il demande."
    # Une session neuve à chaque fois, avec les droits habituels : l'utilisateur garde la main.
    subprocess.run([programme, "--model", "opus", demande], cwd=dossier)
