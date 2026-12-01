"""Sequenzleiter-Editor: Cursor, Zwischenablage und Aktionen → Operationen (GUI ohne Fachentscheidung).

Jede Nutzeraktion wird hier zu genau einer Operation (`sequence_ladder_ops`) und
geht über `EditSequenceLadderUseCase` – dem einzigen Schreibweg, der pro Aktion
einen Undo-Eintrag erzeugt (§37). Der Controller kennt kein Tk: Baustein-Namen
werden **im Board** eingegeben (`BlockTextInput`, umgesetzt vom Panel über den
Inline-Editor des CardBoards – kein Popup), Hinweise und Rückfragen laufen über das
`LadderDialogs`-Protocol (Adapter `TkLadderDialogs`), die Anzeige über den
`render`-Callback des Fensters. Cursor-Werte sind Board-Cursor (Kartenschlüssel
eines `BlockRef` oder Board-Zelle, siehe `sequence_ladder_board_mapping`).

Netz-Bausteine sind umbenennbar: ihr Text ist der Alias, die Kompetenz-ID bleibt.
Die Eingabe folgt `sequence_ladder_alias` (leer = Original der Seite, schon
vorhandenes Original → Vorschlag „(Kopie)“ im Feld, bw-gui `TextRejection`). Die
Zwischenablage (`LadderClipboard`) gehört dem Host und überlebt den
Sequenzwechsel; sie trägt einen `CopiedBlock` (Baustein, Formulierung, Alias-Zustand).
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol, Union

from bw_gui.dialogs import ChoiceDialogService, ChoiceOption
from bw_gui.widgets.card_board import BoardCell, BoardSlot, Cursor, TextRejection, TextValidator

from kursplaner.adapters.gui.dialog_services import messagebox
from kursplaner.adapters.gui.sequence_ladder_assign_flow import ChoiceItem
from kursplaner.adapters.gui.sequence_ladder_board_mapping import (
    block_ref,
    board_cell,
    board_slot,
    card_key,
    cell_slot,
    drop_move,
    initial_cursor,
    rung_index,
    view_hints,
)
from kursplaner.core.domain.competence_wording import CompetenceWording
from kursplaner.core.domain.course_kc_context import CourseKcContext
from kursplaner.core.domain.day_column import DayColumn
from kursplaner.core.domain.kompetenzgraph_snapshot import KompetenzGraphSnapshot
from kursplaner.core.domain.sequence_ladder import (
    SIDE_RULES,
    BlockRef,
    LadderBlock,
    LadderSide,
    LadderSlot,
    SequenceLadder,
    block_text_error,
    locked_message,
)
from kursplaner.core.domain.sequence_ladder_alias import AliasProblem, CopiedBlock, alias_problem, resolve_alias
from kursplaner.core.domain.sequence_ladder_homes import locked_reason
from kursplaner.core.domain.sequence_ladder_ops import (
    AddBlock,
    LadderOperation,
    RemoveBlock,
    RenameBlock,
    SetIdeas,
    StepBlock,
)
from kursplaner.core.domain.topic_sequence_runs import TopicSequence
from kursplaner.core.usecases.edit_sequence_ladder_usecase import EditSequenceLadderResult, EditSequenceLadderUseCase
from kursplaner.core.usecases.load_sequence_ladder_usecase import LoadSequenceLadderUseCase, SequenceLadderView

LadderContext = tuple[TopicSequence, Sequence[DayColumn]]
"""(Sequenz, alle Tagesspalten) – ``None``, wenn die Sequenz im Kurs fehlt."""


TextTarget = Union[str, BoardSlot]
"""Ort einer Namenseingabe: Kartenschlüssel (umbenennen) oder Board-Slot (neuer Baustein)."""


class BlockTextInput(Protocol):
    """Namenseingabe direkt im Board (Tk-frei testbar; umgesetzt von `SequenceLadderPanel`)."""

    def request(
        self, target: TextTarget, *, initial: str, validate: TextValidator, done: Callable[[str], None]
    ) -> None:
        """Öffnet die Eingabe an *target*; *done* erhält den angenommenen Text, nie bei Abbruch.

        *validate* liefert eine Fehlermeldung (die Eingabe bleibt offen und zeigt sie), eine
        `TextRejection` (zusätzlich wird ihr Vorschlag ins Feld gesetzt) oder ``None``.
        """
        ...


@dataclass
class LadderClipboard:
    """Zwischenablage der Leiter-Ansicht: ein kopierter Baustein (`CopiedBlock`).

    Eine Instanz gehört dem `SequenceLadderHost` und wird jedem Controller
    mitgegeben, damit Strg+C in einer Leiter und Strg+V in einer anderen
    zusammenpassen (der Controller wird beim Sequenzwechsel neu gebaut). Was
    beim Einfügen auf einer anderen Seite erscheint, entscheidet allein
    `CopiedBlock` (Domain, `sequence_ladder_alias`).

    Attributes:
        copied: Kopierter Baustein samt Formulierung und Alias-Zustand oder ``None``.
    """

    copied: CopiedBlock | None = None


def _editor_feedback(problem: AliasProblem | None) -> str | TextRejection | None:
    """Alias-Prüfergebnis (Domain) → Rückmeldung des Inline-Editors (bw-gui)."""
    if problem is None:
        return None
    return TextRejection(problem.message, problem.suggestion) if problem.suggestion else problem.message


class LadderDialogs(Protocol):
    """Dialoge, die der Editor braucht (Tk-frei testbar)."""

    def show_error(self, title: str, message: str) -> None:
        """Zeigt einen Fehler."""
        ...

    def show_info(self, title: str, message: str) -> None:
        """Zeigt einen Hinweis."""
        ...

    def choose(self, title: str, prompt: str, options: Sequence[ChoiceItem]) -> str | None:
        """Eine von *options* wählen (ausgegraute nicht wählbar); ``None`` bei Abbruch."""
        ...

    def confirm(self, title: str, message: str) -> bool:
        """Ja/Nein-Rückfrage."""
        ...


class TkLadderDialogs:
    """`LadderDialogs` über die bw-gui-Dialogdienste."""

    def __init__(self, parent: Any) -> None:
        """Bindet die Dialoge an ihr Elternfenster."""
        self._parent = parent

    def show_error(self, title: str, message: str) -> None:
        """Fehlermeldung."""
        messagebox.showerror(title, message, parent=self._parent)

    def show_info(self, title: str, message: str) -> None:
        """Hinweis."""
        messagebox.showinfo(title, message, parent=self._parent)

    def choose(self, title: str, prompt: str, options: Sequence[ChoiceItem]) -> str | None:
        """Auswahl als Knopf-Dialog (bw-gui `askchoice`, ein Knopf je Option; ausgegraut/hervorgehoben)."""
        choices = [
            ChoiceOption(item.key, item.label, item.description, enabled=item.enabled, emphasized=item.emphasized)
            for item in options
        ]
        return ChoiceDialogService().askchoice(title, prompt, choices, parent=self._parent)

    def confirm(self, title: str, message: str) -> bool:
        """Ja/Nein-Rückfrage (bw-gui `askyesno`)."""
        return bool(messagebox.askyesno(title, message, parent=self._parent))


class SequenceLadderController:
    """Zustand und Aktionen eines geöffneten Leiter-Editors."""

    def __init__(
        self,
        *,
        sequence_path: Path,
        load: LoadSequenceLadderUseCase,
        edit: EditSequenceLadderUseCase,
        context: Callable[[], LadderContext | None],
        dialogs: LadderDialogs,
        text_input: BlockTextInput,
        render: Callable[[SequenceLadderView, Cursor, str | None], None],
        after_write: Callable[[tuple[Path, ...]], None],
        assign: Callable[[int, LadderContext], EditSequenceLadderResult | None] | None = None,
        clipboard: LadderClipboard | None = None,
    ) -> None:
        """Verdrahtet den Editor; `reload()` lädt die erste Ansicht.

        Args:
            sequence_path: Sequenzdatei (Identität der Sequenz).
            load: Lade-Use-Case.
            edit: Einziger Schreibweg.
            context: Liefert Oberthema, Läufe und Tagesspalten des geöffneten Kurses.
            dialogs: Dialog-Adapter (Hinweise, Fehler, Rückfragen).
            text_input: Namenseingabe im Board (anlegen, einfügen, umbenennen).
            render: ``(view, cursor, banner)`` – Anzeige aktualisieren.
            after_write: Nach jedem Schreibvorgang mit den geschriebenen Dateien:
                Hauptfenster **gezielt** aktualisieren (nur Zeilen dieser Einheiten,
                `plan_partial_refresh`); lädt es dabei die Leiter neu, entfällt das
                eigene Neuladen.
            assign: Zuordnen-Ablauf für Ablage-Sprossen (`AssignRungFlow`); ``None`` = nicht verfügbar.
            clipboard: Geteilte Zwischenablage des Hosts; ``None`` = eigene (nur diese Leiter).
        """
        self.sequence_path = sequence_path
        self._load, self._edit, self._context = load, edit, context
        self._dialogs, self._render, self._after_write = dialogs, render, after_write
        self._text_input, self._assign = text_input, assign
        self._sequence = TopicSequence(sequence_path.stem, ())  # zuletzt gesehene Sequenz
        self._missing = False
        self._reload_count = 0
        self.view: SequenceLadderView | None = None
        self.cursor: Cursor = None
        self.clipboard = clipboard if clipboard is not None else LadderClipboard()

    # -- Laden und Anzeige -----------------------------------------------------

    @property
    def ladder(self) -> SequenceLadder:
        """Aktuelle Leiter (leer, solange nichts geladen oder lesbar ist)."""
        return self.view.ladder if self.view is not None and self.view.ladder is not None else SequenceLadder()

    @property
    def read_only(self) -> bool:
        """Schreibgeschützt bei Formatfehler oder wenn die Sequenz im Kurs nicht mehr vorkommt."""
        return self.view is None or self.view.ladder is None or self._missing

    def reload(self, cursor: Cursor | None = None) -> None:
        """Liest Einheiten, Ablage und Termine neu und zeigt sie an; *cursor* ersetzt den bisherigen."""
        self._reload_count += 1
        context = self._context()
        self._missing = context is None
        if context is not None:
            self._sequence = context[0]
        # Fehlt die Sequenz im Kurs, bleibt ihr Name sichtbar (leere Sequenz, schreibgeschützt).
        sequence, days = context if context is not None else (TopicSequence(self._sequence.oberthema, ()), [])
        self.view = self._load.execute(sequence_path=self.sequence_path, sequence=sequence, day_columns=days)
        if cursor is not None:
            self.cursor = cursor
        elif self.cursor is None:
            self.cursor = initial_cursor(self.ladder)
        self._show()

    def _show(self) -> None:
        """Zeigt die geladene Ansicht mit dem aktuellen Cursor (ohne neu zu lesen)."""
        if self.view is not None:
            self._render(self.view, self.cursor, self._banner())

    def _banner(self) -> str | None:
        if self.view is not None and self.view.error:
            return self.view.error
        if self._missing:
            return "Diese Sequenz kommt im geöffneten Kurs nicht (mehr) vor – die Leiter ist schreibgeschützt."
        hints = view_hints(self.view) if self.view is not None else ()
        return "\n".join(hints) or None

    def set_cursor(self, cursor: Cursor) -> None:
        """Übernimmt den Cursor nach einem Klick im Board."""
        self.cursor = cursor

    # -- Aktionen --------------------------------------------------------------

    def _writable_context(self) -> LadderContext | None:
        """Aktueller Kontext, wenn geschrieben werden darf; sonst Hinweis und ``None``."""
        context = self._context()
        if self.read_only or context is None:
            self._dialogs.show_info("Sequenzleiter", self._banner() or "Die Leiter ist schreibgeschützt.")
            return None
        return context

    def _run(self, op: LadderOperation, cursor_after: Cursor = None) -> EditSequenceLadderResult | None:
        context = self._writable_context()
        if context is None:
            return None
        sequence, days = context
        result = self._edit.execute(sequence_path=self.sequence_path, sequence=sequence, day_columns=days, operation=op)
        return self._finish(result, cursor_after)

    def _finish(self, result: EditSequenceLadderResult, cursor_after: Cursor) -> EditSequenceLadderResult:
        if result.error:
            self._dialogs.show_error("Sequenzleiter", result.error)
        if result.notes:
            self._dialogs.show_info("Sequenzleiter", "\n".join(result.notes))
        if not result.applied:
            self.reload()
            return result
        self.cursor = card_key(result.focus) if result.focus is not None else cursor_after
        reloads_before = self._reload_count
        self._after_write(result.written)
        if self._reload_count == reloads_before:
            self.reload()
        return result

    def _locked(self, slot: LadderSlot) -> bool:
        """Gesperrte Zelle (Sprosse oder Kopfzeilen-Seite, `side_locked`): Hinweis statt Texteingabe."""
        if self.ladder.side_locked(slot.rung, slot.side):
            known = self.view is not None and 0 <= slot.rung < len(self.view.rungs)
            kind = self.view.rungs[slot.rung].kind if known and self.view is not None else None
            reason = locked_reason(kind) if kind is not None else ""
            self._dialogs.show_info("Sequenzleiter", locked_message(slot.rung, reason))
            return True
        return False

    def _ask(
        self,
        slot: LadderSlot,
        then: Callable[[str], object],
        *,
        rename: BlockRef | None = None,
        initial: str = "",
        kompetenz_id: str | None = None,
        wording: CompetenceWording | None = None,
    ) -> None:
        """Namenseingabe im Board: über dem Baustein *rename* oder als neuer Baustein an *slot*.

        Geprüft wird mit derselben Regel wie beim Anwenden, sodass die Eingabe nur
        einen Text annimmt, den die Operation auch akzeptiert. Für einen Netz-Baustein
        (*kompetenz_id* auf einer Netz-Seite) gelten die Alias-Regeln
        (`sequence_ladder_alias`: leer = Original der Seite aus *wording*,
        Kopie-Vorschlag) und *then* erhält den aufgelösten Text; sonst
        `block_text_error` und den getrimmten Text. Abbrechen ruft nichts auf.
        """
        ladder, side, rung = self.ladder, slot.side, slot.rung
        validate: TextValidator
        if kompetenz_id is not None and SIDE_RULES[side].network:
            kid = kompetenz_id

            def validate(t: str) -> str | TextRejection | None:
                problem = alias_problem(
                    t, ladder, side=side, rung=rung, kompetenz_id=kid, wording=wording, ignore=rename
                )
                return _editor_feedback(problem)

            def resolve(t: str) -> str:
                return resolve_alias(t, kid, wording, side)
        else:

            def validate(t: str) -> str | TextRejection | None:
                return block_text_error(t, ladder, side=side, rung=rung, ignore=rename)

            def resolve(t: str) -> str:
                return t.strip()

        self._text_input.request(
            card_key(rename) if rename is not None else board_slot(slot),
            initial=initial,
            validate=validate,
            done=lambda text: then(resolve(text)),
        )

    def _wording(self, block: LadderBlock) -> CompetenceWording | None:
        """Formulierung eines Netz-Bausteins aus der geladenen Ansicht (Puffer), sonst ``None``."""
        if self.view is None or block.kompetenz_id is None:
            return None
        return self.view.originals.get(block.kompetenz_id)

    def _selected(self) -> tuple[BlockRef, LadderSlot, LadderBlock] | None:
        """Gewählter Baustein mit Position, ``None`` ohne Baustein-Auswahl."""
        if not isinstance(self.cursor, str):
            return None
        ref = block_ref(self.cursor)
        found = self.ladder.find(ref)
        return (ref, found[0], found[1]) if found is not None else None

    def _end_slot(self, cell: BoardCell) -> LadderSlot | None:
        """Position unter dem letzten Baustein einer Zelle (Ideen-Spalte: unter dem letzten Material)."""
        probe = cell_slot(cell, 0)
        if probe is None:
            return None
        return LadderSlot(probe.rung, probe.side, len(self.ladder.rung(probe.rung).blocks(probe.side)))

    def add(self, cell: BoardCell) -> None:
        """ "+" in einer Zelle: neuen eigenen Baustein unten in der Zelle anlegen (Name im Board)."""
        slot = self._end_slot(cell)
        if slot is None or self.read_only or self._locked(slot):
            return
        self._ask(slot, lambda text: self._run(AddBlock(slot, text)))

    def copy(self) -> None:
        """Strg+C: den gewählten Baustein samt Formulierung und Alias-Zustand merken (geteilte Ablage)."""
        selected = self._selected()
        if selected is not None:
            _ref, slot, block = selected
            self.clipboard.copied = CopiedBlock.of(block, slot.side, self._wording(block))

    def paste(self) -> None:
        """Strg+V: Kopie über dem gewählten Baustein (oder in die gewählte Zelle), Name vorbelegt.

        Ein Netz-Baustein bleibt auf einer Netz-Seite ein Netz-Baustein mit derselben ID.
        Die Vorbelegung bestimmt `CopiedBlock.text_for`: ohne Alias das Original der
        Zielseite (Lernziel ↔ Kompetenz wechseln die Formulierung), ein Alias bleibt
        wörtlich. Weil der Text im Bereich eindeutig sein muss, öffnet sich die
        Namenseingabe.
        """
        copied = self.clipboard.copied
        if copied is None:
            self._dialogs.show_info("Einfügen", "Erst einen Baustein mit Strg+C kopieren.")
            return
        slot = self._paste_slot()
        if slot is None:
            self._dialogs.show_info("Einfügen", "Erst einen Baustein oder eine Zelle der Leiter wählen.")
            return
        if self._locked(slot):
            return
        kid = copied.block.kompetenz_id if SIDE_RULES[slot.side].network else None
        self._ask(
            slot,
            lambda text: self._run(AddBlock(slot, text, pasted=True, kompetenz_id=kid)),
            initial=copied.text_for(slot.side),
            kompetenz_id=kid,
            wording=copied.wording,
        )

    def _paste_slot(self) -> LadderSlot | None:
        if isinstance(self.cursor, str):
            selected = self._selected()
            return selected[1] if selected is not None else None
        if isinstance(self.cursor, BoardCell):
            return self._end_slot(self.cursor)
        return None

    def delete(self) -> None:
        """Entf: gewählten Baustein löschen; danach den Nachbarn in der Zelle wählen."""
        selected = self._selected()
        if selected is None:
            return
        ref, slot, _block = selected
        result = self._run(RemoveBlock(ref), self.cursor)
        if result is not None and result.applied:
            count = len(self.ladder.rung(slot.rung).blocks(slot.side))
            neighbor = self.ladder.ref_at(LadderSlot(slot.rung, slot.side, min(slot.index, count - 1)))
            self.cursor = card_key(neighbor) if neighbor is not None else board_cell(slot)
            self._show()  # Leiter ist nach `_finish` schon frisch; nur den Nachbar-Cursor zeigen

    def rename(self) -> None:
        """F2/Enter/Doppelklick: Baustein direkt auf der Karte umbenennen.

        Bei Netz-Bausteinen wird der Alias bearbeitet (ID bleibt); eine leere Eingabe
        setzt ihn auf den Originaltitel zurück (`sequence_ladder_alias`).
        """
        selected = self._selected()
        if selected is None or self.read_only:
            return
        ref, slot, block = selected

        def renamed(text: str) -> None:
            if text and text != block.text:
                self._run(RenameBlock(ref, text))

        self._ask(
            slot,
            renamed,
            rename=ref,
            initial=block.text,
            kompetenz_id=block.kompetenz_id,
            wording=self._wording(block),
        )

    def step(self, up: bool) -> None:
        """Strg+↑/↓: eine Position höher/tiefer (über Sprossengrenzen)."""
        selected = self._selected()
        if selected is not None:
            self._run(StepBlock(selected[0], up), self.cursor)

    def assign_rung(self, row_key: str) -> None:
        """Zuordnen-Knopf einer Ablage-Sprosse: Ablauf (`AssignRungFlow`) und Abschluss wie jede Aktion."""
        context = self._writable_context()
        if context is None or self._assign is None:
            return
        result = self._assign(rung_index(row_key), context)
        if result is not None:
            self._finish(result, self.cursor)

    def drop(self, key: str, slot: BoardSlot) -> None:
        """Drag & Drop: Baustein (Kartenschlüssel *key*) an die angezeigte Einfügelinie verschieben."""
        self._run(drop_move(self.ladder, key, slot), key)

    def commit_ideas(self, cell: BoardCell, text: str) -> None:
        """Ideenfeld einer Sprosse übernehmen (ein Undo-Schritt)."""
        self._run(SetIdeas(rung_index(cell.row_key), tuple(text.splitlines())), cell)

    def import_competences(
        self,
        snapshot: KompetenzGraphSnapshot,
        kompetenz_ids: Iterable[str],
        kc_context: CourseKcContext = CourseKcContext(),
        mixed_side: LadderSide | None = None,
    ) -> None:
        """Markierte Netz-Kompetenzen übernehmen (ein Undo-Schritt; *kc_context* = Kurs der Sequenz).

        *mixed_side*: gewählte Spalte für Kompetenzen mit Inhalts- und Prozessbereich (``None`` = Primärbereich).
        """
        context = self._writable_context()
        if context is None:
            return
        sequence, days = context
        result = self._edit.import_competences(
            sequence_path=self.sequence_path,
            sequence=sequence,
            day_columns=days,
            snapshot=snapshot,
            kompetenz_ids=kompetenz_ids,
            kc_context=kc_context,
            mixed_side=mixed_side,
        )
        self._finish(result, self.cursor)
