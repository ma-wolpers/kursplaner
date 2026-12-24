"""Tests für den Lernstrecken-Export (Use Case, synthetische Daten)."""

from __future__ import annotations

from pathlib import Path

import pytest

from kursplaner.core.usecases.export_learning_path_usecase import (
    ExportLearningPathUseCase,
    LearningPathDocument,
    MissingSequenceGoalError,
)
from kursplaner.core.usecases.sync_sequence_export_table_usecase import SyncSequenceExportTableUseCase
from kursplaner.infrastructure.repositories.sequence_plan_repository import FileSystemSequencePlanRepository
from tests.export_test_support import RecordingPublisher
from tests.test_export_topic_units_pdf_usecase import _day, _table


class _RendererSpy:
    export_kind = "pdf"

    def __init__(self):
        self.calls: list[LearningPathDocument] = []
        self.publisher = RecordingPublisher()

    def render(self, document: LearningPathDocument) -> bytes:
        self.calls.append(document)
        return b"%PDF-spy"


def _usecase() -> tuple[ExportLearningPathUseCase, _RendererSpy]:
    renderer = _RendererSpy()
    sync = SyncSequenceExportTableUseCase(sequence_plan_repo=FileSystemSequencePlanRepository())
    return ExportLearningPathUseCase(renderer=renderer, sequence_export_sync=sync, publisher=renderer.publisher), renderer


def _days(tmp_path: Path) -> list:
    return [
        _day(
            tmp_path,
            row_index=0,
            datum="01-09-25",
            kind="Unterricht",
            obert="Brüche",
            thema="Brüche erweitern",
            ziel="Die SuS können Brüche erweitern",
            kompetenzen=["[[Mat-K1-3|argumentieren mit Bildern]]", "weitere"],
        ),
        _day(tmp_path, row_index=1, datum="08-09-25", kind="Unterricht", obert="Andere", thema="Dazwischen"),
        _day(tmp_path, row_index=2, datum="15-09-25", kind="LZK", obert="Brüche", thema="LZK Brüche"),
    ]


def _set_goal(tmp_path: Path, goal: str, focus: tuple[str, ...] = ()) -> None:
    repo = FileSystemSequencePlanRepository()
    path = repo.ensure_sequence_document(table=_table(tmp_path), sequence_name="Brüche")
    repo.write_goal_and_focus_competencies(sequence_path=path, sequenzziel=goal, leitkompetenzen=focus)


def test_prepare_builds_learner_document_bottom_up_without_material(tmp_path):
    usecase, _renderer = _usecase()
    _set_goal(tmp_path, "Brüche addieren", ("Die SuS modellieren",))

    document = usecase.prepare(table=_table(tmp_path), day_columns=_days(tmp_path), selected_row_index=2)

    assert document.document_title == "Lernstrecke"
    assert document.sequence_topic == "Brüche"
    assert document.goal == ("Ihr könnt Brüche addieren",)
    assert document.goal_competencies == ("Wir modellieren",)
    assert [station.date_text for station in document.stations] == ["01.09.25", "15.09.25"]  # chronologisch
    first, lzk = document.stations
    assert first.topic == ("Brüche erweitern",)
    assert first.goal == ("Ihr könnt Brüche erweitern",)  # SuS-Form ersetzt, nicht ergänzt
    assert first.competencies == ("Wir argumentieren mit Bildern",)  # nur die vorrangige, als Anzeigename
    assert lzk.topic == ("LZK Brüche",) and lzk.goal == () and lzk.competencies == ()
    assert not hasattr(first, "material")


def test_missing_sequence_goal_blocks_before_rendering(tmp_path):
    usecase, renderer = _usecase()

    with pytest.raises(MissingSequenceGoalError, match="kein Sequenzziel"):
        usecase.prepare(table=_table(tmp_path), day_columns=_days(tmp_path), selected_row_index=0)

    assert renderer.calls == []


def test_render_delegates_prepared_document(tmp_path):
    usecase, renderer = _usecase()
    _set_goal(tmp_path, "Brüche addieren")
    document = usecase.prepare(table=_table(tmp_path), day_columns=_days(tmp_path), selected_row_index=0)

    usecase.render(document, tmp_path / "lernstrecke.pdf")

    assert renderer.calls == [document]
    assert [(call.kind, call.target) for call in renderer.publisher.calls] == [("pdf", tmp_path / "lernstrecke.pdf")]


def test_invalid_selection_keeps_shared_error_messages(tmp_path):
    usecase, _renderer = _usecase()

    with pytest.raises(RuntimeError, match="keine gueltige Einheit"):
        usecase.prepare(table=_table(tmp_path), day_columns=_days(tmp_path), selected_row_index=99)
