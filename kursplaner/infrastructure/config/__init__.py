"""Einstellungsdateien des Kursplaners über ``bw_gui.files``.

:func:`build_settings_stores` ist die einzige Stelle, die Dateinamen und Orte der
Einstellungsdateien kennt; ``adapters/bootstrap/wiring.py`` und die Werkzeuge unter
``tools/`` bauen ihre Stores darüber.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from kursplaner.core.config.app_state_store import AppStateStore
from kursplaner.core.config.path_store import PathValuesStore
from kursplaner.core.config.settings import SCRIPT_DIR
from kursplaner.core.config.ui_preferences_store import UiPreferencesStore
from kursplaner.infrastructure.config.daily_log_archive import FileDailyLogArchive
from kursplaner.infrastructure.config.json_settings_document import JsonSettingsDocument
from kursplaner.infrastructure.config.school_wide_cancellations_store import (
    STORE_FILE,
    FileSchoolWideCancellationsStore,
    default_store_path,
)

__all__ = ["SettingsStores", "build_settings_stores", "default_config_dir"]


@dataclass(frozen=True)
class SettingsStores:
    """Alle Stores über den Dateien unter ``config/`` eines Programmordners (Einstellungen, Logs)."""

    ui_preferences: UiPreferencesStore
    path_values: PathValuesStore
    app_state: AppStateStore
    school_wide_cancellations: FileSchoolWideCancellationsStore
    daily_log_archive: FileDailyLogArchive


def default_config_dir() -> Path:
    """Ordner der Einstellungsdateien: ``<Programmordner>/config``."""
    return SCRIPT_DIR / "config"


def build_settings_stores(config_dir: Path | None = None) -> SettingsStores:
    """Baut die Stores über *config_dir*.

    Args:
        config_dir: Ordner mit ``paths.json``, ``ui_preferences.json`` und ``logs/``;
            Standard :func:`default_config_dir`. Gelesen wird erst beim ersten Zugriff,
            angelegt erst beim Speichern.
    """
    config_dir = config_dir or default_config_dir()
    ui_preferences = UiPreferencesStore(JsonSettingsDocument(config_dir / "ui_preferences.json"))
    return SettingsStores(
        ui_preferences=ui_preferences,
        path_values=PathValuesStore(JsonSettingsDocument(config_dir / "paths.json")),
        app_state=AppStateStore(JsonSettingsDocument(config_dir / "logs" / "app_state_logs.json")),
        school_wide_cancellations=FileSchoolWideCancellationsStore(
            ui_preferences,
            default_path=default_store_path(),
            legacy_path=config_dir / STORE_FILE,
        ),
        daily_log_archive=FileDailyLogArchive(config_dir / "logs"),
    )
