"""Export-Einstellungen in Kursplaner: gespeicherte Rohwerte <-> bw-gui-Einstellungsfelder.

bw-gui liefert die beiden Felder fertig (``bw_gui.dialogs.export_settings``,
bw-gui-Entscheidung 48): „PDFs nach dem Export automatisch öffnen“ (Standard an)
und „Gesperrte Zieldatei“ (Standard „Fehler melden“, Entscheidung 46). Der Kern
speichert nur Rohwerte (``ExportPreferences``, ``None`` = nicht gesetzt); hier wird
übersetzt und der Export-Schnappschuss getauscht (``apply_export_settings``), den
jeder Export einmal zu Beginn liest: beim Start und nach jedem Commit des
Einstellungsdialogs. Gleiches Muster wie die Textfeld-Schrift
(`text_font_preferences.py`).
"""

from __future__ import annotations

from collections.abc import Mapping

from bw_gui.dialogs.export_settings import (
    LOCKED_TARGET_POLICY_KEY,
    OPEN_AFTER_EXPORT_KEY,
    apply_export_settings,
    normalize_export_settings,
)

from kursplaner.core.config.ui_preferences_store import ExportPreferences, UiPreferencesStore

__all__ = [
    "apply_stored_export_settings",
    "save_export_from_values",
    "stored_export_values",
]


def _raw_values(preferences: ExportPreferences) -> dict[str, object]:
    """Gespeicherte Rohwerte unter den bw-gui-Schlüsseln (``None`` = bw-gui-Standard)."""
    return {OPEN_AFTER_EXPORT_KEY: preferences.open_after, LOCKED_TARGET_POLICY_KEY: preferences.locked_target_policy}


def stored_export_values(preferences: UiPreferencesStore) -> dict[str, object]:
    """Gespeicherte Export-Einstellungen, normalisiert als ``initial_values`` für den Dialog.

    Args:
        preferences: Die UI-Einstellungen der App (``GuiDependencies.ui_preferences``).
    """
    return normalize_export_settings(_raw_values(preferences.load_export_preferences()))


def save_export_from_values(preferences: UiPreferencesStore, values: Mapping[str, object]) -> ExportPreferences:
    """Speichert nur die Export-Werte aus *values* (``on_commit``-Payload) und wendet sie sofort an.

    Unbekannte oder fehlende Werte werden zum bw-gui-Standard und so gespeichert.
    Beim Abbrechen liefert bw-gui für diese (nicht live wirkenden) Felder die
    Anfangswerte; gespeichert wird dann der bisherige Stand.

    Args:
        preferences: Die UI-Einstellungen der App.
        values: Werte des Einstellungsdialogs; andere Schlüssel werden ignoriert.

    Returns:
        Die gespeicherten, normalisierten Einstellungen.
    """
    normalized = normalize_export_settings(
        {key: values.get(key) for key in (OPEN_AFTER_EXPORT_KEY, LOCKED_TARGET_POLICY_KEY)}
    )
    stored = ExportPreferences(
        open_after=bool(normalized[OPEN_AFTER_EXPORT_KEY]),
        locked_target_policy=str(normalized[LOCKED_TARGET_POLICY_KEY]),
    )
    preferences.save_export_preferences(stored)
    apply_export_settings(normalized)
    return stored


def apply_stored_export_settings(preferences: UiPreferencesStore) -> None:
    """Wendet beim Start die gespeicherten Export-Einstellungen an (``None`` = bw-gui-Standard).

    Args:
        preferences: Die UI-Einstellungen der App.
    """
    apply_export_settings(_raw_values(preferences.load_export_preferences()))
