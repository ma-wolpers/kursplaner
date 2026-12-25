"""Eine Planzeile als Ausfall markieren – mit Entscheidung, was aus ihrer Einheit wird.

Wunsch der Nutzerin (2026-12-06): Beim Ausfall wird gefragt, ob die Einheit und
alle weiteren Unterrichtseinheiten einen Termin weiterrücken (`AusfallUnit.SHIFT`,
`PlanCommandsUseCase.plan_shift`: terminfeste bleiben stehen, Ende an der
nächsten Lücke). Steht im ausfallenden Termin eine LZK oder ein Unterrichtsbesuch,
wandert diese Einheit ausnahmsweise mit und bekommt eine automatische Warnung;
ein UB wird umdatiert (`ub_redating`).

Die anderen Wege: `KEEP` lässt die Einheit unverändert im Termin (nur der
Ausfall-Marker kommt dazu; früher wurde ihre YAML still in ``Stundentyp: Ausfall``
umgeschrieben und verlor Oberthema, Ziele und UB-Link), `DELETE` entfernt Link und
Datei – jetzt innerhalb derselben Schreibaktion, also mit Undo.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from kursplaner.core.domain.plan_row_payload import PayloadColumns, apply_moves
from kursplaner.core.domain.plan_table import COLUMN_DATUM, PlanTableData
from kursplaner.core.ports.file_queries import FileQueries
from kursplaner.core.ports.repositories import LessonFileRepository, LessonRepository, PlanRepository, UbRepository
from kursplaner.core.usecases.day_label_format import short_day_label
from kursplaner.core.usecases.plan_commands_usecase import SHIFT_FROM_CANCEL_ERROR, PlanCommandsUseCase
from kursplaner.core.usecases.ub_redating import redate_ub_of_unit, ub_files_of_unit
from kursplaner.core.usecases.unit_warnings_usecase import UnitWarningsUseCase

DATELESS_TARGET_TEXT = "eine Zeile ohne Datum"
"""Ziel in der automatischen Warnung, wenn die Einheit am Planende landet."""


class AusfallUnit(str, Enum):
    """Was beim Ausfall mit der Einheit des Termins geschieht."""

    KEEP = "keep"
    DELETE = "delete"
    SHIFT = "shift"


@dataclass(frozen=True)
class ConvertToAusfallResult:
    """Ergebnis der Ausfall-Markierung.

    Args:
        shadow_link: Im Ausfall behaltene Einheitsdatei (`KEEP`), sonst ``None``.
        moved_to_row: Neue Zeile der verschobenen Einheit (`SHIFT`), sonst ``None``.
        written: Zusätzlich geschriebene Dateien (neuer UB-Pfad) für den Undo-Nachher-Stand.
    """

    shadow_link: Path | None
    moved_to_row: int | None = None
    written: tuple[Path, ...] = ()


def shifted_warning_text(old_date: str, new_date: str) -> str:
    """Automatische Warnung einer wegen Ausfall verschobenen LZK bzw. eines verschobenen UB.

    Args:
        old_date: Datumszelle des ausfallenden Termins.
        new_date: Datumszelle des neuen Termins (leer = datumslose Zeile).

    Returns:
        z. B. ``"Wegen Ausfall am Mo 03.11. auf Do 06.11. verschoben – Termin prüfen"``.
    """
    target = short_day_label(new_date) or DATELESS_TARGET_TEXT
    return f"Wegen Ausfall am {short_day_label(old_date)} auf {target} verschoben – Termin prüfen"


class ConvertToAusfallUseCase:
    """Markiert eine Zeile als Ausfall und behandelt ihre Einheit nach `AusfallUnit`."""

    def __init__(
        self,
        plan_commands: PlanCommandsUseCase,
        lesson_repo: LessonRepository,
        plan_repo: PlanRepository,
        lesson_file_repo: LessonFileRepository,
        ub_repo: UbRepository,
        unit_warnings: UnitWarningsUseCase,
        *,
        file_queries: FileQueries,
    ):
        """Initialisiert den Ablauf mit Plan-Kommandos, Repositories und Warnungs-Use-Case.

        Args:
            file_queries: Dateisystem-Abfragen (Port, Prinzip F Etappe B).
        """
        self.file_queries = file_queries
        self.plan_commands = plan_commands
        self.lesson_repo = lesson_repo
        self.plan_repo = plan_repo
        self.lesson_file_repo = lesson_file_repo
        self.ub_repo = ub_repo
        self.unit_warnings = unit_warnings

    def _unit_file(self, table: PlanTableData, row_index: int) -> Path | None:
        link = self.lesson_repo.resolve_row_link_path(table, row_index)
        return link if isinstance(link, Path) and self.file_queries.is_file(link) else None

    def has_unit(self, table: PlanTableData, row_index: int) -> bool:
        """``True``, wenn der Termin eine Einheit trägt (Link oder geplantes Thema)."""
        return not PayloadColumns.of(table).read(table.rows[row_index]).is_empty

    def unit_is_pinned(self, table: PlanTableData, row_index: int) -> bool:
        """``True``, wenn die Einheit des Termins terminfest ist (wandert bei `SHIFT` mit Warnung)."""
        return self.plan_commands.is_pinned_row(table, row_index)

    def shift_count(self, table: PlanTableData, row_index: int) -> int:
        """Anzahl der Einheiten, die bei `SHIFT` einen Termin weiterrücken (für die Rückfrage)."""
        return len(self.plan_commands.plan_shift(table, row_index) or ())

    def paths_before(self, table: PlanTableData, row_index: int, unit: AusfallUnit) -> list[Path]:
        """Dateien, die `execute` mit *unit* ändern oder löschen kann (Undo-Vorher-Stand)."""
        link = self._unit_file(table, row_index)
        if link is None or unit is AusfallUnit.KEEP:
            return []
        if unit is AusfallUnit.DELETE:
            return [link]
        return [link, *ub_files_of_unit(self.lesson_repo, self.ub_repo, link, self.file_queries)]

    @staticmethod
    def _date(table: PlanTableData, row_index: int) -> str:
        idx = table.column_index_optional(COLUMN_DATUM)
        row = table.rows[row_index]
        return str(row[idx]).strip() if idx is not None and idx < len(row) else ""

    def _shift(self, table: PlanTableData, row_index: int) -> tuple[int, tuple[Path, ...]]:
        """Verschiebt die Einheit samt Folgenden; eine terminfeste bekommt Warnung (und UB-Umdatierung)."""
        link = self._unit_file(table, row_index)
        pinned = self.plan_commands.is_pinned_row(table, row_index)
        moves = self.plan_commands.plan_shift(table, row_index)
        if moves is None:
            raise RuntimeError(SHIFT_FROM_CANCEL_ERROR)
        old_date = self._date(table, row_index)
        apply_moves(table, moves, row_index)
        target_row = moves[-1][1] if moves else row_index
        if link is None or not pinned or self.lesson_repo.load_lesson_outcome(link).lesson is None:
            return target_row, ()
        new_date = self._date(table, target_row)
        self.unit_warnings.add(link, shifted_warning_text(old_date, new_date))
        ub_path = redate_ub_of_unit(
            lesson_repo=self.lesson_repo,
            ub_repo=self.ub_repo,
            lesson_path=link,
            date_text=new_date,
            queries=self.file_queries,
        )
        return target_row, (ub_path,) if ub_path is not None else ()

    def execute(
        self, table: PlanTableData, row_index: int, reason_text: str, *, unit: AusfallUnit = AusfallUnit.KEEP
    ) -> ConvertToAusfallResult:
        """Setzt den Ausfall-Marker und behandelt die Einheit des Termins.

        Args:
            table: Planungstabelle.
            row_index: Zielzeile.
            reason_text: Sichtbarer Ausfallgrund.
            unit: Was mit der Einheit geschieht (ohne Einheit ohne Wirkung).

        Returns:
            Ergebnis mit behaltener Datei, neuer Zeile bzw. geschriebenen Pfaden.

        Raises:
            RuntimeError: `SHIFT` ab einem Termin, der schon ein Ausfall ist.
        """
        link = self._unit_file(table, row_index)
        moved_to_row: int | None = None
        written: tuple[Path, ...] = ()
        if unit is AusfallUnit.SHIFT and self.has_unit(table, row_index):
            moved_to_row, written = self._shift(table, row_index)
        elif unit is AusfallUnit.DELETE and link is not None:
            self.plan_commands.clear_selected_lesson(table, row_index)
            self.lesson_file_repo.delete_file(link)

        self.plan_commands.convert_to_ausfall(table, row_index, reason_text)
        self.plan_repo.save_plan_table(table)
        shadow_link = link if unit is AusfallUnit.KEEP else None
        return ConvertToAusfallResult(shadow_link=shadow_link, moved_to_row=moved_to_row, written=written)
