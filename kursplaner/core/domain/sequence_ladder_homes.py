"""Speicherorte der Sequenzleiter: einzige Stelle, die festlegt, wo eine Sprosse lebt (§37).

Die Leiter ist eine **Sicht auf die Einheiten** – jede Information hat genau einen
Speicherort, es gibt keine Kopie, die synchron gehalten werden müsste:

| Sprosse | Zuhause | links | rechts | Material | Ideen |
|---|---|---|---|---|---|
| Termin mit Unterricht-Einheit | `UnitHome` | ``Stundenziel`` + ``Teilziele`` | ``Kompetenzen`` | ``Material`` | ``## Ideen`` im Body |
| LZK / Hospitation / Ausfall | `MarkerHome` | gesperrt | gesperrt | gesperrt | gesperrt |
| jenseits der Termine („??“) | `AblageHome` | Sequenzdatei | Sequenzdatei | Sequenzdatei | Sequenzdatei |
| Kopfzeile (`HEAD_RUNG`) | `SequenceHeadContent` | ``Sequenzziel`` | ``Leitkompetenzen`` | gesperrt | gesperrt |

Die Kopfzeile lebt im Frontmatter der Sequenzdatei (dieselben Felder wie die
Grid-Spannzellen); `head_entries`/`head_with_entries` sind ihre einzige
Feld-Zuordnung.

**Positionsregel** (nur hier): der oberste linke Baustein einer Einheit ist ihr
``Stundenziel``, die übrigen sind ``Teilziele`` (`goals_from_left`). Wird das
Stundenziel gelöscht oder verschoben, rückt der nächste Baustein nach. Welches
Einheiten-Feld zu welcher Seite gehört, beantwortet allein `unit_entries`.

`compose_ladder` setzt die Leiter aus Einheiten und Ablage zusammen,
`split_ladder` verteilt eine geänderte Leiter zurück. Beim Zurückverteilen wird
je Einheit und Teil (links, rechts, Material, Ideen) verglichen: unveränderte Teile
bleiben wörtlich, wie sie gespeichert sind, und unveränderte Bausteine behalten
ihren gespeicherten Eintragstext. Einträge übersetzt `sequence_ladder_entries`.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from enum import Enum
from pathlib import Path
from typing import Union

from kursplaner.core.domain.day_column import DayColumn
from kursplaner.core.domain.lesson_kinds import KIND_AUSFALL, KIND_HOSPITATION, KIND_LZK, KIND_UNTERRICHT
from kursplaner.core.domain.lesson_yaml_policy import LessonType, lesson_list_entries
from kursplaner.core.domain.sequence_ladder import (
    HEAD_RUNG,
    HEAD_SIDES,
    SIDE_RULES,
    LadderBlock,
    LadderRuleError,
    LadderRung,
    LadderSide,
    SequenceLadder,
    collision_keys,
    locked_message,
)
from kursplaner.core.domain.sequence_ladder_entries import block_from_entry, entry_from_block

IDEEN_HEADING = "Ideen"
"""Überschrift (Ebene 2) des Ideen-Abschnitts im Body einer Einheit."""


class RungKind(str, Enum):
    """Art des Termins einer Sprosse (steuert Speicherort und Markierung)."""

    UNTERRICHT = KIND_UNTERRICHT
    LZK = KIND_LZK
    HOSPITATION = KIND_HOSPITATION
    AUSFALL = KIND_AUSFALL
    OFFEN = "offen"


def rung_kind(day: DayColumn) -> RungKind:
    """Terminart einer Tagesspalte – übersetzt nur `DayColumn.lesson_kind` (dort die Regel)."""
    return RungKind(day.lesson_kind())


@dataclass(frozen=True)
class UnitHome:
    """Sprosse lebt in einer Unterrichts-Einheit."""

    lesson_path: Path


@dataclass(frozen=True)
class MarkerHome:
    """Gesperrte Sprosse (LZK, Hospitation, Ausfall oder Termin ohne eigene Unterrichts-Einheit)."""

    kind: RungKind


@dataclass(frozen=True)
class AblageHome:
    """Sprosse jenseits der Termine; lebt in der Ablage der Sequenzdatei (``number`` ab 1)."""

    number: int


RungHome = Union[UnitHome, MarkerHome, AblageHome]


@dataclass(frozen=True)
class LadderHomes:
    """Zuhause jeder Sprosse: je Termin eines, darüber beliebig viele Ablage-Sprossen."""

    terms: tuple[UnitHome | MarkerHome, ...] = ()

    def home(self, rung: int) -> RungHome:
        """Zuhause der Sprosse *rung* (0 = unten)."""
        return self.terms[rung] if rung < len(self.terms) else AblageHome(rung - len(self.terms) + 1)

    @property
    def locked_rungs(self) -> frozenset[int]:
        """Sprossen, die nichts aufnehmen (alle `MarkerHome`)."""
        return frozenset(index for index, home in enumerate(self.terms) if isinstance(home, MarkerHome))

    @property
    def unit_paths(self) -> tuple[Path, ...]:
        """Einheiten-Dateien in Sprossen-Reihenfolge."""
        return tuple(home.lesson_path for home in self.terms if isinstance(home, UnitHome))


def term_home(day: DayColumn) -> UnitHome | MarkerHome:
    """Zuhause eines einzelnen Termins – **einzige** Regel, ob ein Termin Ziele aufnehmen kann.

    Nur ein Unterrichtstermin mit verlinkter Datei wird `UnitHome`; LZK,
    Hospitation, Ausfall und Termine ohne eigene Unterrichtsdatei werden
    `MarkerHome` ihrer Art. Genutzt von `ladder_homes` und vom Zuordnen einer
    Ablage-Sprosse (`sequence_ladder_assign`).
    """
    link = day.link
    if day.lesson_type() == UNIT_LESSON_TYPE and isinstance(link, Path):
        return UnitHome(link)
    return MarkerHome(rung_kind(day))


_LOCKED_REASONS = {
    RungKind.LZK: "LZK",
    RungKind.HOSPITATION: "Hospitation",
    RungKind.AUSFALL: "Ausfall",
    RungKind.UNTERRICHT: "Termin ohne eigene, lesbare Unterrichtsdatei",
}


def locked_reason(kind: RungKind) -> str:
    """Grund, warum eine Sprosse dieser Art gesperrt ist (Text für `locked_message`); leer bei Ablage."""
    return _LOCKED_REASONS.get(kind, "")


def ladder_homes(term_days: Sequence[DayColumn]) -> LadderHomes:
    """Zuhause je Termin (`sequence_term_days`, chronologisch = Sprossen von unten).

    Je Termin entscheidet `term_home`. Verweisen zwei Termine auf dieselbe Datei,
    ist nur der erste ihr Zuhause (der zweite wird gesperrt), damit kein Inhalt
    doppelt erscheint.
    """
    seen: set[Path] = set()
    terms: list[UnitHome | MarkerHome] = []
    for day in term_days:
        home = term_home(day)
        if isinstance(home, UnitHome):
            if home.lesson_path not in seen:
                seen.add(home.lesson_path)
                terms.append(home)
                continue
            home = MarkerHome(rung_kind(day))
        terms.append(home)
    return LadderHomes(tuple(terms))


@dataclass(frozen=True)
class UnitContent:
    """Leiter-relevanter Inhalt einer Einheit, wie gespeichert (Einträge roh).

    ``material`` steht als letztes Feld, damit positionale Aufrufe ohne Material gültig bleiben.
    """

    stundenziel: str = ""
    teilziele: tuple[str, ...] = ()
    kompetenzen: tuple[str, ...] = ()
    ideen: tuple[str, ...] = ()
    material: tuple[str, ...] = ()


UNIT_LESSON_TYPE: LessonType = "Unterricht"
"""Nur dieser Stundentyp trägt Ziele, Kompetenzen und Leiter-Material (`lesson_yaml_policy`)."""


def unit_content_from_yaml(data: Mapping[str, object], ideen: Sequence[str]) -> UnitContent:
    """Leiter-relevanter Inhalt aus kanonisiertem Lesson-YAML und den ``## Ideen``-Zeilen."""
    return UnitContent(
        stundenziel=str(data.get("Stundenziel", "") or ""),
        teilziele=lesson_list_entries(data, "Teilziele"),
        kompetenzen=lesson_list_entries(data, "Kompetenzen"),
        ideen=tuple(ideen),
        material=lesson_list_entries(data, "Material"),
    )


def unit_ladder_fields(unit: UnitContent) -> dict[str, object]:
    """YAML-Felder, in die die Bausteine einer Einheit geschrieben werden (Gegenstück zum Lesen)."""
    return {
        "Stundenziel": unit.stundenziel,
        "Teilziele": list(unit.teilziele),
        "Kompetenzen": list(unit.kompetenzen),
        "Material": list(unit.material),
    }


def left_entries(unit: UnitContent) -> tuple[str, ...]:
    """Linke Einträge oben → unten: Stundenziel (falls gesetzt), dann Teilziele."""
    ziel = unit.stundenziel.strip()
    return ((ziel,) if ziel else ()) + tuple(unit.teilziele)


def unit_entries(unit: UnitContent, side: LadderSide) -> tuple[str, ...]:
    """Gespeicherte Einträge einer Seite oben → unten – einzige Zuordnung Seite ↔ Einheiten-Feld."""
    if side is LadderSide.INHALT:
        return left_entries(unit)
    return tuple(unit.kompetenzen) if side is LadderSide.PROZESS else tuple(unit.material)


def goals_from_left(entries: Sequence[str]) -> tuple[str, tuple[str, ...]]:
    """Positionsregel: oberster Eintrag = Stundenziel, Rest = Teilziele."""
    return (entries[0], tuple(entries[1:])) if entries else ("", ())


def focus_from_right(entries: Sequence[str]) -> tuple[str, tuple[str, ...]]:
    """Positionsregel rechts: oberster Eintrag = vorrangig geförderte Kompetenz, Rest = weitere.

    Gegenstück zu `goals_from_left`, nur dass rechts beide Rollen in *einem*
    Listenfeld (``Kompetenzen``) stehen und allein die Reihenfolge entscheidet.
    Einzige Stelle der Regel; der Sequenzplan-Export (`build_export_rows`)
    übernimmt nur den ersten Wert. Leere bzw. reine Leerzeichen-Einträge zählen
    nicht als Kompetenz.

    Args:
        entries: Gespeicherte Einträge von ``Kompetenzen`` (oben → unten).

    Returns:
        ``(vorrangig, weitere)``; ``("", ())`` ohne Einträge.

    Example::

        focus_from_right(("[[Mat-KO-2|präsentieren …]]", "[[Mat-KO-3|gehen … ein]]"))
        # -> ("[[Mat-KO-2|präsentieren …]]", ("[[Mat-KO-3|gehen … ein]]",))
    """
    filled = tuple(entry for entry in entries if str(entry).strip())
    return (filled[0], filled[1:]) if filled else ("", ())


def unit_with_entries(unit: UnitContent, side: LadderSide, entries: Sequence[str]) -> UnitContent:
    """Kopie von *unit* mit neuen Einträgen einer Seite (Gegenstück zu `unit_entries`, links per Positionsregel)."""
    if side is LadderSide.INHALT:
        stundenziel, teilziele = goals_from_left(tuple(entries))
        return replace(unit, stundenziel=stundenziel, teilziele=teilziele)
    field_name = "kompetenzen" if side is LadderSide.PROZESS else "material"
    return replace(unit, **{field_name: tuple(entries)})


@dataclass(frozen=True)
class SequenceHeadContent:
    """Inhalt der Kopfzeile, wie im Frontmatter der Sequenzdatei gespeichert (Einträge roh).

    Attributes:
        sequenzziel: ``Sequenzziel`` (leer = nicht gesetzt).
        leitkompetenzen: ``Leitkompetenzen`` (oben → unten).
    """

    sequenzziel: str = ""
    leitkompetenzen: tuple[str, ...] = ()


def head_entries(head: SequenceHeadContent, side: LadderSide) -> tuple[str, ...]:
    """Gespeicherte Einträge einer Kopfzeilen-Seite – einzige Zuordnung Seite ↔ Sequenzdatei-Feld.

    Links das Sequenzziel (ein Eintrag oder keiner), rechts die Leitkompetenzen,
    Material nie (`HEAD_SIDES`).
    """
    if side is LadderSide.INHALT:
        ziel = head.sequenzziel.strip()
        return (ziel,) if ziel else ()
    return tuple(head.leitkompetenzen) if side is LadderSide.PROZESS else ()


def head_with_entries(head: SequenceHeadContent, side: LadderSide, entries: Sequence[str]) -> SequenceHeadContent:
    """Kopie von *head* mit neuen Einträgen einer Seite (Gegenstück zu `head_entries`).

    Links zählt nur der erste Eintrag (die Operationen lassen ohnehin nur ein
    Sequenzziel zu, `sequence_ladder_ops._require_single_goal`).
    """
    if side is LadderSide.INHALT:
        return replace(head, sequenzziel=entries[0] if entries else "")
    if side is LadderSide.PROZESS:
        return replace(head, leitkompetenzen=tuple(entries))
    return head


def _head_problem(head: SequenceHeadContent | None) -> str | None:
    """Warum die Kopfzeile nicht als Bausteine darstellbar ist, sonst ``None`` (dann wird sie gesperrt)."""
    if head is None:
        return "Sequenzziel/Leitkompetenzen der Sequenzdatei nicht lesbar"
    if any("\n" in entry or "\r" in entry for side in HEAD_SIDES for entry in head_entries(head, side)):
        return "mehrzeiliges Sequenzziel oder Leitkompetenz – bitte in den Sequenzfeldern im Hauptfenster bearbeiten"
    return None


def _unrepresentable(unit: UnitContent) -> str | None:
    for side in LadderSide:
        if any("\n" in entry or "\r" in entry for entry in unit_entries(unit, side)):
            return f"mehrzeiliger Eintrag ({SIDE_RULES[side].noun})"
    return None


def _cell_blocks(entries: Sequence[str], side: LadderSide) -> tuple[tuple[LadderBlock, ...], bool]:
    """Bausteine einer Zelle; doppelte Einträge derselben Zelle werden einmal gezeigt (zweiter Wert)."""
    blocks: list[LadderBlock] = []
    keys: set[tuple[str, str]] = set()
    dropped = False
    for entry in entries:
        block = block_from_entry(entry, side)
        own = collision_keys(block)
        if own & keys:
            dropped = True
            continue
        keys |= own
        blocks.append(block)
    return tuple(blocks), dropped


@dataclass(frozen=True)
class ComposedLadder:
    """Zusammengesetzte Leiter und Hinweise (gesperrte oder gekürzte Sprossen)."""

    ladder: SequenceLadder
    notes: tuple[str, ...] = ()


def compose_ladder(
    homes: LadderHomes,
    units: Mapping[Path, UnitContent],
    ablage: SequenceLadder,
    head: SequenceHeadContent | None = SequenceHeadContent(),
) -> ComposedLadder:
    """Leiter aus Einheiten (*units* je Datei), Ablage und Kopfzeile zusammensetzen.

    Eine Einheit, die fehlt (nicht lesbar) oder nicht als Bausteine darstellbar
    ist (mehrzeiliger Eintrag), macht ihre Sprosse gesperrt und erzeugt einen
    Hinweis – sie wird nie umgedeutet und daher auch nie zurückgeschrieben.
    Dasselbe gilt für die Kopfzeile: *head* ``None`` (nicht lesbar) oder ein
    mehrzeiliger Eintrag sperrt sie (`HEAD_RUNG` in ``locked_rungs``).
    """
    rungs: list[LadderRung] = []
    locked = set(homes.locked_rungs)
    notes: list[str] = []
    for index, home in enumerate(homes.terms):
        unit = units.get(home.lesson_path) if isinstance(home, UnitHome) else None
        if isinstance(home, UnitHome) and unit is None:
            notes.append(f"Sprosse {index + 1}: Einheit nicht lesbar – gesperrt.")
        elif unit is not None and (problem := _unrepresentable(unit)):
            notes.append(f"Sprosse {index + 1}: {problem} – bitte im Hauptfenster bearbeiten; gesperrt.")
            unit = None
        if unit is None:
            locked.add(index)
            rungs.append(LadderRung())
            continue
        rung, dropped = LadderRung(ideen=tuple(unit.ideen)), False
        for side in LadderSide:
            blocks, side_dropped = _cell_blocks(unit_entries(unit, side), side)
            rung, dropped = rung.with_blocks(side, blocks), dropped or side_dropped
        if dropped:
            notes.append(f"Sprosse {index + 1}: doppelter Eintrag in der Einheit wird nur einmal gezeigt.")
        rungs.append(rung)
    rungs.extend(ablage.trimmed().rungs)
    head_rung = LadderRung()
    if (problem := _head_problem(head)) is not None:
        notes.append(f"Kopfzeile: {problem}; gesperrt.")
        locked.add(HEAD_RUNG)
    elif head is not None:
        for side in HEAD_SIDES:
            blocks, _dropped = _cell_blocks(head_entries(head, side), side)
            head_rung = head_rung.with_blocks(side, blocks)
    ladder = SequenceLadder(tuple(rungs), frozenset(locked), head_rung)
    return ComposedLadder(ladder.trimmed(), tuple(notes))


@dataclass(frozen=True)
class LadderSplit:
    """Zurückverteilte Leiter: nur geänderte Einheiten (neuer Inhalt), die ganze Ablage und ggf. der Kopf.

    ``head`` ist ``None``, wenn die Kopfzeile unverändert ist (oder nicht mitgegeben wurde).
    """

    units: Mapping[Path, UnitContent]
    ablage: SequenceLadder
    head: SequenceHeadContent | None = None


def _raw_entries(units: Mapping[Path, UnitContent], side: LadderSide) -> dict[LadderBlock, str]:
    """Gespeicherter Eintragstext je (unverändertem) Baustein über alle Einheiten (erster gewinnt)."""
    raw: dict[LadderBlock, str] = {}
    for unit in units.values():
        for entry in unit_entries(unit, side):
            raw.setdefault(block_from_entry(entry, side), entry.strip())
    return raw


def _entries(blocks: Sequence[LadderBlock], raw: Mapping[LadderBlock, str]) -> tuple[str, ...]:
    return tuple(raw.get(block) or entry_from_block(block) for block in blocks)


def _unit_from_rung(
    rung: LadderRung, old: UnitContent, raw: Mapping[LadderSide, Mapping[LadderBlock, str]]
) -> UnitContent:
    """Neuer Inhalt einer Einheit; unveränderte Teile bleiben wörtlich erhalten."""
    new = old
    for side in LadderSide:
        if rung.blocks(side) != _cell_blocks(unit_entries(old, side), side)[0]:
            new = unit_with_entries(new, side, _entries(rung.blocks(side), raw[side]))
    return new if rung.ideen == tuple(old.ideen) else replace(new, ideen=tuple(rung.ideen))


def _head_from_rung(rung: LadderRung, old: SequenceHeadContent) -> SequenceHeadContent:
    """Neuer Kopfinhalt; unveränderte Seiten und Bausteine behalten ihren gespeicherten Text."""
    new = old
    for side in HEAD_SIDES:
        stored = head_entries(old, side)
        if rung.blocks(side) != _cell_blocks(stored, side)[0]:
            raw = {block_from_entry(entry, side): entry.strip() for entry in stored}
            new = head_with_entries(new, side, _entries(rung.blocks(side), raw))
    return new


def split_ladder(
    ladder: SequenceLadder,
    homes: LadderHomes,
    units: Mapping[Path, UnitContent],
    head: SequenceHeadContent | None = None,
) -> LadderSplit:
    """Verteilt *ladder* auf ihre Speicherorte zurück (Gegenstück zu `compose_ladder`).

    Args:
        ladder: Leiter nach einer Operation.
        homes: Dieselben Speicherorte wie beim Zusammensetzen.
        units: Die Einheiten-Inhalte, aus denen zusammengesetzt wurde.
        head: Der Kopfinhalt, aus dem zusammengesetzt wurde; ``None`` = Kopf wird
            nicht zurückverteilt (Aufrufer, die ihn nicht ändern).

    Raises:
        LadderRuleError: Eine gesperrte Sprosse oder die gesperrte Kopfzeile trägt
            geänderten Inhalt (darf nach den Operationen nie vorkommen; Schutz
            gegen stilles Verwerfen).
    """
    raw = {side: _raw_entries(units, side) for side in LadderSide}
    changed: dict[Path, UnitContent] = {}
    for index, home in enumerate(homes.terms):
        rung = ladder.rung(index)
        path = home.lesson_path if isinstance(home, UnitHome) else None
        unit = units.get(path) if path is not None else None
        if path is None or unit is None or ladder.is_locked(index):
            if not rung.is_empty:
                raise LadderRuleError(locked_message(index))
            continue
        new = _unit_from_rung(rung, unit, raw)
        if new != unit:
            changed[path] = new
    ablage = SequenceLadder(tuple(ladder.rung(i) for i in range(len(homes.terms), len(ladder.rungs))))
    new_head = None
    if head is not None and ladder.is_locked(HEAD_RUNG):
        if not ladder.head.is_empty:
            raise LadderRuleError(locked_message(HEAD_RUNG))
    elif head is not None and (candidate := _head_from_rung(ladder.head, head)) != head:
        new_head = candidate
    return LadderSplit(changed, ablage.trimmed(), new_head)
