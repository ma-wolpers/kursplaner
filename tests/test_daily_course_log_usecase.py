from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path

import pytest

from kursplaner.core.config.workspace_paths import WorkspacePaths
from kursplaner.core.domain.plan_table import LessonYamlData, PlanTableData
from kursplaner.core.ports.repositories import LessonLoadOutcome
from kursplaner.core.ports.storage_errors import StorageExistsError
from kursplaner.core.usecases.daily_course_log_usecase import DailyCourseLogUseCase
from kursplaner.infrastructure.config.daily_log_archive import FileDailyLogArchive
from tests.day_column_factory import make_day_column
from tests.settings_test_support import FILE_QUERIES


class _FakePlanRepo:
    def __init__(self, tables: list[PlanTableData]):
        self.tables = tables

    def load_plan_tables(self, _base_dir: Path) -> list[PlanTableData]:
        return list(self.tables)


class _FakeLessonRepo:
    def __init__(self, links_by_row: dict[int, Path], yaml_by_path: dict[Path, dict[str, object]]):
        self.links_by_row = links_by_row
        self.yaml_by_path = yaml_by_path

    def resolve_row_link_path(self, _table: PlanTableData, row_index: int) -> Path | None:
        return self.links_by_row.get(row_index)

    def load_lesson_yaml(self, path: Path) -> LessonYamlData:
        return LessonYamlData(lesson_path=path, data=dict(self.yaml_by_path[path]))

    def load_lesson_outcome(self, path: Path) -> LessonLoadOutcome:
        return LessonLoadOutcome(lesson=self.load_lesson_yaml(path))

    def sync_unit_error(self, _path: Path, _message: str | None) -> bool:
        return False


def _table_for_rows(plan_path: Path, rows: list[list[str]], rhythm: list[str]) -> PlanTableData:
    return PlanTableData(
        markdown_path=plan_path,
        headers=["Datum", "Inhalt", "Thema/Ausfall"],
        rows=rows,
        start_line=1,
        end_line=1,
        source_lines=[],
        had_trailing_newline=True,
        metadata={
            "Lerngruppe": "[[GK blau-1]]",
            "Kursfach": "Mathematik",
            "Stufe": "11",
            "Rhythmus": rhythm,
        },
    )


def test_daily_export_includes_only_today_and_future_and_expands_hours(tmp_path, monkeypatch):
    unterricht_dir = tmp_path / "unterricht"
    einheiten_dir = unterricht_dir / "Mathematik" / "Einheiten"
    einheiten_dir.mkdir(parents=True)
    plan_path = unterricht_dir / "Mathematik" / "Mathematik.md"
    plan_path.write_text("# plan\n", encoding="utf-8")

    today = date(2026, 3, 31)  # Tuesday
    yesterday_date = today - timedelta(days=1)  # Monday
    yesterday = yesterday_date.strftime("%d-%m-%y")
    today_text = today.strftime("%d-%m-%y")

    lesson_path = einheiten_dir / "GK blau-1 03-31 Algebra.md"
    lesson_path.write_text("---\nStundentyp: Unterricht\n---\n", encoding="utf-8")

    table = _table_for_rows(
        plan_path,
        rows=[
            [yesterday, "[[GK blau-1 03-30 Alt]]", ""],
            [today_text, "[[GK blau-1 03-31 Algebra]]", ""],
        ],
        rhythm=["Mo 08:00 1", "Di 08:00 2"],
    )

    plan_repo = _FakePlanRepo([table])
    lesson_repo = _FakeLessonRepo(
        links_by_row={1: lesson_path},
        yaml_by_path={
            lesson_path: {
                "Stundentyp": "Unterricht",
                "Dauer": "2",
                "Stundenthema": "Lineare Funktionen",
                "Oberthema": "Algebra",
                "Stundenziel": "Verstehen",
                "Kompetenzen": ["K1", "K2"],
                "Material": ["AB 1"],
            }
        },
    )
    usecase = DailyCourseLogUseCase(
        plan_repo=plan_repo,
        lesson_repo=lesson_repo,
        archive=FileDailyLogArchive(tmp_path / "logs"),
        workspace=WorkspacePaths(tmp_path, FILE_QUERIES),
        file_queries=FILE_QUERIES,
    )

    result = usecase.export_for_day(unterricht_dir=unterricht_dir, export_day=today)

    assert result.created is True
    payload = json.loads(result.log_path.read_text(encoding="utf-8"))
    assert payload["export_date"] == "2026-03-31"
    assert len(payload["courses"]) == 1
    assert len(payload["courses"][0]["units"]) == 1
    unit = payload["courses"][0]["units"][0]
    assert unit["cells"]["Stundenthema"] == "Lineare Funktionen"
    assert unit["cells"]["Kompetenzen"] == ["K1", "K2"]
    assert len(unit["hour_entries"]) == 2
    assert [entry["hour_index"] for entry in unit["hour_entries"]] == [1, 2]


def test_daily_export_writes_max_one_file_per_day(tmp_path, monkeypatch):
    unterricht_dir = tmp_path / "unterricht"
    einheiten_dir = unterricht_dir / "Mathematik" / "Einheiten"
    einheiten_dir.mkdir(parents=True)
    plan_path = unterricht_dir / "Mathematik" / "Mathematik.md"
    plan_path.write_text("# plan\n", encoding="utf-8")

    today = date(2026, 3, 31)  # Tuesday
    lesson_path = einheiten_dir / "GK blau-1 03-31 Test.md"
    lesson_path.write_text("---\nStundentyp: Unterricht\n---\n", encoding="utf-8")
    table = _table_for_rows(
        plan_path,
        rows=[[today.strftime("%d-%m-%y"), "[[GK blau-1 03-31 Test]]", ""]],
        rhythm=["Di 08:00 1"],
    )

    usecase = DailyCourseLogUseCase(
        plan_repo=_FakePlanRepo([table]),
        lesson_repo=_FakeLessonRepo(
            links_by_row={0: lesson_path},
            yaml_by_path={lesson_path: {"Stundentyp": "Unterricht", "Dauer": "1", "Stundenthema": "Test"}},
        ),
        archive=FileDailyLogArchive(tmp_path / "logs"),
        workspace=WorkspacePaths(tmp_path, FILE_QUERIES),
        file_queries=FILE_QUERIES,
    )

    first = usecase.export_for_day(unterricht_dir=unterricht_dir, export_day=today)
    second = usecase.export_for_day(unterricht_dir=unterricht_dir, export_day=today)

    assert first.created is True
    assert second.created is False
    assert first.log_path == second.log_path


def test_daily_export_includes_ausfall_without_lesson_link(tmp_path, monkeypatch):
    unterricht_dir = tmp_path / "unterricht"
    fach_dir = unterricht_dir / "Mathematik"
    fach_dir.mkdir(parents=True)
    plan_path = fach_dir / "Mathematik.md"
    plan_path.write_text("# plan\n", encoding="utf-8")

    today = date(2026, 3, 31)  # Tuesday
    table = _table_for_rows(
        plan_path,
        rows=[[today.strftime("%d-%m-%y"), "", "X Krank"]],
        rhythm=["Di 08:00 1"],
    )
    usecase = DailyCourseLogUseCase(
        plan_repo=_FakePlanRepo([table]),
        lesson_repo=_FakeLessonRepo(links_by_row={}, yaml_by_path={}),
        archive=FileDailyLogArchive(tmp_path / "logs"),
        workspace=WorkspacePaths(tmp_path, FILE_QUERIES),
        file_queries=FILE_QUERIES,
    )

    result = usecase.export_for_day(unterricht_dir=unterricht_dir, export_day=today)

    payload = json.loads(result.log_path.read_text(encoding="utf-8"))
    unit = payload["courses"][0]["units"][0]
    assert unit["status"] == "ausfall"
    assert unit["is_ferien"] is False
    assert unit["link_path"] == ""
    assert len(unit["hour_entries"]) == 1


def test_daily_export_marks_ferien_rows(tmp_path, monkeypatch):
    """Ferien-Zeilen (X ... X) tragen weiterhin Status 'ausfall', zusätzlich is_ferien=True."""
    unterricht_dir = tmp_path / "unterricht"
    fach_dir = unterricht_dir / "Mathematik"
    fach_dir.mkdir(parents=True)
    plan_path = fach_dir / "Mathematik.md"
    plan_path.write_text("# plan\n", encoding="utf-8")

    today = date(2026, 3, 31)  # Tuesday
    table = _table_for_rows(
        plan_path,
        rows=[[today.strftime("%d-%m-%y"), "", "X Osterferien X"]],
        rhythm=["Di 08:00 1"],
    )
    usecase = DailyCourseLogUseCase(
        plan_repo=_FakePlanRepo([table]),
        lesson_repo=_FakeLessonRepo(links_by_row={}, yaml_by_path={}),
        archive=FileDailyLogArchive(tmp_path / "logs"),
        workspace=WorkspacePaths(tmp_path, FILE_QUERIES),
        file_queries=FILE_QUERIES,
    )

    result = usecase.export_for_day(unterricht_dir=unterricht_dir, export_day=today)

    payload = json.loads(result.log_path.read_text(encoding="utf-8"))
    unit = payload["courses"][0]["units"][0]
    assert unit["status"] == "ausfall"
    assert unit["is_ferien"] is True


def test_daily_export_serializes_paths_workspace_relative(tmp_path, monkeypatch):
    unterricht_dir = tmp_path / "unterricht"
    einheiten_dir = unterricht_dir / "Mathematik" / "Einheiten"
    einheiten_dir.mkdir(parents=True)
    plan_path = unterricht_dir / "Mathematik" / "Mathematik.md"
    plan_path.write_text("# plan\n", encoding="utf-8")

    today = date(2026, 3, 31)  # Tuesday
    lesson_path = einheiten_dir / "GK blau-1 03-31 Relativ.md"
    lesson_path.write_text("---\nStundentyp: Unterricht\n---\n", encoding="utf-8")

    table = _table_for_rows(
        plan_path,
        rows=[[today.strftime("%d-%m-%y"), "[[GK blau-1 03-31 Relativ]]", ""]],
        rhythm=["Di 08:00 1"],
    )

    usecase = DailyCourseLogUseCase(
        plan_repo=_FakePlanRepo([table]),
        lesson_repo=_FakeLessonRepo(
            links_by_row={0: lesson_path},
            yaml_by_path={lesson_path: {"Stundentyp": "Unterricht", "Dauer": "1", "Stundenthema": "Relativ"}},
        ),
        archive=FileDailyLogArchive(tmp_path / "logs"),
        workspace=WorkspacePaths(tmp_path, FILE_QUERIES),
        file_queries=FILE_QUERIES,
    )

    result = usecase.export_for_day(unterricht_dir=unterricht_dir, export_day=today)
    payload = json.loads(result.log_path.read_text(encoding="utf-8"))

    source_dir = str(payload.get("source_unterricht_dir", ""))
    link_path = str(payload["courses"][0]["units"][0].get("link_path", ""))
    assert source_dir
    assert link_path
    assert ":\\" not in source_dir
    assert ":\\" not in link_path
    assert not source_dir.startswith("\\")
    assert not link_path.startswith("\\")


def test_daily_log_cells_show_title_of_net_linked_goals_and_competences():
    day = make_day_column(
        datum="31-03-26",
        yaml={
            "Stundentyp": "Unterricht",
            "Stundenziel": "[[Mat-KO-4|Terme aufstellen]]",
            "Kompetenzen": ["[[Inf-PL-24|Algorithmen entwerfen]]", "K2"],
            "Material": ["[[Material/AB.pdf|AB 1]]"],
        },
    )

    cells = DailyCourseLogUseCase._cells_for_unit(day)

    assert cells["Stundenziel"] == "Terme aufstellen"
    assert cells["Kompetenzen"] == ["Algorithmen entwerfen", "K2"]
    assert cells["Material"] == ["[[Material/AB.pdf|AB 1]]"]


class _RacingArchive:
    """Archiv, in dem zwischen Prüfen und Schreiben eine zweite Instanz das Tageslog anlegt."""

    def __init__(self, log_dir):
        self._inner = FileDailyLogArchive(log_dir)
        self.writes = 0

    def log_location(self, day):
        return self._inner.log_location(day)

    def has_log(self, day):
        return False

    def write_log(self, day, payload):
        self.writes += 1
        raise StorageExistsError("schon da")


def test_existing_daily_log_is_never_replaced(tmp_path):
    today = date(2026, 3, 31)
    archive = FileDailyLogArchive(tmp_path / "logs")
    target = archive.log_location(today)
    target.parent.mkdir(parents=True)
    target.write_text("alt", encoding="utf-8")
    usecase = DailyCourseLogUseCase(
        plan_repo=_FakePlanRepo([]),
        lesson_repo=_FakeLessonRepo(links_by_row={}, yaml_by_path={}),
        archive=archive,
        workspace=WorkspacePaths(tmp_path, FILE_QUERIES),
        file_queries=FILE_QUERIES,
    )

    result = usecase.export_for_day(unterricht_dir=tmp_path, export_day=today)

    assert result.created is False
    assert target.read_text(encoding="utf-8") == "alt"
    assert target.name == "daily_courses_2026-03-31.json"


def test_daily_log_overtaken_by_second_instance_reports_not_created(tmp_path):
    archive = _RacingArchive(tmp_path / "logs")
    usecase = DailyCourseLogUseCase(
        plan_repo=_FakePlanRepo([]),
        lesson_repo=_FakeLessonRepo(links_by_row={}, yaml_by_path={}),
        archive=archive,
        workspace=WorkspacePaths(tmp_path, FILE_QUERIES),
        file_queries=FILE_QUERIES,
    )

    result = usecase.export_for_day(unterricht_dir=tmp_path, export_day=date(2026, 3, 31))

    assert result.created is False
    assert archive.writes == 1


def test_daily_log_bytes_match_previous_format(tmp_path):
    archive = FileDailyLogArchive(tmp_path / "logs")
    archive.write_log(date(2026, 3, 31), {"a": "ä", "b": [1]})
    assert archive.log_location(date(2026, 3, 31)).read_bytes() == '{\n  "a": "ä",\n  "b": [\n    1\n  ]\n}'.encode()
    with pytest.raises(StorageExistsError):
        archive.write_log(date(2026, 3, 31), {})
