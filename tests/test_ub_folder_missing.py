"""Ohne eingestellten UB-Ordner: UB-Aktionen melden das vor jedem Schreiben, Ansichten bleiben leer.

Früher wurde der UB-Ordner aus einem festen Vault-Pfad abgeleitet; jetzt ist er das
Pfadfeld „UB-Ordner“. Alle Dateien hier sind synthetisch (``tmp_path``).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, cast

from kursplaner.core.domain.plan_table import LessonYamlData, PlanTableData
from kursplaner.core.ports.storage_errors import UB_FOLDER_MISSING_MESSAGE
from kursplaner.core.usecases.mark_unit_as_ub_usecase import MarkUnitAsUbUseCase
from kursplaner.core.usecases.query_ub_plan_usecase import QueryUbPlanUseCase
from kursplaner.core.usecases.reconcile_ub_overview_usecase import ReconcileUbOverviewUseCase
from kursplaner.core.usecases.rename_linked_file_for_row_usecase import RenameLinkedFileForRowUseCase
from kursplaner.infrastructure.repositories.lesson_repository import FileSystemLessonRepository
from tests.settings_test_support import FILE_QUERIES, ub_repo_in


def _lesson(path: Path, ub_link: str) -> Path:
    """Schreibt eine Unterrichtseinheit, optional mit UB-Link."""
    path.parent.mkdir(parents=True, exist_ok=True)
    data: dict[str, object] = {
        "Stundentyp": "Unterricht",
        "Dauer": "2",
        "Stundenthema": "Funktionen",
        "Oberthema": "Analysis",
        "Stundenziel": "",
        "Kompetenzen": [],
        "Material": [],
        "Unterrichtsbesuch": ub_link,
    }
    FileSystemLessonRepository().save_lesson_yaml(LessonYamlData(lesson_path=path, data=data))
    return path


def _table(plan_path: Path, stem: str) -> PlanTableData:
    return PlanTableData(
        markdown_path=plan_path,
        headers=["Datum", "Inhalt", "Thema/Ausfall"],
        rows=[["31-03-26", f"[[{stem}]]", ""]],
        start_line=0,
        end_line=0,
        source_lines=[],
        had_trailing_newline=False,
        metadata={"Kursfach": "Mathematik", "Lerngruppe": "[[gruen-6]]"},
    )


def _files(root: Path) -> set[Path]:
    return {path for path in root.rglob("*") if path.is_file()}


def test_mark_as_ub_reports_the_setting_and_writes_nothing(tmp_path):
    lesson = _lesson(tmp_path / "Kurs" / "Einheiten" / "gruen-6 03-31 Funktionen.md", "")
    before = lesson.read_bytes()
    usecase = MarkUnitAsUbUseCase(
        lesson_repo=FileSystemLessonRepository(), ub_repo=ub_repo_in(None), file_queries=FILE_QUERIES
    )

    result = usecase.execute(
        table=_table(tmp_path / "Kurs" / "Kurs.md", lesson.stem),
        row_index=0,
        ub_kinds=["Pädagogik"],
        langentwurf=False,
        beobachtungsschwerpunkt="",
    )

    assert not result.proceed
    assert result.error_message == UB_FOLDER_MISSING_MESSAGE
    assert lesson.read_bytes() == before
    assert _files(tmp_path) == {lesson}


class _PlanRepo:
    def save_plan_table(self, _table: PlanTableData) -> None:
        raise AssertionError("darf ohne UB-Ordner nicht speichern")


class _LessonTransfer:
    def __init__(self, lesson_path: Path):
        self.lesson_path = lesson_path

    def resolve_existing_link(self, _table: PlanTableData, _row_index: int) -> Path:
        return self.lesson_path

    @staticmethod
    def compute_rename_target(_table: PlanTableData, link: Path, desired_stem: str) -> Path:
        return link.with_name(f"{desired_stem}.md")

    @staticmethod
    def rename_lesson_file(source: Path, target: Path) -> Path:
        raise AssertionError("darf ohne UB-Ordner nicht umbenennen")


def test_renaming_a_ub_unit_is_refused_before_the_file_moves(tmp_path):
    lesson = _lesson(tmp_path / "Kurs" / "Einheiten" / "gruen-6 03-31 Funktionen.md", "[[ub 26-03-31]]")
    usecase = RenameLinkedFileForRowUseCase(
        plan_repo=cast(Any, _PlanRepo()),
        lesson_transfer=cast(Any, _LessonTransfer(lesson)),
        lesson_repo=FileSystemLessonRepository(),
        ub_repo=ub_repo_in(None),
        file_queries=FILE_QUERIES,
    )

    result = usecase.execute(
        table=_table(tmp_path / "Kurs" / "Kurs.md", lesson.stem),
        row_index=0,
        desired_stem="gruen-6 03-31 Neu",
        allow_rename=True,
        allow_plan_save=True,
    )

    assert not result.proceed
    assert result.error_message == UB_FOLDER_MISSING_MESSAGE
    assert lesson.is_file()


def test_reconcile_reports_no_conflicts_instead_of_missing_ub_files(tmp_path):
    """Sonst gälte jede verlinkte UB als „fehlt“, und „Einheit bereinigen“ löschte ihre Links."""
    lesson = _lesson(tmp_path / "Kurs" / "Einheiten" / "gruen-6 03-31 Funktionen.md", "[[ub 26-03-31]]")
    usecase = ReconcileUbOverviewUseCase(FileSystemLessonRepository(), ub_repo_in(None), file_queries=FILE_QUERIES)

    assert usecase.scan(_table(tmp_path / "Kurs" / "Kurs.md", lesson.stem)).conflicts == []


class _NoPlans:
    def load_plan_tables(self, _base_dir: Path) -> list[PlanTableData]:
        return []


def test_ub_plan_view_is_empty(tmp_path):
    result = QueryUbPlanUseCase(
        ub_repo=ub_repo_in(None), plan_repo=cast(Any, _NoPlans()), file_queries=FILE_QUERIES
    ).execute(unterricht_base_dir=tmp_path)

    assert result.upcoming_rows == () and result.past_rows == ()
