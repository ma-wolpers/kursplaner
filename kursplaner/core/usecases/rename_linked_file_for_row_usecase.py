from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from kursplaner.core.domain.plan_table import PlanTableData, sanitize_hour_title
from kursplaner.core.ports.file_queries import FileQueries
from kursplaner.core.ports.repositories import LessonRepository, PlanRepository, UbRepository
from kursplaner.core.ports.storage_errors import UbFolderMissingError
from kursplaner.core.usecases.lesson_transfer_usecase import LessonTransferUseCase
from kursplaner.core.usecases.ub_redating import redate_ub_of_unit, ub_files_of_unit


@dataclass(frozen=True)
class RenameLinkedFileResult:
    """Ergebnis des Umbenennens einer verlinkten Stunden-Datei."""

    proceed: bool
    target_path: Path | None = None
    error_message: str | None = None


class RenameLinkedFileForRowUseCase:
    """Benennt eine verlinkte Stunde um, aktualisiert den Link und persistiert die Planung."""

    def __init__(
        self,
        plan_repo: PlanRepository,
        lesson_transfer: LessonTransferUseCase,
        lesson_repo: LessonRepository | None = None,
        ub_repo: UbRepository | None = None,
        *,
        file_queries: FileQueries,
    ):
        """Initialisiert Rename-Use-Case mit Transfer- und Persistenzabhängigkeiten.

        Args:
            file_queries: Dateisystem-Abfragen (Port, Prinzip F Etappe B).
        """
        self.file_queries = file_queries
        self.plan_repo = plan_repo
        self.lesson_transfer = lesson_transfer
        self.lesson_repo = lesson_repo
        self.ub_repo = ub_repo

    @staticmethod
    def _row_date_text(table: PlanTableData, row_index: int) -> str:
        header_map = {name.lower(): idx for idx, name in enumerate(table.headers)}
        idx_datum = header_map.get("datum", 0)
        if not (0 <= row_index < len(table.rows)):
            return ""
        row = table.rows[row_index]
        if not (0 <= idx_datum < len(row)):
            return ""
        return str(row[idx_datum]).strip()

    def _sync_ub_after_lesson_rename(self, *, table: PlanTableData, row_index: int, lesson_path: Path) -> None:
        """Gleicht UB-Datei und Verweise nach dem Umbenennen an (`ub_redating.redate_ub_of_unit`)."""
        if self.lesson_repo is None or self.ub_repo is None:
            return
        redate_ub_of_unit(
            lesson_repo=self.lesson_repo,
            ub_repo=self.ub_repo,
            lesson_path=lesson_path,
            date_text=self._row_date_text(table, row_index),
            queries=self.file_queries,
        )

    def execute(
        self,
        *,
        table: PlanTableData,
        row_index: int,
        desired_stem: str,
        allow_rename: bool,
        allow_plan_save: bool,
        allow_conflict_suffix: bool = True,
        preserve_alias: bool = True,
    ) -> RenameLinkedFileResult:
        """Führt den vollständigen Rename-Write-Flow für eine Tabellenzeile aus."""
        link = self.lesson_transfer.resolve_existing_link(table, row_index)
        if not isinstance(link, Path) or not self.file_queries.is_file(link):
            return RenameLinkedFileResult(proceed=True, target_path=None)

        if allow_conflict_suffix:
            target = self.lesson_transfer.compute_rename_target(table, link, desired_stem)
        else:
            normalized_stem = sanitize_hour_title(desired_stem)
            if not normalized_stem:
                target = link
            else:
                target = link.with_name(f"{normalized_stem}{link.suffix or '.md'}")
                reserved = self.lesson_transfer.stems_reserved_for_rename(table, link)
                taken_elsewhere = normalized_stem.casefold() in reserved
                if taken_elsewhere or (
                    self.file_queries.exists(target)
                    and self.file_queries.real_path(target) != self.file_queries.real_path(link)
                ):
                    return RenameLinkedFileResult(
                        proceed=False,
                        error_message=(f"Verschieben abgebrochen: Zielname existiert bereits:\n{target.name}"),
                    )

        if self.lesson_repo is not None and self.ub_repo is not None:
            try:  # vor dem Umbenennen: die UB-Datei muss mitziehen können
                ub_files_of_unit(self.lesson_repo, self.ub_repo, link, self.file_queries)
            except UbFolderMissingError as exc:
                return RenameLinkedFileResult(proceed=False, error_message=str(exc))

        if self.file_queries.real_path(target) != self.file_queries.real_path(link):
            if not allow_rename:
                return RenameLinkedFileResult(
                    proceed=False,
                    error_message="Umbenennen abgebrochen.",
                )
            target = self.lesson_transfer.rename_lesson_file(link, target)

        self.lesson_transfer.relink_row_to_stem(table, row_index, target.stem, preserve_alias=preserve_alias)
        self._sync_ub_after_lesson_rename(table=table, row_index=row_index, lesson_path=target)
        if not allow_plan_save:
            return RenameLinkedFileResult(proceed=True, target_path=target)

        self.plan_repo.save_plan_table(table)
        return RenameLinkedFileResult(proceed=True, target_path=target)
