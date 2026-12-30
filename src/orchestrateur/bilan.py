"""Le bilan d'un lot : ce que l'utilisateur doit décider d'abord, le reste ensuite."""

import re
from collections import Counter
from collections.abc import Sequence
from pathlib import Path

from orchestrateur.etat import Etat
from orchestrateur.lot import dependances_manquantes, tickets_en_attente
from orchestrateur.modele import Etape, Statut, Ticket

NOM = "bilan.md"
_LARGEUR_MAX = 200
# Codes de ruff et de mypy, et exceptions de pytest : « E501 », « [arg-type] », « KeyError ».
_ERREUR = re.compile(r"^([A-Z]{1,4}\d{3,4})\b|(\[[a-z]+(?:-[a-z]+)+\])$|^E\s+(\w+Error)\b", re.M)


def ecrire_bilan(tickets: Sequence[Ticket], etat: Etat) -> Path:
    chemin = etat.dossier / NOM
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(bilan(tickets, etat), encoding="utf-8", newline="\n")
    return chemin


def bilan(tickets: Sequence[Ticket], etat: Etat) -> str:
    par_statut: dict[Statut, list[Ticket]] = {s: [] for s in Statut}
    for ticket in tickets:
        par_statut[etat.statut(ticket.numero)].append(ticket)
    valides, bloques = par_statut[Statut.VALIDE], par_statut[Statut.BLOQUE]
    secondes = sum(etat.suivi(t.numero).secondes for t in tickets)

    lignes = [
        "# Bilan",
        "",
        f"{len(valides)} validés sur {len(tickets)}, {len(bloques)} bloqués. "
        f"Temps de travail : {duree(secondes)}.",
    ]
    lignes += _section("À décider", [_bloque(t, tickets, etat) for t in bloques])
    doutes = [
        f"- **Ticket {t.numero}** : {_court(x)}"
        for t in tickets
        for x in etat.suivi(t.numero).signalements
    ]
    lignes += _section("À savoir", doutes)
    lignes += _section("Validés", [_valide(t, etat) for t in valides])
    en_suspens = [Statut.EN_COURS, Statut.A_VERIFIER, Statut.A_FAIRE]
    restants = [_restant(t, etat) for statut in en_suspens for t in par_statut[statut]]
    lignes += _section("Pas finis", restants)
    repetees = [
        f"- `{erreur}`, {fois} fois. Une règle à ajouter ?"
        for erreur, fois in erreurs_repetees(tickets, etat)
    ]
    lignes += _section("Erreurs revenues plusieurs fois", repetees)
    return "\n".join(lignes) + "\n"


def erreurs_repetees(tickets: Sequence[Ticket], etat: Etat) -> list[tuple[str, int]]:
    """Les erreurs vues dans au moins deux contrôles ratés, les plus fréquentes d'abord."""
    vues: Counter[str] = Counter()
    for ticket in tickets:
        for echec in etat.suivi(ticket.numero).echecs:
            if echec.etape is Etape.CONTROLES:
                trouvees = _ERREUR.findall("\n".join(echec.messages))
                vues.update({"".join(groupes) for groupes in trouvees} - {"AssertionError"})
    return [(erreur, fois) for erreur, fois in vues.most_common() if fois >= 2]


def duree(secondes: float) -> str:
    minutes, reste = divmod(round(secondes), 60)
    heures, minutes = divmod(minutes, 60)
    if heures:
        return f"{heures} h {minutes:02}"
    return f"{minutes} min {reste:02}" if minutes else f"{reste} s"


def _section(titre: str, lignes: list[str]) -> list[str]:
    return ["", f"## {titre}", "", *lignes] if lignes else []


def _bloque(ticket: Ticket, tickets: Sequence[Ticket], etat: Etat) -> str:
    suivi = etat.suivi(ticket.numero)
    attente = tickets_en_attente(ticket, tickets, etat)
    suite = f" Tickets qui attendent : {len(attente)}." if attente else ""
    cause = " ; ".join(suivi.echecs[-1].messages) if suivi.echecs else "sans détail"
    return (
        f"- **Ticket {ticket.numero}, {ticket.titre}** : {suivi.motif_blocage}.{suite} "
        f"Dernière cause : {_court(cause)}"
    )


def _valide(ticket: Ticket, etat: Etat) -> str:
    suivi = etat.suivi(ticket.numero)
    essais = "du premier coup" if not suivi.echecs else f"après {len(suivi.echecs)} échec(s)"
    return f"- Ticket {ticket.numero}, {ticket.titre} : {essais}, {duree(suivi.secondes)}"


def _restant(ticket: Ticket, etat: Etat) -> str:
    manquantes = dependances_manquantes(ticket, etat)
    attente = f", attend {', '.join(f'le ticket {n}' for n in manquantes)}" if manquantes else ""
    return f"- Ticket {ticket.numero}, {ticket.titre} : {etat.statut(ticket.numero)}{attente}"


def _court(texte: str) -> str:
    ligne = " ".join(texte.split())
    return ligne if len(ligne) <= _LARGEUR_MAX else ligne[: _LARGEUR_MAX - 1] + "…"
