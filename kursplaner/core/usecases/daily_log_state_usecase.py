from __future__ import annotations

from datetime import date

from kursplaner.core.config.app_state_store import AppStateStore


class DailyLogStateUseCase:
    """Kapselt den persistierten Tageszustand für Daily-Logs."""

    def __init__(self, app_state: AppStateStore) -> None:
        """Bindet den Use Case an den App-Status-Store aus der Composition-Root."""
        self._app_state = app_state

    def last_logged_day(self) -> date | None:
        """Liefert das zuletzt protokollierte Datum oder `None`."""
        return self._app_state.load_last_daily_log_date()

    def should_log_for_day(self, day: date) -> bool:
        """Prüft, ob für das gegebene Datum ein neues Log erforderlich ist."""
        last = self.last_logged_day()
        return last != day

    def mark_logged(self, day: date) -> None:
        """Markiert das gegebene Datum als erfolgreich protokolliert."""
        self._app_state.save_last_daily_log_date(day)
