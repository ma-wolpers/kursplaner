"""Tolerantes Laden einer Einheit: Fehler-Spalte statt Abbruch, ``fehler`` in der Datei, Reparatur.

Alle Tests nutzen synthetische Dateien in ``tmp_path``.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from kursplaner.core.domain.plan_table import PlanTableData
from kursplaner.core.domain.unit_status import FILE_NOT_FOUND_TEXT, UNIT_ERROR_KEY, UnitStatusLevel
from kursplaner.core.domain.yaml_registry import LESSON_SCHEMA, parse_yaml_frontmatter
from kursplaner.core.usecases.load_plan_detail_usecase import LoadPlanDetailUseCase
from kursplaner.core.usecases.repair_lesson_yaml_frontmatter_usecase import RepairLessonYamlFrontmatterUseCase
from kursplaner.core.usecases.sync_unit_errors_usecase import SyncUnitErrorsUseCase
from kursplaner.infrastructure.repositories.lesson_repository import FileSystemLessonRepository
from tests.settings_test_support import FILE_QUERIES

_VALID = '---\nStundentyp: Unterricht\nDauer: 2\nStundenthema: "Brüche"\n---\n\n# Ideen\nText\n'
_NO_HEAD = "# Nur Notizen\nkein YAML\n"
_NO_DAUER = '---\nStundentyp: LZK\nStundenthema: "Test"\n---\n\nBody\n'
_UNCLOSED = "---\nStundentyp: Unterricht\nDauer: 2\nBody ohne Ende\n"
_BAD_LIST = '---\nStundentyp: Unterricht\nDauer: 2\nMaterial:\n  - " Leerzeichen"\n---\n\nBody\n'


def _plan(tmp_path: Path, texts: dict[str, str | None]) -> tuple[PlanTableData, Path]:
    """Plan mit je einer Zeile pro Eintrag; ``None`` = Link ohne Datei."""
    plan_dir = tmp_path / "Kurs"
    units = plan_dir / "Einheiten"
    units.mkdir(parents=True)
    plan_path = plan_dir / "Kurs.md"
    plan_path.write_text("# Kursplan\n", encoding="utf-8")
    rows = []
    for index, (stem, text) in enumerate(texts.items()):
        if text is not None:
            (units / f"{stem}.md").write_text(text, encoding="utf-8")
        rows.append([f"0{index + 1}-03-26", f"[[{stem}]]", ""])
    table = PlanTableData(
        markdown_path=plan_path,
        headers=["Datum", "Inhalt", "Thema/Ausfall"],
        rows=rows,
        start_line=0,
        end_line=0,
        source_lines=[],
        had_trailing_newline=True,
        metadata={"Lerngruppe": "[[GK blau-1]]"},
    )
    return table, units


def _usecase() -> LoadPlanDetailUseCase:
    return LoadPlanDetailUseCase(plan_repo=None, lesson_repo=FileSystemLessonRepository(), file_queries=FILE_QUERIES)


def _load_course(table: PlanTableData) -> list:
    """Wie `load_selected_table`: schreibfrei laden, ``fehler`` abgleichen, bei Änderung neu laden."""
    day_columns = _usecase().build_day_columns(table)
    if SyncUnitErrorsUseCase(FileSystemLessonRepository(), file_queries=FILE_QUERIES).execute(day_columns).written:
        day_columns = _usecase().build_day_columns(table)
    return day_columns


def _error_value(path: Path) -> object:
    """``fehler``-Wert der Datei (Kopf nur ohne Pflichtfeld-Prüfung lesbar)."""
    return FileSystemLessonRepository().load_partial_lesson_frontmatter(path).get(UNIT_ERROR_KEY)


def test_plan_with_broken_units_loads_and_marks_only_them(tmp_path):
    table, units = _plan(tmp_path, {"aa11aa": _VALID, "bb22bb": _NO_HEAD, "cc33cc": _BAD_LIST})

    ok, no_head, bad_list = _load_course(table)

    assert ok.load_issue is None and ok.status.level is UnitStatusLevel.NONE
    assert ok.yaml["Stundenthema"] == "Brüche"
    assert no_head.status.is_error and no_head.yaml == {}
    assert no_head.load_issue.raw_text == (units / "bb22bb.md").read_text(encoding="utf-8")
    assert no_head.load_issue.raw_text.endswith(_NO_HEAD)
    assert no_head.load_issue.repairable
    assert "Material" in bad_list.load_issue.message and not bad_list.load_issue.repairable
    assert str(tmp_path) not in bad_list.load_issue.message
    assert "cc33cc.md" in bad_list.load_issue.message


def test_error_is_written_into_the_file_and_kept_stable(tmp_path):
    table, units = _plan(tmp_path, {"aa11aa": _NO_DAUER})
    path = units / "aa11aa.md"

    (day,) = _load_course(table)
    after_first = path.read_text(encoding="utf-8")
    (day_again,) = _load_course(table)

    assert _error_value(path) == day.load_issue.message
    assert "Dauer" in day.load_issue.message
    assert after_first.endswith("\n---\n\nBody\n") and after_first.count("---\n") == 2
    assert path.read_text(encoding="utf-8") == after_first
    assert day_again.load_issue == day.load_issue


def test_file_without_head_gets_a_head_with_only_the_error_in_one_load(tmp_path):
    """Der neue Kopf ändert den Fehler einmal (Kopf fehlt → Pflichtfelder fehlen); ein Laden gleicht beides ab."""
    table, units = _plan(tmp_path, {"aa11aa": _NO_HEAD})
    path = units / "aa11aa.md"

    (day,) = _load_course(table)
    text = path.read_text(encoding="utf-8")
    (again,) = _load_course(table)

    assert text.startswith('---\nfehler: "Fehlende YAML-Felder') and "Stundentyp, Dauer" in text
    assert text.endswith("---\n\n" + _NO_HEAD)
    assert _error_value(path) == day.load_issue.message and day.load_issue.repairable
    assert path.read_text(encoding="utf-8") == text and again.load_issue == day.load_issue


def test_unclosed_head_is_shown_but_never_written(tmp_path):
    table, units = _plan(tmp_path, {"aa11aa": _UNCLOSED})

    (day,) = _load_course(table)

    assert day.status.is_error
    assert day.load_issue.raw_text == _UNCLOSED
    assert (units / "aa11aa.md").read_text(encoding="utf-8") == _UNCLOSED


def test_clean_file_is_not_written_and_stale_error_is_removed(tmp_path):
    stale = _VALID.replace("Dauer: 2\n", 'Dauer: 2\nfehler: "alt"\n')
    table, units = _plan(tmp_path, {"aa11aa": _VALID, "bb22bb": stale})

    _load_course(table)

    assert (units / "aa11aa.md").read_text(encoding="utf-8") == _VALID
    assert (units / "bb22bb.md").read_text(encoding="utf-8") == _VALID


def test_missing_file_is_an_error_without_writing(tmp_path):
    table, _units = _plan(tmp_path, {"aa11aa": None})

    (day,) = _usecase().build_day_columns(table)

    assert day.status.is_error and day.status.messages == (FILE_NOT_FOUND_TEXT,)
    assert day.load_issue is None


def test_batch_loader_skips_broken_units(tmp_path):
    table, _units = _plan(tmp_path, {"aa11aa": _VALID, "bb22bb": _NO_HEAD})

    loaded = FileSystemLessonRepository().load_lessons_for_all_rows(table)

    assert set(loaded) == {0}


def test_plan_loading_itself_never_writes(tmp_path):
    """Der Ladepfad bleibt schreibfrei (ARCHITEKTUR_KERN §41/§42); nur der Abgleich schreibt."""
    stale = _VALID.replace("Dauer: 2\n", 'Dauer: 2\nfehler: "alt"\n')
    table, units = _plan(tmp_path, {"aa11aa": _NO_HEAD, "bb22bb": stale})

    no_head, ok = _usecase().build_day_columns(table)

    assert no_head.status.is_error and ok.load_issue is None
    assert (units / "aa11aa.md").read_text(encoding="utf-8") == _NO_HEAD
    assert (units / "bb22bb.md").read_text(encoding="utf-8") == stale


def test_sync_reports_nothing_for_a_consistent_course(tmp_path):
    table, _units = _plan(tmp_path, {"aa11aa": _VALID, "bb22bb": _NO_DAUER})
    _load_course(table)
    sync = SyncUnitErrorsUseCase(FileSystemLessonRepository(), file_queries=FILE_QUERIES)

    assert sync.execute(_usecase().build_day_columns(table)).written == ()


# --- Reparatur ---------------------------------------------------------------------------------


def test_repair_of_file_without_head_needs_type_and_keeps_body(tmp_path):
    table, units = _plan(tmp_path, {"aa11aa": _NO_HEAD})
    path = units / "aa11aa.md"
    _load_course(table)
    repair = RepairLessonYamlFrontmatterUseCase(FileSystemLessonRepository(), file_queries=FILE_QUERIES)

    assert repair.existing_type(path) is None
    with pytest.raises(RuntimeError):
        repair.execute(lesson_path=path)
    repair.execute(lesson_path=path, stundentyp="Hospitation")

    text = path.read_text(encoding="utf-8")
    data, _ = parse_yaml_frontmatter(text, LESSON_SCHEMA, "x")
    assert data["Stundentyp"] == "Hospitation" and UNIT_ERROR_KEY not in data
    assert text.count("---\n") == 2 and text.endswith(_NO_HEAD)
    (day,) = _load_course(table)
    assert day.load_issue is None


def test_repair_keeps_existing_keys_and_type(tmp_path):
    table, units = _plan(tmp_path, {"aa11aa": _NO_DAUER})
    path = units / "aa11aa.md"
    _load_course(table)
    repair = RepairLessonYamlFrontmatterUseCase(FileSystemLessonRepository(), file_queries=FILE_QUERIES)

    assert repair.existing_type(path) == "LZK"
    repair.execute(lesson_path=path, stundentyp="Unterricht")

    data, _ = parse_yaml_frontmatter(path.read_text(encoding="utf-8"), LESSON_SCHEMA, "x")
    assert (data["Stundentyp"], data["Dauer"], data["Stundenthema"]) == ("LZK", "2", "Test")
    assert UNIT_ERROR_KEY not in data
