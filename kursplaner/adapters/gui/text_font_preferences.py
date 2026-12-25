"""Textfeld-Schrift in Kursplaner: gespeicherte Rohwerte <-> bw-gui-Einstellungsfelder.

Auswahl, Standard, Grenzen, Schlüssel und Feld-Specs kommen aus bw-gui
(``bw_gui.dialogs.text_font_settings``). Der Kern speichert nur Rohwerte
(``TextFontSettings``, ``None`` = nicht gesetzt); hier wird zwischen beiden
übersetzt und angewendet. Die Schrift gilt für alle Textfelder ohne eigene Schrift
und für die Grid-Zellen (``TEXT_FONT_NAME``/``TEXT_FONT_ITALIC_NAME`` im
``GridRenderer``).

Angewendet wird über ``BwBaseWindow.apply_text_font_settings``: Im Schulpilot-Fenster
gehört die Schrift dem ganzen Fenster (bw-gui ``MODULE_HOST_CONTRACT.md``,
Invariante 5), dort wendet der Kursplaner nichts an, und der Dialog zeigt keine
Schriftfelder (die gespeicherte Wahl bleibt).
"""

from __future__ import annotations

from collections.abc import Mapping

from bw_gui.dialogs import (
    TEXT_FONT_FAMILY_KEY,
    TEXT_FONT_SIZE_KEY,
    normalize_text_font_settings,
)

from kursplaner.core.config.ui_preferences_store import TextFontSettings, UiPreferencesStore

__all__ = [
    "apply_stored_text_font",
    "save_text_font_from_values",
    "stored_text_font_values",
]


def _raw_values(settings: TextFontSettings) -> dict[str, object]:
    """Gespeicherte Rohwerte unter den bw-gui-Schlüsseln."""
    return {TEXT_FONT_FAMILY_KEY: settings.family, TEXT_FONT_SIZE_KEY: settings.size}


def stored_text_font_values(preferences: UiPreferencesStore) -> dict[str, object]:
    """Gespeicherte Schrift, normalisiert als ``initial_values`` für den Einstellungsdialog.

    Liest bei jedem Aufruf frisch aus dem Speicher, damit ein wieder geöffneter
    Dialog (Pfad- oder Ausfall-Fehler) die zuvor per ``on_commit`` gespeicherte
    Wahl zeigt.

    Args:
        preferences: Die UI-Einstellungen der App (``GuiDependencies.ui_preferences``).
    """
    return normalize_text_font_settings(_raw_values(preferences.load_text_font_settings()))


def save_text_font_from_values(
    preferences: UiPreferencesStore, values: Mapping[str, object]
) -> TextFontSettings | None:
    """Speichert nur die Schriftwerte aus *values* (z. B. dem ``on_commit``-Payload).

    Args:
        preferences: Die UI-Einstellungen der App.
        values: Werte des Einstellungsdialogs; andere Schlüssel werden ignoriert.

    Returns:
        Die gespeicherten, normalisierten Einstellungen, oder ``None``, wenn *values*
        keine Schriftfelder enthält (Dialog ohne Sektion „Anzeige“ im Schulpilot): Dann
        bleibt die gespeicherte Wahl, statt auf den Standard zu fallen.
    """
    if TEXT_FONT_FAMILY_KEY not in values and TEXT_FONT_SIZE_KEY not in values:
        return None
    normalized = normalize_text_font_settings(values)
    settings = TextFontSettings(
        family=str(normalized[TEXT_FONT_FAMILY_KEY]),
        size=int(normalized[TEXT_FONT_SIZE_KEY]),
    )
    preferences.save_text_font_settings(settings)
    return settings


def apply_stored_text_font(preferences: UiPreferencesStore, window) -> tuple[str, int]:
    """Wendet die gespeicherte Schrift an (Start), bevor Textfelder und Grid entstehen.

    Args:
        preferences: Die UI-Einstellungen der App.
        window: Das Hauptfenster (``BwBaseWindow``); eingebettet wendet es nichts an.

    Returns:
        Danach geltende ``(Familie, Größe)``.
    """
    return window.apply_text_font_settings(_raw_values(preferences.load_text_font_settings()))
