"""État enregistré sur disque après chaque étape, pour reprendre après un arrêt."""

import json
import os
import threading
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from orchestrateur.modele import Echec, Etape, Statut


class EtatIllisible(Exception):
    pass


@dataclass
class Suivi:
    """Où en est un ticket. `etape` est l'étape à faire, pas la dernière faite."""

    statut: Statut = Statut.A_FAIRE
    etape: Etape = Etape.CODAGE
    # Vrai entre le début et la fin d'une étape. Le retrouver vrai au démarrage
    # signifie que l'étape a été coupée.
    etape_commencee: bool = False
    tentative: int = 0
    corrections: int = 0
    session_codeur: str | None = None
    sessions_ouvertes: int = 0
    remarques: tuple[str, ...] = ()
    echecs: list[Echec] = field(default_factory=list)
    motif_blocage: str = ""
    signalements: tuple[str, ...] = ()
    de_zero: bool = False  # le prochain codage repart du code validé
    zero_fait: bool = False
    ancienne_session: str | None = None
    test_relecteur: str = ""  # a échoué au moins une fois, et n'a pas encore réussi
    arbitre_passe: bool = False
    essais_claude: int = 0
    secondes: float = 0
    tests_gardes: tuple[str, ...] = ()  # du relecteur, ils ont révélé un bug corrigé depuis
    diagnostic: str = ""
    ticket_relu: str = ""  # empreinte du ticket à sa dernière relecture
    questions: tuple[str, ...] = ()  # posées par cette relecture
    evenements: tuple[str, ...] = ()  # ce qui mérite d'être lu, dans l'ordre


class Etat:
    def __init__(self, dossier: Path, ecouteur: Callable[[int, str], None] | None = None) -> None:
        self.dossier = dossier
        self.ecouteur = ecouteur
        self.apres_enregistrement: Callable[[], None] | None = None
        self._chemin = dossier / "etat.json"
        self._verrou = threading.RLock()
        self._suivis: dict[int, Suivi] = self._charger()

    def suivi(self, numero: int) -> Suivi:
        with self._verrou:
            return self._suivis.setdefault(numero, Suivi())

    def remplacer(self, numero: int, suivi: Suivi) -> None:
        with self._verrou:
            self._suivis[numero] = suivi
            self.enregistrer()

    def statut(self, numero: int) -> Statut:
        return self.suivi(numero).statut

    def enregistrer(self) -> None:
        with self._verrou:
            tickets = {str(n): asdict(s) for n, s in sorted(self._suivis.items())}
            texte = json.dumps({"tickets": tickets}, ensure_ascii=False, indent=2)
            self.dossier.mkdir(parents=True, exist_ok=True)
            provisoire = self._chemin.with_suffix(".tmp")
            with provisoire.open("w", encoding="utf-8") as fichier:
                fichier.write(texte)
                fichier.flush()
                os.fsync(fichier.fileno())
            _insister(lambda: os.replace(provisoire, self._chemin))
        if self.apres_enregistrement is not None:
            self.apres_enregistrement()

    def noter(self, numero: int, message: str) -> None:
        """Ajoute une ligne au log du ticket et prévient l'écouteur."""
        chemin = self.chemin_log(numero)
        chemin.parent.mkdir(parents=True, exist_ok=True)
        message = message.replace("\n", "\n" + " " * len("AAAA-MM-JJ HH:MM:SS "))
        with chemin.open("a", encoding="utf-8") as fichier:
            fichier.write(f"{datetime.now():%Y-%m-%d %H:%M:%S} {message}\n")
        if self.ecouteur is not None:
            self.ecouteur(numero, message)

    def chemin_log(self, numero: int) -> Path:
        return self.dossier / "logs" / f"ticket-{numero}.log"

    def _charger(self) -> dict[int, Suivi]:
        try:
            texte = _insister(lambda: self._chemin.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {}
        except (OSError, UnicodeDecodeError) as erreur:
            raise self._illisible(erreur) from erreur
        try:
            return {int(n): _lire_suivi(s) for n, s in json.loads(texte)["tickets"].items()}
        except (ValueError, KeyError, TypeError, AttributeError) as erreur:
            raise self._illisible(erreur) from erreur

    def _illisible(self, erreur: Exception) -> EtatIllisible:
        return EtatIllisible(
            f"État illisible : {self._chemin} ({erreur}). "
            "Rien n'a été effacé : répare ou déplace ce fichier avant de relancer."
        )


def _lire_suivi(brut: dict[str, Any]) -> Suivi:
    echecs = [
        Echec(e["tentative"], Etape(e["etape"]), tuple(e["messages"])) for e in brut["echecs"]
    ]
    return Suivi(
        **{
            **brut,
            "statut": Statut(brut["statut"]),
            "etape": Etape(brut["etape"]),
            "remarques": tuple(brut["remarques"]),
            "signalements": tuple(brut.get("signalements", ())),
            "evenements": tuple(brut.get("evenements", ())),
            "tests_gardes": tuple(brut.get("tests_gardes", ())),
            "questions": tuple(brut.get("questions", ())),
            "echecs": echecs,
        }
    )


def _insister[T](action: Callable[[], T]) -> T:
    """Sous Windows, un antivirus ou un remplacement en cours verrouille un court instant."""
    for _ in range(20):
        try:
            return action()
        except PermissionError:
            time.sleep(0.05)
    return action()
