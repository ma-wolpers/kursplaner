from __future__ import annotations

import random
import string

from kursplaner.core.domain.date_parsing import parse_day_date
from kursplaner.core.domain.plan_table import PlanTableData, sanitize_hour_title

_RANDOM_STEM_ALPHABET = string.digits + string.ascii_lowercase
_RANDOM_STEM_LENGTH = 6
_RANDOM_STEM_MAX_ATTEMPTS = 10_000


def parse_mmdd(date_text: str) -> str:
    """Konvertiert einen Datumstext in den Dateiname-Token ``mm-dd``.

    Akzeptierte Formate kommen allein aus `date_parsing.parse_day_date`.

    Args:
        date_text: Roher Datumstext, z. B. ``"18-02-26"``.

    Returns:
        ``"02-18"`` für ein erkanntes Datum, sonst der Platzhalter ``"00-00"``.
    """
    parsed = parse_day_date(date_text)
    return parsed.strftime("%m-%d") if parsed is not None else "00-00"


def row_mmdd(table: PlanTableData, row_index: int) -> str:
    """Leitet fuer eine Tabellenzeile den `mm-dd`-Token aus der Datumsspalte ab."""
    header_map = {name.lower(): idx for idx, name in enumerate(table.headers)}
    idx_datum = header_map.get("datum")
    if idx_datum is None or not (0 <= row_index < len(table.rows)):
        return "00-00"
    row = table.rows[row_index]
    if idx_datum >= len(row):
        return "00-00"
    return parse_mmdd(row[idx_datum])


def is_random_lesson_stem(stem: str) -> bool:
    """Prüft, ob *stem* das Format neuer Einheiten-Dateinamen hat (einzige Formatregel).

    Format: genau ``_RANDOM_STEM_LENGTH`` Zeichen aus ``_RANDOM_STEM_ALPHABET``
    (``[a-z0-9]{6}``), wie `generate_random_lesson_stem` sie erzeugt. Genutzt vom
    Schema-Check ``tools/ci/check_einheiten_schema.py`` und von Tests.

    Args:
        stem: Dateiname ohne Endung.

    Returns:
        ``True`` bei gültigem Zufallscode.
    """
    return len(stem) == _RANDOM_STEM_LENGTH and all(char in _RANDOM_STEM_ALPHABET for char in stem)


def generate_random_lesson_stem(existing_stems: set[str]) -> str:
    """Erzeugt einen eindeutigen 6-stelligen Zufalls-Stem für eine Stundendatei.

    Der Stem besteht ausschließlich aus Kleinbuchstaben und Ziffern (Alphabet:
    ``[a-z0-9]``, 36 Zeichen).  Bei 6 Stellen ergeben sich 36^6 ≈ 2,17 Mrd.
    mögliche Werte – selbst bei Tausenden bestehender Einheiten ist die
    Kollisionswahrscheinlichkeit vernachlässigbar gering.

    Kleinbuchstaben statt Großbuchstaben werden verwendet, weil Obsidian
    Wiki-Links case-sensitiv sein können und Kleinbuchstaben auf allen
    Dateisystemen (Linux, macOS, Windows) eindeutig sortiert werden.

    Args:
        existing_stems: Menge aller bereits vergebenen Stems (ohne Dateiendung),
            z. B. aus ``lesson_files.lesson_stems(einheiten_dir)`` (`.md` und `.ebw`).

    Returns:
        Stem-String der Form ``"md38md"`` (6 Zeichen aus ``[a-z0-9]``).

    Raises:
        RuntimeError: Wenn nach :data:`_RANDOM_STEM_MAX_ATTEMPTS` Versuchen
            kein freier Stem gefunden wurde (praktisch nicht erreichbar).

    Example::

        stem = generate_random_lesson_stem({"ab12cd", "ef34gh"})
        assert len(stem) == 6
        assert stem.isalnum() and stem == stem.lower()
        assert stem not in {"ab12cd", "ef34gh"}
    """
    for _ in range(_RANDOM_STEM_MAX_ATTEMPTS):
        candidate = "".join(random.choices(_RANDOM_STEM_ALPHABET, k=_RANDOM_STEM_LENGTH))
        if candidate not in existing_stems:
            return candidate
    raise RuntimeError(f"Kein freier Stem nach {_RANDOM_STEM_MAX_ATTEMPTS} Versuchen. Zu viele Einheiten im Ordner?")


def build_lesson_stem(group_name: str, date_mmdd: str, content_title: str) -> str:
    """Baut den kanonischen Dateistamm ``Lerngruppe mm-dd Inhalt``."""
    group = sanitize_hour_title(group_name) or "gruppe"
    mmdd = sanitize_hour_title(date_mmdd) or "00-00"
    content = sanitize_hour_title(content_title) or "einheit"
    return f"{group} {mmdd} {content}".strip()
