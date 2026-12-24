"""Tageslog-Archiv als JSON-Dateien unter ``config/logs`` (über ``bw_gui.files``)."""

from __future__ import annotations

from datetime import date
from pathlib import Path

from kursplaner.infrastructure.storage import OnExisting, atomic_write_json, file_entry

LOG_FILENAME_PREFIX = "daily_courses_"


class FileDailyLogArchive:
    """Implementiert `DailyLogArchive`: eine Datei ``daily_courses_<ISO-Datum>.json`` pro Tag.

    Format wie bisher: JSON mit ``indent=2``, ``ensure_ascii=False``, ohne
    abschließenden Zeilenumbruch. Der Ordner entsteht erst beim ersten Schreiben.
    """

    def __init__(self, log_dir: Path) -> None:
        """Merkt sich den Ablageordner.

        Args:
            log_dir: Ordner der Tageslogs (Standard ``<Programmordner>/config/logs``,
                gebaut von `build_settings_stores`).
        """
        self._log_dir = log_dir

    def log_location(self, day: date) -> Path:
        """Pfad ``<log_dir>/daily_courses_<YYYY-MM-DD>.json``."""
        return self._log_dir / f"{LOG_FILENAME_PREFIX}{day.isoformat()}.json"

    def has_log(self, day: date) -> bool:
        """Ob die Tagesdatei existiert (ein Ordner gleichen Namens zählt nicht).

        Raises:
            StorageError: Der Pfad existiert, ist aber nicht prüfbar.
        """
        entry = file_entry(self.log_location(day))
        return entry is not None and not entry.is_dir

    def write_log(self, day: date, payload: dict[str, object]) -> None:
        """Schreibt atomar mit ``REFUSE``: ein schon vorhandenes Tageslog wird nie ersetzt.

        Raises:
            StorageExistsError: Die Tagesdatei ist inzwischen vorhanden.
            StorageError: Schreiben ist gescheitert.
        """
        atomic_write_json(self.log_location(day), payload, on_existing=OnExisting.REFUSE)
