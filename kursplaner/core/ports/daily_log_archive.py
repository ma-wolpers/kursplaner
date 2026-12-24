"""Port für das Tageslog-Archiv (ein JSON-Schnappschuss aller Kurse pro Kalendertag).

Der Kern (`DailyCourseLogUseCase`) baut nur den Inhalt; wo die Datei liegt und wie
sie geschrieben wird, entscheidet die Infrastruktur (``infrastructure/config``,
über ``bw_gui.files``). Fehler kommen als Port-Fehler (`core/ports/storage_errors`).
"""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Protocol


class DailyLogArchive(Protocol):
    """Ablage der Tageslogs: höchstens eine Datei pro Kalendertag, nie überschrieben."""

    def log_location(self, day: date) -> Path:
        """Pfad des Tageslogs für *day* (zur Anzeige im Ergebnis; ob er existiert, sagt `has_log`)."""
        ...

    def has_log(self, day: date) -> bool:
        """Ob für *day* schon ein Tageslog existiert.

        Raises:
            StorageError: Die Ablage ist nicht prüfbar.
        """
        ...

    def write_log(self, day: date, payload: dict[str, object]) -> None:
        """Schreibt das Tageslog für *day* atomar; ein vorhandenes bleibt unangetastet.

        Raises:
            StorageExistsError: Für *day* gibt es inzwischen schon ein Tageslog
                (z. B. eine zweite Programminstanz war schneller).
            StorageError: Schreiben ist gescheitert.
        """
        ...
