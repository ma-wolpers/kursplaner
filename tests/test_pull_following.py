"""Löschen und Ausfall-Rücknahme mit Nachrücken: bewegliche Einheiten rücken vor, LZK/UB/Ausfall bleiben."""

from __future__ import annotations

from pathlib import Path

from kursplaner.core.domain.plan_table import PlanTableData
from kursplaner.core.usecases.clear_selected_lesson_usecase import ClearSelectedLessonUseCase
from kursplaner.core.usecases.plan_commands_usecase import PlanCommandsUseCase
from kursplaner.core.usecases.restore_selected_from_cancel_usecase import RestoreSelectedFromCancelUseCase
from kursplaner.infrastructure.repositories.lesson_file_repository import FileSystemLessonFileRepository
from kursplaner.infrastructure.repositories.lesson_repository import FileSystemLessonRepository
from tests.settings_test_support import FILE_QUERIES, ub_repo_in

HEADERS = ["Datum", "Inhalt", "Thema/Ausfall"]
_UNIT = "---\nStundentyp: Unterricht\nDauer: 2\n---\n"
_LZK = "---\nStundentyp: LZK\nDauer: 2\n---\n"
_UB = '---\nStundentyp: Unterricht\nDauer: 2\nUnterrichtsbesuch: "[[UB 26-11-05 Thema]]"\n---\n'


class _PlanRepo:
    def __init__(self) -> None:
        self.saved = 0

    def save_plan_table(self, _table: PlanTableData) -> None:
        self.saved += 1


def _plan(tmp_path: Path, rows: list[tuple[str, str, str | None]]) -> PlanTableData:
    """Zeilen aus ``(Inhalt, Thema, Dateitext)``; Dateitext ``None`` = keine Datei."""
    units = tmp_path / "Kurs" / "Einheiten"
    units.mkdir(parents=True)
    body = []
    for index, (inhalt, thema, text) in enumerate(rows):
        if text is not None:
            stem = inhalt.strip("[]")
            (units / f"{stem}.md").write_text(text, encoding="utf-8")
        body.append([f"{index + 1:02d}-11-26", inhalt, thema])
    return PlanTableData(tmp_path / "Kurs" / "Kurs.md", list(HEADERS), body, 0, 0, [], True, {})


def _pairs(table: PlanTableData) -> list[tuple[str, str]]:
    return [(row[1], row[2]) for row in table.rows]


def _commands() -> PlanCommandsUseCase:
    return PlanCommandsUseCase(FileSystemLessonRepository(), file_queries=FILE_QUERIES)


def _clear_usecase(plan_repo: _PlanRepo) -> ClearSelectedLessonUseCase:
    lesson_repo = FileSystemLessonRepository()
    return ClearSelectedLessonUseCase(
        plan_repo=plan_repo,
        plan_commands=PlanCommandsUseCase(lesson_repo, file_queries=FILE_QUERIES),
        lesson_repo=lesson_repo,
        lesson_file_repo=FileSystemLessonFileRepository(),
        ub_repo=ub_repo_in(None),  # Einheiten ohne UB: kein UB-Ordner nötig
        file_queries=FILE_QUERIES,
    )


def test_delete_with_pull_moves_units_past_lzk_and_ub(tmp_path):
    table = _plan(
        tmp_path,
        [
            ("[[aa11aa]]", "[[g A]]", _UNIT),
            ("[[bb22bb]]", "[[g B]]", _UNIT),
            ("[[cc33cc]]", "LZK [[g A]]", _LZK),
            ("[[dd44dd]]", "[[g B]]", _UB),
            ("[[ee55ee]]", "[[g C]]", _UNIT),
            ("", "", None),
        ],
    )
    plan_repo = _PlanRepo()
    usecase = _clear_usecase(plan_repo)

    assert usecase.pull_preview(table, 0) == 2
    usecase.execute(table, 0, delete_lesson_markdown=True, pull_following=True)

    assert _pairs(table) == [
        ("[[bb22bb]]", "[[g B]]"),
        ("[[ee55ee]]", "[[g C]]"),
        ("[[cc33cc]]", "LZK [[g A]]"),
        ("[[dd44dd]]", "[[g B]]"),
        ("", ""),
        ("", ""),
    ]
    assert not (tmp_path / "Kurs" / "Einheiten" / "aa11aa.md").exists()
    assert plan_repo.saved == 1


def test_delete_without_pull_keeps_the_planned_topic(tmp_path):
    table = _plan(tmp_path, [("[[aa11aa]]", "[[g A]]", _UNIT), ("[[bb22bb]]", "[[g B]]", _UNIT)])

    _clear_usecase(_PlanRepo()).execute(table, 0, delete_lesson_markdown=True)

    assert _pairs(table) == [("", "[[g A]]"), ("[[bb22bb]]", "[[g B]]")]


def test_restore_with_pull_fills_the_freed_slot(tmp_path):
    table = _plan(
        tmp_path,
        [("", "X Wandertag", None), ("[[aa11aa]]", "[[g A]]", _UNIT), ("", "X Herbstferien X", None)],
    )
    plan_repo = _PlanRepo()
    usecase = RestoreSelectedFromCancelUseCase(plan_repo=plan_repo, plan_commands=_commands())

    assert usecase.pull_preview(table, 0) == 1
    assert _pairs(table)[0] == ("", "X Wandertag")
    usecase.execute(table, 0, pull_following=True)

    assert _pairs(table) == [("[[aa11aa]]", "[[g A]]"), ("", ""), ("", "X Herbstferien X")]
    assert plan_repo.saved == 1


def test_restore_of_a_slot_that_kept_its_unit_pulls_nothing(tmp_path):
    table = _plan(tmp_path, [("[[aa11aa]]", "X Krank", _UNIT), ("[[bb22bb]]", "[[g B]]", _UNIT)])
    usecase = RestoreSelectedFromCancelUseCase(plan_repo=_PlanRepo(), plan_commands=_commands())

    assert usecase.pull_preview(table, 0) == 0
    usecase.execute(table, 0, pull_following=True)

    assert _pairs(table) == [("[[aa11aa]]", ""), ("[[bb22bb]]", "[[g B]]")]
