"""Darstellung einer Grid-Zelle (Farbe, Schrift, Sperre) – einzige Entscheidungsstelle.

Früher stand die Zustandskette (Ausfall → unaufgelöster Link → LZK maskiert →
Hospitation → LZK → editierbar → nur lesen) zweimal in `grid_renderer.py`
(Neuaufbau `_create_text_cell` und Patch `_apply_cell_state`), dazu die Regel,
welche Felder einer Ausfall-Spalte nicht ausgegraut werden, ebenfalls doppelt.
Jetzt entscheidet `cell_visual` einmal; beide Wege wenden das Ergebnis nur
noch über `apply_cell_visual` an.

Rangfolge: Der Einheitszustand (`DayColumn.status`, Fehler vor Warnung) färbt
rötlich und überdeckt den Ton der Terminart; ob die Zelle gesperrt ist, folgt
weiterhin der Terminart bzw. Editierbarkeit.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from bw_gui.theming import theme_text

from kursplaner.adapters.gui.lesson_kind_tints import (
    KIND_AUSFALL,
    KIND_HOSPITATION,
    KIND_LZK,
    LESSON_KIND_TINTS,
    UNIT_STATUS_TINTS,
    LessonKindTint,
    apply_text_tint,
)
from kursplaner.core.domain.day_column import DayColumn
from kursplaner.core.domain.unit_status import UnitStatusLevel

CANCEL_EXEMPT_FIELDS: frozenset[str] = frozenset({"Vertretungsmaterial", "Ausfallgrund"})
"""Felder einer Ausfall-Spalte, die nicht ausgegraut werden (sie beschreiben den Ausfall selbst)."""


@dataclass(frozen=True)
class CellVisual:
    """Wie eine Zelle aussieht.

    Args:
        tint: Farbton (Terminart oder Zustand); ``None`` = Token-Hintergrund.
        bg_token: Hintergrund-Token ohne Tönung (``None`` = Standard).
        fg_token: Schrift-Token ohne Tönung (``None`` = Standard).
        disabled: Zelle ist gesperrt (``state="disabled"``).
        italic: Kursive Schrift.
    """

    tint: LessonKindTint | None = None
    bg_token: str | None = None
    fg_token: str | None = None
    disabled: bool = False
    italic: bool = False


def cell_visual(
    *,
    editable: bool,
    canceled: bool = False,
    is_lzk: bool = False,
    is_hospitation: bool = False,
    status: UnitStatusLevel = UnitStatusLevel.NONE,
    italic: bool = False,
) -> CellVisual:
    """Entscheidet die Darstellung einer Zelle aus ihren Zustandsmerkmalen.

    Args:
        editable: Feld ist in dieser Spalte bearbeitbar.
        canceled: Spalte ist ein Ausfall und das Feld nicht ausgenommen.
        is_lzk: Spalte ist eine LZK.
        is_hospitation: Spalte ist eine Hospitation.
        status: Einheitszustand (`DayColumn.status.level`).
        italic: Kursive Schrift (LZK-Kompetenzhorizont).

    Returns:
        Die Darstellung.
    """
    if canceled:
        base = CellVisual(tint=LESSON_KIND_TINTS[KIND_AUSFALL], disabled=True, italic=italic)
    elif is_hospitation:
        base = CellVisual(tint=LESSON_KIND_TINTS[KIND_HOSPITATION], italic=italic)
    elif is_lzk:
        base = CellVisual(tint=LESSON_KIND_TINTS[KIND_LZK], italic=italic)
    elif editable:
        base = CellVisual(italic=italic)
    else:
        base = CellVisual(bg_token="bg_panel", fg_token="fg_muted", disabled=True, italic=italic)
    status_tint = UNIT_STATUS_TINTS.get(status.value)
    if status_tint is None:
        return base
    return CellVisual(tint=status_tint, disabled=base.disabled, italic=italic)


def cell_visual_for_day(day: DayColumn, field_key: str, *, editable: bool) -> CellVisual:
    """Darstellung der Zelle *field_key* einer Plan-Spalte (Neuaufbau und Patch).

    Args:
        day: Plan-Spalte.
        field_key: Zeilenfeld.
        editable: Ergebnis von `RowDisplayModeUseCase.is_editable`.

    Returns:
        Die Darstellung.
    """
    is_lzk = day.is_lzk()
    return cell_visual(
        editable=editable,
        canceled=day.is_cancel() and field_key not in CANCEL_EXEMPT_FIELDS,
        is_lzk=is_lzk,
        is_hospitation=day.is_hospitation(),
        status=day.status.level,
        italic=field_key == "Kompetenzhorizont" and is_lzk,
    )


def apply_cell_visual(widget: Any, visual: CellVisual) -> None:
    """Färbt und sperrt ein Text-Widget gemäß *visual* (Schrift setzt der Aufrufer).

    Erwartet ein beschreibbares Widget (``state="normal"``); sperrt es zuletzt,
    wenn `CellVisual.disabled` gilt.
    """
    if visual.tint is not None:
        apply_text_tint(widget, visual.tint)
    else:
        tokens = {"bg_token": visual.bg_token, "fg_token": visual.fg_token}
        theme_text(widget, **{key: value for key, value in tokens.items() if value is not None})
    if visual.disabled:
        widget.configure(state="disabled")
