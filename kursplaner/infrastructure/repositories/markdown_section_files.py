"""Dateizugriff für ``##``-Body-Abschnitte (Regeln in `domain/markdown_body_sections`).

Liest frisch von der Platte und schreibt nur, wenn sich der Dateitext ändert
(atomar). Jedes Repository, das einen Body-Abschnitt liest oder ersetzt, nutzt
diese zwei Funktionen statt eigener Lese-/Ersetzungslogik.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from kursplaner.core.domain.markdown_body_sections import extract_body_section, replace_body_section
from kursplaner.infrastructure.storage import atomic_write_text, read_text


def read_body_section(path: Path, heading: str, *, level: int = 2) -> tuple[str, ...] | None:
    """Zeilen des Abschnitts im Body von *path* (Einrückungen erhalten); ``None`` ohne Abschnitt."""
    return extract_body_section(read_text(path), heading, level=level)


def write_body_section(
    path: Path,
    heading: str,
    lines: Sequence[str],
    *,
    level: int = 2,
    insert_before: str | None = None,
    remove_when_empty: bool = True,
) -> bool:
    """Ersetzt/legt an/entfernt einen Body-Abschnitt in *path*; ``True``, wenn geschrieben wurde."""
    original = read_text(path)
    updated = replace_body_section(
        original, heading, lines, level=level, insert_before=insert_before, remove_when_empty=remove_when_empty
    )
    if updated == original:
        return False
    atomic_write_text(path, updated, encoding="utf-8")
    return True
