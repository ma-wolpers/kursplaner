"""Fachliche Repräsentation eines Kurstags (einer Planzeile) im Grid.

`DayColumn` ersetzt das frühere lose `day: dict[str, object]` — ein rohes Dict
suggerierte, dass Felder wie `stunden`/`is_cancel` gespeicherte Zellwerte
seien, obwohl sie tatsächlich bei jedem Zugriff aus wenigen rohen Feldern neu
abgeleitet werden. `DayColumn` macht diesen Unterschied explizit: rohe Felder
sind Attribute (kommen 1:1 aus Tabellenzeile/Repo-Auflösung), alles fachlich
Hergeleitete ist eine parameterlose Methode ohne Setter — mit zwei
Ausnahmen (`is_valid_unterricht_file`, `stundentyp`, dazu `status`), die als
`functools.cached_property` implementiert sind (Perf-Fix 2026-08-29, siehe
DEVELOPMENT_LOG): ohne `()` aufgerufen, aber ansonsten mit derselben
Zusicherung eines reinen, seiteneffektfreien Werts.

Konstruktion bleibt Aufgabe der Usecase-Schicht (siehe
`core.usecases.load_plan_detail_usecase.LoadPlanDetailUseCase.build_day_columns`):
diese lädt YAML-Dateien und löst Links auf (I/O), bevor sie ein `DayColumn`
mit bereits vollständig geladenen Rohdaten baut. Alle Methoden/Properties auf
`DayColumn` selbst sind reine, IO-freie Ableitungen dieser Rohdaten —
inklusive `is_valid_unterricht_file`, deren `Path.exists()`-Prüfung zwar
technisch Dateisystemzugriff ist, aber ein reiner, unveränderlicher
Zustandscheck ohne Seiteneffekt (kein Schreiben, kein YAML-Laden) — und
genau deshalb sicher cachebar innerhalb einer Instanz: `self.yaml`/`self.link`
werden nirgends im Codebestand nach der Konstruktion in-place mutiert.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace
from datetime import date
from functools import cached_property
from pathlib import Path

from kursplaner.core.domain.content_markers import (
    is_ausfall_marker,
    is_ferien_marker,
    is_hospitation_marker,
    is_unterricht_marker,
    normalize_marker_text,
)
from kursplaner.core.domain.course_rhythm import WeekdayRhythm, hours_for_date, start_time_for_date
from kursplaner.core.domain.lesson_directory import is_valid_unterricht_link
from kursplaner.core.domain.lesson_yaml_policy import LessonType, infer_stundentyp, lesson_list_entries
from kursplaner.core.domain.list_cell_text import format_list_cell, list_entry_violation
from kursplaner.core.domain.oberthema_values import (
    OBERTHEMA_INVALID_MARKER,
    OberthemaState,
    read_oberthema_state,
)
from kursplaner.core.domain.plan_table import extract_plan_oberthema, parse_plan_row_date
from kursplaner.core.domain.unit_status import (
    FILE_NOT_FOUND_TEXT,
    UNIT_WARNING_KEY,
    UnitLoadIssue,
    UnitStatus,
    derive_unit_status,
)
from kursplaner.core.domain.unterrichtsbesuch_policy import ub_link_stem
from kursplaner.core.domain.wiki_links import has_wiki_link_syntax


@dataclass(frozen=True)
class DayColumn:
    """Ein Kurstag (eine Planzeile) mit rohen Feldern + fachlichen Ableitungsmethoden.

    Rohe Felder (kommen 1:1 aus Tabellenzeile/Repo-Auflösung, kein Setter
    nötig, da Instanzen bei jeder Datenänderung neu gebaut werden — siehe
    `build_day_columns`):

    Args:
        row_index: Nullbasierter Index der Planzeile.
        datum: Roher `Datum`-Zellwert (``DD-MM-YY``).
        inhalt: Roher `Inhalt`-Zellwert.
        thema_ausfall: Roher `Thema/Ausfall`-Zellwert.
        link: Aufgelöster Pfad der verlinkten Stunden-Datei, oder ``None``.
        yaml: Bereits geladenes/kanonisiertes YAML-Dict der verlinkten Datei
            (leer, falls kein gültiger Link).
        group_name: Lerngruppen-Bezeichnung des Kurses (Wiki-Link entfernt).
        rhythm: Alle Rhythmus-Einträge des Kurses (``Rhythmus``-YAML-Feld,
            geparst über `course_rhythm.parse_rhythm`).
        hidden_kinds_before: Nur für die sichtbarkeits-projizierte Kopie
            (siehe `column_visibility_projection_usecase.py`) — welche
            Feldarten vor dieser Spalte bereits ausgeblendet wurden.
        link_is_file: Ob ``link`` beim Bau eine vorhandene Datei war (abgefragt vom
            bauenden Use-Case über `FileQueries`; der Schnappschuss fragt nie selbst).
        load_issue: Ladefehler der verlinkten Datei (`unit_load`); dann ist
            `yaml` leer und die Spalte zeigt statt der Detailzellen den Rohtext.
    """

    row_index: int
    datum: str
    inhalt: str
    thema_ausfall: str
    link: Path | None
    yaml: dict[str, object]
    group_name: str
    rhythm: tuple[WeekdayRhythm, ...]
    hidden_kinds_before: tuple[str, ...] = ()
    load_issue: UnitLoadIssue | None = None
    link_is_file: bool = False

    def with_hidden_kinds_before(self, hidden_kinds: tuple[str, ...]) -> DayColumn:
        """Liefert eine Kopie mit gesetztem `hidden_kinds_before` (einzige Mutation im System)."""
        return replace(self, hidden_kinds_before=hidden_kinds)

    def _row_date(self) -> date | None:
        return parse_plan_row_date(self.datum)

    def is_ferien(self) -> bool:
        """Ferien-/Feiertagszeile (abschließendes `X`-Token, siehe `content_markers.is_ferien_marker`)."""
        return is_ferien_marker(self.thema_ausfall)

    def is_dateless(self) -> bool:
        """Einheit ohne Datum (angehängter Platzhalter, z. B. bei fehlendem freien Plan-Slot).

        Nur eine Zeile mit tatsächlichem Inhalt gilt als datumslose Einheit -
        eine leere Zeile ohne Datum ist keine Einheit, sondern wird von
        `plan_row_placement.strip_empty_dateless_rows` entfernt.
        """
        return self._row_date() is None and bool(self.inhalt.strip())

    def stunden(self) -> int:
        """Stundenzahl dieses Kurstags, live aus `rhythm` + `datum` abgeleitet.

        ``0`` für Ferien, für Wochentage ohne Rhythmus-Eintrag und für ein
        nicht parsbares Zeilendatum (kein gesonderter Fehlerzustand mehr —
        anders als das frühere String-Feld, das für diesen Fall einen leeren
        String statt ``"0"`` trug).
        """
        row_date = self._row_date()
        if row_date is None or self.is_ferien():
            return 0
        return hours_for_date(self.rhythm, row_date)

    def startzeit(self) -> str:
        """Startzeit dieses Kurstags, live aus `rhythm` + `datum` abgeleitet. Leer, falls kein Unterrichtstag."""
        row_date = self._row_date()
        if row_date is None or self.is_ferien():
            return ""
        return start_time_for_date(self.rhythm, row_date)

    def content_marker_text(self) -> str:
        """Normalisierter `Inhalt`-Text (Wiki-Klammern entfernt) für Marker-Interpretation."""
        return normalize_marker_text(self.inhalt)

    @cached_property
    def is_valid_unterricht_file(self) -> bool:
        """Prüft, ob `link` auf eine verwaltete Stunden-Datei zeigt (``Einheiten/``/``Alteinheiten/``).

        `@cached_property` statt Methode: `DayColumn` ist per Konvention ein
        unveränderlicher Daten-Snapshot, der bei jeder Datenänderung neu
        gebaut wird (siehe Klassendocstring) — der bei jedem Aufruf erneute
        Aufruf von `is_valid_unterricht_link()`
        (wird transitiv auch von `stundentyp()` gebraucht, das wiederum von
        `is_lzk()`/`is_hospitation()`/`is_unterricht()` gelesen wird, teils
        mehrfach pro Grid-Zelle) ist innerhalb ein und derselben Instanz
        immer dasselbe Ergebnis. Vor der Umsetzung im Code verifiziert statt
        nur angenommen: `self.yaml`/`self.link` werden nirgends im
        Codebestand nach der Konstruktion in-place mutiert (nur gelesen oder
        über neue Instanzen ersetzt), die Cache-Sicherheit ist also nicht
        nur eine Annahme.
        """
        return is_valid_unterricht_link(self.link, link_is_file=self.link_is_file)

    @cached_property
    def stundentyp(self) -> LessonType:
        """Stundentyp aus der verlinkten YAML (`infer_stundentyp`), ``"Unterricht"`` ohne gültigen Link.

        `@cached_property` aus demselben Grund wie `is_valid_unterricht_file`
        (siehe dort) — zusätzlich cacht dies implizit auch `infer_stundentyp()`,
        das ohne Cache bei jedem der (teils mehrfachen) Aufrufe erneut über
        `self.yaml` gelaufen wäre.
        """
        if self.is_valid_unterricht_file and isinstance(self.link, Path):
            return infer_stundentyp(self.yaml)
        return "Unterricht"

    def is_lzk(self) -> bool:
        """``True``, wenn die verlinkte YAML `Stundentyp: LZK` trägt."""
        return self.stundentyp == "LZK"

    def is_hospitation(self) -> bool:
        """Hospitation über YAML-Typ ODER Textmarker (`HO <Gruppe> ...`) erkannt."""
        if self.stundentyp == "Hospitation":
            return True
        return is_hospitation_marker(self.content_marker_text(), self.group_name)

    def is_unterricht(self) -> bool:
        """Regulärer Unterricht über YAML-Typ ODER Gruppentoken-Marker erkannt."""
        if self.stundentyp == "Unterricht":
            return True
        return is_unterricht_marker(self.content_marker_text(), self.group_name)

    def is_ub(self) -> bool:
        """``True``, wenn die verlinkte YAML einen Unterrichtsbesuch-Verweis trägt."""
        return bool(ub_link_stem(self.yaml))

    def is_cancel(self) -> bool:
        """Vollständiger Ausfall-Status: Textmarker in `thema_ausfall` ODER YAML `Stundentyp: Ausfall`."""
        if is_ausfall_marker(self.thema_ausfall):
            return True
        return str(self.yaml.get("Stundentyp", "")).strip() == "Ausfall"

    def lesson_type(self) -> LessonType:
        """Terminart der Spalte – die **einzige** Rangfolge im Kursplaner.

        Ausfall (Marker oder YAML) vor Hospitation (YAML oder ``HO``-Marker) vor
        LZK, sonst der YAML-Typ (`stundentyp`). Zeilenmodus, Tageslog-Status,
        Spalten-Shortcut, Spaltenkopf, Spaltenausblendung, Sequenzläufe, Exporte
        und Sequenzleiter lesen die Art nur hierüber (bzw. über `lesson_kind`).
        """
        if self.is_cancel():
            return "Ausfall"
        if self.is_hospitation():
            return "Hospitation"
        if self.is_lzk():
            return "LZK"
        return self.stundentyp

    def lesson_kind(self) -> str:
        """`lesson_type` als Schlüssel (`lesson_kinds.KIND_*`, kleingeschrieben)."""
        return self.lesson_type().lower()

    def _has_link_ref(self) -> bool:
        return has_wiki_link_syntax(self.inhalt)

    def is_link_header(self) -> bool:
        """``True``, wenn `inhalt` eine Wiki-Link-Syntax enthält."""
        return self._has_link_ref()

    @cached_property
    def status(self) -> UnitStatus:
        """Fehler-/Warnzustand der Einheit – einzige Ableitung (`unit_status.derive_unit_status`).

        Fehler ist ein Ladefehler (`load_issue`) oder ein Link ohne Datei
        (`is_unresolved_link`, „Datei nicht gefunden“); Warnungen kommen aus
        dem Listenfeld `UNIT_WARNING_KEY` der YAML. Gecacht wie `stundentyp`.
        """
        if self.load_issue is not None:
            error = self.load_issue.message
        elif self.is_unresolved_link():
            error = FILE_NOT_FOUND_TEXT
        else:
            error = ""
        return derive_unit_status(error=error, warnings=lesson_list_entries(self.yaml, UNIT_WARNING_KEY))

    def is_unresolved_link(self) -> bool:
        """``True``, wenn `inhalt` wie ein Link aussieht, aber `link` nicht aufgelöst werden konnte."""
        return bool(self.inhalt.strip() and self._has_link_ref() and self.link is None)

    def plan_oberthema(self) -> str:
        """Aus der rohen `thema_ausfall`-Zelle geparstes Oberthema (siehe `extract_plan_oberthema`).

        Einzige Oberthema-Quelle für Einheiten ohne verlinkte Stunden-Datei
        (noch kein `yaml["Oberthema"]` vorhanden).
        """
        return extract_plan_oberthema(self.thema_ausfall, self.group_name)

    def oberthema_state(self) -> OberthemaState:
        """Gelesener Zustand des YAML-Felds ``Oberthema`` (Themenliste + Fehlerzustand).

        Unterscheidet "kein Oberthema" von "ungültiger Wert" (siehe
        `oberthema_values.read_oberthema_state`). Der Plantabellen-Fallback ist
        hier bewusst nicht enthalten — dafür `oberthemen()`/`oberthema()`.
        """
        return read_oberthema_state(self.yaml, self.group_name)

    def oberthemen(self) -> tuple[str, ...]:
        """Alle entschlüsselten Oberthemen dieses Kurstags (Haupt-Oberthema zuerst).

        Nur LZKs tragen mehrere Themen. Ohne gültiges YAML-Oberthema fällt die
        Methode auf `plan_oberthema()` zurück (ein Element oder leer); ein
        ungültiger YAML-Wert liefert ``()`` — ob "leer" oder "ungültig", sagt
        `oberthema_state()`.
        """
        state = self.oberthema_state()
        if state.topics:
            return state.topics
        if state.is_invalid:
            return ()
        plan_topic = self.plan_oberthema()
        return (plan_topic,) if plan_topic else ()

    def oberthema_display(self) -> str:
        """Anzeigetext der Oberthema-Zelle im Grid.

        Mehrere Themen (nur LZK) werden wie jede Grid-Listenzelle mit
        ``--``-Trennzeilen dargestellt (`list_cell_text.format_list_cell`) —
        dieselbe Trennung, die der Speicher-Parser (`parse_list_cell`) versteht.
        Ein ungültiger YAML-Wert erscheint als `OBERTHEMA_INVALID_MARKER`,
        damit die Datei nicht wie "ohne Oberthema" aussieht. Dasselbe gilt für
        ein Thema, das sich nicht verlustfrei als Listenzelle darstellen lässt
        (z. B. mit ``;``): Der Marker wird beim Speichern unverändert ignoriert
        (`save_oberthema_cell`), sodass der Plattenwert nie still umgedeutet wird.
        """
        if self.oberthema_state().is_invalid:
            return OBERTHEMA_INVALID_MARKER
        topics = self.oberthemen()
        if any(list_entry_violation(topic) is not None for topic in topics):
            return OBERTHEMA_INVALID_MARKER
        return format_list_cell(topics)

    def oberthema(self) -> str:
        """Das *Haupt-Oberthema* dieses Kurstags (erstes Element von `oberthemen()`).

        Einwertiger Zugriff für bestehende Lesepfade (Grid-Vergleich,
        Themenfolgen, Exporte). Die YAML-Einträge dürfen als Wiki-Link
        gespeichert sein und werden entschlüsselt; ohne gültiges YAML-Feld
        greift `plan_oberthema()`.
        """
        topics = self.oberthemen()
        return topics[0] if topics else ""

    def header_content(self) -> str:
        """Anzeigetext für die Spalten-Kopfzeile.

        Reihenfolge: `Stundenthema`; bei Ausfall der Grund (sonst „Ausfall“); bei
        einer Spalte mit Einheiten-Datei, aber leerem Thema (``Stundenthema`` ist
        optional) die Terminart aus `lesson_type` – leer bei Unterricht. Der
        `Inhalt`-Text (Dataview-Link mit dem Dateicode) erscheint nur bei Spalten
        **ohne** Einheiten-Datei, z. B. als Marker-Text.
        """
        stundenthema = str(self.yaml.get("Stundenthema", "")).strip()
        if stundenthema:
            return stundenthema
        thema_text = self.thema_ausfall.strip()
        if self.is_cancel():
            reason = thema_text[2:].strip() if thema_text.upper().startswith("X ") else thema_text
            return reason or "Ausfall"
        if self.is_valid_unterricht_file:
            lesson_type = self.lesson_type()
            return "" if lesson_type == "Unterricht" else lesson_type
        return self.content_marker_text() or ""


def day_index_for_row(days: Sequence[object], row_index: int) -> int | None:
    """Position der Tagesspalte mit dem stabilen Zeilenindex *row_index* in *days*.

    Einzige Suche „Plan-Zeile → Tagesspalte“ im Kursplaner; `day_for_row` und
    `days_by_row` bauen darauf bzw. auf derselben Schlüsselregel auf. Einträge,
    die keine `DayColumn` sind, werden übersprungen.

    Returns:
        Die Position, oder ``None``, wenn es die Zeile in *days* nicht gibt (etwa weil
        die Spalte ausgeblendet ist).
    """
    for index, day in enumerate(days):
        if isinstance(day, DayColumn) and day.row_index == row_index:
            return index
    return None


def day_for_row(days: Sequence[object], row_index: int) -> DayColumn | None:
    """Tagesspalte mit dem stabilen Zeilenindex *row_index* (siehe `day_index_for_row`)."""
    index = day_index_for_row(days, row_index)
    day = days[index] if index is not None else None
    return day if isinstance(day, DayColumn) else None


def days_by_row(days: Sequence[object]) -> dict[int, DayColumn]:
    """Tagesspalten nach stabilem Zeilenindex, für viele Abfragen auf einmal."""
    return {day.row_index: day for day in days if isinstance(day, DayColumn)}


def valid_selection(selected: Iterable[int], days: Sequence[object]) -> list[int]:
    """Gültige markierte Spaltenpositionen in *days*, aufsteigend – einzige Regel dafür.

    Veraltete Positionen (z. B. nach dem Ausblenden von Spalten) fallen weg.
    """
    return sorted(index for index in selected if 0 <= index < len(days))


def single_selection(selected: Iterable[int], days: Sequence[object]) -> int | None:
    """Position der einen gültig markierten Spalte; ``None`` bei keiner oder mehreren."""
    valid = valid_selection(selected, days)
    return valid[0] if len(valid) == 1 else None
