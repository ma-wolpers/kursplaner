from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from kursplaner.core.domain.course_subject import normalize_course_subject
from kursplaner.core.domain.plan_table import COLUMN_DATUM, PlanTableData
from kursplaner.core.domain.unterrichtsbesuch_policy import (
    UB_DEVELOPMENT_FIELDS,
    UB_KIND_FACH,
    UB_KIND_PAEDAGOGIK,
    UB_LESSON_KEY,
    UB_YAML_KEY_BEREICH,
    UB_YAML_KEY_EINHEIT,
    UB_YAML_KEY_LANGENTWURF,
    build_ub_stem,
    normalize_ub_kinds,
    with_ub_observation_focus,
)
from kursplaner.core.domain.wiki_links import build_wiki_link
from kursplaner.core.ports.file_queries import FileQueries
from kursplaner.core.ports.repositories import LessonRepository, UbRepository
from kursplaner.core.ports.storage_errors import UB_FOLDER_MISSING_MESSAGE
from kursplaner.core.usecases.ub_files import existing_ub_path
from kursplaner.core.usecases.ub_markdown_sections import new_ub_body
from kursplaner.core.usecases.ub_overview_builder import build_ub_overview_markdown


@dataclass(frozen=True)
class MarkUnitAsUbResult:
    """Ergebnis des UB-Markierungs-Writeflows."""

    proceed: bool
    lesson_path: Path | None = None
    ub_path: Path | None = None
    overview_path: Path | None = None
    error_message: str | None = None


class MarkUnitAsUbUseCase:
    """Erstellt/aktualisiert UB-Markdowns und verknuepft die Einheit-YAML."""

    def __init__(self, lesson_repo: LessonRepository, ub_repo: UbRepository, *, file_queries: FileQueries):
        """Initialisiert den Use Case mit Port-basierten Repositoryabhaengigkeiten.

        Args:
            file_queries: Dateisystem-Abfragen (Port, Prinzip F Etappe B).
        """
        self.file_queries = file_queries
        self.lesson_repo = lesson_repo
        self.ub_repo = ub_repo

    def execute(
        self,
        *,
        table: PlanTableData,
        row_index: int,
        ub_kinds: list[str] | tuple[str, ...],
        langentwurf: bool,
        beobachtungsschwerpunkt: str,
    ) -> MarkUnitAsUbResult:
        """Fuehrt die UB-Markierung fuer genau eine Unterrichtseinheit aus.

        Die Jahrgangsstufe wird bewusst nicht hier entgegengenommen: sie wird
        beim Auswerten der Achievements live aus der `Stufe` des Kurses
        abgeleitet, zu dem die verlinkte Einheit gehoert (Single Source of
        Truth, siehe `QueryUbAchievementsUseCase`), statt sie redundant in der
        UB-Datei zu pflegen.
        """
        if row_index < 0 or row_index >= len(table.rows):
            return MarkUnitAsUbResult(proceed=False, error_message="Zeilenindex außerhalb der Planungstabelle.")
        if not self.ub_repo.has_ub_folder():
            return MarkUnitAsUbResult(proceed=False, error_message=UB_FOLDER_MISSING_MESSAGE)

        try:
            kinds = normalize_ub_kinds(list(ub_kinds))
        except ValueError as exc:
            return MarkUnitAsUbResult(proceed=False, error_message=str(exc))

        lesson_path = self.lesson_repo.resolve_row_link_path(table, row_index)
        if not isinstance(lesson_path, Path) or not self.file_queries.is_file(lesson_path):
            return MarkUnitAsUbResult(proceed=False, error_message="Keine verlinkte Einheit für die gewählte Zeile.")

        lesson = self.lesson_repo.load_lesson_yaml(lesson_path)
        lesson_data = lesson.data if isinstance(lesson.data, dict) else {}

        if str(lesson_data.get("Stundentyp", "")).strip() != "Unterricht":
            return MarkUnitAsUbResult(proceed=False, error_message="UB-Markierung ist nur für Unterricht erlaubt.")

        idx_datum = table.column_index(COLUMN_DATUM)
        date_text = table.rows[row_index][idx_datum] if idx_datum < len(table.rows[row_index]) else ""

        bereich: list[str] = []
        if UB_KIND_PAEDAGOGIK in kinds:
            bereich.append(UB_KIND_PAEDAGOGIK)
        if UB_KIND_FACH in kinds:
            course_subject = normalize_course_subject(str(table.metadata.get("Kursfach", "")))
            bereich.append(course_subject)

        ub_path = existing_ub_path(self.ub_repo, lesson_data, self.file_queries)
        if ub_path is None:
            desired_stem = build_ub_stem(date_text)
            ub_path = self.ub_repo.unique_ub_markdown_path(desired_stem)

        # Bestehende UB-Datei: Body wörtlich (Reflexion, eigener Text) und die
        # Entwicklungslisten aus dem Frontmatter behalten. Eine nicht lesbare Datei
        # wird nicht überschrieben – der Fehler geht an die Nutzerin.
        body = new_ub_body()
        existing_yaml: dict[str, object] = {}
        if self.file_queries.is_file(ub_path):
            existing_yaml, body = self.ub_repo.load_ub_markdown(ub_path)

        ub_yaml = with_ub_observation_focus(
            {
                **{field: existing_yaml[field] for field in UB_DEVELOPMENT_FIELDS if field in existing_yaml},
                UB_YAML_KEY_BEREICH: bereich,
                UB_YAML_KEY_LANGENTWURF: bool(langentwurf),
                UB_YAML_KEY_EINHEIT: build_wiki_link(lesson_path.stem),
            },
            beobachtungsschwerpunkt,
        )

        self.ub_repo.save_ub_markdown(ub_path, ub_yaml, body)

        lesson_data[UB_LESSON_KEY] = build_wiki_link(ub_path.stem)
        lesson.data = lesson_data
        self.lesson_repo.save_lesson_yaml(lesson)

        overview_markdown = build_ub_overview_markdown(self.ub_repo)
        overview_path = self.ub_repo.save_ub_overview(overview_markdown)

        return MarkUnitAsUbResult(
            proceed=True,
            lesson_path=lesson_path,
            ub_path=ub_path,
            overview_path=overview_path,
        )
