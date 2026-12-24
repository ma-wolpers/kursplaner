"""Export-Einstellungen (bw-gui-Entscheidung 48): Felder angeboten, Rohwerte gespeichert, Schnappschuss getauscht."""

from __future__ import annotations

from bw_gui.dialogs.export_settings import LOCKED_TARGET_POLICY_KEY, OPEN_AFTER_EXPORT_KEY
from bw_gui.files import current_export_settings
from bw_gui.testing.export_settings_check import check_export_settings_offered

from kursplaner.adapters.gui.export_preferences import (
    apply_stored_export_settings,
    save_export_from_values,
    stored_export_values,
)
from kursplaner.adapters.gui.settings_spec import build_settings_spec
from kursplaner.core.config.ui_preferences_store import ExportPreferences, UiPreferencesStore
from kursplaner.core.usecases.path_settings_usecase import PathSettingsUseCase
from kursplaner.infrastructure.config.json_settings_document import JsonSettingsDocument
from kursplaner.infrastructure.storage import EXPORT_KINDS
from tests.settings_test_support import memory_path_values, memory_preferences


def test_settings_dialog_offers_both_export_fields():
    spec = build_settings_spec(PathSettingsUseCase(memory_path_values()))
    assert check_export_settings_offered(spec, EXPORT_KINDS) == []


def test_unset_values_are_bw_gui_defaults():
    preferences = memory_preferences()
    assert preferences.load_export_preferences() == ExportPreferences()
    assert stored_export_values(preferences) == {OPEN_AFTER_EXPORT_KEY: True, LOCKED_TARGET_POLICY_KEY: "error"}
    apply_stored_export_settings(preferences)
    assert current_export_settings().open_after_export is True
    assert current_export_settings().locked_target_policy == "error"


def test_commit_saves_normalized_values_and_swaps_the_snapshot():
    preferences = memory_preferences()

    stored = save_export_from_values(
        preferences, {OPEN_AFTER_EXPORT_KEY: False, LOCKED_TARGET_POLICY_KEY: "alternate_name", "andere": 1}
    )

    assert stored == ExportPreferences(open_after=False, locked_target_policy="alternate_name")
    assert preferences.load_export_preferences() == stored
    assert current_export_settings().open_after_export is False
    assert current_export_settings().locked_target_policy == "alternate_name"


def test_unknown_policy_falls_back_to_report_error():
    preferences = memory_preferences()
    stored = save_export_from_values(preferences, {OPEN_AFTER_EXPORT_KEY: None, LOCKED_TARGET_POLICY_KEY: "egal"})
    assert stored == ExportPreferences(open_after=True, locked_target_policy="error")


def test_export_preferences_round_trip_keeps_other_settings(tmp_path):
    target = tmp_path / "ui_preferences.json"
    store = UiPreferencesStore(JsonSettingsDocument(target))
    store.save_theme_key("dark")
    store.save_export_preferences(ExportPreferences(open_after=False, locked_target_policy="error"))

    reloaded = UiPreferencesStore(JsonSettingsDocument(target))
    assert reloaded.load_export_preferences() == ExportPreferences(open_after=False, locked_target_policy="error")
    assert reloaded.load_theme_key("light") == "dark"


def test_wrongly_typed_stored_values_become_unset(tmp_path):
    target = tmp_path / "ui_preferences.json"
    target.write_text('{"export": {"open_after": "ja", "locked_target_policy": 3}}', encoding="utf-8")
    assert UiPreferencesStore(JsonSettingsDocument(target)).load_export_preferences() == ExportPreferences()
