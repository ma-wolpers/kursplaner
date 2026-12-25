"""Exportiert den Kompetenzhorizont (KH) einer LZK als Markdown + PDF und pflegt die LZK.

Fachliche Identität eines KH ist **LZK + bereinigte Themenwahl** (gespeicherte
Liste ohne nicht mehr verfügbare Themen). Der Dateipfad ist frei wählbar und
keine Identität; die in ``Kompetenzhorizont`` verlinkte Datei ist der
*kanonische aktuelle Speicherort* der KH-Instanz der LZK.

Drei Fälle beim erneuten Export:

* gleiche LZK + gleiche Themenwahl + gleicher Pfad → bestehender KH wird
  aktualisiert (Merge-Quelle: diese Datei, Bewertungen bleiben),
* gleiche LZK + gleiche Themenwahl + neuer Pfad → dieselbe Identität am neuen
  kanonischen Speicherort: Link wird aktualisiert, Merge-Quelle ist die neue
  Zieldatei falls vorhanden, sonst die bisher verlinkte; die alte Datei bleibt,
* gleiche LZK + andere Themenwahl → neue Identität: ``Oberthema`` und Link
  zeigen auf den neuen KH, der alte bleibt als Datei liegen; Merge nur aus
  einer bewusst gewählten, bereits existierenden Zieldatei.

Seit 2026-12-09 wählt die Nutzerin je Export die **Dateien** (Markdown und PDF,
nur Markdown, nur PDF) und die **Zielarten** (Teil-/Sonderziele); beides gilt
für jede geschriebene Datei und wird in der LZK gemerkt
(`expected_horizon_export_choice`). Eine KH-Instanz ist deshalb ein Dateistamm,
der als ``.md`` und/oder ``.pdf`` existiert (`existing_horizon_file`); der Link
zeigt immer auf den Stamm. Gemergt wird nur, wenn Markdown entsteht.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Sequence

from kursplaner.core.config.path_store import infer_obsidian_vault_root
from kursplaner.core.domain.day_column import DayColumn, day_for_row
from kursplaner.core.domain.expected_horizon_export_choice import (
    HorizonExportChoice,
    HorizonExportFormat,
    choice_from_lzk_yaml,
    with_choice_fields,
)
from kursplaner.core.domain.expected_horizon_files import (
    build_horizon_link,
    default_lzk_horizon_filename,
    existing_horizon_file,
    resolve_horizon_link,
)
from kursplaner.core.domain.expected_horizon_pdf_layout import ExpectedHorizonPdfLayout
from kursplaner.core.domain.oberthema_values import OBERTHEMA_KEY, encode_oberthemen
from kursplaner.core.domain.plan_table import LessonYamlData, PlanTableData, parse_plan_row_date
from kursplaner.core.ports.file_queries import FileQueries
from kursplaner.core.ports.repositories import LessonRepository
from kursplaner.core.usecases.expected_horizon_topic_query_usecase import (
    ExpectedHorizonTopicOptions,
    ExpectedHorizonTopicQueryUseCase,
)
from kursplaner.core.usecases.export_expected_horizon_usecase import ExportExpectedHorizonUseCase

KH_LINK_KEY = "Kompetenzhorizont"


@dataclass(frozen=True)
class LzkHorizonProposal:
    """Vorschlag für einen LZK-KH-Export: Themenoptionen, Identität und Speicherort.

    Args:
        options: Kandidaten, Vorbelegung und Warnungen (siehe `ExpectedHorizonTopicQueryUseCase`).
        lesson_path: Aufgelöster Pfad der LZK-Datei.
        lzk_date: Datum der LZK (Stichtag).
        course_dir: Aufgelöster Kursordner (Startordner des Speichern-Dialogs).
        vault_root: Obsidian-Vault-Wurzel oder ``None``.
        current_path: Kanonischer Speicherort (``<stamm>.md``) des bisherigen KH,
            falls zu dessen Stamm eine Datei existiert (`existing_horizon_file`),
            sonst ``None``.
        stored_choice: In der LZK gemerkte Exportauswahl (Vorbelegung des Dialogs).
    """

    options: ExpectedHorizonTopicOptions
    lesson_path: Path
    lzk_date: date
    course_dir: Path
    vault_root: Path | None
    current_path: Path | None
    stored_choice: HorizonExportChoice = HorizonExportChoice()

    @property
    def stored_selection(self) -> tuple[str, ...]:
        """Die bereinigte gespeicherte Themenwahl (ohne nicht verfügbare Themen, chronologisch)."""
        return self.options.ordered_selection(self.options.stored)

    def is_same_identity(self, selection: Sequence[str]) -> bool:
        """``True``, wenn die Auswahl dem bisherigen KH der LZK entspricht und dieser existiert."""
        stored = self.stored_selection
        return bool(stored) and self.current_path is not None and self.options.ordered_selection(selection) == stored

    def default_output_path(
        self, selection: Sequence[str], export_format: HorizonExportFormat, *, now: datetime
    ) -> Path:
        """Default für den Speichern-Dialog: bisheriger Stamm bei gleicher Identität, sonst neuer Name.

        Die Endung folgt dem Format (`HorizonExportFormat.primary_extension`):
        ``.md``, sobald Markdown entsteht, sonst ``.pdf``.
        """
        if self.is_same_identity(selection) and self.current_path is not None:
            base = self.current_path
        else:
            topics = self.options.ordered_selection(selection)
            base = self.course_dir / default_lzk_horizon_filename(topics, lzk_date=self.lzk_date, created_at=now)
        return base.with_suffix(export_format.primary_extension)


@dataclass(frozen=True)
class ExportLzkExpectedHorizonResult:
    """Ergebnis eines LZK-KH-Exports.

    Args:
        markdown_path: Tatsächlich geschriebene Markdown-Datei (neuer kanonischer
            Speicherort, ggf. „Name (neu)“; die LZK verlinkt genau sie); ``None``,
            wenn das Format kein Markdown enthält.
        pdf_path: Tatsächlich geschriebene PDF-Datei; ``None`` ohne PDF.
        title: Titel des KH.
        row_count: Anzahl Zielzeilen.
        oberthemen: Gespeicherte Themenwahl (chronologisch, erstes = Haupt-Oberthema).
        removed_unavailable: Aus der LZK entfernte, nicht mehr verfügbare Themen.
        link_written: ``False``, wenn die Datei außerhalb des Vaults liegt (kein Link).
        same_identity: ``True``, wenn es derselbe KH wie bisher ist.
        notices: Hinweise der Exporte (anderer Name, PDF nicht geöffnet).
    """

    markdown_path: Path | None
    pdf_path: Path | None
    title: str
    row_count: int
    oberthemen: tuple[str, ...]
    removed_unavailable: tuple[str, ...]
    link_written: bool
    same_identity: bool
    notices: tuple[str, ...] = ()


class ExportLzkExpectedHorizonUseCase:
    """Exportiert den KH einer LZK (Markdown + PDF) und speichert Themenwahl und Link in der LZK."""

    def __init__(
        self,
        *,
        lesson_repo: LessonRepository,
        export_markdown_usecase: ExportExpectedHorizonUseCase,
        export_pdf_usecase: ExportExpectedHorizonUseCase,
        topic_query: ExpectedHorizonTopicQueryUseCase | None = None,
        file_queries: FileQueries,
    ) -> None:
        """Initialisiert den Use Case.

        Args:
            lesson_repo: Port für Laden/Speichern der LZK-Datei.
            export_markdown_usecase: Markdown-Export mit Leser für die Merge-Quelle.
            export_pdf_usecase: PDF-Export.
            topic_query: Kandidatenabfrage (Default: neue Instanz).
            file_queries: Dateisystem-Abfragen (Port, Prinzip F Etappe B).
        """
        self.file_queries = file_queries
        self._lesson_repo = lesson_repo
        self._export_markdown_usecase = export_markdown_usecase
        self._export_pdf_usecase = export_pdf_usecase
        self._topic_query = topic_query or ExpectedHorizonTopicQueryUseCase()

    def _require_lzk(self, raw_day_columns: list[DayColumn], anchor_row_index: int) -> DayColumn:
        day = day_for_row(raw_day_columns, anchor_row_index)
        if day is None or not day.is_lzk():
            raise RuntimeError("Die ausgewählte Spalte ist keine LZK.")
        link = day.link
        if not isinstance(link, Path) or not self.file_queries.is_file(link):
            raise RuntimeError("Für die ausgewählte LZK ist keine verlinkte Einheitsdatei vorhanden.")
        return day

    def build_proposal(
        self, *, table: PlanTableData, raw_day_columns: list[DayColumn], anchor_row_index: int
    ) -> LzkHorizonProposal:
        """Ermittelt Themenoptionen, bisherigen KH und Speicherort-Basis für die gewählte LZK.

        Raises:
            RuntimeError: Keine LZK, fehlende Datei/Datum, ungültiges LZK-Oberthema
                oder keine Kandidaten.
        """
        day = self._require_lzk(raw_day_columns, anchor_row_index)
        options = self._topic_query.query(raw_day_columns=raw_day_columns, anchor_row_index=anchor_row_index)
        lzk_date = parse_plan_row_date(day.datum)
        assert lzk_date is not None  # die Abfrage lehnt Anker ohne Datum ab

        course_dir = self.file_queries.real_path(table.markdown_path.parent)
        vault_root = infer_obsidian_vault_root(course_dir, self.file_queries)
        linked = resolve_horizon_link(day.yaml.get(KH_LINK_KEY, ""), course_dir=course_dir, vault_root=vault_root)
        current_path = (
            self.file_queries.real_path(linked)
            if linked is not None and existing_horizon_file(linked, self.file_queries) is not None
            else None
        )
        assert isinstance(day.link, Path)
        return LzkHorizonProposal(
            options=options,
            lesson_path=self.file_queries.real_path(day.link),
            lzk_date=lzk_date,
            course_dir=course_dir,
            vault_root=vault_root,
            current_path=current_path,
            stored_choice=choice_from_lzk_yaml(day.yaml),
        )

    @staticmethod
    def _created_at_iso(now_dt: datetime | None) -> str:
        current = now_dt or datetime.now().astimezone()
        return current.replace(microsecond=0).isoformat(timespec="seconds")

    def _merge_source(self, proposal: LzkHorizonProposal, markdown_path: Path, same_identity: bool) -> Path | None:
        """Merge-Quelle nach den drei Identitätsfällen (siehe Modul-Docstring)."""
        if self.file_queries.is_file(markdown_path):
            return markdown_path
        if same_identity and proposal.current_path is not None:
            return proposal.current_path
        return None

    def execute(
        self,
        *,
        table: PlanTableData,
        raw_day_columns: list[DayColumn],
        proposal: LzkHorizonProposal,
        selection: Sequence[str],
        output_path: Path,
        export_date: date,
        created_at: datetime | None = None,
        pdf_layout: ExpectedHorizonPdfLayout | None = None,
        choice: HorizonExportChoice = HorizonExportChoice(),
    ) -> ExportLzkExpectedHorizonResult:
        """Schreibt die gewählten Dateien und aktualisiert Themenwahl, Link und Exportauswahl der LZK.

        Args:
            table: Geladene Planungstabelle.
            raw_day_columns: Vollständige, unprojizierte Tagesliste.
            proposal: Ergebnis von `build_proposal`.
            selection: Gewählte Themen (werden bereinigt und chronologisch sortiert).
            output_path: Im Speichern-Dialog gewählter Pfad; nur der Stamm zählt
                (``<stamm>.md``/``<stamm>.pdf`` je nach Format).
            export_date: Exportdatum.
            created_at: Zeitstempel für ``created_at`` (Default: jetzt).
            pdf_layout: Darstellungsoptionen nur für das PDF (Aufgaben-Spalte,
                Schriftgröße); ``None`` = Standardlayout.
            choice: Dateien und Zielarten; gilt für jede geschriebene Datei und
                wird in der LZK gemerkt (`with_choice_fields`).

        Raises:
            RuntimeError: Bei leerer Auswahl oder wenn keine Stunden einfließen.
        """
        topics = proposal.options.ordered_selection(selection)
        if not topics:
            raise RuntimeError("Es ist kein Oberthema ausgewählt.")
        resolved = self.file_queries.real_path(output_path)
        markdown_path, pdf_path = resolved.with_suffix(".md"), resolved.with_suffix(".pdf")
        same_identity = proposal.is_same_identity(topics)
        cutoff = proposal.options.cutoff
        fmt = choice.export_format
        common = dict(
            table=table,
            raw_day_columns=raw_day_columns,
            oberthemen=topics,
            cutoff=cutoff,
            export_date=export_date,
            goals=choice.goals,
        )

        markdown_result = pdf_result = None
        if fmt.writes_markdown:
            merge_source = self._merge_source(proposal, markdown_path, same_identity)
            markdown_result = self._export_markdown_usecase.execute(
                **common, output_path=markdown_path, merge_source=merge_source
            )
        if fmt.writes_pdf:
            pdf_result = self._export_pdf_usecase.execute(**common, output_path=pdf_path, layout=pdf_layout)
        results = [result for result in (markdown_result, pdf_result) if result is not None]
        first_result = results[0]  # Markdown, falls geschrieben, sonst PDF (gleiche Sections)
        written_markdown = markdown_result.output_path if markdown_result is not None else None

        link_target = written_markdown or markdown_path
        link = build_horizon_link(link_target, course_dir=proposal.course_dir, vault_root=proposal.vault_root)
        group_name = str(table.metadata.get("Lerngruppe", ""))
        lesson = self._lesson_repo.load_lesson_yaml(proposal.lesson_path)
        yaml_data = dict(lesson.data) if isinstance(lesson.data, dict) else {}
        yaml_data[OBERTHEMA_KEY] = encode_oberthemen(first_result.oberthemen or topics, group_name)
        yaml_data[KH_LINK_KEY] = link or ""
        yaml_data["created_at"] = self._created_at_iso(created_at)
        yaml_data = with_choice_fields(yaml_data, choice)
        self._lesson_repo.save_lesson_yaml(LessonYamlData(lesson_path=proposal.lesson_path, data=yaml_data))

        return ExportLzkExpectedHorizonResult(
            markdown_path=written_markdown,
            pdf_path=pdf_result.output_path if pdf_result is not None else None,
            title=first_result.title,
            row_count=first_result.row_count,
            oberthemen=first_result.oberthemen or topics,
            removed_unavailable=proposal.options.unavailable_stored,
            link_written=link is not None,
            same_identity=same_identity,
            notices=tuple(notice for result in results for notice in result.notices),
        )
