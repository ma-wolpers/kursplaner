"""Arbeitsbereich vom Startskript, leere Standardpfade, mitgeliefertes Manifest.

Seit 2026-12-24 ermittelt der Kursplaner seinen Ort nie selbst (Prinzip F) und kennt
keine persönlichen Standardorte: Alle Pfade sind Einstellungen und anfangs leer.
"""

from __future__ import annotations

from pathlib import Path

from kursplaner.core.config.path_field_definitions import (
    CALENDAR_DIR_KEY,
    KOMPETENZ_MANIFEST_PATH_KEY,
    PATH_FIELD_DEFINITIONS,
    UNTERRICHT_DIR_KEY,
)
from kursplaner.core.config.path_store import DEFAULT_PATH_VALUES, get_managed_paths, validate_paths
from kursplaner.core.config.workspace_paths import WorkspacePaths
from kursplaner.infrastructure.config import build_settings_stores
from kursplaner.infrastructure.repositories.kompetenzkatalog_repository import FileSystemKompetenzkatalogRepository
from kursplaner.infrastructure.storage import resource_path
from tests.settings_test_support import FILE_QUERIES, memory_path_values


def test_workspace_is_two_levels_above_the_program_folder(tmp_path):
    program_root = tmp_path / "Code" / "kursplaner"

    assert WorkspacePaths.for_program_root(program_root, FILE_QUERIES).root == tmp_path


def test_values_inside_the_workspace_are_stored_relative_and_resolve_back(tmp_path):
    workspace = WorkspacePaths(tmp_path, FILE_QUERIES)
    target = tmp_path / "Vault" / "Kurse"

    stored = workspace.normalize(str(target))

    assert stored == "Vault/Kurse"
    assert workspace.to_path(stored) == target.resolve()


def test_values_on_another_drive_keep_their_drive(tmp_path):
    workspace = WorkspacePaths(Path("Q:/arbeitsbereich"), FILE_QUERIES)

    assert workspace.to_path("__abs__/z/Kurse/Mathe") == Path("Z:/Kurse/Mathe").resolve()
    assert workspace.normalize("") == ""


def test_there_are_no_default_paths():
    assert set(DEFAULT_PATH_VALUES) == {field.key for field in PATH_FIELD_DEFINITIONS}
    assert set(DEFAULT_PATH_VALUES.values()) == {""}


def test_fresh_store_asks_for_every_path_except_the_optional_manifest():
    store = memory_path_values()
    values = store.load_values()

    issues = validate_paths(get_managed_paths(values, store.workspace), store.workspace.queries, values)

    asked = {issue.key for issue in issues}
    assert UNTERRICHT_DIR_KEY in asked and CALENDAR_DIR_KEY in asked
    assert KOMPETENZ_MANIFEST_PATH_KEY not in asked
    assert asked == {field.key for field in PATH_FIELD_DEFINITIONS if not field.optional}


def test_empty_manifest_means_the_bundled_one():
    store = memory_path_values()

    assert get_managed_paths(store.load_values(), store.workspace).kompetenz_manifest_path is None
    repo = FileSystemKompetenzkatalogRepository(store)
    assert repo.default_manifest_path() == resource_path(FileSystemKompetenzkatalogRepository.BUNDLED_MANIFEST)
    assert repo.list_manifest_entries()  # das mitgelieferte Manifest ist lesbar


def test_settings_files_live_under_the_program_folder_config(tmp_path):
    program_root = tmp_path / "Code" / "kursplaner"

    stores = build_settings_stores(program_root)

    config = program_root / "config"
    assert stores.file_relation_registry_path == config / "file_relation_registry.json"
    assert stores.kompetenzgraph_cache_path == config / "kompetenzgraph_cache.json"
    assert stores.path_values.workspace == WorkspacePaths(tmp_path, FILE_QUERIES)
    assert not config.exists()  # gebaut wird ohne Dateizugriff
