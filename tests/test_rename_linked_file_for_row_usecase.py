from pathlib import Path
from typing import Any, cast

from kursplaner.core.domain.plan_table import LessonYamlData, PlanTableData
from kursplaner.core.usecases.rename_linked_file_for_row_usecase import RenameLinkedFileForRowUseCase
from kursplaner.core.usecases.ub_markdown_sections import new_ub_body
from kursplaner.infrastructure.repositories.lesson_repository import FileSystemLessonRepository
from tests.settings_test_support import FILE_QUERIES, ub_repo_in


class _StubPlanRepository:
    def __init__(self):
        self.save_calls = 0

    def save_plan_table(self, _table: PlanTableData) -> None:
        self.save_calls += 1


class _StubLessonTransfer:
    def __init__(self, lesson_path: Path):
        self.lesson_path = lesson_path

    def resolve_existing_link(self, _table: PlanTableData, _row_index: int) -> Path | None:
        return self.lesson_path

    @staticmethod
    def compute_rename_target(_table: PlanTableData, link: Path, desired_stem: str) -> Path:
        return link.with_name(f"{desired_stem}.md")

    @staticmethod
    def rename_lesson_file(source: Path, target: Path) -> Path:
        target.parent.mkdir(parents=True, exist_ok=True)
        return source.rename(target)

    @staticmethod
    def relink_row_to_stem(table: PlanTableData, row_index: int, stem: str, preserve_alias: bool = True) -> None:
        _ = preserve_alias
        table.set_inhalt(row_index, f"[[{stem}]]")


def _write_lesson(path: Path, ub_link: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lesson = LessonYamlData(
        lesson_path=path,
        data={
            "Stundentyp": "Unterricht",
            "Dauer": "2",
            "Stundenthema": "Funktionen",
            "Oberthema": "Analysis",
            "Stundenziel": "",
            "Kompetenzen": [],
            "Material": [],
            "Unterrichtsbesuch": ub_link,
        },
    )
    FileSystemLessonRepository().save_lesson_yaml(lesson)


def test_rename_updates_ub_file_backlink_and_lesson_ub_link(tmp_path):
    workspace_root = tmp_path / "arbeitsbereich"
    plan_dir = workspace_root / "Unterricht" / "Mathe Kurs"
    plan_dir.mkdir(parents=True)

    lesson_path = plan_dir / "Einheiten" / "gruen-6 03-31 Funktionen.md"
    _write_lesson(lesson_path, "[[ub 26-03-31]]")

    ub_repo = ub_repo_in(workspace_root / "UBs")
    ub_path = ub_repo.unique_ub_markdown_path("ub 26-03-31")
    ub_repo.save_ub_markdown(
        ub_path,
        {
            "Bereich": ["Pädagogik", "Mathematik"],
            "Langentwurf": True,
            "Beobachtungsschwerpunkt": "Aktivierung",
            "Einheit": "[[gruen-6 03-31 Funktionen]]",
            "Baustellen": ["Schritt 1"],
            "Ressourcen": ["Ressource 1"],
        },
        new_ub_body("Reflexion"),
    )

    table = PlanTableData(
        markdown_path=plan_dir / "Mathe Kurs.md",
        headers=["Datum", "Inhalt", "Thema/Ausfall"],
        rows=[["31-03-26", "[[gruen-6 03-31 Funktionen]]", ""]],
        start_line=0,
        end_line=0,
        source_lines=[],
        had_trailing_newline=False,
        metadata={"Kursfach": "Mathematik", "Lerngruppe": "[[gruen-6]]"},
    )

    usecase = RenameLinkedFileForRowUseCase(
        plan_repo=cast(Any, _StubPlanRepository()),
        lesson_transfer=cast(Any, _StubLessonTransfer(lesson_path)),
        lesson_repo=FileSystemLessonRepository(),
        ub_repo=ub_repo,
        file_queries=FILE_QUERIES,
    )

    result = usecase.execute(
        table=table,
        row_index=0,
        desired_stem="gruen-6 03-31 Neue Funktionen",
        allow_rename=True,
        allow_plan_save=True,
    )

    assert result.proceed is True
    assert result.target_path is not None
    assert result.target_path.name == "gruen-6 03-31 Neue Funktionen.md"
    assert result.target_path.exists()

    expected_ub = ub_repo.ensure_ub_root() / "ub 26-03-31.md"
    assert expected_ub.exists()

    lesson_after = FileSystemLessonRepository().load_lesson_yaml(result.target_path)
    assert lesson_after.data.get("Unterrichtsbesuch") == "[[ub 26-03-31]]"

    ub_yaml, ub_body = ub_repo.load_ub_markdown(expected_ub)
    assert ub_yaml.get("Einheit") == "[[gruen-6 03-31 Neue Funktionen]]"
    assert ub_yaml.get("Baustellen") == ["Schritt 1"]
    assert ub_yaml.get("Ressourcen") == ["Ressource 1"]
    assert "Reflexion" in ub_body

    overview = ub_repo.load_ub_overview()
    assert "[[ub 26-03-31]]" in overview


def test_rename_without_plan_save_succeeds_for_intermediate_flow(tmp_path):
    lesson_path = tmp_path / "Einheiten" / "gruen-6 02-06 Fach-Diagnose.md"
    _write_lesson(lesson_path, "")

    table = PlanTableData(
        markdown_path=tmp_path / "Plan.md",
        headers=["Datum", "Inhalt", "Thema/Ausfall"],
        rows=[["06.02.2026", "[[gruen-6 02-06 Fach-Diagnose]]", ""]],
        start_line=0,
        end_line=0,
        source_lines=[],
        had_trailing_newline=False,
        metadata={"Lerngruppe": "[[gruen-6]]"},
    )

    plan_repo = _StubPlanRepository()
    usecase = RenameLinkedFileForRowUseCase(
        plan_repo=cast(Any, plan_repo),
        lesson_transfer=cast(Any, _StubLessonTransfer(lesson_path)),
        lesson_repo=FileSystemLessonRepository(),
        file_queries=FILE_QUERIES,
    )

    result = usecase.execute(
        table=table,
        row_index=0,
        desired_stem="gruen-6 02-06 Supertrumpf Kodierung",
        allow_rename=True,
        allow_plan_save=False,
    )

    assert result.proceed is True
    assert result.error_message is None
    assert result.target_path is not None
    assert result.target_path.name == "gruen-6 02-06 Supertrumpf Kodierung.md"
    assert result.target_path.exists()
    assert table.rows[0][1] == "[[gruen-6 02-06 Supertrumpf Kodierung]]"
    assert plan_repo.save_calls == 0


def _collision_setup(tmp_path: Path) -> tuple[PlanTableData, Path, RenameLinkedFileForRowUseCase]:
    """Kurs mit Einheit ``Einheiten/aa0001.md`` und echtem Transfer-Use-Case (Kollisionsprüfung)."""
    from kursplaner.core.usecases.lesson_transfer_usecase import LessonTransferUseCase
    from kursplaner.infrastructure.repositories.lesson_file_repository import FileSystemLessonFileRepository

    plan_dir = tmp_path / "Inf gr9 26-2"
    lesson_path = plan_dir / "Einheiten" / "aa0001.md"
    _write_lesson(lesson_path, "")
    table = PlanTableData(
        markdown_path=plan_dir / "Inf gr9 26-2.md",
        headers=["Datum", "Inhalt", "Thema/Ausfall"],
        rows=[["08-12-26", "[[aa0001]]", ""]],
        start_line=0,
        end_line=0,
        source_lines=[],
        had_trailing_newline=False,
        metadata={"Lerngruppe": "[[gr9]]"},
    )
    lesson_repo = FileSystemLessonRepository()
    transfer = LessonTransferUseCase(lesson_repo, FileSystemLessonFileRepository())
    usecase = RenameLinkedFileForRowUseCase(
        plan_repo=cast(Any, _StubPlanRepository()),
        lesson_transfer=transfer,
        lesson_repo=lesson_repo,
        file_queries=FILE_QUERIES,
    )
    return table, lesson_path, usecase


def test_rename_avoids_stem_taken_in_alteinheiten(tmp_path):
    """Ein Stem aus ``Alteinheiten/`` ist belegt: Umbenennen hängt ein Ziffern-Suffix an statt den Link zu teilen."""
    table, lesson_path, usecase = _collision_setup(tmp_path)
    _write_lesson(lesson_path.parent.parent / "Alteinheiten" / "Kodierung.md", "")

    result = usecase.execute(
        table=table, row_index=0, desired_stem="Kodierung", allow_rename=True, allow_plan_save=False
    )

    assert result.target_path == lesson_path.parent / "Kodierung 2.md"
    assert "[[Kodierung 2]]" in table.rows[0][1]


def test_rename_avoids_stem_taken_with_other_suffix(tmp_path):
    """``Kodierung.ebw`` belegt den Link ``[[Kodierung]]`` auch für eine ``.md``-Einheit."""
    table, lesson_path, usecase = _collision_setup(tmp_path)
    (lesson_path.parent / "Kodierung.ebw").write_text("", encoding="utf-8")

    result = usecase.execute(
        table=table, row_index=0, desired_stem="Kodierung", allow_rename=True, allow_plan_save=False
    )

    assert result.target_path == lesson_path.parent / "Kodierung 2.md"


def test_rename_without_suffix_rejects_stem_taken_in_alteinheiten(tmp_path):
    """Ohne Suffix-Erlaubnis bricht das Umbenennen bei einer Kollision im anderen Ordner ab."""
    table, lesson_path, usecase = _collision_setup(tmp_path)
    _write_lesson(lesson_path.parent.parent / "Alteinheiten" / "Kodierung.md", "")

    result = usecase.execute(
        table=table,
        row_index=0,
        desired_stem="Kodierung",
        allow_rename=True,
        allow_plan_save=False,
        allow_conflict_suffix=False,
    )

    assert result.proceed is False
    assert result.error_message is not None and "Kodierung.md" in result.error_message
    assert lesson_path.exists()
    assert table.rows[0][1] == "[[aa0001]]"


def test_rename_to_own_stem_is_no_conflict(tmp_path):
    """Der eigene Stem zählt nicht als belegt (auch nicht in anderer Groß-/Kleinschreibung)."""
    table, lesson_path, usecase = _collision_setup(tmp_path)

    result = usecase.execute(
        table=table,
        row_index=0,
        desired_stem="aa0001",
        allow_rename=True,
        allow_plan_save=False,
        allow_conflict_suffix=False,
    )

    assert result.proceed is True
    assert result.target_path == lesson_path
