"""Statusmodell einer Einheit, Ein-Key-Schreiber und die Schema-Rolle von ``fehler``/``warnung``."""

from __future__ import annotations

from pathlib import PurePath

import pytest

from kursplaner.core.domain.frontmatter_entry import set_frontmatter_scalar
from kursplaner.core.domain.lesson_yaml_policy import (
    LESSON_TYPE_VALUES,
    allowed_keys_for_type,
    canonicalize_lesson_yaml,
)
from kursplaner.core.domain.list_cell_text import ListFieldViolationError
from kursplaner.core.domain.unit_status import (
    UNIT_ERROR_KEY,
    UNIT_OK,
    UNIT_WARNING_KEY,
    UnitStatusLevel,
    derive_unit_status,
    single_line_error_text,
)
from kursplaner.core.domain.yaml_registry import (
    LESSON_SCHEMA,
    FrontmatterMissingError,
    FrontmatterUnclosedError,
    RequiredKeysError,
    parse_yaml_frontmatter,
    render_yaml_frontmatter,
)

# --- Statusmodell -----------------------------------------------------------------------------


def test_error_wins_over_warnings():
    status = derive_unit_status(error="kaputt", warnings=["Termin prüfen"])

    assert status.level is UnitStatusLevel.ERROR
    assert status.messages == ("kaputt",)
    assert status.tooltip_text() == "Fehler: kaputt"


def test_warnings_without_error():
    status = derive_unit_status(error="", warnings=["A", "B"])

    assert status.is_warning and not status.is_error
    assert status.tooltip_text() == "Warnung: A\nWarnung: B"


def test_nothing_is_ok():
    assert derive_unit_status(error="  ", warnings=[]) is UNIT_OK
    assert UNIT_OK.tooltip_text() == ""


def test_single_line_error_text_replaces_path_and_joins_lines():
    path = PurePath("C:/k/Einheiten/ab12cd.md")
    message = f"Fehlende YAML-Felder in Stunden-Datei: {path}\nFehlend:   Dauer\n"

    assert single_line_error_text(message, path) == "Fehlende YAML-Felder in Stunden-Datei: ab12cd.md – Fehlend: Dauer"


# --- Typisierte Parser-Ausnahmen --------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "error_type"),
    [
        ("Nur Text", FrontmatterMissingError),
        ("---\nDauer: 2\n", FrontmatterUnclosedError),
        ("---\nDauer: 2\n---\n", RequiredKeysError),
        ("---\nStundentyp:\nDauer: 2\n---\n", RequiredKeysError),
    ],
)
def test_parser_raises_typed_errors_that_stay_runtime_errors(text, error_type):
    with pytest.raises(error_type) as info:
        parse_yaml_frontmatter(text, LESSON_SCHEMA, "x.md")

    assert isinstance(info.value, RuntimeError)


def test_required_keys_error_names_the_keys():
    with pytest.raises(RequiredKeysError) as info:
        parse_yaml_frontmatter("---\nStundenthema: a\n---\n", LESSON_SCHEMA, "x.md")

    assert info.value.keys == ("Stundentyp", "Dauer")


# --- Ein-Key-Schreiber ------------------------------------------------------------------------

_BODY = "\n\n# Ideen\n- ---\nText: bleibt\n"


def test_adds_key_before_closing_marker_and_keeps_body_bytes():
    text = "---\nStundentyp: Unterricht\nDauer: 2\n---" + _BODY

    result = set_frontmatter_scalar(text, UNIT_ERROR_KEY, 'Listeneintrag "x" ungültig')

    assert result == '---\nStundentyp: Unterricht\nDauer: 2\nfehler: "Listeneintrag \\"x\\" ungültig"\n---' + _BODY
    data, _ = parse_yaml_frontmatter(result, LESSON_SCHEMA, "x.md")
    assert data[UNIT_ERROR_KEY] == 'Listeneintrag "x" ungültig'


def test_replaces_in_place_and_is_identical_for_same_value():
    text = '---\nfehler: "alt"\nStundentyp: Unterricht\nDauer: 2\n---' + _BODY

    replaced = set_frontmatter_scalar(text, UNIT_ERROR_KEY, "neu")

    assert replaced == '---\nfehler: "neu"\nStundentyp: Unterricht\nDauer: 2\n---' + _BODY
    assert set_frontmatter_scalar(replaced, UNIT_ERROR_KEY, "neu") == replaced


def test_removes_key_including_block_lines():
    text = "---\nStundentyp: Unterricht\nfehler:\n  - a\n  - b\nDauer: 2\n---" + _BODY

    assert set_frontmatter_scalar(text, UNIT_ERROR_KEY, None) == "---\nStundentyp: Unterricht\nDauer: 2\n---" + _BODY


def test_missing_frontmatter_gets_new_head_only_with_a_value():
    assert set_frontmatter_scalar("Nur Text", UNIT_ERROR_KEY, None) == "Nur Text"
    assert (
        set_frontmatter_scalar("Nur Text", UNIT_ERROR_KEY, "kein Kopf") == '---\nfehler: "kein Kopf"\n---\n\nNur Text'
    )


def test_unclosed_frontmatter_is_not_writable():
    assert set_frontmatter_scalar("---\nDauer: 2\nText", UNIT_ERROR_KEY, "x") is None


# --- Schema-Rolle -----------------------------------------------------------------------------


@pytest.mark.parametrize("stundentyp", LESSON_TYPE_VALUES)
def test_warning_key_is_allowed_for_every_type_but_error_key_never(stundentyp):
    keys = allowed_keys_for_type(stundentyp)

    assert UNIT_WARNING_KEY in keys
    assert UNIT_ERROR_KEY not in keys


def test_canonicalize_keeps_warnings_drops_empty_warnings_and_error_key():
    with_warning = canonicalize_lesson_yaml(
        {"Stundentyp": "LZK", "Dauer": "2", UNIT_WARNING_KEY: ["Termin prüfen"], UNIT_ERROR_KEY: "alt"}
    )
    empty = canonicalize_lesson_yaml({"Stundentyp": "Unterricht", "Dauer": "2", UNIT_WARNING_KEY: []})

    assert with_warning[UNIT_WARNING_KEY] == ["Termin prüfen"]
    assert UNIT_ERROR_KEY not in with_warning
    assert UNIT_WARNING_KEY not in empty
    rendered = render_yaml_frontmatter(allowed_keys_for_type("Unterricht"), empty)
    assert UNIT_WARNING_KEY not in rendered


def test_invalid_warning_entry_violates_list_invariant():
    with pytest.raises(ListFieldViolationError):
        canonicalize_lesson_yaml({"Stundentyp": "Unterricht", "Dauer": "2", UNIT_WARNING_KEY: [" x"]})
