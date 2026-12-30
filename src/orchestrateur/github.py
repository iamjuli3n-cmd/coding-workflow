"""Copie du suivi sur GitHub : une issue par ticket, et une pour le bilan.

GitHub affiche, il ne commande pas : rien de ce qui y est écrit n'est lu comme une consigne.
Une panne d'Internet n'arrête jamais le lot, la copie rattrape son retard ensuite.
"""

import json
import re
import subprocess
import sys
import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any

from orchestrateur import bilan
from orchestrateur.atelier import GROUPE_A_PART
from orchestrateur.etat import Etat
from orchestrateur.lecture import ecrire_ticket, lire_dossier
from orchestrateur.modele import Refus, Statut, Ticket

ETIQUETTE = "orchestrateur"
_COULEURS = {
    Statut.A_FAIRE: "cfd3d7",
    Statut.EN_COURS: "fbca04",
    Statut.A_VERIFIER: "d876e3",
    Statut.VALIDE: "0e8a16",
    Statut.BLOQUE: "b60205",
}
_COMMENTAIRE_MAX = 6000
_DELAI = 30  # secondes par commande


class PanneGitHub(Exception):
    pass


class Miroir:
    """Recopie l'état dans un fil à part, sans jamais ralentir la boucle."""

    def __init__(
        self,
        depot: str,
        dossier_tickets: Path,
        etat: Etat,
        prevenir: Callable[[str], None],
        commande: tuple[str, ...] = ("gh",),
    ) -> None:
        verifier_depot(depot)
        self._depot = depot
        self._tickets = dossier_tickets
        self._etat = etat
        self._prevenir = prevenir
        self._commande = commande
        self._memoire = etat.dossier / "github.json"
        self._a_faire = threading.Event()
        self._fini = threading.Event()
        self._en_panne = False
        self._issues: dict[str, dict[str, Any]] | None = None
        self._fil = threading.Thread(target=self._boucler, daemon=True)

    def demarrer(self) -> None:
        self._etat.apres_enregistrement = self._a_faire.set
        self._a_faire.set()
        self._fil.start()

    def fermer(self, delai: float = 120) -> None:
        """Laisse partir les dernières modifications."""
        self._etat.apres_enregistrement = None
        self._fini.set()
        self._a_faire.set()
        self._fil.join(delai)

    def _boucler(self) -> None:
        while True:
            self._a_faire.wait()
            self._a_faire.clear()
            dernier = self._fini.is_set()
            try:
                self.synchroniser()
                self._en_panne = False
            except (PanneGitHub, Refus, OSError, ValueError) as erreur:
                if not self._en_panne:  # une seule fois, pas à chaque étape
                    self._prevenir(f"GitHub non mis à jour, le lot continue : {erreur}")
                self._en_panne = True
            if dernier:
                return

    def synchroniser(self) -> None:
        tickets = lire_dossier(self._tickets)
        if self._issues is None:
            self._creer_etiquettes()
            self._issues = self._lire_issues()
        envoyes = self._lire_memoire()
        for ticket in tickets:
            if _cle(ticket) not in self._issues:
                corps = self._corps(ticket)
                self._issues[_cle(ticket)] = self._creer(_titre(ticket), corps, _cle(ticket))
        for ticket in tickets:
            self._mettre_a_jour(ticket, envoyes)
        self._copier_bilan(tickets[0].feature)

    def _mettre_a_jour(self, ticket: Ticket, envoyes: dict[str, int]) -> None:
        assert self._issues is not None
        issue = self._issues[_cle(ticket)]
        suivi = self._etat.suivi(ticket.numero)
        statut = suivi.statut
        self._modifier(issue, _titre(ticket), self._corps(ticket), _cle(ticket))

        voulue = f"état : {statut}"
        en_trop = [x for x in issue["etiquettes"] if x.startswith("état : ") and x != voulue]
        if en_trop or voulue not in issue["etiquettes"]:
            retraits = [y for x in en_trop for y in ("--remove-label", x)]
            self._gh("issue", "edit", issue["numero"], "--add-label", voulue, *retraits)
            issue["etiquettes"] = [ETIQUETTE, voulue]

        nouveaux = suivi.evenements[envoyes.get(issue["numero"], 0) :]
        if nouveaux:
            texte = "\n\n".join(_bloc(x) for x in nouveaux)
            self._gh("issue", "comment", issue["numero"], "--body-file", "-", entree=texte)
            envoyes[issue["numero"]] = envoyes.get(issue["numero"], 0) + len(nouveaux)
            self._memoire.write_text(json.dumps(envoyes, indent=2), encoding="utf-8")

        fermer = statut is Statut.VALIDE
        if fermer is issue["ouverte"]:
            self._gh("issue", "close" if fermer else "reopen", issue["numero"])
            issue["ouverte"] = not fermer

    def _copier_bilan(self, feature: str) -> None:
        assert self._issues is not None
        chemin = self._etat.dossier / bilan.NOM
        if not chemin.exists():
            return
        cle, titre = f"bilan/{feature}", f"Bilan : {feature}"
        texte = nettoyer(chemin.read_text(encoding="utf-8")).replace("@", "@\u200b")
        if cle in self._issues:
            self._modifier(self._issues[cle], titre, texte, cle)
        else:
            self._issues[cle] = self._creer(titre, texte, cle)

    # --- Issues ---

    def _corps(self, ticket: Ticket) -> str:
        """Le texte du fichier. Seuls les renvois changent : « #2 » viserait une autre issue."""
        assert self._issues is not None
        connues = self._issues

        def renvoi(trouve: re.Match[str]) -> str:
            issue = connues.get(f"{ticket.feature}/{trouve[1]}")
            return f"- #{issue['numero']}" if issue else f"- ticket {trouve[1]}"

        dependances = re.sub(r"^- #(\d+)", renvoi, ticket.rubriques["Dépendances"], flags=re.M)
        rubriques = {**ticket.rubriques, "Dépendances": dependances}
        copie = Ticket(ticket.numero, ticket.titre, ticket.feature, ticket.dependances, rubriques)
        return ecrire_ticket(copie)

    def _creer(self, titre: str, corps: str, cle: str) -> dict[str, Any]:
        options = ("--title", titre, "--label", ETIQUETTE, "--body-file", "-")
        adresse = self._gh("issue", "create", *options, entree=_marquer(corps, cle))
        numero = adresse.strip().rsplit("/", 1)[-1]
        if not numero.isdigit():
            raise PanneGitHub(f"réponse inattendue : {adresse.strip()}")
        return _issue(numero, titre, _marquer(corps, cle), [ETIQUETTE], True)

    def _modifier(self, issue: dict[str, Any], titre: str, corps: str, cle: str) -> None:
        voulu = _marquer(corps, cle)
        # GitHub rend les fins de ligne à sa façon : on compare sans elles.
        if issue["titre"] == titre and issue["corps"].split() == voulu.split():
            return
        options = ("--title", titre, "--body-file", "-")
        self._gh("issue", "edit", issue["numero"], *options, entree=voulu)
        issue["titre"], issue["corps"] = titre, voulu

    def _creer_etiquettes(self) -> None:
        connues = self._gh("label", "list", "--limit", "200", "--json", "name")
        noms = {x["name"] for x in json.loads(connues)}
        voulues = {ETIQUETTE: "1d76db"} | {f"état : {s}": c for s, c in _COULEURS.items()}
        for nom, couleur in voulues.items():
            if nom not in noms:
                self._gh("label", "create", nom, "--color", couleur)

    def _lire_issues(self) -> dict[str, dict[str, Any]]:
        champs = "number,title,body,state,labels"
        options = ("--label", ETIQUETTE, "--state", "all", "--limit", "1000", "--json", champs)
        issues = {}
        for x in json.loads(self._gh("issue", "list", *options)):
            if marque := re.search(r"<!-- orchestrateur (.+?) -->", x["body"]):
                etiquettes = [y["name"] for y in x["labels"]]
                ouverte = x["state"] == "OPEN"
                issues[marque[1]] = _issue(
                    str(x["number"]), x["title"], x["body"], etiquettes, ouverte
                )
        return issues

    def _lire_memoire(self) -> dict[str, int]:
        """Nombre d'événements déjà commentés, par issue."""
        try:
            return json.loads(self._memoire.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {}

    def _gh(self, *arguments: str, entree: str = "") -> str:
        return appeler_gh(self._commande, self._depot, arguments, entree)


def verifier_depot(depot: str) -> None:
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", depot):
        raise Refus(f"Repo GitHub attendu sous la forme nom/repo, trouvé « {depot} »")


def appeler_gh(
    commande: tuple[str, ...],
    depot: str,
    arguments: tuple[str, ...],
    entree: str = "",
    codes: tuple[int, ...] = (0,),
) -> str:
    try:
        fini = subprocess.run(
            [*commande, *arguments, "-R", depot],
            input=entree,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=_DELAI,
            creationflags=GROUPE_A_PART,
        )
    except (OSError, subprocess.TimeoutExpired) as erreur:
        raise PanneGitHub(str(erreur)) from erreur
    if fini.returncode not in codes:
        raise PanneGitHub((fini.stderr or fini.stdout).strip()[-300:])
    return fini.stdout


def nettoyer(texte: str) -> str:
    """Le repo peut être public : retire les dossiers et le nom de l'utilisateur."""
    maison = Path.home()
    for forme in {str(maison), maison.as_posix(), str(maison).replace("\\", "\\\\")}:
        texte = re.sub(re.escape(forme), "~", texte, flags=re.IGNORECASE)
    environnement = Path(sys.prefix)
    for forme in {str(environnement), environnement.as_posix()}:
        texte = texte.replace(forme, "(python)")
    return re.sub(rf"\b{re.escape(maison.name)}\b", "~", texte, flags=re.IGNORECASE)


def _bloc(evenement: str) -> str:
    """Titre puis texte brut : dans un bloc de code, « @nom » ne prévient personne."""
    titre, _, detail = nettoyer(evenement).partition("\n")
    if len(detail) > _COMMENTAIRE_MAX:
        detail = "(début coupé)\n" + detail[-_COMMENTAIRE_MAX:]
    cloture = "~" * (max((len(x) for x in re.findall(r"~{3,}", detail)), default=3) + 1)
    return f"**{titre}**" + (f"\n\n{cloture}\n{detail}\n{cloture}" if detail else "")


def _cle(ticket: Ticket) -> str:
    return f"{ticket.feature}/{ticket.numero}"


def _titre(ticket: Ticket) -> str:
    return f"{ticket.numero} : {ticket.titre}"


def _marquer(corps: str, cle: str) -> str:
    return f"{corps.rstrip()}\n\n<!-- orchestrateur {cle} -->\n"


def _issue(
    numero: str, titre: str, corps: str, etiquettes: list[str], ouverte: bool
) -> dict[str, Any]:
    return {
        "numero": numero,
        "titre": titre,
        "corps": corps,
        "etiquettes": etiquettes,
        "ouverte": ouverte,
    }
