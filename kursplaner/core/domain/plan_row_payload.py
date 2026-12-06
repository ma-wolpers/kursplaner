"""Einheiten-Nutzlast einer Planzeile – der **einzige** Weg, eine Einheit in eine andere Zeile zu bewegen.

Eine Planzeile hat zwei Teile:

- den **Termin** (Datum und ein Ausfall-/Ferien-Marker in ``Thema/Ausfall``) – er
  gehört zur Zeile und bewegt sich nie;
- die **Nutzlast** der Einheit: der Link in ``Inhalt`` und – sofern dort kein
  Termin-Marker steht – die Zelle ``Thema/Ausfall`` (``[[Gruppe Oberthema]]``,
  ``LZK [[…]]``, ``HO …`` oder das Oberthema einer noch nicht angelegten Einheit).

Früher verschoben Verschieben und Spaltentausch nur ``Inhalt``; die Thema-Zelle
blieb stehen und gehörte danach zur falschen Einheit. Wer eine Einheit bewegt,
liest und schreibt deshalb nur noch `RowPayload` über `PayloadColumns`. Zwei
Invarianten machen den Versatz unmöglich:

1. Link und Thema-Zelle wandern immer gemeinsam (`read`/`write`).
2. Ein Termin-Marker wird beim Schreiben nie überschrieben und beim Lesen nie
   mitgenommen. Wer ihn bewusst entfernen will (Rücknahme eines Ausfalls),
   ruft `clear_slot_marker`.

`shift_moves` ist die reine Planung des Verschiebens „ab Zeile X um einen Termin
nach hinten“, `pull_moves` die Gegenrichtung „die Einheiten nach Zeile X rücken
einen Termin vor“. Beide überspringen Ausfall-/Ferienzeilen und feste
(terminfeste) Zeilen und enden an der nächsten Lücke (Entscheidung der Nutzerin
2026-12-06). Kommt beim Verschieben bis zum Tabellenende keine Lücke, gilt ein
neuer datumsloser Termin am Ende als frei; `apply_moves` hängt ihn an. Vorschau
(Dialogtext) und Ausführung nutzen dieselben Funktionen.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass

from kursplaner.core.domain.content_markers import is_ausfall_marker, resolve_row_cancel_state
from kursplaner.core.domain.plan_table import COLUMN_INHALT, COLUMN_THEMA_AUSFALL, PlanTableData

Move = tuple[int, int]
"""``(Quellzeile, Zielzeile)`` einer Nutzlast."""


@dataclass(frozen=True)
class RowPayload:
    """Der an die Einheit gebundene Teil einer Planzeile (Link + Thema-Zelle)."""

    inhalt: str = ""
    thema: str = ""

    @classmethod
    def of_cells(cls, inhalt: str, thema: str) -> RowPayload:
        """Nutzlast aus den Zellwerten ``Inhalt`` und ``Thema/Ausfall`` (einzige Marker-Regel).

        Ein Ausfall-/Ferien-Marker gehört zum Termin und ist keine Nutzlast.
        """
        return cls(str(inhalt or ""), "" if is_ausfall_marker(thema) else str(thema or ""))

    @property
    def is_empty(self) -> bool:
        """``True``, wenn die Zeile keine Einheit trägt (weder Link noch Thema)."""
        return not self.inhalt.strip() and not self.thema.strip()


def _cell(row: Sequence[str], index: int | None) -> str:
    return str(row[index]) if index is not None and index < len(row) else ""


@dataclass(frozen=True)
class PayloadColumns:
    """Spaltenpositionen der Nutzlast in einer Plantabelle (``thema`` fehlt in Alt-Tabellen)."""

    inhalt: int
    thema: int | None

    @classmethod
    def of(cls, table: PlanTableData) -> PayloadColumns:
        """Spalten der Tabelle (``Inhalt`` ist Pflicht; Suche über `PlanTableData.column_index`)."""
        return cls(table.column_index(COLUMN_INHALT), table.column_index_optional(COLUMN_THEMA_AUSFALL))

    def has_slot_marker(self, row: Sequence[str]) -> bool:
        """``True``, wenn ``Thema/Ausfall`` einen Ausfall-/Ferien-Marker (Termin) trägt."""
        return is_ausfall_marker(_cell(row, self.thema))

    def read(self, row: Sequence[str]) -> RowPayload:
        """Nutzlast der Zeile; ein Termin-Marker gehört nicht dazu."""
        return RowPayload.of_cells(_cell(row, self.inhalt), _cell(row, self.thema))

    def write(self, row: list[str], payload: RowPayload) -> None:
        """Setzt die Nutzlast; ein Termin-Marker der Zeile bleibt stehen."""
        if self.inhalt < len(row):
            row[self.inhalt] = payload.inhalt
        if self.thema is not None and self.thema < len(row) and not self.has_slot_marker(row):
            row[self.thema] = payload.thema

    def clear(self, row: list[str]) -> None:
        """Entfernt die Nutzlast (Termin-Marker bleibt)."""
        self.write(row, RowPayload())

    def clear_slot_marker(self, row: list[str]) -> None:
        """Entfernt einen Termin-Marker bewusst (z. B. Rücknahme eines Ausfalls)."""
        if self.thema is not None and self.thema < len(row) and self.has_slot_marker(row):
            row[self.thema] = ""


def swap_payloads(table: PlanTableData, row_a: int, row_b: int) -> None:
    """Tauscht die Nutzlasten zweier Zeilen (Termine bleiben)."""
    columns, rows = PayloadColumns.of(table), table.rows
    payload_a, payload_b = columns.read(rows[row_a]), columns.read(rows[row_b])
    columns.write(rows[row_a], payload_b)
    columns.write(rows[row_b], payload_a)


def _movable_slots(table: PlanTableData, is_fixed: Callable[[int], bool], keep: int) -> list[int]:
    """Zeilen, die eine Verschiebung als Termin nutzt: kein Ausfall/Ferien, nicht fest (außer *keep*)."""
    return [
        index
        for index, row in enumerate(table.rows)
        if not resolve_row_cancel_state(table.headers, row) and (index == keep or not is_fixed(index))
    ]


def shift_moves(
    table: PlanTableData,
    start_row: int,
    is_fixed: Callable[[int], bool] = lambda _row: False,
) -> tuple[Move, ...] | None:
    """Plant „ab *start_row* alles um einen Termin nach hinten bis zur nächsten Lücke“.

    Gibt es bis zum Tabellenende keine Lücke, ist das Ziel der letzten Einheit
    ein neuer, datumsloser Termin mit dem Index ``len(table.rows)``; den legt
    erst `apply_moves` an.

    Args:
        table: Plantabelle (wird nicht verändert).
        start_row: Zeile, die frei werden soll. Sie selbst wird auch dann
            verschoben, wenn sie fest wäre (der Nutzer hat sie ausdrücklich gewählt).
        is_fixed: Feste Zeilen – bleiben stehen und werden übersprungen.

    Returns:
        Die Bewegungen in Ausführungsreihenfolge (hinten zuerst; leer, wenn
        *start_row* schon frei ist) oder ``None``, wenn *start_row* ein Ausfall ist.
    """
    columns, rows = PayloadColumns.of(table), table.rows
    slots = _movable_slots(table, is_fixed, keep=start_row)
    if start_row not in slots:
        return None
    start = slots.index(start_row)
    free = next((pos for pos in range(start, len(slots)) if columns.read(rows[slots[pos]]).is_empty), None)
    if free is None:
        slots.append(len(rows))
        free = len(slots) - 1
    return tuple((slots[pos - 1], slots[pos]) for pos in range(free, start, -1))


def apply_moves(table: PlanTableData, moves: Sequence[Move], start_row: int) -> None:
    """Führt `shift_moves` aus (hängt den datumslosen Endtermin bei Bedarf an) und leert danach *start_row*."""
    columns, rows = PayloadColumns.of(table), table.rows
    for source, target in moves:
        if target == len(rows):
            rows.append([""] * len(table.headers))
        columns.write(rows[target], columns.read(rows[source]))
    columns.clear(rows[start_row])


def pull_moves(
    table: PlanTableData,
    gap_row: int,
    is_fixed: Callable[[int], bool] = lambda _row: False,
) -> tuple[Move, ...]:
    """Plant „die beweglichen Einheiten nach *gap_row* rücken je einen Termin vor, bis zur nächsten Lücke“.

    *gap_row* gilt als frei, auch wenn sie noch eine Nutzlast trägt (der
    Aufrufer leert sie, z. B. beim Löschen). Feste Zeilen und Ausfälle bleiben
    stehen und werden übersprungen; die erste leere bewegliche Zeile beendet
    das Nachrücken.

    Args:
        table: Plantabelle (wird nicht verändert).
        gap_row: Zeile, die gefüllt werden soll.
        is_fixed: Feste Zeilen.

    Returns:
        Die Bewegungen in Ausführungsreihenfolge (vorne zuerst); leer, wenn
        nichts nachrückt oder *gap_row* ein Ausfall ist.
    """
    columns, rows = PayloadColumns.of(table), table.rows
    slots = _movable_slots(table, is_fixed, keep=gap_row)
    if gap_row not in slots:
        return ()
    moves: list[Move] = []
    for pos in range(slots.index(gap_row) + 1, len(slots)):
        if columns.read(rows[slots[pos]]).is_empty:
            break
        moves.append((slots[pos], slots[pos - 1]))
    return tuple(moves)


def apply_pull(table: PlanTableData, moves: Sequence[Move], gap_row: int) -> None:
    """Führt `pull_moves` aus: leert *gap_row*, rückt nach und leert die zuletzt frei gewordene Zeile."""
    columns, rows = PayloadColumns.of(table), table.rows
    columns.clear(rows[gap_row])
    for source, target in moves:
        columns.write(rows[target], columns.read(rows[source]))
    if moves:
        columns.clear(rows[moves[-1][0]])
