"""Warnungen einer Einheit anlegen, ändern, löschen (YAML-Liste `UNIT_WARNING_KEY`).

Wunsch der Nutzerin (2026-12-06): Jede Einheit lässt sich per Aktion mit einer
Warnung versehen; die Warnung lässt sich bearbeiten und löschen. Automatische
Warnungen (z. B. „Wegen Ausfall verschoben“) laufen über `add` und überschreiben
nie vorhandene. Geschrieben wird über den einzigen Feld-Schreibweg
`LessonEditUseCase.set_lesson_fields`; den Listenvertrag setzt das Speichern
durch (`canonicalize_lesson_yaml`), eine leere Liste fällt aus der Datei.
"""

from __future__ import annotations

from pathlib import Path

from kursplaner.core.domain.lesson_yaml_policy import lesson_list_entries
from kursplaner.core.domain.list_cell_text import list_entry_violation
from kursplaner.core.domain.unit_status import UNIT_WARNING_KEY
from kursplaner.core.ports.repositories import LessonRepository
from kursplaner.core.usecases.lesson_edit_usecase import LessonEditUseCase


def warning_text_violation(text: str) -> str | None:
    """Prüft einen eingegebenen Warnungstext (getrimmt) gegen die Listen-Invariante.

    Einzige Regel, die Dialog (``askstring(validate=…)``) und Use Case teilen.

    Args:
        text: Eingabe.

    Returns:
        Erklärung bei ungültigem Text (leer, mehrzeilig, nur Striche), sonst ``None``.
    """
    return list_entry_violation(str(text).strip())


class UnitWarningsUseCase:
    """Pflegt die Warnungsliste einer ladbaren Einheit."""

    def __init__(self, lesson_repo: LessonRepository, lesson_edit: LessonEditUseCase):
        """Initialisiert den Use Case mit Lese-Port und dem einzigen Feld-Schreibweg."""
        self.lesson_repo = lesson_repo
        self.lesson_edit = lesson_edit

    def warnings(self, lesson_path: Path) -> tuple[str, ...]:
        """Aktuelle Warnungen der Einheit (frisch gelesen)."""
        return lesson_list_entries(self.lesson_repo.load_lesson_yaml(lesson_path).data, UNIT_WARNING_KEY)

    def _write(self, lesson_path: Path, entries: list[str]) -> None:
        self.lesson_edit.set_lesson_fields(lesson_path, {UNIT_WARNING_KEY: entries})

    @staticmethod
    def _checked(text: str) -> str:
        """Getrimmter, gültiger Text; sonst ``ValueError`` mit der Erklärung."""
        violation = warning_text_violation(text)
        if violation is not None:
            raise ValueError(violation)
        return str(text).strip()

    def add(self, lesson_path: Path, text: str) -> None:
        """Hängt eine Warnung an; eine gleichlautende wird nicht doppelt angelegt.

        Raises:
            ValueError: Ungültiger Text (`warning_text_violation`).
        """
        entry = self._checked(text)
        current = list(self.warnings(lesson_path))
        if entry not in current:
            self._write(lesson_path, [*current, entry])

    def replace(self, lesson_path: Path, index: int, text: str) -> None:
        """Ersetzt die Warnung an Position *index*.

        Raises:
            ValueError: Ungültiger Text.
            IndexError: Keine Warnung an dieser Position (Datei inzwischen geändert).
        """
        entry = self._checked(text)
        current = list(self.warnings(lesson_path))
        current[index] = entry
        self._write(lesson_path, current)

    def remove(self, lesson_path: Path, index: int) -> None:
        """Löscht die Warnung an Position *index* (die letzte entfernt den Key aus der Datei).

        Raises:
            IndexError: Keine Warnung an dieser Position.
        """
        current = list(self.warnings(lesson_path))
        del current[index]
        self._write(lesson_path, current)
