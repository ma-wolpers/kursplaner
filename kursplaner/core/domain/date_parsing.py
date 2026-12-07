"""Tolerantes Parsen von Datumstexten – einzige Quelle der akzeptierten Eingabeformate.

Der Kursplaner kennt zwei Datums-Parser mit unterschiedlichem Vertrag:

- `plan_table.parse_plan_row_date` ist **strikt** und versteht nur das
  Speicherformat der ``Datum``-Spalte (``DD-MM-YY``). Wer eine Planzeile
  fachlich auswertet (Ordner-Abgleich, Stundenplanwechsel, Ausfälle …), nutzt diesen.
- `parse_day_date` (hier) ist **tolerant** und versteht zusätzlich ISO und die
  Punktformate. Diesen nutzt, wer Datumstexte unbekannter Herkunft anzeigt
  oder umformatiert (Spaltenköpfe, Exporte, Dateinamen-Tokens,
  Benutzereingaben im Kurs-Dialog).

Bewusst eigene Verträge haben die Dialogfelder für schulweite Ausfälle (Jahr
optional) und für den Stundenplanwechsel (strikt ``DD.MM.YYYY``); sie nutzen
diese Funktion deshalb nicht.
"""

from __future__ import annotations

from datetime import date, datetime

DAY_DATE_FORMATS: tuple[str, ...] = ("%Y-%m-%d", "%d.%m.%Y", "%d.%m.%y", "%d-%m-%Y", "%d-%m-%y")
"""Akzeptierte Eingabeformate. Sie schließen sich gegenseitig aus (``%Y`` verlangt
vier Ziffern, Trennzeichen sind fest), die Reihenfolge ändert also kein Ergebnis."""


def parse_day_date(raw_value: object) -> date | None:
    """Parst einen Datumstext in einem der `DAY_DATE_FORMATS` tolerant.

    Führende und folgende Leerzeichen werden ignoriert. Statt zu werfen liefert
    die Funktion ``None``, damit Aufrufer leere oder kaputte Werte selbst
    behandeln (Rohtext anzeigen, Fehlermeldung, überspringen).

    Args:
        raw_value: Roher Datumswert, meist ein String (z. B. ``"18-02-26"``,
            ``"18.02.2026"`` oder ``"2026-02-18"``); ``None`` gilt als leer.

    Returns:
        Das geparste Datum oder ``None`` bei leerem Wert oder unbekanntem Format.

    Example::

        parse_day_date("18-02-26")  # -> date(2026, 2, 18)
        parse_day_date("18.02.2026")  # -> date(2026, 2, 18)
        parse_day_date("Ferien")  # -> None
    """
    text = str(raw_value or "").strip()
    if not text:
        return None
    for pattern in DAY_DATE_FORMATS:
        try:
            return datetime.strptime(text, pattern).date()
        except ValueError:
            continue
    return None
