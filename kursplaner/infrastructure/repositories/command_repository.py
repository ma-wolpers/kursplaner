from __future__ import annotations

from pathlib import Path

from kursplaner.infrastructure.storage import atomic_write_text, delete_file, read_text


class FileSystemCommandRepository:
    """Repository for reading/writing file contents used by command/undo stacks."""

    def read_file_content(self, path: Path) -> str | None:
        """Liest Dateiinhalte für Undo/Redo-Snapshots oder `None` bei fehlender Datei."""
        if path.exists() and path.is_file():
            return read_text(path)
        return None

    def write_file_content(self, path: Path, content: str | None) -> None:
        """Schreibt Snapshot-Inhalt atomar (LF wie gelesen) oder entfernt die Datei bei `content=None`.

        Raises:
            StorageError: Schreiben oder Löschen ist gescheitert.
        """
        if content is None:
            if path.exists() and path.is_file():
                delete_file(path, missing_ok=True)
            return

        atomic_write_text(path, content)
