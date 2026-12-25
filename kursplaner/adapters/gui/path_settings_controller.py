from __future__ import annotations

import pathlib
from datetime import time

from bw_gui.files import query as file_query

from kursplaner.adapters.gui.dialog_services import filedialog
from kursplaner.adapters.gui.export_preferences import (
    apply_stored_export_settings,
    save_export_from_values,
    stored_export_values,
)
from kursplaner.adapters.gui.settings_window import open_settings_dialog
from kursplaner.adapters.gui.text_font_preferences import (
    apply_stored_text_font,
    save_text_font_from_values,
    stored_text_font_values,
)
from kursplaner.core.config.ui_preferences_store import LessonBuilderFieldSettings


class MainWindowPathSettingsController:
    """Kapselt Pfad-/Settings-Interaktionen der Hauptansicht."""

    def __init__(self, app):
        """Initialisiert den Controller mit App-Referenz, Pfad-Use-Case und Einstellungen aus der Verdrahtung."""
        self.app = app
        deps = app.gui_dependencies
        self.path_settings_usecase = deps.path_settings_usecase
        self.preferences = deps.ui_preferences
        self.school_wide_cancellations = deps.school_wide_cancellations
        # Zuletzt angewendete (Familie, Größe): das Grid wird nur bei echter Änderung neu gebaut.
        self._applied_text_font: tuple[str, int] | None = None

    def apply_stored_text_font(self) -> None:
        """Wendet beim Start die gespeicherte Textfeld-Schrift an (vor dem Bau von Grid und Feldern)."""
        self._applied_text_font = apply_stored_text_font(self.preferences, self.app)

    def apply_stored_export_settings(self) -> None:
        """Wendet beim Start die gespeicherten Export-Einstellungen an (Schnappschuss für jeden Export)."""
        apply_stored_export_settings(self.preferences)

    def shared_settings_values(self) -> dict[str, object]:
        """Frisch gespeicherte Werte der bw-gui-eigenen Felder (Schrift, Export) für den Einstellungsdialog."""
        return {**stored_text_font_values(self.preferences), **stored_export_values(self.preferences)}

    def on_text_font_live(self, values: dict[str, object]) -> None:
        """Wendet die Schrift aus dem Einstellungsdialog sofort an (bw-gui ``on_live_apply``).

        Textfelder folgen dem Named Font von selbst; das Grid wird neu aufgebaut,
        weil Zellbreite (in Zeichen) und Zeilenhöhen von der Schrift abhängen.
        bw-gui ruft das auch nach Übernehmen/Speichern auf; ohne Änderung bleibt
        das Grid stehen.
        """
        applied = self.app.apply_text_font_settings(values)  # embedded: unchanged, so no rebuild
        if applied != self._applied_text_font:
            self._applied_text_font = applied
            self.app._rebuild_grid()

    def on_shared_settings_commit(self, values: dict[str, object]) -> None:
        """Speichert Schrift und Export-Einstellungen (bw-gui ``on_commit``).

        bw-gui ruft das bei Übernehmen und Speichern und bei Abbrechen nach einer
        Live-Änderung auf; die Export-Felder wirken nicht live und kommen beim
        Abbrechen mit ihren Anfangswerten (``TOGGLE_CONTRACT.md``). Die neuen
        Export-Einstellungen gelten ab dem nächsten Export.
        """
        save_text_font_from_values(self.preferences, values)
        save_export_from_values(self.preferences, values)

    def pick_base_dir(self):
        """Öffnet einen Ordnerdialog und übernimmt den neuen Unterrichtspfad."""
        current_dir = file_query.real_path(pathlib.Path(self.app.base_dir_var.get().strip() or ".").expanduser())
        selected = filedialog.askdirectory(
            parent=self.app,
            initialdir=self.path_settings_usecase.suggest_initial_dir(current_dir),
        )
        if selected:
            updated_values, changed = self.path_settings_usecase.apply_selected_path(
                self.app.path_values,
                self.path_settings_usecase.UNTERRICHT_KEY,
                selected,
            )
            if changed:
                self.apply_saved_paths(self.path_settings_usecase.save_values(updated_values))
            self.app.refresh_overview()

    def apply_saved_paths(self, values: dict[str, str]):
        """Synchronisiert persistierte Pfade in Variablen und UI-Strings."""
        self.app.path_values = values
        self.app.base_dir_var.set(str(self.path_settings_usecase.resolve_unterricht_dir(values)))

    def archive_dir(self) -> pathlib.Path:
        """Berechnet den Standard-Archivordner unterhalb des Unterrichtspfads."""
        return self.path_settings_usecase.resolve_unterricht_dir(self.app.path_values) / "Archiv"

    def auto_archive_enabled(self) -> bool:
        """Signalisiert, ob automatisches Archivieren unterstützt/aktiv ist."""
        return False

    def open_settings_window(self):
        """Öffnet das Fenster zur Pflege aller verwalteten Pfade."""
        open_settings_dialog(
            self.app,
            path_values=self.app.path_values,
            on_saved=lambda values: self.on_paths_saved(values),
            ub_past_cutoff_time=self.preferences.load_ub_past_cutoff_time(),
            on_ub_past_cutoff_saved=self.on_ub_past_cutoff_saved,
            lesson_builder_field_settings=self.preferences.load_lesson_builder_field_settings(),
            on_lesson_builder_fields_saved=self.on_lesson_builder_fields_saved,
            course_overview_highlight_days=self.preferences.load_course_overview_highlight_days(),
            on_course_overview_highlight_days_saved=self.on_course_overview_highlight_days_saved,
            school_wide_cancellations_path=self.school_wide_cancellations.location_override(),
            on_school_wide_cancellations_path_saved=self.school_wide_cancellations.change_location,
            next_unit_mode=self.preferences.load_next_unit_mode(),
            on_next_unit_mode_saved=self.on_next_unit_mode_saved,
            next_unit_cutoff_time=self.preferences.load_next_unit_cutoff_time(),
            on_next_unit_cutoff_time_saved=self.on_next_unit_cutoff_time_saved,
            course_kc_defaults=self.preferences.load_course_kc_defaults(),
            on_course_kc_defaults_saved=self.preferences.save_course_kc_defaults,
            shared_values=self.shared_settings_values,
            on_text_font_live=self.on_text_font_live,
            on_shared_commit=self.on_shared_settings_commit,
            theme_key=self.app.theme_var.get(),
            path_settings_usecase=self.path_settings_usecase,
            show_text_font=not self.app.is_embedded,  # embedded the font belongs to the window
        )

    def on_ub_past_cutoff_saved(self, cutoff: time) -> None:
        """Persistiert die konfigurierbare Uhrzeit für UB-Vergangenheitszählung."""
        self.preferences.save_ub_past_cutoff_time(cutoff)

    def on_lesson_builder_fields_saved(self, settings: LessonBuilderFieldSettings) -> None:
        """Persistiert Sichtbarkeit optionaler Felder im Lesson-Builder."""
        self.preferences.save_lesson_builder_field_settings(settings)

    def on_course_overview_highlight_days_saved(self, days: int) -> None:
        """Persistiert und aktiviert das Hervorhebungsfenster der Kursübersicht."""
        normalized = max(0, min(60, int(days)))
        self.preferences.save_course_overview_highlight_days(normalized)
        self.app.course_overview_highlight_days = normalized
        self.app.refresh_overview()

    def on_next_unit_mode_saved(self, mode: str) -> None:
        """Persistiert den Modus für 'nächste Einheit' und aktualisiert die Ansicht live."""
        self.preferences.save_next_unit_mode(mode)
        self.app.refresh_overview()
        self.app._refresh_grid_content()

    def on_next_unit_cutoff_time_saved(self, cutoff: time) -> None:
        """Persistiert den globalen Cutoff für 'nächste Einheit' und aktualisiert die Ansicht live."""
        self.preferences.save_next_unit_cutoff_time(cutoff)
        self.app.refresh_overview()
        self.app._refresh_grid_content()

    def on_paths_saved(self, values: dict[str, str]):
        """Übernimmt gespeicherte Pfade und lädt die Übersicht neu."""
        self.apply_saved_paths(values)
        self.app.refresh_overview()
