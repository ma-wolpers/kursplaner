from __future__ import annotations

import logging
from collections.abc import Sequence
from pathlib import Path

from kursplaner.core.domain.frontmatter_entry import set_frontmatter_scalar
from kursplaner.core.domain.plan_table import LessonYamlData, PlanTableData
from kursplaner.core.domain.unit_status import UNIT_ERROR_KEY
from kursplaner.core.ports.repositories import LessonLoadOutcome
from kursplaner.core.ports.storage_errors import StorageError
from kursplaner.infrastructure.repositories.file_signature import file_signature
from kursplaner.infrastructure.repositories.markdown_section_files import read_body_section, write_body_section
from kursplaner.infrastructure.repositories.plan_table_file_repository import (
    create_linked_lesson_file,
    get_row_link_path,
    load_linked_lesson,
    load_partial_lesson_frontmatter,
    load_raw_linked_lesson_frontmatter,
    managed_lesson_stems,
    new_lesson_path,
    save_linked_lesson_yaml,
)
from kursplaner.infrastructure.storage import atomic_write_text, is_file, read_text, real_path

_LOGGER = logging.getLogger(__name__)

LOAD_ERRORS: tuple[type[Exception], ...] = (StorageError, RuntimeError, TypeError, ValueError)
"""Ausnahmen, die eine Einheit „nicht ladbar“ machen (kein UTF-8 meldet die Fassade als ``StorageError``).

Einzige Liste dieser Regel: `load_lesson_outcome` und damit der Plan, der
Batch-Lader und die Kursübersicht entscheiden darüber gleich.
"""


def _read_text_or_empty(path: Path) -> str:
    """Dateitext für die Rohtext-Anzeige; leer, wenn auch das Lesen scheitert."""
    try:
        return read_text(path)
    except StorageError:
        return ""


class FileSystemLessonRepository:
    """Dateibasierte Operationen für verlinkte Stunden-Dateien.

    Hält einen instanzgebundenen `(mtime_ns, size)`-gekeyten Cache geparster
    YAML-Daten (`_lesson_yaml_cache`) — ergänzt das Einzelzeilen-Patching in
    `LoadPlanDetailUseCase.build_day_columns_incremental()` für Fälle, in
    denen trotzdem ein vollständiger Neu-Einlesevorgang nötig ist (initiales
    Laden eines Plans, expliziter Reload nach externer Änderung, UB-
    Entwicklungslisten-Links). Der Cache ist ausschließlich eine Performance-
    Optimierung, nie Quelle der Wahrheit: jeder Lesevorgang vergleicht die
    aktuelle Datei-Signatur gegen die beim letzten Cache-Eintrag gemerkte und
    liest bei Abweichung (externe Änderung erkannt) frisch von der Platte.
    Wird als Singleton in `adapters/bootstrap/wiring.py` erzeugt und lebt für
    die gesamte App-Laufzeit — der Cache ist deshalb kein Modul-Global,
    sondern Instanzzustand (sauber testbar, keine Cross-Test-Verschmutzung).
    """

    def __init__(self) -> None:
        """Initialisiert das Repository mit einem leeren Lesson-YAML-Cache."""
        self._lesson_yaml_cache: dict[Path, tuple[tuple[int, int], LessonYamlData, bool]] = {}

    def resolve_row_link_path(self, table: PlanTableData, row_index: int) -> Path | None:
        """Liest den verlinkten Stunden-Dateipfad für eine Planzeile."""
        return get_row_link_path(table, row_index)

    def load_lesson_yaml(self, path: Path) -> LessonYamlData:
        """Lädt YAML-Daten einer verlinkten Stunden-Datei, gecacht nach Datei-Signatur.

        Liest nur dann tatsächlich von der Platte, wenn kein Cache-Eintrag für
        diesen (aufgelösten) Pfad existiert oder sich `(mtime_ns, size)` seit
        dem letzten Eintrag geändert hat — deckt sowohl eigene Schreibvorgänge
        (siehe `save_lesson_yaml()`/`write_lesson_section()`, die den
        Eintrag explizit verwerfen) als auch externe Änderungen ab (Datei von
        außerhalb der App verändert, z. B. direkt in Obsidian oder durch ein
        Sync-Tool — die Signatur weicht dann beim nächsten Aufruf ab, ganz
        ohne dass die App das selbst mitbekommen haben muss).
        """
        return self._load_cached(path)[0]

    def _load_cached(self, path: Path) -> tuple[LessonYamlData, bool]:
        """Gemeinsamer Cache-Weg von `load_lesson_yaml` und `load_lesson_outcome`.

        Returns:
            Daten und ``True`` bei veraltetem ``fehler``-Key (`load_linked_lesson`).
        """
        resolved = real_path(path)
        try:
            signature = file_signature(resolved)
        except StorageError:
            self._lesson_yaml_cache.pop(resolved, None)
            return load_linked_lesson(path)

        cached = self._lesson_yaml_cache.get(resolved)
        if cached is not None and cached[0] == signature:
            return cached[1], cached[2]

        lesson, stale_error_key = load_linked_lesson(path)
        self._lesson_yaml_cache[resolved] = (signature, lesson, stale_error_key)
        return lesson, stale_error_key

    def load_lesson_outcome(self, path: Path) -> LessonLoadOutcome:
        """Lädt tolerant: Fehler aus `LOAD_ERRORS` kommen als Ergebnis samt Rohtext zurück."""
        try:
            lesson, stale_error_key = self._load_cached(path)
        except LOAD_ERRORS as exc:
            return LessonLoadOutcome(lesson=None, error=exc, raw_text=_read_text_or_empty(path))
        return LessonLoadOutcome(lesson=lesson, stale_error_key=stale_error_key)

    def sync_unit_error(self, path: Path, message: str | None) -> bool:
        """Setzt bzw. entfernt nur die ``fehler``-Zeile; schreibt nur bei Änderung.

        Ein nicht geschlossener YAML-Kopf bleibt unberührt. Lese- und
        Schreibfehler werden geloggt (Anzeige im Plan genügt), nicht ausgelöst.
        """
        try:
            text = read_text(path)
            updated = set_frontmatter_scalar(text, UNIT_ERROR_KEY, message)
            if updated is None or updated == text:
                return False
            atomic_write_text(path, updated, encoding="utf-8")
        except (StorageError, ValueError) as exc:
            _LOGGER.warning("unit_error.sync failed", extra={"path": str(path), "error": str(exc)})
            return False
        self._lesson_yaml_cache.pop(real_path(path), None)
        _LOGGER.info("unit_error.sync written", extra={"path": str(path), "cleared": message is None})
        return True

    def load_partial_lesson_frontmatter(self, path: Path) -> dict[str, object]:
        """Vorhandene Keys ohne Pflichtfeld-Prüfung (`plan_table_file_repository.load_partial_lesson_frontmatter`)."""
        return load_partial_lesson_frontmatter(path)

    def load_lessons_for_rows(self, table: PlanTableData, row_indices: list[int]) -> dict[int, LessonYamlData]:
        """Lädt YAML-Daten für mehrere Zeilen, dedupliziert nach Dateipfad.

        Nicht ladbare Einheiten (`LOAD_ERRORS`) fehlen im Ergebnis wie leere
        Zeilen: Kursübersicht, LZK-Nummer und Oberthema-Vorbelegung laufen so
        auch mit einer Fehler-Einheit im Plan weiter.
        """
        loaded_by_row: dict[int, LessonYamlData] = {}
        loaded_by_path: dict[Path, LessonYamlData | None] = {}

        for row_index in row_indices:
            link_path = get_row_link_path(table, row_index)
            if not (isinstance(link_path, Path) and is_file(link_path)):
                continue

            resolved = real_path(link_path)
            if resolved not in loaded_by_path:
                loaded_by_path[resolved] = self.load_lesson_outcome(resolved).lesson
            lesson = loaded_by_path[resolved]
            if lesson is not None:
                loaded_by_row[row_index] = lesson

        return loaded_by_row

    def load_lessons_for_all_rows(self, table: PlanTableData) -> dict[int, LessonYamlData]:
        """Lädt YAML-Daten für alle Zeilen einer Planungstabelle."""
        return self.load_lessons_for_rows(table, list(range(len(table.rows))))

    def load_raw_lesson_frontmatter(self, path: Path) -> dict[str, object]:
        """Lädt das geparste, nicht kanonisierte Frontmatter (ungecacht, immer frisch)."""
        return load_raw_linked_lesson_frontmatter(path)

    def save_lesson_yaml(
        self, lesson: LessonYamlData, *, repair_oberthema: bool = False, repair_head: bool = False
    ) -> None:
        """Persistiert YAML-Daten in die verlinkte Stunden-Datei.

        Verwirft den Cache-Eintrag explizit statt sich auf eine unterschiedliche
        Signatur nach dem Schreiben zu verlassen — sofort korrekt statt von der
        `mtime`-Aufloesung des Dateisystems abhaengig. Die Schreib-Invarianten
        für Oberthema und Kopf prüft `save_linked_lesson_yaml` (``repair_oberthema``
        bzw. ``repair_head`` nur bei ausdrücklicher Korrektur).
        """
        save_linked_lesson_yaml(lesson, repair_oberthema=repair_oberthema, repair_head=repair_head)
        self._lesson_yaml_cache.pop(real_path(lesson.lesson_path), None)

    def create_linked_lesson_file(
        self,
        plan_table: PlanTableData,
        row_index: int,
        lesson_topic: str,
        default_hours: int,
        lesson_path: Path | None = None,
    ) -> Path:
        """Erzeugt und verlinkt eine neue Stunden-Datei für eine Planzeile (optional unter *lesson_path*)."""
        return create_linked_lesson_file(
            plan_table=plan_table,
            row_index=row_index,
            lesson_topic=lesson_topic,
            default_hours=default_hours,
            lesson_path=lesson_path,
        )

    def new_lesson_path(self, plan_table: PlanTableData, suffix: str = ".md") -> Path:
        """Kollisionsfreier Zufallspfad für eine neue Einheit (`plan_table_file_repository.new_lesson_path`)."""
        return new_lesson_path(plan_table.markdown_path.parent, suffix)

    def taken_lesson_stems(self, plan_table: PlanTableData) -> set[str]:
        """Vergebene Stems beider Einheitenordner (`plan_table_file_repository.managed_lesson_stems`)."""
        return managed_lesson_stems(plan_table.markdown_path.parent)

    def read_lesson_section(self, lesson_path: Path, heading: str) -> tuple[str, ...]:
        """Zeilen eines ``##``-Abschnitts im Body (immer frisch von der Platte; `markdown_section_files`)."""
        return read_body_section(lesson_path, heading) or ()

    def write_lesson_section(self, lesson_path: Path, heading: str, lines: Sequence[str]) -> bool:
        """Schreibt einen ``##``-Abschnitt im Body, Frontmatter byte-genau; verwirft den Cache-Eintrag."""
        changed = write_body_section(lesson_path, heading, lines)
        self._lesson_yaml_cache.pop(real_path(lesson_path), None)
        return changed
