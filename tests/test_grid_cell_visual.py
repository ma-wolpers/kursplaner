"""Zelldarstellung und Rohtext-Zeile für Fehler-/Warn-Einheiten (GUI-frei)."""

from __future__ import annotations

from pathlib import Path

import pytest

from kursplaner.adapters.gui.grid_cell_visual import CellVisual, cell_visual, cell_visual_for_day
from kursplaner.adapters.gui.lesson_kind_tints import (
    KIND_AUSFALL,
    KIND_HOSPITATION,
    KIND_LZK,
    LESSON_KIND_TINTS,
    UNIT_STATUS_TINTS,
)
from kursplaner.core.domain.unit_status import UNIT_WARNING_KEY, UnitLoadIssue, UnitStatusLevel
from kursplaner.core.usecases.row_display_mode_usecase import RAW_TEXT_FIELD, RowDisplayModeUseCase
from tests.day_column_factory import make_day_column
from tests.settings_test_support import FILE_QUERIES

ERROR = UNIT_STATUS_TINTS[UnitStatusLevel.ERROR.value]
WARNING = UNIT_STATUS_TINTS[UnitStatusLevel.WARNING.value]


@pytest.mark.parametrize(
    ("flags", "expected"),
    [
        ({"editable": True}, CellVisual()),
        ({"editable": False}, CellVisual(bg_token="bg_panel", fg_token="fg_muted", disabled=True)),
        ({"editable": True, "canceled": True}, CellVisual(tint=LESSON_KIND_TINTS[KIND_AUSFALL], disabled=True)),
        ({"editable": True, "is_lzk": True}, CellVisual(tint=LESSON_KIND_TINTS[KIND_LZK])),
        ({"editable": False, "is_hospitation": True}, CellVisual(tint=LESSON_KIND_TINTS[KIND_HOSPITATION])),
        ({"editable": True, "is_lzk": True, "status": UnitStatusLevel.WARNING}, CellVisual(tint=WARNING)),
        (
            {"editable": True, "canceled": True, "status": UnitStatusLevel.WARNING},
            CellVisual(tint=WARNING, disabled=True),
        ),
        ({"editable": False, "status": UnitStatusLevel.ERROR}, CellVisual(tint=ERROR, disabled=True)),
        ({"editable": True, "status": UnitStatusLevel.ERROR}, CellVisual(tint=ERROR)),
    ],
)
def test_state_matrix(flags, expected):
    """Zustand färbt rötlich über der Terminart; gesperrt bleibt, was die Terminart sperrt."""
    assert cell_visual(**flags) == expected


def test_warning_and_unresolved_link_columns(tmp_path):
    lesson = tmp_path / "Einheiten" / "ab12cd.md"
    warned = make_day_column(yaml={"Stundentyp": "LZK", UNIT_WARNING_KEY: ["Termin prüfen"]}, link=lesson)
    missing = make_day_column(inhalt="[[fehlt]]", link=None)

    assert cell_visual_for_day(warned, "Stundenthema", editable=True).tint == WARNING
    assert cell_visual_for_day(missing, "inhalt", editable=False) == CellVisual(tint=ERROR, disabled=True)


def test_canceled_column_keeps_exempt_fields_uncolored_and_italic_horizon():
    canceled = make_day_column(thema_ausfall="X Wandertag")

    assert cell_visual_for_day(canceled, "Ausfallgrund", editable=False).tint is None
    assert cell_visual_for_day(canceled, "Stundenthema", editable=False).tint == LESSON_KIND_TINTS[KIND_AUSFALL]


def _error_day(tmp_path: Path):
    lesson = tmp_path / "Kurs" / "Einheiten" / "ab12cd.md"
    lesson.parent.mkdir(parents=True)
    lesson.write_text("kaputt", encoding="utf-8")
    return make_day_column(
        inhalt="[[ab12cd]]", link=lesson, load_issue=UnitLoadIssue(message="kaputt", raw_text="kaputt")
    )


def test_error_column_shows_raw_text_row_instead_of_yaml_fields(tmp_path):
    rows = RowDisplayModeUseCase(file_queries=FILE_QUERIES)
    error_day = _error_day(tmp_path)
    ok_day = make_day_column(yaml={"Stundentyp": "Unterricht"})

    assert rows.field_is_relevant_for_day(RAW_TEXT_FIELD, error_day)
    assert not rows.field_is_relevant_for_day(RAW_TEXT_FIELD, ok_day)
    assert not rows.field_is_relevant_for_day("Stundenthema", error_day)
    assert not rows.field_is_relevant_for_day("Oberthema", error_day)
    assert rows.field_is_relevant_for_day("inhalt", error_day)
    assert not rows.is_editable(RAW_TEXT_FIELD, error_day)


def test_raw_text_row_is_part_of_every_mode():
    rows = RowDisplayModeUseCase(file_queries=FILE_QUERIES)

    for mode in rows.available_modes():
        assert RAW_TEXT_FIELD in [field for field, _label in rows.row_defs_for_mode(mode.key)]
