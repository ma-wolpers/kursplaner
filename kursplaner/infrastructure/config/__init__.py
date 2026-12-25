"""Einstellungsdateien des Kursplaners über ``bw_gui.files``.

:func:`build_settings_stores` ist die einzige Stelle, die Dateinamen und Orte der
Einstellungsdateien kennt; ``adapters/bootstrap/wiring.py`` und die Werkzeuge unter
``tools/`` bauen ihre Stores darüber. Den Programmordner bekommt sie von den
Startskripten (``app.py``, ``planer_cli.py``, ``tools/program_root.py``); sie ermittelt
ihn nie selbst (Prinzip F).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from kursplaner.core.config.app_state_store import AppStateStore
from kursplaner.core.config.path_store import PathValuesStore
from kursplaner.core.config.ui_preferences_store import UiPreferencesStore
from kursplaner.core.config.workspace_paths import WorkspacePaths
from kursplaner.core.ports.file_queries import FileQueries
from kursplaner.infrastructure.config.daily_log_archive import FileDailyLogArchive
from kursplaner.infrastructure.config.json_settings_document import JsonSettingsDocument
from kursplaner.infrastructure.config.school_wide_cancellations_store import (
    STORE_FILE,
    FileSchoolWideCancellationsStore,
    default_store_path,
)
from kursplaner.infrastructure.file_queries import STORAGE_FILE_QUERIES

__all__ = ["SettingsStores", "build_settings_stores", "config_dir_of"]


@dataclass(frozen=True)
class SettingsStores:
    """Alle Stores über den Dateien unter ``config/`` eines Programmordners (Einstellungen, Logs)."""

    ui_preferences: UiPreferencesStore
    path_values: PathValuesStore
    app_state: AppStateStore
    school_wide_cancellations: FileSchoolWideCancellationsStore
    daily_log_archive: FileDailyLogArchive
    file_queries: FileQueries
    """Dateisystem-Abfragen des Kerns; dieselbe Instanz steckt im Arbeitsbereich von ``path_values``."""
    file_relation_registry_path: Path
    """Dateibeziehungen der Kurse (``FileSystemFileRelationRegistryRepository``)."""
    kompetenzgraph_cache_path: Path
    """Beschleunigungs-Cache des Kompetenzgraphen (``FileSystemKompetenzGraphRepository``)."""


def config_dir_of(program_root: Path) -> Path:
    """Ordner der Einstellungsdateien eines Programmordners: ``<Programmordner>/config``."""
    return program_root / "config"


def build_settings_stores(program_root: Path, *, config_dir: Path | None = None) -> SettingsStores:
    """Baut die Stores über dem ``config``-Ordner von *program_root*.

    Args:
        program_root: Programmordner (von den Startskripten); bestimmt auch den
            Arbeitsbereich der relativ gespeicherten Pfade (:class:`WorkspacePaths`).
        config_dir: Abweichender Ordner für ``paths.json``, ``ui_preferences.json`` und
            ``logs/`` (Tests); Standard :func:`config_dir_of`. Gelesen wird erst beim
            ersten Zugriff, angelegt erst beim Speichern.
    """
    config_dir = config_dir or config_dir_of(program_root)
    ui_preferences = UiPreferencesStore(JsonSettingsDocument(config_dir / "ui_preferences.json"))
    return SettingsStores(
        ui_preferences=ui_preferences,
        path_values=PathValuesStore(
            JsonSettingsDocument(config_dir / "paths.json"),
            WorkspacePaths.for_program_root(program_root, STORAGE_FILE_QUERIES),
        ),
        app_state=AppStateStore(JsonSettingsDocument(config_dir / "logs" / "app_state_logs.json")),
        school_wide_cancellations=FileSchoolWideCancellationsStore(
            ui_preferences,
            default_path=default_store_path(),
            legacy_path=config_dir / STORE_FILE,
        ),
        daily_log_archive=FileDailyLogArchive(config_dir / "logs"),
        file_queries=STORAGE_FILE_QUERIES,
        file_relation_registry_path=config_dir / "file_relation_registry.json",
        kompetenzgraph_cache_path=config_dir / "kompetenzgraph_cache.json",
    )
