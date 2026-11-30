"""Tests für Export-DTO (`TopicUnitExportRow`) und Tabellendarstellung (`sequence_export_table`)."""

from datetime import date
from pathlib import Path

import pytest

from kursplaner.core.domain.course_rhythm import WeekdayRhythm
from kursplaner.core.domain.topic_sequence_runs import (
    TopicUnitExportRow,
    build_export_rows,
)
from kursplaner.core.domain.wiki_links import wiki_link_display_text
from kursplaner.core.usecases.sequence_export_table import (
    COMPETENCY_SENTENCE_PREFIX,
    EXPORT_TABLE_HEADERS,
    GOAL_SENTENCE_PREFIX,
    LEARNER_COMPETENCY_PREFIX,
    LEARNER_GOAL_PREFIX,
    competency_sentences,
    date_hour_cell,
    document_row_cells,
    entries_cell,
    export_row_cells,
    text_cell,
    with_sentence_prefix,
)
from tests.day_column_factory import make_day_column


def _row(**overrides) -> TopicUnitExportRow:
    values = dict(
        datum=date(2023, 9, 7),
        datum_raw="07-09-23",
        startzeit="08:00",
        stunden=2,
        stundenthema="Thema",
        stundenziel="Ziel",
        vorrangige_kompetenz="Modellieren",
        material=("[[Material/AB Brüche.pdf|AB 1]]", "Tafelbild"),
    )
    values.update(overrides)
    return TopicUnitExportRow(**values)


def test_headers_follow_template_order():
    assert EXPORT_TABLE_HEADERS == ("Datum und Stunde", "Kompetenzbezug", "Stundenthema", "Stundenziel", "Material")


def test_date_cell_with_weekday_start_time_and_hours():
    assert date_hour_cell(_row()) == ("Do 07.09.2023", "08:00 · 2 Std.")


@pytest.mark.parametrize(
    "overrides, expected",
    [
        ({"startzeit": ""}, ("Do 07.09.2023", "2 Std.")),
        ({"stunden": 0}, ("Do 07.09.2023", "08:00")),
        ({"startzeit": "", "stunden": 0}, ("Do 07.09.2023",)),
        ({"datum": None, "datum_raw": "ohne Datum"}, ("ohne Datum", "08:00 · 2 Std.")),
    ],
)
def test_date_cell_omits_missing_parts_without_placeholders(overrides, expected):
    assert date_hour_cell(_row(**overrides)) == expected


def test_only_primary_competence_and_one_material_entry_per_line():
    cells = export_row_cells(_row())

    assert cells[1] == ("Modellieren",)  # nur die vorrangig geförderte Kompetenz
    assert cells[4] == ("AB 1", "Tafelbild")


def test_empty_material_is_an_empty_cell():
    assert export_row_cells(_row(material=()))[4] == ()
    assert entries_cell(()) == ()


def test_free_text_cells_split_lines_and_drop_blank_ones():
    assert text_cell("Zeile 1\n\n  Zeile 2  ") == ("Zeile 1", "Zeile 2")
    assert text_cell("") == ()


@pytest.mark.parametrize(
    "entry, expected",
    [
        ("[[Material/AB Brüche.pdf|AB 1]]", "AB 1"),
        ("[[Material/AB Brüche.pdf]]", "AB Brüche.pdf"),
        ("[[Ordner/Notiz.MD]]", "Notiz"),
        ("[[Einheiten/Stunde.ebw]]", "Stunde"),
        ("[[Ziel|]]", "Ziel"),
        ("Tafelbild", "Tafelbild"),
        ("Tafelbild [[Skizze]]", "Tafelbild [[Skizze]]"),
        ("https://example.org/a|b", "https://example.org/a|b"),
    ],
)
def test_wiki_link_display_text_contract(entry, expected):
    assert wiki_link_display_text(entry) == expected


def test_build_export_rows_reads_typed_fields(tmp_path: Path):
    link = tmp_path / "Einheiten" / "u.md"
    link.parent.mkdir()
    link.write_text("---\nStundentyp: Unterricht\n---\n", encoding="utf-8")
    rhythm = (WeekdayRhythm(weekday=3, start_time="08:00", hours=2),)
    day = make_day_column(
        row_index=0,
        datum="07-09-23",
        link=link,
        rhythm=rhythm,
        yaml={
            "Stundentyp": "Unterricht",
            "Oberthema": "Funktionen",
            "Stundenthema": "Thema",
            "Stundenziel": "Ziel",
            "Kompetenzen": ["K1", "K2"],
            "Material": ["AB"],
        },
    )

    [row] = build_export_rows([day], (0,))

    assert row == TopicUnitExportRow(
        datum=date(2023, 9, 7),
        datum_raw="07-09-23",
        startzeit="08:00",
        stunden=2,
        stundenthema="Thema",
        stundenziel="Ziel",
        vorrangige_kompetenz="K1",  # nur die oberste (vorrangig geförderte)
        material=("AB",),
    )


def test_lzk_without_material_key_yields_empty_material(tmp_path: Path):
    link = tmp_path / "Einheiten" / "l.md"
    link.parent.mkdir()
    link.write_text("---\nStundentyp: LZK\n---\n", encoding="utf-8")
    day = make_day_column(row_index=0, datum="07-09-23", link=link, yaml={"Stundentyp": "LZK", "Oberthema": ["T"]})

    [row] = build_export_rows([day], (0,))

    assert row.material == ()


def test_non_list_competencies_violate_the_invariant(tmp_path: Path):
    link = tmp_path / "Einheiten" / "u.md"
    link.parent.mkdir()
    link.write_text("---\nStundentyp: Unterricht\n---\n", encoding="utf-8")
    day = make_day_column(
        row_index=0,
        datum="07-09-23",
        link=link,
        yaml={"Stundentyp": "Unterricht", "Oberthema": "T", "Kompetenzen": "K1"},
    )

    with pytest.raises(TypeError):
        build_export_rows([day], (0,))


def test_net_links_show_their_title_in_goal_and_competence_cells():
    cells = export_row_cells(
        _row(stundenziel="[[Mat-KO-4|Terme aufstellen]]", vorrangige_kompetenz="[[Inf-PL-24|Algorithmen entwerfen]]")
    )

    assert cells[1] == ("Algorithmen entwerfen",)
    assert cells[3] == ("Terme aufstellen",)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Terme aufstellen", "Die SuS können Terme aufstellen"),
        ("  Terme aufstellen ", "Die SuS können Terme aufstellen"),
        ("die SuS können Terme aufstellen", "die SuS können Terme aufstellen"),  # kein doppelter Satzanfang
        ("", ""),
        ("   ", ""),
    ],
)
def test_goal_sentence_prefix(text, expected):
    assert with_sentence_prefix(text, GOAL_SENTENCE_PREFIX) == expected


def test_document_row_prefixes_only_first_goal_line_and_keeps_other_cells():
    row = export_row_cells(_row(stundenziel="Terme aufstellen\nund vereinfachen"))

    document_row = document_row_cells(row)

    assert document_row[1] == ("Die SuS Modellieren",)
    assert document_row[3] == ("Die SuS können Terme aufstellen", "und vereinfachen")
    assert document_row[0] == row[0] and document_row[2] == row[2] and document_row[4] == row[4]


def test_document_row_leaves_empty_goal_and_competence_cells_empty():
    row = export_row_cells(_row(stundenziel="", vorrangige_kompetenz=""))

    assert document_row_cells(row)[1] == ()
    assert document_row_cells(row)[3] == ()


def test_competencies_become_sentences_and_empty_ones_drop():
    entries = ("[[Mat-GF-29|führen Parametervariationen für Potenzfunktionen durch]]", "  ", "modellieren")

    assert competency_sentences(entries) == (
        "Die SuS [[Mat-GF-29|führen Parametervariationen für Potenzfunktionen durch]]",
        "Die SuS modellieren",
    )
    assert competency_sentences(()) == ()


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Brüche addieren", "Ihr könnt Brüche addieren"),
        ("Die SuS können Brüche addieren", "Ihr könnt Brüche addieren"),  # SuS-Form wird ersetzt
        ("die sus können Brüche addieren", "Ihr könnt Brüche addieren"),
        ("Ihr könnt Brüche addieren", "Ihr könnt Brüche addieren"),  # kein doppelter Satzanfang
        ("Die SuS können ", ""),  # nur Satzanfang → leer
        ("", ""),
    ],
)
def test_learner_goal_prefix_replaces_sus_form(text, expected):
    assert with_sentence_prefix(text, LEARNER_GOAL_PREFIX, replaces=(GOAL_SENTENCE_PREFIX,)) == expected


def test_learner_competencies_use_wir_and_replace_sus_form():
    entries = ("[[Mat-GF-29|führen … durch]]", "Die SuS modellieren", " ", "Wir argumentieren")

    assert competency_sentences(entries, LEARNER_COMPETENCY_PREFIX, replaces=(COMPETENCY_SENTENCE_PREFIX,)) == (
        "Wir [[Mat-GF-29|führen … durch]]",
        "Wir modellieren",
        "Wir argumentieren",
    )
