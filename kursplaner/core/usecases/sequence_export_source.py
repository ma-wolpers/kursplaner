"""Gemeinsame Datenquelle aller Exporte einer Sequenz (Sequenzplan, Lernstrecke).

Einzige Stelle für die fachliche Auswahl „Welche Einheiten gehören zum Export
der ausgewählten Einheit?“: ausgewählter Termin → exportierbarer Typ → seine
Sequenz (alle Läufe desselben Oberthemas, `topic_sequence_runs.group_into_sequences`;
auch eine einzelne Einheit mit Oberthema) → Exportzeilen. Danach wird die
persistente Sequenzdatei mit denselben Zellen aktualisiert und ihr aktuelles
Sequenzziel samt Leitkompetenzen zurückgegeben.

Jeder Export-Use-Case (`ExportTopicUnitsPdfUseCase`, `ExportLearningPathUseCase`)
baut sein Dokument nur noch aus `SequenceExportSource`; Auswahlregeln und
Fehlermeldungen existieren dadurch genau einmal.
"""

from __future__ import annotations

from dataclasses import dataclass

from kursplaner.core.domain.day_column import DayColumn, day_for_row
from kursplaner.core.domain.plan_table import PlanTableData
from kursplaner.core.domain.topic_sequence_runs import (
    EXPORTABLE_LESSON_TYPES,
    TopicUnitExportRow,
    build_export_rows,
    compute_topic_sequences,
    find_sequence_for_row_index,
)
from kursplaner.core.ports.sequence_export import ExportTableRow
from kursplaner.core.usecases.sequence_export_table import EXPORT_TABLE_HEADERS, export_row_cells
from kursplaner.core.usecases.sync_sequence_export_table_usecase import (
    SequenceExportSyncResult,
    SyncSequenceExportTableUseCase,
)


@dataclass(frozen=True)
class SequenceExportSource:
    """Fachdaten einer zu exportierenden Sequenz nach dem Sequenzdatei-Sync.

    Attributes:
        oberthema: Oberthema der Sequenz (Klartext).
        rows: Export-DTOs der Einheiten in chronologischer Reihenfolge.
        table_rows: Rohe Tabellenzellen je Einheit (`export_row_cells`, ohne
            Satzanfänge) – identisch mit der Tabelle in der Sequenzdatei.
        sync_result: Pfad der aktualisierten Sequenzdatei sowie deren
            aktuelles Sequenzziel und Leitkompetenzen (roh, wie gespeichert).
    """

    oberthema: str
    rows: tuple[TopicUnitExportRow, ...]
    table_rows: tuple[ExportTableRow, ...]
    sync_result: SequenceExportSyncResult


def load_sequence_export(
    *,
    table: PlanTableData,
    day_columns: list[DayColumn],
    selected_row_index: int,
    sequence_export_sync: SyncSequenceExportTableUseCase,
) -> SequenceExportSource:
    """Ermittelt die Sequenz der ausgewählten Einheit und aktualisiert ihre Sequenzdatei.

    Ablauf: Termin der Zeile finden, Typ gegen `EXPORTABLE_LESSON_TYPES`
    prüfen, Sequenz über `compute_topic_sequences(min_members=1)` und
    `find_sequence_for_row_index` bestimmen (auch eine einzelne Einheit mit
    Oberthema ist exportierbar), Exportzeilen bauen, dann die Export-Tabelle der
    Sequenzdatei ersetzen und Sequenzziel/Leitkompetenzen frisch auslesen.

    Args:
        table: Aktuell geladene Planungstabelle (Dateibenennung der Sequenzdatei).
        day_columns: Vollständige, unprojizierte Tagesliste in chronologischer
            Reihenfolge (`app.raw_day_columns`), damit die Erkennung unabhängig
            von Sichtbarkeits-Einstellungen ist.
        selected_row_index: Stabiler Zeilenindex der ausgewählten Einheit.
        sequence_export_sync: Use Case, der die Sequenzdatei aktuell hält.

    Returns:
        Die `SequenceExportSource` der Sequenz.

    Raises:
        RuntimeError: Wenn keine gültige Einheit ausgewählt ist, sie nicht
            exportierbar ist, kein Oberthema trägt oder die Sequenz keine
            exportierbaren Zeilen enthält.

    Example::

        source = load_sequence_export(table=t, day_columns=days, selected_row_index=4, sequence_export_sync=sync)
        source.oberthema, len(source.rows), source.sync_result.sequenzziel
        # -> ("Brüche", 6, "Brüche addieren")
    """
    selected_day = day_for_row(day_columns, selected_row_index)
    if selected_day is None:
        raise RuntimeError("Es ist keine gueltige Einheit ausgewaehlt.")

    if selected_day.lesson_type() not in EXPORTABLE_LESSON_TYPES:
        raise RuntimeError("Der Export ist nur fuer Unterrichts- oder LZK-Einheiten verfuegbar.")

    # min_members=1: auch eine einzelne Einheit mit Oberthema ist exportierbar.
    sequences = compute_topic_sequences(day_columns, min_members=1)
    sequence = find_sequence_for_row_index(sequences, selected_row_index)
    if sequence is None or not sequence.oberthema:
        raise RuntimeError("Die ausgewaehlte Einheit hat kein Oberthema.")

    rows = tuple(build_export_rows(day_columns, sequence.member_row_indices))
    if not rows:
        raise RuntimeError("Keine Einheiten fuer das ausgewaehlte Oberthema gefunden.")

    table_rows = tuple(export_row_cells(row) for row in rows)
    sync_result = sequence_export_sync.execute(
        table=table,
        oberthema=sequence.oberthema,
        headers=EXPORT_TABLE_HEADERS,
        rows=table_rows,
    )
    return SequenceExportSource(
        oberthema=sequence.oberthema,
        rows=rows,
        table_rows=table_rows,
        sync_result=sync_result,
    )
