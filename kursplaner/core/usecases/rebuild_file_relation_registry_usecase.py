from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from kursplaner.core.domain.file_relation_registry import (
    CourseFileRelations,
    FileRelationRegistrySnapshot,
    unique_sorted_paths,
    utc_timestamp,
)
from kursplaner.core.domain.sequence_planning import SEQUENCE_DIR_NAME, list_sequence_document_paths
from kursplaner.core.domain.unterrichtsbesuch_policy import ub_link_stem
from kursplaner.core.ports.file_queries import FileQueries
from kursplaner.core.ports.repositories import (
    FileRelationRegistryRepository,
    LessonRepository,
    PlanRepository,
    UbRepository,
)


@dataclass(frozen=True)
class RebuildFileRelationRegistryResult:
    """Summary information for one complete relation-registry rebuild run."""

    plan_count: int
    lesson_count: int
    ub_count: int
    sequence_count: int
    failed_plan_count: int


class RebuildFileRelationRegistryUseCase:
    """Rebuild the persistent file relation registry by scanning course plans."""

    def __init__(
        self,
        *,
        plan_repo: PlanRepository,
        lesson_repo: LessonRepository,
        relation_registry_repo: FileRelationRegistryRepository,
        ub_repo: UbRepository,
        file_queries: FileQueries,
    ):
        """Bindet die Repositories; UB-Pfade kommen aus dem eingestellten UB-Ordner (`UbRepository`).

        Args:
            file_queries: Dateisystem-Abfragen (Port, Prinzip F Etappe B).
        """
        self.file_queries = file_queries
        self._plan_repo = plan_repo
        self._lesson_repo = lesson_repo
        self._relation_registry_repo = relation_registry_repo
        self._ub_repo = ub_repo

    def _sequence_paths_for_plan(self, plan_markdown_path: Path) -> list[Path]:
        sequence_dir = plan_markdown_path.parent / SEQUENCE_DIR_NAME
        return [
            self.file_queries.real_path(path) for path in list_sequence_document_paths(sequence_dir, self.file_queries)
        ]

    def execute(self, base_dir: Path) -> RebuildFileRelationRegistryResult:
        """Scan all plans beneath ``base_dir`` and persist an updated registry snapshot."""
        resolved_base_dir = self.file_queries.real_path(base_dir.expanduser())
        plan_paths = self._plan_repo.list_plan_markdown_files(resolved_base_dir)

        relations: list[CourseFileRelations] = []
        lesson_count = 0
        ub_count = 0
        sequence_count = 0
        failed_plan_count = 0
        has_ub_folder = self._ub_repo.has_ub_folder()  # ohne UB-Ordner: keine UB-Pfade im Register

        for plan_path in plan_paths:
            try:
                table = self._plan_repo.load_plan_table(plan_path)
            except Exception:
                failed_plan_count += 1
                continue

            lesson_paths: list[Path] = []
            ub_paths: list[Path] = []
            for row_index in range(len(table.rows)):
                lesson_path = self._lesson_repo.resolve_row_link_path(table, row_index)
                if not isinstance(lesson_path, Path):
                    continue
                resolved_lesson_path = self.file_queries.real_path(lesson_path.expanduser())
                lesson_paths.append(resolved_lesson_path)

                try:
                    lesson_yaml = self._lesson_repo.load_lesson_yaml(resolved_lesson_path)
                except Exception:
                    continue

                ub_stem = ub_link_stem(lesson_yaml.data)
                if ub_stem and has_ub_folder:
                    ub_paths.append(self._ub_repo.ub_markdown_path(ub_stem))

            sequence_paths = self._sequence_paths_for_plan(table.markdown_path)

            dedup_lessons = unique_sorted_paths(lesson_paths, self.file_queries)
            dedup_ubs = unique_sorted_paths(ub_paths, self.file_queries)
            dedup_sequences = unique_sorted_paths(sequence_paths, self.file_queries)

            lesson_count += len(dedup_lessons)
            ub_count += len(dedup_ubs)
            sequence_count += len(dedup_sequences)

            relations.append(
                CourseFileRelations(
                    course_plan_path=self.file_queries.real_path(table.markdown_path.expanduser()),
                    lesson_paths=dedup_lessons,
                    ub_paths=dedup_ubs,
                    sequence_paths=dedup_sequences,
                )
            )

        snapshot = FileRelationRegistrySnapshot(
            version=1,
            generated_at=utc_timestamp(),
            courses=tuple(sorted(relations, key=lambda item: str(item.course_plan_path).lower())),
        )
        self._relation_registry_repo.save_snapshot(snapshot)

        return RebuildFileRelationRegistryResult(
            plan_count=len(relations),
            lesson_count=lesson_count,
            ub_count=ub_count,
            sequence_count=sequence_count,
            failed_plan_count=failed_plan_count,
        )
