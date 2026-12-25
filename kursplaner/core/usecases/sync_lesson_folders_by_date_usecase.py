"""Use Case: Einheitsdateien nach ihrem Plandatum auf ``Einheiten/`` und ``Alteinheiten/`` verteilen.

Beim Programmstart gleicht der Kursplaner für jede Planungstabelle ab, in welchem
Einheitenordner jede verlinkte Stundendatei liegen soll. Die Regel kommt allein aus
:func:`~kursplaner.core.domain.lesson_directory.lesson_dir_name_for_date`:
vergangene Einheiten nach ``Alteinheiten/``, heutige und künftige nach
``Einheiten/``. Der Abgleich wirkt in beide Richtungen. Rutscht eine archivierte
Einheit durch Ausfall, Verschieben oder Undo wieder in die Zukunft, kommt sie
beim nächsten Start zurück.

Wiki-Links in der Plantabelle müssen nicht angepasst werden, weil
:func:`~kursplaner.core.domain.lesson_directory.managed_lesson_dir_names` beide
Ordner als Suchpfade aufführt.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

from kursplaner.core.domain.lesson_directory import lesson_dir_name_for_date, managed_lesson_dir_names
from kursplaner.core.domain.plan_table import COLUMN_DATUM, PlanTableData, parse_plan_row_date
from kursplaner.core.domain.wiki_links import first_wiki_link
from kursplaner.core.ports.file_queries import FileQueries
from kursplaner.core.ports.repositories import LessonFileRepository, LessonRepository


def _has_folder_prefix(inhalt: str) -> bool:
    """Prüft, ob der erste Wiki-Link einer ``Inhalt``-Zelle einen Ordnerpfad enthält.

    GRENZE: Links mit Ordnerpräfix (z. B. ``[[Einheiten/ab12cd]]``) werden vom
    Abgleich nicht verschoben. Die Link-Auflösung probiert für ein Ziel mit
    verwaltetem Ordnerpräfix keinen anderen Einheitenordner, ein Verschieben
    würde den Link also brechen. Der Kursplaner selbst schreibt nur reine Stems
    (`build_dataview_lesson_link`); solche Links entstehen nur von Hand.

    Args:
        inhalt: Rohwert der ``Inhalt``-Zelle.

    Returns:
        ``True``, wenn das Linkziel ``/`` oder ``\\`` enthält.
    """
    link = first_wiki_link(inhalt)
    if link is None:
        return False
    return "/" in link[0] or "\\" in link[0]


class SyncLessonFoldersByDateUseCase:
    """Verschiebt verlinkte Stundendateien in den Einheitenordner, der zu ihrem Datum passt.

    Für jede Datei, auf die die Plantabelle verweist, entscheidet das **späteste**
    gültige Datum aller Zeilen mit diesem Link. Zeigen eine vergangene und eine
    künftige Zeile auf dieselbe Datei, gehört sie nach ``Einheiten/``, und das
    Ergebnis hängt nicht von der Zeilenreihenfolge ab.

    Bewegt werden nur Dateien, die direkt in ``Einheiten/`` oder ``Alteinheiten/``
    des Plans liegen. Übersprungen werden:

    - Zeilen ohne gültiges Datum oder ohne auflösbaren Link,
    - Links mit Ordnerpräfix (siehe `_has_folder_prefix`),
    - Dateien, die schon im richtigen Ordner liegen,
    - Dateien, deren Zielpfad schon belegt ist (nichts wird überschrieben).

    Alle Dateioperationen laufen über den Port `LessonFileRepository`.
    """

    def __init__(
        self, lesson_repo: LessonRepository, lesson_file_repo: LessonFileRepository, *, file_queries: FileQueries
    ) -> None:
        """Nimmt die Ports für Link-Auflösung und Dateioperationen entgegen.

        Args:
            lesson_repo: Löst den Link einer Planzeile auf eine Stundendatei auf.
            lesson_file_repo: Prüft und verschiebt Stundendateien.
            file_queries: Dateisystem-Abfragen (Port, Prinzip F Etappe B).
        """
        self.file_queries = file_queries
        self._lesson_repo = lesson_repo
        self._lesson_file_repo = lesson_file_repo

    def _latest_date_per_lesson(self, table: PlanTableData) -> dict[Path, date]:
        """Sammelt pro verlinkter Stundendatei das späteste gültige Plandatum.

        Args:
            table: Planungstabelle mit ``Datum``- und ``Inhalt``-Spalte.

        Returns:
            Abbildung aufgelöster Dateipfad → spätestes Datum. Zeilen ohne
            Datum, ohne auflösbaren Link oder mit Ordnerpräfix-Link fehlen.
        """
        idx_datum = table.column_index_optional(COLUMN_DATUM)
        if idx_datum is None:
            return {}
        latest: dict[Path, date] = {}
        for row_index, row in enumerate(table.rows):
            row_date = parse_plan_row_date(row[idx_datum] if idx_datum < len(row) else "")
            if row_date is None or _has_folder_prefix(table.inhalt(row_index)):
                continue
            lesson_path = self._lesson_repo.resolve_row_link_path(table, row_index)
            if lesson_path is None:
                continue
            key = self.file_queries.real_path(lesson_path)
            if key not in latest or row_date > latest[key]:
                latest[key] = row_date
        return latest

    def execute(self, table: PlanTableData, *, reference_date: date | None = None) -> int:
        """Gleicht die Einheitenordner einer Planungstabelle mit den Plandaten ab.

        Args:
            table: Planungstabelle mit ``Datum``- und ``Inhalt``-Spalte.
            reference_date: Vergleichsdatum (Standard: heute). Tests übergeben
                es für deterministisches Verhalten.

        Returns:
            Anzahl der verschobenen Dateien (beide Richtungen zusammen).
        """
        today = reference_date if reference_date is not None else date.today()
        plan_dir = self.file_queries.real_path(table.markdown_path.parent)
        managed_dirs = {self.file_queries.real_path((plan_dir / name)) for name in managed_lesson_dir_names()}

        moved = 0
        for lesson_path, lesson_date in self._latest_date_per_lesson(table).items():
            if lesson_path.parent not in managed_dirs:
                continue
            target_dir = plan_dir / lesson_dir_name_for_date(lesson_date, today)
            if lesson_path.parent == self.file_queries.real_path(target_dir):
                continue
            target = target_dir / lesson_path.name
            if self._lesson_file_repo.is_existing_markdown(target):
                continue
            self._lesson_file_repo.move_file(lesson_path, target)
            moved += 1
        return moved
