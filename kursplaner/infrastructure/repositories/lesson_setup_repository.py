from __future__ import annotations

from pathlib import Path

from kursplaner.core.ports.storage_errors import StorageExistsError, StorageMissingError
from kursplaner.infrastructure.storage import OnExisting, atomic_write_text, delete_tree, ensure_dir


class FileSystemLessonSetupRepository:
    """Setup operations for creating a new lesson folder and plan file."""

    def validate_required_paths(self, base_dir: Path, calendar_dir: Path) -> None:
        """Validiert Pflichtpfade für Neueinrichtung und wirft bei Problemen Fehler."""
        missing: list[str] = []

        if not base_dir.exists():
            missing.append(f"Unterrichtsordner fehlt: {base_dir}")
        elif not base_dir.is_dir():
            missing.append(f"Unterrichtsordner ist kein Verzeichnis: {base_dir}")

        if not calendar_dir.exists():
            missing.append(f"Kalenderordner fehlt: {calendar_dir}")
        elif not calendar_dir.is_dir():
            missing.append(f"Kalenderordner ist kein Verzeichnis: {calendar_dir}")

        if missing:
            raise StorageMissingError("\n".join(missing))

    def create_lesson_folder(self, base_dir: Path, folder_name: str) -> Path:
        """Legt einen neuen Unterrichtsordner an und verhindert Überschreiben."""
        target_dir = base_dir / folder_name
        if target_dir.exists():
            raise StorageExistsError(f"Zielordner existiert bereits: {target_dir}")
        ensure_dir(target_dir)
        return target_dir

    def create_plan_markdown(self, lesson_dir: Path, folder_name: str) -> Path:
        """Erzeugt die initiale, leere Plan-Markdown-Datei im Zielordner."""
        target_path = lesson_dir / f"{folder_name}.md"
        if target_path.exists():
            raise StorageExistsError(f"Zieldatei existiert bereits: {target_path}")
        atomic_write_text(target_path, "", on_existing=OnExisting.REFUSE)
        return target_path

    def rollback_lesson_folder(self, lesson_dir: Path) -> None:
        """Entfernt einen zuvor angelegten Ordner rekursiv bei Rollback."""
        if lesson_dir.exists() and lesson_dir.is_dir():
            delete_tree(lesson_dir)
