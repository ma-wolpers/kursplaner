from __future__ import annotations

from pathlib import Path

from kursplaner.core.domain.course_lifecycle import is_archived_course_path
from kursplaner.core.domain.models import LessonOverviewItem, ListLessonsResult
from kursplaner.core.domain.warning_marker import warning_text
from kursplaner.core.domain.yaml_registry import parse_stufe
from kursplaner.core.ports.file_queries import FileQueries
from kursplaner.core.ports.repositories import PlanRepository
from kursplaner.core.usecases.plan_overview_query_usecase import PlanOverviewQueryUseCase

NOT_LOADED_TOPIC = warning_text("nicht geladen")
"""Kursliste: „nächstes Thema“ eines Kurses, dessen Plan nicht geladen werden konnte."""


class ListLessonsUseCase:
    """Lädt Unterrichtsübersicht robust und markiert fehlerhafte Einträge.

    Der Use Case verwirft fehlerhafte Pläne nicht mehr, sondern liefert sie als
    markierbare Overview-Items mit `load_error` zurück.
    """

    def __init__(
        self, plan_repo: PlanRepository, plan_overview_query: PlanOverviewQueryUseCase, *, file_queries: FileQueries
    ):
        """Initialisiert den Übersicht-Use-Case mit injizierter Query-Abhängigkeit.

        Args:
            plan_repo: Port für Zugriff auf verfügbare Plan-Markdown-Dateien.
            plan_overview_query: Read-Use-Case zur Berechnung der Kennzahlen je Plan.
            file_queries: Dateisystem-Abfragen (Port, Prinzip F Etappe B).
        """
        self.file_queries = file_queries
        self.plan_repo = plan_repo
        self.plan_overview_query = plan_overview_query

    def execute(self, base_dir: Path) -> ListLessonsResult:
        """Erzeugt die linke Unterrichtsübersicht inkl. nicht-fataler Lesewarnungen.

        Auch bei Fehlern einzelner Unterrichtsdateien wird der Rest vollständig
        geladen; fehlerhafte Einträge bleiben sichtbar und erhalten Markertext.
        """
        if not self.file_queries.is_dir(base_dir):
            return ListLessonsResult(lessons=[], warnings=[])

        items: list[LessonOverviewItem] = []
        warnings: list[str] = []
        for markdown in self.plan_repo.list_plan_markdown_files(base_dir):
            is_archived = is_archived_course_path(markdown, base_dir, self.file_queries)
            try:
                table = self.plan_repo.load_plan_table(markdown)
            except Exception as exc:
                detail = f"{markdown.name}: {exc}"
                warnings.append(detail)
                items.append(
                    LessonOverviewItem(
                        folder_name=markdown.parent.name,
                        folder_path=markdown.parent,
                        markdown_path=markdown,
                        next_topic=NOT_LOADED_TOPIC,
                        remaining_hours=0,
                        next_lzk="—",
                        next_ub="",
                        next_unit="—",
                        days_until_next_unit=None,
                        has_upcoming_unit=False,
                        has_any_dated_unit=False,
                        is_archived=is_archived,
                        load_error=str(exc),
                    )
                )
                continue

            markdown = table.markdown_path
            folder_path = markdown.parent
            folder_name = folder_path.name

            try:
                (
                    next_topic,
                    remaining_hours,
                    next_lzk,
                    next_ub,
                    next_unit,
                    days_until_next_unit,
                    has_upcoming_unit,
                    has_any_dated_unit,
                ) = self.plan_overview_query.summarize_plan(table)
            except Exception as exc:
                detail = f"{markdown.name}: {exc}"
                warnings.append(detail)
                items.append(
                    LessonOverviewItem(
                        folder_name=folder_name,
                        folder_path=folder_path,
                        markdown_path=markdown,
                        next_topic=NOT_LOADED_TOPIC,
                        remaining_hours=0,
                        next_lzk="—",
                        next_ub="",
                        next_unit="—",
                        days_until_next_unit=None,
                        has_upcoming_unit=False,
                        has_any_dated_unit=False,
                        is_archived=is_archived,
                        load_error=str(exc),
                    )
                )
                continue

            items.append(
                LessonOverviewItem(
                    folder_name=folder_name,
                    folder_path=folder_path,
                    markdown_path=markdown,
                    next_topic=next_topic,
                    remaining_hours=remaining_hours,
                    next_lzk=next_lzk,
                    next_ub=next_ub,
                    next_unit=next_unit,
                    days_until_next_unit=days_until_next_unit,
                    has_upcoming_unit=has_upcoming_unit,
                    has_any_dated_unit=has_any_dated_unit,
                    is_archived=is_archived,
                    load_error=None,
                    grade_level=parse_stufe(table.metadata.get("Stufe")),
                )
            )

        return ListLessonsResult(lessons=items, warnings=warnings)
