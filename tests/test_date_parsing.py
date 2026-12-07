"""Tests für `date_parsing.parse_day_date` (einzige Quelle der toleranten Datumsformate)."""

from __future__ import annotations

from datetime import date

import pytest

from kursplaner.core.domain.date_parsing import parse_day_date
from kursplaner.core.domain.lesson_naming import parse_mmdd
from kursplaner.core.domain.unterrichtsbesuch_policy import parse_ub_yy_mm_dd
from kursplaner.core.domain.validators import ValidationError, normalize_optional_start_date


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("2026-02-18", date(2026, 2, 18)),
        ("18.02.2026", date(2026, 2, 18)),
        ("18.02.26", date(2026, 2, 18)),
        ("18-02-2026", date(2026, 2, 18)),
        ("18-02-26", date(2026, 2, 18)),
        ("  18-02-26  ", date(2026, 2, 18)),
        ("", None),
        (None, None),
        ("Ferien", None),
        ("31-02-26", None),
        ("18/02/26", None),
    ],
)
def test_parse_day_date_formats(raw, expected):
    """Alle fünf Formate werden erkannt; Leeres, Müll und ungültige Tage liefern ``None``."""
    assert parse_day_date(raw) == expected


def test_derived_tokens_use_the_same_formats():
    """Dateiname-/UB-Tokens und Startdatum bauen auf derselben Formatliste auf."""
    assert parse_mmdd("18.02.2026") == "02-18"
    assert parse_mmdd("kaputt") == "00-00"
    assert parse_ub_yy_mm_dd("2026-03-31") == "26-03-31"
    assert parse_ub_yy_mm_dd("") == "00-00-00"
    assert normalize_optional_start_date("18.02.26") == date(2026, 2, 18)
    assert normalize_optional_start_date("  ") is None
    with pytest.raises(ValidationError):
        normalize_optional_start_date("18/02/26")


def test_rhythm_valid_from_rejects_impossible_date():
    """Ein unmögliches ``ab``-Datum im Rhythmus bleibt ein Fehler (nicht still ``None``)."""
    from kursplaner.core.domain.course_rhythm import parse_rhythm_entry

    with pytest.raises(ValueError):
        parse_rhythm_entry("ab 31-02-26 Mo 08:00 2")
