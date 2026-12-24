from __future__ import annotations

from pathlib import Path

from kursplaner.core.domain.file_relation_registry import (
    CourseFileRelations,
    FileRelationRegistrySnapshot,
    empty_relation_registry,
)
from kursplaner.infrastructure.storage import atomic_write_json, is_file, read_json_or_default, real_path


class FileSystemFileRelationRegistryRepository:
    """Persist file relation snapshots in one JSON file under config."""

    def __init__(self, registry_path: Path) -> None:
        """Bindet das Repository an seine Datei.

        Args:
            registry_path: JSON-Datei der Dateibeziehungen (``build_settings_stores``:
                ``config/file_relation_registry.json`` im Programmordner).
        """
        self._registry_path = registry_path

    def registry_path(self) -> Path:
        """Return the absolute registry file path."""
        return real_path(self._registry_path.expanduser())

    def load_snapshot(self) -> FileRelationRegistrySnapshot:
        """Load and deserialize the relation snapshot from disk."""
        path = self.registry_path()
        if not is_file(path):
            return empty_relation_registry()

        payload = read_json_or_default(path, None, tolerate=("missing", "unreadable", "invalid"))
        if not isinstance(payload, dict):
            return empty_relation_registry()

        version = int(payload.get("version", 1) or 1)
        generated_at = str(payload.get("generated_at", "") or "")
        courses_raw = payload.get("courses", [])
        if not isinstance(courses_raw, list):
            courses_raw = []

        courses: list[CourseFileRelations] = []
        for item in courses_raw:
            if not isinstance(item, dict):
                continue
            plan_text = str(item.get("course_plan_path", "")).strip()
            if not plan_text:
                continue
            lesson_paths_raw = item.get("lesson_paths", [])
            ub_paths_raw = item.get("ub_paths", [])
            sequence_paths_raw = item.get("sequence_paths", [])

            lesson_paths = tuple(
                sorted(
                    {
                        real_path(Path(str(path_text)).expanduser())
                        for path_text in lesson_paths_raw
                        if str(path_text).strip()
                    },
                    key=lambda value: str(value).lower(),
                )
            )
            ub_paths = tuple(
                sorted(
                    {
                        real_path(Path(str(path_text)).expanduser())
                        for path_text in ub_paths_raw
                        if str(path_text).strip()
                    },
                    key=lambda value: str(value).lower(),
                )
            )
            sequence_paths = tuple(
                sorted(
                    {
                        real_path(Path(str(path_text)).expanduser())
                        for path_text in sequence_paths_raw
                        if str(path_text).strip()
                    },
                    key=lambda value: str(value).lower(),
                )
            )

            courses.append(
                CourseFileRelations(
                    course_plan_path=real_path(Path(plan_text).expanduser()),
                    lesson_paths=lesson_paths,
                    ub_paths=ub_paths,
                    sequence_paths=sequence_paths,
                )
            )

        return FileRelationRegistrySnapshot(
            version=max(1, version),
            generated_at=generated_at,
            courses=tuple(sorted(courses, key=lambda item: str(item.course_plan_path).lower())),
        )

    def save_snapshot(self, snapshot: FileRelationRegistrySnapshot) -> None:
        """Persist one complete relation snapshot to disk."""
        payload = {
            "version": int(snapshot.version),
            "generated_at": str(snapshot.generated_at),
            "courses": [
                {
                    "course_plan_path": str(real_path(entry.course_plan_path.expanduser())),
                    "lesson_paths": [str(real_path(path.expanduser())) for path in entry.lesson_paths],
                    "ub_paths": [str(real_path(path.expanduser())) for path in entry.ub_paths],
                    "sequence_paths": [str(real_path(path.expanduser())) for path in entry.sequence_paths],
                }
                for entry in snapshot.courses
            ],
        }
        atomic_write_json(self.registry_path(), payload)
