from __future__ import annotations

import re
from pathlib import Path

from kursplaner.core.domain.lesson_directory import resolve_lesson_dir
from kursplaner.core.domain.plan_table import PlanTableData, sanitize_hour_title
from kursplaner.core.domain.unterrichtsbesuch_policy import UB_LESSON_KEY, ub_link_stem
from kursplaner.core.domain.wiki_links import (
    build_dataview_lesson_link,
    first_wiki_link,
    replace_first_wiki_link,
)
from kursplaner.core.ports.repositories import LessonFileRepository, LessonRepository

_DATAVIEW_QUERY_RE = re.compile(r"`=[^`]*`")
"""Erkennt eine bereits vorhandene Dataview-Inline-Query in einer Inhalt-Zelle."""


class LessonTransferUseCase:
    """Orchestriert den fachlichen Ablauf für Lesson Transfer Use-Case.

    Die Klasse bündelt Anwendungslogik zwischen Domain-Regeln und Port-basiertem I/O.
    """

    def __init__(self, lesson_repo: LessonRepository, lesson_file_repo: LessonFileRepository):
        """Initialisiert den Transfer-Use-Case mit Port-basierten Abhängigkeiten.

        Args:
            lesson_repo: Repository für Stunden-YAML und Link-Auflösung.
            lesson_file_repo: Repository für Dateioperationen auf Stunden-Dateien.
        """
        self.lesson_repo = lesson_repo
        self.lesson_file_repo = lesson_file_repo

    def validate_lesson_markdown(self, source: Path) -> None:
        """Validiert, dass eine Quelle eine lesbare Stunden-Markdown-Datei ist."""
        if not self.lesson_file_repo.is_existing_markdown(source):
            raise RuntimeError(f"Ungültige Markdown-Datei:\n{source}")
        self.lesson_repo.load_lesson_yaml(source)

    def lesson_dir_for_table(self, table: PlanTableData) -> Path:
        """Liefert das standardisierte Zielverzeichnis ``Einheiten`` für eine Planung.

        Einzige Regel dafür ist `lesson_directory.resolve_lesson_dir` (kein eigenes Literal).
        """
        return resolve_lesson_dir(table.markdown_path.parent)

    def ensure_directory(self, path: Path) -> None:
        """Stellt sicher, dass ein Verzeichnis über den Datei-Port existiert."""
        self.lesson_file_repo.ensure_directory(path)

    def find_markdown_target(self, table: PlanTableData, source: Path) -> Path:
        """Ermittelt den Zielpfad einer zu verschiebenden Stunden-Markdown-Datei."""
        return self.lesson_dir_for_table(table) / source.name

    def move_markdown(self, source: Path, target: Path) -> Path:
        """Verschiebt eine Stunden-Markdown-Datei auf den Zielpfad."""
        return self.lesson_file_repo.move_file(source, target)

    def relink_row_to_stem(
        self, table: PlanTableData, row_index: int, stem: str, *, preserve_alias: bool = True
    ) -> None:
        """Setzt die `Inhalt`-Zelle einer Tabellenzeile auf einen Dataview-Link zum Dateistem.

        Baut die Zelle über `build_dataview_lesson_link` (siehe `wiki_links.py`)
        statt eines rohen Wiki-Links — der Anzeigetext kommt dadurch live aus
        dem `Stundenthema`-YAML-Feld der verlinkten Einheit.

        `preserve_alias` bleibt ausschließlich aus Aufrufer-Kompatibilität auf
        der Signatur (`action_controller.py` und `lesson_context_controller.py`
        rufen diese Methode mit unterschiedlichem Wert auf) und hat **keine
        funktionale Wirkung mehr**: das Dataview-Format kennt keinen
        statischen Alias — die Anzeige leitet sich immer live aus
        `Stundenthema` ab. Vor der Umstellung wurde hier ein evtl. in der
        Zelle vorhandener Alt-Alias (`[[stem|Alias]]`) erkannt und in den neu
        gebauten Link übernommen; das entfällt bewusst (Root-Cause-Cleanup),
        nicht als übriggelassenes totes Duplikat.

        Args:
            table: Planungstabelle.
            row_index: Zielzeile.
            stem: Dateistem der zu verlinkenden Einheit.
            preserve_alias: Ohne Wirkung (siehe oben), nur für API-Stabilität.
        """
        if not (0 <= row_index < len(table.rows)):
            raise RuntimeError("Ungültige Zeile für Link-Update.")
        table.set_inhalt(row_index, build_dataview_lesson_link(stem))

    def replace_or_append_first_link(self, table: PlanTableData, row_index: int, stem: str) -> None:
        """Ersetzt den bestehenden Einheiten-Link in der `Inhalt`-Zelle oder hängt ihn an.

        Der Stem kommt im Dataview-Format zweimal in der Zelle vor
        (``link("stem", ...)`` und ``[[stem]]``) — ein reiner Teilstring-Ersatz
        des alten `[[...]]`-Musters würde dabei inkonsistente Reste
        hinterlassen. Erkennungsreihenfolge: (1) vorhandene Dataview-Query
        komplett ersetzen; (2) sonst einen noch nicht migrierten Alt-Format-
        Link `[[...]]` ersetzen (Rückwärtskompatibilität für Zeilen, die seit
        der Formatumstellung noch nicht neu geschrieben wurden — kein
        Migrationsskript angefordert, das ist der normale In-Place-Upgrade-
        Pfad); (3) sonst den Link an vorhandenen Text anhängen.
        """
        if not (0 <= row_index < len(table.rows)):
            raise RuntimeError("Ungültige Zeile für Link-Update.")

        link = build_dataview_lesson_link(stem)
        current = table.inhalt(row_index)

        if _DATAVIEW_QUERY_RE.search(current):
            table.set_inhalt(row_index, _DATAVIEW_QUERY_RE.sub(link, current, count=1))
            return

        if first_wiki_link(current) is not None:
            table.set_inhalt(row_index, replace_first_wiki_link(current, link))
            return

        prefix = current.strip()
        table.set_inhalt(row_index, f"{prefix} {link}".strip() if prefix else link)

    def new_pasted_lesson_path(self, table: PlanTableData, suffix: str = ".md") -> Path:
        """Zielpfad einer eingefügten Kopie: neuer Zufallscode wie jede neue Einheit.

        Nutzt dieselbe Namensvergabe wie das Anlegen (`LessonRepository.new_lesson_path`),
        damit Kopien nie ``<quellcode> 2`` heißen.

        Args:
            table: Planung, in die eingefügt wird.
            suffix: Endung der Quelle (``.md``/``.ebw``), damit eine eingefügte
                Kurzentwurf-Stunde ``.ebw`` bleibt.
        """
        return self.lesson_repo.new_lesson_path(table, suffix)

    def write_pasted_lesson(
        self,
        target_path: Path,
        content: str,
        *,
        clear_ub_link: bool = True,
    ) -> Path:
        """Schreibt eingefügte Stundeninhalte; das Stundenthema bleibt unverändert.

        Args:
            target_path: Neuer Pfad der Kopie (`new_pasted_lesson_path`).
            content: Rohinhalt der Quelle.
            clear_ub_link: Verweis auf einen Unterrichtsbesuch entfernen.
        """
        self.lesson_file_repo.write_file_content(target_path, content)

        if clear_ub_link:
            pasted_lesson = self.lesson_repo.load_lesson_yaml(target_path)
            lesson_data = pasted_lesson.data if isinstance(pasted_lesson.data, dict) else {}
            if ub_link_stem(lesson_data):
                lesson_data[UB_LESSON_KEY] = ""
                pasted_lesson.data = lesson_data
                self.lesson_repo.save_lesson_yaml(pasted_lesson)

        return target_path

    def resolve_existing_link(self, table: PlanTableData, row_index: int) -> Path | None:
        """Löst den aktuell verlinkten Stundenpfad einer Tabellenzeile auf."""
        return self.lesson_repo.resolve_row_link_path(table, row_index)

    def stems_reserved_for_rename(self, table: PlanTableData, link: Path) -> frozenset[str]:
        """Stems, die beim Umbenennen von *link* nicht vergeben werden dürfen.

        Das sind alle vergebenen Stems beider Einheitenordner der Planung
        (`LessonRepository.taken_lesson_stems`, gleicher Stem = gleicher Link)
        ohne den eigenen Stem, damit Umbenennen auf den aktuellen Namen kein
        Konflikt ist. Vergleich ohne Groß/Klein (``str.casefold``), weil
        Windows-Dateisysteme und Obsidian-Links Groß/Klein nicht unterscheiden.

        Args:
            table: Planung, zu der die Einheit gehört.
            link: Aktueller Pfad der umzubenennenden Stundendatei.

        Returns:
            Belegte Stems in ``casefold``-Form.
        """
        own = link.stem.casefold()
        return frozenset(stem.casefold() for stem in self.lesson_repo.taken_lesson_stems(table)) - {own}

    def compute_rename_target(self, table: PlanTableData, link: Path, desired_stem: str) -> Path:
        """Berechnet ein kollisionsfreies Rename-Ziel für eine bestehende Stunden-Datei.

        Belegt ist ein Stem, wenn er in einem der beiden Einheitenordner mit
        beliebiger Endung vorkommt (`stems_reserved_for_rename`); dann hängt
        `unique_markdown_path` ein Ziffern-Suffix an. Die Datei bleibt in ihrem
        Ordner und behält ihre Endung.

        Args:
            table: Planung, zu der die Einheit gehört.
            link: Aktueller Pfad der Stundendatei.
            desired_stem: Gewünschter neuer Stem (wird bereinigt).

        Returns:
            Zielpfad; ``link`` selbst, wenn der bereinigte Wunsch leer ist.
        """
        target_stem = sanitize_hour_title(desired_stem)
        if not target_stem:
            return link

        return self.lesson_file_repo.unique_markdown_path(
            link.parent,
            target_stem,
            current_path=link,
            suffix=link.suffix or ".md",
            reserved_stems=self.stems_reserved_for_rename(table, link),
        )

    def rename_lesson_file(self, link: Path, target: Path) -> Path:
        """Benennt eine Stunden-Datei um und liefert den finalen Pfad zurück."""
        return self.lesson_file_repo.rename_file(link, target)

    def delete_lesson_file(self, path: Path) -> None:
        """Löscht eine Stunden-Datei über den Datei-Port."""
        self.lesson_file_repo.delete_file(path)

    def read_lesson_content(self, path: Path) -> str:
        """Liest den Rohinhalt einer Stunden-Datei über den Datei-Port."""
        return self.lesson_file_repo.read_file_content(path)

    def load_lesson_yaml_data(self, path: Path) -> dict[str, object]:
        """Lädt strukturierte YAML-Daten einer Stunden-Datei über den Lesson-Port."""
        lesson = self.lesson_repo.load_lesson_yaml(path)
        return lesson.data if isinstance(lesson.data, dict) else {}
