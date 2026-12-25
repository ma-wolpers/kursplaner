from __future__ import annotations

from pathlib import Path

from kursplaner.core.domain.plan_table import LessonYamlData, PlanTableData
from kursplaner.core.usecases.convert_to_hospitation_usecase import ConvertToHospitationUseCase
from tests.settings_test_support import FILE_QUERIES


class _PlanRepoStub:
    def __init__(self) -> None:
        self.saved = False

    def save_plan_table(self, table: PlanTableData) -> None:
        self.saved = True


class _LessonRepoStub:
    def __init__(self) -> None:
        self.saved_lesson: LessonYamlData | None = None

    def load_lesson_yaml(self, path: Path) -> LessonYamlData:
        return LessonYamlData(lesson_path=path, data={})

    def save_lesson_yaml(self, lesson: LessonYamlData, *, repair_oberthema: bool = False) -> None:
        self.saved_lesson = lesson


class _LessonCommandsStub:
    def __init__(self, link_path: Path) -> None:
        self.link_path = link_path
        self.created_topic: str | None = None
        self.created_hours: int | None = None

    def create_regular_lesson_link(
        self,
        table: PlanTableData,
        row_index: int,
        topic: str,
        default_hours: int,
    ) -> Path:
        self.created_topic = topic
        self.created_hours = default_hours
        return self.link_path


class _LessonTransferStub:
    def resolve_existing_link(self, table: PlanTableData, row_index: int) -> Path | None:
        return None


def test_execute_write_creates_hospitation_without_placeholder_topic(tmp_path):
    """Das Thema bleibt leer (kein Platzhalter \"Hospitation\"); der Typ steht im Stundentyp."""
    plan_path = tmp_path / "Inf lila-5 26-2.md"
    plan_path.write_text("", encoding="utf-8")

    table = PlanTableData(
        markdown_path=plan_path,
        headers=["Datum", "Inhalt", "Thema/Ausfall"],
        rows=[["21-04-26", "", ""]],
        start_line=0,
        end_line=0,
        source_lines=[],
        had_trailing_newline=False,
        metadata={"Lerngruppe": "[[lila-5]]"},
    )

    created_link = tmp_path / "Einheiten" / "lila-5 04-21 Hospitation.md"
    created_link.parent.mkdir(parents=True)
    created_link.write_text("# Test\n", encoding="utf-8")

    plan_repo = _PlanRepoStub()
    lesson_repo = _LessonRepoStub()
    lesson_commands = _LessonCommandsStub(created_link)
    lesson_transfer = _LessonTransferStub()

    usecase = ConvertToHospitationUseCase(
        plan_repo=plan_repo,
        lesson_repo=lesson_repo,
        lesson_commands=lesson_commands,
        lesson_transfer=lesson_transfer,
        file_queries=FILE_QUERIES,
    )

    result = usecase.execute_write(
        table=table,
        row_index=0,
        focus_text="Sozialverhalten",
        default_hours=2,
        allow_create_link=True,
        allow_yaml_save=True,
        allow_plan_save=True,
    )

    assert result.proceed is True
    assert lesson_commands.created_topic == ""
    assert table.rows[0][1] == '`= link("lila-5 04-21 Hospitation", [[lila-5 04-21 Hospitation]].Stundenthema)`'
    assert "HO " not in table.rows[0][1]
    assert plan_repo.saved is True

    assert lesson_repo.saved_lesson is not None
    assert "Stundenthema" not in lesson_repo.saved_lesson.data
    assert lesson_repo.saved_lesson.data["Stundentyp"] == "Hospitation"
    assert lesson_repo.saved_lesson.data["Beobachtungsschwerpunkte"] == "Sozialverhalten"
