#!/usr/bin/env python3
"""Schema-Check für Einheiten-Dateien (`Einheiten/`, `Alteinheiten/`).

Ersetzt das frühere PowerShell-Skript, das Pflichtfelder, Stundentypen und
erlaubte Felder als eigene Kopie führte. Dieser Check hat **keine** eigenen
Regeln, sondern importiert sie aus dem Code (Single Source of Truth):

* Dateinamen-Format → `lesson_naming.is_random_lesson_stem`
* Endungen und Blattwerk-Marker → `lesson_files.is_lesson_file`, `BLATTWERK_MARKER_KEY`
* Verzeichnisnamen → `lesson_directory.is_lesson_dir_name`
* Pflichtfelder, leere Pflichtfelder, gültiger Stundentyp und Dauer →
  `yaml_registry.parse_yaml_frontmatter` mit `LESSON_SCHEMA`
* Erlaubte Felder → `lesson_yaml_policy.ALL_LESSON_YAML_KEYS`

Aufruf::

    python tools/ci/check_einheiten_schema.py [WURZEL]

``WURZEL`` ist dein Unterrichtsordner (oder ein Kursordner). Ohne ``WURZEL``
oder bei fehlendem Ordner (CI, isolierte Umgebung) endet der Check mit SKIP
und Exit-Code 0; es wird nicht nach Ordnernamen gesucht. Exit-Code 1 bei Verstößen.
"""

from __future__ import annotations

import sys
from collections.abc import Iterable
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from kursplaner.core.domain.lesson_directory import is_lesson_dir_name  # noqa: E402
from kursplaner.core.domain.lesson_files import BLATTWERK_MARKER_KEY, is_lesson_file  # noqa: E402
from kursplaner.core.domain.lesson_naming import is_random_lesson_stem  # noqa: E402
from kursplaner.core.domain.lesson_yaml_policy import ALL_LESSON_YAML_KEYS  # noqa: E402
from kursplaner.core.domain.unit_status import UNIT_ERROR_KEY  # noqa: E402
from kursplaner.core.domain.yaml_registry import LESSON_SCHEMA, parse_yaml_frontmatter  # noqa: E402
from kursplaner.infrastructure.file_queries import STORAGE_FILE_QUERIES  # noqa: E402

KNOWN_KEYS = ALL_LESSON_YAML_KEYS | {BLATTWERK_MARKER_KEY, UNIT_ERROR_KEY}
"""Alle Felder, die irgendein Stundentyp tragen darf, plus Blattwerk-Marker und Ladefehler-Key.

``fehler`` schreibt der Kursplaner beim Laden selbst (`unit_status.UNIT_ERROR_KEY`);
er ist kein Schemaverstoß, sondern ein Hinweis auf eine reparaturbedürftige Datei.
"""


def lesson_files_under(root: Path) -> list[Path]:
    """Alle Einheiten-Dateien unterhalb von *root* (nur in verwalteten Einheitenordnern).

    Args:
        root: Wurzelverzeichnis (z. B. der Unterrichtsordner oder ein Testordner).

    Returns:
        Sortierte Liste der Dateien.
    """
    return sorted(
        path
        for path in root.rglob("*")
        if is_lesson_file(path, STORAGE_FILE_QUERIES) and is_lesson_dir_name(path.parent.name)
    )


def check_lesson_file(path: Path) -> list[str]:
    """Prüft eine Einheiten-Datei gegen Namensregel und Schema.

    Args:
        path: Einheiten-Datei.

    Returns:
        Nutzerlesbare Verstöße (leer = in Ordnung).
    """
    errors: list[str] = []
    if not is_random_lesson_stem(path.stem):
        errors.append(f"Ungültiger Dateiname: {path}")
    try:
        data, _text = parse_yaml_frontmatter(path.read_text(encoding="utf-8"), LESSON_SCHEMA, str(path))
    except (OSError, RuntimeError, UnicodeDecodeError) as exc:
        return [*errors, str(exc)]
    errors.extend(f"Unerlaubtes YAML-Feld '{key}' in {path}" for key in sorted(set(data) - KNOWN_KEYS))
    return errors


def check_lesson_files(files: Iterable[Path]) -> list[str]:
    """Prüft mehrere Einheiten-Dateien und sammelt alle Verstöße."""
    return [error for path in files for error in check_lesson_file(path)]


def main(argv: list[str]) -> int:
    """Einstieg: prüft den Ordner *argv[0]*; ohne Argument SKIP. Exit-Code 0/1."""
    root = Path(argv[0]) if argv else None
    if root is None or not root.is_dir():
        print("Schema-Check SKIP: kein vorhandener Einheiten-Ordner angegeben (CI/isolierte Umgebung).")
        return 0
    files = lesson_files_under(root)
    errors = check_lesson_files(files)
    if errors:
        print("Schema-Check FEHLGESCHLAGEN:")
        for error in errors:
            print(f"- {error}")
        return 1
    print(f"Schema-Check OK: {len(files)} Einheitendateien geprüft.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
