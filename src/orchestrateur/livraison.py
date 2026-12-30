"""Livre chaque feature terminée en une PR sur GitHub, et suit sa CI.

L'utilisateur est seul à accepter une PR. Si la CI échoue, il est prévenu et l'agent n'est pas
relancé : la cause est souvent l'installation, pas le code.
"""

import json
import re
import subprocess
import threading
import time
import unicodedata
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass, field
from pathlib import Path

from orchestrateur.atelier import GROUPE_A_PART, Atelier
from orchestrateur.etat import Etat
from orchestrateur.github import PanneGitHub, appeler_gh, nettoyer, verifier_depot
from orchestrateur.modele import Refus, Statut, Ticket

NOM = "livraisons.json"
_ATTENTE_CI = 600  # secondes
_DELAI_GIT = 120


@dataclass
class Livraison:
    commits: list[str] = field(default_factory=list)  # du code validé, déjà envoyés
    pr: str = ""
    ci: str = ""  # réussie, échouée, en cours, absente
    fusionnee: bool = False
    probleme: str = ""
    branche: str = ""  # créée par nous : elle seule peut être remplacée


class Livreur:
    def __init__(
        self,
        depot: str,
        atelier: Atelier,
        dossier: Path,
        prevenir: Callable[[str], None],
        gh: tuple[str, ...] = ("gh",),
        adresse: str | None = None,
        pause_ci: float = 10,
    ) -> None:
        verifier_depot(depot)
        self._depot = depot
        self._atelier = atelier
        self._dossier = dossier
        self._prevenir = prevenir
        self._gh_commande = gh
        self._adresse = adresse or f"https://github.com/{depot}.git"
        self._pause_ci = pause_ci
        self._clone = dossier.resolve() / "livraison"

    def livrer(self, tickets: Sequence[Ticket], etat: Etat, pause: threading.Event) -> None:
        """Une panne de GitHub n'annule rien : la livraison est retentée au prochain lot."""
        livraisons = lire_livraisons(self._dossier)
        features = dict.fromkeys(t.feature for t in tickets)
        try:
            self._actualiser(livraisons)
            for feature in features:
                les_siens = [t for t in tickets if t.feature == feature]
                if all(etat.statut(t.numero) is Statut.VALIDE for t in les_siens):
                    livraison = livraisons.setdefault(feature, Livraison())
                    self._livrer(feature, les_siens, tickets, livraisons, livraison, etat)
                    self._enregistrer(livraisons)
            self._attendre_ci(livraisons, pause)
        except (PanneGitHub, OSError, subprocess.TimeoutExpired) as erreur:
            self._prevenir(f"Livraison impossible pour l'instant : {erreur}")
        finally:
            self._enregistrer(livraisons)

    def _livrer(
        self,
        feature: str,
        les_siens: list[Ticket],
        tous: Sequence[Ticket],
        livraisons: dict[str, Livraison],
        livraison: Livraison,
        etat: Etat,
    ) -> None:
        valides = self._atelier.commits_valides()
        voulus = [
            sha
            for sha, sujet in valides
            if any(sujet.startswith(f"Ticket {t.numero} : ") for t in les_siens)
        ]
        nouveaux = [x for x in voulus if x not in livraison.commits]
        if not nouveaux:
            return
        livraison.probleme = ""
        feature_de = {t.numero: t.feature for t in tous}
        for autre in dict.fromkeys(feature_de[n] for t in les_siens for n in t.dependances):
            if autre != feature and not livraisons.get(autre, Livraison()).fusionnee:
                livraison.probleme = f"attend que la PR de « {autre} » soit acceptée"
                return

        branche = f"feature/{_simplifier(feature)}"
        principale = self._preparer_branche(branche, livraison)
        if self._existe(branche) and livraison.branche != branche:
            livraison.probleme = f"une branche « {branche} » existe déjà sur le repo"
            return
        for sha in nouveaux:
            if not self._reprendre(sha):
                livraison.probleme = f"conflit avec la branche {principale} du repo"
                return
        ajouts = self._git("diff", f"origin/{principale}...HEAD")
        if nettoyer(ajouts) != ajouts:
            livraison.probleme = (
                "ton nom ou un dossier de ton PC est dans le code, rien n'est parti"
            )
            return
        livraison.branche = branche
        # Après une coupure ou une PR acceptée, notre ancienne branche est remplacée.
        self._git("push", "-q", "--force-with-lease", "-u", "origin", branche)
        livraison.pr = self._ouvrir_pr(feature, branche, principale, les_siens, etat)
        livraison.commits += nouveaux
        livraison.ci, livraison.fusionnee = "en cours", False
        self._prevenir(f"Feature « {feature} » livrée : {livraison.pr}")
        for ticket in les_siens:
            self._atelier.ranger(ticket)

    def _preparer_branche(self, branche: str, livraison: Livraison) -> str:
        if not (self._clone / ".git").exists():
            self._clone.parent.mkdir(parents=True, exist_ok=True)
            self._executer(["git", "clone", "-q", self._adresse, str(self._clone)], self._dossier)
        self._git("fetch", "-q", "--prune", "origin")
        self._git("fetch", "-q", str(self._atelier.valide), "valide")
        principale = self._git("rev-parse", "--abbrev-ref", "origin/HEAD").strip()
        principale = principale.removeprefix("origin/")
        # Une PR encore ouverte reçoit la suite. Sinon, on repart de la branche principale.
        suite = self._existe(branche) and livraison.pr and not livraison.fusionnee
        depart = f"origin/{branche}" if suite else f"origin/{principale}"
        self._git("checkout", "-q", "--force", "-B", branche, depart)
        return principale

    def _existe(self, branche: str) -> bool:
        return bool(self._git("branch", "-r", "--list", f"origin/{branche}").strip())

    def _reprendre(self, sha: str) -> bool:
        essai = self._lancer(["git", "cherry-pick", "--allow-empty", sha], self._clone)
        if essai.returncode:
            self._lancer(["git", "cherry-pick", "--abort"], self._clone)
            return False
        # Sur GitHub, l'auteur est l'utilisateur, pas l'identité locale de l'atelier.
        self._git("commit", "-q", "--amend", "--allow-empty", "--no-edit", "--reset-author")
        return True

    def _ouvrir_pr(
        self, feature: str, branche: str, principale: str, tickets: list[Ticket], etat: Etat
    ) -> str:
        recherche = ("--head", branche, "--state", "open", "--json", "url")
        if ouvertes := json.loads(self._gh("pr", "list", *recherche)):
            return str(ouvertes[0]["url"])
        lignes = ["Tickets :", ""]
        for ticket in tickets:
            suivi = etat.suivi(ticket.numero)
            lignes.append(f"- {ticket.numero}, {ticket.titre} : {len(suivi.echecs)} échec(s)")
            lignes += [f"  - À savoir : {' '.join(x.split())[:600]}" for x in suivi.signalements]
        corps = nettoyer("\n".join(lignes)).replace("@", "@\u200b")
        options = ("--base", principale, "--head", branche, "--title", feature, "--body-file", "-")
        return self._gh("pr", "create", *options, entree=corps).strip().splitlines()[-1]

    # --- Suivi des PR ouvertes ---

    def _actualiser(self, livraisons: dict[str, Livraison]) -> None:
        for livraison in livraisons.values():
            if livraison.pr and not livraison.fusionnee:
                etat = json.loads(self._gh("pr", "view", livraison.pr, "--json", "state"))
                livraison.fusionnee = etat["state"] == "MERGED"
                livraison.ci = self._lire_ci(livraison.pr)

    def _attendre_ci(self, livraisons: dict[str, Livraison], pause: threading.Event) -> None:
        fin = time.monotonic() + _ATTENTE_CI
        while en_cours := [x for x in livraisons.values() if x.ci == "en cours"]:
            if time.monotonic() > fin or pause.wait(self._pause_ci):
                return
            for livraison in en_cours:
                livraison.ci = self._lire_ci(livraison.pr)

    def _lire_ci(self, pr: str) -> str:
        # Codes de sortie : 8 en cours, 1 en échec ou aucun contrôle. La réponse suffit.
        brut = self._gh("pr", "checks", pr, "--json", "bucket", codes=(0, 1, 8))
        if not brut.strip().startswith("["):
            return "absente"
        groupes = {x["bucket"] for x in json.loads(brut)}
        if "pending" in groupes:
            return "en cours"
        return "échouée" if groupes & {"fail", "cancel"} else "réussie"

    # --- Commandes ---

    def _enregistrer(self, livraisons: dict[str, Livraison]) -> None:
        self._dossier.mkdir(parents=True, exist_ok=True)
        contenu = {nom: asdict(x) for nom, x in livraisons.items()}
        texte = json.dumps(contenu, ensure_ascii=False, indent=2)
        (self._dossier / NOM).write_text(texte, encoding="utf-8")

    def _gh(self, *arguments: str, entree: str = "", codes: tuple[int, ...] = (0,)) -> str:
        return appeler_gh(self._gh_commande, self._depot, arguments, entree, codes)

    def _git(self, *arguments: str) -> str:
        return self._executer(["git", "-c", "core.quotepath=false", *arguments], self._clone)

    def _executer(self, commande: list[str], dossier: Path) -> str:
        fini = self._lancer(commande, dossier)
        if fini.returncode:
            raise PanneGitHub((fini.stderr or fini.stdout).strip()[-300:])
        return fini.stdout

    def _lancer(self, commande: list[str], dossier: Path) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            commande,
            cwd=dossier,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=_DELAI_GIT,
            creationflags=GROUPE_A_PART,
        )


def lire_livraisons(dossier: Path) -> dict[str, Livraison]:
    try:
        brut = json.loads((dossier / NOM).read_text(encoding="utf-8"))
        return {nom: Livraison(**x) for nom, x in brut.items()}
    except FileNotFoundError:
        return {}
    except (OSError, ValueError, TypeError, AttributeError) as erreur:
        raise Refus(f"{dossier / NOM} illisible : {erreur}") from erreur


def _simplifier(nom: str) -> str:
    sans_accents = unicodedata.normalize("NFKD", nom).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", sans_accents.lower()).strip("-") or "sans-nom"
