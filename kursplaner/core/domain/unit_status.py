"""Fehler- und Warnzustand einer Einheit – einzige Quelle der Keys und der Rangfolge.

Eine Einheit (Stunden-Datei) kann zwei Arten von Problemen tragen:

* **Fehler** (`UNIT_ERROR_KEY` = ``fehler``): Die Datei lässt sich nicht laden
  (kein/kaputter YAML-Kopf, fehlende Pflichtfelder, ungültiger Listeneintrag)
  oder der Link zeigt auf keine Datei. Der Fehler ist ein **abgeleiteter**
  Zustand: Der Kursplaner ermittelt ihn bei jedem Laden neu und spiegelt die
  aktuelle Meldung in die Datei (`unit_load`). Beim regulären Speichern fällt
  der Key weg – eine speicherbare Datei hat per Definition keinen Ladefehler.
* **Warnung** (`UNIT_WARNING_KEY` = ``warnung``): Nutzerinhalt als YAML-Liste.
  Die Einheit wird normal angezeigt, aber markiert. Warnungen legt der Nutzer
  per Aktion an; automatische Warnungen entstehen z. B., wenn ein Ausfall eine
  LZK oder einen Unterrichtsbesuch verschiebt.

Beide Keys sind kleingeschrieben wie die anderen maschinennahen Keys
(``created_at``, ``document_type``).
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from enum import Enum
from pathlib import PurePath

UNIT_ERROR_KEY = "fehler"
"""YAML-Key mit der aktuellen Ladefehler-Beschreibung (einzeilig, vom Kursplaner gepflegt)."""

UNIT_WARNING_KEY = "warnung"
"""YAML-Liste mit Warnungen der Einheit (Nutzerinhalt, per Aktion gepflegt)."""

FILE_NOT_FOUND_TEXT = "Datei nicht gefunden"
"""Fehlertext für einen Plan-Link ohne Datei (dort kann kein ``fehler`` stehen)."""

_LINE_JOINER = " – "
_WHITESPACE_RE = re.compile(r"[ \t]+")


class UnitStatusLevel(str, Enum):
    """Stufe des Einheitszustands, von unauffällig bis Fehler."""

    NONE = "none"
    WARNING = "warning"
    ERROR = "error"


@dataclass(frozen=True)
class UnitStatus:
    """Zustand einer Einheit für Anzeige und Aktionen.

    Args:
        level: Stufe; ``ERROR`` hat Vorrang vor ``WARNING``.
        messages: Die anzuzeigenden Meldungen (Fehlertext bzw. Warnungen).
    """

    level: UnitStatusLevel = UnitStatusLevel.NONE
    messages: tuple[str, ...] = ()

    @property
    def is_error(self) -> bool:
        """``True`` bei einer nicht ladbaren Einheit (Rohtext statt Detailzellen)."""
        return self.level is UnitStatusLevel.ERROR

    @property
    def is_warning(self) -> bool:
        """``True`` bei einer ladbaren Einheit mit mindestens einer Warnung."""
        return self.level is UnitStatusLevel.WARNING

    def tooltip_text(self) -> str:
        """Meldungen für den Hover-Text, je Zeile mit Stufen-Präfix; leer ohne Problem.

        Returns:
            z. B. ``"Fehler: Fehlende YAML-Felder …"`` oder
            ``"Warnung: Termin prüfen\\nWarnung: Material fehlt"``.
        """
        if self.level is UnitStatusLevel.NONE:
            return ""
        prefix = "Fehler" if self.is_error else "Warnung"
        return "\n".join(f"{prefix}: {message}" for message in self.messages)


UNIT_OK = UnitStatus()
"""Zustand einer unauffälligen Einheit."""


@dataclass(frozen=True)
class UnitLoadIssue:
    """Ladefehler einer verlinkten Einheit, wie ihn eine Plan-Spalte trägt.

    Args:
        message: Einzeilige Meldung (`single_line_error_text`), dieselbe wie in ``fehler``.
        raw_text: Dateitext für die Rohtext-Anzeige statt der Detailzellen.
        repairable: ``True``, wenn „YAML-Kopf reparieren“ den Fehler beheben
            kann (Kopf fehlt oder Pflichtfelder fehlen/sind leer).
    """

    message: str
    raw_text: str = ""
    repairable: bool = False


def derive_unit_status(*, error: str, warnings: Sequence[str]) -> UnitStatus:
    """Leitet den Zustand ab – die **einzige** Rangfolge (Fehler vor Warnung).

    Eine Fehler-Einheit zeigt nur ihren Fehler: Ihre Warnungen stehen im nicht
    ladbaren YAML und sind damit ohnehin nicht verlässlich lesbar.

    Args:
        error: Ladefehler (leer = ladbar).
        warnings: Warnungen aus dem kanonisierten YAML.

    Returns:
        Der Zustand der Einheit.
    """
    if error.strip():
        return UnitStatus(UnitStatusLevel.ERROR, (error.strip(),))
    entries = tuple(entry for entry in warnings if entry.strip())
    if entries:
        return UnitStatus(UnitStatusLevel.WARNING, entries)
    return UNIT_OK


def single_line_error_text(message: str, source_path: PurePath | None = None) -> str:
    """Bringt eine (mehrzeilige) Lade-Fehlermeldung in die einzeilige ``fehler``-Form.

    Parser-Meldungen enthalten den vollen Dateipfad und Zeilenumbrüche. In der
    Datei selbst ist der Pfad überflüssig und wäre ein Maschinenpfad im Vault;
    er wird deshalb durch den Dateinamen ersetzt. Zeilen werden mit „ – “
    verbunden, Leerraum zusammengezogen.

    Args:
        message: Rohe Fehlermeldung (z. B. ``str(exc)``).
        source_path: Pfad der Einheit; jedes Vorkommen wird zum Dateinamen.

    Returns:
        Einzeilige Meldung ohne führenden/nachgestellten Leerraum.

    Example::

        single_line_error_text("Fehlende YAML-Felder in Stunden-Datei: C:/k/Einheiten/ab12cd.md\\nFehlend: Dauer",
                               PurePath("C:/k/Einheiten/ab12cd.md"))
        # -> "Fehlende YAML-Felder in Stunden-Datei: ab12cd.md – Fehlend: Dauer"
    """
    text = str(message)
    if source_path is not None:
        for variant in {str(source_path), source_path.as_posix()}:
            text = text.replace(variant, source_path.name)
    lines = [_WHITESPACE_RE.sub(" ", line).strip() for line in text.splitlines()]
    return _LINE_JOINER.join(line for line in lines if line)
