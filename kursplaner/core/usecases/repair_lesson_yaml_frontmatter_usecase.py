from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from kursplaner.core.domain.lesson_yaml_policy import (
    LessonType,
    canonicalize_lesson_yaml,
    normalize_stundentyp,
)
from kursplaner.core.domain.plan_table import LessonYamlData
from kursplaner.core.ports.file_queries import FileQueries
from kursplaner.core.ports.repositories import LessonRepository

REPAIR_KIND_CHOICES: tuple[LessonType, ...] = ("Unterricht", "LZK", "Hospitation")
"""Stundentypen, die „YAML-Kopf reparieren“ zur Auswahl anbietet (einzige Liste)."""


@dataclass(frozen=True)
class RepairLessonYamlFrontmatterResult:
    """Ergebnis der Frontmatter-Reparatur für eine Stunden-Datei."""

    lesson_path: Path
    stundentyp: LessonType


class RepairLessonYamlFrontmatterUseCase:
    """Macht eine Einheit mit fehlendem/unvollständigem YAML-Kopf wieder ladbar.

    Vorhandene Keys bleiben erhalten, fehlende Pflichtfelder bekommen die
    Typ-Defaults (`canonicalize_lesson_yaml`), der Body bleibt unverändert.
    Läuft als Aktion einer Fehler-Einheit (früher als Dialog beim Laden).
    """

    def __init__(self, lesson_repo: LessonRepository, *, file_queries: FileQueries):
        """Initialisiert den Reparatur-Use-Case mit Lesson-Repository-Port.

        Args:
            file_queries: Dateisystem-Abfragen (Port, Prinzip F Etappe B).
        """
        self.file_queries = file_queries
        self.lesson_repo = lesson_repo

    def existing_type(self, lesson_path: Path) -> LessonType | None:
        """Gültiger ``Stundentyp`` aus dem vorhandenen Kopf, sonst ``None``.

        Ist er gesetzt, braucht die Reparatur keine Rückfrage nach der Art.

        Args:
            lesson_path: Pfad der Einheit.

        Returns:
            Der kanonische Stundentyp oder ``None``.
        """
        raw = self.lesson_repo.load_partial_lesson_frontmatter(lesson_path).get("Stundentyp")
        try:
            return normalize_stundentyp(raw)
        except RuntimeError:
            return None

    def execute(self, *, lesson_path: Path, stundentyp: str | None = None) -> RepairLessonYamlFrontmatterResult:
        """Ergänzt fehlende Pflichtfelder bzw. einen ganz fehlenden YAML-Kopf.

        Args:
            lesson_path: Pfad der Einheit.
            stundentyp: Art für eine Datei ohne gültigen ``Stundentyp``; wird
                ignoriert, wenn der Kopf schon einen gültigen trägt.

        Returns:
            Pfad und verwendeter Stundentyp.

        Raises:
            RuntimeError: Datei fehlt, oder es ist weder ein gültiger
                vorhandener noch ein übergebener Stundentyp bekannt.
        """
        resolved = self.file_queries.real_path(lesson_path.expanduser())
        if not self.file_queries.is_file(resolved):
            raise RuntimeError(f"Stunden-Datei nicht gefunden: {resolved}")
        existing = self.lesson_repo.load_partial_lesson_frontmatter(resolved)
        resolved_type = self.existing_type(resolved) or normalize_stundentyp(stundentyp)
        data = canonicalize_lesson_yaml(
            {**existing, "Stundentyp": resolved_type},
            forced_type=resolved_type,
            source_label=str(resolved),
        )
        # Die einzige Stelle, die bewusst über einen ungültigen Kopf schreibt (Entscheidung 39).
        self.lesson_repo.save_lesson_yaml(LessonYamlData(lesson_path=resolved, data=data), repair_head=True)
        return RepairLessonYamlFrontmatterResult(lesson_path=resolved, stundentyp=resolved_type)
