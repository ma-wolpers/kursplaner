from __future__ import annotations

from collections.abc import Mapping
from typing import Literal

from kursplaner.core.domain.expected_horizon_export_choice import KH_EXCLUDED_GOALS_KEY, KH_FORMAT_KEY
from kursplaner.core.domain.list_cell_text import raise_on_violation
from kursplaner.core.domain.oberthema_values import (
    OBERTHEMA_KEY,
    UnsupportedOberthemaValue,
    distinct_raw_entries,
)
from kursplaner.core.domain.unit_status import UNIT_WARNING_KEY
from kursplaner.core.domain.unterrichtsbesuch_policy import UB_LESSON_KEY, ub_link_stem

OBSERVATION_FOCUS_KEY = "Beobachtungsschwerpunkte"
"""YAML-Feld einer Hospitation und zugleich Grid-Zeile für den Beobachtungsschwerpunkt.

Bei einer Unterrichtsstunde mit UB zeigt dieselbe Zeile den Beobachtungsschwerpunkt
der UB-Datei (siehe `observation_focus_from_ub`).
"""


def observation_focus_from_ub(lesson_data: Mapping[str, object]) -> bool:
    """Ob die Zeile `OBSERVATION_FOCUS_KEY` dieser Einheit die UB-Datei meint – einzige Regel.

    Eine Einheit mit ``Unterrichtsbesuch``-Link (nur Unterricht darf ihn tragen)
    hat ihren Beobachtungsschwerpunkt in der UB-Datei
    (`unterrichtsbesuch_policy.UB_YAML_KEY_BEOBACHTUNG`); eine Hospitation in
    ihrer eigenen Stunden-YAML. Anzeige, Zellbau und Speichern fragen hier.

    Args:
        lesson_data: Stunden-YAML der Einheit.

    Returns:
        ``True``, wenn Lesen und Schreiben über die UB-Datei laufen.
    """
    return bool(ub_link_stem(lesson_data))


LessonType = Literal["Unterricht", "LZK", "Ausfall", "Hospitation"]

LESSON_TYPE_VALUES: tuple[LessonType, ...] = ("Unterricht", "LZK", "Ausfall", "Hospitation")

LIST_FIELDS = {
    "Kompetenzen",
    "Teilziele",
    "Sonderziele",
    "Material",
    "Vertretungsmaterial",
    KH_EXCLUDED_GOALS_KEY,
    UNIT_WARNING_KEY,
}

_COMMON_OPTIONAL_KEYS: tuple[str, ...] = (UNIT_WARNING_KEY,)
"""Felder, die jeder Stundentyp tragen darf, aber nur geschrieben werden, wenn sie nicht leer sind.

`canonicalize_lesson_yaml` lässt sie bei leerem Wert weg, sodass nicht jede
gespeicherte Datei ein leeres ``warnung:`` bekommt. Der Ladefehler-Key
``fehler`` gehört bewusst **nicht** dazu: Er wird nur vom Laden gepflegt
(`frontmatter_entry`) und fällt beim regulären Speichern weg.
"""

_TYPE_ALIASES: dict[str, LessonType] = {
    "u": "Unterricht",
    "unterricht": "Unterricht",
    "l": "LZK",
    "lzk": "LZK",
    "a": "Ausfall",
    "ausfall": "Ausfall",
    "h": "Hospitation",
    "ho": "Hospitation",
    "hospitation": "Hospitation",
}

_TYPE_SPECIFIC_KEYS: dict[LessonType, tuple[str, ...]] = {
    "Unterricht": (
        "Stundentyp",
        "Dauer",
        "Stundenthema",
        "Oberthema",
        "Stundenziel",
        "Teilziele",
        "Sonderziele",
        "Kompetenzen",
        "Material",
        UB_LESSON_KEY,
    ),
    "LZK": (
        "Stundentyp",
        "Dauer",
        "Stundenthema",
        "Oberthema",
        "Kompetenzhorizont",
        KH_EXCLUDED_GOALS_KEY,
        KH_FORMAT_KEY,
        "created_at",
        "Inhaltsübersicht",
    ),
    "Ausfall": ("Stundentyp", "Dauer", "Stundenthema", "Vertretungsmaterial"),
    "Hospitation": (
        "Stundentyp",
        "Dauer",
        "Stundenthema",
        "Oberthema",
        OBSERVATION_FOCUS_KEY,
    ),
}

_ALLOWED_BY_TYPE: dict[LessonType, tuple[str, ...]] = {
    stundentyp: keys + _COMMON_OPTIONAL_KEYS for stundentyp, keys in _TYPE_SPECIFIC_KEYS.items()
}
"""Erlaubte Felder je Typ: typspezifische plus gemeinsame optionale Felder (abgeleitet)."""


ALL_LESSON_YAML_KEYS: frozenset[str] = frozenset(key for keys in _ALLOWED_BY_TYPE.values() for key in keys)
"""Alle Felder, die irgendein Stundentyp in seiner YAML tragen darf (abgeleitet, keine eigene Liste)."""


def normalize_stundentyp(value: object) -> LessonType:
    """Normalisiert Bezeichnungen auf die kanonischen Stundentyp-Werte."""
    lowered = str(value or "").strip().lower()
    resolved = _TYPE_ALIASES.get(lowered)
    if resolved is None:
        raise RuntimeError("Ungueltiger Stundentyp. Erlaubt: Unterricht, LZK, Ausfall, Hospitation.")
    return resolved


def infer_stundentyp(data: dict[str, object]) -> LessonType:
    """Leitet den Stundentyp robust aus YAML-Daten ab."""
    raw_type = str(data.get("Stundentyp", "")).strip()
    if raw_type:
        try:
            return normalize_stundentyp(raw_type)
        except RuntimeError:
            pass

    if OBSERVATION_FOCUS_KEY in data:
        return "Hospitation"
    if any(key in data for key in ("Kompetenzhorizont", "Inhaltsübersicht")):
        return "LZK"
    if "Vertretungsmaterial" in data:
        return "Ausfall"
    return "Unterricht"


PINNED_LESSON_TYPES: tuple[LessonType, ...] = ("LZK", "Ausfall")
"""Stundentypen, die an ihren Termin gebunden sind (Klassenarbeit/LZK, Ausfall)."""


def is_pinned_lesson(lesson_data: Mapping[str, object]) -> bool:
    """Ob eine Einheit terminfest ist – einzige Regel für „rückt nie automatisch mit“.

    Terminfest sind LZK und Ausfall (`PINNED_LESSON_TYPES`) sowie jede Einheit
    mit Unterrichtsbesuch (`ub_link_stem`). Hospitationen und normaler
    Unterricht sind beweglich (Entscheidung der Nutzerin 2026-12-06). Alle
    automatischen Verschiebungen (Einfügen, LZK-Umwandlung, Leiter-Sprosse,
    Nachrücken, Ausfall-Verschiebung) fragen hier.

    Args:
        lesson_data: Kanonisiertes Stunden-YAML.

    Returns:
        ``True``, wenn die Einheit stehen bleibt.
    """
    return infer_stundentyp(dict(lesson_data)) in PINNED_LESSON_TYPES or bool(ub_link_stem(lesson_data))


def allowed_keys_for_type(stundentyp: LessonType) -> tuple[str, ...]:
    """Liefert die exakt erlaubten YAML-Felder fuer einen Stundentyp."""
    return _ALLOWED_BY_TYPE[stundentyp]


def lesson_list_entries(data: Mapping[str, object], key: str) -> tuple[str, ...]:
    """Liest ein Listenfeld aus **kanonisiertem** Lesson-YAML (einzige Lesestelle dieser Regel).

    `canonicalize_lesson_yaml` garantiert für Listenfelder ``list[str]`` mit
    Einträgen, die die Listen-Invariante erfüllen; fehlt der Key (z. B.
    ``Material`` bei einer LZK), gibt es keine Einträge. Jeder andere Wert ist
    eine Verletzung dieser Invariante und wird nicht still per ``str()``
    umgedeutet.

    Args:
        data: Kanonisiertes Lesson-YAML.
        key: Name des Listenfelds.

    Returns:
        Die Einträge unverändert.

    Raises:
        TypeError: Wenn der Wert keine Liste aus Texten ist.
    """
    value = data.get(key)
    if value is None:
        return ()
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise TypeError(f"Listenfeld {key!r} ist keine Liste aus Texten: {value!r}")
    return tuple(value)


def _normalize_list(field: str, value: object, *, source_label: str = "") -> list[str]:
    """Übernimmt ein Listenfeld erst **nach** Prüfung der Listen-Invariante.

    Reihenfolge verbindlich: roher Wert → `list_cell_text.raise_on_violation`
    → bei Verstoß `ListFieldViolationError` (Datei, Feld, Eintrag, Ursache) →
    erst danach Übernahme. Es wird nichts vorab getrimmt, gefiltert oder per
    ``str()`` umgewandelt — früher verschwanden leere Einträge bzw. Einträge
    mit Leerzeichen am Rand hier still, das ist mit dem verlustfreien
    Listenvertrag (siehe `list_cell_text`) unvereinbar.

    Args:
        field: Name des Listenfelds (für die Fehlermeldung).
        value: Roher Feldwert aus dem Frontmatter.
        source_label: Datei bzw. Herkunft für die Fehlermeldung.

    Returns:
        Die gültigen Einträge unverändert.

    Raises:
        ListFieldViolationError: Bei einem ungültigen Eintrag.
    """
    return raise_on_violation(field, value, source_label=source_label)


def _normalize_oberthema_structure(value: object, stundentyp: LessonType) -> object:
    """Bringt ``Oberthema`` in die typabhängige Form, ohne ungültige Werte umzudeuten.

    * **LZK**: Liste ohne Leer-/Doppeleinträge (Wiki-Link-Form setzen die
      Schreiber, die die Lerngruppe kennen, siehe `encode_oberthemen`).
    * **Unterricht/Hospitation**: Einzelwert, so wie gespeichert. Eine Liste mit
      genau einem Eintrag wird zum Einzelwert, eine leere zu ``""``; eine Liste
      mit mehreren Themen bleibt unverändert (Invariante verletzt, wird von der
      Migration gemeldet statt still gekürzt).

    Nicht unterstützte Werte (z. B. `RawYamlBlock`) werden **unverändert**
    zurückgegeben, damit kein Normalisierungspfad aus ihnen still ``[]``/``""`` macht.
    """
    try:
        entries = distinct_raw_entries(value)
    except UnsupportedOberthemaValue:
        return value
    if stundentyp == "LZK":
        return entries
    if len(entries) > 1:
        return value
    return entries[0] if entries else ""


def _normalize_scalar(value: object) -> str:
    if isinstance(value, list):
        return ""
    return str(value or "").strip()


def default_yaml_for_type(stundentyp: LessonType, *, topic: str = "", duration: int | str = 2) -> dict[str, object]:
    """Erzeugt typspezifische YAML-Defaults mit exakt erlaubten Schluesseln.

    Args:
        stundentyp: Stundentyp der Einheit; bestimmt den Schlüsselsatz.
        topic: Stundenthema. Leer bleibt leer – es gibt keinen Platzhalter
            (``Stundenthema`` ist optional, siehe `yaml_registry.LESSON_SCHEMA`).
        duration: Unterrichtsdauer; leer wird ``"2"``.
    """
    topic_text = str(topic or "").strip()
    duration_text = str(duration or "").strip() or "2"

    defaults: dict[str, object] = {
        "Stundentyp": stundentyp,
        "Dauer": duration_text,
        "Stundenthema": topic_text,
    }

    if stundentyp == "Unterricht":
        defaults.update(
            {
                "Oberthema": "",
                "Stundenziel": "",
                "Teilziele": [],
                "Sonderziele": [],
                "Kompetenzen": [],
                "Material": [],
                UB_LESSON_KEY: "",
            }
        )
    elif stundentyp == "LZK":
        defaults.update(
            {
                "Oberthema": [],
                "Kompetenzhorizont": "",
                "Inhaltsübersicht": "",
            }
        )
    elif stundentyp == "Ausfall":
        defaults.update(
            {
                "Vertretungsmaterial": [],
            }
        )
    elif stundentyp == "Hospitation":
        defaults.update(
            {
                "Oberthema": "",
                OBSERVATION_FOCUS_KEY: "",
            }
        )

    return defaults


def canonicalize_lesson_yaml(
    data: dict[str, object] | None,
    *,
    forced_type: LessonType | None = None,
    duration_hint: int | str = 2,
    source_label: str = "",
) -> dict[str, object]:
    """Normalisiert YAML-Daten auf den exakten Schluesselsatz des Stundentyps.

    Listenfelder (`LIST_FIELDS`) werden dabei gegen die Listen-Invariante
    geprüft (`_normalize_list`); ein ungültiger Eintrag macht die Stunde
    nicht ladbar (`ListFieldViolationError`). Gemeinsame optionale Felder
    (`_COMMON_OPTIONAL_KEYS`, z. B. ``warnung``) bleiben nur mit Inhalt
    erhalten; alle nicht erlaubten Keys – auch ``fehler`` – fallen weg.

    Args:
        data: Rohes Frontmatter-Dict (oder ``None``).
        forced_type: Erzwingt einen Stundentyp statt ihn abzuleiten.
        duration_hint: Ersatz-Dauer, falls keine gesetzt ist.
        source_label: Datei bzw. Herkunft, erscheint in Fehlermeldungen zu
            ungültigen Listeneinträgen (z. B. der Pfad der Stunden-Datei).
    """
    source = data if isinstance(data, dict) else {}
    stundentyp = forced_type if forced_type is not None else infer_stundentyp(source)

    topic = _normalize_scalar(source.get("Stundenthema", ""))

    source_duration = _normalize_scalar(source.get("Dauer", ""))
    duration = source_duration or str(duration_hint or "2")

    normalized = default_yaml_for_type(stundentyp, topic=topic, duration=duration)
    allowed = set(allowed_keys_for_type(stundentyp))

    for key in allowed:
        if key not in source:
            continue
        if key == "Stundentyp":
            normalized[key] = stundentyp
            continue
        if key == OBERTHEMA_KEY:
            normalized[key] = _normalize_oberthema_structure(source[key], stundentyp)
            continue
        if key in LIST_FIELDS:
            entries = _normalize_list(key, source[key], source_label=source_label)
            if entries or key not in _COMMON_OPTIONAL_KEYS:
                normalized[key] = entries
            continue
        if key == "Dauer":
            text = _normalize_scalar(source[key])
            normalized[key] = text or str(duration)
            continue
        normalized[key] = _normalize_scalar(source[key])

    return normalized
