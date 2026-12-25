from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from kursplaner.core.config.path_store import infer_obsidian_vault_root
from kursplaner.core.domain.day_column import DayColumn
from kursplaner.core.domain.expected_horizon_files import existing_horizon_file, resolve_horizon_link
from kursplaner.core.domain.plan_table import LessonYamlData, PlanTableData
from kursplaner.core.ports.file_queries import FileQueries
from kursplaner.core.ports.repositories import LessonRepository
from kursplaner.core.ports.storage_errors import StorageMissingError


@dataclass(frozen=True)
class CleanupLzkExpectedHorizonLinksResult:
    """Reports cleanup actions for missing KH files and invalid timestamps."""

    cleared_links: int
    repaired_timestamps: int


class CleanupLzkExpectedHorizonLinksUseCase:
    """Removes stale LZK KH links and repairs malformed creation timestamps."""

    def __init__(self, *, lesson_repo: LessonRepository, file_queries: FileQueries) -> None:
        self.file_queries = file_queries
        self._lesson_repo = lesson_repo

    @staticmethod
    def _parse_created_at(value: object) -> datetime | None:
        text = str(value or "").strip()
        if not text:
            return None
        try:
            if text.endswith("Z"):
                text = f"{text[:-1]}+00:00"
            return datetime.fromisoformat(text)
        except ValueError:
            return None

    def _iso_from_mtime(self, path: Path) -> str:
        """Änderungszeit von *path* als ISO-Zeitstempel (Sekunden, lokale Zone).

        Raises:
            StorageMissingError: *path* ist inzwischen verschwunden.
            StorageError: *path* ist nicht prüfbar.
        """
        mtime_ns = self.file_queries.mtime_ns(path)
        if mtime_ns is None:
            raise StorageMissingError(f"Datei fehlt: {path}")
        dt = datetime.fromtimestamp(mtime_ns / 1_000_000_000).astimezone()
        return dt.replace(microsecond=0).isoformat(timespec="seconds")

    def execute(
        self,
        *,
        table: PlanTableData,
        day_columns: list[DayColumn],
    ) -> CleanupLzkExpectedHorizonLinksResult:
        course_dir = self.file_queries.real_path(table.markdown_path.parent)
        vault_root = infer_obsidian_vault_root(course_dir, self.file_queries)
        cleared_links = 0
        repaired_timestamps = 0

        for day in day_columns:
            if not day.is_lzk():
                continue

            lesson_path = day.link
            if not isinstance(lesson_path, Path) or not self.file_queries.is_file(lesson_path):
                continue

            lesson = self._lesson_repo.load_lesson_yaml(lesson_path)
            yaml_data = dict(lesson.data) if isinstance(lesson.data, dict) else {}
            changed = False

            raw_link = str(yaml_data.get("Kompetenzhorizont", "") or "").strip()
            markdown_path = resolve_horizon_link(raw_link, course_dir=course_dir, vault_root=vault_root)
            if raw_link and markdown_path is None:
                # Pfad-Link ohne bekannte Vault-Wurzel: nicht prüfbar, also nicht löschen.
                continue
            # KH-Instanz existiert, wenn ihre .md oder .pdf daliegt (reiner PDF-Export möglich).
            existing = (
                existing_horizon_file(markdown_path, self.file_queries) if isinstance(markdown_path, Path) else None
            )

            if raw_link and existing is None:
                yaml_data["Kompetenzhorizont"] = ""
                yaml_data["created_at"] = ""
                cleared_links += 1
                changed = True
            elif existing is not None:
                created_at = yaml_data.get("created_at", "")
                if self._parse_created_at(created_at) is None:
                    yaml_data["created_at"] = self._iso_from_mtime(existing)
                    repaired_timestamps += 1
                    changed = True

            if changed:
                self._lesson_repo.save_lesson_yaml(LessonYamlData(lesson_path=lesson_path, data=yaml_data))

        return CleanupLzkExpectedHorizonLinksResult(
            cleared_links=cleared_links,
            repaired_timestamps=repaired_timestamps,
        )
