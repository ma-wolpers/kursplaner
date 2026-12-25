from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from kursplaner.core.domain.day_column import DayColumn
from kursplaner.core.domain.plan_table import COLUMN_DATUM, PlanTableData
from kursplaner.core.ports.file_queries import FileQueries
from kursplaner.core.ports.repositories import LessonRepository, PlanRepository, UbRepository
from kursplaner.core.usecases.plan_commands_usecase import PlanCommandsUseCase
from kursplaner.core.usecases.ub_redating import redate_ub_of_unit, ub_files_of_unit


@dataclass(frozen=True)
class MoveColumnsPlan:
    """Fachliche Vorabplanung für das Verschieben einer ausgewählten Spalte."""

    partner_index: int
    row_a: int
    row_b: int


@dataclass(frozen=True)
class MoveColumnsResult:
    """Ergebnisobjekt für das Verschieben zweier Einheiten."""

    proceed: bool
    error_message: str | None = None
    ub_paths: tuple[Path, ...] = ()


class MoveSelectedColumnsUseCase:
    """Tauscht zwei Inhalte in der Planung und persistiert die Änderung."""

    def __init__(
        self,
        plan_repo: PlanRepository,
        plan_commands: PlanCommandsUseCase,
        lesson_repo: LessonRepository,
        ub_repo: UbRepository,
        *,
        file_queries: FileQueries,
    ):
        """Initialisiert Move-Use-Case mit Tauschlogik, Planpersistenz und UB-Umdatierung.

        Args:
            file_queries: Dateisystem-Abfragen (Port, Prinzip F Etappe B).
        """
        self.file_queries = file_queries
        self.plan_repo = plan_repo
        self.plan_commands = plan_commands
        self.lesson_repo = lesson_repo
        self.ub_repo = ub_repo

    def _unit_paths(self, table: PlanTableData, rows: tuple[int, ...]) -> list[tuple[int, Path]]:
        """Verlinkte, existierende Einheitsdateien der Zeilen *rows*."""
        found = []
        for row in rows:
            link = self.lesson_repo.resolve_row_link_path(table, row)
            if isinstance(link, Path) and self.file_queries.is_file(link):
                found.append((row, link))
        return found

    def ub_paths_before(self, table: PlanTableData, row_a: int, row_b: int) -> tuple[Path, ...]:
        """UB-Dateien, Übersicht und Einheiten, die der Tausch umdatieren kann (Vorher-Stand für Undo)."""
        return tuple(
            path
            for _row, link in self._unit_paths(table, (row_a, row_b))
            for path in ub_files_of_unit(self.lesson_repo, self.ub_repo, link, self.file_queries)
        )

    def _redate_ubs(self, table: PlanTableData, rows: tuple[int, ...]) -> tuple[Path, ...]:
        """Datiert die UB-Dateien der Einheiten in *rows* auf deren neuen Termin um."""
        idx_datum = table.column_index_optional(COLUMN_DATUM)
        written: list[Path] = []
        for row, link in self._unit_paths(table, rows):
            date_text = table.rows[row][idx_datum] if idx_datum is not None else ""
            ub_path = redate_ub_of_unit(
                lesson_repo=self.lesson_repo,
                ub_repo=self.ub_repo,
                lesson_path=link,
                date_text=date_text,
                queries=self.file_queries,
            )
            if ub_path is not None:
                written.append(ub_path)
        return tuple(written)

    @staticmethod
    def _validate_row_index(table: PlanTableData, row_index: int) -> bool:
        return 0 <= row_index < len(table.rows)

    def execute(self, table: PlanTableData, row_a: int, row_b: int) -> MoveColumnsResult:
        """Führt den inhaltlichen Tausch zweier Zeilen aus und speichert die Planung.

        Invariante:
        - Nur die Spalte `Inhalt` der beiden Zielzeilen wird getauscht.
        - Die verlinkten Stunden-Dateien behalten ihren Dateinamen (Zufallscode);
          es wird nur getauscht, welche Datei mit welcher Zeile verlinkt ist.
        - Die geänderte Planung ist persistiert.
        - UB-Dateien der getauschten Einheiten tragen danach das neue Datum
          (`ub_redating`); ihre Pfade stehen in `MoveColumnsResult.ub_paths`.
        """
        if not self._validate_row_index(table, row_a) or not self._validate_row_index(table, row_b):
            return MoveColumnsResult(proceed=False, error_message="Verschieben abgebrochen: Ungültige Zeilenauswahl.")
        if row_a == row_b:
            return MoveColumnsResult(proceed=True)

        self.plan_commands.swap_contents(table, row_a, row_b)
        self.plan_repo.save_plan_table(table)
        return MoveColumnsResult(proceed=True, ub_paths=self._redate_ubs(table, (row_a, row_b)))

    def find_swap_partner(self, day_columns: list[DayColumn], start_index: int, direction: int) -> int | None:
        """Sucht die nächste verschiebbare Spalte in gegebener Bewegungsrichtung."""
        probe = start_index + direction
        while 0 <= probe < len(day_columns):
            if not day_columns[probe].is_cancel():
                return probe
            probe += direction
        return None

    def build_move_plan(
        self,
        day_columns: list[DayColumn],
        selected_index: int,
        direction: int,
    ) -> MoveColumnsPlan | None:
        """Ermittelt Partner- und Zielzeilen für den Move-Write-Flow."""
        partner_index = self.find_swap_partner(day_columns, selected_index, direction)
        if partner_index is None:
            return None
        row_a = day_columns[selected_index].row_index
        row_b = day_columns[partner_index].row_index
        return MoveColumnsPlan(
            partner_index=partner_index,
            row_a=row_a,
            row_b=row_b,
        )
