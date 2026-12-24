from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable, Sequence

from kursplaner.core.domain.course_kc_context import BUNDESLAND_KEY, SCHULFORM_KEY
from kursplaner.core.domain.course_rhythm import is_valid_rhythm_value
from kursplaner.core.domain.course_subject import normalize_course_subject
from kursplaner.core.domain.sequence_planning import (
    SEQUENCE_YAML_COURSE_PLAN_KEY,
    SEQUENCE_YAML_FOCUS_COMPETENCIES_KEY,
)
from kursplaner.core.domain.wiki_links import whole_wiki_link
from kursplaner.core.domain.yaml_scalars import decode_yaml_scalar, yaml_double_quote

MARKDOWN_LINK_VALUE_RE = re.compile(r"^\s*\[[^\]]+\]\([^\)]+\.md\)\s*$", re.IGNORECASE)
"""Erkennen YAML-Skalarwerte, die selbst ein Wiki-/Markdown-Link sind.

Zentrale Ablösung der zuvor wortwörtlich duplizierten Definitionen in
`plan_table_file_repository.py` und `ub_repository.py` — genutzt von
`render_yaml_frontmatter()`, um solche Werte beim Rendern in Anführungszeichen
zu setzen (sonst würde YAML die eckigen Klammern als Flow-Sequence lesen).
"""


@dataclass(frozen=True)
class RawYamlBlock:
    """Zeilengetreu erhaltener, vom Parser nicht unterstützter YAML-Block unter einem Key.

    Der projekteigene Parser kennt nur Skalare und Listen aus Strings. Ein
    eingerückter Nicht-Listen-Block (z. B. ein Mapping) ging früher still als
    ``[]`` verloren. Für Keys, die ein Schema in `preserve_raw_block_keys`
    führt, liefert der Parser stattdessen dieses Objekt: Aufrufer können den
    Wert als "ungültig" erkennen, und `render_yaml_frontmatter` schreibt ihn
    unverändert zurück, statt ihn zu überschreiben.

    Args:
        lines: Die Originalzeilen unterhalb der Key-Zeile, inklusive Einrückung.
    """

    lines: tuple[str, ...]


@dataclass(frozen=True)
class YamlSchema:
    """Beschreibt die Pflichtstruktur eines akzeptierten YAML-Frontmatters.

    `preserve_raw_block_keys` ist opt-in: Nur für diese Keys wird ein
    eingerückter Nicht-Listen-Block als `RawYamlBlock` erhalten. Alle anderen
    Keys behalten das bisherige Parser-Verhalten.
    """

    label: str
    required_keys: tuple[str, ...]
    non_empty_keys: tuple[str, ...] = ()
    value_validators: dict[str, Callable[[object], bool]] | None = None
    preserve_raw_block_keys: tuple[str, ...] = ()


def _is_valid_lerngruppe(value: object) -> bool:
    """Genau ein Wiki-Link ohne Alias (``[[li2]]``)."""
    text = str(value or "").strip()
    return whole_wiki_link(text) is not None and "|" not in text


STUFE_MIN = 1
STUFE_MAX = 13


def parse_stufe(value: object) -> int | None:
    """Parst einen Kurs-`Stufe`-Metadatenwert robust zu ``int`` (1-13) oder ``None``.

    Volle Kurs-Jahrgangsbandbreite (1-13) -- anders als das UB-spezifische
    `parse_jahrgangsstufe` (5-13, `unterrichtsbesuch_policy.py`), das dieselbe
    Rohangabe zusaetzlich auf UB-Tracking-Eignung einschraenkt. Fuer bereits
    per `PLAN_METADATA_SCHEMA` validierte Kurse liefert dies immer einen Wert;
    das Signatur-``None`` deckt Aufrufstellen ab, die (noch) keine Schema-
    Validierung garantieren koennen.
    """
    text = str(value or "").strip()
    if not text.isdigit():
        return None
    number = int(text)
    if STUFE_MIN <= number <= STUFE_MAX:
        return number
    return None


def _is_valid_stufe(value: object) -> bool:
    return parse_stufe(value) is not None


def _is_valid_kursfach(value: object) -> bool:
    try:
        normalize_course_subject(str(value or ""))
        return True
    except ValueError:
        return False


def _is_non_empty_text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _is_valid_stundentyp(value: object) -> bool:
    return str(value or "").strip() in {"Unterricht", "LZK", "Hospitation", "Ausfall"}


def _is_valid_dauer(value: object) -> bool:
    text = str(value or "").strip()
    return text.isdigit() and int(text) > 0


PLAN_METADATA_SCHEMA = YamlSchema(
    label="Plan-Datei",
    required_keys=("Lerngruppe", "Kursfach", "Stufe", "Rhythmus"),
    non_empty_keys=("Lerngruppe", "Kursfach", "Stufe", "Rhythmus"),
    value_validators={
        "Lerngruppe": _is_valid_lerngruppe,
        "Kursfach": _is_valid_kursfach,
        "Stufe": _is_valid_stufe,
        "Rhythmus": is_valid_rhythm_value,
        BUNDESLAND_KEY: _is_non_empty_text,
        SCHULFORM_KEY: _is_non_empty_text,
    },
)
"""Schema fuer die Plan-Datei-Frontmatter.

``Rhythmus`` traegt den wochentagsbezogenen Startzeit-/Stundenrhythmus des
Kurses als Liste von Zeilen im Format
``["ab" DD-MM-YY] Wochentag HH:MM Stunden ["gKW"|"uKW"]`` (siehe
:mod:`kursplaner.core.domain.course_rhythm`), z. B.::

    Rhythmus:
      - "Mo 12:15 2"
      - "Mi 08:00 1 gKW"
      - "Mi 09:45 2 uKW"
      - "ab 20-04-26 Mo 14:00 1"

``gKW``/``uKW`` beschraenken einen Eintrag auf gerade/ungerade ISO-KW. Ein
``ab``-Segment beschreibt den vollstaendigen Rhythmus ab seinem Datum; ein
Basis-Segment ohne ``ab`` ist Pflicht.

Er ist seit der Entfernung der ``Stunden``-Spalte aus der Plantabelle die
einzige Quelle fuer die Stundenzahl/Startzeit eines Kalendertags. Dateien im
alten Format ohne dieses Feld muessen mit
``tools/migrate_plan_table_schema.py`` migriert werden, bevor sie wieder
ladbar sind.

``Bundesland`` und ``Schulform`` (optional, wenn vorhanden nicht leer) bilden
den KC-Kontext des Kurses, siehe :mod:`kursplaner.core.domain.course_kc_context`.
"""

LESSON_SCHEMA = YamlSchema(
    label="Stunden-Datei",
    required_keys=("Stundentyp", "Dauer"),
    non_empty_keys=("Stundentyp", "Dauer"),
    value_validators={
        "Stundentyp": _is_valid_stundentyp,
        "Dauer": _is_valid_dauer,
    },
    preserve_raw_block_keys=("Oberthema",),
)
"""Schema für Einheiten-Dateien (`Einheiten/*.md`, `.ebw`).

Pflicht sind nur ``Stundentyp`` und ``Dauer``. ``Stundenthema`` ist optional
und darf leer sein: Seit Einheiten zufällige Dateinamen tragen, hängt nichts
mehr am Thema (der Plan liest es per Dataview-Link live). Fehlt der Schlüssel,
ergänzt ihn `lesson_yaml_policy.canonicalize_lesson_yaml` beim nächsten
Speichern als leeren Wert – ein leeres Thema wird nie still ersetzt.
"""

LESSON_PARTIAL_SCHEMA = YamlSchema(
    label=LESSON_SCHEMA.label,
    required_keys=(),
    preserve_raw_block_keys=LESSON_SCHEMA.preserve_raw_block_keys,
)
"""Wie `LESSON_SCHEMA`, aber ohne Pflichtfeld- und Wertprüfung.

Nur zum Bergen vorhandener Keys einer nicht ladbaren Einheit (YAML-Kopf
reparieren); nie als Ladeschema für die Anzeige.
"""

SEQUENCE_PLAN_SCHEMA = YamlSchema(
    label="Sequenz-Datei",
    required_keys=(
        SEQUENCE_YAML_COURSE_PLAN_KEY,
        "Sequenzname",
        "Lerngruppe",
        "Halbjahr",
        SEQUENCE_YAML_FOCUS_COMPETENCIES_KEY,
    ),
)
"""Schema für die persistente Sequenz-Markdown-Datei (`Sequenzen/*.md`).

`Leitkompetenzen` (YAML-Liste, darf leer sein) ist Pflichtfeld: Eine Datei ohne
dieses Feld — z. B. nicht migrierter Altbestand — ist ungültig und wird von der
regulären Schema-Prüfung abgelehnt; es gibt keinen Kompatibilitätspfad.
`Sequenzziel` ist nicht in `required_keys` aufgeführt: es wird bei Neuanlage
leer angelegt und erst später vom Nutzer befüllt (siehe
`FileSystemSequencePlanRepository`).
"""


class FrontmatterMissingError(RuntimeError):
    """Die Datei beginnt nicht mit einem YAML-Block (``---`` in der ersten Zeile fehlt).

    Unterklasse von ``RuntimeError``, damit bestehende ``except RuntimeError``-
    Aufrufer unverändert greifen; wer den Fall unterscheiden muss (z. B. die
    Reparatur-Aktion einer Fehler-Einheit), prüft den Typ statt den Meldungstext.
    """


class FrontmatterUnclosedError(RuntimeError):
    """Der YAML-Block ist geöffnet, aber nie mit ``---`` geschlossen.

    In eine solche Datei wird bewusst nichts geschrieben (auch kein ``fehler``),
    weil unklar ist, wo der Block enden sollte (`frontmatter_entry.set_frontmatter_scalar`).
    """


class RequiredKeysError(RuntimeError):
    """Pflichtfelder fehlen oder sind leer.

    Args:
        message: Nutzerlesbare Meldung (Format unverändert gegenüber früher).
        keys: Die betroffenen Pflichtfelder.
    """

    def __init__(self, message: str, keys: Sequence[str]) -> None:
        super().__init__(message)
        self.keys: tuple[str, ...] = tuple(keys)


class LessonHeadRepairRequired(RuntimeError):
    """Ein normaler Schreibvorgang würde einen ungültigen YAML-Kopf einer Einheit ersetzen.

    Die Schreibgrenze (`LessonRepository.save_lesson_yaml`) löst ihn aus und lässt
    die Datei unverändert: Vorhandene Felder eines kaputten Kopfs gingen sonst still
    verloren (Entscheidung 39). Nur die Aktion „YAML-Kopf reparieren“ schreibt
    ausdrücklich über einen ungültigen Kopf (``repair_head=True``) und übernimmt
    dabei die lesbaren Felder. Unterklasse von ``RuntimeError`` wie die übrigen
    Kopf-Fehler; die Meldung nennt Datei, Ursache und den Weg zur Reparatur.
    """


def _is_empty_value(value: object) -> bool:
    if value is None:
        return True
    if isinstance(value, list):
        return len(value) == 0
    return not str(value).strip()


def parse_yaml_frontmatter(
    text: str, schema: YamlSchema, source_label: str = "<unbekannt>"
) -> tuple[dict[str, object], str]:
    """Parst und validiert YAML-Frontmatter gegen ein Schema.

    Invariante: Alle ``required_keys`` sind vorhanden; ``non_empty_keys`` sind nicht leer.
    Bei Verstoß wird ein ``RuntimeError`` mit Quellenhinweis ausgelöst.

    Raises:
        FrontmatterMissingError: Kein YAML-Block am Dateianfang.
        FrontmatterUnclosedError: YAML-Block nicht geschlossen.
        RequiredKeysError: Pflichtfelder fehlen oder sind leer.
        RuntimeError: Ungültige Werte laut ``value_validators``.
    """
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise FrontmatterMissingError(
            f"Fehlendes YAML-Frontmatter in {schema.label}: {source_label}\n"
            "Erwartet wird ein YAML-Block am Dateianfang (--- ... ---)."
        )

    data: dict[str, object] = {}
    idx = 1
    key: str | None = None
    has_closing = False
    preserve_keys = set(schema.preserve_raw_block_keys)
    block_lines: list[str] = []

    def _finish_block() -> None:
        # Nur für opt-in Keys: enthält der Block eine Nicht-Listen-Zeile,
        # wird er zeilengetreu als `RawYamlBlock` erhalten statt verworfen.
        if key in preserve_keys and any(not ln.strip().startswith("-") for ln in block_lines):
            data[key] = RawYamlBlock(tuple(block_lines))

    while idx < len(lines):
        line = lines[idx]
        if line.strip() == "---":
            has_closing = True
            break

        if re.match(r"^[A-Za-zÄÖÜäöüß].*:\s*", line):
            _finish_block()
            block_lines = []
            left, right = line.split(":", 1)
            key = left.strip()
            value = decode_yaml_scalar(right.strip())
            if value:
                data[key] = value
                key = None
            else:
                data[key] = []
        elif key and line.strip():
            if line[0] in " \t-":
                block_lines.append(line)
            if line.strip().startswith("-"):
                item = decode_yaml_scalar(line.strip()[1:].strip())
                if not isinstance(data.get(key), list):
                    data[key] = []
                current_list = data[key]
                if not isinstance(current_list, list):
                    current_list = []
                    data[key] = current_list
                # Leere Einträge (`- ""`, `- `) werden bewusst NICHT verworfen:
                # Nachgelagerte Prüfungen (Listen-Invariante, Rhythmus-Validator, …)
                # sollen sie sehen und melden, statt dass Daten still verschwinden.
                current_list.append(item)

        idx += 1

    _finish_block()

    if not has_closing:
        raise FrontmatterUnclosedError(f"YAML-Frontmatter nicht geschlossen in Datei: {source_label}")

    missing = [yaml_key for yaml_key in schema.required_keys if yaml_key not in data]
    if missing:
        hint = (
            "\nBitte 'python tools/migrate_plan_table_schema.py' ausführen, um alte Plan-Dateien zu migrieren."
            if "Rhythmus" in missing
            else ""
        )
        raise RequiredKeysError(
            f"Fehlende YAML-Felder in {schema.label}: {source_label}\nFehlend: {', '.join(missing)}{hint}",
            missing,
        )

    empty_required = [yaml_key for yaml_key in schema.non_empty_keys if _is_empty_value(data.get(yaml_key, ""))]
    if empty_required:
        raise RequiredKeysError(
            f"Leere YAML-Pflichtfelder in {schema.label}: {source_label}\nLeer: {', '.join(empty_required)}",
            empty_required,
        )

    validators = schema.value_validators or {}
    invalid_values: list[str] = []
    for yaml_key, validator in validators.items():
        if yaml_key not in data:
            continue
        if not bool(validator(data[yaml_key])):
            invalid_values.append(yaml_key)
    if invalid_values:
        raise RuntimeError(
            f"Ungueltige YAML-Werte in {schema.label}: {source_label}\nFelder: {', '.join(invalid_values)}"
        )

    return data, text


def _frontmatter_bounds(raw_text: str) -> tuple[int, int] | None:
    """Liefert `(start, end)` der Grenzen des Frontmatter-Blocks in `raw_text`, oder `None`.

    Einzige Stelle mit der eigentlichen Grenz-Arithmetik (öffnendes `---\\n` bei Index 0,
    schließendes `\\n---` danach) -- `body_after_frontmatter()` und `frontmatter_text()` teilen
    sich diese Funktion, damit die Boundary-Erkennung nur einmal existiert, auch wenn beide
    Funktionen bei fehlendem/unterminiertem Frontmatter unterschiedlich reagieren (siehe dort).
    Kein Validator, reine Positionsermittlung.

    `start` ist die Position direkt nach dem öffnenden `---\\n` (Beginn des Frontmatter-Texts),
    `end` die Position des öffnenden `\\n` vor dem schließenden `---`.
    """
    if not raw_text.startswith("---\n"):
        return None
    end = raw_text.find("\n---", 4)
    if end == -1:
        return None
    return 4, end


def body_after_frontmatter(raw_text: str) -> str:
    """Liefert den Markdown-Body nach dem YAML-Frontmatter (ohne `---`-Block).

    Zentrale Ablösung der zuvor 3x unabhängig duplizierten Hand-Roll-Logik
    (`plan_table_file_repository.py::save_linked_lesson_yaml`,
    `ub_repository.py::load_ub_markdown`).
    Reine Funktion auf bereits eingelesenem Text — komponierbar mit
    `parse_yaml_frontmatter`s vorhandenem `(data, text)`-Rückgabewert
    (`body_after_frontmatter(parse_yaml_frontmatter(...)[1])`) oder direkt auf
    frisch gelesenem Rohtext, ohne `parse_yaml_frontmatter`s bestehende
    Signatur/Vertrag zu verändern. Kein Validator: liefert bei fehlendem oder
    unterminiertem Frontmatter einfach den Text unverändert zurück, statt zu
    werfen — Validierung ist Aufgabe von `parse_yaml_frontmatter`. Siehe
    `frontmatter_text()` für das Gegenstück mit abweichender Fehlersemantik.

    Args:
        raw_text: Vollständiger Dateiinhalt inkl. Frontmatter, oder Text ohne
            Frontmatter (wird dann unverändert zurückgegeben).

    Returns:
        Der Body-Text ohne führende Leerzeilen.

    Example::

        body_after_frontmatter("---\\nStundenthema: X\\n---\\n\\nBody")
        # -> "Body"
    """
    bounds = _frontmatter_bounds(raw_text)
    if bounds is None:
        return raw_text
    _, end = bounds
    return raw_text[end + 4 :].lstrip("\n")


def frontmatter_text(raw_text: str) -> str | None:
    """Liefert den rohen YAML-Frontmatter-Text (zwischen den `---`-Marken, ohne die Marken
    selbst), oder `None` bei fehlendem/unterminiertem Frontmatter.

    Gegenstück zu `body_after_frontmatter()` (liefert die jeweils andere Hälfte) — bewusst
    ANDERE Fehlersemantik: wo `body_after_frontmatter()` bei fehlendem/kaputtem Frontmatter
    still den unveränderten Text zurückgibt, signalisiert `frontmatter_text()` das als harten
    `None`-Fall, da Aufrufer wie `FileSystemKompetenzGraphRepository` das als eigenen
    Diagnosefall behandeln müssen (siehe `kompetenzgraph_repository.py::_process_node_file`).
    Beide Funktionen teilen sich `_frontmatter_bounds()` als einzige Grenzerkennung.

    Example::

        frontmatter_text("---\\nprimarer_bereich: x\\n---\\n\\nBody")
        # -> "primarer_bereich: x"
    """
    bounds = _frontmatter_bounds(raw_text)
    if bounds is None:
        return None
    start, end = bounds
    return raw_text[start:end]


def split_frontmatter_block(raw_text: str) -> tuple[str, str]:
    """Teilt einen Dateitext wörtlich in Frontmatter-Block und Rest: ``head + rest == raw_text``.

    ``head`` reicht vom öffnenden ``---`` bis einschließlich des schließenden
    ``---`` (ohne dessen Zeilenumbruch); ohne (oder mit unterminiertem)
    Frontmatter ist ``head`` leer. Für Schreibwege, die nur den Body ändern und
    das Frontmatter byte-genau erhalten müssen (z. B. ``## Ideen`` einer Einheit).
    Teilt sich `_frontmatter_bounds()` mit `body_after_frontmatter()`.

    Example::

        split_frontmatter_block("---\\na: 1\\n---\\n\\nBody")
        # -> ("---\\na: 1\\n---", "\\n\\nBody")
    """
    bounds = _frontmatter_bounds(raw_text)
    if bounds is None:
        return "", raw_text
    _, end = bounds
    return raw_text[: end + 4], raw_text[end + 4 :]


def _yaml_scalar_line(key: str, value: object) -> str:
    """Rendert eine einzelne skalare YAML-Zeile, mit Link-Escaping bei Bedarf."""
    text = "true" if value is True else "false" if value is False else str(value or "")
    if whole_wiki_link(text) is not None or MARKDOWN_LINK_VALUE_RE.fullmatch(text):
        return f"{key}: {yaml_double_quote(text)}"
    return f"{key}: {text}"


def render_yaml_frontmatter(ordered_keys: Sequence[str], values: dict[str, object]) -> str:
    """Rendert einen YAML-Frontmatter-Block aus geordneten Schlüsseln + Werten.

    Zentrale Ablösung der zuvor 2x unabhängig duplizierten Renderer
    (`plan_table_file_repository.py::_render_yaml_frontmatter`,
    `ub_repository.py::FileSystemUbRepository._render_yaml_frontmatter`)
    inklusive der dort ebenfalls doppelt definierten
    Link-Erkennung (Wiki-Links heute über `wiki_links.whole_wiki_link`). Übernimmt nur die reine
    Rendering-Mechanik (Listenwerte als ``key:\\n  - "x"``, Skalare als
    ``key: value``/``key: "escaped"``); welche Keys in welcher Reihenfolge
    gerendert werden, bleibt bewusst Aufrufer-Entscheidung (Lesson-Seite:
    `canonicalize_lesson_yaml`+`allowed_keys_for_type`, Stundentyp-abhängig;
    UB-Seite: feste 4-Key-Tuple) — diese Policy wird hier nicht dupliziert,
    nur die gemeinsame Zeilen-Komposition.

    Args:
        ordered_keys: Zu rendernde Keys, in Ausgabereihenfolge.
        values: Dict mit den Werten; fehlende Keys werden übersprungen. Ein
            Aufrufer, der jeden Key immer rendern will (unabhängig davon, ob
            er im Quelldict vorkommt), muss `values` vorab entsprechend
            vorbefüllen (z. B. per `{k: data.get(k, "") for k in keys}`).

    Returns:
        Frontmatter-Block inkl. öffnendem/schließendem `---` und
        abschließender Leerzeile, bereit zur Konkatenation mit dem Body.

    Example::

        render_yaml_frontmatter(["Stundentyp", "Kompetenzen"], {"Stundentyp": "LZK", "Kompetenzen": ["PK1"]})
        # -> '---\\nStundentyp: LZK\\nKompetenzen:\\n  - "PK1"\\n---\\n\\n'
    """
    lines = ["---"]
    for key in ordered_keys:
        if key not in values:
            continue
        value = values[key]
        if isinstance(value, RawYamlBlock):
            lines.append(f"{key}:")
            lines.extend(value.lines)
        elif isinstance(value, list):
            lines.append(f"{key}:")
            lines.extend(f"  - {yaml_double_quote(item)}" for item in value)
        else:
            lines.append(_yaml_scalar_line(key, value))
    lines.append("---")
    return "\n".join(lines) + "\n\n"
