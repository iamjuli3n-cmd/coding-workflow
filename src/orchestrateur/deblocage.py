"""Ce que l'utilisateur peut faire d'un ticket bloqué. L'historique des échecs est conservé."""

from dataclasses import replace

from orchestrateur.etat import Etat, Suivi
from orchestrateur.modele import Etape, Refus, Statut, Ticket

LIGNES_MAX = 60
ESSAIS_CLAUDE_MAX = 2
_ECHECS_MAX = 12
_LARGEUR_MAX = 300


def relancer(ticket: Ticket, etat: Etat, indice: str | None) -> None:
    """Repart du codage, dans une session neuve. `indice` à None : le ticket a été modifié."""
    suivi = _suivi_bloque(ticket, etat)
    remarques: tuple[str, ...] = ()
    if indice is not None:
        if not indice.strip():
            raise Refus("L'indice est vide")
        derniers = suivi.echecs[-1].messages if suivi.echecs else ()
        remarques = (*derniers, f"Indice de l'utilisateur : {indice.strip()}")
    _repartir(ticket, etat, suivi, Etape.CODAGE, remarques)


def reprendre_aux_controles(ticket: Ticket, etat: Etat) -> None:
    """L'utilisateur a corrigé lui-même : contrôles et relecture, sans codage."""
    _repartir(ticket, etat, _suivi_bloque(ticket, etat), Etape.CONTROLES, ())


def verifier_essai_claude(ticket: Ticket, etat: Etat) -> None:
    if _suivi_bloque(ticket, etat).essais_claude >= ESSAIS_CLAUDE_MAX:
        raise Refus(f"Claude a déjà fait ses {ESSAIS_CLAUDE_MAX} essais sur ce ticket")


def reprendre_apres_claude(ticket: Ticket, etat: Etat, signalements: tuple[str, ...] = ()) -> None:
    """Claude a travaillé dans le dossier : mêmes contrôles, même relecture."""
    verifier_essai_claude(ticket, etat)
    suivi = _suivi_bloque(ticket, etat)
    suivi.signalements += signalements
    suivi.evenements += tuple(f"Signalement de Claude\n{x}" for x in signalements)
    _repartir(ticket, etat, suivi, Etape.CONTROLES, (), suivi.essais_claude + 1)


def resume_pour_opus(ticket: Ticket, etat: Etat) -> str:
    """Au plus 60 lignes, sans log brut : Opus ne lit pas les logs des agents."""
    suivi = etat.suivi(ticket.numero)
    objectif = [x for x in ticket.rubriques["Objectif"].splitlines() if x.strip()]
    lignes = [
        f"# Ticket {ticket.numero} bloqué : {ticket.titre}",
        "",
        f"Motif : {suivi.motif_blocage or 'non bloqué'}",
        "",
        "## Objectif",
        "",
        *(_court(x) for x in objectif[:10]),
        "",
        "## Causes d'échec",
        "",
    ]
    if len(suivi.echecs) > _ECHECS_MAX:
        lignes.append(f"- ({len(suivi.echecs) - _ECHECS_MAX} échecs plus anciens non repris)")
    for echec in suivi.echecs[-_ECHECS_MAX:]:
        cause = " ; ".join(echec.messages) or "sans détail"
        lignes.append(_court(f"- Tentative {echec.tentative}, {echec.etape} : {cause}"))
    if suivi.diagnostic:
        lignes += ["", "## Diagnostic d'un autre modèle", ""]
        lignes += [_court(x) for x in suivi.diagnostic.splitlines()[:8]]
    if suivi.signalements:
        lignes += ["", "## Signalé par l'agent", ""]
        lignes += [_court(f"- {x}") for x in suivi.signalements[-5:]]
    lignes += ["", "## Dernières remarques transmises au codeur", ""]
    lignes += [_court(f"- {x}") for x in suivi.remarques[-15:]] or ["Aucune"]
    return "\n".join(lignes[:LIGNES_MAX]) + "\n"


def _suivi_bloque(ticket: Ticket, etat: Etat) -> Suivi:
    suivi = etat.suivi(ticket.numero)
    if suivi.statut is not Statut.BLOQUE:
        raise Refus(f"Ticket {ticket.numero} n'est pas bloqué")
    return suivi


def _repartir(
    ticket: Ticket,
    etat: Etat,
    suivi: Suivi,
    etape: Etape,
    remarques: tuple[str, ...],
    essais_claude: int = 0,
) -> None:
    acteur = "Claude" if essais_claude else "l'utilisateur"
    nouveau = replace(
        suivi,
        statut=Statut.A_FAIRE,
        etape=etape,
        tentative=suivi.tentative + 1,
        corrections=0,
        session_codeur=None,
        remarques=remarques,
        motif_blocage="",
        diagnostic="",
        de_zero=False,
        zero_fait=False,
        ancienne_session=None,
        test_relecteur="",
        arbitre_passe=False,
        essais_claude=essais_claude,
        evenements=(*suivi.evenements, f"Repris par {acteur}, étape {etape}"),
    )
    etat.remplacer(ticket.numero, nouveau)
    etat.noter(ticket.numero, f"débloqué par {acteur}, repart de : {etape}")


def _court(texte: str) -> str:
    ligne = " ".join(texte.split())
    return ligne if len(ligne) <= _LARGEUR_MAX else ligne[: _LARGEUR_MAX - 1] + "…"
