"""Tests für den Exportdialog: Lernstrecke ist nur als PDF wählbar."""

from __future__ import annotations

from kursplaner.adapters.gui.export_selection_dialog import (
    FORMAT_MARKDOWN,
    FORMAT_PDF,
    LAYOUT_EXPECTED_HORIZON,
    LAYOUT_LEARNING_PATH,
    LAYOUT_SEQUENCE_PLAN,
    ExportSelectionDialog,
)


def test_learning_path_forces_pdf_and_disables_markdown(tk_root):
    dialog = ExportSelectionDialog(tk_root)
    try:
        dialog.output_format_var.set(FORMAT_MARKDOWN)

        dialog.layout_var.set(LAYOUT_LEARNING_PATH)

        assert dialog.output_format_var.get() == FORMAT_PDF
        assert str(dialog._markdown_radio.cget("state")) == "disabled"

        dialog.layout_var.set(LAYOUT_EXPECTED_HORIZON)

        assert str(dialog._markdown_radio.cget("state")) == "normal"
        dialog.output_format_var.set(FORMAT_MARKDOWN)
        dialog._accept()
        assert (dialog.result.layout, dialog.result.output_format) == (LAYOUT_EXPECTED_HORIZON, FORMAT_MARKDOWN)
    finally:
        if dialog.winfo_exists():
            dialog.destroy()


def test_default_selection_is_sequence_plan_as_pdf(tk_root):
    dialog = ExportSelectionDialog(tk_root)
    try:
        assert dialog.layout_var.get() == LAYOUT_SEQUENCE_PLAN
        assert dialog.output_format_var.get() == FORMAT_PDF
        assert str(dialog._markdown_radio.cget("state")) == "normal"
    finally:
        dialog.destroy()
