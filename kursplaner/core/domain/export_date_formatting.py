"""Reine Halbjahres-Formatierungshelfer für Export-Use-Cases.

Diese Funktionen enthalten keine Fachentscheidungen über *was* exportiert wird,
sondern ausschließlich Textformatierung, die von mehreren Export-Use-Cases
(z. B. `ExportTopicUnitsPdfUseCase`) benötigt wird. Das Parsen von Datumstexten
liegt in `core.domain.date_parsing` (`parse_day_date`).
"""

from __future__ import annotations

from kursplaner.core.domain.plan_table import PlanTableData


def extract_term_token(table: PlanTableData) -> str:
    """Ermittelt das Halbjahres-Token (z. B. ``25-2``) aus Ordner- oder Dateinamen.

    Args:
        table: Planungstabelle, deren Pfad das Halbjahres-Token trägt.

    Returns:
        Das gefundene Halbjahres-Token.

    Raises:
        RuntimeError: Wenn sich kein Halbjahres-Token bestimmen lässt.
    """
    candidates = [table.markdown_path.parent.name, table.markdown_path.stem]
    for candidate in candidates:
        parts = str(candidate).strip().split()
        if not parts:
            continue
        token = parts[-1].strip()
        if len(token) == 4 and token[2] == "-" and token[:2].isdigit() and token[3] in {"1", "2"}:
            return token
    raise RuntimeError("Halbjahr konnte aus dem Kursnamen nicht bestimmt werden (erwartet z. B. '25-2').")


def schoolyear_from_term(term_token: str) -> str:
    """Wandelt ein Halbjahres-Token in eine lesbare Schuljahresangabe um.

    Args:
        term_token: Halbjahres-Token im Format ``JJ-H`` (z. B. ``25-2``).

    Returns:
        Schuljahresangabe im Format ``JJJJ/JJ`` (z. B. ``2025/26``).
    """
    year_short = int(term_token[:2])
    start_year = 2000 + year_short
    end_year_short = (year_short + 1) % 100
    return f"{start_year}/{end_year_short:02d}"
