from __future__ import annotations

from datetime import date
from pathlib import Path

LESSON_DIR_PRIMARY = "Einheiten"
LESSON_DIR_ARCHIVE = "Alteinheiten"

_MANAGED_DIRS = (LESSON_DIR_PRIMARY, LESSON_DIR_ARCHIVE)


def is_lesson_dir_name(name: str) -> bool:
    """Prüft, ob ein Verzeichnisname ein verwaltetes Einheitenverzeichnis ist.

    Berücksichtigt sowohl das primäre Einheitenverzeichnis (``Einheiten``) als
    auch das Archiv-Verzeichnis (``Alteinheiten``), in das vergangene Einheiten
    beim Start automatisch verschoben werden.

    Args:
        name: Zu prüfender Verzeichnisname.

    Returns:
        ``True`` wenn ``name`` (unabhängig von Groß-/Kleinschreibung) einem
        der verwalteten Namen entspricht.
    """
    lowered = str(name or "").strip().lower()
    if not lowered:
        return False
    return lowered in {d.lower() for d in _MANAGED_DIRS}


def managed_lesson_dir_names() -> tuple[str, ...]:
    """Gibt die bekannten Einheitenverzeichnisnamen in Präferenzreihenfolge zurück.

    Das primäre Verzeichnis ``Einheiten`` wird zuerst durchsucht; ``Alteinheiten``
    wird als zweiter Suchpfad gelistet, damit Wiki-Links auf archivierte
    Einheitsdateien weiterhin auflösbar bleiben.

    Returns:
        Tupel ``("Einheiten", "Alteinheiten")``.
    """
    return _MANAGED_DIRS


def lesson_dir_name_for_date(lesson_date: date, today: date) -> str:
    """Einzige Regel „Ordner folgt Datum“: In welchen Einheitenordner gehört eine Einheit?

    Eine Einheit, deren (spätestes) Plandatum vor ``today`` liegt, gehört nach
    ``Alteinheiten``; eine Einheit von heute oder aus der Zukunft nach
    ``Einheiten``. Die Regel gilt in beide Richtungen: Rutscht eine archivierte
    Einheit (z. B. durch einen nachträglich eingetragenen Ausfall) wieder in die
    Zukunft, gehört sie zurück nach ``Einheiten``. Angewendet wird sie beim
    Programmstart von `SyncLessonFoldersByDateUseCase`.

    Args:
        lesson_date: Plandatum der Einheit (bei mehreren Zeilen das späteste).
        today: Vergleichsdatum, in der Regel ``date.today()``.

    Returns:
        `LESSON_DIR_ARCHIVE` bei ``lesson_date < today``, sonst `LESSON_DIR_PRIMARY`.

    Example::

        lesson_dir_name_for_date(date(2026, 12, 6), date(2026, 12, 7))  # -> "Alteinheiten"
        lesson_dir_name_for_date(date(2026, 12, 7), date(2026, 12, 7))  # -> "Einheiten"
    """
    return LESSON_DIR_ARCHIVE if lesson_date < today else LESSON_DIR_PRIMARY


def is_valid_unterricht_link(link: Path | None, *, link_is_file: bool) -> bool:
    """Prüft, ob ein Link auf eine verwaltete, tatsächlich existierende Stunden-Datei zeigt.

    Rein: Ob die Datei existiert, fragt der Aufrufer vorher über den Port ab
    (`FileQueries.is_file`, Prinzip F Etappe B) und reicht es als *link_is_file* herein.

    Args:
        link: Aufgelöster Pfad einer verlinkten Stunden-Datei, oder ``None``.
        link_is_file: Ob *link* eine vorhandene Datei ist.

    Returns:
        ``True``, wenn ``link`` existiert, eine Datei ist und in einem
        verwalteten Einheitenverzeichnis liegt (siehe `is_lesson_dir_name`).
    """
    if not (isinstance(link, Path) and link_is_file):
        return False
    return is_lesson_dir_name(link.parent.name)


def resolve_lesson_dir(plan_dir: Path) -> Path:
    """Pfad des verwalteten Einheitenordners eines Plans (`Einheiten`), reine Pfadarithmetik.

    Angelegt wird der Ordner nur von der Infrastruktur (``ensure_dir`` beim Erzeugen
    einer Einheit); der Kern greift nicht auf das Dateisystem zu (Prinzip F).
    """
    return plan_dir / LESSON_DIR_PRIMARY
