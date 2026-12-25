from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from kursplaner.core.domain.plan_table import PlanTableData
from kursplaner.core.domain.unterrichtsbesuch_policy import (
    UB_LESSON_KEY,
    UB_YAML_KEY_EINHEIT,
    build_ub_stem,
    ub_link_stem,
)
from kursplaner.core.domain.wiki_links import build_wiki_link
from kursplaner.core.ports.file_queries import FileQueries
from kursplaner.core.ports.repositories import LessonRepository, PlanRepository, UbRepository
from kursplaner.core.ports.storage_errors import UB_FOLDER_MISSING_MESSAGE
from kursplaner.core.usecases.lesson_transfer_usecase import LessonTransferUseCase
from kursplaner.core.usecases.plan_commands_usecase import SHIFT_FROM_CANCEL_ERROR, PlanCommandsUseCase
from kursplaner.core.usecases.ub_overview_builder import build_ub_overview_markdown


@dataclass(frozen=True)
class PasteConflictResolution:
    """Beschreibt die Konfliktauflösung für Paste Conflict Resolution.

    Die Instanz hält Benutzerentscheidung und optionale Zielzeile für den Konfliktfall.
    """

    proceed: bool
    error_message: str | None = None
    shadow_link: Path | None = None
    delete_link: Path | None = None


@dataclass(frozen=True)
class PasteExecutionPlan:
    """Beschreibt den Ausführungsplan für Paste Execution Plan.

    Die Instanz hält vorberechnete Schritte und Zielwerte für eine nachgelagerte Aktion.
    """

    target_path: Path
    relink_stem: str


@dataclass(frozen=True)
class PasteWriteResult:
    """Ergebnis eines vollständigen Paste-Write-Flows."""

    proceed: bool
    created_path: Path | None = None
    shadow_link: Path | None = None
    ub_path: Path | None = None
    overview_path: Path | None = None
    deleted_target_path: Path | None = None
    deleted_target_ub_path: Path | None = None
    deleted_target_overview_path: Path | None = None
    error_message: str | None = None


class PasteLessonUseCase:
    """Orchestriert den fachlichen Ablauf für Paste Lesson Use-Case.

    Die Klasse bündelt Anwendungslogik zwischen Domain-Regeln und Port-basiertem I/O.
    """

    def __init__(
        self,
        lesson_repo: LessonRepository,
        plan_repo: PlanRepository,
        plan_commands: PlanCommandsUseCase,
        lesson_transfer: LessonTransferUseCase,
        ub_repo: UbRepository,
        *,
        file_queries: FileQueries,
    ):
        """Initialisiert den Einfügeablauf für kopierte Stunden.

        Args:
            lesson_repo: Repository für Links und Stunden-YAML.
            plan_repo: Repository zum Persistieren der Planung.
            plan_commands: Planoperationen für Konfliktverschiebungen.
            lesson_transfer: Dateioperationen für Kopieren/Relinken.
            file_queries: Dateisystem-Abfragen (Port, Prinzip F Etappe B).
        """
        self.file_queries = file_queries
        self.lesson_repo = lesson_repo
        self.plan_repo = plan_repo
        self.plan_commands = plan_commands
        self.lesson_transfer = lesson_transfer
        self.ub_repo = ub_repo

    def _copy_linked_ub_for_created_lesson(
        self,
        *,
        table: PlanTableData,
        row_index: int,
        created_path: Path,
    ) -> tuple[Path | None, Path | None]:
        """Kopiert eine verknüpfte UB-Datei auf neues Datum/Einheit und aktualisiert die Verknüpfung."""
        lesson = self.lesson_repo.load_lesson_yaml(created_path)
        lesson_data = lesson.data if isinstance(lesson.data, dict) else {}
        source_ub_stem = ub_link_stem(lesson_data)
        if not source_ub_stem:
            return None, None

        source_ub_path = self.ub_repo.ub_markdown_path(source_ub_stem)
        if not self.file_queries.is_file(source_ub_path):
            lesson_data[UB_LESSON_KEY] = ""
            lesson.data = lesson_data
            self.lesson_repo.save_lesson_yaml(lesson)
            return None, None

        ub_yaml, ub_body = self.ub_repo.load_ub_markdown(source_ub_path)
        date_idx = {name.lower(): idx for idx, name in enumerate(table.headers)}.get("datum")
        date_text = ""
        if isinstance(date_idx, int) and date_idx < len(table.rows[row_index]):
            date_text = str(table.rows[row_index][date_idx]).strip()

        desired_stem = build_ub_stem(date_text)
        target_ub_path = self.ub_repo.unique_ub_markdown_path(desired_stem)

        ub_yaml = dict(ub_yaml)
        ub_yaml[UB_YAML_KEY_EINHEIT] = build_wiki_link(created_path.stem)

        self.ub_repo.save_ub_markdown(target_ub_path, ub_yaml, ub_body)  # Kopie: Body wörtlich

        lesson_data[UB_LESSON_KEY] = build_wiki_link(target_ub_path.stem)
        lesson.data = lesson_data
        self.lesson_repo.save_lesson_yaml(lesson)

        overview_markdown = build_ub_overview_markdown(self.ub_repo)
        overview_path = self.ub_repo.save_ub_overview(overview_markdown)
        return target_ub_path, overview_path

    def _cleanup_deleted_target_with_ub(
        self,
        *,
        table: PlanTableData,
        lesson_path: Path,
    ) -> tuple[Path | None, Path | None]:
        """Löscht bei Ziel-Delete optional die verknüpfte UB-Datei und synchronisiert die Übersicht."""
        if not self.file_queries.is_file(lesson_path):
            return None, None

        lesson = self.lesson_repo.load_lesson_yaml(lesson_path)
        lesson_data = lesson.data if isinstance(lesson.data, dict) else {}
        ub_stem = ub_link_stem(lesson_data)
        if not ub_stem:
            return None, None

        ub_path = self.ub_repo.ub_markdown_path(ub_stem)
        if self.file_queries.is_file(ub_path):
            self.ub_repo.delete_ub_markdown(ub_path)

        overview_markdown = build_ub_overview_markdown(self.ub_repo)
        overview_path = self.ub_repo.save_ub_overview(overview_markdown)
        return ub_path, overview_path

    def validate_source(self, copied: Path) -> None:
        """Prüft, ob die kopierte Quelldatei noch verfügbar ist.

        Args:
            copied: Pfad zur zuvor kopierten Stunden-Datei.
        """
        if not self.file_queries.is_file(copied):
            raise RuntimeError(f"Kopierte Datei fehlt:\n{copied}")

    def read_source_content(self, source: Path) -> str:
        """Liest den Inhalt einer kopierten Stunde für die Zwischenablage."""
        return self.lesson_transfer.read_lesson_content(source)

    def resolve_existing_target_link(self, table: PlanTableData, row_index: int) -> Path | None:
        """Liefert den aktuell verlinkten Zielpfad für den Paste-Konfliktdialog."""
        target_link = self.lesson_repo.resolve_row_link_path(table, row_index)
        if isinstance(target_link, Path) and self.file_queries.is_file(target_link):
            return target_link
        return None

    def resolve_conflict(
        self,
        table: PlanTableData,
        row_index: int,
        decision: str,
    ) -> PasteConflictResolution:
        """Löst Zielkonflikte beim Einfügen in eine bereits belegte Zeile auf.

        Args:
            table: Planungstabelle.
            row_index: Zielzeile für den Einfügevorgang.
            decision: Benutzerentscheidung (cancel/move/shadow/delete).

        Returns:
            Aufgelöste Konfliktstrategie für den weiteren Ablauf.
        """
        target_link = self.lesson_repo.resolve_row_link_path(table, row_index)
        if not (isinstance(target_link, Path) and self.file_queries.is_file(target_link)):
            return PasteConflictResolution(proceed=True)

        normalized = (decision or "cancel").strip().lower()
        if normalized == "cancel":
            return PasteConflictResolution(proceed=False)

        if normalized == "move":
            shifted = self.plan_commands.shift_existing_lessons_forward(table, start_row_index=row_index)
            if not shifted:
                return PasteConflictResolution(
                    proceed=False,
                    error_message=f"{SHIFT_FROM_CANCEL_ERROR} Bestehende Stunde wurde als Schattenstunde markiert.",
                    shadow_link=target_link,
                )
            return PasteConflictResolution(proceed=True)

        if normalized == "shadow":
            return PasteConflictResolution(proceed=True, shadow_link=target_link)

        if normalized == "delete":
            return PasteConflictResolution(proceed=True, delete_link=target_link)

        raise RuntimeError(f"Unbekannte Konfliktentscheidung: {decision}")

    def build_execution_plan(self, table: PlanTableData, suffix: str = ".md") -> PasteExecutionPlan:
        """Berechnet den konkreten Zielpfad und den neuen Link-Stem fürs Einfügen.

        Die Kopie bekommt einen neuen Zufallscode wie jede neue Einheit
        (`LessonTransferUseCase.new_pasted_lesson_path`).

        Args:
            table: Planungstabelle.
            suffix: Endung der kopierten Quelle (``.md``/``.ebw``).

        Returns:
            Ausführungsplan mit konfliktfreiem Zielpfad.
        """
        candidate = self.lesson_transfer.new_pasted_lesson_path(table, suffix)
        return PasteExecutionPlan(target_path=candidate, relink_stem=candidate.stem)

    def apply_paste(
        self,
        table: PlanTableData,
        row_index: int,
        target_path: Path,
        content: str,
        ub_copy_mode: str,
    ) -> tuple[Path, Path | None, Path | None]:
        """Schreibt die kopierte Stunde und verlinkt die Zielzeile auf den neuen Stem.

        Args:
            table: Planungstabelle.
            row_index: Zielzeile.
            target_path: Zielpfad der einzufügenden Datei.
            content: Inhalt der kopierten Quellstunde (Thema bleibt unverändert).
            ub_copy_mode: ``"copy"`` übernimmt den Unterrichtsbesuch, sonst wird er gelöst.
                ``"copy"`` nur für eine Quelle mit UB-Link anfordern: ohne eingestellten
                UB-Ordner bricht `execute` dann vor jedem Schreiben ab.

        Returns:
            Pfad der neu angelegten Stunden-Datei.
        """
        normalized_ub_mode = (ub_copy_mode or "none").strip().lower()
        created = self.lesson_transfer.write_pasted_lesson(
            target_path=target_path,
            content=content,
            clear_ub_link=normalized_ub_mode != "copy",
        )
        self.lesson_transfer.relink_row_to_stem(table, row_index, created.stem, preserve_alias=False)

        if normalized_ub_mode == "copy":
            ub_path, overview_path = self._copy_linked_ub_for_created_lesson(
                table=table,
                row_index=row_index,
                created_path=created,
            )
            return created, ub_path, overview_path

        return created, None, None

    def execute(
        self,
        *,
        table: PlanTableData,
        row_index: int,
        decision: str,
        allow_delete: bool,
        target_path: Path,
        content: str,
        ub_copy_mode: str = "none",
    ) -> PasteWriteResult:
        """Führt den vollständigen Paste-Write-Flow als eine Transaktion aus."""
        resolution = self.resolve_conflict(
            table=table,
            row_index=row_index,
            decision=decision,
        )

        if not resolution.proceed:
            return PasteWriteResult(
                proceed=False,
                shadow_link=resolution.shadow_link,
                error_message=resolution.error_message,
            )
        if (ub_copy_mode or "").strip().lower() == "copy" and not self.ub_repo.has_ub_folder():
            # Vor jedem Schreiben: ein UB lässt sich ohne UB-Ordner nicht mitkopieren.
            return PasteWriteResult(
                proceed=False,
                shadow_link=resolution.shadow_link,
                error_message=UB_FOLDER_MISSING_MESSAGE,
            )

        deleted_target_path: Path | None = None
        deleted_target_ub_path: Path | None = None
        deleted_target_overview_path: Path | None = None

        if isinstance(resolution.delete_link, Path):
            if not allow_delete:
                return PasteWriteResult(
                    proceed=False,
                    shadow_link=resolution.shadow_link,
                    error_message="Löschen wurde nicht bestätigt. Keine Änderung durchgeführt.",
                )
            deleted_target_path = resolution.delete_link
            deleted_target_ub_path, deleted_target_overview_path = self._cleanup_deleted_target_with_ub(
                table=table,
                lesson_path=resolution.delete_link,
            )
            self.lesson_transfer.delete_lesson_file(resolution.delete_link)

        created, ub_path, overview_path = self.apply_paste(
            table=table,
            row_index=row_index,
            target_path=target_path,
            content=content,
            ub_copy_mode=ub_copy_mode,
        )
        self.plan_repo.save_plan_table(table)

        return PasteWriteResult(
            proceed=True,
            created_path=created,
            shadow_link=resolution.shadow_link,
            ub_path=ub_path,
            overview_path=overview_path,
            deleted_target_path=deleted_target_path,
            deleted_target_ub_path=deleted_target_ub_path,
            deleted_target_overview_path=deleted_target_overview_path,
        )
