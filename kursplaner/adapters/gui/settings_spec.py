"""Aufbau des Kursplaner-Einstellungsdialogs: Feldschlüssel und Sektionen.

Ausgelagert aus ``settings_window.py`` (Zeilenlimit): hier steht, WELCHE Felder der
Dialog zeigt, ``settings_window.py`` öffnet ihn und übernimmt die Ergebnisse.
Die Sektionen „Anzeige“ (Textfeld-Schrift) und „Export“ kommen fertig aus bw-gui.
"""

from __future__ import annotations

from bw_gui.dialogs import (
    SettingsDialogSpec,
    SettingsFieldSpec,
    SettingsSectionSpec,
    text_font_settings_fields,
)
from bw_gui.dialogs.export_settings import (
    export_settings_fields,
)

from kursplaner.core.config.ui_preferences_store import NEXT_UNIT_MODE_FEST, NEXT_UNIT_MODE_STARTZEIT
from kursplaner.core.domain.course_kc_context import BUNDESLAND_KEY, SCHULFORM_KEY
from kursplaner.core.usecases.path_settings_usecase import PathSettingsUseCase

UB_CUTOFF_HOUR_KEY = "ub_past_cutoff_hour"
UB_CUTOFF_MINUTE_KEY = "ub_past_cutoff_minute"
COURSE_OVERVIEW_HIGHLIGHT_DAYS_KEY = "course_overview_highlight_days"
SHOW_KOMPETENZEN_KEY = "lesson_builder_show_kompetenzen"
SHOW_STUNDENZIEL_KEY = "lesson_builder_show_stundenziel"
SCHOOL_WIDE_CANCELLATIONS_PATH_KEY = "school_wide_cancellations_path"
NEXT_UNIT_MODE_KEY = "next_unit_mode"
NEXT_UNIT_CUTOFF_HOUR_KEY = "next_unit_cutoff_hour"
NEXT_UNIT_CUTOFF_MINUTE_KEY = "next_unit_cutoff_minute"


def build_settings_spec(path_settings_usecase: PathSettingsUseCase, *, show_text_font: bool = True) -> SettingsDialogSpec:
    """Create the shared tabbed settings spec for Kursplaner settings.

    Args:
        path_settings_usecase: Source of the managed path fields.
        show_text_font: Include the section „Anzeige“ (text field font). ``False`` inside
            Schulpilot's window, where the font belongs to the whole window (bw-gui
            ``MODULE_HOST_CONTRACT.md``, invariant 5).
    """

    path_fields = tuple(
        SettingsFieldSpec(
            key=field.key,
            label=field.label,
            field_type="string",
            hint=field.help_text,
        )
        for field in path_settings_usecase.path_field_definitions()
    )

    return SettingsDialogSpec(
        sections=(
            SettingsSectionSpec(
                key="paths",
                label="Pfad-Einstellungen",
                fields=path_fields,
            ),
            SettingsSectionSpec(
                key="ub_past_cutoff",
                label="UB-Vergangenheitsregel",
                fields=(
                    SettingsFieldSpec(
                        key=UB_CUTOFF_HOUR_KEY,
                        label="UB-Cutoff Stunde",
                        field_type="int",
                        default=15,
                        min_value=0,
                        max_value=23,
                        hint="UBs am aktuellen Datum gelten ab dieser Uhrzeit als Vergangenheit.",
                    ),
                    SettingsFieldSpec(
                        key=UB_CUTOFF_MINUTE_KEY,
                        label="UB-Cutoff Minute",
                        field_type="int",
                        default=0,
                        min_value=0,
                        max_value=59,
                        hint="24h-Format.",
                    ),
                ),
            ),
            SettingsSectionSpec(
                key="lesson_builder_fields",
                label="Einheit planen: optionale Felder",
                fields=(
                    SettingsFieldSpec(
                        key=SHOW_KOMPETENZEN_KEY,
                        label="Kompetenzen anzeigen",
                        field_type="bool",
                        default=True,
                    ),
                    SettingsFieldSpec(
                        key=SHOW_STUNDENZIEL_KEY,
                        label="Stundenziel anzeigen",
                        field_type="bool",
                        default=True,
                    ),
                ),
            ),
            SettingsSectionSpec(
                key="next_unit",
                label="Nächste Einheit",
                fields=(
                    SettingsFieldSpec(
                        key=NEXT_UNIT_MODE_KEY,
                        label="Nächste Einheit bestimmen anhand",
                        field_type="enum",
                        enum_values=(NEXT_UNIT_MODE_STARTZEIT, NEXT_UNIT_MODE_FEST),
                        default=NEXT_UNIT_MODE_STARTZEIT,
                        hint=(
                            f"'{NEXT_UNIT_MODE_STARTZEIT}' = tatsächliche Startzeit der jeweiligen Einheit "
                            f"(Standard); '{NEXT_UNIT_MODE_FEST}' = einzelner globaler Cutoff-Zeitpunkt."
                        ),
                    ),
                    SettingsFieldSpec(
                        key=NEXT_UNIT_CUTOFF_HOUR_KEY,
                        label="Cutoff Stunde",
                        field_type="int",
                        default=15,
                        min_value=0,
                        max_value=23,
                        visible_when=(NEXT_UNIT_MODE_KEY, NEXT_UNIT_MODE_FEST),
                    ),
                    SettingsFieldSpec(
                        key=NEXT_UNIT_CUTOFF_MINUTE_KEY,
                        label="Cutoff Minute",
                        field_type="int",
                        default=0,
                        min_value=0,
                        max_value=59,
                        hint="24h-Format.",
                        visible_when=(NEXT_UNIT_MODE_KEY, NEXT_UNIT_MODE_FEST),
                    ),
                ),
            ),
            SettingsSectionSpec(
                key="course_overview",
                label="Kursübersicht",
                fields=(
                    SettingsFieldSpec(
                        key=COURSE_OVERVIEW_HIGHLIGHT_DAYS_KEY,
                        label="Fett-Hervorhebung nächste Einheit (Tage)",
                        field_type="int",
                        default=5,
                        min_value=0,
                        max_value=60,
                        hint="Einträge im Zeitraum 0..N Tage werden fett dargestellt.",
                    ),
                ),
            ),
            SettingsSectionSpec(
                key="new_courses",
                label="Neue Kurse",
                fields=(
                    SettingsFieldSpec(
                        key=BUNDESLAND_KEY,
                        label="Standard-Bundesland",
                        field_type="string",
                        hint="Vorbelegung im Dialog „Neuer Kurs“, z. B. Niedersachsen.",
                    ),
                    SettingsFieldSpec(
                        key=SCHULFORM_KEY,
                        label="Standard-Schulform",
                        field_type="string",
                        hint=(
                            "Vorbelegung im Dialog „Neuer Kurs“, z. B. IGS. Bundesland und Schulform "
                            "bestimmen, welche Kerncurriculum-Einträge des Kompetenznetzes für den Kurs gelten."
                        ),
                    ),
                ),
            ),
            SettingsSectionSpec(
                key="school_wide_cancellations",
                label="Schulweite Ausfälle",
                fields=(
                    SettingsFieldSpec(
                        key=SCHOOL_WIDE_CANCELLATIONS_PATH_KEY,
                        label="Speicherort (Pfad zur JSON-Datei)",
                        field_type="string",
                        hint=(
                            "Leer = Standardablage außerhalb des Projekt-Repos unter ~/.kursplaner/.\n"
                            "Sonst ein frei wählbarer absoluter Pfad, z. B. in einem synchronisierten Ordner. "
                            "Bestehende Einträge werden beim Wechsel automatisch mitgenommen."
                        ),
                    ),
                ),
            ),
            # Felder aus bw-gui (eine Quelle für alle Programme); gilt auch für die Grid-Zellen.
            *((SettingsSectionSpec(key="display", label="Anzeige", fields=text_font_settings_fields()),)
              if show_text_font else ()),
            # Felder aus bw-gui (Entscheidung 48): PDFs nach dem Export öffnen, gesperrte Zieldatei.
            SettingsSectionSpec(key="export", label="Export", fields=export_settings_fields()),
        )
    )
