"""Kursplaners Theme ändert keinen bw-gui-Stil, auch allein gestartet.

bw-gui besitzt seine Stile in jedem Programm (bw-gui ``THEME_CONTRACT.md``, „Style
ownership“). Kursplaner fügt nur die Knöpfe der Einheitstypen unter eigenen Namen
hinzu (``lesson_kind_tints.LESSON_KIND_BUTTONS``); bis 2026-12-25 überschrieb
``ui_theme`` außerdem fünf bw-gui-Knopfstile und ``TButton``.
"""

from __future__ import annotations

import pytest
from bw_gui.runtime import widgets
from bw_gui.testing.tk_root import create_tk_root
from bw_gui.testing.window_state import bw_gui_style_overrides
from bw_gui.theming import tinted_color

from kursplaner.adapters.gui.lesson_kind_tints import LESSON_KIND_BUTTONS, OWN_BUTTON_STYLES
from kursplaner.adapters.gui.ui_theme import configure_ttk_theme

THEMES = ("mono_day", "mono_night", "ledger", "blackforge")


@pytest.fixture
def root():
    instance = create_tk_root()
    instance.withdraw()
    yield instance
    instance.destroy()


@pytest.mark.parametrize("theme_key", THEMES)
def test_kursplaner_theme_changes_no_bw_gui_style(root, theme_key):
    assert bw_gui_style_overrides(root, configure_ttk_theme, theme_key) == []


@pytest.mark.parametrize("theme_key", THEMES)
def test_own_lesson_kind_buttons_follow_the_table(root, theme_key):
    configure_ttk_theme(root, theme_key)
    style = widgets.Style(root)
    for name, tint in OWN_BUTTON_STYLES.items():
        expected = tinted_color(tint.color_tint, degree=tint.degree, base_token=tint.base_token, theme_key=theme_key)
        assert str(style.lookup(name, "background")) == expected, name


def test_own_styles_are_hospitation_and_the_four_view_buttons():
    assert set(OWN_BUTTON_STYLES) == {
        "Action.Hospitation.TButton",
        *(b.view_style for b in LESSON_KIND_BUTTONS.values()),
    }


@pytest.mark.parametrize("theme_key", THEMES + ("porcelain", "slate_indigo", "sand_terracotta"))
def test_own_button_text_contrast(root, theme_key):
    """Text (and the icons, same colour) on Kursplaner's own buttons reads at >= 4.5:1 at rest."""
    from bw_gui.theming._color_math import contrast_ratio

    configure_ttk_theme(root, theme_key)
    style = widgets.Style(root)
    for name in OWN_BUTTON_STYLES:
        background, foreground = style.lookup(name, "background"), style.lookup(name, "foreground")
        assert contrast_ratio(background, foreground) >= 4.5, (theme_key, name, background, foreground)
