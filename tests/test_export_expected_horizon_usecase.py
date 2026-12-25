from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest

from kursplaner.core.domain.expected_horizon_cutoff import HorizonCutoff
from kursplaner.core.domain.expected_horizon_export_choice import HorizonGoalSelection
from kursplaner.core.domain.plan_table import PlanTableData
from kursplaner.core.usecases.export_expected_horizon_usecase import (
    ExpectedHorizonDocument,
    ExportExpectedHorizonUseCase,
    GoalKind,
)
from tests.day_column_factory import make_day_column
from tests.export_test_support import RecordingPublisher
from tests.settings_test_support import FILE_QUERIES


class _RendererSpy:
    export_kind = "pdf"

    def __init__(self):
        self.calls: list[ExpectedHorizonDocument] = []
        self.publisher = RecordingPublisher()

    def render(self, document: ExpectedHorizonDocument, *, reconciled=None, layout=None) -> bytes:
        self.calls.append(document)
        return b"%PDF-spy"


def _table() -> PlanTableData:
    return PlanTableData(
        markdown_path=Path("A:/Arbeitsbereich/Unterricht/INF lila-5 25-2/INF lila-5 25-2.md"),
        headers=["Datum", "Stunden", "Inhalt"],
        rows=[],
        start_line=1,
        end_line=1,
        source_lines=[],
        had_trailing_newline=True,
        metadata={"Kursfach": "Informatik", "Lerngruppe": "[[lila-5]]", "Stufe": "5"},
    )


def _day(
    tmp_path,
    *,
    row_index: int,
    datum: str,
    kind: str,
    obert: str,
    ziel: str,
    teilziele: list[str],
    sonderziele: list[str] | None = None,
    group_name: str = "lila-5",
):
    lesson_dir = tmp_path / "Einheiten"
    lesson_dir.mkdir(exist_ok=True)
    link = lesson_dir / f"unit-{row_index}.md"
    link.write_text(f"---\nStundentyp: {kind}\n---\n", encoding="utf-8")
    return make_day_column(
        row_index=row_index,
        datum=datum,
        link=link,
        group_name=group_name,
        yaml={
            "Stundentyp": kind,
            "Oberthema": obert,
            "Stundenziel": ziel,
            "Teilziele": teilziele,
            "Sonderziele": sonderziele or [],
        },
    )


def test_expected_horizon_exports_only_unterricht_and_flattens_goals(tmp_path):
    renderer = _RendererSpy()
    usecase = ExportExpectedHorizonUseCase(renderer=renderer, publisher=renderer.publisher, file_queries=FILE_QUERIES)

    day_columns = [
        _day(
            tmp_path,
            row_index=0,
            datum="01-09-25",
            kind="Unterricht",
            obert="Algorithmen",
            ziel="Sortierverfahren vergleichen",
            teilziele=["Bubble Sort erklären", "Merge Sort einordnen"],
        ),
        _day(
            tmp_path,
            row_index=1,
            datum="08-09-25",
            kind="LZK",
            obert="Algorithmen",
            ziel="LZK Sortieren",
            teilziele=["Aufgaben lösen"],
        ),
        _day(
            tmp_path,
            row_index=2,
            datum="15-09-25",
            kind="Unterricht",
            obert="Datenbanken",
            ziel="SELECT verstehen",
            teilziele=[],
        ),
    ]

    result = usecase.execute(
        table=_table(),
        raw_day_columns=day_columns,
        oberthemen=["Algorithmen"],
        cutoff=HorizonCutoff.up_to_and_including(date(2099, 1, 1)),
        output_path=Path("A:/Arbeitsbereich/Kompetenzhorizont.pdf"),
        export_date=date(2026, 4, 1),
    )

    assert result.row_count == 3
    assert result.title == "Kompetenzhorizont: Algorithmen"
    assert len(renderer.calls) == 1

    document = renderer.calls[0]
    assert document.subtitle == "Informatik lila-5 2025/26 Hj. 2"
    assert [row.datum for row in document.rows] == ["01.09.25", "", ""]
    assert [row.ich_kann for row in document.rows] == [
        "... Sortierverfahren vergleichen",
        "... Bubble Sort erklären",
        "... Merge Sort einordnen",
    ]
    assert [row.kind for row in document.rows] == [
        GoalKind.STUNDENZIEL,
        GoalKind.TEILZIEL,
        GoalKind.TEILZIEL,
    ]


def test_expected_horizon_appends_sonderziele_after_teilziele_with_sonderziel_kind(tmp_path):
    renderer = _RendererSpy()
    usecase = ExportExpectedHorizonUseCase(renderer=renderer, publisher=renderer.publisher, file_queries=FILE_QUERIES)

    day_columns = [
        _day(
            tmp_path,
            row_index=0,
            datum="01-09-25",
            kind="Unterricht",
            obert="Algorithmen",
            ziel="Sortierverfahren vergleichen",
            teilziele=["Bubble Sort erklären"],
            sonderziele=["Laufzeitkomplexität von Sortieralgorithmen vergleichen"],
        )
    ]

    usecase.execute(
        table=_table(),
        raw_day_columns=day_columns,
        oberthemen=["Algorithmen"],
        cutoff=HorizonCutoff.up_to_and_including(date(2099, 1, 1)),
        output_path=Path("A:/Arbeitsbereich/Kompetenzhorizont.pdf"),
        export_date=date(2026, 4, 1),
    )

    document = renderer.calls[0]
    assert [row.ich_kann for row in document.rows] == [
        "... Sortierverfahren vergleichen",
        "... Bubble Sort erklären",
        "... Laufzeitkomplexität von Sortieralgorithmen vergleichen",
    ]
    assert [row.kind for row in document.rows] == [
        GoalKind.STUNDENZIEL,
        GoalKind.TEILZIEL,
        GoalKind.SONDERZIEL,
    ]


def test_expected_horizon_matches_wiki_linked_and_plain_text_oberthema(tmp_path):
    """Ein bewusst als Wiki-Link gespeichertes Oberthema (Obsidian-Verlinkung) darf beim
    Export nicht faelschlich als eigenes Thema behandelt werden."""
    renderer = _RendererSpy()
    usecase = ExportExpectedHorizonUseCase(renderer=renderer, publisher=renderer.publisher, file_queries=FILE_QUERIES)

    day_columns = [
        _day(
            tmp_path,
            row_index=0,
            datum="01-09-25",
            kind="Unterricht",
            obert="[[lila-5 Algorithmen]]",
            ziel="Sortierverfahren vergleichen",
            teilziele=[],
        ),
        _day(
            tmp_path,
            row_index=1,
            datum="08-09-25",
            kind="Unterricht",
            obert="Algorithmen",
            ziel="LZK Sortieren",
            teilziele=[],
        ),
    ]

    result = usecase.execute(
        table=_table(),
        raw_day_columns=day_columns,
        oberthemen=["Algorithmen"],
        cutoff=HorizonCutoff.up_to_and_including(date(2099, 1, 1)),
        output_path=Path("A:/Arbeitsbereich/Kompetenzhorizont.pdf"),
        export_date=date(2026, 4, 1),
    )

    assert result.row_count == 2
    assert result.title == "Kompetenzhorizont: Algorithmen"


def test_expected_horizon_rejects_empty_topic_selection(tmp_path):
    renderer = _RendererSpy()
    usecase = ExportExpectedHorizonUseCase(renderer=renderer, publisher=renderer.publisher, file_queries=FILE_QUERIES)

    day_columns = [
        _day(
            tmp_path,
            row_index=0,
            datum="01-09-25",
            kind="Unterricht",
            obert="",
            ziel="Sortieren",
            teilziele=[],
        )
    ]

    with pytest.raises(RuntimeError, match="kein Oberthema"):
        usecase.execute(
            table=_table(),
            raw_day_columns=day_columns,
            oberthemen=[],
            cutoff=HorizonCutoff.up_to_and_including(date(2099, 1, 1)),
            output_path=Path("A:/Arbeitsbereich/fail.pdf"),
            export_date=date(2026, 4, 1),
        )


def test_expected_horizon_filters_competency_prefixes_from_goals(tmp_path):
    renderer = _RendererSpy()
    usecase = ExportExpectedHorizonUseCase(renderer=renderer, publisher=renderer.publisher, file_queries=FILE_QUERIES)

    day_columns = [
        _day(
            tmp_path,
            row_index=0,
            datum="01-09-25",
            kind="Unterricht",
            obert="Algorithmen",
            ziel="I 1.1 Sortierverfahren vergleichen",
            teilziele=["I 2.3: Bubble Sort erklären", "M 3.2 - Merge Sort einordnen"],
        )
    ]

    usecase.execute(
        table=_table(),
        raw_day_columns=day_columns,
        oberthemen=["Algorithmen"],
        cutoff=HorizonCutoff.up_to_and_including(date(2099, 1, 1)),
        output_path=Path("A:/Arbeitsbereich/Kompetenzhorizont.pdf"),
        export_date=date(2026, 4, 1),
    )

    document = renderer.calls[0]
    assert [row.ich_kann for row in document.rows] == [
        "... Sortierverfahren vergleichen",
        "... Bubble Sort erklären",
        "... Merge Sort einordnen",
    ]


def test_expected_horizon_shows_title_of_net_linked_goals(tmp_path):
    renderer = _RendererSpy()
    usecase = ExportExpectedHorizonUseCase(renderer=renderer, publisher=renderer.publisher, file_queries=FILE_QUERIES)

    day_columns = [
        _day(
            tmp_path,
            row_index=0,
            datum="01-09-25",
            kind="Unterricht",
            obert="Algorithmen",
            ziel="[[Inf-PL-24|Algorithmen entwerfen]]",
            teilziele=["[[Inf-PL-7|Struktogramme lesen]]", "Freitext-Ziel"],
        )
    ]

    usecase.execute(
        table=_table(),
        raw_day_columns=day_columns,
        oberthemen=["Algorithmen"],
        cutoff=HorizonCutoff.up_to_and_including(date(2099, 1, 1)),
        output_path=Path("A:/Arbeitsbereich/Kompetenzhorizont.pdf"),
        export_date=date(2026, 4, 1),
    )

    document = renderer.calls[0]
    assert [row.ich_kann for row in document.rows] == [
        "... Algorithmen entwerfen",
        "... Struktogramme lesen",
        "... Freitext-Ziel",
    ]


def test_pipe_inside_a_goal_stays_one_goal():
    """Listenfelder kommen kanonisch als Liste; ein „|“ im Ziel wird nicht mehr aufgetrennt."""
    goals = ExportExpectedHorizonUseCase._goals_for_day(
        {"Stundenziel": "Ziel", "Teilziele": ["Terme a | b vergleichen"], "Sonderziele": []}, HorizonGoalSelection()
    )
    assert [text for text, _kind in goals] == ["... Ziel", "... Terme a | b vergleichen"]


@pytest.mark.parametrize(
    ("excluded", "expected"),
    [
        (frozenset(), ["... Ziel", "... Teil", "... Sonder"]),
        (frozenset({GoalKind.TEILZIEL}), ["... Ziel", "... Sonder"]),
        (frozenset({GoalKind.TEILZIEL, GoalKind.SONDERZIEL}), ["... Ziel"]),
    ],
)
def test_goal_selection_decides_which_goal_kinds_appear(excluded, expected):
    data = {"Stundenziel": "Ziel", "Teilziele": ["Teil"], "Sonderziele": ["Sonder"]}
    goals = ExportExpectedHorizonUseCase._goals_for_day(data, HorizonGoalSelection(excluded))
    assert [text for text, _kind in goals] == expected


def test_a_lesson_without_selected_goals_keeps_one_placeholder_line():
    data = {"Stundenziel": "", "Teilziele": ["Teil"], "Sonderziele": []}
    goals = ExportExpectedHorizonUseCase._goals_for_day(data, HorizonGoalSelection(frozenset({GoalKind.TEILZIEL})))
    assert goals == [("...", GoalKind.STUNDENZIEL)]  # Stunde (Datum) bleibt im KH
