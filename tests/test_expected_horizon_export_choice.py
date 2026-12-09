"""Exportauswahl eines Kompetenzhorizonts: Zielarten, Formate, Merken in der LZK."""

from __future__ import annotations

import pytest

from kursplaner.core.domain.expected_horizon import GoalKind
from kursplaner.core.domain.expected_horizon_export_choice import (
    KH_EXCLUDED_GOALS_KEY,
    KH_FORMAT_KEY,
    HorizonExportChoice,
    HorizonExportFormat,
    HorizonGoalSelection,
    choice_from_lzk_yaml,
    with_choice_fields,
)

ALL = HorizonGoalSelection()
NO_EXTRA = HorizonGoalSelection(frozenset({GoalKind.TEILZIEL, GoalKind.SONDERZIEL}))


def test_lesson_goals_are_always_included_and_cannot_be_excluded():
    assert NO_EXTRA.includes(GoalKind.STUNDENZIEL) and not NO_EXTRA.includes(GoalKind.TEILZIEL)
    assert HorizonGoalSelection.including([GoalKind.SONDERZIEL]).included_fields() == (
        (GoalKind.SONDERZIEL, "Sonderziele"),
    )
    with pytest.raises(ValueError):
        HorizonGoalSelection(frozenset({GoalKind.STUNDENZIEL}))


@pytest.mark.parametrize(
    ("fmt", "markdown", "pdf", "extension"),
    [
        (HorizonExportFormat.BOTH, True, True, ".md"),
        (HorizonExportFormat.MARKDOWN, True, False, ".md"),
        (HorizonExportFormat.PDF, False, True, ".pdf"),
    ],
)
def test_formats_say_which_files_are_written(fmt, markdown, pdf, extension):
    assert (fmt.writes_markdown, fmt.writes_pdf, fmt.primary_extension) == (markdown, pdf, extension)


def test_missing_fields_mean_the_old_default():
    assert choice_from_lzk_yaml({}) == HorizonExportChoice(ALL, HorizonExportFormat.BOTH)


def test_choice_round_trips_through_the_lzk_yaml_and_defaults_remove_their_fields():
    choice = HorizonExportChoice(HorizonGoalSelection(frozenset({GoalKind.SONDERZIEL})), HorizonExportFormat.PDF)
    data = with_choice_fields({"Stundentyp": "LZK"}, choice)
    assert data[KH_EXCLUDED_GOALS_KEY] == ["Sonderziele"] and data[KH_FORMAT_KEY] == "PDF"
    assert choice_from_lzk_yaml(data) == choice
    back = with_choice_fields(data, HorizonExportChoice())
    assert back == {"Stundentyp": "LZK"}  # Standard: nichts Überflüssiges speichern


def test_unknown_or_hand_typed_values_are_ignored_case_insensitively():
    data = {KH_EXCLUDED_GOALS_KEY: ["teilziele", "Zusatzziele"], KH_FORMAT_KEY: "pdf"}
    assert choice_from_lzk_yaml(data) == HorizonExportChoice(
        HorizonGoalSelection(frozenset({GoalKind.TEILZIEL})), HorizonExportFormat.PDF
    )
    assert choice_from_lzk_yaml({KH_FORMAT_KEY: "Word"}).export_format is HorizonExportFormat.BOTH
