"""Testhilfen für die Einstellungs-Stores: ein ``SettingsDocument`` im Speicher.

Tests bauen ihre Stores damit selbst; keine Testdatei liest oder schreibt die echten
Einstellungsdateien unter ``config/``.
"""

from __future__ import annotations

import copy
import tempfile
from pathlib import Path

from kursplaner.core.config.app_state_store import AppStateStore
from kursplaner.core.config.path_store import UB_DIR_KEY, PathValuesStore
from kursplaner.core.config.ui_preferences_store import UiPreferencesStore
from kursplaner.core.config.workspace_paths import WorkspacePaths
from kursplaner.infrastructure.file_queries import STORAGE_FILE_QUERIES
from kursplaner.infrastructure.repositories.ub_repository import FileSystemUbRepository

FILE_QUERIES = STORAGE_FILE_QUERIES
"""Echte Dateisystem-Abfragen für Tests (nur auf ``tmp_path``/synthetischen Pfaden)."""

TEST_WORKSPACE = WorkspacePaths(Path(tempfile.gettempdir()) / "kursplaner-test-arbeitsbereich", FILE_QUERIES)
"""Synthetischer Arbeitsbereich für Pfad-Stores in Tests (wird nie angelegt)."""


class MemorySettingsDocument:
    """``SettingsDocument`` ohne Datei; ``saves`` zählt die Schreibvorgänge."""

    def __init__(self, payload: dict[str, object] | None = None) -> None:
        self.payload: dict[str, object] = copy.deepcopy(payload or {})
        self.saves = 0

    def load(self) -> dict[str, object]:
        """Eine Kopie des gespeicherten Objekts (wie ein frisches Lesen der Datei)."""
        return copy.deepcopy(self.payload)

    def save(self, payload: dict[str, object]) -> None:
        """Ersetzt das gespeicherte Objekt."""
        self.payload = copy.deepcopy(payload)
        self.saves += 1


def memory_preferences(payload: dict[str, object] | None = None) -> UiPreferencesStore:
    """UI-Einstellungen über einem Dokument im Speicher."""
    return UiPreferencesStore(MemorySettingsDocument(payload))


def memory_path_values(
    values: dict[str, str] | None = None, workspace: WorkspacePaths = TEST_WORKSPACE
) -> PathValuesStore:
    """Pfad-Store über einem Dokument im Speicher (``values`` wie in ``paths.json``)."""
    return PathValuesStore(MemorySettingsDocument(dict(values or {})), workspace)


def memory_app_state(payload: dict[str, object] | None = None) -> AppStateStore:
    """App-Status über einem Dokument im Speicher."""
    return AppStateStore(MemorySettingsDocument(payload))


def ub_repo_in(ub_dir: Path | None) -> FileSystemUbRepository:
    """UB-Repository mit *ub_dir* als eingestelltem UB-Ordner (``None``: nicht eingestellt)."""
    return FileSystemUbRepository(memory_path_values({UB_DIR_KEY: str(ub_dir) if ub_dir is not None else ""}))
