"""Typisierte UI-Einstellungen des Kursplaners (``ui_preferences.json``).

Schlüssel, Defaults und das defensive Parsen leben hier im Kern; gelesen und
geschrieben wird über den Port :class:`~kursplaner.core.ports.settings_document.SettingsDocument`
(Implementierung in ``infrastructure/config``). Die Composition-Root baut genau einen
:class:`UiPreferencesStore` und reicht ihn über ``GuiDependencies.ui_preferences`` weiter.
"""

from dataclasses import dataclass
from datetime import time

from kursplaner.core.domain.course_kc_context import CourseKcContext, course_kc_context, kc_context_fields
from kursplaner.core.ports.settings_document import SettingsDocument
from kursplaner.core.usecases.column_visibility_projection_usecase import ColumnVisibilitySettings
from kursplaner.core.usecases.row_display_mode_usecase import RowFilterSettings

_THEME_KEY = "theme"
_COLUMN_VISIBILITY_KEY = "column_visibility"
_UB_PAST_CUTOFF_KEY = "ub_past_cutoff_time"
_NEXT_UNIT_MODE_KEY = "next_unit_mode"
_NEXT_UNIT_CUTOFF_TIME_KEY = "next_unit_cutoff_time"
NEXT_UNIT_MODE_STARTZEIT = "startzeit"
NEXT_UNIT_MODE_FEST = "fest"
_LESSON_BUILDER_FIELDS_KEY = "lesson_builder_fields"
_COURSE_OVERVIEW_HIGHLIGHT_DAYS_KEY = "course_overview_highlight_days"
_ROW_FILTER_KEY = "row_filter"
_SCHOOL_WIDE_CANCELLATIONS_PATH_KEY = "school_wide_cancellations_path"
_COURSE_KC_DEFAULTS_KEY = "course_kc_defaults"
_UNIT_PREVIEW_KEY = "unit_preview"
_TEXT_FONT_KEY = "text_font"
_EXPORT_KEY = "export"
_COLUMN_VISIBILITY_FIELDS = (
    "hide_unterricht",
    "hide_lzk",
    "hide_ausfall",
    "hide_hospitation",
    "hide_leer",
    "hint_unterricht",
    "hint_lzk",
    "hint_ausfall",
    "hint_hospitation",
    "hint_leer",
)


@dataclass(frozen=True)
class TextFontSettings:
    """Gewählte Schrift aller Textfelder (auch der Grid-Zellen) als Rohwerte.

    ``None`` heißt „nicht gesetzt“. Auswahl, Standard und Grenzen kennt nur
    bw-gui (``bw_gui.dialogs.text_font_settings``); der Kern speichert deshalb
    keine eigenen Standardwerte und prüft nur den Typ. Normalisiert wird in der
    GUI-Schicht.
    """

    family: str | None = None
    size: int | None = None


@dataclass(frozen=True)
class ExportPreferences:
    """Export-Einstellungen („PDFs nach dem Export automatisch öffnen“, „Gesperrte Zieldatei“) als Rohwerte.

    ``None`` heißt „nicht gesetzt“. Werte, Standard und Bedeutung kennt nur bw-gui
    (``bw_gui.dialogs.export_settings``, Entscheidungen 46/48); der Kern prüft nur
    den Typ, normalisiert und angewendet wird in der GUI-Schicht.
    """

    open_after: bool | None = None
    locked_target_policy: str | None = None


@dataclass(frozen=True)
class UnitPreviewSettings:
    """Gemerkte Breite (Pixel) und Schriftgröße (Punkt) der Einheitsvorschau.

    Begrenzt wird erst im Widget (Panel-Breite relativ zum Fenster, Zoombereich);
    hier gilt nur: positive Ganzzahl, sonst Standardwert.
    """

    width: int = 460
    zoom: int = 10


@dataclass(frozen=True)
class LessonBuilderFieldSettings:
    """Konfiguriert sichtbare optionale Felder im Lesson-Builder-Dialog."""

    show_kompetenzen: bool = True
    show_stundenziel: bool = True


def _positive_int(raw: object, default: int) -> int:
    """``raw`` als positive Ganzzahl (kein ``bool``), sonst ``default``."""
    if isinstance(raw, int) and not isinstance(raw, bool) and raw > 0:
        return raw
    return default


def _parse_clock_time(raw: object, fallback: time) -> time:
    """``"HH:MM"`` als Uhrzeit; alles andere (Typ, Format, Bereich) ergibt ``fallback``."""
    if not isinstance(raw, str):
        return fallback
    parts = raw.strip().split(":", 1)
    if len(parts) != 2 or not (parts[0].isdigit() and parts[1].isdigit()):
        return fallback
    hour, minute = int(parts[0]), int(parts[1])
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        return fallback
    return time(hour=hour, minute=minute)


def _format_clock_time(value: time) -> str:
    """Uhrzeit als ``"HH:MM"`` (Gegenstück zu :func:`_parse_clock_time`)."""
    return f"{int(value.hour):02d}:{int(value.minute):02d}"


def _clamp_highlight_days(value: int) -> int:
    """Hervorhebungsfenster der Kursübersicht auf 0-60 Tage begrenzt."""
    return max(0, min(60, int(value)))


class UiPreferencesStore:
    """Liest und schreibt alle UI-Einstellungen über ein :class:`SettingsDocument`.

    Jede ``save_*``-Methode liest das Dokument frisch, ändert nur ihren Schlüssel und
    ersetzt es dann als Ganzes; andere Einstellungen bleiben dadurch erhalten.
    Fehler beim Schreiben kommen unverändert vom Dokument (``FileServiceError``).
    """

    def __init__(self, document: SettingsDocument) -> None:
        """Bindet den Store an sein Dokument (``ui_preferences.json``)."""
        self._document = document

    def _update(self, key: str, value: object) -> None:
        """Setzt *key* im frisch gelesenen Dokument und speichert es."""
        payload = self._document.load()
        payload[key] = value
        self._document.save(payload)

    def load_theme_key(self, default_theme: str) -> str:
        """Lädt den gespeicherten Theme-Key oder liefert den Default."""
        value = self._document.load().get(_THEME_KEY)
        if not isinstance(value, str) or not value.strip():
            return default_theme
        return value.strip()

    def save_theme_key(self, theme_key: str) -> None:
        """Persistiert den übergebenen Theme-Key."""
        self._update(_THEME_KEY, theme_key.strip())

    def load_column_visibility_settings(self) -> ColumnVisibilitySettings:
        """Lädt globale Spalten-Sichtbarkeits- und Marker-Einstellungen (fehlende Felder: Default)."""
        raw = self._document.load().get(_COLUMN_VISIBILITY_KEY)
        defaults = ColumnVisibilitySettings()
        if not isinstance(raw, dict):
            return defaults
        return ColumnVisibilitySettings(
            **{name: bool(raw.get(name, getattr(defaults, name))) for name in _COLUMN_VISIBILITY_FIELDS}
        )

    def save_column_visibility_settings(self, settings: ColumnVisibilitySettings) -> None:
        """Persistiert globale Spalten-Sichtbarkeits- und Marker-Einstellungen."""
        self._update(
            _COLUMN_VISIBILITY_KEY, {name: bool(getattr(settings, name)) for name in _COLUMN_VISIBILITY_FIELDS}
        )

    def load_ub_past_cutoff_time(self, default: time | None = None) -> time:
        """Lädt die UB-Vergangenheitsgrenze als Uhrzeit (HH:MM, Default 15:00)."""
        return _parse_clock_time(self._document.load().get(_UB_PAST_CUTOFF_KEY), default or time(hour=15, minute=0))

    def save_ub_past_cutoff_time(self, value: time) -> None:
        """Persistiert die UB-Vergangenheitsgrenze als HH:MM-String."""
        self._update(_UB_PAST_CUTOFF_KEY, _format_clock_time(value))

    def load_next_unit_mode(self, default: str = NEXT_UNIT_MODE_STARTZEIT) -> str:
        """Lädt den Modus für "nächste Einheit": Startzeit (Default) oder fester Cutoff.

        Unabhängig von `ub_past_cutoff_time` (anderes Konzept: "UB bereits
        abgehalten" statt "Einheit noch anstehend").
        """
        raw = self._document.load().get(_NEXT_UNIT_MODE_KEY)
        if raw in (NEXT_UNIT_MODE_STARTZEIT, NEXT_UNIT_MODE_FEST):
            return str(raw)
        return default

    def save_next_unit_mode(self, value: str) -> None:
        """Persistiert den Modus für "nächste Einheit" (Unbekanntes wird zu Startzeit)."""
        valid = value in (NEXT_UNIT_MODE_STARTZEIT, NEXT_UNIT_MODE_FEST)
        self._update(_NEXT_UNIT_MODE_KEY, value if valid else NEXT_UNIT_MODE_STARTZEIT)

    def next_unit_global_cutoff_enabled(self) -> bool:
        """``True``, wenn "nächste Einheit" mit dem festen Cutoff statt der Startzeit rechnet."""
        return self.load_next_unit_mode() == NEXT_UNIT_MODE_FEST

    def load_next_unit_cutoff_time(self, default: time | None = None) -> time:
        """Lädt den globalen Cutoff für "nächste Einheit" (nur im Modus `fest` genutzt)."""
        raw = self._document.load().get(_NEXT_UNIT_CUTOFF_TIME_KEY)
        return _parse_clock_time(raw, default or time(hour=15, minute=0))

    def save_next_unit_cutoff_time(self, value: time) -> None:
        """Persistiert den globalen Cutoff für "nächste Einheit" als HH:MM-String."""
        self._update(_NEXT_UNIT_CUTOFF_TIME_KEY, _format_clock_time(value))

    def load_lesson_builder_field_settings(self) -> LessonBuilderFieldSettings:
        """Lädt Sichtbarkeit optionaler Felder im Lesson-Builder."""
        raw = self._document.load().get(_LESSON_BUILDER_FIELDS_KEY)
        defaults = LessonBuilderFieldSettings()
        if not isinstance(raw, dict):
            return defaults
        return LessonBuilderFieldSettings(
            show_kompetenzen=bool(raw.get("show_kompetenzen", defaults.show_kompetenzen)),
            show_stundenziel=bool(raw.get("show_stundenziel", defaults.show_stundenziel)),
        )

    def save_lesson_builder_field_settings(self, settings: LessonBuilderFieldSettings) -> None:
        """Persistiert Sichtbarkeit optionaler Felder im Lesson-Builder."""
        self._update(
            _LESSON_BUILDER_FIELDS_KEY,
            {"show_kompetenzen": bool(settings.show_kompetenzen), "show_stundenziel": bool(settings.show_stundenziel)},
        )

    def load_course_overview_highlight_days(self, default: int = 5) -> int:
        """Lädt das Hervorhebungsfenster (Tage, 0-60) für die Kursübersicht."""
        fallback = _clamp_highlight_days(default)
        raw = self._document.load().get(_COURSE_OVERVIEW_HIGHLIGHT_DAYS_KEY)
        if raw is None or isinstance(raw, bool):
            return fallback
        if isinstance(raw, int):
            return _clamp_highlight_days(raw)
        text = str(raw).strip()
        return _clamp_highlight_days(int(text)) if text.isdigit() else fallback

    def save_course_overview_highlight_days(self, value: int) -> None:
        """Persistiert das Hervorhebungsfenster (Tage, auf 0-60 begrenzt) für die Kursübersicht."""
        self._update(_COURSE_OVERVIEW_HIGHLIGHT_DAYS_KEY, _clamp_highlight_days(value))

    def load_unit_preview_settings(self) -> UnitPreviewSettings:
        """Lädt Breite und Schriftgröße der Einheitsvorschau (Standardwerte bei fehlenden/ungültigen Daten)."""
        raw = self._document.load().get(_UNIT_PREVIEW_KEY)
        defaults = UnitPreviewSettings()
        if not isinstance(raw, dict):
            return defaults
        return UnitPreviewSettings(
            width=_positive_int(raw.get("width"), defaults.width),
            zoom=_positive_int(raw.get("zoom"), defaults.zoom),
        )

    def save_unit_preview_settings(self, settings: UnitPreviewSettings) -> None:
        """Persistiert Breite und Schriftgröße der Einheitsvorschau."""
        self._update(_UNIT_PREVIEW_KEY, {"width": int(settings.width), "zoom": int(settings.zoom)})

    def load_text_font_settings(self) -> TextFontSettings:
        """Lädt die gewählte Textfeld-Schrift; fehlende oder falsch typisierte Werte werden ``None``."""
        raw = self._document.load().get(_TEXT_FONT_KEY)
        if not isinstance(raw, dict):
            return TextFontSettings()
        family = raw.get("family")
        size = raw.get("size")
        return TextFontSettings(
            family=family if isinstance(family, str) and family.strip() else None,
            size=size if isinstance(size, int) and not isinstance(size, bool) else None,
        )

    def save_text_font_settings(self, settings: TextFontSettings) -> None:
        """Persistiert die gewählte Textfeld-Schrift (andere Einstellungen bleiben erhalten)."""
        self._update(_TEXT_FONT_KEY, {"family": settings.family, "size": settings.size})

    def load_export_preferences(self) -> ExportPreferences:
        """Lädt die Export-Einstellungen; fehlende oder falsch typisierte Werte werden ``None``."""
        raw = self._document.load().get(_EXPORT_KEY)
        if not isinstance(raw, dict):
            return ExportPreferences()
        open_after = raw.get("open_after")
        policy = raw.get("locked_target_policy")
        return ExportPreferences(
            open_after=open_after if isinstance(open_after, bool) else None,
            locked_target_policy=policy if isinstance(policy, str) and policy.strip() else None,
        )

    def save_export_preferences(self, preferences: ExportPreferences) -> None:
        """Persistiert die Export-Einstellungen (andere Einstellungen bleiben erhalten)."""
        self._update(
            _EXPORT_KEY,
            {"open_after": preferences.open_after, "locked_target_policy": preferences.locked_target_policy},
        )

    def load_row_filter_settings(self) -> RowFilterSettings:
        """Lädt die persistierten Zeilenfilter-Einstellungen.

        Bei fehlendem oder korruptem Eintrag wird ein leeres ``RowFilterSettings()``
        (= Standard-Moduszugehörigkeit für alle Felder) zurückgegeben. Ein Eintrag im
        alten Format (``hidden_fields``, vor der Pro-Modus-Konfiguration) wird einmalig
        migriert: global versteckte Felder werden auf "in keinem Modus sichtbar"
        abgebildet, damit bestehende Nutzer-Einstellungen nicht verloren gehen.
        """
        raw = self._document.load().get(_ROW_FILTER_KEY)
        if not isinstance(raw, dict):
            return RowFilterSettings()

        overrides_raw = raw.get("field_mode_overrides")
        if isinstance(overrides_raw, dict):
            overrides = {
                str(field_key): frozenset(str(mode) for mode in modes if isinstance(mode, str))
                for field_key, modes in overrides_raw.items()
                if isinstance(field_key, str) and isinstance(modes, list)
            }
            return RowFilterSettings(field_mode_overrides=overrides)

        hidden_raw = raw.get("hidden_fields")
        if isinstance(hidden_raw, list):
            hidden = frozenset(str(k) for k in hidden_raw if isinstance(k, str))
            return RowFilterSettings(field_mode_overrides={field_key: frozenset() for field_key in hidden})

        return RowFilterSettings()

    def save_row_filter_settings(self, settings: RowFilterSettings) -> None:
        """Persistiert die Zeilenfilter-Einstellungen."""
        overrides = {field_key: sorted(modes) for field_key, modes in settings.field_mode_overrides.items()}
        self._update(_ROW_FILTER_KEY, {"field_mode_overrides": overrides})

    def load_school_wide_cancellations_path_override(self) -> str:
        """Lädt den konfigurierten Override-Pfad für `schulweite_ausfaelle.json` (leer = Standardort).

        Rein technische String-Ablage - Pfadauflösung, Default und Migration gehören in
        ``infrastructure/config/school_wide_cancellations_store``, nicht hierher.
        """
        raw = self._document.load().get(_SCHOOL_WIDE_CANCELLATIONS_PATH_KEY)
        return raw.strip() if isinstance(raw, str) else ""

    def save_school_wide_cancellations_path_override(self, value: str) -> None:
        """Persistiert den Override-Pfad für `schulweite_ausfaelle.json` (leerer String löscht ihn)."""
        self._update(_SCHOOL_WIDE_CANCELLATIONS_PATH_KEY, value.strip())

    def load_course_kc_defaults(self) -> CourseKcContext:
        """Standard-Bundesland/-Schulform für neue Kurse (Einstellungen); nicht gesetzt → leer."""
        raw = self._document.load().get(_COURSE_KC_DEFAULTS_KEY)
        return course_kc_context(raw) if isinstance(raw, dict) else CourseKcContext()

    def save_course_kc_defaults(self, context: CourseKcContext) -> None:
        """Persistiert Standard-Bundesland/-Schulform (gleiche Feldnamen wie in der Plan-Datei)."""
        self._update(_COURSE_KC_DEFAULTS_KEY, dict(kc_context_fields(context)))
