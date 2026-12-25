from typing import Any, cast

from kursplaner.core.domain.plan_table import PlanTableData
from kursplaner.core.ports.storage_errors import UB_FOLDER_MISSING_MESSAGE, UbFolderMissingError
from kursplaner.core.usecases.save_cell_value_usecase import SaveCellValueResult, SaveCellValueUseCase
from tests.settings_test_support import FILE_QUERIES


class _LessonEditStub:
    def __init__(self):
        self.set_lesson_field_calls = 0

    def validate_table(self, _table: PlanTableData) -> None:
        return None

    def set_lesson_field(self, lesson_path, field_key, value, list_entries=None) -> None:
        _ = lesson_path, field_key, value, list_entries
        self.set_lesson_field_calls += 1


class _PlanRepoStub:
    def save_plan_table(self, _table: PlanTableData) -> None:
        return None


class _LessonTransferStub:
    pass


class _RowDisplayModeStub:
    @staticmethod
    def list_like_fields() -> set[str]:
        return set()


class _UbSyncStub:
    def __init__(self, *, save_result=True, has_ub=True, folder_missing=False):
        self.save_result = bool(save_result)
        self.has_ub = bool(has_ub)
        self.folder_missing = bool(folder_missing)
        self.save_calls: list[dict[str, object]] = []
        self.focus_calls: list[str] = []

    def observation_focus_from_ub(self, lesson_path) -> bool:
        _ = lesson_path
        return self.has_ub

    def save_observation_focus(self, *, lesson_path, text):
        _ = lesson_path
        if self.folder_missing:
            raise UbFolderMissingError()
        self.focus_calls.append(text)
        return self.save_result

    def save_list(self, *, lesson_path, field, entries):
        self.save_calls.append({"lesson_path": lesson_path, "field": field, "entries": list(entries)})
        return self.save_result


def test_execute_ub_steps_saves_only_that_list(tmp_path):
    table = PlanTableData(
        markdown_path=tmp_path / "Plan.md",
        headers=["Datum", "Stunden", "Inhalt"],
        rows=[["06.02.2026", "2", "[[gruen-6 02-06 Fach-Diagnose]]"]],
        start_line=0,
        end_line=0,
        source_lines=[],
        had_trailing_newline=False,
        metadata={"Lerngruppe": "[[gruen-6]]"},
    )
    lesson_path = tmp_path / "Einheiten" / "gruen-6 02-06 Fach-Diagnose.md"
    lesson_path.parent.mkdir(parents=True, exist_ok=True)
    lesson_path.write_text("---\nStundenthema: Alt\n---\n", encoding="utf-8")

    lesson_edit = _LessonEditStub()
    ub_sync = _UbSyncStub()

    usecase = SaveCellValueUseCase(
        lesson_edit=cast(Any, lesson_edit),
        plan_repo=cast(Any, _PlanRepoStub()),
        lesson_transfer=cast(Any, _LessonTransferStub()),
        row_display_mode_usecase=cast(Any, _RowDisplayModeStub()),
        sync_ub_development_focus_usecase=cast(Any, ub_sync),
        file_queries=FILE_QUERIES,
    )

    result = usecase.execute(
        table=table,
        row_index=0,
        field_key="Baustellen",
        value="Neuer Schritt",
        lesson_path=lesson_path,
        list_entries=["Neuer Schritt"],
        allow_yaml_save=True,
    )

    assert result.proceed is True
    assert lesson_edit.set_lesson_field_calls == 0
    assert len(ub_sync.save_calls) == 1
    assert ub_sync.save_calls[0]["field"] == "Baustellen"
    assert ub_sync.save_calls[0]["entries"] == ["Neuer Schritt"]


def test_execute_ub_resources_fails_cleanly_when_no_ub_link(tmp_path):
    table = PlanTableData(
        markdown_path=tmp_path / "Plan.md",
        headers=["Datum", "Stunden", "Inhalt"],
        rows=[["06.02.2026", "2", "[[gruen-6 02-06 Fach-Diagnose]]"]],
        start_line=0,
        end_line=0,
        source_lines=[],
        had_trailing_newline=False,
        metadata={"Lerngruppe": "[[gruen-6]]"},
    )
    lesson_path = tmp_path / "Einheiten" / "gruen-6 02-06 Fach-Diagnose.md"
    lesson_path.parent.mkdir(parents=True, exist_ok=True)
    lesson_path.write_text("---\nStundenthema: Alt\n---\n", encoding="utf-8")

    lesson_edit = _LessonEditStub()
    ub_sync = _UbSyncStub(save_result=False)

    usecase = SaveCellValueUseCase(
        lesson_edit=cast(Any, lesson_edit),
        plan_repo=cast(Any, _PlanRepoStub()),
        lesson_transfer=cast(Any, _LessonTransferStub()),
        row_display_mode_usecase=cast(Any, _RowDisplayModeStub()),
        sync_ub_development_focus_usecase=cast(Any, ub_sync),
        file_queries=FILE_QUERIES,
    )

    result = usecase.execute(
        table=table,
        row_index=0,
        field_key="Ressourcen",
        value="Neue Ressource",
        lesson_path=lesson_path,
        list_entries=["Neue Ressource"],
        allow_yaml_save=True,
    )

    assert result.proceed is False
    assert "UB-Synchronisierung fehlgeschlagen" in str(result.error_message)
    assert lesson_edit.set_lesson_field_calls == 0
    assert len(ub_sync.save_calls) == 1


def _save_observation_focus(tmp_path, ub_sync: _UbSyncStub) -> tuple[SaveCellValueResult, _LessonEditStub]:
    """Speichert die Zeile „Beobachtungsschwerpunkte“ einer Spalte mit dem gegebenen UB-Stub."""
    table = PlanTableData(
        markdown_path=tmp_path / "Plan.md",
        headers=["Datum", "Stunden", "Inhalt"],
        rows=[["06.02.2026", "2", "[[gruen-6 02-06 X]]"]],
        start_line=0,
        end_line=0,
        source_lines=[],
        had_trailing_newline=False,
        metadata={"Lerngruppe": "[[gruen-6]]"},
    )
    lesson_path = tmp_path / "Einheiten" / "gruen-6 02-06 X.md"
    lesson_path.parent.mkdir(parents=True, exist_ok=True)
    lesson_path.write_text("---\nStundenthema: Alt\n---\n", encoding="utf-8")
    lesson_edit = _LessonEditStub()
    usecase = SaveCellValueUseCase(
        lesson_edit=cast(Any, lesson_edit),
        plan_repo=cast(Any, _PlanRepoStub()),
        lesson_transfer=cast(Any, _LessonTransferStub()),
        row_display_mode_usecase=cast(Any, _RowDisplayModeStub()),
        sync_ub_development_focus_usecase=cast(Any, ub_sync),
        file_queries=FILE_QUERIES,
    )
    result = usecase.execute(
        table=table,
        row_index=0,
        field_key="Beobachtungsschwerpunkte",
        value="Sprache",
        lesson_path=lesson_path,
        list_entries=None,
        allow_yaml_save=True,
    )
    return result, lesson_edit


def test_execute_observation_focus_of_ub_unit_goes_to_ub_file(tmp_path):
    ub_sync = _UbSyncStub(has_ub=True)
    result, lesson_edit = _save_observation_focus(tmp_path, ub_sync)

    assert result.proceed is True
    assert ub_sync.focus_calls == ["Sprache"]
    assert lesson_edit.set_lesson_field_calls == 0


def test_execute_observation_focus_of_hospitation_goes_to_lesson_yaml(tmp_path):
    ub_sync = _UbSyncStub(has_ub=False)
    result, lesson_edit = _save_observation_focus(tmp_path, ub_sync)

    assert result.proceed is True
    assert ub_sync.focus_calls == []
    assert lesson_edit.set_lesson_field_calls == 1


def test_execute_observation_focus_fails_cleanly_without_ub_file(tmp_path):
    ub_sync = _UbSyncStub(has_ub=True, save_result=False)
    result, lesson_edit = _save_observation_focus(tmp_path, ub_sync)

    assert result.proceed is False
    assert "UB-Synchronisierung fehlgeschlagen" in str(result.error_message)
    assert lesson_edit.set_lesson_field_calls == 0


def test_execute_observation_focus_reports_missing_ub_folder(tmp_path):
    """Ohne UB-Ordner landet der Weg zur Einstellung in der Meldung; nichts wird geschrieben."""
    ub_sync = _UbSyncStub(folder_missing=True)

    result, lesson_edit = _save_observation_focus(tmp_path, ub_sync)

    assert not result.proceed
    assert result.error_message == UB_FOLDER_MISSING_MESSAGE
    assert ub_sync.focus_calls == []
    assert lesson_edit.set_lesson_field_calls == 0
