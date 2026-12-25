"""Kursplaner-specific theme configuration.

Wraps ``bw_gui.theming``: the two Kursplaner-only themes (Ledger, Blackforge) are
registered into bw-gui's theme registry at import time, ``normalize_theme_key``
validates against that registry, and ``configure_ttk_theme`` is bw-gui's theme
switch plus Kursplaner's lesson-kind buttons.

Every other style (``TButton``, ``Action.Primary`` …, surfaces, labels) is bw-gui's,
standalone too (bw-gui ``THEME_CONTRACT.md``, "Style ownership"; guarded by
``tests/test_gui_module.py``). The lesson-kind colours and their button table live in
``lesson_kind_tints`` (one source for grid, ladder, buttons and icons).

External callers import ``configure_ttk_theme``, ``apply_window_theme``,
``DEFAULT_THEME`` and ``normalize_theme_key`` from this module. ``apply_window_theme``
is bw-gui's own public function, re-exported unchanged: it only sets a window's ``bg``
and is meant for raw Tk roots outside ``BwBaseWindow`` (popups, secondary top-levels).
Windows chrome (dark/light title bar) is a ``BwBaseWindow`` concern of bw-gui.
"""

from __future__ import annotations

from bw_gui.runtime import ui
from bw_gui.theming import (
    apply_window_theme as apply_window_theme,
)
from bw_gui.theming import (
    configure_ttk_theme as _configure_base,
)
from bw_gui.theming import (
    normalize_theme_key as _normalize,
)
from bw_gui.theming import register_theme

from kursplaner.adapters.gui.lesson_kind_tints import configure_lesson_kind_buttons

DEFAULT_THEME = "mono_day"

# ── Kursplaner-only themes: registered into bw_gui at import time ──────────

_LEDGER: dict[str, str] = {
    "label": "Ledger",
    "bg_main": "#F3F3F2",
    "bg_panel": "#EBECEB",
    "bg_surface": "#FFFFFF",
    "panel_strong": "#DFE1DF",
    "secondary": "#5A625A",
    "secondary_soft": "#E3E6E3",
    "fg_primary": "#171A17",
    "fg_muted": "#5A625C",
    "accent": "#1D4ED8",
    "accent_hover": "#1A43BD",
    "accent_soft": "#D8E2FA",
    "selection_bg": "#1E40AF",
    "selection_fg": "#FFFFFF",
    "info": "#0F766E",
    "info_soft": "#D4E8E5",
    "success": "#3F8F3F",
    "success_hover": "#377D37",
    "success_soft": "#DCE9DC",
    "warning": "#CA8A04",
    "warning_hover": "#B07403",
    "warning_soft": "#F3E9D2",
    "danger": "#B91C1C",
    "danger_hover": "#A51919",
    "danger_soft": "#F1DADA",
    "fg_on_accent": "#FFFFFF",
    "fg_on_success": "#FFFFFF",
    "fg_on_warning": "#1F1807",
    "fg_on_danger": "#FFFFFF",
    "fg_on_secondary": "#FFFFFF",
    "focus_ring": "#1D4ED8",
    "border": "#C0C5BF",
}

_BLACKFORGE: dict[str, str] = {
    "label": "Blackforge",
    "bg_main": "#0B0C0E",
    "bg_panel": "#121418",
    "bg_surface": "#1A1E24",
    "panel_strong": "#242A33",
    "secondary": "#7B828F",
    "secondary_soft": "#1F252E",
    "fg_primary": "#F0F3F8",
    "fg_muted": "#B8BFCC",
    "accent": "#06B6D4",
    "accent_hover": "#099FB8",
    "accent_soft": "#1E3740",
    "selection_bg": "#0891B2",
    "selection_fg": "#F2FCFF",
    "info": "#38BDF8",
    "info_soft": "#233947",
    "success": "#22C55E",
    "success_hover": "#1EAF53",
    "success_soft": "#22392F",
    "warning": "#EAB308",
    "warning_hover": "#CF9D07",
    "warning_soft": "#473B1F",
    "danger": "#F43F5E",
    "danger_hover": "#DA3954",
    "danger_soft": "#4B2830",
    "fg_on_accent": "#062127",
    "fg_on_success": "#0D2616",
    "fg_on_warning": "#2A1E05",
    "fg_on_danger": "#2D0B13",
    "fg_on_secondary": "#FFFFFF",
    "focus_ring": "#22D3EE",
    "border": "#353D49",
}

register_theme("ledger", _LEDGER, append_order=True)
register_theme("blackforge", _BLACKFORGE, append_order=True)


# ── Public API ──────────────────────────────────────────────────────────────


def normalize_theme_key(theme_key: str | None = None) -> str:
    """Return *theme_key* if known, otherwise ``DEFAULT_THEME``.

    Delegates to bw_gui so the full 13-theme registry (plus Ledger and
    Blackforge registered above) is used for validation.

    Args:
        theme_key: Raw key string to validate; ``None`` returns ``DEFAULT_THEME``.

    Returns:
        Validated theme key string.
    """
    return _normalize(theme_key)


def configure_ttk_theme(root: ui.Misc, theme_key: str | None = None) -> None:
    """Switch the theme in bw-gui and register Kursplaner's lesson-kind buttons.

    Calls ``bw_gui.theming.configure_ttk_theme()`` first (it sets bw-gui's current theme
    and every bw-gui style), then ``configure_lesson_kind_buttons`` (the strong toolbar
    buttons and the soft view buttons of Unterricht, LZK, Ausfall and Hospitation,
    ``lesson_kind_tints.LESSON_KIND_BUTTONS``). Kursplaner sets no other style.

    Args:
        root:      Tk root or top-level widget to configure styles on.
        theme_key: Theme to activate; ``None`` uses the globally tracked current theme.
    """
    _configure_base(root, theme_key)
    configure_lesson_kind_buttons(root)
