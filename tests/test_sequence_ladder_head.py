"""Kopfzeile der Sequenzleiter: Sequenzziel und Leitkompetenzen der Sequenzdatei (§37).

Domain-Regeln (ein Sequenzziel, kein Wechsel zwischen Kopf und Sprossen, gesperrtes
Material/Ideen, eigener Eindeutigkeitsbereich) und der Rundweg über die echte
Sequenzdatei (Lesen, Schreiben nur bei Änderung, ein Undo-Schritt).
"""

from __future__ import annotations

import pytest
from sequence_ladder_test_support import make_ladder_env

from kursplaner.core.domain.sequence_ladder import (
    HEAD_RUNG,
    BlockRef,
    LadderBlock,
    LadderRuleError,
    LadderRung,
    LadderSide,
    LadderSlot,
    SequenceLadder,
)
from kursplaner.core.domain.sequence_ladder_homes import (
    LadderHomes,
    SequenceHeadContent,
    compose_ladder,
    split_ladder,
)
from kursplaner.core.domain.sequence_ladder_ops import (
    AddBlock,
    ImportCompetences,
    ImportedCompetence,
    MoveBlock,
    RenameBlock,
    SetIdeas,
    StepBlock,
    apply_ladder_operation,
)

INH, PRO, MAT = LadderSide.INHALT, LadderSide.PROZESS, LadderSide.MATERIAL
HEAD = SequenceLadder(
    (LadderRung((LadderBlock("Ziel 1"),), (LadderBlock("K"),)),),
    head=LadderRung((LadderBlock("Sequenzziel"),), (LadderBlock("L1"), LadderBlock("L2"))),
)


def _apply(op, ladder=HEAD):
    return apply_ladder_operation(ladder, op).ladder


def test_head_takes_one_goal_and_any_number_of_focus_competencies():
    empty = SequenceLadder()
    ladder = _apply(AddBlock(LadderSlot(HEAD_RUNG, INH, 0), "Ziel"), empty)
    assert [b.text for b in ladder.head.inhalt] == ["Ziel"]
    with pytest.raises(LadderRuleError, match="genau ein Sequenzziel"):
        _apply(AddBlock(LadderSlot(HEAD_RUNG, INH, 1), "Zweites"), ladder)
    ladder = _apply(AddBlock(LadderSlot(HEAD_RUNG, PRO, 9), "L3"))
    assert [b.text for b in ladder.head.prozess] == ["L1", "L2", "L3"]


def test_head_takes_no_material_and_no_ideas():
    with pytest.raises(LadderRuleError, match="Kopfzeile"):
        _apply(AddBlock(LadderSlot(HEAD_RUNG, MAT, 0), "AB 1"))
    with pytest.raises(LadderRuleError, match="Kopfzeile"):
        _apply(SetIdeas(HEAD_RUNG, ("Idee",)))


def test_blocks_never_move_between_head_and_rungs():
    with pytest.raises(LadderRuleError, match="Kopfzeile"):
        _apply(MoveBlock(BlockRef(HEAD_RUNG, PRO, "L1"), LadderSlot(0, PRO, 0)))
    with pytest.raises(LadderRuleError, match="Kopfzeile"):
        _apply(MoveBlock(BlockRef(0, PRO, "K"), LadderSlot(HEAD_RUNG, PRO, 0)))


def test_steps_stay_inside_the_head_cell():
    down = _apply(StepBlock(BlockRef(HEAD_RUNG, PRO, "L1"), up=False))
    assert [b.text for b in down.head.prozess] == ["L2", "L1"]
    assert _apply(StepBlock(BlockRef(HEAD_RUNG, PRO, "L1"), up=True)) == HEAD  # oben: bleibt
    assert _apply(StepBlock(BlockRef(HEAD_RUNG, PRO, "L2"), up=False)) == HEAD  # unten: nicht in Sprossen
    top_rung = _apply(StepBlock(BlockRef(0, INH, "Ziel 1"), up=True))
    assert top_rung.head == HEAD.head  # Sprossen-Baustein wandert nie in den Kopf


def test_head_is_its_own_uniqueness_scope():
    same_as_rung = _apply(RenameBlock(BlockRef(HEAD_RUNG, INH, "Sequenzziel"), "Ziel 1"))
    assert same_as_rung.head.inhalt[0].text == "Ziel 1"  # darf wie ein Stundenziel heißen
    with pytest.raises(LadderRuleError):
        _apply(AddBlock(LadderSlot(HEAD_RUNG, PRO, 0), "l1"))  # im Kopf aber eindeutig


def test_network_import_never_reaches_the_head():
    item = ImportedCompetence("Mat-KO-2", "präsentieren", PRO)
    ladder = _apply(ImportCompetences((item,)))
    assert ladder.head == HEAD.head
    assert [b.kompetenz_id for b in ladder.rung(1).prozess] == ["Mat-KO-2"]


def test_compose_and_split_round_trip_keeps_stored_entries():
    head = SequenceHeadContent("Ziel", ("[[Mat-KO-2|präsentieren]]", "frei"))
    composed = compose_ladder(LadderHomes(), {}, SequenceLadder(), head).ladder
    assert composed.head.inhalt == (LadderBlock("Ziel"),)
    assert composed.head.prozess == (LadderBlock("präsentieren", "Mat-KO-2"), LadderBlock("frei"))
    assert split_ladder(composed, LadderHomes(), {}, head).head is None  # unverändert: nichts schreiben
    renamed = _apply(RenameBlock(BlockRef(HEAD_RUNG, PRO, "frei"), "neu"), composed)
    assert split_ladder(renamed, LadderHomes(), {}, head).head == SequenceHeadContent(
        "Ziel", ("[[Mat-KO-2|präsentieren]]", "neu")
    )
    removed = _apply(RenameBlock(BlockRef(HEAD_RUNG, INH, "Ziel"), "Anders"), composed)
    assert split_ladder(removed, LadderHomes(), {}, head).head.sequenzziel == "Anders"


@pytest.mark.parametrize("head", [None, SequenceHeadContent("zwei\nZeilen")])
def test_unreadable_or_multiline_head_is_locked_with_a_note(head):
    composed = compose_ladder(LadderHomes(), {}, SequenceLadder(), head)
    assert composed.ladder.is_locked(HEAD_RUNG) and composed.ladder.head.is_empty
    assert any(note.startswith("Kopfzeile:") for note in composed.notes)
    with pytest.raises(LadderRuleError, match="Kopfzeile"):
        _apply(AddBlock(LadderSlot(HEAD_RUNG, PRO, 0), "L"), composed.ladder)


def test_head_edits_write_the_sequence_frontmatter_as_one_undo_step(tmp_path):
    env = make_ladder_env(tmp_path, "U")
    env.sequence_repo.write_goal_and_focus_competencies(
        sequence_path=env.sequence_path, sequenzziel="Brüche vergleichen", leitkompetenzen=("modellieren",)
    )
    before = env.sequence_path.read_text(encoding="utf-8")
    view = env.view()
    assert [b.text for b in view.ladder.head.inhalt] == ["Brüche vergleichen"]

    result = env.execute(AddBlock(LadderSlot(HEAD_RUNG, PRO, 9), "argumentieren"))

    assert result.applied and result.written == (env.sequence_path,)
    assert env.sequence_repo.read_goal_and_focus_competencies(env.sequence_path) == (
        "Brüche vergleichen",
        ("modellieren", "argumentieren"),
    )
    assert len(env.history.undo_stack) == 1
    env.history.undo()
    assert env.sequence_path.read_text(encoding="utf-8") == before


def test_unit_edits_do_not_touch_the_sequence_file(tmp_path):
    env = make_ladder_env(tmp_path, "U")
    env.sequence_repo.write_goal_and_focus_competencies(
        sequence_path=env.sequence_path, sequenzziel="Ziel", leitkompetenzen=()
    )
    before = env.sequence_path.read_text(encoding="utf-8")
    result = env.execute(AddBlock(LadderSlot(0, INH, 0), "Stundenziel"))
    assert result.applied and env.sequence_path not in result.written
    assert env.sequence_path.read_text(encoding="utf-8") == before
