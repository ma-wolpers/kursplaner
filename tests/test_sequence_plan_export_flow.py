"""Tests für den GUI-Ablauf von Sequenzplan- und Lernstrecken-Export (Dialoge gefälscht, keine Fenster)."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from kursplaner.adapters.gui import sequence_plan_export_flow as flow_module
from kursplaner.adapters.gui.dialog_services import REPORTLAB_MISSING_MESSAGE
from kursplaner.adapters.gui.export_selection_dialog import FORMAT_MARKDOWN, FORMAT_PDF
from kursplaner.adapters.gui.sequence_plan_export_flow import SequencePlanExportFlow
from kursplaner.core.ports.export_publisher import PublishedExport
from kursplaner.core.usecases.export_learning_path_usecase import LearningPathDocument, MissingSequenceGoalError


class _Var:
    def __init__(self, value):
        self._value = value

    def get(self):
        return self._value


@pytest.fixture
def dialogs(monkeypatch, tmp_path):
    """Ersetzt Speichern- und Meldungsdialoge durch steuerbare Fakes."""
    state = SimpleNamespace(save_path=str(tmp_path / "out.pdf"), save_calls=[], messages=[])

    def _save(**kwargs):
        state.save_calls.append(kwargs)
        return state.save_path

    monkeypatch.setattr(flow_module.filedialog, "asksaveasfilename", _save)
    for name in ("showinfo", "showwarning", "showerror"):
        monkeypatch.setattr(
            flow_module.messagebox, name, lambda title, text, parent=None, n=name: state.messages.append((n, text))
        )
    return state


def _app(*, fields_visible: bool = True):
    days = [SimpleNamespace(row_index=0), SimpleNamespace(row_index=1)]
    return SimpleNamespace(
        current_table=SimpleNamespace(), raw_day_columns=days, sequence_fields_visible_var=_Var(fields_visible)
    )


def _document(*, focus: tuple[str, ...] = ("Wir modellieren",)) -> LearningPathDocument:
    return LearningPathDocument(
        document_title="Lernstrecke",
        sequence_topic="Brüche",
        goal=("Ihr könnt …",),
        goal_competencies=focus,
        stations=(),
    )


class _LearningPathUseCase:
    def __init__(self, *, error: Exception | None = None, document: LearningPathDocument | None = None):
        self.error = error
        self.document = document or _document()
        self.prepare_calls: list[dict] = []
        self.render_calls: list[tuple] = []

    def prepare(self, **kwargs):
        self.prepare_calls.append(kwargs)
        if self.error is not None:
            raise self.error
        return self.document

    def render(self, document, output_path):
        self.render_calls.append((document, output_path))
        return PublishedExport(path=output_path)


class _SequencePlanUseCase:
    def __init__(self):
        self.calls: list[dict] = []

    def execute(self, **kwargs):
        self.calls.append(kwargs)
        return SimpleNamespace(
            output_path=kwargs["output_path"], row_count=3, title="Mat 6a", leitkompetenzen=(), notices=()
        )


def _flow(app, *, learning_path=None, pdf=None, markdown=None) -> SequencePlanExportFlow:
    return SequencePlanExportFlow(app, pdf_usecase=pdf, markdown_usecase=markdown, learning_path_usecase=learning_path)


def test_missing_sequence_goal_shows_error_before_save_dialog(dialogs):
    usecase = _LearningPathUseCase(error=MissingSequenceGoalError("kein Sequenzziel eingetragen"))

    _flow(_app(), learning_path=usecase).export_learning_path(row_index=1)

    assert dialogs.save_calls == []  # blockiert, bevor ein Speicherort gewählt wird
    assert dialogs.messages == [("showerror", "kein Sequenzziel eingetragen")]
    assert usecase.render_calls == []


def test_learning_path_success_renders_prepared_document(dialogs, tmp_path):
    app = _app()
    usecase = _LearningPathUseCase()

    _flow(app, learning_path=usecase).export_learning_path(row_index=1)

    assert usecase.prepare_calls[0]["day_columns"] == app.raw_day_columns
    assert usecase.prepare_calls[0]["selected_row_index"] == 1
    assert dialogs.save_calls[0]["initialfile"].startswith("Lernstrecke-Export ")
    assert dialogs.save_calls[0]["defaultextension"] == ".pdf"
    assert usecase.render_calls == [(usecase.document, Path(dialogs.save_path).resolve())]
    assert dialogs.messages[0][0] == "showinfo"


def test_learning_path_warns_about_empty_leitkompetenzen(dialogs):
    usecase = _LearningPathUseCase(document=_document(focus=()))

    _flow(_app(), learning_path=usecase).export_learning_path(row_index=0)

    kind, text = dialogs.messages[0]
    assert kind == "showwarning"
    assert "Leitkompetenzen" in text


def test_learning_path_without_reportlab_shows_shared_message(dialogs):
    _flow(_app(), learning_path=None).export_learning_path(row_index=0)

    assert dialogs.messages == [("showerror", REPORTLAB_MISSING_MESSAGE)]


@pytest.mark.parametrize(("output_format", "extension"), [(FORMAT_PDF, ".pdf"), (FORMAT_MARKDOWN, ".md")])
def test_sequence_plan_export_keeps_previous_behaviour(dialogs, output_format, extension):
    usecase = _SequencePlanUseCase()
    flow = _flow(_app(fields_visible=False), pdf=usecase, markdown=usecase)

    flow.export_sequence_plan(row_index=1, output_format=output_format)

    assert dialogs.save_calls[0]["initialfile"].startswith("Sequenzplan-Export ")
    assert dialogs.save_calls[0]["defaultextension"] == extension
    assert usecase.calls[0]["selected_row_index"] == 1
    kind, text = dialogs.messages[0]
    assert kind == "showwarning"
    assert "ausgeblendet" in text and "Leitkompetenzen" in text
