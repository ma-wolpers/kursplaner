"""Implementierung des Kern-Ports `FileQueries` über die Speicher-Fassade.

Gebaut einmal in ``build_settings_stores`` und von dort durch die Verdrahtung an Kern,
``WorkspacePaths`` und GUI gereicht. Alle Aufrufe gehen über ``infrastructure/storage.py``,
damit Fehler als Port-Fehler ankommen (§43 in ``docs/ARCHITEKTUR_KERN.md``).
"""

from __future__ import annotations

from pathlib import Path

from kursplaner.infrastructure.file_signature import file_mtime_ns
from kursplaner.infrastructure.storage import find_files, is_dir, is_file, path_exists, real_path


class StorageFileQueries:
    """`FileQueries` auf ``bw_gui.files``; zustandslos, eine Instanz reicht für den Prozess."""

    def exists(self, path: Path) -> bool:
        """Siehe `FileQueries.exists`."""
        return path_exists(path)

    def is_file(self, path: Path) -> bool:
        """Siehe `FileQueries.is_file`."""
        return is_file(path)

    def is_dir(self, path: Path) -> bool:
        """Siehe `FileQueries.is_dir`."""
        return is_dir(path)

    def real_path(self, path: Path) -> Path:
        """Siehe `FileQueries.real_path`."""
        return real_path(path)

    def find_files(self, folder: Path, pattern: str = "*", *, recursive: bool = False) -> list[Path]:
        """Siehe `FileQueries.find_files` (nur Dateien, ``[]`` ohne Ordner)."""
        return find_files(folder, pattern, recursive=recursive)

    def mtime_ns(self, path: Path) -> int | None:
        """Siehe `FileQueries.mtime_ns` (eine Quelle: ``file_signature.file_mtime_ns``)."""
        return file_mtime_ns(path)


STORAGE_FILE_QUERIES = StorageFileQueries()
"""Die eine Instanz für die Verdrahtung (zustandslos)."""
