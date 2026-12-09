"""Exportauswahl eines Kompetenzhorizonts (KH): welche Zielarten, welche Dateien.

Einzige Stelle für

* die **Zielarten**, die ein KH enthält: Stundenziele immer, Teil- und
  Sonderziele wählbar (`HorizonGoalSelection`). Die Auswahl gilt für jede
  exportierte Datei (Markdown und PDF) gleich. Welche YAML-Liste zu welcher
  Zielart gehört, steht nur in `OPTIONAL_GOAL_FIELDS`;
* die **Formate** eines LZK-KH (`HorizonExportFormat`: Markdown und PDF, nur
  Markdown oder nur PDF);
* das **Merken je LZK** (`choice_from_lzk_yaml`/`with_choice_fields`): zwei
  Felder der LZK-Datei, die nur geschrieben werden, wenn sie vom Standard
  abweichen – bestehende LZKs ohne diese Felder exportieren wie bisher
  (alle Zielarten, Markdown und PDF).

Wunsch der Nutzerin 2026-12-09.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from enum import Enum

from kursplaner.core.domain.expected_horizon import GoalKind

OPTIONAL_GOAL_FIELDS: dict[GoalKind, str] = {
    GoalKind.TEILZIEL: "Teilziele",
    GoalKind.SONDERZIEL: "Sonderziele",
}
"""Abwählbare Zielarten und ihr Listenfeld in der Einheit (zugleich Anzeige- und Speichername)."""

KH_EXCLUDED_GOALS_KEY = "Kompetenzhorizont ohne"
"""LZK-Feld (Liste): abgewählte Zielarten, z. B. ``["Sonderziele"]``; fehlt/leer = alle."""

KH_FORMAT_KEY = "Kompetenzhorizont als"
"""LZK-Feld (Text): gewähltes Format (`HorizonExportFormat.value`); fehlt = Markdown und PDF."""


@dataclass(frozen=True)
class HorizonGoalSelection:
    """Welche Zielarten ein KH enthält; Stundenziele sind immer dabei.

    Attributes:
        excluded: Abgewählte Zielarten (nur Schlüssel von `OPTIONAL_GOAL_FIELDS`).
    """

    excluded: frozenset[GoalKind] = field(default_factory=frozenset)

    def __post_init__(self) -> None:
        """Stellt sicher, dass nur abwählbare Zielarten fehlen dürfen."""
        unknown = set(self.excluded) - set(OPTIONAL_GOAL_FIELDS)
        if unknown:
            raise ValueError(f"Nicht abwählbare Zielart(en): {sorted(kind.value for kind in unknown)}")

    @classmethod
    def including(cls, kinds: Iterable[GoalKind]) -> HorizonGoalSelection:
        """Auswahl, die genau die angegebenen abwählbaren Zielarten enthält (Stundenziele immer)."""
        wanted = set(kinds)
        return cls(frozenset(kind for kind in OPTIONAL_GOAL_FIELDS if kind not in wanted))

    def includes(self, kind: GoalKind) -> bool:
        """Ob Ziele dieser Art in den KH kommen."""
        return kind not in self.excluded

    def included_fields(self) -> tuple[tuple[GoalKind, str], ...]:
        """Eingeschlossene abwählbare Zielarten mit ihrem Listenfeld, in fester Reihenfolge."""
        return tuple((kind, name) for kind, name in OPTIONAL_GOAL_FIELDS.items() if self.includes(kind))


class HorizonExportFormat(Enum):
    """Dateien eines LZK-KH; der Wert ist Anzeige- und Speichertext."""

    BOTH = "Markdown und PDF"
    MARKDOWN = "Markdown"
    PDF = "PDF"

    @property
    def writes_markdown(self) -> bool:
        """Ob eine Markdown-Datei (mit Bewertungsspalten) entsteht."""
        return self is not HorizonExportFormat.PDF

    @property
    def writes_pdf(self) -> bool:
        """Ob eine PDF-Datei entsteht."""
        return self is not HorizonExportFormat.MARKDOWN

    @property
    def primary_extension(self) -> str:
        """Endung der Datei, deren Pfad der Speichern-Dialog abfragt (Markdown, wenn es eines gibt)."""
        return ".md" if self.writes_markdown else ".pdf"


@dataclass(frozen=True)
class HorizonExportChoice:
    """Gemerkte bzw. gewählte Exportauswahl eines LZK-KH."""

    goals: HorizonGoalSelection = field(default_factory=HorizonGoalSelection)
    export_format: HorizonExportFormat = HorizonExportFormat.BOTH


_KIND_BY_FIELD = {name.casefold(): kind for kind, name in OPTIONAL_GOAL_FIELDS.items()}
_FORMAT_BY_TEXT = {item.value.casefold(): item for item in HorizonExportFormat}


def choice_from_lzk_yaml(data: Mapping[str, object]) -> HorizonExportChoice:
    """Gemerkte Exportauswahl aus dem (kanonisierten) YAML einer LZK.

    Fehlende Felder bedeuten den Standard. Unbekannte Einträge (z. B. von Hand
    getippte Tippfehler) werden ignoriert, statt den Export zu blockieren –
    die Auswahl erscheint ohnehin im Dialog und kann dort korrigiert werden.

    Args:
        data: Frontmatter der LZK.
    """
    raw_excluded = data.get(KH_EXCLUDED_GOALS_KEY) or ()
    entries = raw_excluded if isinstance(raw_excluded, (list, tuple)) else (raw_excluded,)
    excluded = frozenset(
        kind for entry in entries if (kind := _KIND_BY_FIELD.get(str(entry).strip().casefold())) is not None
    )
    fmt = _FORMAT_BY_TEXT.get(str(data.get(KH_FORMAT_KEY, "") or "").strip().casefold(), HorizonExportFormat.BOTH)
    return HorizonExportChoice(HorizonGoalSelection(excluded), fmt)


def with_choice_fields(data: Mapping[str, object], choice: HorizonExportChoice) -> dict[str, object]:
    """Kopie von *data* mit der Exportauswahl; Standardwerte entfernen ihr Feld (nichts Überflüssiges speichern).

    Args:
        data: Frontmatter der LZK.
        choice: Zu merkende Auswahl.
    """
    result = dict(data)
    excluded = [name for kind, name in OPTIONAL_GOAL_FIELDS.items() if not choice.goals.includes(kind)]
    if excluded:
        result[KH_EXCLUDED_GOALS_KEY] = excluded
    else:
        result.pop(KH_EXCLUDED_GOALS_KEY, None)
    if choice.export_format is HorizonExportFormat.BOTH:
        result.pop(KH_FORMAT_KEY, None)
    else:
        result[KH_FORMAT_KEY] = choice.export_format.value
    return result
