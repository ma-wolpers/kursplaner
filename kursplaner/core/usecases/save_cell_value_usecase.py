from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from kursplaner.core.domain.day_column import DayColumn
from kursplaner.core.domain.lesson_yaml_policy import OBSERVATION_FOCUS_KEY
from kursplaner.core.domain.list_cell_text import parse_list_cell
from kursplaner.core.domain.oberthema_values import OBERTHEMA_KEY
from kursplaner.core.domain.plan_table import PlanTableData
from kursplaner.core.domain.unterrichtsbesuch_policy import UB_DEVELOPMENT_FIELDS
from kursplaner.core.domain.wiki_links import build_dataview_lesson_link
from kursplaner.core.ports.file_queries import FileQueries
from kursplaner.core.ports.repositories import PlanRepository
from kursplaner.core.ports.storage_errors import UbFolderMissingError
from kursplaner.core.usecases.lesson_edit_usecase import LessonEditUseCase
from kursplaner.core.usecases.lesson_transfer_usecase import LessonTransferUseCase
from kursplaner.core.usecases.row_display_mode_usecase import RowDisplayModeUseCase, RowFilterSettings
from kursplaner.core.usecases.save_oberthema_cell import save_oberthema_cell
from kursplaner.core.usecases.sync_ub_development_focus_usecase import SyncUbDevelopmentFocusUseCase


@dataclass(frozen=True)
class SaveCellValueResult:
    """Ergebnis des Save-Flows für eine editierte Grid-Zelle."""

    proceed: bool
    lesson_path: Path | None = None
    error_message: str | None = None


@dataclass(frozen=True)
class SaveCellEditPlan:
    """Fachliche Vorabplanung des Speicherns: geparste Listeneinträge bei Listenfeldern."""

    list_entries: list[str] | None


@dataclass(frozen=True)
class SaveCellRuntimeContext:
    """Laufzeitkontext inkl. fachlicher Editierbarkeit einer Grid-Zelle."""

    proceed: bool
    row_index: int | None
    lesson_path: Path | None
    message_kind: str | None
    message_title: str | None
    message_text: str | None


class SaveCellValueUseCase:
    """Persistiert Zelländerungen für Plan-/Lesson-Felder als ein Write-Flow."""

    def __init__(
        self,
        lesson_edit: LessonEditUseCase,
        plan_repo: PlanRepository,
        lesson_transfer: LessonTransferUseCase,
        row_display_mode_usecase: RowDisplayModeUseCase,
        sync_ub_development_focus_usecase: SyncUbDevelopmentFocusUseCase | None = None,
        *,
        file_queries: FileQueries,
    ):
        """Initialisiert den Save-Flow mit Edit-, Transfer- und Persistenzabhängigkeiten.

        Args:
            file_queries: Dateisystem-Abfragen (Port, Prinzip F Etappe B).
        """
        self.file_queries = file_queries
        self.lesson_edit = lesson_edit
        self.plan_repo = plan_repo
        self.lesson_transfer = lesson_transfer
        self.row_display_mode_usecase = row_display_mode_usecase
        self.sync_ub_development_focus_usecase = sync_ub_development_focus_usecase

    @staticmethod
    def _keyword_match(text: str, keywords: list[str]) -> bool:
        """Prüft case-insensitiv, ob eines der Keywords im Text vorkommt."""
        lowered = text.lower()
        return any(keyword.lower() in lowered for keyword in keywords)

    def _compose_inhalt_value(self, table: PlanTableData, row_index: int, value: str) -> str:
        """Persistiert manuelle Inhalts-Edits der Haupttabelle linkstabil.

        Enthält die Eingabe bereits einen eigenen Link (`[[...]]` oder eine
        eigene Dataview-Inline-Query, erkennbar am `` `= `` -Präfix), wird sie
        unverändert übernommen. Andernfalls: existiert für die Zeile bereits
        eine verlinkte Einheit, wird der getippte Text verworfen und immer der
        kanonische Dataview-Link (`build_dataview_lesson_link`) neu gebaut —
        seit Umstellung auf Dataview-Links gibt es kein Alias-Konzept mehr
        (die Anzeige kommt live aus dem `Stundenthema`-YAML-Feld), daher kann
        freier Text hier keinen eigenen Anzeigenamen mehr setzen. Nutzer-
        bestätigtes Verhalten.

        Args:
            table: Planungstabelle.
            row_index: Zielzeile.
            value: Roher, vom Nutzer eingegebener Zellwert.

        Returns:
            Der zu speichernde `Inhalt`-Zellwert.
        """
        raw = str(value or "").strip()
        if ("[[" in raw and "]]" in raw) or raw.startswith("`="):
            return raw

        link = self.lesson_transfer.resolve_existing_link(table, row_index)
        if not isinstance(link, Path):
            return raw

        return build_dataview_lesson_link(link.stem) or raw

    def build_edit_plan(
        self,
        *,
        table: PlanTableData,
        row_index: int,
        field_key: str,
        value: str,
        lesson_path: Path,
    ) -> SaveCellEditPlan:
        """Ermittelt fachliche Vorabdaten für den Zell-Speicherfluss."""
        list_entries: list[str] | None = None
        if field_key in self.row_display_mode_usecase.list_like_fields():
            list_entries = parse_list_cell(value)

        return SaveCellEditPlan(list_entries=list_entries)

    def build_runtime_context(
        self,
        *,
        field_key: str,
        day: DayColumn,
        row_filter_settings: RowFilterSettings | None = None,
    ) -> SaveCellRuntimeContext:
        """Prüft fachliche Editierbarkeit und liefert Laufzeitdaten für den Save-Flow."""
        if field_key in {"datum", "stunden", "startzeit", "inhalt", "thema/ausfall", "Ausfallgrund"}:
            return SaveCellRuntimeContext(
                proceed=False,
                row_index=None,
                lesson_path=None,
                message_kind=None,
                message_title=None,
                message_text=None,
            )

        if not self.row_display_mode_usecase.field_is_relevant_for_day(field_key, day, row_filter_settings):
            return SaveCellRuntimeContext(
                proceed=False,
                row_index=None,
                lesson_path=None,
                message_kind=None,
                message_title=None,
                message_text=None,
            )

        link_obj = day.link
        row_index = day.row_index
        has_known_lesson = self.row_display_mode_usecase.is_linked_day(day)
        if not has_known_lesson:
            if field_key == OBERTHEMA_KEY:
                return SaveCellRuntimeContext(
                    proceed=True,
                    row_index=row_index,
                    lesson_path=None,
                    message_kind=None,
                    message_title=None,
                    message_text=None,
                )
            return SaveCellRuntimeContext(
                proceed=False,
                row_index=row_index,
                lesson_path=None,
                message_kind="info",
                message_title="Bearbeitung gesperrt",
                message_text=(
                    "Diese Spalte hat keine bekannte Stunden-Markdown.\n"
                    "Nutze 'Stunde erstellen' oder 'Markdown finden'."
                ),
            )

        lesson_path = link_obj if isinstance(link_obj, Path) else None
        if not isinstance(lesson_path, Path) or not self.file_queries.exists(lesson_path):
            return SaveCellRuntimeContext(
                proceed=False,
                row_index=row_index,
                lesson_path=None,
                message_kind="error",
                message_title="Speichern fehlgeschlagen",
                message_text=(
                    "Keine bekannte Stunden-Markdown für diese Spalte.\n"
                    "Nutze 'Stunde erstellen' oder 'Markdown finden'."
                ),
            )

        return SaveCellRuntimeContext(
            proceed=True,
            row_index=row_index,
            lesson_path=lesson_path,
            message_kind=None,
            message_title=None,
            message_text=None,
        )

    def execute(
        self,
        *,
        table: PlanTableData,
        row_index: int,
        field_key: str,
        value: str,
        lesson_path: Path | None,
        list_entries: list[str] | None,
        allow_yaml_save: bool,
    ) -> SaveCellValueResult:
        """Führt den Speichern-Flow für eine einzelne Zelle aus."""
        self.lesson_edit.validate_table(table)

        if field_key == "inhalt":
            self.lesson_edit.set_content_value(table, row_index, self._compose_inhalt_value(table, row_index, value))
            self.plan_repo.save_plan_table(table)
            return SaveCellValueResult(proceed=True, lesson_path=lesson_path)

        if field_key == OBERTHEMA_KEY:
            outcome = save_oberthema_cell(
                plan_repo=self.plan_repo,
                lesson_edit=self.lesson_edit,
                table=table,
                row_index=row_index,
                raw_value=value,
                entries=parse_list_cell(value),
                lesson_path=lesson_path,
                allow_yaml_save=allow_yaml_save,
            )
            if outcome is not None:
                return SaveCellValueResult(outcome.proceed, outcome.lesson_path, outcome.error_message)

        if lesson_path is None:
            return SaveCellValueResult(
                proceed=False,
                error_message=f"Keine verknüpfte Stunden-Datei für das Feld '{field_key}'.",
            )

        if not allow_yaml_save:
            return SaveCellValueResult(
                proceed=False,
                error_message=f"Speichern des Felds '{field_key}' in der Stunden-YAML abgebrochen.",
            )

        ub_sync = self.sync_ub_development_focus_usecase
        if field_key in UB_DEVELOPMENT_FIELDS or (
            field_key == OBSERVATION_FOCUS_KEY
            and ub_sync is not None
            and ub_sync.observation_focus_from_ub(lesson_path)
        ):
            return self._save_to_ub_file(
                table=table, field_key=field_key, value=value, lesson_path=lesson_path, list_entries=list_entries
            )

        self.lesson_edit.set_lesson_field(
            lesson_path,
            field_key,
            value,
            list_entries=list_entries,
        )

        return SaveCellValueResult(proceed=True, lesson_path=lesson_path)

    def _save_to_ub_file(
        self,
        *,
        table: PlanTableData,
        field_key: str,
        value: str,
        lesson_path: Path,
        list_entries: list[str] | None,
    ) -> SaveCellValueResult:
        """Schreibt eine Grid-Zelle in die UB-Datei der Einheit statt in die Stunden-YAML.

        Entwicklungslisten (``Baustellen``/``Ressourcen``) gehen als Liste,
        ``Beobachtungsschwerpunkte`` einer Einheit mit UB als Text an
        `SyncUbDevelopmentFocusUseCase`.

        Args:
            table: Planungstabelle.
            field_key: Grid-Feld.
            value: Roher Zelltext.
            lesson_path: Stunden-Datei mit ``Unterrichtsbesuch``-Link.
            list_entries: Bereits geparste Listeneinträge, falls vorhanden.

        Returns:
            Erfolg oder eine Fehlermeldung (Sync fehlt, keine UB-Datei).
        """
        ub_sync = self.sync_ub_development_focus_usecase
        if ub_sync is None:
            return SaveCellValueResult(proceed=False, error_message="UB-Synchronisierung ist nicht verfügbar.")

        try:
            if field_key == OBSERVATION_FOCUS_KEY:
                saved = ub_sync.save_observation_focus(lesson_path=lesson_path, text=value)
            else:
                saved = ub_sync.save_list(
                    lesson_path=lesson_path,
                    field=field_key,
                    entries=list_entries if list_entries is not None else parse_list_cell(value),
                )
        except UbFolderMissingError as exc:
            return SaveCellValueResult(proceed=False, error_message=str(exc))
        if not saved:
            return SaveCellValueResult(
                proceed=False,
                error_message="UB-Synchronisierung fehlgeschlagen: keine verknüpfte UB-Datei für diese Einheit.",
            )
        return SaveCellValueResult(proceed=True, lesson_path=lesson_path)
