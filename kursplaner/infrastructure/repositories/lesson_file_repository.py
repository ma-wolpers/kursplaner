from __future__ import annotations

from pathlib import Path

from kursplaner.core.domain.lesson_files import DEFAULT_LESSON_SUFFIX, is_lesson_file
from kursplaner.core.ports.storage_errors import StorageExistsError
from kursplaner.infrastructure.file_queries import STORAGE_FILE_QUERIES
from kursplaner.infrastructure.storage import (
    atomic_write_text,
    delete_file,
    ensure_dir,
    move,
    path_exists,
    read_text,
    real_path,
)


class FileSystemLessonFileRepository:
    """Dateibasierte Stunden-Dateioperationen für das Dateisystem."""

    def is_existing_markdown(self, path: Path) -> bool:
        """Prüft, ob ein Pfad auf eine existierende Stundendatei (``.md``/``.ebw``) zeigt."""
        return is_lesson_file(path, STORAGE_FILE_QUERIES)

    def ensure_directory(self, path: Path) -> None:
        """Stellt sicher, dass ein Verzeichnis rekursiv existiert."""
        ensure_dir(path)

    def move_file(self, source: Path, target: Path) -> Path:
        """Verschiebt eine Datei und legt Zielordner bei Bedarf an.

        Ein belegtes Ziel wird nie überschrieben (früher ersetzte ``shutil.move`` es unter
        Windows still).

        GRENZE: nur innerhalb eines Laufwerks (``move``); alle Kurs-, Einheiten- und
        Archivordner liegen unter dem einen Unterrichtsordner.

        Raises:
            StorageExistsError: Am Ziel liegt schon eine Datei.
            StorageError: Verschieben ist gescheitert.
        """
        self.ensure_directory(target.parent)
        if real_path(source) != real_path(target):
            move(source, target)
        return target

    def move_directory(self, source: Path, target: Path) -> Path:
        """Verschiebt ein komplettes Verzeichnis; verweigert das Zusammenführen zweier Ordner."""
        if real_path(source) == real_path(target):
            return target
        if path_exists(target):
            raise StorageExistsError(f"Zielordner existiert bereits: {target}")
        self.ensure_directory(target.parent)
        move(source, target)
        return target

    def read_file_content(self, path: Path) -> str:
        """Liest den UTF-8-Inhalt einer Datei."""
        return read_text(path)

    def write_file_content(self, path: Path, content: str) -> None:
        """Schreibt UTF-8-Inhalt in eine Datei und erstellt den Zielordner."""
        self.ensure_directory(path.parent)
        atomic_write_text(path, content, encoding="utf-8")

    def rename_file(self, source: Path, target: Path) -> Path:
        """Benennt eine Datei um, sofern Quelle und Ziel nicht identisch sind.

        Raises:
            StorageExistsError: Am Ziel liegt schon eine Datei (wie ``Path.rename`` unter Windows).
        """
        if real_path(source) != real_path(target):
            move(source, target)
        return target

    def delete_file(self, path: Path) -> None:
        """Löscht eine Datei tolerant, falls sie nicht existiert."""
        delete_file(path, missing_ok=True)

    def unique_markdown_path(
        self,
        target_dir: Path,
        stem_base: str,
        current_path: Path | None = None,
        suffix: str = DEFAULT_LESSON_SUFFIX,
        reserved_stems: frozenset[str] = frozenset(),
    ) -> Path:
        """Ermittelt einen kollisionsfreien Stunden-Pfad mit numerischem Suffix.

        Ein Kandidat ist belegt, wenn die Datei existiert (und nicht
        ``current_path`` ist) oder sein Stem in ``reserved_stems`` steht. So
        verhindert „Einheit umbenennen“ auch Kollisionen mit dem anderen
        Einheitenordner und mit der anderen Endung (gleicher Stem = gleicher Link).

        Args:
            target_dir: Zielverzeichnis.
            stem_base: Gewünschter Basis-Stem.
            current_path: Bestehender Pfad, der nicht als Kollision zählt.
            suffix: Dateiendung des Ergebnisses (``.md`` oder ``.ebw``), damit
                Umbenennen/Einfügen die Endung der Quelle erhält.
            reserved_stems: Zusätzlich belegte Stems in ``str.casefold``-Form;
                der Aufrufer nimmt den eigenen Stem selbst heraus.

        Returns:
            Erster freier Pfad: ``<stem_base><suffix>``, sonst ``<stem_base> 2<suffix>`` usw.
        """

        def _taken(candidate: Path) -> bool:
            if candidate.stem.casefold() in reserved_stems:
                return True
            return path_exists(candidate) and (current_path is None or real_path(candidate) != real_path(current_path))

        candidate = target_dir / f"{stem_base}{suffix}"
        number = 2
        while _taken(candidate):
            candidate = target_dir / f"{stem_base} {number}{suffix}"
            number += 1
        return candidate
