"""Einheiten-Nutzlast einer Planzeile: Link und Thema-Zelle wandern gemeinsam, Termine bleiben (synthetisch)."""

from __future__ import annotations

from pathlib import Path

from kursplaner.core.domain.plan_row_payload import PayloadColumns, RowPayload, pull_moves, shift_moves, swap_payloads
from kursplaner.core.domain.plan_table import LessonYamlData, PlanTableData
from kursplaner.core.ports.repositories import LessonLoadOutcome
from kursplaner.core.usecases.plan_commands_usecase import PlanCommandsUseCase
from tests.settings_test_support import FILE_QUERIES

HEADERS = ["Datum", "Inhalt", "Thema/Ausfall"]


def _table(*rows: tuple[str, str]) -> PlanTableData:
    """Tabelle aus ``(Inhalt, Thema)``-Paaren; Datum = laufende Nummer."""
    body = [[f"{i + 1:02d}-11-26", inhalt, thema] for i, (inhalt, thema) in enumerate(rows)]
    return PlanTableData(Path("plan.md"), list(HEADERS), body, 0, 0, [], True, {})


def _pairs(table: PlanTableData) -> list[tuple[str, str]]:
    return [(row[1], row[2]) for row in table.rows]


_PLAIN_FILE = Path(__file__)
"""Existierende Datei, auf die jeder gewöhnliche Link im Fake zeigt."""


class _NoFiles:
    """Lesson-Repo ohne Dateien: jeder Link zeigt ins Leere."""

    def resolve_row_link_path(self, _table, _row):
        return None


class _NoLinks:
    """Lesson-Repo, in dem jeder Link auf eine gewöhnliche (bewegliche) Unterrichtsdatei zeigt."""

    def resolve_row_link_path(self, table, row):
        return _PLAIN_FILE if "[[" in table.rows[row][1] else None

    def load_lesson_outcome(self, path):
        return LessonLoadOutcome(lesson=LessonYamlData(path, {"Stundentyp": "Unterricht"}))


class _UnitsAt(_NoLinks):
    """Lesson-Repo mit eigenen Dateien für die Zeilen in *data_by_row*; ``None`` = nicht ladbare Datei.

    Andere Zeilen mit Link verhalten sich wie in `_NoLinks`.
    """

    def __init__(self, tmp_path: Path, data_by_row: dict[int, dict | None]) -> None:
        self._files = {row: tmp_path / f"unit{row}.md" for row in data_by_row}
        self._data = {self._files[row]: data for row, data in data_by_row.items()}
        for path in self._files.values():
            path.write_text("x", encoding="utf-8")

    def resolve_row_link_path(self, table, row):
        return self._files.get(row) or super().resolve_row_link_path(table, row)

    def load_lesson_outcome(self, path):
        if path not in self._data:
            return super().load_lesson_outcome(path)
        data = self._data[path]
        if data is None:
            return LessonLoadOutcome(lesson=None, error=RuntimeError("kaputt"))
        return LessonLoadOutcome(lesson=LessonYamlData(path, dict(data)))


def _LzkAt(tmp_path: Path, rows: set[int]) -> _UnitsAt:
    """Lesson-Repo, das die Zeilen in *rows* als LZK-Dateien meldet."""
    return _UnitsAt(tmp_path, {row: {"Stundentyp": "LZK"} for row in rows})


def test_read_skips_a_slot_marker_and_write_never_overwrites_it():
    columns = PayloadColumns.of(_table())
    cancelled = ["01-11-26", "", "X Wandertag"]
    assert columns.read(cancelled) == RowPayload("", "")
    columns.write(cancelled, RowPayload("[[a]]", "[[g Brüche]]"))
    assert cancelled == ["01-11-26", "[[a]]", "X Wandertag"]
    columns.clear_slot_marker(cancelled)
    assert cancelled[2] == ""


def test_shift_moves_link_and_thema_together_up_to_the_first_free_slot():
    table = _table(("[[a]]", "[[g A]]"), ("[[b]]", "[[g B]]"), ("", ""), ("[[c]]", "[[g C]]"))
    assert PlanCommandsUseCase(_NoLinks(), file_queries=FILE_QUERIES).shift_existing_lessons_forward(table, 0)
    assert _pairs(table) == [("", ""), ("[[a]]", "[[g A]]"), ("[[b]]", "[[g B]]"), ("[[c]]", "[[g C]]")]


def test_shift_jumps_over_cancelled_rows_and_lzk(tmp_path):
    table = _table(("[[a]]", "[[g A]]"), ("", "X Ferien X"), ("[[lzk]]", "LZK [[g A]]"), ("", ""))
    commands = PlanCommandsUseCase(_LzkAt(tmp_path, {2}), file_queries=FILE_QUERIES)
    assert commands.plan_shift(table, 0) == ((0, 3),)
    assert commands.shift_existing_lessons_forward(table, 0)
    assert _pairs(table) == [("", ""), ("", "X Ferien X"), ("[[lzk]]", "LZK [[g A]]"), ("[[a]]", "[[g A]]")]


def test_an_explicitly_chosen_lzk_moves_itself(tmp_path):
    table = _table(("[[lzk]]", "LZK [[g A]]"), ("", ""))
    assert PlanCommandsUseCase(_LzkAt(tmp_path, {0}), file_queries=FILE_QUERIES).shift_existing_lessons_forward(
        table, 0
    )
    assert _pairs(table) == [("", ""), ("[[lzk]]", "LZK [[g A]]")]


def test_a_row_with_only_a_planned_topic_is_not_free():
    table = _table(("[[a]]", "[[g A]]"), ("", "[[g B]]"), ("", ""))
    assert shift_moves(table, 0) == ((1, 2), (0, 1))


def test_without_free_slot_the_last_unit_goes_to_a_new_dateless_row():
    table = _table(("[[a]]", "[[g A]]"), ("[[b]]", "[[g B]]"))
    commands = PlanCommandsUseCase(_NoLinks(), file_queries=FILE_QUERIES)

    assert commands.plan_shift(table, 0) == ((1, 2), (0, 1))
    assert commands.shift_existing_lessons_forward(table, 0)
    assert _pairs(table) == [("", ""), ("[[a]]", "[[g A]]"), ("[[b]]", "[[g B]]")]
    assert table.rows[2][0] == ""


def test_shift_from_a_cancelled_row_is_refused():
    table = _table(("", "X Wandertag"), ("", ""))

    assert PlanCommandsUseCase(_NoLinks(), file_queries=FILE_QUERIES).shift_existing_lessons_forward(table, 0) is False


def test_ub_and_unloadable_units_are_pinned_hospitations_are_not(tmp_path):
    table = _table(("[[ub]]", "[[g A]]"), ("[[x]]", "[[g A]]"), ("[[ho]]", "HO g"), ("[[af]]", ""))
    commands = PlanCommandsUseCase(
        _UnitsAt(
            tmp_path,
            {
                0: {"Stundentyp": "Unterricht", "Unterrichtsbesuch": "[[ub 26-11-03]]"},
                1: None,
                2: {"Stundentyp": "Hospitation"},
                3: {"Stundentyp": "Ausfall"},
            },
        ),
        file_queries=FILE_QUERIES,
    )

    assert [commands.is_pinned_row(table, row) for row in range(4)] == [True, True, False, True]


def test_a_link_without_file_is_pinned_a_planned_topic_is_not():
    table = _table(("[[fehlt]]", ""), ("", "[[g B]]"), ("", ""))
    commands = PlanCommandsUseCase(_NoFiles(), file_queries=FILE_QUERIES)

    assert [commands.is_pinned_row(table, row) for row in range(3)] == [True, False, False]


def test_pull_moves_following_units_forward_up_to_the_next_gap(tmp_path):
    table = _table(
        ("[[del]]", "[[g A]]"),
        ("[[b]]", "[[g B]]"),
        ("", "X Ferien X"),
        ("[[lzk]]", "LZK [[g A]]"),
        ("[[c]]", "[[g C]]"),
        ("", ""),
        ("[[d]]", "[[g D]]"),
    )
    commands = PlanCommandsUseCase(_LzkAt(tmp_path, {3}), file_queries=FILE_QUERIES)

    assert commands.plan_pull(table, 0) == ((1, 0), (4, 1))
    assert commands.pull_following_lessons(table, 0) == 2
    assert _pairs(table) == [
        ("[[b]]", "[[g B]]"),
        ("[[c]]", "[[g C]]"),
        ("", "X Ferien X"),
        ("[[lzk]]", "LZK [[g A]]"),
        ("", ""),
        ("", ""),
        ("[[d]]", "[[g D]]"),
    ]


def test_pull_into_a_cancelled_row_does_nothing_and_strips_empty_dateless_rows():
    table = _table(("", "X Wandertag"), ("[[a]]", "[[g A]]"))
    assert pull_moves(table, 0) == ()

    table = _table(("", ""), ("[[a]]", "[[g A]]"))
    table.rows.append(["", "[[b]]", "[[g B]]"])
    assert PlanCommandsUseCase(_NoLinks(), file_queries=FILE_QUERIES).pull_following_lessons(table, 0) == 2
    assert _pairs(table) == [("[[a]]", "[[g A]]"), ("[[b]]", "[[g B]]")]


def test_swap_moves_both_cells_and_keeps_slot_markers():
    table = _table(("[[a]]", "[[g A]]"), ("[[b]]", "[[g B]]"), ("[[s]]", "X Krank"))
    swap_payloads(table, 0, 1)
    assert _pairs(table)[:2] == [("[[b]]", "[[g B]]"), ("[[a]]", "[[g A]]")]
    swap_payloads(table, 0, 2)
    assert _pairs(table) == [("[[s]]", ""), ("[[a]]", "[[g A]]"), ("[[b]]", "X Krank")]
