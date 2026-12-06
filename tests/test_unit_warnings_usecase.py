"""Warnungen einer Einheit: anlegen, ändern, löschen; die Datei bleibt sonst unverändert."""

from __future__ import annotations

from pathlib import Path

import pytest

from kursplaner.core.domain.unit_status import UNIT_WARNING_KEY
from kursplaner.core.usecases.lesson_edit_usecase import LessonEditUseCase
from kursplaner.core.usecases.unit_warnings_usecase import UnitWarningsUseCase, warning_text_violation
from kursplaner.infrastructure.repositories.lesson_repository import FileSystemLessonRepository

_LZK = '---\nStundentyp: LZK\nDauer: 2\nStundenthema: "Brüche"\n---\n\n# Ideen\nText\n'


def _setup(tmp_path: Path) -> tuple[UnitWarningsUseCase, LessonEditUseCase, Path]:
    path = tmp_path / "Einheiten" / "ab12cd.md"
    path.parent.mkdir(parents=True)
    path.write_text(_LZK, encoding="utf-8")
    repo = FileSystemLessonRepository()
    edit = LessonEditUseCase(lesson_repo=repo)
    return UnitWarningsUseCase(lesson_repo=repo, lesson_edit=edit), edit, path


def test_add_edit_delete_round_trip(tmp_path):
    usecase, _edit, path = _setup(tmp_path)

    usecase.add(path, "  Termin prüfen ")
    usecase.add(path, "Raum fehlt")
    usecase.add(path, "Raum fehlt")
    assert usecase.warnings(path) == ("Termin prüfen", "Raum fehlt")

    usecase.replace(path, 1, "Raum 204")
    assert usecase.warnings(path) == ("Termin prüfen", "Raum 204")
    text = path.read_text(encoding="utf-8")
    assert f'{UNIT_WARNING_KEY}:\n  - "Termin prüfen"\n  - "Raum 204"\n' in text
    assert text.endswith("---\n\n# Ideen\nText\n")

    usecase.remove(path, 0)
    usecase.remove(path, 0)
    assert usecase.warnings(path) == ()
    assert UNIT_WARNING_KEY not in path.read_text(encoding="utf-8")


def test_warnings_survive_other_field_edits(tmp_path):
    usecase, edit, path = _setup(tmp_path)
    usecase.add(path, "Termin prüfen")

    edit.set_lesson_fields(path, {"Stundenthema": "Brüche 2"})

    assert usecase.warnings(path) == ("Termin prüfen",)


@pytest.mark.parametrize("text", ["", "   ", "---", "zwei\nZeilen"])
def test_invalid_texts_are_rejected_without_writing(tmp_path, text):
    usecase, _edit, path = _setup(tmp_path)

    assert warning_text_violation(text) is not None
    with pytest.raises(ValueError):
        usecase.add(path, text)
    assert path.read_text(encoding="utf-8") == _LZK


def test_stale_index_raises(tmp_path):
    usecase, _edit, path = _setup(tmp_path)

    with pytest.raises(IndexError):
        usecase.remove(path, 0)
