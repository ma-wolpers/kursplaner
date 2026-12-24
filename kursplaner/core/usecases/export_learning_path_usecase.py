"""Use Case: Export einer Sequenz als Lernstrecke (Schülerblatt, PDF A4 hoch).

Die Lernstrecke zeigt dieselbe Sequenz wie der Sequenzplan (gemeinsame Quelle
`sequence_export_source.load_sequence_export`), aber an die Lerngruppe
gerichtet: oben das Sequenzziel als „Ihr könnt …“ mit den Leitkompetenzen als
„Wir …“ darunter, links ein Pfeil von der ersten Stunde (unten) bis zum
Sequenzziel, an jeder Markierung Datum (``TT.MM.JJ``), Stundenthema,
Stundenziel („Ihr könnt …“) und vorrangige Kompetenz („Wir …“). Material wird
nicht exportiert.

Das Sequenzziel ist Pflicht (Entscheidung der Nutzerin 2026-11-30): Ohne
Sequenzziel bricht `prepare` mit `MissingSequenceGoalError` ab. Damit die GUI
das **vor** dem Speichern-Dialog melden kann, ist der Export in zwei Schritte
geteilt: `prepare` (Auswahl, Sequenzdatei-Sync, Pflichtprüfung, Dokument) und
`render` (Datei schreiben).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from kursplaner.core.domain.day_column import DayColumn
from kursplaner.core.domain.plan_table import PlanTableData
from kursplaner.core.domain.topic_sequence_runs import TopicUnitExportRow
from kursplaner.core.domain.wiki_links import wiki_link_display_text
from kursplaner.core.ports.export_publisher import ExportPublisher, PublishedExport
from kursplaner.core.ports.sequence_export import ExportCell
from kursplaner.core.usecases.sequence_export_source import load_sequence_export
from kursplaner.core.usecases.sequence_export_table import (
    COMPETENCY_SENTENCE_PREFIX,
    GOAL_SENTENCE_PREFIX,
    LEARNER_COMPETENCY_PREFIX,
    LEARNER_GOAL_PREFIX,
    competency_sentences,
    entries_cell,
    text_cell,
    with_sentence_prefix,
)
from kursplaner.core.usecases.sync_sequence_export_table_usecase import SyncSequenceExportTableUseCase

LEARNING_PATH_TITLE = "Lernstrecke"
"""Dokumenttitel der Lernstrecke (PDF-Metadaten und Vorschlag für den Dateinamen)."""


class MissingSequenceGoalError(RuntimeError):
    """Die Sequenz hat kein Sequenzziel; die Lernstrecke braucht es als oberstes Ziel."""


@dataclass(frozen=True)
class LearningPathStation:
    """Eine Markierung am Pfeil der Lernstrecke (eine Einheit der Sequenz).

    Attributes:
        date_text: Datum ``TT.MM.JJ`` bzw. der rohe Datumswert, wenn nicht parsebar.
        topic: Stundenthema (Zeilen).
        goal: Stundenziel als „Ihr könnt …“ (erste Zeile mit Satzanfang); leer bei LZK ohne Ziel.
        competencies: Vorrangige Kompetenz als „Wir …“ (höchstens ein Eintrag).
    """

    date_text: str
    topic: ExportCell
    goal: ExportCell
    competencies: ExportCell


@dataclass(frozen=True)
class LearningPathDocument:
    """Medienneutrale Renderdaten der Lernstrecke.

    Attributes:
        document_title: ``"Lernstrecke"`` (PDF-Metadaten).
        sequence_topic: Thema der Sequenz (klein über dem Sequenzziel).
        goal: Sequenzziel als „Ihr könnt …“ (Zeilen, nie leer).
        goal_competencies: Leitkompetenzen als „Wir …“ (darf leer sein).
        stations: Markierungen in chronologischer Reihenfolge (erste Stunde
            zuerst); der Renderer zeichnet sie von unten nach oben.
    """

    document_title: str
    sequence_topic: str
    goal: ExportCell
    goal_competencies: tuple[str, ...]
    stations: tuple[LearningPathStation, ...]


class LearningPathRendererPort(Protocol):
    """Port zum Rendern einer vorbereiteten Lernstrecke."""

    export_kind: str
    """Inhaltsart der erzeugten Datei für `ExportPublisher` (``"pdf"`` oder ``"md"``)."""

    def render(self, document: LearningPathDocument) -> bytes:
        """Rendert die Lernstrecke im Speicher."""


def short_date_text(row: TopicUnitExportRow) -> str:
    """Datum einer Einheit für die Lernstrecke: ``TT.MM.JJ`` ohne Wochentag und Uhrzeit.

    Args:
        row: Export-DTO der Einheit.

    Returns:
        Z. B. ``"07.09.26"``; ohne parsebares Datum der rohe Datumswert.
    """
    if row.datum is not None:
        return row.datum.strftime("%d.%m.%y")
    return row.datum_raw.strip()


def learner_goal_cell(text: str) -> ExportCell:
    """Zielzeilen in „Ihr könnt“-Form (nur die erste Zeile erhält den Satzanfang).

    Ein bereits ausformuliertes „Die SuS können …“ wird ersetzt, nicht ergänzt.

    Args:
        text: Ziel als Freitext (Sequenz- oder Stundenziel, ggf. Wiki-Link).

    Returns:
        Die Zeilen; leer bei leerem Ziel.
    """
    lines = text_cell(wiki_link_display_text(text))
    if not lines:
        return ()
    first = with_sentence_prefix(lines[0], LEARNER_GOAL_PREFIX, replaces=(GOAL_SENTENCE_PREFIX,))
    return (first, *lines[1:]) if first else lines[1:]


def learner_competencies(entries: tuple[str, ...]) -> tuple[str, ...]:
    """Kompetenzen in „Wir“-Form; ein ausformuliertes „Die SuS …“ wird ersetzt.

    Args:
        entries: Kompetenzen (Leitkompetenzen bzw. vorrangige Kompetenz).

    Returns:
        Je nicht leerem Eintrag ``"Wir <Eintrag>"``.
    """
    return competency_sentences(entries, LEARNER_COMPETENCY_PREFIX, replaces=(COMPETENCY_SENTENCE_PREFIX,))


def learning_path_station(row: TopicUnitExportRow) -> LearningPathStation:
    """Bildet eine Einheit auf eine Markierung der Lernstrecke ab (ohne Material).

    Args:
        row: Export-DTO der Einheit.

    Returns:
        Die Markierung mit Datum, Thema, Ziel („Ihr könnt …“) und vorrangiger
        Kompetenz („Wir …“, Anzeigename eines Kompetenznetz-Links).
    """
    focus = entries_cell((row.vorrangige_kompetenz,) if row.vorrangige_kompetenz else ())
    return LearningPathStation(
        date_text=short_date_text(row),
        topic=text_cell(row.stundenthema),
        goal=learner_goal_cell(row.stundenziel),
        competencies=learner_competencies(focus),
    )


class ExportLearningPathUseCase:
    """Exportiert die Sequenz der ausgewählten Einheit als Lernstrecke."""

    def __init__(
        self,
        *,
        renderer: LearningPathRendererPort,
        sequence_export_sync: SyncSequenceExportTableUseCase,
        publisher: ExportPublisher,
    ):
        """Initialisiert den Use Case.

        Args:
            renderer: Konkreter Renderer (PDF), der das Dokument im Speicher erzeugt.
            sequence_export_sync: Use Case, der die persistente Sequenzdatei
                (Export-Tabelle, Sequenzziel/Leitkompetenzen) aktuell hält.
            publisher: Schreibt die Datei an das Ziel (Sperr-Prüfung, atomar, ggf. Öffnen).
        """
        self._renderer = renderer
        self._sequence_export_sync = sequence_export_sync
        self._publisher = publisher

    def prepare(
        self,
        *,
        table: PlanTableData,
        day_columns: list[DayColumn],
        selected_row_index: int,
    ) -> LearningPathDocument:
        """Baut die Lernstrecke der Sequenz, die die ausgewählte Einheit enthält.

        Aktualisiert dabei – wie jeder Sequenzexport – die Export-Tabelle der
        Sequenzdatei und liest Sequenzziel und Leitkompetenzen frisch aus ihr.

        Args:
            table: Aktuell geladene Planungstabelle.
            day_columns: Vollständige, unprojizierte Tagesliste (`app.raw_day_columns`).
            selected_row_index: Stabiler Zeilenindex der ausgewählten Einheit.

        Returns:
            Das fertige `LearningPathDocument`.

        Raises:
            MissingSequenceGoalError: Wenn kein Sequenzziel eingetragen ist.
            RuntimeError: Bei ungültiger Auswahl (siehe `load_sequence_export`).
        """
        source = load_sequence_export(
            table=table,
            day_columns=day_columns,
            selected_row_index=selected_row_index,
            sequence_export_sync=self._sequence_export_sync,
        )
        goal = learner_goal_cell(source.sync_result.sequenzziel)
        if not goal:
            raise MissingSequenceGoalError(
                f"Für die Sequenz „{source.oberthema}“ ist kein Sequenzziel eingetragen. "
                "Die Lernstrecke braucht es als Ziel ganz oben – bitte zuerst in der Zeile "
                "„Sequenzziel“ eintragen."
            )
        return LearningPathDocument(
            document_title=LEARNING_PATH_TITLE,
            sequence_topic=source.oberthema,
            goal=goal,
            goal_competencies=learner_competencies(source.sync_result.leitkompetenzen),
            stations=tuple(learning_path_station(row) for row in source.rows),
        )

    def render(self, document: LearningPathDocument, output_path: Path) -> PublishedExport:
        """Rendert die vorbereitete Lernstrecke und schreibt sie über den Publisher.

        Args:
            document: Ergebnis von `prepare`.
            output_path: Im Speichern-Dialog gewählte Zieldatei.

        Returns:
            Tatsächlich geschriebene Datei und Hinweise des Exports.

        Raises:
            RuntimeError: Wenn die Lernstrecke auch mit kleinster Schrift nicht
                auf eine Seite passt (siehe Renderer).
            ExportFailedError: Nichts geschrieben (z. B. Ziel geöffnet).
        """
        return self._publisher.publish(self._renderer.export_kind, output_path, self._renderer.render(document))
