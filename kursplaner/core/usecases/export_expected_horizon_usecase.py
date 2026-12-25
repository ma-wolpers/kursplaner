from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Protocol, Sequence

from kursplaner.core.domain.date_parsing import parse_day_date
from kursplaner.core.domain.day_column import DayColumn
from kursplaner.core.domain.expected_horizon import ExpectedHorizonLine, ExpectedHorizonSection, GoalKind
from kursplaner.core.domain.expected_horizon_cutoff import HorizonCutoff
from kursplaner.core.domain.expected_horizon_export_choice import HorizonGoalSelection
from kursplaner.core.domain.expected_horizon_files import default_adhoc_horizon_filename
from kursplaner.core.domain.expected_horizon_pdf_layout import ExpectedHorizonPdfLayout
from kursplaner.core.domain.expected_horizon_reconciliation import ReconciledHorizon, reconcile
from kursplaner.core.domain.export_date_formatting import extract_term_token, schoolyear_from_term
from kursplaner.core.domain.lesson_yaml_policy import lesson_list_entries
from kursplaner.core.domain.oberthema_values import normalize_oberthemen
from kursplaner.core.domain.plan_table import PlanTableData, parse_plan_row_date
from kursplaner.core.domain.wiki_links import strip_wiki_link, wiki_link_display_text
from kursplaner.core.ports.expected_horizon import ExistingExpectedHorizonReaderPort
from kursplaner.core.ports.export_publisher import ExportPublisher
from kursplaner.core.ports.file_queries import FileQueries

__all__ = [
    "ExpectedHorizonDocument",
    "ExpectedHorizonLine",
    "ExpectedHorizonRendererPort",
    "ExpectedHorizonSection",
    "ExportExpectedHorizonResult",
    "ExportExpectedHorizonUseCase",
    "GoalKind",
]


@dataclass(frozen=True)
class ExpectedHorizonDocument:
    """Render-DTO des Kompetenzhorizonts (Titel, Untertitel, Exportdatum, Sections).

    Bewusst im Use-Case-Modul und mit bereits formatierten Texten
    (``export_date_text``, ``datum`` als ``TT.MM.JJ``) — konsistent mit den
    Schwester-DTOs `TopicUnitsDocument` und `AchievementsReportDocument`. Die
    fachliche Zielstruktur (Sections/Zeilen) liegt in
    `core.domain.expected_horizon`.
    """

    title: str
    subtitle: str
    export_date_text: str
    sections: tuple[ExpectedHorizonSection, ...]

    @property
    def rows(self) -> tuple[ExpectedHorizonLine, ...]:
        """Alle Zielzeilen über alle Sections hinweg in Ausgabereihenfolge."""
        return tuple(line for section in self.sections for line in section.rows)


@dataclass(frozen=True)
class ExportExpectedHorizonResult:
    """Rückgabe des Use Cases mit Zielpfad, Titel, Anzahl Zeilen und exportierten Themen."""

    output_path: Path
    title: str
    row_count: int
    oberthemen: tuple[str, ...] = ()
    notices: tuple[str, ...] = ()


class ExpectedHorizonRendererPort(Protocol):
    """Port zum Rendern des Kompetenzhorizonts in ein Zielformat."""

    export_kind: str
    """Inhaltsart der erzeugten Datei für `ExportPublisher` (``"pdf"`` oder ``"md"``)."""

    def render(
        self,
        document: ExpectedHorizonDocument,
        *,
        reconciled: ReconciledHorizon | None = None,
        layout: ExpectedHorizonPdfLayout | None = None,
    ) -> bytes:
        """Rendert das Dokument im Speicher.

        Args:
            document: Render-DTO mit Sections.
            reconciled: Mit einer bestehenden Datei abgeglichene Sections
                (übernommene Bewertungen); Formate ohne Bewertungsspalten (PDF)
                ignorieren sie.
            layout: PDF-Darstellungsoptionen (Aufgaben-Spalte, Schriftgröße);
                ``None`` = Standardlayout. Markdown ignoriert sie.
        """


class ExportExpectedHorizonUseCase:
    """Exportiert den Kompetenzhorizont gewählter Oberthemen bis zum Stichtag (nur Unterrichtseinheiten)."""

    _EXPORT_ALLOWED_TYPES = {"Unterricht"}
    _COMPETENCY_PREFIX_RE = re.compile(r"^[A-Za-zÄÖÜäöü]{1,8}\s+\d+(?:\.\d+)*(?:\s*[-:–)]\s*|\s+)?")

    def __init__(
        self,
        renderer: ExpectedHorizonRendererPort,
        publisher: ExportPublisher,
        existing_reader: ExistingExpectedHorizonReaderPort | None = None,
        *,
        file_queries: FileQueries,
    ):
        """Initialisiert den Export mit Renderer, Publisher und optionalem Leser für die Merge-Quelle.

        Args:
            renderer: Zielformat-Renderer (erzeugt die Datei im Speicher).
            publisher: Schreibt die Datei an das Ziel (Sperr-Prüfung, atomar, ggf. Öffnen).
            existing_reader: Nur für Formate mit Bewertungsspalten (Markdown):
                liest eine bestehende KH-Datei, deren AFB/Aufg/Pkte übernommen werden.
            file_queries: Dateisystem-Abfragen (Port, Prinzip F Etappe B).
        """
        self.file_queries = file_queries
        self._renderer = renderer
        self._publisher = publisher
        self._existing_reader = existing_reader

    @staticmethod
    def _format_day_date(raw_value: object) -> str:
        """Formatiert einen Datumstext als ``TT.MM.JJ``; Unparsbares bleibt als Rohtext.

        Akzeptierte Eingabeformate kommen allein aus `date_parsing.parse_day_date`.
        """
        parsed = parse_day_date(raw_value)
        if parsed is None:
            return str(raw_value or "").strip()
        return parsed.strftime("%d.%m.%y")

    @classmethod
    def _strip_competency_prefix(cls, text: str) -> str:
        return cls._COMPETENCY_PREFIX_RE.sub("", str(text or "").strip()).strip()

    @classmethod
    def _goal_text(cls, entry: object) -> str:
        """Anzeigetext eines Ziels: Link-Titel (`wiki_link_display_text`) ohne Kompetenz-Präfix."""
        return cls._strip_competency_prefix(wiki_link_display_text(str(entry or "").strip()))

    @classmethod
    def _goals_for_day(
        cls, yaml_data: dict[str, object], selection: HorizonGoalSelection
    ) -> list[tuple[str, GoalKind]]:
        """Ziele einer Stunde in Ausgabereihenfolge: Stundenziel, dann die gewählten Zielarten.

        Welche Listenfelder einfließen, bestimmt allein *selection*
        (`HorizonGoalSelection.included_fields`). Bleibt kein Ziel übrig, steht
        eine leere „...“-Zeile da, damit die Stunde (Datum) im KH erhalten bleibt.

        Args:
            yaml_data: Kanonisiertes YAML der Stunde.
            selection: Gewählte Zielarten (Stundenziele immer).
        """
        goals: list[tuple[str, GoalKind]] = []
        lesson_goal = cls._goal_text(yaml_data.get("Stundenziel", ""))
        if lesson_goal:
            goals.append((lesson_goal, GoalKind.STUNDENZIEL))
        for kind, field_name in selection.included_fields():
            goals.extend((cls._goal_text(item), kind) for item in lesson_list_entries(yaml_data, field_name))
        goals = [(text, kind) for text, kind in goals if text]
        if not goals:
            goals.append(("", GoalKind.STUNDENZIEL))
        return [(f"... {text}" if text else "...", kind) for text, kind in goals]

    @classmethod
    def _lines_for_day(cls, day: DayColumn, selection: HorizonGoalSelection) -> list[ExpectedHorizonLine]:
        """Zielzeilen einer Unterrichtsstunde (Datum nur in der ersten Zeile)."""
        formatted_date = cls._format_day_date(day.datum)
        return [
            ExpectedHorizonLine(datum=formatted_date if index == 0 else "", ich_kann=goal, kind=kind)
            for index, (goal, kind) in enumerate(cls._goals_for_day(day.yaml, selection))
        ]

    @classmethod
    def _admitted_units(cls, raw_day_columns: list[DayColumn], cutoff: HorizonCutoff) -> list[DayColumn]:
        """Unterrichtsstunden, die der Stichtag zulässt (datumslose nie, ungültiges Oberthema nie)."""
        return [
            day
            for day in raw_day_columns
            if isinstance(day, DayColumn)
            and day.stundentyp in cls._EXPORT_ALLOWED_TYPES
            and cutoff.admits(parse_plan_row_date(day.datum))
            and not day.oberthema_state().is_invalid
        ]

    @classmethod
    def build_sections(
        cls,
        *,
        raw_day_columns: list[DayColumn],
        oberthemen: Sequence[str],
        cutoff: HorizonCutoff,
        goals: HorizonGoalSelection = HorizonGoalSelection(),
    ) -> tuple[ExpectedHorizonSection, ...]:
        """Baut je gewähltem Oberthema eine Section mit den zugelassenen Stunden.

        Die Auswahl wird duplikatfrei gemacht und **chronologisch nach erstem
        Auftreten** im zugelassenen Zeitraum sortiert (Planreihenfolge =
        chronologisch), unabhängig von der übergebenen Reihenfolge. Themen ohne
        zugelassene Stunde entfallen.

        Args:
            raw_day_columns: Vollständige, unprojizierte Tagesliste.
            oberthemen: Gewählte (entschlüsselte) Themen.
            cutoff: Stichtag des KH.
            goals: Gewählte Zielarten (Standard: alle).
        """
        wanted = set(normalize_oberthemen(oberthemen, ""))
        lines_by_topic: dict[str, list[ExpectedHorizonLine]] = {}
        for day in cls._admitted_units(raw_day_columns, cutoff):
            for topic in day.oberthemen():
                if topic in wanted:
                    lines_by_topic.setdefault(topic, []).extend(cls._lines_for_day(day, goals))
        return tuple(ExpectedHorizonSection(topic, tuple(lines)) for topic, lines in lines_by_topic.items())

    def default_adhoc_output_path(
        self,
        table: PlanTableData,
        *,
        topics: Sequence[str],
        cutoff: HorizonCutoff,
        now: datetime,
        extension: str,
    ) -> Path:
        """Default-Zielpfad eines Ad-hoc-KH ("Exportieren als…") im Kursordner.

        Nur ein Vorschlag für den Speichern-Dialog (siehe
        `expected_horizon_files.default_adhoc_horizon_filename`).
        """
        name = default_adhoc_horizon_filename(topics, cutoff_date=cutoff.day, created_at=now, extension=extension)
        return self.file_queries.real_path(table.markdown_path.parent) / name

    def execute(
        self,
        *,
        table: PlanTableData,
        raw_day_columns: list[DayColumn],
        oberthemen: Sequence[str],
        cutoff: HorizonCutoff,
        output_path: Path,
        export_date: date,
        merge_source: Path | None = None,
        layout: ExpectedHorizonPdfLayout | None = None,
        goals: HorizonGoalSelection = HorizonGoalSelection(),
    ) -> ExportExpectedHorizonResult:
        """Exportiert den Kompetenzhorizont der gewählten Oberthemen bis zum Stichtag.

        Args:
            table: Geladene Planungstabelle (Fach, Lerngruppe, Halbjahr).
            raw_day_columns: Vollständige, unprojizierte Tagesliste — ausgeblendete
                Spalten fehlen dadurch nicht im KH.
            oberthemen: Gewählte Themen (werden bereinigt und chronologisch sortiert).
            cutoff: Stichtag (`HorizonCutoff`).
            output_path: Zielpfad.
            export_date: Exportdatum.
            merge_source: Bestehende KH-Datei, deren Bewertungen übernommen werden
                (nur mit injiziertem Leser wirksam); ``None`` = kein Merge.
            layout: PDF-Darstellungsoptionen, unverändert an den Renderer
                durchgereicht; ``None`` = Standardlayout.
            goals: Gewählte Zielarten; gilt für jedes Format gleich (Standard: alle).

        Raises:
            RuntimeError: Bei leerer Auswahl oder wenn keine Stunden einfließen.
        """
        if not normalize_oberthemen(oberthemen, ""):
            raise RuntimeError("Es ist kein Oberthema ausgewählt.")
        sections = self.build_sections(
            raw_day_columns=raw_day_columns, oberthemen=oberthemen, cutoff=cutoff, goals=goals
        )
        if not sections:
            raise RuntimeError("Für die ausgewählten Oberthemen gibt es vor dem Stichtag keine Unterrichtsstunden.")

        term_token = extract_term_token(table)
        halfyear = term_token[-1]
        schoolyear = schoolyear_from_term(term_token)

        subject = str(table.metadata.get("Kursfach", "")).strip() or "Fach"
        group = strip_wiki_link(str(table.metadata.get("Lerngruppe", ""))).strip() or "Lerngruppe"
        topics = [section.oberthema for section in sections]
        title = f"Kompetenzhorizont: {', '.join(topics)}"
        subtitle = f"{subject} {group} {schoolyear} Hj. {halfyear}"

        document = ExpectedHorizonDocument(
            title=title,
            subtitle=subtitle,
            export_date_text=export_date.strftime("%d.%m.%Y"),
            sections=sections,
        )

        content = self._renderer.render(document, reconciled=self._reconcile(document, merge_source), layout=layout)
        published = self._publisher.publish(self._renderer.export_kind, output_path, content)
        return ExportExpectedHorizonResult(
            output_path=published.path,
            title=title,
            row_count=len(document.rows),
            oberthemen=tuple(topics),
            notices=published.notices,
        )

    def _reconcile(self, document: ExpectedHorizonDocument, merge_source: Path | None) -> ReconciledHorizon | None:
        """Gleicht das Dokument mit der Merge-Quelle ab (nur mit injiziertem Leser, sonst ``None``)."""
        if self._existing_reader is None:
            return None
        existing = self._existing_reader.read_existing_rows(merge_source) if merge_source is not None else []
        return reconcile(document.sections, existing)
