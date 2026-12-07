"""Leiter ↔ Board: Reihenfolge, Beschriftung, Farbtöne, Blasen, Spaltensperre (ohne Tk)."""

from __future__ import annotations

from pathlib import Path

from bw_gui.widgets.card_board import BoardCell, BoardSlot, CardTone

from kursplaner.adapters.gui.lesson_kind_tints import LESSON_KIND_TINTS
from kursplaner.adapters.gui.sequence_ladder_board_mapping import (
    ASSIGN_ACTION_TEXT,
    HEAD_ROW_KEY,
    LANE_IDEEN,
    LANE_INHALT,
    LANE_PROZESS,
    block_ref,
    board_rows,
    can_drop,
    card_key,
    drop_move,
    initial_cursor,
    ladder_slot,
    rung_index,
    rung_key,
    term_label,
    view_hints,
)
from kursplaner.core.domain.competence_wording import CompetenceWording
from kursplaner.core.domain.sequence_ladder import (
    HEAD_RUNG,
    BlockRef,
    LadderBlock,
    LadderRung,
    LadderSide,
    LadderSlot,
    SequenceLadder,
)
from kursplaner.core.usecases.load_sequence_ladder_usecase import RungInfo, RungKind, SequenceLadderView

LADDER = SequenceLadder(
    (
        LadderRung((LadderBlock("A"),), (LadderBlock("Netz", "Mat-PL-1"),), ("Idee 1", "Idee 2")),
        LadderRung((LadderBlock("B"),)),
    )
)


def _view(ladder=LADDER):
    rungs = (
        RungInfo("Mo 02.11.", RungKind.UNTERRICHT),
        RungInfo("Di 03.11.", RungKind.LZK),
        RungInfo("??", RungKind.OFFEN),
    )
    return SequenceLadderView(Path("x.md"), "Brüche", ladder, rungs)


def test_rows_run_top_down_with_dates_kinds_and_tints():
    head, *rows = board_rows(_view())
    assert head.key == HEAD_ROW_KEY  # Kopfzeile immer zuoberst
    assert [row.key for row in rows] == [rung_key(2), rung_key(1), rung_key(0)]
    assert rows[1].label == "Sprosse 2\nDi 03.11. · LZK"
    lzk = LESSON_KIND_TINTS["lzk"]
    assert (rows[1].tint.color_tint, rows[1].tint.degree) == (lzk.color_tint, lzk.degree)
    assert rows[0].label == "Sprosse 3\n??" and rows[0].tint is None


def test_row_label_shows_the_lesson_file_code_below_the_date():
    rungs = (RungInfo("Mo 02.11.", RungKind.UNTERRICHT, 4, "md38md"), RungInfo("??", RungKind.OFFEN))
    *_, bottom = board_rows(SequenceLadderView(Path("x.md"), "Brüche", LADDER, rungs))
    assert bottom.label == "Sprosse 1\nMo 02.11.\nmd38md"


A = card_key(BlockRef(0, LadderSide.INHALT, "A"))
NETZ = card_key(BlockRef(0, LadderSide.PROZESS, "Netz"))


def test_cards_key_a_block_ref_and_show_the_competence_code_as_badge():
    bottom = board_rows(_view())[-1]
    assert [(c.key, c.text, c.badge) for c in bottom.cards[LANE_PROZESS]] == [(NETZ, "Netz", "Mat-PL-1")]
    assert [c.key for c in bottom.cards[LANE_INHALT]] == [A]
    assert bottom.texts[LANE_IDEEN] == "Idee 1\nIdee 2"


def test_original_appears_as_note_only_under_an_edited_network_block():
    blocks = (LadderBlock("Netz", "Mat-PL-1"), LadderBlock("Netz bearbeitet", "Mat-PL-2"))
    ladder = SequenceLadder((LadderRung(prozess=blocks),))
    originals = {
        "Mat-PL-1": CompetenceWording("Mat-PL-1", "Netz", "Netz knüpfen"),
        "Mat-PL-2": CompetenceWording("Mat-PL-2", "Netz Original", "Netz original knüpfen"),
    }
    view = SequenceLadderView(Path("x.md"), "Brüche", ladder, _view().rungs, originals=originals)
    cards = board_rows(view)[-1].cards[LANE_PROZESS]
    assert [(c.text, c.note) for c in cards] == [("Netz", None), ("Netz bearbeitet", "Netz Original")]
    assert board_rows(_view())[-1].cards[LANE_PROZESS][0].note is None  # ohne bekanntes Original keine Notiz


def test_note_shows_the_original_of_the_cards_own_column():
    wording = CompetenceWording("Mat-PL-1", "stellen Brüche dar", "Brüche darstellen")
    ladder = SequenceLadder((LadderRung(inhalt=(LadderBlock("stellen Brüche dar", "Mat-PL-1"),)),))
    view = SequenceLadderView(Path("x.md"), "Brüche", ladder, _view().rungs, originals={"Mat-PL-1": wording})
    card = board_rows(view)[-1].cards[LANE_INHALT][0]
    assert card.note == "Brüche darstellen"  # Satzform links ist ein Alias: Lernziel-Form darunter


def test_card_key_round_trips_texts_with_separators_of_other_kinds():
    ref = BlockRef(3, LadderSide.PROZESS, "a | b: c")
    assert block_ref(card_key(ref)) == ref


def test_drop_only_into_the_blocks_own_column():
    assert can_drop(LADDER, A, BoardSlot(rung_key(1), LANE_INHALT, 0))
    assert not can_drop(LADDER, A, BoardSlot(rung_key(1), LANE_PROZESS, 0))
    assert not can_drop(LADDER, NETZ, BoardSlot(rung_key(0), LANE_IDEEN, 0))


def test_no_drop_line_where_the_right_rung_already_holds_the_block():
    ladder = LADDER.with_rung(1, LadderRung((LadderBlock("B"),), (LadderBlock("Netz", "Mat-PL-1"),)))
    assert not can_drop(ladder, NETZ, BoardSlot(rung_key(1), LANE_PROZESS, 0))
    assert can_drop(ladder, NETZ, BoardSlot(rung_key(2), LANE_PROZESS, 0))
    assert can_drop(ladder, NETZ, BoardSlot(rung_key(0), LANE_PROZESS, 0))


def test_drop_index_counts_the_dragged_card_only_below_it_in_its_own_cell():
    """Board zählt die gezogene Karte mit, `MoveBlock` nicht (Index nach dem Herausnehmen)."""
    ladder = LADDER.with_rung(0, LadderRung((LadderBlock("A"), LadderBlock("B"), LadderBlock("C"))))
    ref = BlockRef(0, LadderSide.INHALT, "A")

    def target(row, index):
        return drop_move(ladder, card_key(ref), BoardSlot(rung_key(row), LANE_INHALT, index)).target

    assert target(0, 0) == LadderSlot(0, LadderSide.INHALT, 0)  # über sich selbst: bleibt
    assert target(0, 1) == LadderSlot(0, LadderSide.INHALT, 0)  # unter sich selbst: bleibt
    assert target(0, 2) == LadderSlot(0, LadderSide.INHALT, 1)  # zwischen B und C
    assert target(0, 3) == LadderSlot(0, LadderSide.INHALT, 2)  # ans Ende
    assert target(1, 1) == LadderSlot(1, LadderSide.INHALT, 1)  # andere Sprosse: unverändert
    below = drop_move(ladder, card_key(BlockRef(0, LadderSide.INHALT, "C")), BoardSlot(rung_key(0), LANE_INHALT, 1))
    assert below.target == LadderSlot(0, LadderSide.INHALT, 1)  # nach oben: unverändert


def test_slot_translation_and_initial_cursor():
    assert ladder_slot(BoardSlot(rung_key(4), LANE_PROZESS, 2)) == LadderSlot(4, LadderSide.PROZESS, 2)
    assert initial_cursor(LADDER) == A
    assert initial_cursor(SequenceLadder()) == BoardCell(rung_key(0), LANE_INHALT)


def test_locked_rungs_become_locked_rows_and_take_no_drop():
    ladder = SequenceLadder(LADDER.rungs[:1], frozenset({1}))
    _head, *rows = board_rows(_view(ladder))
    assert [row.locked for row in rows] == [False, True, False]
    assert not can_drop(ladder, A, BoardSlot(rung_key(1), LANE_INHALT, 0))
    assert can_drop(ladder, A, BoardSlot(rung_key(2), LANE_INHALT, 0))


def test_top_block_of_each_lead_side_of_a_unit_rung_is_emphasised_only_there():
    prozess = (LadderBlock("Netz", "Mat-PL-1"), LadderBlock("Weitere"))
    ladder = LADDER.with_rung(0, LadderRung((LadderBlock("A"), LadderBlock("A2")), prozess))
    ladder = ladder.with_rung(2, LadderRung((LadderBlock("Ablage"),), (LadderBlock("Ablage K"),)))
    rows = {row.key: row for row in board_rows(_view(ladder))}
    unit = rows[rung_key(0)]
    assert [c.tone for c in unit.cards[LANE_INHALT]] == [CardTone.EMPHASIS, CardTone.NORMAL]  # Stundenziel
    assert [c.tone for c in unit.cards[LANE_PROZESS]] == [CardTone.EMPHASIS, CardTone.NORMAL]  # vorrangig
    ablage = rows[rung_key(2)]
    assert [c.tone for c in ablage.cards[LANE_INHALT]] == [CardTone.NORMAL]  # Ablage: kein Stundenziel
    assert [c.tone for c in ablage.cards[LANE_PROZESS]] == [CardTone.NORMAL]  # … und keine vorrangige Kompetenz


def test_legacy_duplicates_get_the_warning_tone_and_a_hint():
    ladder = LADDER.with_rung(2, LadderRung((LadderBlock("a"),)))
    group = (BlockRef(0, LadderSide.INHALT, "A"), BlockRef(2, LadderSide.INHALT, "a"))
    view = SequenceLadderView(
        Path("x.md"), "Brüche", ladder, _view().rungs, notes=("Sprosse 9: Hinweis",), duplicates=(group,)
    )
    rows = {row.key: row for row in board_rows(view)}
    assert rows[rung_key(0)].cards[LANE_INHALT][0].tone is CardTone.WARNING
    assert view_hints(view) == (
        "Sprosse 9: Hinweis",
        "Lernziel „A“ steht mehrfach (Sprossen 1 und 3) – bitte zusammenführen.",
    )


def test_assign_button_only_on_filled_ablage_rungs_of_a_readable_ladder():
    with_ablage = SequenceLadder(LADDER.rungs + (LadderRung((LadderBlock("C"),)),))
    view = _view(with_ablage)
    actions = {row.key: row.action for row in board_rows(view)}
    assert actions == {HEAD_ROW_KEY: None, rung_key(2): ASSIGN_ACTION_TEXT, rung_key(1): None, rung_key(0): None}
    assert all(row.action is None for row in board_rows(_view()))  # „??“-Sprosse leer
    unreadable = SequenceLadderView(Path("x.md"), "Brüche", None, view.rungs)
    assert all(row.action is None for row in board_rows(unreadable))


def test_term_label_is_shared_by_row_label_and_target_choice():
    assert term_label(RungInfo("Di 03.11.", RungKind.LZK)) == f"Di 03.11. · {LESSON_KIND_TINTS['lzk'].label}"
    assert term_label(RungInfo("Mo 02.11.", RungKind.UNTERRICHT)) == "Mo 02.11."


def test_head_row_shows_goal_and_focus_competencies_with_locked_ideas_lane():
    head_rung = LadderRung((LadderBlock("Ziel"),), (LadderBlock("L1"), LadderBlock("L2", "Mat-KO-2")))
    ladder = SequenceLadder(LADDER.rungs, head=head_rung)
    head = board_rows(_view(ladder))[0]
    assert head.key == HEAD_ROW_KEY and head.label.startswith("Sequenz")
    assert not head.locked and head.locked_lanes == frozenset({LANE_IDEEN})
    assert [c.text for c in head.cards[LANE_INHALT]] == ["Ziel"]
    assert [c.tone for c in head.cards[LANE_INHALT]] == [CardTone.EMPHASIS]  # Sequenzziel hervorgehoben
    assert [c.tone for c in head.cards[LANE_PROZESS]] == [CardTone.NORMAL, CardTone.NORMAL]  # gleichrangig
    assert head.cards[LANE_PROZESS][1].badge == "Mat-KO-2"
    key = head.cards[LANE_INHALT][0].key
    assert block_ref(key) == BlockRef(HEAD_RUNG, LadderSide.INHALT, "Ziel")
    assert rung_index(HEAD_ROW_KEY) == HEAD_RUNG and rung_key(HEAD_RUNG) == HEAD_ROW_KEY


def test_head_row_is_locked_when_unreadable_or_ladder_read_only():
    locked = SequenceLadder(LADDER.rungs, frozenset({HEAD_RUNG}))
    assert board_rows(_view(locked))[0].locked
    unreadable = SequenceLadderView(Path("x.md"), "Brüche", None, _view().rungs)
    assert board_rows(unreadable)[0].locked


def test_nothing_drops_between_head_and_rungs_or_into_head_ideas():
    ladder = SequenceLadder(LADDER.rungs, head=LadderRung((), (LadderBlock("L1"),)))
    head_card = card_key(BlockRef(HEAD_RUNG, LadderSide.PROZESS, "L1"))
    assert not can_drop(ladder, head_card, BoardSlot(rung_key(0), LANE_PROZESS, 0))
    assert not can_drop(ladder, NETZ, BoardSlot(HEAD_ROW_KEY, LANE_PROZESS, 0))
    assert can_drop(ladder, NETZ, BoardSlot(rung_key(0), LANE_PROZESS, 1))
