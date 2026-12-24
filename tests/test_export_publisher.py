"""`ServiceExportPublisher`: der eine Schreibweg der Exporte (bw-gui ``ExportService``), nur ``tmp_path``."""

from __future__ import annotations

import pytest
from bw_gui.files import ExportService, apply_export_settings

from kursplaner.core.ports.storage_errors import ExportFailedError, StorageError
from kursplaner.infrastructure.export.export_publisher import ServiceExportPublisher


def _locked(*paths):
    """Sperr-Probe: genau die angegebenen Pfade gelten als in einem anderen Programm geöffnet."""
    locked = {p.resolve() for p in paths}
    return lambda: ExportService(is_locked=lambda path: path.resolve() in locked)


def test_pdf_is_written_atomically_and_opened(tmp_path, recorded_opener):
    target = tmp_path / "Unterordner" / "Plan.pdf"

    published = ServiceExportPublisher().publish("pdf", target, b"%PDF-1.4 test")

    assert published.path == target
    assert published.notices == ()
    assert target.read_bytes() == b"%PDF-1.4 test"
    assert [p.name for p in target.parent.iterdir()] == ["Plan.pdf"]  # keine Hilfsdatei übrig
    assert recorded_opener.calls == [("open_document", target)]


def test_markdown_is_written_but_never_opened(tmp_path, recorded_opener):
    target = tmp_path / "KH.md"
    target.write_text("alt", encoding="utf-8")

    ServiceExportPublisher().publish("md", target, "neu\n".encode())

    assert target.read_bytes() == b"neu\n"
    assert recorded_opener.calls == []


def test_open_after_export_off_opens_nothing(tmp_path, recorded_opener):
    apply_export_settings({"export_open_after": False})
    ServiceExportPublisher().publish("pdf", tmp_path / "a.pdf", b"%PDF")
    assert recorded_opener.calls == []


def test_locked_target_blocks_by_default_and_leaves_it_unchanged(tmp_path, recorded_opener):
    target = tmp_path / "Offen.pdf"
    target.write_bytes(b"alt")

    with pytest.raises(ExportFailedError) as info:
        ServiceExportPublisher(_locked(target)).publish("pdf", target, b"neu")

    assert isinstance(info.value, StorageError)
    assert "Offen.pdf" in str(info.value)
    assert "Gesperrte Zieldatei" in str(info.value)  # Weg zur Einstellung
    assert target.read_bytes() == b"alt"
    assert recorded_opener.calls == []


def test_locked_target_with_alternate_name_writes_new_name_and_says_so(tmp_path):
    apply_export_settings({"export_locked_target_policy": "alternate_name"})
    target = tmp_path / "Offen.pdf"
    target.write_bytes(b"alt")

    published = ServiceExportPublisher(_locked(target)).publish("pdf", target, b"neu")

    assert published.path == tmp_path / "Offen (neu).pdf"
    assert published.path.read_bytes() == b"neu"
    assert target.read_bytes() == b"alt"
    assert any("Offen (neu).pdf" in notice for notice in published.notices)
