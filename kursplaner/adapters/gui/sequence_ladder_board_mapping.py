"""Sequenzleiter ↔ bw-gui-CardBoard: einzige Übersetzungsstelle.

Hier – und nur hier – stehen Spaltentitel, Lane-/Zeilenschlüssel, die
Darstellung der Sprossen-Beschriftung (Datum + Typ-Kürzel, darunter der
6-stellige Code der Einheiten-Datei) und die Zuordnung
Termin-Art → Farbton (aus `LESSON_KIND_TINTS`). Board-Kartenschlüssel kodieren
einen `BlockRef` (Sprosse, Spalte, Text; `card_key`/`block_ref`), weil derselbe
Text rechts in mehreren Sprossen stehen darf (§37). Leiter-Index 0 ist die unterste Sprosse,
das Board zeigt die oberste Zeile zuerst; die Umrechnung steckt in
`rung_key`/`rung_index`.

Markierungen: gesperrte Sprossen (LZK/Hospitation/Ausfall) werden gesperrte
Board-Zeilen; der oberste Baustein jeder Seite mit Kopfbaustein
(`SideRules.lead_noun`) einer Unterrichts-Sprosse – links ihr Stundenziel
(`sequence_ladder_homes.goals_from_left`), rechts ihre vorrangig geförderte
Kompetenz (`focus_from_right`) – trägt den Ton `EMPHASIS`; Altbestand-Doppelungen (`SequenceLadderView.duplicates`)
den Ton `WARNING` und einen Hinweis im Banner (`view_hints`). Ein Netz-Baustein
mit Alias (Text ≠ Original seiner Seite) zeigt dieses Original als Notiz unter
einem Trenner in derselben Karte (`BoardCard.note`, Regel `shows_original`).
"""

from __future__ import annotations

from bw_gui.widgets.card_board import (
    BoardCard,
    BoardCell,
    BoardLane,
    BoardRow,
    BoardSlot,
    CardTone,
    Cursor,
    LaneKind,
    RowTint,
)

from kursplaner.adapters.gui.lesson_kind_tints import LESSON_KIND_TINTS, LessonKindTint
from kursplaner.core.domain.sequence_ladder import (
    HEAD_RUNG,
    SIDE_RULES,
    BlockRef,
    LadderBlock,
    LadderRuleError,
    LadderRung,
    LadderSide,
    LadderSlot,
    SequenceLadder,
)
from kursplaner.core.domain.sequence_ladder_alias import shows_original
from kursplaner.core.domain.sequence_ladder_entries import block_display_text
from kursplaner.core.domain.sequence_ladder_ops import MoveBlock, apply_ladder_operation
from kursplaner.core.usecases.load_sequence_ladder_usecase import RungInfo, RungKind, SequenceLadderView

LANE_INHALT = "inhalt"
LANE_PROZESS = "prozess"
LANE_IDEEN = "ideen"

LANES: tuple[BoardLane, ...] = (
    BoardLane(LANE_INHALT, "Inhaltsbezogen – Stunden- und Teilziele"),
    BoardLane(LANE_PROZESS, "Prozessbezogen – vorrangig und weitere geförderte Kompetenzen"),
    BoardLane(
        LANE_IDEEN,
        "Material und Ideen zur Umsetzung",
        LaneKind.CARDS_TEXT,
        weight=0.8,
        placeholder="Ideen … (erste Zeilen mit „+ “ werden Material)",
    ),
)

SIDE_BY_LANE: dict[str, LadderSide] = {
    LANE_INHALT: LadderSide.INHALT,
    LANE_PROZESS: LadderSide.PROZESS,
    LANE_IDEEN: LadderSide.MATERIAL,
}
LANE_BY_SIDE: dict[LadderSide, str] = {side: lane for lane, side in SIDE_BY_LANE.items()}


def side_title(side: LadderSide) -> str:
    """Spaltentitel einer Bausteinspalte (aus `LANES`, auch für Dialoge außerhalb des Boards)."""
    return next(lane.title for lane in LANES if lane.key == LANE_BY_SIDE[side])


def _kind_tint(kind: RungKind) -> LessonKindTint | None:
    """Farbton einer Sprossenart: `RungKind`-Werte sind die Terminart-Schlüssel (`lesson_kinds`)."""
    return LESSON_KIND_TINTS.get(kind.value)


HEAD_ROW_KEY = "kopf"
"""Board-Zeilenschlüssel der Kopfzeile (`HEAD_RUNG`); Sprossen heißen ``sprosse-<i>``."""

HEAD_ROW_LABEL = "Sequenz\nZiel · Leitkompetenzen"
"""Beschriftung der Kopfzeile im Board."""


def rung_key(index: int) -> str:
    """Board-Zeilenschlüssel einer Sprosse (Index 0 = unten, `HEAD_RUNG` = Kopfzeile)."""
    return HEAD_ROW_KEY if index == HEAD_RUNG else f"sprosse-{index}"


def rung_index(row_key: str) -> int:
    """Sprossen-Index zu einem Board-Zeilenschlüssel (Umkehrung von `rung_key`)."""
    return HEAD_RUNG if row_key == HEAD_ROW_KEY else int(row_key.rsplit("-", 1)[1])


_KEY_SEPARATOR = "\n"
"""Trenner im Kartenschlüssel; Baustein-Texte sind einzeilig und enthalten ihn nie."""


def card_key(ref: BlockRef) -> str:
    """Board-Kartenschlüssel eines Bausteins."""
    return _KEY_SEPARATOR.join((str(ref.rung), ref.side.value, ref.text))


def block_ref(key: str) -> BlockRef:
    """Baustein-Verweis zu einem Board-Kartenschlüssel (Umkehrung von `card_key`)."""
    rung, side, text = key.split(_KEY_SEPARATOR, 2)
    return BlockRef(int(rung), LadderSide(side), text)


def cursor_rung(cursor: Cursor) -> int | None:
    """Sprossen-Index unter dem Board-Cursor (Zelle oder Baustein); ``None`` ohne Cursor."""
    if isinstance(cursor, BoardCell):
        return rung_index(cursor.row_key)
    if isinstance(cursor, str):
        return block_ref(cursor).rung
    return None


def rung_cursor(index: int) -> BoardCell:
    """Cursor auf die Inhaltszelle einer Sprosse (Einstieg beim Umschalten aus dem Grid)."""
    return BoardCell(rung_key(index), LANE_INHALT)


ASSIGN_ACTION_TEXT = "→ Einheit"
"""Knopftext an Ablage-Sprossen mit Inhalt: Sprosse einer Plan-Zeile zuordnen."""


def term_label(info: RungInfo) -> str:
    """Termin-Text: Kurzdatum, bei LZK/Hospitation/Ausfall mit Art (Sprossen-Label und Zielauswahl)."""
    tint = _kind_tint(info.kind)
    suffix = f" · {tint.label}" if tint is not None else ""
    return f"{info.date_label}{suffix}"


def _row_label(index: int, view: SequenceLadderView) -> str:
    """Sprossen-Beschriftung: Nummer, Termin (`term_label`) und darunter der Datei-Code der Einheit.

    Der Code (`RungInfo.lesson_code`) fehlt bei „??“-Sprossen und Einheiten ohne
    Datei oder mit Altnamen; dann bleibt es bei zwei Zeilen.
    """
    info = view.rungs[index]
    lines = [f"Sprosse {index + 1}", term_label(info)]
    if info.lesson_code:
        lines.append(info.lesson_code)
    return "\n".join(lines)


def _row_action(index: int, rung: LadderRung, view: SequenceLadderView) -> str | None:
    """Zuordnen-Knopf nur an Ablage-Sprossen („??“) mit Inhalt einer lesbaren Leiter."""
    assignable = view.ladder is not None and view.rungs[index].kind is RungKind.OFFEN and not rung.is_empty
    return ASSIGN_ACTION_TEXT if assignable else None


def _row_tint(index: int, view: SequenceLadderView) -> RowTint | None:
    tint = _kind_tint(view.rungs[index].kind)
    if tint is None:
        return None
    return RowTint(tint.color_tint, tint.degree, tint.base_token)


def _tone(view: SequenceLadderView, ref: BlockRef, position: int, locked: bool) -> CardTone:
    """Kartenton eines Bausteins.

    ``WARNING`` für Altbestand-Doppelungen; ``EMPHASIS`` für den Kopfbaustein
    (Position 0) einer Seite mit `SideRules.lead_noun` in einer offenen
    Unterrichts-Sprosse – Stundenziel links, vorrangig geförderte Kompetenz
    rechts – und für das Sequenzziel in der Kopfzeile (die Leitkompetenzen sind
    alle gleichrangig); sonst ``NORMAL``.

    Args:
        view: Angezeigte Leiter (Sprossenarten, Doppelungen).
        ref: Der Baustein.
        position: Index des Bausteins in seiner Zelle (0 = oben).
        locked: Ob die Sprosse gesperrt ist.
    """
    if any(ref in group for group in view.duplicates):
        return CardTone.WARNING
    if ref.rung == HEAD_RUNG:
        return CardTone.EMPHASIS if ref.side is LadderSide.INHALT and not locked else CardTone.NORMAL
    is_unit = view.rungs[ref.rung].kind is RungKind.UNTERRICHT and not locked
    is_lead = SIDE_RULES[ref.side].lead_noun is not None and position == 0
    return CardTone.EMPHASIS if is_unit and is_lead else CardTone.NORMAL


def _note(view: SequenceLadderView, block: LadderBlock, side: LadderSide) -> str | None:
    """Original der Seite als Kartennotiz, wenn der Baustein einen Alias trägt (`shows_original`), sonst ``None``."""
    wording = view.originals.get(block.kompetenz_id) if block.kompetenz_id is not None else None
    return wording.for_side(side) if wording is not None and shows_original(block, wording, side) else None


def _cards(view: SequenceLadderView, index: int, rung: LadderRung, locked: bool) -> dict[str, tuple[BoardCard, ...]]:
    """Karten je Spalte einer Sprosse (oder der Kopfzeile)."""
    return {
        LANE_BY_SIDE[side]: tuple(
            BoardCard(
                card_key(ref := BlockRef(index, side, block.text)),
                block_display_text(block, side),
                block.kompetenz_id,
                _tone(view, ref, position, locked),
                note=_note(view, block, side),
            )
            for position, block in enumerate(rung.blocks(side))
        )
        for side in LadderSide
    }


def head_row(view: SequenceLadderView) -> BoardRow:
    """Kopfzeile des Boards: Sequenzziel links, Leitkompetenzen rechts, Ideen-Spalte gesperrt.

    Ist die ganze Kopfzeile gesperrt (nicht lesbar/mehrzeilig, `compose_ladder`)
    oder die Leiter schreibgeschützt, wird die ganze Zeile gesperrt.
    """
    ladder = view.ladder or SequenceLadder()
    locked = view.ladder is None or ladder.is_locked(HEAD_RUNG)
    cards = _cards(view, HEAD_RUNG, ladder.head, locked)
    return BoardRow(HEAD_ROW_KEY, HEAD_ROW_LABEL, cards, locked=locked, locked_lanes=frozenset({LANE_IDEEN}))


def board_rows(view: SequenceLadderView) -> list[BoardRow]:
    """Zeilen für das Board: Kopfzeile, dann die oberste Sprosse zuerst (alle Sprossen aus `view.rungs`)."""
    ladder = view.ladder or SequenceLadder()
    rows: list[BoardRow] = [head_row(view)]
    for index in reversed(range(len(view.rungs))):
        rung, locked = ladder.rung(index), ladder.is_locked(index)
        cards = _cards(view, index, rung, locked)
        rows.append(
            BoardRow(
                rung_key(index),
                _row_label(index, view),
                cards,
                {LANE_IDEEN: "\n".join(rung.ideen)},
                _row_tint(index, view),
                locked=locked,
                action=_row_action(index, rung, view),
            )
        )
    return rows


def view_hints(view: SequenceLadderView) -> tuple[str, ...]:
    """Banner-Hinweise: Sprossen-Hinweise der Ansicht und je Altbestand-Doppelung eine Zeile.

    Die Gruppen bildet die Domain (`SequenceLadder.duplicate_groups`); hier steht nur der Text.
    """
    lines = list(view.notes)
    for group in view.duplicates:
        what = SIDE_RULES[group[0].side].noun
        if group[0].rung == HEAD_RUNG:  # Kopfzeile ist ein eigener Bereich: Gruppe liegt ganz darin
            where = "in der Kopfzeile"
        else:
            where = "(Sprossen " + " und ".join(str(rung + 1) for rung in sorted({ref.rung for ref in group})) + ")"
        lines.append(f"{what} „{group[0].text}“ steht mehrfach {where} – bitte zusammenführen.")
    return tuple(lines)


def ladder_slot(slot: BoardSlot) -> LadderSlot:
    """Board-Einfügeposition → Leiter-Position (nur Bausteinspalten)."""
    return LadderSlot(rung_index(slot.row_key), SIDE_BY_LANE[slot.lane_key], slot.index)


def board_slot(slot: LadderSlot) -> BoardSlot:
    """Leiter-Position → Board-Einfügeposition (Umkehrung von `ladder_slot`; Ort eines neuen Bausteins)."""
    return BoardSlot(rung_key(slot.rung), LANE_BY_SIDE[slot.side], slot.index)


def cell_slot(cell: BoardCell, index: int) -> LadderSlot | None:
    """Leiter-Position in einer Board-Zelle (die Ideen-Spalte hält Material); ``None`` für unbekannte Spalten."""
    side = SIDE_BY_LANE.get(cell.lane_key)
    return LadderSlot(rung_index(cell.row_key), side, index) if side is not None else None


def board_cell(slot: LadderSlot) -> BoardCell:
    """Board-Zelle einer Leiter-Position."""
    return BoardCell(rung_key(slot.rung), LANE_BY_SIDE[slot.side])


def initial_cursor(ladder: SequenceLadder) -> str | BoardCell:
    """Startcursor: erster Inhalts-Baustein der untersten Sprosse, sonst deren Inhaltszelle."""
    blocks = ladder.rung(0).blocks(LadderSide.INHALT)
    return card_key(BlockRef(0, LadderSide.INHALT, blocks[0].text)) if blocks else BoardCell(rung_key(0), LANE_INHALT)


def drop_move(ladder: SequenceLadder, key: str, slot: BoardSlot) -> MoveBlock:
    """Board-Drop → `MoveBlock`: einzige Übersetzung der Einfügelinie in den Domain-Index.

    Das Board zählt die gezogene Karte in ihrer Zelle mit (`BoardSlot.index` =
    „vor der Karte an *index*“ der angezeigten Zelle), `MoveBlock` zählt nach dem
    Herausnehmen. Liegt die Linie in derselben Zelle unterhalb des Bausteins,
    rückt der Index daher um eins nach oben – sonst landet der Baustein eine
    Position unter der Linie.

    Args:
        ladder: Die angezeigte Leiter (auf ihr wurde die Linie berechnet).
        key: Kartenschlüssel des gezogenen Bausteins.
        slot: Einfügeposition des Boards (nur Bausteinspalten).
    """
    ref, target = block_ref(key), ladder_slot(slot)
    found = ladder.find(ref)
    if found is not None:
        source, _block = found
        if (source.rung, source.side) == (target.rung, target.side) and source.index < target.index:
            target = LadderSlot(target.rung, target.side, target.index - 1)
    return MoveBlock(ref, target)


def can_drop(ladder: SequenceLadder, key: str, slot: BoardSlot) -> bool:
    """Ablegen nur, wo es auch gelingt (§37): fragt die Domain, ob `MoveBlock` gelingen würde.

    So gelten dieselben Regeln wie beim Ablegen selbst (eigene Spalte, keine
    gesperrte Sprosse, Eindeutigkeit beim Bereichswechsel) – ohne Kopie. Die
    Einfügelinie erscheint nur dort, wo das Ablegen auch gelingt.
    """
    if slot.lane_key not in SIDE_BY_LANE:
        return False
    try:
        apply_ladder_operation(ladder, drop_move(ladder, key, slot))
    except LadderRuleError:
        return False
    return True
