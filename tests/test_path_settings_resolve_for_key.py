"""`PathSettingsUseCase.resolve_for_key`: ein leeres Feld ist „nicht eingestellt“, nie der Arbeitsbereich."""

from __future__ import annotations

import pytest

from kursplaner.core.config.path_store import BAUKASTEN_DIR_KEY, FACHINHALTE_DIR_KEY, UNTERRICHT_DIR_KEY
from kursplaner.core.config.workspace_paths import WorkspacePaths
from kursplaner.core.usecases.path_settings_usecase import PathSettingsUseCase
from tests.settings_test_support import FILE_QUERIES


class _Store:
    """Nur der Arbeitsbereich wird gebraucht; geladen oder gespeichert wird nichts."""

    def __init__(self, workspace: WorkspacePaths) -> None:
        self.workspace = workspace


@pytest.fixture
def usecase(tmp_path):
    return PathSettingsUseCase(_Store(WorkspacePaths(tmp_path, FILE_QUERIES)))


@pytest.mark.parametrize("raw", ["", "   "])
def test_empty_folder_field_is_none_not_the_workspace(usecase, raw):
    """Vorher lieferte ein leeres Baukasten-Feld den (existierenden) Arbeitsbereich: der Hinweis
    „Baukastenordner fehlt“ der Stundenumwandlung erschien nie."""
    assert usecase.resolve_for_key({BAUKASTEN_DIR_KEY: raw}, BAUKASTEN_DIR_KEY) is None


def test_missing_key_in_values_is_none(usecase):
    assert usecase.resolve_for_key({}, FACHINHALTE_DIR_KEY) is None


def test_set_value_resolves_relative_to_the_workspace(usecase, tmp_path):
    assert usecase.resolve_for_key({UNTERRICHT_DIR_KEY: "Unterricht"}, UNTERRICHT_DIR_KEY) == (
        tmp_path / "Unterricht"
    ).resolve()


def test_unknown_key_still_raises(usecase):
    with pytest.raises(KeyError):
        usecase.resolve_for_key({"x": "y"}, "x")
