from __future__ import annotations

from dataclasses import replace

from kursplaner.core.domain.plan_row_payload import PayloadColumns
from kursplaner.core.domain.plan_table import PlanTableData
from kursplaner.core.ports.repositories import PlanRepository
from kursplaner.core.usecases.plan_commands_usecase import PlanCommandsUseCase


class RestoreSelectedFromCancelUseCase:
    """Hebt eine Ausfall-Markierung auf und persistiert die Planänderung."""

    def __init__(self, plan_repo: PlanRepository, plan_commands: PlanCommandsUseCase):
        """Initialisiert Use Case mit Rücksetzlogik und Planpersistenz."""
        self.plan_repo = plan_repo
        self.plan_commands = plan_commands

    def pull_preview(self, table: PlanTableData, row_index: int) -> int:
        """Wie viele Einheiten nach der Rücknahme nachrücken könnten (ohne zu schreiben).

        Gerechnet auf einer Kopie, weil der Termin erst ohne Ausfall-Marker frei
        ist. Trägt die Zeile noch eine Einheit (im Ausfall behalten), rückt nichts nach.
        """
        probe = replace(table, rows=[list(row) for row in table.rows])
        self.plan_commands.restore_from_cancel(probe, row_index)
        if not PayloadColumns.of(probe).read(probe.rows[row_index]).is_empty:
            return 0
        return len(self.plan_commands.plan_pull(probe, row_index))

    def execute(self, table: PlanTableData, row_index: int, *, pull_following: bool = False) -> None:
        """Setzt den Inhalt der Zielzeile zurück und speichert die Planung.

        Args:
            table: Planungstabelle.
            row_index: Zeile des Ausfalls.
            pull_following: Die folgenden beweglichen Einheiten rücken in den
                wieder freien Termin vor (wie beim Löschen, `pull_following_lessons`).
        """
        self.plan_commands.restore_from_cancel(table, row_index)
        if pull_following and PayloadColumns.of(table).read(table.rows[row_index]).is_empty:
            self.plan_commands.pull_following_lessons(table, row_index)
        self.plan_repo.save_plan_table(table)
