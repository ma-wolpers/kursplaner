from __future__ import annotations

from kursplaner.core.domain.kompetenzgraph_diagnostics import KompetenzFieldIssue
from kursplaner.core.domain.kompetenzgraph_types import EBENE_VALUES, KcZuordnungEintrag, anforderung_values_for

_KC_ZUORDNUNG_FIELD = "kc_zuordnung"


def _clean_optional_str(value: object) -> str | None:
    """Normalisiert einen optionalen Freitextwert (`bundesland`/`schulform`/`niveau`).

    Leere Strings und `None` werden vereinheitlicht zu `None` -- laut
    Schema ist insbesondere `niveau` in den meisten Dateien legitim leer
    (undifferenziert), das ist kein Fehler.
    """
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _parse_jahrgang(value: object) -> int | None:
    """Parst `kc_zuordnung[].jahrgang` robust zu `int` oder `None`.

    PyYAML liefert für ein YAML-`8` bereits einen `int` -- diese Funktion
    fängt trotzdem defensiv String-Werte (z. B. `"8"`) und ungültige Werte
    ab, damit ein unerwartet formatierter Rohwert nicht mit einer
    unbehandelten Exception den gesamten Ladevorgang abbricht.
    """
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    text = str(value or "").strip()
    return int(text) if text.isdigit() else None


def _parse_single_kc_zuordnung_entry(
    raw_entry: object, allowed_anforderungen: frozenset[str]
) -> tuple[KcZuordnungEintrag | None, KompetenzFieldIssue | None]:
    """Parst einen einzelnen rohen `kc_zuordnung`-Listeneintrag.

    Gibt bei einem strukturell ungültigen Eintrag (kein Dict, ungültige
    `anforderung`) `(None, issue)` zurück -- ein weicher Fehler, der laut
    Fehlerklassifizierung nur diesen einen Eintrag verwirft, nicht die
    gesamte Datei. Eine unbekannte `ebene` liefert `(entry, issue)`: der
    Eintrag bleibt als Einzelkompetenz erhalten.
    """
    if not isinstance(raw_entry, dict):
        return None, KompetenzFieldIssue(
            field=_KC_ZUORDNUNG_FIELD,
            message="Eintrag ist kein Objekt (Bundesland/Schulform/... Zuordnung erwartet).",
            severity="warning",
        )

    anforderung = str(raw_entry.get("anforderung", "")).strip()
    if anforderung not in allowed_anforderungen:
        return None, KompetenzFieldIssue(
            field=_KC_ZUORDNUNG_FIELD,
            message=f"Ungültige 'anforderung': {anforderung!r}.",
            severity="warning",
        )

    ebene = _clean_optional_str(raw_entry.get("ebene"))
    issue = None
    if ebene is not None and ebene not in EBENE_VALUES:
        issue = KompetenzFieldIssue(
            field=_KC_ZUORDNUNG_FIELD,
            message=f"Ungültige 'ebene': {ebene!r} – Eintrag gilt als Einzelkompetenz.",
            severity="warning",
        )
        ebene = None
    entry = KcZuordnungEintrag(
        bundesland=_clean_optional_str(raw_entry.get("bundesland")),
        schulform=_clean_optional_str(raw_entry.get("schulform")),
        niveau=_clean_optional_str(raw_entry.get("niveau")),
        jahrgang=_parse_jahrgang(raw_entry.get("jahrgang")),
        anforderung=anforderung,
        kc_verweis=str(raw_entry.get("kc_verweis", "") or "").strip(),
        ebene=ebene,
    )
    return entry, issue


def _context_key(entry: KcZuordnungEintrag) -> tuple[str | None, str | None, str | None, int | None]:
    """KC-Kontext eines Eintrags: Bundesland, Schulform, Niveau, Jahrgang."""
    return (entry.bundesland, entry.schulform, entry.niveau, entry.jahrgang)


def _duplicate_issue(
    entry: KcZuordnungEintrag,
    seen: dict[tuple[str | None, str | None, str | None, int | None], tuple[KcZuordnungEintrag, set[str]]],
) -> KompetenzFieldIssue | None:
    """Prüft Schema-Invariante 13 (gelockert 2026-12-06) für *entry* gegen die bisherigen Einträge.

    Derselbe Kontext darf mehrfach vorkommen, wenn das KC die Kompetenz dort an
    mehreren Stellen nennt: jeder Eintrag mit eigenem Zitat, aber derselben
    Einordnung. Verworfen wird nur ein exakt gleiches Zitat im selben Kontext
    oder eine widersprüchliche Einordnung (andere ``anforderung``/``ebene``,
    der erste Eintrag gewinnt).

    Returns:
        ``None`` = Eintrag behalten, sonst die Warnung, mit der er verworfen wird.
    """
    key = _context_key(entry)
    if key not in seen:
        return None
    first, quotes = seen[key]
    if entry.kc_verweis in quotes:
        message = f"Zitat im Kontext Bundesland/Schulform/Niveau/Jahrgang {key!r} mehrfach vorhanden."
    elif (entry.anforderung, entry.ebene) != (first.anforderung, first.ebene):
        message = f"Widersprüchliche Einordnung (anforderung/ebene) im Kontext {key!r}; der erste Eintrag gilt."
    else:
        return None
    return KompetenzFieldIssue(field=_KC_ZUORDNUNG_FIELD, message=message, severity="warning")


def parse_kc_zuordnung_list(
    raw_value: object, *, subject: str = ""
) -> tuple[tuple[KcZuordnungEintrag, ...], list[KompetenzFieldIssue]]:
    """Parst das komplette `kc_zuordnung`-Feld einer Kompetenz-Datei.

    Erwartet laut Schema mindestens einen gültigen Eintrag -- ob dieses
    Minimum erreicht wurde, prüft der Aufrufer (`kompetenzgraph_mapping.py`)
    anhand der zurückgegebenen (ggf. leeren) Tupel-Länge, da ein leeres
    Ergebnis hier je nach Kontext ein harter Fehler ("Datei verwerfen")
    ist.

    Args:
        raw_value: Der rohe, von PyYAML geparste Wert des Frontmatter-Felds
            `kc_zuordnung` (erwartet: Liste von Dicts).
        subject: Fachordner der Datei; bestimmt den zulässigen
            `anforderung`-Wertebereich (`anforderung_values_for`). Leer =
            nur der fachneutrale Bereich.

    Returns:
        Ein Tupel aus (a) den erfolgreich geparsten Einträgen (Reihenfolge wie
        im Rohdokument; mehrere Einträge je Kontext bleiben erhalten, wenn ihre
        Zitate verschieden und ihre Einordnung gleich ist – sonst gewinnt der
        erste, siehe `_duplicate_issue`) und (b) allen dabei aufgetretenen
        weichen Feldproblemen.
    """
    if not isinstance(raw_value, list):
        return (), [
            KompetenzFieldIssue(
                field=_KC_ZUORDNUNG_FIELD,
                message="Feld fehlt oder ist keine Liste.",
                severity="error",
            )
        ]

    allowed = anforderung_values_for(subject)
    issues: list[KompetenzFieldIssue] = []
    seen: dict[tuple[str | None, str | None, str | None, int | None], tuple[KcZuordnungEintrag, set[str]]] = {}
    entries: list[KcZuordnungEintrag] = []

    for raw_entry in raw_value:
        entry, issue = _parse_single_kc_zuordnung_entry(raw_entry, allowed)
        if issue is not None:
            issues.append(issue)
        if entry is None:
            continue
        duplicate = _duplicate_issue(entry, seen)
        if duplicate is not None:
            issues.append(duplicate)
            continue
        seen.setdefault(_context_key(entry), (entry, set()))[1].add(entry.kc_verweis)
        entries.append(entry)

    return tuple(entries), issues
