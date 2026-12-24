"""Kleiner App-Zustand des Kursplaners (``config/logs/app_state_logs.json``).

Heute nur das Datum des zuletzt geschriebenen Tageslogs. Gelesen und geschrieben wird
über den Port :class:`~kursplaner.core.ports.settings_document.SettingsDocument`.
"""

from __future__ import annotations

from datetime import date

from kursplaner.core.ports.settings_document import SettingsDocument

LAST_DAILY_LOG_DATE_KEY = "last_daily_log_date"


class AppStateStore:
    """Liest und schreibt den App-Status; nur String-Schlüssel mit String-Werten zählen."""

    def __init__(self, document: SettingsDocument) -> None:
        """Bindet den Store an sein Dokument."""
        self._document = document

    def _load_state(self) -> dict[str, str]:
        """Der gespeicherte Status ohne Einträge, die nicht ``str: str`` sind."""
        return {key: value for key, value in self._document.load().items() if isinstance(value, str)}

    def load_last_daily_log_date(self) -> date | None:
        """Datum des letzten Tageslogs oder ``None`` (fehlt oder kein ISO-Datum)."""
        raw = self._load_state().get(LAST_DAILY_LOG_DATE_KEY, "").strip()
        if not raw:
            return None
        try:
            return date.fromisoformat(raw)
        except ValueError:
            return None

    def save_last_daily_log_date(self, value: date) -> None:
        """Persistiert das Datum des zuletzt erstellten Tageslogs (andere Einträge bleiben)."""
        state = self._load_state()
        state[LAST_DAILY_LOG_DATE_KEY] = value.isoformat()
        self._document.save(dict(state))
