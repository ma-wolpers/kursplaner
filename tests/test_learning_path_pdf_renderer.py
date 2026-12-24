"""Tests für den Lernstrecken-PDF-Renderer (synthetische Daten)."""

from __future__ import annotations

from pathlib import Path

import pytest

from kursplaner.core.usecases.export_learning_path_usecase import LearningPathDocument, LearningPathStation
from tests.pdf_assertions import UNICODE_PROBE, assert_valid_pdf

renderer_module = pytest.importorskip("kursplaner.infrastructure.export.learning_path_pdf_renderer")
if not renderer_module.REPORTLAB_AVAILABLE:  # pragma: no cover - Umgebung ohne reportlab
    pytest.skip("reportlab fehlt", allow_module_level=True)

station_tops = renderer_module.station_tops


def _station(index: int, *, goal: str = "Ihr könnt etwas", topic: str | None = None) -> LearningPathStation:
    return LearningPathStation(
        date_text=f"{index + 1:02d}.09.26",
        topic=(topic or f"Thema {index}",),
        goal=(goal,) if goal else (),
        competencies=("Wir argumentieren",),
    )


def _document(stations: tuple[LearningPathStation, ...]) -> LearningPathDocument:
    return LearningPathDocument(
        document_title="Lernstrecke",
        sequence_topic="Lineare Funktionen",
        goal=("Ihr könnt GOAL7Q & mehr",),
        goal_competencies=("Wir modellieren LEIT5Z",),
        stations=stations,
    )


def test_one_page_with_goal_dates_and_special_characters(tmp_path: Path):
    stations = (
        _station(0, goal="Ihr könnt [[Mat-GF-29|Terme <aufstellen>]] ZZQ0END"),
        LearningPathStation(date_text="02.09.26", topic=(f"Thema {UNICODE_PROBE}",), goal=(), competencies=()),
    )
    output = tmp_path / "lernstrecke.pdf"

    output.write_bytes(renderer_module.LearningPathPdfRenderer().render(_document(stations)))

    assert_valid_pdf(
        output,
        pages=1,
        contains=[
            "Lineare Funktionen",
            "GOAL7Q & mehr",
            "LEIT5Z",
            "01.09.26",
            "02.09.26",
            "Terme <aufstellen>",
            "ZZQ0END",
            UNICODE_PROBE,
            "Wir argumentieren",
        ],
    )


def test_many_stations_shrink_but_stay_on_one_page(tmp_path: Path):
    stations = tuple(_station(i, goal=f"Ihr könnt Ziel {i} SENT{i}X am Bruchstreifen begründen") for i in range(18))
    output = tmp_path / "lang.pdf"

    output.write_bytes(renderer_module.LearningPathPdfRenderer().render(_document(stations)))

    assert_valid_pdf(output, pages=1, contains=["SENT0X", "SENT17X"])


def test_goal_and_competencies_carry_their_symbols(tmp_path: Path):
    document = LearningPathDocument(
        document_title="Lernstrecke",
        sequence_topic="Brüche",
        goal=("Ihr könnt Brüche addieren",),
        goal_competencies=("Wir modellieren", "Wir argumentieren"),
        stations=(_station(0),),
    )
    output = tmp_path / "symbole.pdf"

    output.write_bytes(renderer_module.LearningPathPdfRenderer().render(document))

    reader = assert_valid_pdf(output, pages=1, contains=["Brüche", "Wir modellieren", "Wir argumentieren"])
    text = reader.pages[0].extract_text()
    # Je Ziel ein Ziel-Symbol (Sequenz- und Stundenziel), je Kompetenz ein eigenes Kompetenz-Symbol.
    assert text.count(renderer_module.GOAL_SYMBOL) == 2
    assert text.count(renderer_module.COMPETENCY_SYMBOL) == 3


def test_overflow_beyond_smallest_font_raises(tmp_path: Path):
    long_goal = "Ihr könnt " + "sehr lange Zielbeschreibung " * 40
    stations = tuple(_station(i, goal=long_goal) for i in range(30))

    with pytest.raises(RuntimeError, match="nicht auf eine Seite"):
        (tmp_path / "zu_lang.pdf").write_bytes(renderer_module.LearningPathPdfRenderer().render(_document(stations)))


def test_station_tops_even_spacing_when_every_unit_fits():
    assert station_tops([20, 30], available=100, min_gap=5) == [50.0, 100.0]


def test_station_tops_follow_text_amount_when_one_unit_is_tall():
    assert station_tops([70, 10], available=100, min_gap=5) == [80.0, 100.0]


def test_station_tops_reports_overflow_and_handles_empty():
    assert station_tops([70, 40], available=100, min_gap=5) is None
    assert station_tops([], available=100, min_gap=5) == []
