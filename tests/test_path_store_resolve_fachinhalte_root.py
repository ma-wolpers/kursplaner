"""`resolve_fachinhalte_root`: nur das Pfadfeld „Fachinhalte“, keine Suche nach Ordnernamen."""

from kursplaner.core.config.path_store import (
    BAUKASTEN_DIR_KEY,
    FACHINHALTE_DIR_KEY,
    resolve_fachinhalte_root,
)
from kursplaner.core.config.workspace_paths import WorkspacePaths
from tests.settings_test_support import FILE_QUERIES


def test_uses_configured_fachinhalte_path_if_it_exists(tmp_path):
    configured = tmp_path / "Configured-Fachinhalte"
    configured.mkdir()
    values = {FACHINHALTE_DIR_KEY: str(configured), BAUKASTEN_DIR_KEY: ""}

    result = resolve_fachinhalte_root(values, WorkspacePaths(tmp_path, FILE_QUERIES))

    assert result == configured.resolve()


def test_relative_value_resolves_against_the_workspace(tmp_path):
    (tmp_path / "Baukasten" / "Fachinhalte").mkdir(parents=True)
    values = {FACHINHALTE_DIR_KEY: "Baukasten/Fachinhalte"}

    result = resolve_fachinhalte_root(values, WorkspacePaths(tmp_path, FILE_QUERIES))

    assert result == (tmp_path / "Baukasten" / "Fachinhalte").resolve()


def test_no_search_by_folder_name_under_baukasten(tmp_path):
    """Früher wurde unter dem Baukasten nach einem Fachinhalte-Ordner gesucht; das ist weg."""
    baukasten = tmp_path / "Baukasten"
    (baukasten / "Fachinhalte").mkdir(parents=True)
    values = {FACHINHALTE_DIR_KEY: "", BAUKASTEN_DIR_KEY: str(baukasten)}

    assert resolve_fachinhalte_root(values, WorkspacePaths(tmp_path, FILE_QUERIES)) is None


def test_empty_value_is_not_the_workspace_root(tmp_path):
    """Ein leerer Wert gilt als nicht eingestellt, obwohl der Arbeitsbereich ein Ordner ist."""
    assert resolve_fachinhalte_root({FACHINHALTE_DIR_KEY: "  "}, WorkspacePaths(tmp_path, FILE_QUERIES)) is None


def test_missing_folder_gives_none(tmp_path):
    values = {FACHINHALTE_DIR_KEY: str(tmp_path / "fehlt")}

    assert resolve_fachinhalte_root(values, WorkspacePaths(tmp_path, FILE_QUERIES)) is None
