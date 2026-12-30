"""Interface Textual. Elle affiche l'état et transmet les demandes : aucune règle ici."""

import threading
from collections.abc import Callable
from contextlib import suppress
from pathlib import Path

from rich.text import Text
from textual.app import App, ComposeResult, SuspendNotSupported
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.css.query import NoMatches
from textual.screen import ModalScreen
from textual.widgets import DataTable, Footer, Input, Markdown, RichLog, Static, TextArea

from orchestrateur.atelier import Atelier
from orchestrateur.bilan import bilan, ecrire_bilan
from orchestrateur.boucle import CORRECTIONS_MAX, executer_lot, rapport_blocage
from orchestrateur.claude import lancer_claude
from orchestrateur.deblocage import (
    relancer,
    reprendre_apres_claude,
    reprendre_aux_controles,
    resume_pour_opus,
    verifier_essai_claude,
)
from orchestrateur.etat import Etat
from orchestrateur.lecture import analyser_ticket, lire_fichiers
from orchestrateur.livraison import Livreur
from orchestrateur.lot import (
    Choix,
    dependances_manquantes,
    prochain_ticket,
    verifier_choix,
    verifier_dependances,
)
from orchestrateur.modele import Agent, Controles, Etape, Refus, Statut, Ticket
from orchestrateur.relecture_tickets import (
    questions_ouvertes,
    relire_tickets,
    tickets_a_relire,
)

_COLONNES = ("N°", "Ticket", "Statut", "Dépend", "Corr.")
_LIGNES_LOG = 500
_ACTIONS_BLOQUE = """
[i] relancer avec un indice
[m] modifier le ticket
[c] j'ai corrigé moi-même
[o] préparer un résumé pour Opus
[g] ouvrir Claude sur ce ticket (consomme ton quota)"""


class Saisie(ModalScreen[str | None]):
    """Une question, une ligne de réponse."""

    BINDINGS = [Binding("escape", "dismiss(None)", "Annuler")]

    def __init__(self, question: str, entier: bool = False) -> None:
        super().__init__()
        self._question = question
        self._entier = entier

    def compose(self) -> ComposeResult:
        with Vertical(id="boite"):
            yield Static(f"{self._question}  (Entrée : valider, Échap : annuler)", markup=False)
            yield Input(type="integer" if self._entier else "text")

    def on_input_submitted(self, evenement: Input.Submitted) -> None:
        self.dismiss(evenement.value)


class Editeur(ModalScreen[bool]):
    """Modifie le ticket. Reste ouvert tant que `enregistrer` renvoie une erreur."""

    BINDINGS = [
        Binding("ctrl+s", "enregistrer", "Enregistrer et relancer", priority=True),
        Binding("escape", "dismiss(False)", "Annuler", priority=True),
    ]

    def __init__(self, texte: str, enregistrer: Callable[[str], str | None]) -> None:
        super().__init__()
        self._texte = texte
        self._enregistrer = enregistrer

    def compose(self) -> ComposeResult:
        yield TextArea(self._texte)
        yield Static("Ctrl+S : enregistrer et relancer    Échap : annuler", id="aide")

    def action_enregistrer(self) -> None:
        erreur = self._enregistrer(self.query_one(TextArea).text)
        if erreur is None:
            self.dismiss(True)
        else:
            self.query_one("#aide", Static).update(Text(f"Non enregistré. {erreur}", "red"))


class Lecture(ModalScreen[None]):
    """Un texte à lire, sur tout l'écran."""

    BINDINGS = [Binding("escape,b,q", "dismiss(None)", "Fermer")]

    def __init__(self, contenu: str) -> None:
        super().__init__()
        self._contenu = contenu

    def compose(self) -> ComposeResult:
        with VerticalScroll():
            yield Markdown(self._contenu)
        yield Static("Échap : fermer", id="aide")


class Interface(App[None]):
    TITLE = "Orchestrateur"
    ENABLE_COMMAND_PALETTE = False
    CSS = """
    #haut { height: 1; background: $primary-background; padding: 0 1; }
    #corps { height: 1fr; }
    #gauche { width: 58%; }
    #droite { width: 42%; }
    #table, #infos, #detail, #log { border: round $primary; }
    #table { height: auto; max-height: 60%; }
    #infos { height: 1fr; padding: 0 1; }
    #detail { height: auto; padding: 0 1; }
    #log { height: 1fr; padding: 0 1; }
    Saisie { align: center middle; }
    #boite { width: 70; max-width: 95%; height: auto; border: round $accent; padding: 1; }
    Editeur TextArea { height: 1fr; }
    Lecture VerticalScroll { height: 1fr; background: $surface; }
    #aide { height: auto; padding: 0 1; }
    """
    BINDINGS = [
        Binding("l", "lancer_ticket", "Ce ticket"),
        Binding("n", "lancer_nombre", "N tickets"),
        Binding("f", "lancer_feature", "Feature"),
        Binding("t", "lancer_tout", "Tout"),
        Binding("r", "reprendre", "Reprendre"),
        Binding("p", "pause", "Pause"),
        Binding("b", "bilan", "Bilan"),
        Binding("v", "verifier", "Vérifier les tickets"),
        Binding("q", "quit", "Quitter"),
        # Affichées dans le panneau du ticket bloqué, pas dans la barre du bas.
        Binding("i", "indice", "Indice", show=False),
        Binding("m", "modifier", "Modifier", show=False),
        Binding("c", "corrige", "Corrigé", show=False),
        Binding("o", "resume", "Résumé", show=False),
        Binding("g", "claude", "Claude", show=False),
    ]

    def __init__(
        self,
        dossier_tickets: Path,
        agent: Agent,
        controles: Controles,
        etat: Etat,
        atelier: Atelier | None = None,
        messages: list[str] | None = None,
        livreur: Livreur | None = None,
    ) -> None:
        super().__init__()
        self._dossier = dossier_tickets
        self._agent = agent
        self._controles = controles
        self._etat = etat
        self._atelier = atelier
        self._livreur = livreur
        self._messages = messages if messages is not None else []  # venus d'autres fils
        self._pause = threading.Event()
        self._en_marche = False
        self._quitter_ensuite = False
        self._erreur: str | None = None
        self._log_affiche: tuple[int, int] | None = None
        self._charger_tickets()

    # --- Affichage ---

    def compose(self) -> ComposeResult:
        yield Static(id="haut")
        with Horizontal(id="corps"):
            with Vertical(id="gauche"):
                yield DataTable(id="table", cursor_type="row")
                with VerticalScroll(id="infos"):
                    yield Static(id="texte-infos")
            with Vertical(id="droite"):
                yield Static(id="detail")
                yield RichLog(id="log", wrap=True, min_width=20)
        yield Footer()

    def on_mount(self) -> None:
        table = self.query_one(DataTable)
        for colonne in _COLONNES:
            table.add_column(colonne, key=colonne)
        self._remplir_table()
        table.focus()
        if (interrompu := self._interrompu()) is not None:
            self.notify(f"Ticket {interrompu.numero} interrompu : touche r pour le reprendre")
        self.set_interval(0.2, self._rafraichir)

    def on_data_table_row_highlighted(self) -> None:
        self._rafraichir()

    def check_action(self, action: str, parameters: tuple[object, ...]) -> bool | None:
        if action == "modifier":
            with suppress(NoMatches):
                statut = self._etat.statut(self._selection().numero)
                return statut in (Statut.BLOQUE, Statut.A_FAIRE)
            return False
        if action in ("indice", "corrige", "resume", "claude"):
            with suppress(NoMatches):  # fermeture en cours
                return self._etat.statut(self._selection().numero) is Statut.BLOQUE
            return False
        return True

    def _charger_tickets(self) -> None:
        lus = lire_fichiers(self._dossier)
        tickets = [ticket for ticket, _ in lus]
        verifier_dependances(tickets)
        self._tickets = tickets
        self._chemins = {ticket.numero: chemin for ticket, chemin in lus}

    def _remplir_table(self) -> None:
        table = self.screen_stack[0].query_one(DataTable)
        ligne = table.cursor_row
        table.clear()
        for ticket in self._tickets:
            table.add_row(*self._cellules(ticket), key=str(ticket.numero))
        table.move_cursor(row=min(ligne, len(self._tickets) - 1))
        self._rafraichir()

    def _selection(self) -> Ticket:
        ligne = self.screen_stack[0].query_one(DataTable).cursor_row
        return self._tickets[min(max(ligne, 0), len(self._tickets) - 1)]

    def _interrompu(self) -> Ticket | None:
        en_cours = (t for t in self._tickets if self._etat.statut(t.numero) is Statut.EN_COURS)
        return next(en_cours, None)

    def _cellules(self, ticket: Ticket) -> tuple[str | Text, ...]:
        suivi = self._etat.suivi(ticket.numero)
        manquantes = dependances_manquantes(ticket, self._etat)
        if suivi.statut is Statut.VALIDE:
            statut = Text("✔ validé", "green")
            if suivi.signalements:
                statut.append(" ! signalé", "yellow")
        elif suivi.statut is Statut.BLOQUE:
            statut = Text("✖ bloqué", "red")
        elif suivi.statut is Statut.A_VERIFIER:
            statut = Text("? à vérifier", "magenta")
        elif suivi.statut is Statut.EN_COURS:
            statut = Text(f"▶ {suivi.etape}" if self._en_marche else "‖ interrompu", "yellow")
        elif manquantes:
            statut = Text("· attend " + _liste(manquantes), "dim")
        else:
            statut = Text("○ débloqué", "cyan")
        return (
            str(ticket.numero),
            Text(ticket.titre),
            statut,
            _liste(ticket.dependances) or "-",
            f"{suivi.corrections}/{CORRECTIONS_MAX}",
        )

    def _rafraichir(self) -> None:
        if self._erreur is not None:
            self.notify(self._erreur, severity="error", timeout=15, markup=False)
            self._erreur = None
        while self._messages:
            self.notify(self._messages.pop(0), severity="warning", timeout=10, markup=False)
        if self._quitter_ensuite and not self._en_marche:
            self.exit()
            return
        if not self.screen_stack:
            return  # fermeture en cours : plus d'écran
        # À la fermeture, un dernier passage peut arriver après la disparition des éléments.
        with suppress(NoMatches):
            self._afficher()

    def _afficher(self) -> None:
        # Les fenêtres de saisie se posent par-dessus : l'écran principal est toujours le premier.
        ecran = self.screen_stack[0]
        table = ecran.query_one(DataTable)
        if table.row_count != len(self._tickets):
            return  # tableau en cours de remplissage
        for ticket in self._tickets:
            for colonne, valeur in zip(_COLONNES, self._cellules(ticket), strict=True):
                if table.get_cell(str(ticket.numero), colonne) != valeur:
                    table.update_cell(str(ticket.numero), colonne, valeur, update_width=True)

        ticket = self._selection()
        ecran.query_one("#haut", Static).update(self._texte_haut())
        ecran.query_one("#detail", Static).update(self._texte_detail(ticket))
        ecran.query_one("#texte-infos", Static).update(self._texte_infos(ticket))
        self._afficher_log(ecran.query_one(RichLog), ticket)

    def _texte_haut(self) -> Text:
        valides = sum(self._etat.statut(t.numero) is Statut.VALIDE for t in self._tickets)
        texte = Text(f"{valides} validés sur {len(self._tickets)}    ")
        if self._en_marche and self._pause.is_set():
            return texte.append("‖ pause demandée : fin de l'étape en cours", "yellow")
        if self._en_marche:
            return texte.append("▶ en marche", "green")
        if self._pause.is_set():
            return texte.append("‖ en pause", "yellow")
        return texte.append("à l'arrêt", "dim")

    def _texte_detail(self, ticket: Ticket) -> Text:
        suivi = self._etat.suivi(ticket.numero)
        texte = Text()
        texte.append(f"{ticket.numero} : {ticket.titre}\n", "bold")
        etapes = [
            x
            for x in Etape
            if x in (Etape.CODAGE, Etape.CONTROLES, Etape.RELECTURE)
            or x is suivi.etape
            or (x is Etape.ARBITRAGE and suivi.arbitre_passe)
        ]
        for rang, etape in enumerate(etapes):
            if suivi.statut is Statut.VALIDE or rang < etapes.index(suivi.etape):
                style = "green"
            elif etape is suivi.etape and suivi.statut is Statut.BLOQUE:
                style = "bold red"
            elif etape is suivi.etape and suivi.statut is Statut.EN_COURS:
                style = "bold yellow"
            else:
                style = "dim"
            texte.append(" ─ " if rang else "", "dim").append(str(etape), style)
        texte.append(f"\nCorrections : {suivi.corrections} sur {CORRECTIONS_MAX}")
        return texte.append(f"    Feature : {ticket.feature}")

    def _texte_infos(self, ticket: Ticket) -> Text:
        if self._etat.statut(ticket.numero) is Statut.BLOQUE:
            texte = Text()
            texte.append(rapport_blocage(ticket, self._etat) + "\n", "red")
            return texte.append(_ACTIONS_BLOQUE)
        texte = Text()
        if ticket == self._interrompu() and not self._en_marche:
            texte.append(
                "Interrompu : la raison est dans le log. Touche r pour reprendre.\n\n", "yellow"
            )
        if questions := questions_ouvertes(ticket, self._etat):
            texte.append("À préciser avant de coder\n", "bold yellow")
            texte.append("\n".join(questions) + "\n")
            texte.append("[m] modifier le ticket\n\n")
        for signalement in self._etat.suivi(ticket.numero).signalements:
            texte.append("Signalé par l'agent\n", "bold yellow")
            texte.append(f"{signalement}\n\n")
        texte.append("Objectif\n", "bold")
        return texte.append(ticket.rubriques["Objectif"])

    def _afficher_log(self, journal: RichLog, ticket: Ticket) -> None:
        chemin = self._etat.chemin_log(ticket.numero)
        taille = chemin.stat().st_size if chemin.exists() else 0
        if self._log_affiche == (ticket.numero, taille):
            return
        self._log_affiche = (ticket.numero, taille)
        journal.clear()
        if taille:
            lignes = chemin.read_text(encoding="utf-8", errors="replace").splitlines()
            # L'heure suffit à l'écran, la date reste dans le fichier.
            sans_date = (x[len("AAAA-MM-JJ ") :] for x in lignes[-_LIGNES_LOG:])
            journal.write(Text("\n".join(sans_date)))

    # --- Lancer, mettre en pause, quitter ---

    def _lancer(self, choix: Choix) -> None:
        if self._en_marche:
            self._refuser("Un lot est déjà en marche")
            return
        try:
            self._charger_tickets()  # un ticket a pu être modifié dans un autre éditeur
            self._remplir_table()
            verifier_choix(self._tickets, self._etat, choix)
        except Refus as refus:
            self._refuser(str(refus))
            return
        if prochain_ticket(self._tickets, self._etat, choix, frozenset()) is None:
            self._refuser("Rien à lancer")
            return
        self._pause.clear()
        self._en_marche = True
        self.run_worker(lambda: self._travailler(choix), thread=True)

    def _travailler(self, choix: Choix) -> None:
        """Hors du fil de l'interface, qui reste réactive pendant une étape."""
        try:
            executer_lot(
                self._tickets, choix, self._agent, self._controles, self._etat, self._pause
            )
            if self._livreur is not None and not self._pause.is_set():
                self._livreur.livrer(self._tickets, self._etat, self._pause)
        except Exception as erreur:  # affichée ; l'étape interrompue sera reprise
            self._erreur = f"Arrêt inattendu : {type(erreur).__name__} : {erreur}"
        finally:
            with suppress(OSError):
                ecrire_bilan(self._tickets, self._etat)
                self._etat.enregistrer()  # réveille la copie sur GitHub
            self._messages.append("Lot arrêté : touche b pour le bilan")
            self._en_marche = False

    def action_verifier(self) -> None:
        if self._en_marche:
            self._refuser("Un lot est déjà en marche")
            return
        try:
            self._charger_tickets()
            self._remplir_table()
        except Refus as refus:
            self._refuser(str(refus))
            return
        if not tickets_a_relire(self._tickets, self._etat):
            self._refuser("Tous les tickets à faire ont déjà été vérifiés")
            return
        self._pause.clear()
        self._en_marche = True
        self.run_worker(self._verifier, thread=True)

    def _verifier(self) -> None:
        try:
            relire_tickets(self._tickets, self._agent, self._etat, self._pause)
            nombre = sum(len(questions_ouvertes(t, self._etat)) for t in self._tickets)
            self._messages.append(
                f"Tickets vérifiés : {nombre} question(s), touche b pour les lire"
            )
        except Exception as erreur:
            self._erreur = f"Vérification arrêtée : {erreur}"
        finally:
            self._en_marche = False

    def _refuser(self, message: str) -> None:
        self.notify(message, severity="warning", markup=False)

    def action_lancer_ticket(self) -> None:
        self._lancer(Choix(ticket=self._selection().numero))

    def action_lancer_feature(self) -> None:
        self._lancer(Choix(feature=self._selection().feature))

    def action_lancer_tout(self) -> None:
        self._lancer(Choix())

    def action_lancer_nombre(self) -> None:
        def suite(reponse: str | None) -> None:
            if reponse is None:
                return
            try:
                self._lancer(Choix(nombre=int(reponse)))
            except (ValueError, Refus):
                self._refuser("Donner un nombre entier, au moins 1")

        self.push_screen(Saisie("Combien de tickets ?", entier=True), suite)

    def action_reprendre(self) -> None:
        interrompu = self._interrompu()
        if interrompu is None:
            self._refuser("Aucun ticket interrompu")
        else:
            self._lancer(Choix(ticket=interrompu.numero))

    def action_pause(self) -> None:
        if self._en_marche:
            self._pause.set()
        else:
            self._refuser("Rien n'est en marche")

    async def action_quit(self) -> None:
        if not self._en_marche:
            self.exit()
            return
        self._pause.set()
        self._quitter_ensuite = True
        self.notify("Fermeture à la fin de l'étape en cours")

    # --- Ticket bloqué ---

    def _peut_debloquer(self) -> bool:
        if self._en_marche:
            self._refuser("Un lot est en marche : attendre la fin ou mettre en pause")
        return not self._en_marche

    def _debloquer(self, ticket: Ticket, action: Callable[[], None]) -> None:
        try:
            action()
        except Refus as refus:
            self._refuser(str(refus))
            return
        self._lancer(Choix(ticket=ticket.numero))

    def action_indice(self) -> None:
        ticket = self._selection()

        def suite(indice: str | None) -> None:
            if indice is not None:
                self._debloquer(ticket, lambda: relancer(ticket, self._etat, indice))

        if self._peut_debloquer():
            self.push_screen(Saisie("Indice pour le codeur ?"), suite)

    def action_corrige(self) -> None:
        ticket = self._selection()
        if self._peut_debloquer():
            self._debloquer(ticket, lambda: reprendre_aux_controles(ticket, self._etat))

    def action_modifier(self) -> None:
        if not self._peut_debloquer():
            return
        ticket = self._selection()
        chemin = self._chemins[ticket.numero]

        def enregistrer(texte: str) -> str | None:
            try:
                modifie = analyser_ticket(texte, chemin.name)
                if modifie.numero != ticket.numero:
                    return "Le numéro du ticket ne doit pas changer"
                autres = [t for t in self._tickets if t.numero != ticket.numero]
                verifier_dependances([*autres, modifie])
                chemin.write_text(texte, encoding="utf-8", newline="\n")
            except (Refus, OSError) as erreur:
                return str(erreur)
            return None

        def suite(enregistre: bool | None) -> None:
            if not enregistre:
                return
            if self._etat.statut(ticket.numero) is Statut.BLOQUE:
                self._debloquer(ticket, lambda: relancer(ticket, self._etat, None))
            else:
                self._charger_tickets()
                self._remplir_table()

        try:
            texte = chemin.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError) as erreur:
            self._refuser(f"{chemin.name} illisible : {erreur}")
            return
        self.push_screen(Editeur(texte, enregistrer), suite)

    def action_resume(self) -> None:
        ticket = self._selection()
        chemin = self._etat.dossier / "resumes" / f"ticket-{ticket.numero}.md"
        chemin.parent.mkdir(parents=True, exist_ok=True)
        chemin.write_text(resume_pour_opus(ticket, self._etat), encoding="utf-8", newline="\n")
        self.notify(f"Résumé enregistré : {chemin.resolve()}", timeout=15, markup=False)

    def action_bilan(self) -> None:
        if not isinstance(self.screen, Lecture):
            self.push_screen(Lecture(bilan(self._tickets, self._etat)))

    def action_claude(self) -> None:
        if not self._peut_debloquer():
            return
        ticket = self._selection()
        if self._atelier is None:
            self._refuser("Claude demande un vrai projet, pas un scénario")
            return
        try:
            verifier_essai_claude(ticket, self._etat)
            with self.suspend():  # rend le terminal à Claude Code, puis revient ici
                lancer_claude(self._atelier.dossier(ticket), ticket, self._etat)
            signales = self._atelier.prendre_signalements(ticket)
        except SuspendNotSupported:
            self._refuser("Ce terminal ne permet pas d'ouvrir Claude depuis l'interface")
        except (Refus, OSError) as erreur:
            self._refuser(str(erreur))
        else:
            self._debloquer(ticket, lambda: reprendre_apres_claude(ticket, self._etat, signales))


def _liste(numeros: tuple[int, ...] | list[int]) -> str:
    return " ".join(f"#{n}" for n in numeros)
