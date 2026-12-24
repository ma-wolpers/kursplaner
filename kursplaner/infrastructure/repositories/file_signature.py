"""Billige Datei-Änderungssignatur, geteilt zwischen mehreren Repositories.

Extrahiert aus `plan_table_markdown_io.py`, wo dasselbe `(mtime_ns, size)`-Muster
bereits für externe-Änderungs-Erkennung an Plan-Dateien verwendet wird
(`PlanTableData.source_mtime_ns`/`source_size`, `save_plan_table()`). Der
Lesson-YAML-Cache in `plan_table_file_repository.py::FileSystemLessonRepository`
nutzt dieselbe Signatur für denselben Zweck an verlinkten Stunden-Dateien,
statt eine zweite, potenziell abweichende Variante zu erfinden.
"""

from __future__ import annotations

from pathlib import Path

from kursplaner.core.ports.storage_errors import StorageMissingError
from kursplaner.infrastructure.storage import file_entry


def file_signature(path: Path) -> tuple[int, int]:
    """Liefert `(mtime_ns, size)` einer Datei als billig vergleichbare Änderungssignatur.

    Bewusst mehr als nur `mtime` (wie ursprünglich für den Lesson-YAML-Cache
    vorgeschlagen, auf Nutzerwunsch verschärft): manche Sync-Tools/Dateisysteme
    aktualisieren `mtime` nicht immer zuverlässig bei jeder externen Änderung;
    eine zusätzlich abweichende Dateigröße erkennt zumindest die häufigste
    Klasse solcher Änderungen (Inhalt kürzer/länger) auch dann, wenn `mtime`
    für sich allein trügt. Kein Ersatz für einen echten Hash — bewusst billig
    gehalten (ein `stat`-Aufruf über `file_entry`), da dies bei jedem potenziellen
    Cache-Hit aufgerufen wird.

    Args:
        path: Zu prüfende Datei (muss existieren).

    Returns:
        Tupel aus `(mtime_ns, size)`.

    Raises:
        StorageMissingError: Die Datei existiert nicht (mehr).
        StorageError: Die Datei ist nicht prüfbar. Aufrufer behandeln beides
            als "kein gültiger Cache-Zustand", nicht als harten Fehler.
    """
    entry = file_entry(path)
    if entry is None:
        raise StorageMissingError(f"Datei fehlt: {path}")
    return entry.mtime_ns, entry.size
