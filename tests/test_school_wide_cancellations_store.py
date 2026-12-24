from __future__ import annotations

from datetime import date

import pytest

from kursplaner.core.config.ui_preferences_store import UiPreferencesStore
from kursplaner.core.domain.school_wide_cancellation import SchoolWideCancellationEntry
from kursplaner.core.ports.storage_errors import StorageError
from kursplaner.infrastructure.config import school_wide_cancellations_store as module
from kursplaner.infrastructure.config.school_wide_cancellations_store import FileSchoolWideCancellationsStore
from tests.settings_test_support import MemorySettingsDocument


@pytest.fixture
def setup(tmp_path):
    """Store mit Einstellungen im Speicher und Standard-/Altpfad unter ``tmp_path``."""
    document = MemorySettingsDocument()
    preferences = UiPreferencesStore(document)
    default_path = tmp_path / "default" / "schulweite_ausfaelle.json"
    legacy_path = tmp_path / "legacy" / "schulweite_ausfaelle.json"
    store = FileSchoolWideCancellationsStore(preferences, default_path=default_path, legacy_path=legacy_path)
    return {"store": store, "default": default_path, "legacy": legacy_path, "document": document}


def _override(setup) -> str:
    return str(setup["document"].payload.get("school_wide_cancellations_path", ""))


def test_empty_override_uses_default_path(setup):
    assert setup["store"]._store_path() == setup["default"]


def test_legacy_default_is_migrated_and_removed(setup):
    legacy = setup["legacy"]
    legacy.parent.mkdir(parents=True, exist_ok=True)
    legacy.write_text('{"entries": []}', encoding="utf-8")

    resolved = setup["store"]._store_path()

    assert resolved == setup["default"]
    assert resolved.read_text(encoding="utf-8") == '{"entries": []}'
    assert not legacy.exists()


def test_legacy_migration_skipped_if_default_already_has_data(setup):
    legacy, default = setup["legacy"], setup["default"]
    legacy.parent.mkdir(parents=True, exist_ok=True)
    legacy.write_text('{"entries": ["old"]}', encoding="utf-8")
    default.parent.mkdir(parents=True, exist_ok=True)
    default.write_text('{"entries": ["new"]}', encoding="utf-8")

    setup["store"]._store_path()

    assert legacy.exists()
    assert default.read_text(encoding="utf-8") == '{"entries": ["new"]}'


def test_change_location_copies_and_removes_old_file(setup, tmp_path):
    old_default = setup["default"]
    old_default.parent.mkdir(parents=True, exist_ok=True)
    old_default.write_text('{"entries": ["real-data"]}', encoding="utf-8")

    new_target = tmp_path / "custom" / "schulweite_ausfaelle.json"
    setup["store"].change_location(str(new_target))

    assert new_target.read_text(encoding="utf-8") == '{"entries": ["real-data"]}'
    assert not old_default.exists()
    assert _override(setup) == str(new_target)
    assert setup["store"].location_override() == str(new_target)


def test_change_location_keeps_old_path_when_copy_fails(setup, monkeypatch):
    old_default = setup["default"]
    old_default.parent.mkdir(parents=True, exist_ok=True)
    old_default.write_text('{"entries": ["real-data"]}', encoding="utf-8")

    def _boom(*_args, **_kwargs):
        raise StorageError("Zugriff verweigert")

    monkeypatch.setattr(module, "copy_file", _boom)

    with pytest.raises(RuntimeError, match="nicht nutzbar"):
        setup["store"].change_location(str(old_default.parent.parent / "unwritable" / "x.json"))

    # Override wurde nicht gespeichert, alter Pfad bleibt aktiv.
    assert _override(setup) == ""
    assert old_default.exists()


def test_change_location_probes_existing_target_without_changing_it(setup, tmp_path):
    target = tmp_path / "vorhanden" / "schulweite_ausfaelle.json"
    target.parent.mkdir(parents=True)
    target.write_text('{"entries": ["dort"]}', encoding="utf-8")

    setup["store"].change_location(str(target))

    assert target.read_text(encoding="utf-8") == '{"entries": ["dort"]}'
    assert _override(setup) == str(target)


def test_change_location_probe_leaves_no_file_behind(setup, tmp_path):
    target = tmp_path / "leer" / "schulweite_ausfaelle.json"

    setup["store"].change_location(str(target))

    assert not target.exists()
    assert list(target.parent.iterdir()) == []
    assert _override(setup) == str(target)


def test_change_location_empty_string_resets_to_default(setup):
    setup["store"].change_location("")
    assert _override(setup) == ""
    assert setup["store"]._store_path() == setup["default"]


def test_change_location_same_path_is_noop_for_migration(setup):
    default = setup["default"]
    default.parent.mkdir(parents=True, exist_ok=True)
    default.write_text('{"entries": []}', encoding="utf-8")

    setup["store"].change_location(str(default))

    assert default.exists()
    assert _override(setup) == str(default)


def test_load_and_save_round_trip_uses_resolved_path(setup):
    store = setup["store"]
    assert store.load() == []

    entry = SchoolWideCancellationEntry(
        entry_id="abc",
        reason="Testtag",
        date_from=date(2026, 1, 1),
        date_to=date(2026, 1, 1),
        grade_levels=frozenset({7}),
        created_at="2026-01-01T00:00:00",
    )
    store.save([entry])

    reloaded = store.load()
    assert len(reloaded) == 1
    assert reloaded[0].entry_id == "abc"
    assert setup["default"].exists()
