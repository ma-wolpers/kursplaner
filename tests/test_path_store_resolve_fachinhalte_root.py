from kursplaner.core.config.path_store import (
    BAUKASTEN_DIR_KEY,
    FACHINHALTE_DIR_KEY,
    resolve_fachinhalte_root,
)
from kursplaner.core.config.workspace_paths import WorkspacePaths


def test_uses_directly_configured_fachinhalte_path_if_it_exists(tmp_path):
    configured = tmp_path / "Configured-Fachinhalte"
    configured.mkdir()
    values = {FACHINHALTE_DIR_KEY: str(configured), BAUKASTEN_DIR_KEY: ""}

    result = resolve_fachinhalte_root(tmp_path / "Unterricht", values, WorkspacePaths(tmp_path))

    assert result == configured.resolve()


def test_falls_back_to_named_child_search_under_baukasten(tmp_path):
    baukasten = tmp_path / "Baukasten"
    fachinhalte = baukasten / "34 Fachinhalte"
    fachinhalte.mkdir(parents=True)
    values = {FACHINHALTE_DIR_KEY: "", BAUKASTEN_DIR_KEY: str(baukasten)}

    result = resolve_fachinhalte_root(tmp_path / "Unterricht", values, WorkspacePaths(tmp_path))

    assert result == fachinhalte.resolve()


def test_falls_back_to_historical_misspelling_fachenhalte(tmp_path):
    baukasten = tmp_path / "Baukasten"
    fachinhalte = baukasten / "34 Fachenhalte"
    fachinhalte.mkdir(parents=True)
    values = {FACHINHALTE_DIR_KEY: "", BAUKASTEN_DIR_KEY: str(baukasten)}

    result = resolve_fachinhalte_root(tmp_path / "Unterricht", values, WorkspacePaths(tmp_path))

    assert result == fachinhalte.resolve()


def test_falls_back_to_baukasten_next_to_unterricht_dir_when_not_configured(tmp_path):
    unterricht_dir = tmp_path / "Unterricht"
    unterricht_dir.mkdir()
    fachinhalte = tmp_path / "30 Baukasten" / "34 Fachinhalte"
    fachinhalte.mkdir(parents=True)
    values = {FACHINHALTE_DIR_KEY: "", BAUKASTEN_DIR_KEY: ""}

    result = resolve_fachinhalte_root(unterricht_dir, values, WorkspacePaths(tmp_path))

    assert result == fachinhalte.resolve()


def test_returns_none_when_nothing_resolves(tmp_path):
    values = {FACHINHALTE_DIR_KEY: "", BAUKASTEN_DIR_KEY: ""}

    result = resolve_fachinhalte_root(tmp_path / "Unterricht", values, WorkspacePaths(tmp_path))

    assert result is None
