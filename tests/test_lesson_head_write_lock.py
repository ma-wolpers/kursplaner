"""Entscheidung 39: Ein ungültiger YAML-Kopf wird beim normalen Speichern nie still ersetzt.

Charakterisiert, dass normale Schreibpfade eine Einheit mit kaputtem Kopf gar nicht
erst erreichen (sie laden vorher über denselben Parser), und hält die Sperre an der
Schreibgrenze fest. Nur „YAML-Kopf reparieren“ schreibt ausdrücklich über einen
ungültigen Kopf und übernimmt dabei die lesbaren Felder. Nur synthetische Dateien.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from kursplaner.core.domain.plan_table import LessonYamlData
from kursplaner.core.domain.yaml_registry import LessonHeadRepairRequired, RequiredKeysError
from kursplaner.core.usecases.lesson_edit_usecase import LessonEditUseCase
from kursplaner.core.usecases.repair_lesson_yaml_frontmatter_usecase import RepairLessonYamlFrontmatterUseCase
from kursplaner.infrastructure.repositories.lesson_repository import FileSystemLessonRepository
from tests.settings_test_support import FILE_QUERIES

BROKEN_HEAD = (
    "---\nStundenthema: Bruchrechnung\ndocument_type: kurzentwurf\neigenes_feld: bleibt\n---\n\n# Notizen\nText\n"
)
"""Kopf ohne Pflichtfelder (kein ``Stundentyp``/``Dauer``), mit Blattwerk-Marker und Body."""

VALID_DATA: dict[str, object] = {
    "Stundentyp": "Unterricht",
    "Dauer": "2",
    "Stundenthema": "Neu",
    "Oberthema": "",
    "Stundenziel": "",
    "Teilziele": [],
    "Kompetenzen": [],
    "Material": [],
}


def _broken_unit(tmp_path: Path) -> Path:
    path = tmp_path / "Kurs" / "Einheiten" / "aa11aa.md"
    path.parent.mkdir(parents=True)
    path.write_text(BROKEN_HEAD, encoding="utf-8")
    return path


def test_normal_save_over_a_broken_head_is_refused_and_leaves_the_file(tmp_path):
    path = _broken_unit(tmp_path)
    before = path.read_bytes()

    with pytest.raises(LessonHeadRepairRequired, match="YAML-Kopf reparieren"):
        FileSystemLessonRepository().save_lesson_yaml(LessonYamlData(lesson_path=path, data=dict(VALID_DATA)))

    assert path.read_bytes() == before


def test_file_without_any_head_is_refused_too(tmp_path):
    path = tmp_path / "ohne_kopf.md"
    path.write_text("# Nur Text\n", encoding="utf-8")

    with pytest.raises(LessonHeadRepairRequired):
        FileSystemLessonRepository().save_lesson_yaml(LessonYamlData(lesson_path=path, data=dict(VALID_DATA)))

    assert path.read_text(encoding="utf-8") == "# Nur Text\n"


def test_normal_edit_path_stops_at_loading_before_the_writer(tmp_path):
    """Normale Schreibpfade laden vorher über den Schema-Parser; der wirft, nichts wird geschrieben."""
    path = _broken_unit(tmp_path)
    before = path.read_bytes()

    with pytest.raises(RequiredKeysError):
        LessonEditUseCase(FileSystemLessonRepository()).set_lesson_fields(path, {"Stundenthema": "Neu"})

    assert path.read_bytes() == before


def test_repair_writes_over_the_broken_head_and_keeps_readable_fields(tmp_path):
    path = _broken_unit(tmp_path)

    RepairLessonYamlFrontmatterUseCase(FileSystemLessonRepository(), file_queries=FILE_QUERIES).execute(
        lesson_path=path, stundentyp="Unterricht"
    )

    text = path.read_text(encoding="utf-8")
    loaded = FileSystemLessonRepository().load_lesson_yaml(path)
    assert loaded.data["Stundentyp"] == "Unterricht"
    assert loaded.data["Stundenthema"] == "Bruchrechnung"
    assert "document_type: kurzentwurf" in text  # Blattwerk-Marker überlebt die Reparatur
    assert text.endswith("# Notizen\nText\n")
    assert text.count("\n---\n") == 1 and text.startswith("---\n")  # genau ein Kopf
