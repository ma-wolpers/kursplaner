"""Abgleich des ``fehler``-Keys aller verlinkten Einheiten beim Kursladen.

Wunsch der Nutzerin (2026-12-06): Jede Einheitsdatei trägt die jeweils
aktuelle Fehlerbeschreibung im YAML-Key ``fehler``, beim Laden automatisch
geschrieben. Wie der Sequenz-Link-Abgleich (ARCHITEKTUR_KERN §41) läuft das als
eigener Schritt in `overview_controller.load_selected_table` nach dem
schreibfreien `LoadPlanDetailUseCase`; bei Änderungen lädt der Kurs neu.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from kursplaner.core.domain.day_column import DayColumn
from kursplaner.core.ports.file_queries import FileQueries
from kursplaner.core.ports.repositories import LessonRepository
from kursplaner.core.usecases.unit_load import unit_error_message

MAX_SYNC_ROUNDS = 2
"""Höchstzahl der Abgleiche je Datei und Kursladen.

Das Schreiben von ``fehler`` kann den Fehler einmal ändern: Eine Datei ohne
YAML-Kopf bekommt einen Kopf nur mit ``fehler`` und meldet danach fehlende
Pflichtfelder statt fehlendem Kopf. Nach dem zweiten Abgleich stimmen Datei
und Meldung überein; weitere Änderungen sind nicht möglich, weil ``fehler``
selbst nichts am Ladeergebnis ändert.
"""


@dataclass(frozen=True)
class SyncUnitErrorsResult:
    """Ergebnis des Abgleichs.

    Args:
        written: Dateien, deren ``fehler``-Key gesetzt, geändert oder entfernt wurde.
    """

    written: tuple[Path, ...] = ()


class SyncUnitErrorsUseCase:
    """Schreibt bzw. entfernt ``fehler`` in den verlinkten Einheiten eines Plans."""

    def __init__(self, lesson_repo: LessonRepository, *, file_queries: FileQueries):
        """Initialisiert den Abgleich mit dem Lesson-Repository-Port.

        Args:
            file_queries: Dateisystem-Abfragen (Port, Prinzip F Etappe B).
        """
        self.file_queries = file_queries
        self.lesson_repo = lesson_repo

    def _linked_files(self, day_columns: Sequence[DayColumn]) -> list[Path]:
        """Verwaltete, existierende Einheitsdateien ohne Duplikate in Planreihenfolge."""
        seen: set[Path] = set()
        files: list[Path] = []
        for day in day_columns:
            if not day.is_valid_unterricht_file or not isinstance(day.link, Path):
                continue
            resolved = self.file_queries.real_path(day.link)
            if resolved not in seen:
                seen.add(resolved)
                files.append(resolved)
        return files

    def _sync_file(self, path: Path) -> bool:
        """Gleicht eine Datei ab; ``True``, wenn geschrieben wurde.

        Ladbare Dateien verlieren einen veralteten ``fehler``; nicht ladbare
        bekommen die aktuelle Meldung (`unit_error_message`), höchstens
        `MAX_SYNC_ROUNDS`-mal.
        """
        written = False
        for _ in range(MAX_SYNC_ROUNDS):
            outcome = self.lesson_repo.load_lesson_outcome(path)
            if outcome.error is None:
                return self.lesson_repo.sync_unit_error(path, None) if outcome.stale_error_key else written
            if not self.lesson_repo.sync_unit_error(path, unit_error_message(outcome, path)):
                return written
            written = True
        return written

    def execute(self, day_columns: Sequence[DayColumn]) -> SyncUnitErrorsResult:
        """Gleicht alle verlinkten Einheiten des Plans ab.

        Geschrieben wird nur bei Änderung; ein stimmiger Kurs bleibt byte-genau.

        Args:
            day_columns: Spalten des gerade geladenen Plans.

        Returns:
            Die geänderten Dateien (leer = nichts zu tun, kein Neuladen nötig).
        """
        return SyncUnitErrorsResult(
            written=tuple(path for path in self._linked_files(day_columns) if self._sync_file(path))
        )
