import json
from datetime import time

from kursplaner.core.config import ui_preferences_store
from kursplaner.core.config.ui_preferences_store import UiPreferencesStore
from kursplaner.core.usecases.column_visibility_projection_usecase import ColumnVisibilitySettings
from kursplaner.infrastructure.config.json_settings_document import JsonSettingsDocument


def test_theme_save_keeps_existing_column_visibility_payload(tmp_path, monkeypatch):
    target = tmp_path / "ui_preferences.json"
    target.write_text(
        json.dumps(
            {
                "column_visibility": {
                    "hide_ausfall": True,
                    "hint_ausfall": True,
                }
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    store = UiPreferencesStore(JsonSettingsDocument(target))

    store.save_theme_key("forest")

    payload = json.loads(target.read_text(encoding="utf-8"))
    assert payload["theme"] == "forest"
    assert payload["column_visibility"]["hide_ausfall"] is True
    assert payload["column_visibility"]["hint_ausfall"] is True


def test_save_and_load_column_visibility_settings_roundtrip(tmp_path, monkeypatch):
    target = tmp_path / "ui_preferences.json"
    store = UiPreferencesStore(JsonSettingsDocument(target))

    expected = ColumnVisibilitySettings(
        hide_unterricht=True,
        hide_lzk=False,
        hide_ausfall=True,
        hide_hospitation=False,
        hide_leer=True,
        hint_unterricht=True,
        hint_lzk=False,
        hint_ausfall=True,
        hint_hospitation=False,
        hint_leer=True,
    )

    store.save_column_visibility_settings(expected)
    loaded = store.load_column_visibility_settings()

    assert loaded == expected


def test_load_column_visibility_settings_returns_defaults_for_invalid_payload(tmp_path, monkeypatch):
    target = tmp_path / "ui_preferences.json"
    target.write_text(json.dumps({"column_visibility": "invalid"}), encoding="utf-8")
    store = UiPreferencesStore(JsonSettingsDocument(target))

    loaded = store.load_column_visibility_settings()

    assert loaded == ColumnVisibilitySettings()


def test_save_and_load_ub_past_cutoff_time_roundtrip(tmp_path, monkeypatch):
    target = tmp_path / "ui_preferences.json"
    store = UiPreferencesStore(JsonSettingsDocument(target))

    store.save_ub_past_cutoff_time(time(hour=16, minute=30))
    loaded = store.load_ub_past_cutoff_time()

    assert loaded == time(hour=16, minute=30)


def test_load_ub_past_cutoff_time_falls_back_for_invalid_payload(tmp_path, monkeypatch):
    target = tmp_path / "ui_preferences.json"
    target.write_text(json.dumps({"ub_past_cutoff_time": "invalid"}), encoding="utf-8")
    store = UiPreferencesStore(JsonSettingsDocument(target))

    loaded = store.load_ub_past_cutoff_time()

    assert loaded == time(hour=15, minute=0)


def test_next_unit_mode_defaults_to_startzeit(tmp_path, monkeypatch):
    target = tmp_path / "ui_preferences.json"
    store = UiPreferencesStore(JsonSettingsDocument(target))

    assert store.load_next_unit_mode() == ui_preferences_store.NEXT_UNIT_MODE_STARTZEIT


def test_save_and_load_next_unit_mode_roundtrip(tmp_path, monkeypatch):
    target = tmp_path / "ui_preferences.json"
    store = UiPreferencesStore(JsonSettingsDocument(target))

    store.save_next_unit_mode(ui_preferences_store.NEXT_UNIT_MODE_FEST)
    loaded = store.load_next_unit_mode()

    assert loaded == ui_preferences_store.NEXT_UNIT_MODE_FEST


def test_load_next_unit_mode_falls_back_for_invalid_payload(tmp_path, monkeypatch):
    target = tmp_path / "ui_preferences.json"
    target.write_text(json.dumps({"next_unit_mode": "unbekannt"}), encoding="utf-8")
    store = UiPreferencesStore(JsonSettingsDocument(target))

    loaded = store.load_next_unit_mode()

    assert loaded == ui_preferences_store.NEXT_UNIT_MODE_STARTZEIT


def test_save_and_load_next_unit_cutoff_time_roundtrip(tmp_path, monkeypatch):
    target = tmp_path / "ui_preferences.json"
    store = UiPreferencesStore(JsonSettingsDocument(target))

    store.save_next_unit_cutoff_time(time(hour=16, minute=30))
    loaded = store.load_next_unit_cutoff_time()

    assert loaded == time(hour=16, minute=30)


def test_load_next_unit_cutoff_time_falls_back_for_invalid_payload(tmp_path, monkeypatch):
    target = tmp_path / "ui_preferences.json"
    target.write_text(json.dumps({"next_unit_cutoff_time": "invalid"}), encoding="utf-8")
    store = UiPreferencesStore(JsonSettingsDocument(target))

    loaded = store.load_next_unit_cutoff_time()

    assert loaded == time(hour=15, minute=0)


def test_next_unit_mode_and_ub_past_cutoff_are_independent(tmp_path, monkeypatch):
    target = tmp_path / "ui_preferences.json"
    store = UiPreferencesStore(JsonSettingsDocument(target))

    store.save_ub_past_cutoff_time(time(hour=13, minute=0))
    store.save_next_unit_cutoff_time(time(hour=17, minute=0))

    assert store.load_ub_past_cutoff_time() == time(hour=13, minute=0)
    assert store.load_next_unit_cutoff_time() == time(hour=17, minute=0)


def test_save_and_load_lesson_builder_field_settings_roundtrip(tmp_path, monkeypatch):
    target = tmp_path / "ui_preferences.json"
    store = UiPreferencesStore(JsonSettingsDocument(target))

    expected = ui_preferences_store.LessonBuilderFieldSettings(
        show_kompetenzen=False,
        show_stundenziel=True,
    )
    store.save_lesson_builder_field_settings(expected)
    loaded = store.load_lesson_builder_field_settings()

    assert loaded == expected


def test_load_lesson_builder_field_settings_defaults_for_invalid_payload(tmp_path, monkeypatch):
    target = tmp_path / "ui_preferences.json"
    target.write_text(json.dumps({"lesson_builder_fields": "invalid"}), encoding="utf-8")
    store = UiPreferencesStore(JsonSettingsDocument(target))

    loaded = store.load_lesson_builder_field_settings()

    assert loaded == ui_preferences_store.LessonBuilderFieldSettings()


def test_save_and_load_course_overview_highlight_days_roundtrip(tmp_path, monkeypatch):
    target = tmp_path / "ui_preferences.json"
    store = UiPreferencesStore(JsonSettingsDocument(target))

    store.save_course_overview_highlight_days(8)
    loaded = store.load_course_overview_highlight_days()

    assert loaded == 8


def test_load_course_overview_highlight_days_fallback_for_invalid_payload(tmp_path, monkeypatch):
    target = tmp_path / "ui_preferences.json"
    target.write_text(json.dumps({"course_overview_highlight_days": "x"}), encoding="utf-8")
    store = UiPreferencesStore(JsonSettingsDocument(target))

    loaded = store.load_course_overview_highlight_days()

    assert loaded == 5
