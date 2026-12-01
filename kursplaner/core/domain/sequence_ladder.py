"""Sequenzleiter: reines Modell und Regeln (kein Dateizugriff, keine GUI).

Eine Leiter besteht aus Sprossen (Index 0 = unterste Sprosse = erste Einheit
der Sequenz). Jede Sprosse hat drei Bausteinseiten – inhaltsbezogen links,
prozessbezogen rechts, Material über dem Ideenfeld – und das Ideenfeld. Innerhalb
einer Zelle ist Index 0 der oberste Baustein.

Was eine Seite ausmacht, steht allein in der Regeltabelle `SIDE_RULES`
(Speicherfeld der Sprosse, Eindeutigkeitsbereich, Nomen für Meldungen und die
Formulierung ihrer Netz-Bausteine – Infinitiv links, Satzform rechts, keine beim
Material). Der Baustein-Text ist innerhalb seines
Eindeutigkeitsbereichs Schlüssel (verglichen nach Trimmen und ohne
Groß-/Kleinschreibung, `block_key`): links (Stunden-/Teilziele) über die ganze
Spalte, rechts (geförderte Kompetenzen) und beim Material nur innerhalb einer
Sprosse – dieselbe Prozesskompetenz oder dasselbe Material darf in mehreren
Sprossen stehen. Ein Baustein wird daher über `BlockRef` (Sprosse, Seite, Text)
angesprochen. Bausteine aus dem Kompetenznetz (nur Inhalt/Prozess) tragen
zusätzlich die Kompetenz-ID; ihr Text ist der frei bearbeitbare Alias
(``[[ID|Alias]]``). Eindeutig sein muss nur der Text – dieselbe Kompetenz darf
mehrfach vorkommen, wenn sie jeweils anders formuliert ist
(`sequence_ladder_alias`).

Gesperrte Sprossen (`SequenceLadder.locked_rungs`, z. B. LZK/Hospitation/Ausfall)
nehmen keine Bausteine und keine Ideen auf; die Sperre wird aus den Terminen
abgeleitet und nie gespeichert (`sequence_ladder_homes`). Bausteine, die schon
vor der Eindeutigkeitsregel doppelt standen, meldet `duplicate_groups`.

Über allen Sprossen liegt die **Kopfzeile** der Sequenz (`HEAD_RUNG`,
`SequenceLadder.head`): links das Sequenzziel (höchstens ein Baustein), rechts
die Leitkompetenzen; Material und Ideen nimmt sie nicht auf (`side_locked`).
Sie ist ein eigener Eindeutigkeitsbereich, und Bausteine wechseln nie zwischen
Kopf und Sprossen (nur kopieren).
Siehe `docs/ARCHITEKTUR_KERN.md` §37.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from enum import Enum

from kursplaner.core.domain.list_cell_text import list_entry_violation


class LadderSide(str, Enum):
    """Bausteinseite einer Sprosse; der Wert ist das Label im Dateiformat der Ablage."""

    INHALT = "Inhalt"
    PROZESS = "Prozess"
    MATERIAL = "Material"


class NetworkWording(str, Enum):
    """Sprachliche Variante einer Netz-Kompetenz, die eine Seite trägt (Schema-Invariante 18).

    ``TITLE`` ist die Satzform des Netz-Titels („stellen Brüche dar“, passt hinter
    „Die SuS …“), ``INFINITIVE`` das Feld ``titel_infinitiv`` („Brüche darstellen“,
    passt hinter „Die SuS können …“/„Ich kann …“). Welche Seite welche trägt, steht
    allein in `SIDE_RULES`; den Text liefert `competence_wording.CompetenceWording`.
    """

    TITLE = "titel"
    INFINITIVE = "infinitiv"


@dataclass(frozen=True)
class SideRules:
    """Regeln einer Bausteinseite (eine Zeile von `SIDE_RULES`).

    Attributes:
        field: Attribut von `LadderRung`, das die Bausteine der Seite hält.
        per_rung: Eindeutigkeit je Sprosse (``True``) oder über die ganze Spalte.
        noun: Was ein Baustein dieser Seite für die Nutzerin ist (Meldungen).
        wording: Formulierung, in der Netz-Bausteine auf dieser Seite stehen;
            ``None`` = die Seite nimmt keine Netz-Bausteine auf.
        lead_noun: Rolle des obersten Bausteins einer Unterrichts-Sprosse
            (Positionsregel: `goals_from_left` bzw. `focus_from_right` in
            `sequence_ladder_homes`); er wird hervorgehoben und allein im
            Sequenzplan exportiert. ``None`` = kein Kopfbaustein (Material).
    """

    field: str
    per_rung: bool
    noun: str
    wording: NetworkWording | None = None
    lead_noun: str | None = None

    @property
    def network(self) -> bool:
        """Die Seite nimmt Netz-Bausteine (``[[ID|Text]]``) auf – genau dann, wenn sie eine Formulierung hat."""
        return self.wording is not None


SIDE_RULES: dict[LadderSide, SideRules] = {
    LadderSide.INHALT: SideRules(
        "inhalt", per_rung=False, noun="Lernziel", wording=NetworkWording.INFINITIVE, lead_noun="Stundenziel"
    ),
    LadderSide.PROZESS: SideRules(
        "prozess",
        per_rung=True,
        noun="Kompetenz",
        wording=NetworkWording.TITLE,
        lead_noun="vorrangig geförderte Kompetenz",
    ),
    LadderSide.MATERIAL: SideRules("material", per_rung=True, noun="Material"),
}
"""Einzige Tabelle der Seitenregeln; alle Abfragen unten und in den Nachbarmodulen lesen sie."""

COMPETENCE_SIDES: tuple[LadderSide, ...] = tuple(side for side, rules in SIDE_RULES.items() if rules.network)
"""Seiten, die Kompetenzen aus dem Netz aufnehmen (Inhalt, Prozess) – Ziel von Import und Bereichswahl."""


class LadderRuleError(ValueError):
    """Eine Leiter-Operation verletzt eine fachliche Regel; der Text ist nutzerlesbar."""


@dataclass(frozen=True)
class LadderBlock:
    """Ein Baustein.

    Attributes:
        text: Beschreibung und Primärschlüssel (einzeilig); bei Netz-Bausteinen
            der bearbeitbare Alias, der vom Netztitel abweichen darf.
        kompetenz_id: ID der Kompetenz im Netz (z. B. ``"Mat-RF-14"``) oder
            ``None`` für einen eigenen Baustein.
    """

    text: str
    kompetenz_id: str | None = None

    @property
    def is_network(self) -> bool:
        """``True`` für Bausteine aus dem Kompetenznetz (Originaltitel über die ID nachschlagbar)."""
        return self.kompetenz_id is not None


@dataclass(frozen=True)
class LadderRung:
    """Eine Sprosse: Bausteine je Seite (oben → unten) und die Zeilen des Ideenfelds.

    ``material`` steht als letztes Feld, damit ``LadderRung(inhalt, prozess, ideen)`` gültig bleibt.
    """

    inhalt: tuple[LadderBlock, ...] = ()
    prozess: tuple[LadderBlock, ...] = ()
    ideen: tuple[str, ...] = ()
    material: tuple[LadderBlock, ...] = ()

    def blocks(self, side: LadderSide) -> tuple[LadderBlock, ...]:
        """Bausteine einer Seite (Feld aus `SIDE_RULES`)."""
        return getattr(self, SIDE_RULES[side].field)

    def with_blocks(self, side: LadderSide, blocks: tuple[LadderBlock, ...]) -> LadderRung:
        """Kopie mit neuen Bausteinen auf einer Seite."""
        return replace(self, **{SIDE_RULES[side].field: tuple(blocks)})

    @property
    def is_empty(self) -> bool:
        """Keine Bausteine und kein nicht-leerer Ideentext."""
        return not any(self.blocks(side) for side in LadderSide) and not any(line.strip() for line in self.ideen)


@dataclass(frozen=True)
class LadderSlot:
    """Position: Sprosse (0 = unten), Spalte und Index in der Zelle (0 = oben)."""

    rung: int
    side: LadderSide
    index: int


@dataclass(frozen=True)
class BlockRef:
    """Verweis auf einen Baustein: Sprosse, Spalte und Text (innerhalb der Zelle eindeutig)."""

    rung: int
    side: LadderSide
    text: str


def block_key(text: str) -> str:
    """Vergleichsschlüssel eines Baustein-Texts: getrimmt, ohne Groß-/Kleinschreibung."""
    return str(text).strip().casefold()


def collision_keys(block: LadderBlock) -> frozenset[tuple[str, str]]:
    """Schlüssel, über die zwei Bausteine im selben Bereich kollidieren – die einzige Stelle dieser Regel.

    Nur der Text (`block_key`) zählt, bei Netz-Bausteinen also der bearbeitbare
    Alias, nicht die Kompetenz-ID: dieselbe Kompetenz darf in einem Bereich
    mehrfach stehen, solange sie jeweils anders formuliert ist (Wunsch der
    Nutzerin, z. B. zwei Stundenziele zu K-31 mit unterschiedlichem Schwerpunkt).
    Zweimal unverändert übernommen kollidiert sie weiterhin, weil der Alias
    dann gleich ist. Als Menge geliefert, damit `duplicate_groups` und
    `SequenceLadder.conflict` unabhängig von der Zahl der Schlüssel bleiben.
    """
    return frozenset({("text", block_key(block.text))})


HEAD_RUNG = -1
"""Index der Kopfzeile (Sequenzziel, Leitkompetenzen); liegt nie in `SequenceLadder.rungs`."""

HEAD_SIDES: tuple[LadderSide, ...] = (LadderSide.INHALT, LadderSide.PROZESS)
"""Seiten, die die Kopfzeile aufnimmt: links das Sequenzziel, rechts die Leitkompetenzen."""

HEAD_NAME = "Kopfzeile"
"""Name der Kopfzeile in Meldungen (`rung_name`)."""


def rung_name(rung: int) -> str:
    """Name einer Sprosse in Meldungen: ``"Kopfzeile"`` oder ``"Sprosse <n>"`` (1-basiert)."""
    return HEAD_NAME if rung == HEAD_RUNG else f"Sprosse {rung + 1}"


def uniqueness_scope(side: LadderSide, rung: int) -> tuple[object, ...]:
    """Eindeutigkeitsbereich eines Bausteins (aus `SIDE_RULES`, sonst nirgends abgefragt).

    Links (Stunden-/Teilziele) ist die ganze Spalte ein Bereich, rechts
    (geförderte Kompetenzen, die oberste vorrangig) und beim Material jede Sprosse für sich.
    Die Kopfzeile ist je Seite ein eigener Bereich (das Sequenzziel kollidiert nie
    mit Stundenzielen). Zwei Bausteine kollidieren genau dann, wenn ihr Bereich
    gleich ist und ihre Texte übereinstimmen (`collision_keys`).
    """
    if rung == HEAD_RUNG or SIDE_RULES[side].per_rung:
        return (side, rung)
    return (side,)


@dataclass(frozen=True)
class SequenceLadder:
    """Die ganze Leiter; unveränderlich, Operationen liefern neue Leitern.

    Attributes:
        rungs: Sprossen von unten nach oben.
        locked_rungs: Indizes gesperrter Sprossen (keine Bausteine, keine Ideen);
            darf `HEAD_RUNG` enthalten (Kopfzeile nicht darstellbar).
        head: Kopfzeile (`HEAD_RUNG`): Sequenzziel links, Leitkompetenzen rechts.
    """

    rungs: tuple[LadderRung, ...] = ()
    locked_rungs: frozenset[int] = field(default_factory=frozenset)
    head: LadderRung = LadderRung()

    def rung(self, index: int) -> LadderRung:
        """Sprosse *index* (`HEAD_RUNG` = Kopfzeile); jenseits der gespeicherten Sprossen eine leere."""
        if index == HEAD_RUNG:
            return self.head
        return self.rungs[index] if 0 <= index < len(self.rungs) else LadderRung()

    def is_locked(self, index: int) -> bool:
        """``True``, wenn Sprosse *index* gesperrt ist."""
        return index in self.locked_rungs

    def side_locked(self, index: int, side: LadderSide) -> bool:
        """Ob die Zelle *side* der Sprosse *index* nichts aufnimmt – einzige Sperrregel je Zelle.

        Gesperrt sind alle Zellen gesperrter Sprossen und in der Kopfzeile die
        Seiten außerhalb von `HEAD_SIDES` (Material; die Ideen prüft `SetIdeas`
        über dieselbe Regel mit `LadderSide.MATERIAL`).

        Args:
            index: Sprosse (`HEAD_RUNG` = Kopfzeile).
            side: Seite der Zelle.
        """
        return self.is_locked(index) or (index == HEAD_RUNG and side not in HEAD_SIDES)

    def indexed_rungs(self) -> tuple[tuple[int, LadderRung], ...]:
        """Kopfzeile und alle Sprossen mit Index – Grundlage der Eindeutigkeitsprüfungen."""
        return ((HEAD_RUNG, self.head), *enumerate(self.rungs))

    def with_rung(self, index: int, rung: LadderRung) -> SequenceLadder:
        """Kopie mit ersetzter Sprosse (`HEAD_RUNG` = Kopfzeile); fehlende Sprossen darunter werden leer ergänzt."""
        if index == HEAD_RUNG:
            return replace(self, head=rung)
        if index < 0:
            raise LadderRuleError("Unter der ersten Sprosse gibt es keine Sprosse.")
        rungs = list(self.rungs) + [LadderRung()] * max(0, index + 1 - len(self.rungs))
        rungs[index] = rung
        return replace(self, rungs=tuple(rungs))

    def find(self, ref: BlockRef) -> tuple[LadderSlot, LadderBlock] | None:
        """Position und Baustein zu *ref* (Textvergleich über `block_key`), sonst ``None``."""
        key = block_key(ref.text)
        for index, block in enumerate(self.rung(ref.rung).blocks(ref.side)):
            if block_key(block.text) == key:
                return LadderSlot(ref.rung, ref.side, index), block
        return None

    def ref_at(self, slot: LadderSlot) -> BlockRef | None:
        """Verweis auf den Baustein an *slot*, ``None`` wenn dort keiner liegt."""
        blocks = self.rung(slot.rung).blocks(slot.side)
        return BlockRef(slot.rung, slot.side, blocks[slot.index].text) if 0 <= slot.index < len(blocks) else None

    def conflict(
        self,
        side: LadderSide,
        rung: int,
        text: str,
        *,
        ignore: BlockRef | None = None,
    ) -> LadderBlock | None:
        """Baustein, mit dem ein Baustein mit *text* an Sprosse *rung* kollidieren würde.

        Die Kompetenz-ID spielt keine Rolle (`collision_keys`), daher nimmt die
        Abfrage nur den Text.

        Args:
            side: Spalte des geprüften Bausteins.
            rung: Zielsprosse des geprüften Bausteins.
            text: Sein Text (bei Netz-Bausteinen der Alias).
            ignore: Baustein, der nicht zählt (der verschobene/umbenannte selbst).
        """
        scope, wanted = uniqueness_scope(side, rung), collision_keys(LadderBlock(text))
        ignored = (ignore.rung, ignore.side, block_key(ignore.text)) if ignore is not None else None
        for rung_index, other in self.indexed_rungs():
            if uniqueness_scope(side, rung_index) != scope:
                continue
            for block in other.blocks(side):
                if (rung_index, side, block_key(block.text)) == ignored:
                    continue
                if wanted & collision_keys(block):
                    return block
        return None

    def highest_occupied(self, side: LadderSide) -> int:
        """Index der höchsten Sprosse mit Bausteinen in *side*, ``-1`` wenn keine."""
        return max((index for index, rung in enumerate(self.rungs) if rung.blocks(side)), default=-1)

    def duplicate_groups(self) -> tuple[tuple[BlockRef, ...], ...]:
        """Gruppen von Bausteinen, die in ihrem Eindeutigkeitsbereich miteinander kollidieren.

        Neue Kollisionen verhindern die Operationen; diese Abfrage findet den
        Altbestand (z. B. dasselbe Lernziel in zwei Einheiten), damit er markiert
        werden kann. Eine Gruppe ist zusammenhängend: zwei Bausteine gehören
        dazu, wenn sie – auch über einen dritten hinweg – einen Kollisionsschlüssel
        (`collision_keys`) im selben Bereich teilen. Reihenfolge: unten → oben.
        """
        by_key: dict[tuple[object, ...], list[BlockRef]] = {}
        keys_of: dict[BlockRef, set[tuple[object, ...]]] = {}
        for index, rung in self.indexed_rungs():
            for side in LadderSide:
                scope = uniqueness_scope(side, index)
                for block in rung.blocks(side):
                    ref = BlockRef(index, side, block.text)
                    keys_of[ref] = {(scope, key) for key in collision_keys(block)}
                    for key in keys_of[ref]:
                        by_key.setdefault(key, []).append(ref)
        groups: list[tuple[BlockRef, ...]] = []
        seen: set[BlockRef] = set()
        for start in keys_of:
            if start in seen:
                continue
            group, todo = [], [start]
            while todo:
                ref = todo.pop()
                if ref in seen:
                    continue
                seen.add(ref)
                group.append(ref)
                todo.extend(other for key in keys_of[ref] for other in by_key[key])
            if len(group) > 1:
                groups.append(tuple(sorted(group, key=lambda r: r.rung)))
        return tuple(groups)

    def without_rung(self, index: int) -> SequenceLadder:
        """Kopie ohne Sprosse *index*; die Sprossen darüber rücken eine Stufe nach unten.

        Gesperrte Indizes oberhalb rücken mit, der entfernte Index entfällt. Genutzt,
        wenn eine Ablage-Sprosse einer Einheit zugeordnet wird (`sequence_ladder_assign`).
        """
        if not 0 <= index < len(self.rungs):
            return self
        rungs = self.rungs[:index] + self.rungs[index + 1 :]
        locked = frozenset(i - 1 if i > index else i for i in self.locked_rungs if i != index)
        return replace(self, rungs=rungs, locked_rungs=locked)

    def trimmed(self) -> SequenceLadder:
        """Kopie ohne leere Sprossen am oberen Ende (werden nicht gespeichert)."""
        rungs = list(self.rungs)
        while rungs and rungs[-1].is_empty:
            rungs.pop()
        return replace(self, rungs=tuple(rungs))

    @property
    def is_empty(self) -> bool:
        """Keine Sprosse trägt Inhalt."""
        return all(rung.is_empty for rung in self.rungs)


def conflict_message(block: LadderBlock, side: LadderSide) -> str:
    """Nutzerlesbare Meldung zu einer Kollision im Eindeutigkeitsbereich von *side*."""
    where = "in dieser Sprosse" if SIDE_RULES[side].per_rung else "in dieser Spalte"
    return f"Es gibt {where} bereits einen Baustein „{block.text}“."


def locked_message(rung: int, reason: str = "") -> str:
    """Nutzerlesbare Meldung: Sprosse *rung* (0-basiert) ist gesperrt.

    Args:
        rung: Index der Sprosse (0 = unten, `HEAD_RUNG` = Kopfzeile).
        reason: Tatsächlicher Grund (`sequence_ladder_homes.locked_reason`); ohne ihn
            werden alle möglichen Gründe genannt (Aufrufer, die die Terminart nicht kennen).
    """
    if rung == HEAD_RUNG:
        return f"{HEAD_NAME}: {reason or HEAD_LOCKED_REASON}."
    why = reason or "LZK, Hospitation, Ausfall oder Termin ohne eigene, lesbare Unterrichtsdatei"
    return f"{rung_name(rung)} nimmt keine Bausteine oder Ideen auf ({why})."


HEAD_LOCKED_REASON = "nimmt nur das Sequenzziel (links) und Leitkompetenzen (rechts) auf, kein Material und keine Ideen"
"""Standardgrund, wenn eine Aktion in der Kopfzeile eine gesperrte Zelle trifft."""


def block_text_error(
    text: str, ladder: SequenceLadder, *, side: LadderSide, rung: int, ignore: BlockRef | None = None
) -> str | None:
    """Prüft den Text eines eigenen Bausteins; liefert eine Fehlermeldung oder ``None``.

    Regeln: nicht leer, einzeilig, auf Netz-Seiten (`SIDE_RULES`) nicht mit ``[[``
    beginnend (dort im Dateiformat für Netz-Bausteine reserviert; Material darf ein
    Wiki-Link sein), erfüllt den Listenvertrag der Einheiten-Felder
    (`list_cell_text.list_entry_violation`, z. B. nicht nur Striche) und ist in seinem
    Eindeutigkeitsbereich (`uniqueness_scope`) eindeutig.

    Args:
        text: Gewünschter Text.
        ladder: Aktuelle Leiter.
        side: Seite, auf der der Baustein liegen soll.
        rung: Sprosse, in der der Baustein liegen soll.
        ignore: Baustein, der beim Eindeutigkeitsvergleich nicht zählt
            (der umzubenennende Baustein selbst).
    """
    stripped = str(text).strip()
    if not stripped:
        return "Der Baustein braucht eine Beschreibung."
    if "\n" in stripped or "\r" in stripped:
        return "Die Beschreibung muss einzeilig sein."
    if SIDE_RULES[side].network and stripped.startswith("[["):
        return "Eigene Bausteine dürfen nicht mit „[[“ beginnen (reserviert für Kompetenzen aus dem Netz)."
    violation = list_entry_violation(stripped)
    if violation:
        return violation
    found = ladder.conflict(side, rung, stripped, ignore=ignore)
    return conflict_message(found, side) if found is not None else None
