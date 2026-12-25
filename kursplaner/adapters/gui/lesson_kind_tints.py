"""Farbtöne der Einheitstypen und Einheitszustände (Fehler, Warnung) – einzige Quelle.

Grid-Spaltenköpfe, Zellen, ausgeblendete-Spalten-Marker, Auswahl-Kopfzeilen und
die Sequenzleiter färben Termine eines Typs identisch. Die Werte gehen als
Token/Seed an die bw-gui-Tint-Helfer (kein Hex im Consumer außer dem
Hospitations-Seed); ein Theme-Wechsel färbt dadurch automatisch um.

Auch die Knöpfe der Einheitstypen kommen von hier (`LESSON_KIND_BUTTONS`): der
kräftige Aktionsknopf der Toolbar und der weiche Ansichtsknopf, dessen Tönung die
des Rasters ist. Es sind Kursplaners einzige eigene Knopfstile (die Farbe trägt die
Bedeutung); alles andere sind bw-gui-Stile (bw-gui THEME_CONTRACT, „Style ownership“).
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any

from bw_gui.runtime import ui
from bw_gui.theming import canvas_tinted_fill, configure_tinted_button_style, theme_label_tinted, theme_text_tinted

from kursplaner.core.domain.lesson_kinds import KIND_AUSFALL, KIND_HOSPITATION, KIND_LZK, KIND_UNTERRICHT
from kursplaner.core.domain.unit_status import UnitStatusLevel

__all__ = [
    "HOSPITATION_SEED",
    "KIND_AUSFALL",
    "KIND_HOSPITATION",
    "KIND_LZK",
    "KIND_UNTERRICHT",
    "LESSON_KIND_BUTTONS",
    "LESSON_KIND_TINTS",
    "UNIT_STATUS_TINTS",
    "LessonKindButtons",
    "LessonKindTint",
    "OWN_BUTTON_STYLES",
    "configure_lesson_kind_buttons",
]

HOSPITATION_SEED: str = "#7C3AED"
"""Lila Farbton der Hospitation – kein bw-gui-Token, daher als Seed (einzige Hex-Farbe hier)."""


@dataclass(frozen=True)
class LessonKindTint:
    """Tint eines Einheitstyps.

    Attributes:
        color_tint: Token oder Seed-Farbe, die eingemischt wird.
        degree: Stärke der Tönung.
        base_token: Neutrale Basis.
        fg_token: Schrift als Token oder Seed (``None`` = Standard-Kontrast der bw-gui-Helfer).
        label: Kurzes Typ-Label für Beschriftungen (z. B. in der Sequenzleiter).
    """

    color_tint: str
    degree: float
    base_token: str
    fg_token: str | None
    label: str

    def muted(self) -> LessonKindTint:
        """Gleicher Farbton mit gedämpfter Schrift (gesperrte/maskierte Zellen)."""
        return replace(self, fg_token="fg_muted")


LESSON_KIND_TINTS: dict[str, LessonKindTint] = {
    KIND_AUSFALL: LessonKindTint("warning_soft", 0.72, "panel_strong", "fg_muted", "Ausfall"),
    KIND_LZK: LessonKindTint("success_soft", 0.72, "panel_strong", None, "LZK"),
    KIND_HOSPITATION: LessonKindTint(HOSPITATION_SEED, 0.38, "panel_strong", None, "Hosp."),
}


UNIT_STATUS_TINTS: dict[str, LessonKindTint] = {
    UnitStatusLevel.ERROR.value: LessonKindTint("danger_soft", 0.9, "panel_strong", None, "Fehler"),
    UnitStatusLevel.WARNING.value: LessonKindTint("danger_soft", 0.45, "panel_strong", None, "Warnung"),
}
"""Rötliche Tönung für Fehler- und Warn-Einheiten (`DayColumn.status`), Fehler kräftiger.

Schlüssel sind die Werte von `UnitStatusLevel` und zugleich die Kopfzustände im
Grid. ``danger_soft`` statt ``warning_soft``, weil Ausfall diesen Ton schon trägt.
"""


@dataclass(frozen=True)
class LessonKindButtons:
    """Knöpfe eines Einheitstyps.

    Attributes:
        style: Stil des kräftigen Aktionsknopfs (Toolbar: „als Unterricht“, „Ausfall“ …) –
            bw-guis Absichtsstil, wo dessen Farbe die des Typs ist (Unterricht = Akzent,
            LZK = Erfolg, Ausfall = Warnung), sonst ein eigener (Hospitation, lila).
        strong: Hintergrund-Tönung dieses Knopfs; danach werden die Icons darauf eingefärbt
            und der eigene Stil registriert.
        view_style: Stil des Ansichtsknopfs („Ansicht: Unterricht/LZK/…“), immer ein eigener.
        view: Dessen Tönung: der Farbton schwach auf ``bg_surface``, Schrift im Farbton;
            Hover und Drücken werden kräftiger (bw-guis ``configure_tinted_button_style``).
        own_style: ``style`` ist Kursplaners eigener Stil (registriert), nicht bw-guis.
    """

    style: str
    strong: LessonKindTint
    view_style: str
    view: LessonKindTint
    own_style: bool = False


_VIEW = 0.18
"""Stärke der Ansichtsknöpfe: zart wie eine Rasterzelle; Hover +0.12, Drücken +0.25."""


def _pure(token: str, label: str) -> LessonKindTint:
    """Tönung eines bw-gui-Absichtsknopfs: genau die Token-Farbe (für die Icon-Schrift)."""
    return LessonKindTint(token, 1.0, "auto", None, label)


def _view(hue: str, label: str) -> LessonKindTint:
    """Tönung eines Ansichtsknopfs: zarter Typ-Farbton wie eine Rasterzelle, Schrift in Kontrastfarbe.

    Keine farbige Schrift: Typ-Farbe auf zartem Typ-Grund lag bei 3:1 bis 4,3:1 (dunkle Themes
    am schlechtesten); die Farbe trägt der Hintergrund, bw-gui wählt die lesbare Schrift
    (``test_own_button_text_contrast``).
    """
    return LessonKindTint(hue, _VIEW, "bg_surface", None, label)


LESSON_KIND_BUTTONS: dict[str, LessonKindButtons] = {
    KIND_UNTERRICHT: LessonKindButtons(
        "Action.Primary.TButton",
        _pure("accent", "Unterricht"),
        "Action.View.Unterricht.TButton",
        _view("accent", "Unterricht"),
    ),
    KIND_LZK: LessonKindButtons(
        "Action.Success.TButton",
        _pure("success", "LZK"),
        "Action.View.Lzk.TButton",
        _view("success", "LZK"),
    ),
    KIND_AUSFALL: LessonKindButtons(
        "Action.Warn.TButton",
        _pure("warning", "Ausfall"),
        "Action.View.Ausfall.TButton",
        _view("warning", "Ausfall"),
    ),
    KIND_HOSPITATION: LessonKindButtons(
        "Action.Hospitation.TButton",
        # 0.88, not 1.0: bw-gui caps hover at 1.0, so pure colour would lose its hover;
        # below ~0.87 white text falls under 4.5:1 on light panels (test_own_button_text_contrast).
        LessonKindTint(HOSPITATION_SEED, 0.88, "bg_panel", None, "Hosp."),
        "Action.View.Hospitation.TButton",
        _view(HOSPITATION_SEED, "Hosp."),
        own_style=True,
    ),
}
"""Knöpfe je Einheitstyp, die eine Quelle für Toolbar, Ansichtsleiste und Icons."""

OWN_BUTTON_STYLES: dict[str, LessonKindTint] = {
    **{b.style: b.strong for b in LESSON_KIND_BUTTONS.values() if b.own_style},
    **{b.view_style: b.view for b in LESSON_KIND_BUTTONS.values()},
}
"""Kursplaners eigene Knopfstile (Hospitation und die vier Ansichtsknöpfe); der Rest ist bw-guis."""


def configure_lesson_kind_buttons(root: ui.Misc) -> None:
    """Registriert Kursplaners eigene Knopfstile über bw-guis ``configure_tinted_button_style``.

    Nur ``OWN_BUTTON_STYLES``; die Absichtsstile (``Action.Primary`` …) gehören bw-gui und
    werden nie angefasst (bw-gui THEME_CONTRACT, „Style ownership“). Im Theme-Hook nach
    ``configure_ttk_theme`` aufrufen (``ui_theme.configure_ttk_theme``), damit die Farben
    jedem Theme-Wechsel folgen. Polsterung und Rahmen erben die Knöpfe von ``TButton``.

    Args:
        root: Beliebiges Widget des Interpreters.
    """
    for style_name, tint in OWN_BUTTON_STYLES.items():
        configure_tinted_button_style(
            root,
            style_name,
            mix_color=tint.color_tint,
            degree=tint.degree,
            base_token=tint.base_token,
            foreground=tint.fg_token,
        )


def _fg(tint: LessonKindTint) -> dict[str, str]:
    return {"fg_token": tint.fg_token} if tint.fg_token else {}


def apply_label_tint(label: Any, tint: LessonKindTint) -> None:
    """Färbt ein Label im Typ-Farbton."""
    theme_label_tinted(label, tint.color_tint, degree=tint.degree, base_token=tint.base_token, **_fg(tint))


def apply_text_tint(widget: Any, tint: LessonKindTint) -> None:
    """Färbt ein Text-Widget im Typ-Farbton."""
    theme_text_tinted(widget, tint.color_tint, degree=tint.degree, base_token=tint.base_token, **_fg(tint))


def apply_canvas_tint(canvas: Any, item_id: int, tint: LessonKindTint) -> None:
    """Füllt ein Canvas-Item im Typ-Farbton."""
    canvas_tinted_fill(canvas, item_id, color_tint=tint.color_tint, degree=tint.degree, base_token=tint.base_token)
