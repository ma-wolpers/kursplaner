from pathlib import Path
from typing import Any, cast

from kursplaner.core.domain.plan_table import PlanTableData
from kursplaner.core.usecases.move_selected_columns_usecase import MoveSelectedColumnsUseCase
from tests.settings_test_support import FILE_QUERIES


class _PlanRepoSpy:
    def __init__(self):
        self.save_calls = 0

    def save_plan_table(self, _table: PlanTableData) -> None:
        self.save_calls += 1


class _PlanCommandsSpy:
    def __init__(self):
        self.swap_calls: list[tuple[int, int]] = []

    def swap_contents(self, table: PlanTableData, row_a: int, row_b: int) -> None:
        self.swap_calls.append((row_a, row_b))
        table.rows[row_a][2], table.rows[row_b][2] = table.rows[row_b][2], table.rows[row_a][2]


def _build_table() -> PlanTableData:
    return PlanTableData(
        markdown_path=Path("plan.md"),
        headers=["Datum", "Stunden", "Inhalt"],
        rows=[
            ["06.02.2026", "2", "[[gruen-6 02-06 Fach-Diagnose]]"],
            ["27.02.2026", "1", "[[gruen-6 02-27 Supertrumpf Kodierung]]"],
        ],
        start_line=1,
        end_line=2,
        source_lines=[],
        had_trailing_newline=True,
        metadata={"Lerngruppe": "[[gruen-6]]"},
    )


class _NoUnitsLessonRepo:
    """Kein Plan-Link zeigt auf eine Datei: nichts umzudatieren."""

    def resolve_row_link_path(self, _table, _row):
        return None


def _build_usecase(plan_repo: _PlanRepoSpy, commands: _PlanCommandsSpy) -> MoveSelectedColumnsUseCase:
    return MoveSelectedColumnsUseCase(
        plan_repo=cast(Any, plan_repo),
        plan_commands=cast(Any, commands),
        lesson_repo=cast(Any, _NoUnitsLessonRepo()),
        ub_repo=cast(Any, None),
        file_queries=FILE_QUERIES,
    )


def test_execute_swaps_content_and_saves_once():
    table = _build_table()
    plan_repo = _PlanRepoSpy()
    commands = _PlanCommandsSpy()

    usecase = _build_usecase(plan_repo, commands)

    result = usecase.execute(table, 0, 1)

    assert result.proceed is True
    assert table.rows[0][2] == "[[gruen-6 02-27 Supertrumpf Kodierung]]"
    assert table.rows[1][2] == "[[gruen-6 02-06 Fach-Diagnose]]"
    assert commands.swap_calls == [(0, 1)]
    assert plan_repo.save_calls == 1


def test_execute_is_noop_when_rows_are_identical():
    table = _build_table()
    plan_repo = _PlanRepoSpy()
    commands = _PlanCommandsSpy()

    usecase = _build_usecase(plan_repo, commands)

    result = usecase.execute(table, 0, 0)

    assert result.proceed is True
    assert commands.swap_calls == []
    assert plan_repo.save_calls == 0
    assert table.rows[0][2] == "[[gruen-6 02-06 Fach-Diagnose]]"


def test_execute_rejects_invalid_row_index():
    table = _build_table()
    plan_repo = _PlanRepoSpy()
    commands = _PlanCommandsSpy()

    usecase = _build_usecase(plan_repo, commands)

    result = usecase.execute(table, 0, 5)

    assert result.proceed is False
    assert result.error_message
    assert commands.swap_calls == []
    assert plan_repo.save_calls == 0


def test_swap_redates_the_ub_file_and_reports_paths_for_undo(tmp_path):
    from kursplaner.core.usecases.plan_commands_usecase import PlanCommandsUseCase
    from kursplaner.core.usecases.ub_markdown_sections import new_ub_body
    from kursplaner.infrastructure.repositories.lesson_repository import FileSystemLessonRepository
    from tests.settings_test_support import ub_repo_in

    workspace_root = tmp_path / "arbeitsbereich"
    plan_dir = workspace_root / "Unterricht" / "Kurs"
    units = plan_dir / "Einheiten"
    units.mkdir(parents=True)
    (units / "aa11aa.md").write_text(
        '---\nStundentyp: Unterricht\nDauer: 2\nUnterrichtsbesuch: "[[ub 26-11-03]]"\n---\n', encoding="utf-8"
    )
    (units / "bb22bb.md").write_text("---\nStundentyp: Unterricht\nDauer: 2\n---\n", encoding="utf-8")
    ub_repo = ub_repo_in(workspace_root / "UBs")
    ub_path = ub_repo.unique_ub_markdown_path("ub 26-11-03")
    ub_repo.save_ub_markdown(
        ub_path,
        {"Bereich": ["Mathematik"], "Langentwurf": False, "Beobachtungsschwerpunkt": "", "Einheit": "[[aa11aa]]"},
        new_ub_body(""),
    )
    table = PlanTableData(
        markdown_path=plan_dir / "Kurs.md",
        headers=["Datum", "Inhalt", "Thema/Ausfall"],
        rows=[["03-11-26", "[[aa11aa]]", ""], ["05-11-26", "[[bb22bb]]", ""]],
        start_line=0,
        end_line=0,
        source_lines=[],
        had_trailing_newline=True,
        metadata={},
    )
    lesson_repo = FileSystemLessonRepository()
    usecase = MoveSelectedColumnsUseCase(
        plan_repo=cast(Any, _PlanRepoSpy()),
        plan_commands=PlanCommandsUseCase(lesson_repo, file_queries=FILE_QUERIES),
        lesson_repo=lesson_repo,
        ub_repo=ub_repo,
        file_queries=FILE_QUERIES,
    )

    before = usecase.ub_paths_before(table, 0, 1)
    result = usecase.execute(table, 0, 1)

    new_ub = ub_path.with_name("ub 26-11-05.md")
    assert before == (ub_path, ub_repo.ub_overview_path(), units / "aa11aa.md")
    assert result.ub_paths == (new_ub,)
    assert new_ub.is_file() and not ub_path.exists()
    assert "[[ub 26-11-05]]" in (units / "aa11aa.md").read_text(encoding="utf-8")
    assert ub_repo.load_ub_markdown(new_ub)[0]["Einheit"] == "[[aa11aa]]"
