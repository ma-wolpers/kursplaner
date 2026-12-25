"""``kursplaner.gui_module``: Kursplaner as a module of a bw-gui ``ModuleHost`` (Schulpilot Stufe 1.2).

Synthetic only: the program folder is ``tmp_path`` (its ``config/`` starts empty), and
``HOME``/``USERPROFILE``/``APPDATA`` point into ``tmp_path`` too, so no real paths,
courses or settings are read. The full window with real-looking plans is checked in the
visible GUI test from a code copy (memory rule); here: the embedded start without paths,
and the embedding rules on stand-ins (theme, text font).
"""

from __future__ import annotations

from types import SimpleNamespace

from bw_gui.dialogs import TEXT_FONT_FAMILY_KEY, TEXT_FONT_SIZE_KEY
from bw_gui.hosting import ModuleHost
from bw_gui.runtime._module_slot import SLOT_BUILT, SLOT_FAILED
from bw_gui.testing.tk_root import create_tk_root, default_root
from bw_gui.testing.window_state import changed_window_wide_state, window_wide_state

from kursplaner.adapters.gui.main_window import KursplanerApp
from kursplaner.adapters.gui.settings_spec import build_settings_spec
from kursplaner.adapters.gui.text_font_preferences import save_text_font_from_values
from kursplaner.core.config.ui_preferences_store import TextFontSettings
from kursplaner.core.usecases.path_settings_usecase import PathSettingsUseCase
from kursplaner.gui_module import PathSetupRequired, build_window
from tests.settings_test_support import memory_path_values, memory_preferences


def _isolate_home(tmp_path, monkeypatch):
    for name in ("HOME", "USERPROFILE", "APPDATA"):
        monkeypatch.setenv(name, str(tmp_path / "home"))


def test_without_paths_the_module_shows_what_to_do(tmp_path, monkeypatch):
    _isolate_home(tmp_path, monkeypatch)
    program_root = tmp_path / "arbeitsbereich" / "code" / "kursplaner"
    host = create_tk_root(lambda: ModuleHost(start_maximized=False))
    with default_root(host.tk_root):
        try:
            host.add_module("kursplaner", "Kursplaner", lambda: build_window(program_root))
            host.show("kursplaner")
            assert host.slots["kursplaner"].state == SLOT_FAILED  # message in its place, no dialog, no 2nd root
            assert host.tk_root.title() == "Schulpilot – Kursplaner"
        finally:
            host.tk_root.destroy()


def test_building_kursplaner_leaves_the_window_wide_state_alone(tmp_path, monkeypatch):
    """bw-gui contract invariant 11: building the module changes nothing the window owns.

    ttk theme, shared styles, Tk scaling, text font, close/error handlers and icon belong
    to the host (``bw_gui.testing.window_state``). The synthetic course environment comes
    from the visible GUI test's builder (``tools/gui_e2e/build_env.py``, one source for
    its ``paths.json``); its code copy is not imported, only its ``config/`` is read.
    """
    from tools.gui_e2e import build_env

    _isolate_home(tmp_path, monkeypatch)
    program_root = build_env.build(tmp_path / "env")
    host = create_tk_root(lambda: ModuleHost(start_maximized=False, theme_key="mono_night"))
    with default_root(host.tk_root):
        try:
            before = window_wide_state(host.tk_root)
            host.add_module("kursplaner", "Kursplaner", lambda: build_window(program_root))
            host.show("kursplaner")
            host.tk_root.update()
            assert host.slots["kursplaner"].state == SLOT_BUILT
            assert changed_window_wide_state(before, window_wide_state(host.tk_root)) == []
        finally:
            host.tk_root.destroy()


def test_the_path_message_says_to_start_kursplaner_alone(tmp_path, monkeypatch):
    _isolate_home(tmp_path, monkeypatch)
    program_root = tmp_path / "arbeitsbereich" / "code" / "kursplaner"
    try:
        build_window(program_root)
    except PathSetupRequired as error:
        assert "allein starten" in str(error) and "nicht konfiguriert" in str(error)
    else:
        raise AssertionError("PathSetupRequired expected")


def _theme_window(embedded: bool):
    saved: list[str] = []
    window = SimpleNamespace(
        is_embedded=embedded,
        theme_var=SimpleNamespace(get=lambda: "charcoal"),
        ui_preferences=SimpleNamespace(save_theme_key=saved.append),
        _apply_theme=lambda: None,
        _apply_grid_theme=lambda: None,
    )
    return window, saved


def test_embedded_a_theme_change_is_not_stored_as_kursplaners_own():
    window, saved = _theme_window(embedded=True)
    KursplanerApp._on_theme_changed(window)
    assert saved == []
    window, saved = _theme_window(embedded=False)
    KursplanerApp._on_theme_changed(window)
    assert saved == ["charcoal"]


def test_embedded_the_settings_have_no_text_font_section():
    usecase = PathSettingsUseCase(memory_path_values())
    assert "display" in [section.key for section in build_settings_spec(usecase).sections]
    assert "display" not in [section.key for section in build_settings_spec(usecase, show_text_font=False).sections]


def test_a_commit_without_font_fields_keeps_the_stored_font():
    preferences = memory_preferences()
    preferences.save_text_font_settings(TextFontSettings(family="Arial", size=12))
    assert save_text_font_from_values(preferences, {"export_open_after": True}) is None
    assert preferences.load_text_font_settings() == TextFontSettings(family="Arial", size=12)
    assert save_text_font_from_values(preferences, {TEXT_FONT_FAMILY_KEY: "segoe ui", TEXT_FONT_SIZE_KEY: 11})
