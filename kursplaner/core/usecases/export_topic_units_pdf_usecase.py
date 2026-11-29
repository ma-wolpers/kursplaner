"""Use Case: Export einer Themen-Sequenz als PDF/Markdown.

Exportiert die Sequenz der ausgewählten Einheit: alle Einheiten mit demselben
Oberthema, auch wenn anderes dazwischen liegt (`topic_sequence_runs.group_into_sequences`,
dieselbe Regel wie der Sequenzdatei-Sync); eine einzelne Einheit mit Oberthema
wird allein exportiert.
Zusätzlich werden Sequenzziel und Leitkompetenzen aus der persistenten
Sequenzdatei geladen (deren Export-Tabelle beim Export aktualisiert wird) und im
Kopf des Dokuments angezeigt – das Sequenzziel nur, wenn es gesetzt ist; ein
leeres Sequenzziel entfällt ohne Hinweis (Wunsch der Nutzerin 2026-11-29).
Aufbau des Dokuments nach der Ref-Vorlage „Sequenzplan“: Exportdatum, Titel,
Kurszeile, Kopfblock (`TopicUnitsPdfDocument.meta_rows`: Thema der Sequenz,
ggf. Sequenzziel, vorrangig geförderte Kompetenz(en)), Tabelle
(`sequence_export_table`). Nur im Dokument (nicht in der Sequenzdatei) beginnen
Stunden- und Sequenzziel mit „Die SuS können “ und jede Kompetenz
(Kompetenzbezug, nicht leere Leitkompetenzen) mit „Die SuS “.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Protocol

from kursplaner.core.domain.day_column import DayColumn, day_for_row
from kursplaner.core.domain.export_date_formatting import extract_term_token, schoolyear_from_term
from kursplaner.core.domain.plan_table import PlanTableData
from kursplaner.core.domain.topic_sequence_runs import (
    EXPORTABLE_LESSON_TYPES,
    build_export_rows,
    compute_topic_sequences,
    find_sequence_for_row_index,
)
from kursplaner.core.domain.wiki_links import strip_wiki_link
from kursplaner.core.ports.sequence_export import ExportTableRow
from kursplaner.core.usecases.sequence_export_table import (
    EXPORT_TABLE_HEADERS,
    GOAL_SENTENCE_PREFIX,
    competency_sentences,
    document_row_cells,
    export_row_cells,
    text_cell,
    with_sentence_prefix,
)
from kursplaner.core.usecases.sync_sequence_export_table_usecase import SyncSequenceExportTableUseCase

SEQUENCE_PLAN_TITLE = "Sequenzplan"
"""Dokumenttitel des Sequenzplan-Exports (Ref-Vorlage)."""


@dataclass(frozen=True)
class TopicUnitsPdfDocument:
    """Vollständige, medienneutrale Renderdaten des Sequenzplan-Exports (PDF/Markdown).

    Die Spaltenüberschriften sind fester Teil des Exportformats und stehen
    deshalb nicht hier, sondern einzig in `sequence_export_table.EXPORT_TABLE_HEADERS`;
    die Zeilen des Kopfblocks (Labels und welche Zeile erscheint) einzig in `meta_rows`.

    Attributes:
        document_title: Dokumenttitel (``"Sequenzplan"``), auch PDF-Metadatentitel.
        export_date_text: Formatiertes Exportdatum (``TT.MM.JJJJ``).
        course_line: Kurszeile ``"Fach Lerngruppe Schuljahr Hj. X"``.
        sequence_topic: Thema der Sequenz (Oberthema, Klartext).
        leitkompetenzen: Vorrangig geförderte Kompetenzen als Sätze („Die SuS …“).
        rows: Tabellenzeilen (`ExportCell` je Spalte), Kompetenzbezug mit „Die SuS …“,
            Stundenziel mit „Die SuS können …“.
        sequenzziel: Sequenzziel als Satz („Die SuS können …“); ``""`` = nicht
            gesetzt, die Zeile entfällt dann im Kopfblock.
    """

    document_title: str
    export_date_text: str
    course_line: str
    sequence_topic: str
    leitkompetenzen: tuple[str, ...]
    rows: tuple[ExportTableRow, ...]
    sequenzziel: str = ""

    def meta_rows(self) -> tuple[tuple[str, tuple[str, ...]], ...]:
        """Zeilen des Kopfblocks als ``(Label, Wertzeilen)`` – einzige Stelle für Labels und Auswahl.

        Thema und Kompetenzen stehen immer da (leere Wertzeilen zeigt jedes
        Medium als „nicht gesetzt“); das Sequenzziel nur, wenn es gesetzt ist.
        Die Renderer (Markdown, PDF) setzen nur noch Label und Zeilen.

        Returns:
            Die Zeilen in Anzeigereihenfolge, z. B.
            ``(("Thema der Sequenz:", ("Brüche",)), ("Sequenzziel:", ("Die SuS können …",)), …)``.
        """
        rows: list[tuple[str, tuple[str, ...]]] = [(META_LABEL_TOPIC, text_cell(self.sequence_topic))]
        goal = text_cell(self.sequenzziel)
        if goal:
            rows.append((META_LABEL_GOAL, goal))
        rows.append((META_LABEL_FOCUS, tuple(entry for entry in self.leitkompetenzen if entry.strip())))
        return tuple(rows)


META_LABEL_TOPIC = "Thema der Sequenz:"
META_LABEL_GOAL = "Sequenzziel:"
META_LABEL_FOCUS = "Vorrangig geförderte Kompetenz(en):"


@dataclass(frozen=True)
class ExportTopicUnitsPdfResult:
    """Rückgabe des Use Cases mit Zielpfad, Kurszeile und Sequenz-Metadaten.

    Attributes:
        output_path: Geschriebene Datei.
        title: Kurszeile (für Statusmeldungen der GUI).
        row_count: Anzahl exportierter Einheiten.
        sequence_path: Aktualisierte Sequenzdatei.
        sequenzziel: Sequenzziel wie gespeichert (im Dokument nur, wenn gesetzt).
        leitkompetenzen: Vorrangig geförderte Kompetenzen.
    """

    output_path: Path
    title: str
    row_count: int
    sequence_path: Path
    sequenzziel: str
    leitkompetenzen: tuple[str, ...]


class TopicUnitsPdfRendererPort(Protocol):
    """Port zum Rendern eines fachlich vorbereiteten Sequenz-Exports als PDF."""

    def render(self, document: TopicUnitsPdfDocument, output_path: Path) -> None:
        """Schreibt das PDF-Dokument an den angegebenen Zielpfad."""


class ExportTopicUnitsPdfUseCase:
    """Exportiert die Sequenz (alle Läufe ihres Oberthemas) einer ausgewählten Unterrichts- oder LZK-Einheit."""

    def __init__(self, *, renderer: TopicUnitsPdfRendererPort, sequence_export_sync: SyncSequenceExportTableUseCase):
        """Initialisiert den Use Case mit Renderer und Sequenzdatei-Synchronisation.

        Args:
            renderer: Konkreter Renderer (PDF oder Markdown), der das
                vorbereitete Dokument tatsächlich schreibt.
            sequence_export_sync: Use Case, der die persistente Sequenzdatei
                (Export-Tabelle, Sequenzziel/Leitkompetenzen) aktuell hält.
        """
        self._renderer = renderer
        self._sequence_export_sync = sequence_export_sync

    def execute(
        self,
        *,
        table: PlanTableData,
        day_columns: list[DayColumn],
        selected_row_index: int,
        output_path: Path,
        export_date: date,
    ) -> ExportTopicUnitsPdfResult:
        """Exportiert die Sequenz, die die ausgewählte Einheit enthält.

        Args:
            table: Aktuell geladene Planungstabelle.
            day_columns: Vollständige, unprojizierte Tagesliste in
                chronologischer Reihenfolge (`app.raw_day_columns`), damit die
                Sequenz-Erkennung unabhängig von Sichtbarkeits-Einstellungen ist.
            selected_row_index: Stabiler Zeilenindex der ausgewählten Einheit.
            output_path: Zielpfad der PDF-/Markdown-Ausgabedatei.
            export_date: Datum, das als Exportdatum im Dokument erscheint.

        Returns:
            Ergebnis mit Zielpfad, Titel, Zeilenanzahl sowie Pfad und
            aktuellem Sequenzziel/Leitkompetenzen der persistenten Sequenzdatei.

        Raises:
            RuntimeError: Wenn keine gültige Einheit ausgewählt ist, sie nicht
                exportierbar ist, kein Oberthema trägt oder die Sequenz keine
                exportierbaren Zeilen enthält.
        """
        selected_day = day_for_row(day_columns, selected_row_index)
        if selected_day is None:
            raise RuntimeError("Es ist keine gueltige Einheit ausgewaehlt.")

        selected_type = selected_day.lesson_type()
        if selected_type not in EXPORTABLE_LESSON_TYPES:
            raise RuntimeError("Der Export ist nur fuer Unterrichts- oder LZK-Einheiten verfuegbar.")

        # min_members=1: auch eine einzelne Einheit mit Oberthema ist exportierbar.
        sequences = compute_topic_sequences(day_columns, min_members=1)
        sequence = find_sequence_for_row_index(sequences, selected_row_index)
        if sequence is None or not sequence.oberthema:
            raise RuntimeError("Die ausgewaehlte Einheit hat kein Oberthema.")

        rows = build_export_rows(day_columns, sequence.member_row_indices)
        if not rows:
            raise RuntimeError("Keine Einheiten fuer das ausgewaehlte Oberthema gefunden.")

        term_token = extract_term_token(table)
        halfyear = term_token[-1]
        schoolyear = schoolyear_from_term(term_token)

        subject = str(table.metadata.get("Kursfach", "")).strip() or "Fach"
        group = strip_wiki_link(str(table.metadata.get("Lerngruppe", ""))).strip() or "Lerngruppe"
        title = f"{subject} {group} {schoolyear} Hj. {halfyear}"

        table_rows = tuple(export_row_cells(row) for row in rows)
        sync_result = self._sequence_export_sync.execute(
            table=table,
            oberthema=sequence.oberthema,
            headers=EXPORT_TABLE_HEADERS,
            rows=table_rows,
        )

        document = TopicUnitsPdfDocument(
            document_title=SEQUENCE_PLAN_TITLE,
            export_date_text=export_date.strftime("%d.%m.%Y"),
            course_line=title,
            sequence_topic=sequence.oberthema,
            leitkompetenzen=competency_sentences(sync_result.leitkompetenzen),
            rows=tuple(document_row_cells(row) for row in table_rows),
            sequenzziel=with_sentence_prefix(sync_result.sequenzziel, GOAL_SENTENCE_PREFIX),
        )

        self._renderer.render(document, output_path)
        return ExportTopicUnitsPdfResult(
            output_path=output_path,
            title=title,
            row_count=len(rows),
            sequence_path=sync_result.sequence_path,
            sequenzziel=sync_result.sequenzziel,
            leitkompetenzen=sync_result.leitkompetenzen,
        )
