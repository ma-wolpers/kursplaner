from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from enum import Enum
from pathlib import Path
from typing import Callable, Protocol

from kursplaner.core.domain.achievement_requirements import DomainAchievementRequirements
from kursplaner.core.domain.course_kc_context import CourseKcContext
from kursplaner.core.domain.course_rhythm import WeekdayRhythm
from kursplaner.core.domain.file_relation_registry import FileRelationRegistrySnapshot
from kursplaner.core.domain.kompetenzgraph_diagnostics import KompetenzFileDiagnostic
from kursplaner.core.domain.kompetenzgraph_snapshot import KompetenzGraphSnapshot
from kursplaner.core.domain.kompetenzkatalog import Kompetenzkatalog, KompetenzkatalogManifestEntry
from kursplaner.core.domain.plan_table import LessonYamlData, PlanTableData
from kursplaner.core.domain.sequence_ladder import SequenceLadder
from kursplaner.core.ports.sequence_export import ExportTableRow

ConfirmChange = Callable[[str, str], bool]
PlanCalendarEvent = tuple[str, date, date]


class ConflictKind(Enum):
    """Unterscheidet technische Fehler von inhaltlichen Konflikten/Warnungen.

    Fehler ("die Operation kann technisch nicht sicher ausgefuehrt werden")
    bieten keine `PROCEED`-Option - es gibt nichts sinnvolles, das "trotzdem"
    getan werden koennte. Warnungen ("die Operation ist moeglich, aber eine
    relevante Abweichung wurde erkannt") bieten sie zusaetzlich an.
    """

    ERROR = "error"
    WARNING = "warning"


class ConflictResolution(Enum):
    """Nutzer:innen-Entscheidung bei einem Fehler/Konflikt waehrend einer Bulk-Operation."""

    RETRY = "retry"
    SKIP = "skip"
    ROLLBACK = "rollback"
    PROCEED = "proceed"


@dataclass(frozen=True)
class ConflictContext:
    """Beschreibt einen einzelnen Fehler-/Konfliktfall fuer die Nutzer:innen-Entscheidung."""

    kind: ConflictKind
    title: str
    message: str


ConflictDecision = Callable[[ConflictContext], ConflictResolution]
"""Generalisierung von `ConfirmChange` fuer Bulk-Operationen mit mehr als
Ja/Nein-Entscheidungen (Retry/Skip/Rollback/ggf. Trotzdem), siehe
`core.usecases.bulk_cancellation_coordinator`."""


class PlanRepository(Protocol):
    """Definiert den Vertrag für Plan Repository.

    Die konkrete Implementierung wird in der Infrastructure-Schicht bereitgestellt.
    """

    def load_plan_table(self, markdown_path: Path) -> PlanTableData:
        """Lädt eine Planungstabelle aus einer Markdown-Datei.

        Args:
            markdown_path: Pfad zur Planungs-Markdown-Datei.

        Returns:
            Das fachliche PlanTableData-Modell.
        """
        ...

    def load_plan_tables(self, base_dir: Path) -> list[PlanTableData]:
        """Lädt alle verwalteten Planungstabellen unterhalb eines Basisordners.

        Args:
            base_dir: Wurzelverzeichnis mit Unterrichtsordnern.

        Returns:
            Liste aller erfolgreich geladenen PlanTableData-Modelle.
        """
        ...

    def save_plan_table(self, table: PlanTableData) -> None:
        """Persistiert eine geänderte Planungstabelle.

        Args:
            table: Zu speichernder Tabellenzustand.
        """
        ...

    def sync_thema_ausfall_to_plan_row(
        self,
        table: PlanTableData,
        row_index: int,
        yaml_data: dict[str, object],
        group_name: str,
    ) -> None:
        """Aktualisiert die Thema/Ausfall-Spalte einer Planzeile anhand YAML-Stundendaten.

        Args:
            table: Planungstabelle, deren Zeile aktualisiert wird.
            row_index: Index der zu aktualisierenden Zeile in ``table.rows``.
            yaml_data: Normalisiertes YAML-Dictionary der verlinkten Stundendatei.
            group_name: Lerngruppen-Bezeichnung.
        """
        ...

    def list_plan_markdown_files(self, base_dir: Path) -> list[Path]:
        """Listet alle verwalteten Plan-Markdown-Dateien unterhalb eines Basisordners.

        Args:
            base_dir: Wurzelverzeichnis mit Unterrichtsordnern.

        Returns:
            Liste der gefundenen Plan-Dateipfade.
        """
        ...

    def load_plan_metadata(self, markdown_path: Path) -> dict[str, str]:
        """Lädt Metadaten einer Planungsdatei.

        Args:
            markdown_path: Pfad zur Planungsdatei.

        Returns:
            Key-Value-Mapping der Plan-Metadaten.
        """
        ...

    def invalidate_plan_list_cache(self, base_dir: Path | None = None) -> None:
        """Invalidiert den internen Planlisten-Index.

        Args:
            base_dir: Optionales Basisverzeichnis zur gezielten Invalidation.
        """
        ...

    def invalidate_cache(self, base_dir: Path | None = None) -> None:
        """Invalidiert interne Plan-bezogene Caches gezielt oder vollständig.

        Args:
            base_dir: Optionales Basisverzeichnis zur gezielten Invalidation.
        """
        ...

    def append_plan_rows(
        self,
        markdown_path: Path,
        rows: list[tuple[date, str]],
        confirm_change: ConfirmChange | None = None,
    ) -> None:
        """Hängt Planzeilen als Markdown-Tabelle an eine bestehende Plan-Datei an.

        Args:
            markdown_path: Zielpfad der Plan-Markdown-Datei.
            rows: Zu schreibende Terminzeilen als ``(datum, thema_ausfall)``.
            confirm_change: Optionale Bestätigung vor dem Schreibvorgang.
        """
        ...

    def write_plan_rows(
        self,
        markdown_path: Path,
        rows: list[tuple[date, str]],
        confirm_change: ConfirmChange | None = None,
    ) -> None:
        """Schreibt Planzeilen als initiale oder ersetzte Haupttabelle.

        Wird für Erstanlage oder vollständiges Ersetzen der letzten Planungstabelle verwendet.

        Args:
            markdown_path: Zielpfad der Plan-Markdown-Datei.
            rows: Zu schreibende Terminzeilen als ``(datum, thema_ausfall)``.
            confirm_change: Optionale Bestätigung vor dem Schreibvorgang.
        """
        ...

    def write_plan_metadata(
        self,
        markdown_path: Path,
        group_name: str,
        course_subject: str,
        grade_level: int,
        rhythm: tuple[WeekdayRhythm, ...],
        kc_profile_label: str | None = None,
        process_competencies: tuple[str, ...] = (),
        content_competency: str | None = None,
        kc_context: CourseKcContext = CourseKcContext(),
    ) -> None:
        """Schreibt/aktualisiert den YAML-Metadatenblock einer Plan-Datei.

        Args:
            markdown_path: Zielpfad der Plan-Markdown-Datei.
            group_name: Lerngruppenname.
            course_subject: Standardisiertes Kursfach (z. B. ``Informatik``).
            grade_level: Jahrgangsstufe.
            rhythm: Wochentags-Rhythmus (Startzeit + Stundenzahl) des Kurses.
            kc_profile_label: Optionales KC-Profil fuer die Unterrichtseinheit.
            process_competencies: Optional gewaehlte prozessbezogene Kompetenzen.
            content_competency: Optional gewaehltes inhaltsbezogenes Stundenziel.
            kc_context: Bundesland/Schulform des Kurses (``None``-Felder werden nicht geschrieben).
        """
        ...

    def update_plan_kc_context(self, markdown_path: Path, kc_context: CourseKcContext) -> bool:
        """Setzt chirurgisch ``Bundesland``/``Schulform`` in der Plan-Datei-Frontmatter.

        Vorhandene Zeilen werden ersetzt, fehlende nach ``Stufe`` eingefügt;
        ``None``-Felder bleiben unberührt, alle anderen Zeilen unverändert.

        Returns:
            ``True``, wenn die Datei geändert wurde.
        """
        ...

    def update_plan_rhythm(self, markdown_path: Path, rhythm: tuple[WeekdayRhythm, ...]) -> None:
        """Ersetzt chirurgisch nur den ``Rhythmus``-Block der Plan-Datei-Frontmatter.

        Args:
            markdown_path: Zielpfad der Plan-Markdown-Datei.
            rhythm: Vollstaendige, neue Rhythmus-Eintragsliste (alle Segmente).
        """
        ...


@dataclass(frozen=True)
class LessonLoadOutcome:
    """Ergebnis eines toleranten Ladeversuchs einer Stunden-Datei (`LessonRepository.load_lesson_outcome`).

    Genau eines von ``lesson``/``error`` ist gesetzt.

    Args:
        lesson: Kanonisierte YAML-Daten, wenn die Datei ladbar ist.
        error: Die Ladeausnahme (Lese-, Parser- oder Listenfehler), sonst ``None``.
        raw_text: Dateitext bei Fehler (für die Rohtext-Anzeige; leer, wenn auch
            das Lesen scheitert), bei Erfolg leer.
        stale_error_key: ``True``, wenn eine ladbare Datei noch einen veralteten
            ``fehler``-Key (`unit_status.UNIT_ERROR_KEY`) trägt.
    """

    lesson: LessonYamlData | None
    error: Exception | None = None
    raw_text: str = ""
    stale_error_key: bool = False


class LessonRepository(Protocol):
    """Definiert den Vertrag für Lesson Repository.

    Die konkrete Implementierung wird in der Infrastructure-Schicht bereitgestellt.
    """

    def resolve_row_link_path(self, table: PlanTableData, row_index: int) -> Path | None:
        """Löst den Link einer Tabellenzeile auf eine Stunden-Datei auf.

        Args:
            table: Planungstabelle mit der Zielzeile.
            row_index: Index der Zeile in der Tabelle.

        Returns:
            Pfad zur verlinkten Stunden-Datei oder ``None``.
        """
        ...

    def load_lesson_yaml(self, path: Path) -> LessonYamlData:
        """Lädt YAML-Daten einer Stunden-Datei.

        Args:
            path: Pfad zur Stunden-Datei.

        Returns:
            Strukturiertes LessonYamlData-Modell.
        """
        ...

    def load_lesson_outcome(self, path: Path) -> LessonLoadOutcome:
        """Lädt eine Stunden-Datei tolerant: Fehler werden zurückgegeben statt ausgelöst.

        Einzige Stelle, die entscheidet, welche Ausnahmen als „Einheit nicht
        ladbar“ gelten. Erfolge nutzen denselben Cache wie `load_lesson_yaml`.

        Args:
            path: Pfad zur Stunden-Datei.

        Returns:
            Einheit oder Fehler samt Rohtext (siehe `LessonLoadOutcome`).
        """
        ...

    def sync_unit_error(self, path: Path, message: str | None) -> bool:
        """Gleicht den ``fehler``-Key der Datei an *message* an (``None`` entfernt ihn).

        Ändert nur diese eine Zeile (`frontmatter_entry.set_frontmatter_scalar`),
        schreibt nur bei tatsächlicher Änderung und nie in einen nicht
        geschlossenen YAML-Kopf. Schreibfehler werden geloggt, nicht ausgelöst.

        Args:
            path: Pfad zur Stunden-Datei.
            message: Einzeilige Fehlermeldung oder ``None``.

        Returns:
            ``True``, wenn die Datei geändert wurde.
        """
        ...

    def load_partial_lesson_frontmatter(self, path: Path) -> dict[str, object]:
        """Liest vorhandene Frontmatter-Keys ohne Pflichtfeld-Prüfung (für die Reparatur).

        Args:
            path: Pfad zur Stunden-Datei.

        Returns:
            Rohes Key/Value-Dict; leer ohne (lesbaren) YAML-Kopf.
        """
        ...

    def load_lessons_for_rows(self, table: PlanTableData, row_indices: list[int]) -> dict[int, LessonYamlData]:
        """Lädt verlinkte Stunden-YAMLs für mehrere Tabellenzeilen gebündelt.

        Nicht ladbare Einheiten fehlen im Ergebnis wie leere Zeilen; ihren
        Fehler zeigt der Plan (`unit_load`).

        Args:
            table: Planungstabelle mit Linkspalten.
            row_indices: Zielzeilen, deren Links aufgelöst und geladen werden.

        Returns:
            Mapping aus Zeilenindex auf geladene Stunden-YAML-Daten.
        """
        ...

    def load_lessons_for_all_rows(self, table: PlanTableData) -> dict[int, LessonYamlData]:
        """Lädt verlinkte Stunden-YAMLs für alle Tabellenzeilen gebündelt.

        Args:
            table: Planungstabelle, deren Zeilen vollständig ausgewertet werden.

        Returns:
            Mapping aus Zeilenindex auf geladene Stunden-YAML-Daten.
        """
        ...

    def load_raw_lesson_frontmatter(self, path: Path) -> dict[str, object]:
        """Lädt das Frontmatter einer Stunden-Datei geparst, aber **nicht** kanonisiert.

        `load_lesson_yaml` kanonisiert bereits beim Laden; Migration und
        Schreib-Invariante brauchen dagegen den tatsächlichen Plattenwert
        (z. B. einen Legacy-Skalar oder einen ungültigen `RawYamlBlock`).

        Args:
            path: Pfad der Stunden-Datei.

        Returns:
            Das rohe Key/Value-Dict des Frontmatters.
        """
        ...

    def save_lesson_yaml(
        self, lesson: LessonYamlData, *, repair_oberthema: bool = False, repair_head: bool = False
    ) -> None:
        """Speichert YAML-Daten einer Stunden-Datei.

        Setzt die Schreib-Invariante für ``Oberthema`` durch (siehe
        `oberthema_values.ensure_oberthema_write_allowed`): Ist der Wert auf der
        Platte ungültig, darf ein normaler Schreibvorgang ihn nur unverändert
        durchreichen; sonst wird `OberthemaRepairRequired` ausgelöst und die
        Datei bleibt unverändert.

        Args:
            lesson: Zu persistierende Stunden-YAML-Daten.
            repair_oberthema: ``True`` nur bei ausdrücklicher Korrektur des
                Oberthemas (bewusstes Speichern der Oberthema-Zelle).
            repair_head: ``True`` nur für die Aktion „YAML-Kopf reparieren“; sonst
                löst ein ungültiger Kopf auf der Platte `LessonHeadRepairRequired`
                aus und die Datei bleibt unverändert (Entscheidung 39).
        """
        ...

    def create_linked_lesson_file(
        self,
        plan_table: PlanTableData,
        row_index: int,
        lesson_topic: str,
        default_hours: int,
        lesson_path: Path | None = None,
    ) -> Path:
        """Erzeugt eine neue Stunden-Datei und verlinkt sie in der Planungstabelle.

        Args:
            plan_table: Zielplanung, in der der Link gesetzt wird.
            row_index: Tabellenzeile, die verlinkt wird.
            lesson_topic: Anfangsthema für die neue Stunde (leer bleibt leer).
            default_hours: Initiale Dauer der Stunde.
            lesson_path: Vorab über `new_lesson_path` vergebener Pfad (damit eine
                undo-fähige Aktion die noch nicht existierende Datei erfassen kann);
                ``None`` vergibt einen neuen.

        Returns:
            Pfad der erzeugten Stunden-Datei.
        """
        ...

    def new_lesson_path(self, plan_table: PlanTableData, suffix: str = ".md") -> Path:
        """Kollisionsfreier Pfad für eine neue Einheit (Zufallscode), ohne die Datei anzulegen.

        Einzige Namensvergabe für neue Einheiten: dieselbe Regel wie beim Anlegen
        (`create_linked_lesson_file`), auch für eingefügte Kopien.

        Args:
            plan_table: Planung, in deren Einheitenverzeichnis die Datei liegen soll.
            suffix: Endung (``.md`` oder ``.ebw``).

        Returns:
            Pfad im Einheitenverzeichnis der Planung.
        """
        ...

    def taken_lesson_stems(self, plan_table: PlanTableData) -> set[str]:
        """Alle vergebenen Einheiten-Stems einer Planung (beide Einheitenordner, beide Endungen).

        Gleicher Stem heißt gleicher Wiki-Link. Wer einen Stem vergibt oder
        ändert (Anlegen, Umbenennen), muss deshalb gegen diese Menge prüfen,
        nicht nur gegen den eigenen Ordner.

        Args:
            plan_table: Planung, deren Einheitenordner geprüft werden.

        Returns:
            Stems ohne Endung aus ``Einheiten/`` und ``Alteinheiten/``.
        """
        ...

    def read_lesson_section(self, lesson_path: Path, heading: str) -> tuple[str, ...]:
        """Liest die Zeilen eines ``##``-Abschnitts im Body einer Stunden-Datei.

        Args:
            lesson_path: Pfad zur Stunden-Datei.
            heading: Überschriftstext ohne ``##`` (z. B. ``"Ideen"``).

        Returns:
            Die Zeilen ohne Rand-Leerzeilen; ``()`` ohne Abschnitt.
        """
        ...

    def write_lesson_section(self, lesson_path: Path, heading: str, lines: Sequence[str]) -> bool:
        """Ersetzt, legt an (am Ende) oder entfernt (leere *lines*) einen ``##``-Abschnitt.

        Nur der Body ändert sich; das Frontmatter bleibt byte-genau erhalten.

        Args:
            lesson_path: Pfad zur Stunden-Datei.
            heading: Überschriftstext ohne ``##``.
            lines: Neuer Abschnittsinhalt.

        Returns:
            ``True``, wenn die Datei geändert wurde.
        """
        ...


class CalendarRepository(Protocol):
    """Definiert den Vertrag für Calendar Repository.

    Die konkrete Implementierung wird in der Infrastructure-Schicht bereitgestellt.
    """

    def infer_term_from_date(self, start_date: date, calendar_dir: Path) -> str:
        """Leitet ein Halbjahr anhand eines Startdatums und Kalenderdaten ab.

        Args:
            start_date: Datum, für das ein Halbjahr bestimmt werden soll.
            calendar_dir: Verzeichnis mit Kalenderquellen.

        Returns:
            Halbjahres-Token (z. B. ``26-1`` oder ``26-2``).
        """
        ...

    def load_calendar_data(
        self,
        calendar_dir: Path,
        years: set[int],
    ) -> tuple[dict[date, str], list[PlanCalendarEvent], list[str]]:
        """Lädt Kalenderereignisse und Blöcke für angegebene Jahre.

        Args:
            calendar_dir: Verzeichnis mit Kalenderquellen.
            years: Zieljahre der Kalendereinträge.

        Returns:
            Tupel aus Tagesereignissen, Event-Blöcken und Warnungen.
        """
        ...


class CommandRepository(Protocol):
    """Definiert den Vertrag für Command Repository.

    Die konkrete Implementierung wird in der Infrastructure-Schicht bereitgestellt.
    """

    def read_file_content(self, path: Path) -> str | None:
        """Liest den Inhalt einer Datei für Command-basierte Änderungen.

        Args:
            path: Zielpfad der Datei.

        Returns:
            Dateiinhalt oder ``None``, wenn die Datei nicht vorhanden ist.
        """
        ...

    def write_file_content(self, path: Path, content: str | None) -> None:
        """Schreibt oder löscht Dateiinhalt für Undo/Redo-Deltas.

        Args:
            path: Zielpfad der Datei.
            content: Neuer Inhalt, oder ``None`` zum Löschen der Datei.
        """
        ...


class AchievementRequirementsRepository(Protocol):
    """Definiert den Vertrag fuer JSON-basierte Achievement-Vorgaben je Fach."""

    def load_requirements(self) -> dict[str, DomainAchievementRequirements]:
        """Laedt die konfigurierten Achievement-Vorgaben (Schwellenwerte + Jahrgangsstufen-Gruppen) je Fach.

        Fehlende/leere `grade_groups` gelten als "Jahrgangsstufen-Tracking nicht konfiguriert".
        """
        ...


class KompetenzkatalogRepository(Protocol):
    """Definiert den Vertrag fuer JSON-basierte Kompetenzkatalog-Quellen."""

    def default_manifest_path(self) -> Path:
        """Liefert den Standardpfad der Manifestdatei."""
        ...

    def load_manifest_entries_from(self, manifest_path: Path) -> tuple[KompetenzkatalogManifestEntry, ...]:
        """Liest alle Katalogeintraege aus einer Manifestdatei."""
        ...

    def list_manifest_entries(self) -> tuple[KompetenzkatalogManifestEntry, ...]:
        """Liest alle Katalogeintraege aus dem Standardmanifest."""
        ...

    def load_catalog_file(self, path: Path, profile_id: str) -> Kompetenzkatalog:
        """Laedt einen einzelnen Kompetenzkatalog fuer ein Profil aus einer JSON-Datei."""
        ...


class LessonFileRepository(Protocol):
    """Definiert den Vertrag für dateibasierte Stunden-Dateioperationen.

    Die konkrete Implementierung wird in der Infrastructure-Schicht bereitgestellt.
    """

    def is_existing_markdown(self, path: Path) -> bool:
        """Prüft, ob ein Pfad auf eine vorhandene Stundendatei zeigt.

        Args:
            path: Zu prüfender Dateipfad.

        Returns:
            ``True``, wenn die Datei existiert, eine Datei ist und auf ``.md``
            oder ``.ebw`` endet (siehe `core.domain.lesson_files`).
        """
        ...

    def ensure_directory(self, path: Path) -> None:
        """Stellt sicher, dass ein Verzeichnis existiert.

        Args:
            path: Zielverzeichnis.
        """
        ...

    def move_file(self, source: Path, target: Path) -> Path:
        """Verschiebt eine Datei auf einen Zielpfad.

        Args:
            source: Quellpfad.
            target: Zielpfad.

        Returns:
            Tatsächlicher Zielpfad nach der Verschiebung.
        """
        ...

    def move_directory(self, source: Path, target: Path) -> Path:
        """Verschiebt ein komplettes Verzeichnis (z. B. einen Kursordner).

        Args:
            source: Quellordner.
            target: Zielordner; darf nicht bereits existieren.

        Returns:
            Tatsächlicher Zielpfad nach der Verschiebung.

        Raises:
            StorageExistsError: Wenn am Zielpfad bereits ein Ordner existiert
                (Kursordner werden nie automatisch zusammengeführt).
        """
        ...

    def read_file_content(self, path: Path) -> str:
        """Liest den Textinhalt einer Datei.

        Args:
            path: Dateipfad.

        Returns:
            Textinhalt der Datei.
        """
        ...

    def write_file_content(self, path: Path, content: str) -> None:
        """Schreibt Textinhalt in eine Datei.

        Args:
            path: Dateipfad.
            content: Zu schreibender Textinhalt.
        """
        ...

    def rename_file(self, source: Path, target: Path) -> Path:
        """Benennt eine Datei um.

        Args:
            source: Quellpfad.
            target: Zielpfad.

        Returns:
            Tatsächlicher Zielpfad.
        """
        ...

    def delete_file(self, path: Path) -> None:
        """Löscht eine Datei, falls vorhanden.

        Args:
            path: Dateipfad der zu löschenden Datei.
        """
        ...

    def unique_markdown_path(
        self,
        target_dir: Path,
        stem_base: str,
        current_path: Path | None = None,
        suffix: str = ".md",
        reserved_stems: frozenset[str] = frozenset(),
    ) -> Path:
        """Ermittelt einen kollisionsfreien Stunden-Dateipfad.

        Args:
            target_dir: Zielverzeichnis.
            stem_base: Gewünschter Basis-Stem.
            current_path: Optionaler bestehender Pfad, der als gleichwertig gilt.
            suffix: Endung des Ergebnisses (``.md`` oder ``.ebw``).
            reserved_stems: Zusätzlich belegte Stems, in Kleinschreibung
                (``str.casefold``), z. B. aus dem anderen Einheitenordner oder
                mit anderer Endung. Ein Kandidat kollidiert, wenn die Datei
                existiert oder sein Stem hier steht.

        Returns:
            Kollisionsfreier Dateipfad mit der gewünschten Endung.
        """
        ...


class SubjectSourceRepository(Protocol):
    """Definiert den Vertrag für Baukasten-Quellen je Fach.

    Die konkrete Implementierung wird in der Infrastructure-Schicht bereitgestellt.
    """

    def resolve_subject_sources(self, unterricht_dir: Path, subject_folder: str) -> tuple[list[str], list[str]]:
        """Lädt verfügbare Inhalte-/Methodik-Quellen für ein Fach.

        Args:
            unterricht_dir: Unterrichts-Basisverzeichnis.
            subject_folder: Normalisierter Fachordnername.

        Returns:
            Tupel aus (Inhalte-Stems, Methodik-Stems).
        """
        ...

    def invalidate_cache(self, unterricht_dir: Path | None = None, subject_folder: str | None = None) -> None:
        """Invalidiert den Baukasten-Quellcache gezielt oder vollständig.

        Args:
            unterricht_dir: Optionales Unterrichts-Basisverzeichnis.
            subject_folder: Optionaler Fachordner für gezielte Invalidierung.
        """
        ...

    def rebuild_index(self, unterricht_dir: Path, subject_folder: str | None = None) -> int:
        """Baut den Baukasten-Quellindex explizit neu auf (kontrollierter Vollscan).

        Args:
            unterricht_dir: Unterrichts-Basisverzeichnis.
            subject_folder: Optionaler Fachordner für gezielten Rebuild.

        Returns:
            Anzahl neu geschriebener Manifest-Dateien.
        """
        ...


class KompetenzGraphRepository(Protocol):
    """Definiert den Vertrag für das Laden des fachübergreifenden Kompetenznetz-Graphen aus dem Vault.

    Die konkrete Implementierung (Infrastructure-Schicht) ist der einzige
    Ort im gesamten Projekt, der `PyYAML` importiert (siehe Mini-ADR
    `docs/ARCHITEKTUR_KERN.md` §29). Der Snapshot ist von Natur aus
    fachübergreifend -- `subject_folders` steuert nur, welche Fachordner
    eingelesen werden, nicht wie viele Fächer ein Snapshot abbilden kann.
    """

    def discover_structured_subjects(self, unterricht_dir: Path) -> tuple[str, ...]:
        """Ermittelt alle Fachordner im eingestellten Fachinhalte-Ordner, die dem Kompetenznetz-Schema folgen.

        Datengetrieben (mindestens eine Kompetenz-Datei nach dem
        `<Kürzel>-<Nummer>`-Muster plus ein `Bereiche/`-Unterordner) --
        niemals auf ein bestimmtes Fach hartkodiert.
        """
        ...

    def load_snapshot(
        self, unterricht_dir: Path, subject_folders: Sequence[str] | None = None
    ) -> tuple[KompetenzGraphSnapshot, tuple[KompetenzFileDiagnostic, ...], tuple[str, ...]]:
        """Lädt (mit Cache) den Kompetenznetz-Snapshot für die gegebenen Fächer.

        Args:
            unterricht_dir: Unterrichts-Basisverzeichnis. BAUSTELLE: ungenutzt, seit
                der Fachinhalte-Ordner nur noch aus der Einstellung kommt (kein
                Baukasten-Rückfall mehr); aus diesem Port entfernen.
            subject_folders: Zu ladende Fachordner, oder `None` für alle
                von `discover_structured_subjects()` gefundenen.

        Returns:
            `(snapshot, file_diagnostics, loaded_subjects)`.
        """
        ...

    def rebuild_snapshot(
        self, unterricht_dir: Path, subject_folders: Sequence[str] | None = None
    ) -> tuple[KompetenzGraphSnapshot, tuple[KompetenzFileDiagnostic, ...], tuple[str, ...]]:
        """Wie `load_snapshot()`, erzwingt aber zuvor eine vollständige Cache-Invalidierung."""
        ...

    def read_body(self, source_path: Path) -> str:
        """Liest den Markdown-Body EINER Kompetenz-Datei frisch von der Platte (lazy, nie gecacht)."""
        ...

    def invalidate_cache(self, unterricht_dir: Path | None = None, subject_folder: str | None = None) -> None:
        """Invalidiert den persistenten Kompetenzgraph-Cache gezielt oder vollständig."""
        ...


class LessonIndexRepository(Protocol):
    """Port für einen index-basierten, batch-fähigen Read-Repository für Stunden-Metadaten.

    Dieses Interface liefert nur Metadaten (z. B. `Stundenthema`, `Oberthema`, `mtime`, `path`)
    und erlaubt inkrementelle Invalidation/Rebuild-Operationen.
    """

    def load_lessons_metadata_for_rows(
        self, table: PlanTableData, row_indices: list[int]
    ) -> dict[int, dict[str, object]]:
        """Lädt Metadaten für angegebene Tabellenzeilen.

        Rückgabe ist ein Mapping `row_index -> metadata`, wobei das Metadaten-
        Objekt nur leichte Read-Informationen enthält (z. B. Thema/Oberthema/Pfad/mtime).
        """
        ...

    def load_lessons_metadata_for_all_rows(self, table: PlanTableData) -> dict[int, dict[str, object]]:
        """Lädt Metadaten für alle Zeilen der Planungstabelle in einem Batch."""
        ...

    def invalidate_index(self, unterricht_dir: Path | None = None, subject_folder: str | None = None) -> None:
        """Invalidiert indexinterne Caches gezielt oder vollständig.

        Ohne Parameter ist die Invalidierung global; mit Parametern auf Scope begrenzt.
        """
        ...

    def rebuild_index(self, unterricht_dir: Path) -> None:
        """Erzwingt einen Vollscan und Wiederaufbau des Lesson-Index.

        Diese Operation kann teuer sein und sollte nur über dedizierte Use Cases aufgerufen werden.
        """
        ...


class LessonSetupRepository(Protocol):
    """Definiert Dateisystem-Setup-Operationen für die Unterrichts-Neuanlage.

    Die konkrete Implementierung wird in der Infrastructure-Schicht bereitgestellt.
    """

    def validate_required_paths(self, base_dir: Path, calendar_dir: Path) -> None:
        """Prüft, ob Unterrichts- und Kalenderpfad vorhanden und gültig sind.

        Args:
            base_dir: Unterrichts-Basisverzeichnis.
            calendar_dir: Kalender-Basisverzeichnis.
        """
        ...

    def create_lesson_folder(self, base_dir: Path, folder_name: str) -> Path:
        """Erzeugt den Ziel-Unterrichtsordner.

        Args:
            base_dir: Unterrichts-Basisverzeichnis.
            folder_name: Name des neuen Unterrichtsordners.

        Returns:
            Pfad des erzeugten Unterrichtsordners.
        """
        ...

    def create_plan_markdown(self, lesson_dir: Path, folder_name: str) -> Path:
        """Erzeugt die initiale Plan-Markdown-Datei im Unterrichtsordner.

        Args:
            lesson_dir: Bereits angelegter Unterrichtsordner.
            folder_name: Basisname für die Plan-Datei.

        Returns:
            Pfad der erzeugten Plan-Markdown-Datei.
        """
        ...

    def rollback_lesson_folder(self, lesson_dir: Path) -> None:
        """Rollback für eine fehlgeschlagene Unterrichts-Neuanlage.

        Args:
            lesson_dir: Unterrichtsordner, der entfernt werden soll.
        """
        ...


class UbRepository(Protocol):
    """Vertrag für UB-Markdowndateien und UB-Übersicht im eingestellten UB-Ordner.

    Den Ordner kennt die Implementierung aus den Einstellungen (Pfadfeld „UB-Ordner“).
    Ist er nicht eingestellt, werfen alle Methoden außer :meth:`has_ub_folder`, die ihn
    brauchen, ``UbFolderMissingError`` (ein ``StorageError`` mit Weg zur Einstellung).
    """

    def has_ub_folder(self) -> bool:
        """``True``, wenn ein UB-Ordner eingestellt ist (lesende Übersichten prüfen das vorher)."""
        ...

    def ensure_ub_root(self) -> Path:
        """Stellt den UB-Ordner sicher und liefert seinen Pfad."""
        ...

    def ub_overview_path(self) -> Path:
        """Liefert den Pfad der UB-Übersichtsdatei."""
        ...

    def unique_ub_markdown_path(self, stem: str) -> Path:
        """Ermittelt einen kollisionsfreien Pfad für eine UB-Markdowndatei."""
        ...

    def ub_markdown_path(self, stem: str) -> Path:
        """Pfad der UB-Datei zu einem Dateistamm (`ub_link_stem`); einzige Stelle der Namensregel."""
        ...

    def save_ub_markdown(self, ub_path: Path, yaml_data: dict[str, object], body: str) -> None:
        """Persistiert YAML-Frontmatter plus Markdown-Body wörtlich (Body-Struktur: `ub_markdown_sections`)."""
        ...

    def load_ub_markdown(self, ub_path: Path) -> tuple[dict[str, object], str]:
        """Liest YAML-Frontmatter und verbleibenden Markdown-Body einer UB-Datei."""
        ...

    def list_ub_markdown_files(self) -> list[Path]:
        """Listet alle UB-Markdowndateien chronologisch nach Dateinamen."""
        ...

    def save_ub_overview(self, markdown: str) -> Path:
        """Speichert die UB-Uebersichtsdatei und liefert ihren Pfad zurueck."""
        ...

    def load_ub_overview(self) -> str:
        """Liest die UB-Uebersichtsdatei oder liefert einen leeren String."""
        ...

    def rename_ub_markdown(self, source: Path, target: Path) -> Path:
        """Benennt eine UB-Markdown-Datei um und liefert den finalen Zielpfad."""
        ...

    def delete_ub_markdown(self, path: Path) -> None:
        """Löscht eine UB-Markdown-Datei, falls vorhanden."""
        ...


class SequencePlanRepository(Protocol):
    """Contract for sequence markdown file lifecycle and partial table updates."""

    def resolve_sequence_path(self, *, table: PlanTableData, sequence_name: str) -> Path:
        """Return the canonical sequence file path for one plan/sequence pair."""
        ...

    def ensure_sequence_document(self, *, table: PlanTableData, sequence_name: str) -> Path:
        """Create a sequence markdown file when it is missing and return its path."""
        ...

    def list_sequence_documents(self, table: PlanTableData) -> list[Path]:
        """List all sequence markdown files that currently exist for one course plan."""
        ...

    def read_sequence_name(self, sequence_path: Path) -> str:
        """Read the ``Sequenzname`` frontmatter field of a sequence file."""
        ...

    def is_trivial(self, sequence_path: Path) -> bool:
        """Check whether a sequence file carries no content beyond its structural scaffolding."""
        ...

    def delete_if_trivial(self, sequence_path: Path) -> bool:
        """Delete a sequence file if ``is_trivial`` finds no content left; return whether deleted."""
        ...

    def read_brainstorming(self, sequence_path: Path) -> str:
        """Read the editable brainstorming section from a sequence markdown file."""
        ...

    def read_ladder_ablage(self, sequence_path: Path) -> SequenceLadder:
        """Read the ladder's Ablage (rung 0 = "Ablage 1"; empty without section); raises ``LadderFormatError``."""
        ...

    def write_ladder_ablage(self, *, sequence_path: Path, ablage: SequenceLadder) -> None:
        """Write only the Ablage section (before ``## Export``); an empty Ablage removes it."""
        ...

    def write_brainstorming(self, *, sequence_path: Path, brainstorming_text: str) -> None:
        """Persist only the brainstorming section while preserving the remaining file."""
        ...

    def replace_trailing_table(self, *, sequence_path: Path, table_lines: list[str]) -> None:
        """Replace only the trailing markdown table in a sequence file."""
        ...

    def render_markdown_table(self, *, headers: Sequence[str], rows: Sequence[ExportTableRow]) -> list[str]:
        """Render rows (one `ExportCell` per column) into markdown table lines."""
        ...

    def read_goal_and_focus_competencies(self, sequence_path: Path) -> tuple[str, tuple[str, ...]]:
        """Read the ``Sequenzziel``/``Leitkompetenzen`` frontmatter fields of a sequence file.

        ``Leitkompetenzen`` is a mandatory YAML list (may be empty); a scalar or an
        entry violating the list invariant is invalid data and raises.

        Returns:
            A ``(sequenzziel, leitkompetenzen)`` tuple; empty values if unset.
        """
        ...

    def write_goal_and_focus_competencies(
        self, *, sequence_path: Path, sequenzziel: str, leitkompetenzen: tuple[str, ...]
    ) -> None:
        """Persist ``Sequenzziel``/``Leitkompetenzen`` into the frontmatter, preserving the rest of the file."""
        ...


class FileRelationRegistryRepository(Protocol):
    """Contract for persistent file relation snapshots used by cross-file write flows."""

    def load_snapshot(self) -> FileRelationRegistrySnapshot:
        """Load the persisted relation snapshot from storage."""
        ...

    def save_snapshot(self, snapshot: FileRelationRegistrySnapshot) -> None:
        """Persist a complete relation snapshot to storage."""
        ...
