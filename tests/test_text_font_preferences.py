"""Textfeld-Schrift in Kursplaner: Speicher (Rohwerte), Einstellungsdialog, Grid, Live-Anwendung.

Auswahl, Standard und Grenzen kommen aus bw-gui; der Kern speichert nur Rohwerte.
"""

from __future__ import annotations

import json
from types import SimpleNamespace

from bw_gui.dialogs import TEXT_FONT_FAMILY_KEY, TEXT_FONT_SIZE_KEY, text_font_settings_fields
from bw_gui.theming import (
    DEFAULT_TEXT_FONT_FAMILY,
    DEFAULT_TEXT_FONT_SIZE,
    MAX_TEXT_FONT_SIZE,
    TEXT_FONT_ITALIC_NAME,
    TEXT_FONT_NAME,
)

from kursplaner.adapters.gui import path_settings_controller as controller_module
from kursplaner.adapters.gui.grid_renderer import GridRenderer
from kursplaner.adapters.gui.settings_spec import build_settings_spec
from kursplaner.adapters.gui.text_font_preferences import save_text_font_from_values, stored_text_font_values
from kursplaner.core.config.ui_preferences_store import TextFontSettings, UiPreferencesStore
from kursplaner.core.usecases.path_settings_usecase import PathSettingsUseCase
from kursplaner.infrastructure.config.json_settings_document import JsonSettingsDocument
from tests.settings_test_support import memory_path_values, memory_preferences


def _tmp_store(tmp_path, payload=None):
    target = tmp_path / "ui_preferences.json"
    if payload is not None:
        target.write_text(json.dumps(payload), encoding="utf-8")
    return UiPreferencesStore(JsonSettingsDocument(target)), target


def test_store_keeps_raw_values_and_other_keys(tmp_path):
    store, target = _tmp_store(tmp_path, {"theme": "forest"})
    store.save_text_font_settings(TextFontSettings(family="Arial", size=12))
    assert store.load_text_font_settings() == TextFontSettings(family="Arial", size=12)
    assert json.loads(target.read_text(encoding="utf-8"))["theme"] == "forest"


def test_store_without_or_with_broken_entry_gives_none(tmp_path):
    store, _target = _tmp_store(tmp_path)
    assert store.load_text_font_settings() == TextFontSettings()
    store, _target = _tmp_store(tmp_path, {"text_font": {"family": 3, "size": True}})
    assert store.load_text_font_settings() == TextFontSettings()


def test_dialog_values_are_normalized_by_bw_gui(tmp_path):
    store, _target = _tmp_store(tmp_path, {"text_font": {"family": "Wingdings", "size": 99}})
    assert stored_text_font_values(store) == {
        TEXT_FONT_FAMILY_KEY: DEFAULT_TEXT_FONT_FAMILY,
        TEXT_FONT_SIZE_KEY: MAX_TEXT_FONT_SIZE,
    }


def test_commit_saves_only_the_font(tmp_path):
    store, target = _tmp_store(tmp_path)
    saved = save_text_font_from_values(store, {TEXT_FONT_FAMILY_KEY: "segoe ui", TEXT_FONT_SIZE_KEY: 11, "other": "x"})
    assert saved == TextFontSettings(family="Segoe UI", size=11)
    assert json.loads(target.read_text(encoding="utf-8")) == {"text_font": {"family": "Segoe UI", "size": 11}}


def test_settings_spec_has_display_section_with_bw_gui_fields():
    sections = {section.key: section for section in build_settings_spec(PathSettingsUseCase(memory_path_values())).sections}
    assert sections["display"].label == "Anzeige"
    assert sections["display"].fields == text_font_settings_fields()


def test_grid_cells_use_the_shared_named_fonts():
    renderer = GridRenderer.__new__(GridRenderer)
    assert renderer._cell_font(SimpleNamespace(italic=False)) == TEXT_FONT_NAME
    assert renderer._cell_font(SimpleNamespace(italic=True)) == TEXT_FONT_ITALIC_NAME


def test_live_apply_rebuilds_the_grid_only_on_change():
    applied = iter([("Arial", 12), ("Arial", 12), ("Arial", 14)])
    rebuilds: list[int] = []
    deps = SimpleNamespace(
        path_settings_usecase=PathSettingsUseCase(memory_path_values()),
        ui_preferences=memory_preferences(),
        school_wide_cancellations=None,
    )
    app = SimpleNamespace(
        _rebuild_grid=lambda: rebuilds.append(1),
        gui_dependencies=deps,
        apply_text_font_settings=lambda _values: next(applied),  # BwBaseWindow's (embedded: no change)
    )
    controller = controller_module.MainWindowPathSettingsController(app)
    values = {TEXT_FONT_FAMILY_KEY: "Arial", TEXT_FONT_SIZE_KEY: DEFAULT_TEXT_FONT_SIZE}
    for _ in range(3):
        controller.on_text_font_live(values)
    assert len(rebuilds) == 2  # erste Anwendung und Größenwechsel, nicht die Wiederholung
