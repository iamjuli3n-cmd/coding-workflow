"""Repère dans les journaux un agent qui tourne en rond. Observation seule : rien n'est coupé.

Seuils repris d'OpenHands. Les journaux suffisent, donc les anciens essais sont lisibles aussi.
"""

import json
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

MEMES_ACTIONS = 4
MEMES_ERREURS = 3
ALTERNANCES = 6


@dataclass(frozen=True)
class Observation:
    boucle: str = ""  # la première répétition trouvée
    silence: float = 0  # le plus long temps sans rien produire, en secondes


def observer_dossier(agent: Path) -> dict[str, Observation]:
    """Une observation par journal, « ticket-1-0-codeur » par exemple."""
    return {
        x.stem: observer(x.read_text(encoding="utf-8", errors="replace").splitlines())
        for x in sorted(agent.glob("*.jsonl"))
    }


def observer(lignes: Iterable[str]) -> Observation:
    actions: list[tuple[str, str, bool]] = []  # demande, résultat, erreur
    boucle, silence, precedent, session = "", 0.0, 0.0, None
    for evenement in _lire(lignes):
        moment = float(evenement.get("timestamp", 0)) / 1000
        if evenement.get("sessionID") != session:
            session, precedent, actions = evenement.get("sessionID"), 0.0, []
        if precedent:
            silence = max(silence, moment - precedent)
        # Après une panne, le temps passé jusqu'à la reprise ne vient pas de l'agent.
        precedent = 0.0 if evenement.get("type") == "error" else moment
        if evenement.get("type") == "tool_use":
            actions.append(_action(evenement.get("part", {})))
            boucle = boucle or _repetition(actions)
    return Observation(boucle, silence)


def _repetition(actions: list[tuple[str, str, bool]]) -> str:
    derniere = actions[-1]
    if derniere[2] and _suite(actions, 1) >= MEMES_ERREURS:
        return f"même erreur {MEMES_ERREURS} fois : {derniere[0]}"
    if _suite(actions, 1) >= MEMES_ACTIONS:
        return f"même action {MEMES_ACTIONS} fois : {derniere[0]}"
    if _suite(actions, 2) >= 2 * ALTERNANCES:
        return f"deux actions en alternance {ALTERNANCES} fois : {derniere[0]}"
    return ""


def _suite(actions: list[tuple[str, str, bool]], pas: int) -> int:
    """Longueur de la fin de liste où chaque action est identique à celle d'il y a `pas`."""
    longueur = min(pas, len(actions))
    while longueur < len(actions) and actions[-longueur - 1] == actions[-longueur - 1 + pas]:
        longueur += 1
    return longueur


def _action(partie: dict[str, Any]) -> tuple[str, str, bool]:
    etat = partie.get("state", {})
    entree = json.dumps(etat.get("input", {}), ensure_ascii=False, sort_keys=True)
    demande = " ".join(f"{partie.get('tool')} {entree}".split())
    resultat = {k: etat.get(k) for k in ("status", "error", "output", "content")}
    return demande[:200], json.dumps(resultat, sort_keys=True), etat.get("status") == "error"


def _lire(lignes: Iterable[str]) -> Iterator[dict[str, Any]]:
    for ligne in lignes:
        try:
            evenement = json.loads(ligne)
        except ValueError:
            continue
        if isinstance(evenement, dict):
            yield evenement
