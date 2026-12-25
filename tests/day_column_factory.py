"""Test-Hilfsfunktion zum Bauen von `DayColumn`-Instanzen mit sinnvollen Defaults.

`DayColumn` hat keine synthetischen "setze diesen abgeleiteten Wert direkt"-Parameter
(z. B. kein `is_cancel=True`) — abgeleitete Felder wie `is_cancel()`/`stunden()`
werden bewusst nur aus den rohen Feldern berechnet, nie eigenständig gesetzt.
Tests, die z. B. eine Ausfall-Zeile brauchen, setzen daher `thema_ausfall="X Grund"`
(oder `yaml={"Stundentyp": "Ausfall"}`), nicht ein `is_cancel`-Flag direkt.
"""

from __future__ import annotations

from pathlib import Path

from kursplaner.core.domain.course_rhythm import WeekdayRhythm
from kursplaner.core.domain.day_column import DayColumn
from kursplaner.core.domain.unit_status import UnitLoadIssue


def make_day_column(
    *,
    row_index: int = 0,
    datum: str = "",
    inhalt: str = "",
    thema_ausfall: str = "",
    link: Path | None = None,
    yaml: dict[str, object] | None = None,
    group_name: str = "",
    rhythm: tuple[WeekdayRhythm, ...] = (),
    hidden_kinds_before: tuple[str, ...] = (),
    load_issue: UnitLoadIssue | None = None,
    link_is_file: bool | None = None,
) -> DayColumn:
    """Baut ein `DayColumn` mit sinnvollen Leer-Defaults; Tests überschreiben nur, was sie brauchen.

    *link_is_file* ``None`` heißt: wie der Use-Case echt abfragen (``link.is_file()``), damit
    Tests mit Dateien unter ``tmp_path`` dasselbe sehen wie früher der Schnappschuss selbst.
    """
    return DayColumn(
        row_index=row_index,
        datum=datum,
        inhalt=inhalt,
        thema_ausfall=thema_ausfall,
        link=link,
        yaml=dict(yaml) if yaml else {},
        group_name=group_name,
        rhythm=rhythm,
        hidden_kinds_before=hidden_kinds_before,
        load_issue=load_issue,
        link_is_file=(link is not None and link.is_file()) if link_is_file is None else link_is_file,
    )
