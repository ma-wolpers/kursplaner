from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

from kursplaner.core.config.workspace_paths import WorkspacePaths
from kursplaner.core.domain.day_column import DayColumn
from kursplaner.core.domain.lesson_yaml_policy import LIST_FIELDS
from kursplaner.core.domain.plan_table import PlanTableData, parse_plan_row_date, read_yaml_oberthema
from kursplaner.core.domain.wiki_links import wiki_link_display_text
from kursplaner.core.ports.daily_log_archive import DailyLogArchive
from kursplaner.core.ports.file_queries import FileQueries
from kursplaner.core.ports.repositories import LessonRepository, PlanRepository
from kursplaner.core.ports.storage_errors import StorageExistsError


@dataclass(frozen=True)
class DailyCourseLogResult:
    """Ergebnis eines Daily-Course-Log-Exports."""

    export_day: date
    log_path: Path
    created: bool
    course_count: int
    unit_count: int


class DailyCourseLogUseCase:
    """Erzeugt pro Kalendertag einen JSON-Snapshot aller aktuellen Kurse."""

    _FIELDS: tuple[str, ...] = (
        "datum",
        "stunden",
        "inhalt",
        "Stundenthema",
        "Oberthema",
        "Stundenziel",
        "Kompetenzen",
        "Material",
        "Kompetenzhorizont",
        "Inhaltsübersicht",
        "Vertretungsmaterial",
        "Beobachtungsschwerpunkte",
    )
    # Ziel-/Kompetenzeinträge können Netz-Links `[[ID|Titel]]` sein; der Log trägt
    # wie beim Oberthema den Anzeigetext.
    _LINK_DISPLAY_FIELDS: frozenset[str] = frozenset({"Stundenziel", "Kompetenzen"})

    def __init__(
        self,
        plan_repo: PlanRepository,
        lesson_repo: LessonRepository,
        archive: DailyLogArchive,
        workspace: WorkspacePaths,
        *,
        file_queries: FileQueries,
    ):
        """Initialisiert den Use Case mit Port-basierten Repositories.

        Args:
            plan_repo: Liefert die Pläne des Unterrichtsordners.
            lesson_repo: Liefert die Einheiten-Daten.
            archive: Ablage der Tageslogs (eine Datei pro Tag, nie überschrieben).
            workspace: Bezug der im Log relativ gespeicherten Pfade.
            file_queries: Dateisystem-Abfragen (Port, Prinzip F Etappe B).
        """
        self.file_queries = file_queries
        self.plan_repo = plan_repo
        self.lesson_repo = lesson_repo
        self._archive = archive
        self._workspace = workspace

    @staticmethod
    def _normalize_value(value: object) -> str | list[str]:
        if isinstance(value, list):
            result: list[str] = []
            for item in value:
                text = str(item).strip()
                if text:
                    result.append(text)
            return result
        if value is None:
            return ""
        return str(value).strip()

    @staticmethod
    def _status_for_unit(day: DayColumn) -> str:
        """Status einer Einheit = ihre Terminart (`DayColumn.lesson_kind`).

        Ferien tragen weiterhin den Status ``"ausfall"`` (kein eigener
        Statuswert, um das bestehende JSON-Format kompatibel zu halten);
        ihre Ferien-Eigenschaft steht separat im Feld ``is_ferien`` (siehe
        :meth:`_units_for_table`).
        """
        return day.lesson_kind()

    @classmethod
    def _cells_for_unit(cls, day: DayColumn) -> dict[str, str | list[str]]:
        yaml_data = day.yaml
        cells: dict[str, str | list[str]] = {
            "datum": day.datum.strip(),
            "stunden": str(day.stunden()),
            "inhalt": day.inhalt.strip(),
        }
        for field in cls._FIELDS:
            if field in {"datum", "stunden", "inhalt", "thema/ausfall"}:
                continue
            if field == "Oberthema":
                # Darf bewusst als Wiki-Link gespeichert sein (Obsidian-
                # Verlinkung); der Tageslog-Export soll den entschlüsselten
                # Anzeigetext tragen, siehe `plan_table.read_yaml_oberthema`.
                cells[field] = read_yaml_oberthema(yaml_data, day.group_name)
                continue
            value = cls._normalize_value(yaml_data.get(field, [] if field in LIST_FIELDS else ""))
            if field in cls._LINK_DISPLAY_FIELDS:
                value = (
                    [wiki_link_display_text(item) for item in value]
                    if isinstance(value, list)
                    else wiki_link_display_text(value)
                )
            cells[field] = value
        return cells

    def _units_for_table(self, table: PlanTableData, export_day: date) -> list[dict[str, object]]:
        day_columns: list[DayColumn] = []
        try:
            from kursplaner.core.usecases.load_plan_detail_usecase import LoadPlanDetailUseCase

            day_columns = LoadPlanDetailUseCase(
                self.plan_repo, self.lesson_repo, file_queries=self.file_queries
            ).build_day_columns(table)
        except Exception:
            return []

        units: list[dict[str, object]] = []
        for day in day_columns:
            unit_day = parse_plan_row_date(day.datum)
            if unit_day is None or unit_day < export_day:
                continue

            hours = day.stunden()
            cells = self._cells_for_unit(day)
            hour_entries = [
                {
                    "hour_index": index,
                    "cells": dict(cells),
                }
                for index in range(1, hours + 1)
            ]

            link_path = day.link
            units.append(
                {
                    "row_index": day.row_index,
                    "status": self._status_for_unit(day),
                    "is_ferien": day.is_ferien(),
                    "cells": cells,
                    "link_path": (self._workspace.serialize(link_path) if isinstance(link_path, Path) else ""),
                    "hour_entries": hour_entries,
                }
            )

        return units

    def _safe_relative(self, path: Path, base_dir: Path) -> str:
        try:
            return str(self.file_queries.real_path(path).relative_to(self.file_queries.real_path(base_dir)))
        except Exception:
            return str(path)

    def _build_payload(self, unterricht_dir: Path, export_day: date) -> tuple[dict[str, object], int, int]:
        courses: list[dict[str, object]] = []
        course_count = 0
        unit_count = 0

        tables = self.plan_repo.load_plan_tables(unterricht_dir)
        for table in tables:
            units = self._units_for_table(table, export_day)
            if not units:
                continue
            course_count += 1
            unit_count += len(units)
            courses.append(
                {
                    "plan_path": self._safe_relative(table.markdown_path, unterricht_dir),
                    "metadata": {key: str(value) for key, value in table.metadata.items() if isinstance(key, str)},
                    "units": units,
                }
            )

        payload: dict[str, object] = {
            "export_date": export_day.isoformat(),
            "created_at": datetime.now().isoformat(timespec="seconds"),
            "source_unterricht_dir": self._workspace.serialize(unterricht_dir),
            "courses": courses,
        }
        return payload, course_count, unit_count

    def export_for_day(self, unterricht_dir: Path, export_day: date | None = None) -> DailyCourseLogResult:
        """Schreibt das Tageslog für den gegebenen Unterrichtsordner, höchstens einmal pro Tag.

        Gibt es für den Tag schon ein Tageslog (vorher geprüft oder beim Schreiben von
        einer zweiten Instanz überholt), bleibt es unangetastet: ``created=False``.

        Raises:
            StorageError: Prüfen oder Schreiben der Ablage ist gescheitert.
        """
        day = export_day or date.today()
        log_path = self._archive.log_location(day)
        not_created = DailyCourseLogResult(
            export_day=day, log_path=log_path, created=False, course_count=0, unit_count=0
        )
        if self._archive.has_log(day):
            return not_created

        payload, course_count, unit_count = self._build_payload(unterricht_dir=unterricht_dir, export_day=day)
        try:
            self._archive.write_log(day, payload)
        except StorageExistsError:
            return not_created

        return DailyCourseLogResult(
            export_day=day,
            log_path=log_path,
            created=True,
            course_count=course_count,
            unit_count=unit_count,
        )
