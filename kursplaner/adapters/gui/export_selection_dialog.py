"""Dialog „Exportieren als…“: Was (Sequenz), Wie (Layout) und Als was (Format).

Die Layout- und Formatschlüssel sind hier als Konstanten definiert und die
einzige Quelle für Dialog, `action_controller` und die Export-Flows.
"""

from __future__ import annotations

from dataclasses import dataclass

from bw_gui.runtime import ui, widgets
from bw_gui.widgets import Checkbox

from kursplaner.adapters.gui.popup_window import ScrollablePopupWindow

LAYOUT_SEQUENCE_PLAN = "sequence_plan"
"""Sequenzplan als Tabelle (PDF/Markdown)."""

LAYOUT_LEARNING_PATH = "learning_path"
"""Lernstrecke für die Lerngruppe (nur PDF, siehe `PDF_ONLY_LAYOUTS`)."""

LAYOUT_EXPECTED_HORIZON = "expected_horizon"
"""Kompetenzhorizont (PDF/Markdown)."""

FORMAT_PDF = "pdf"
FORMAT_MARKDOWN = "markdown"

PDF_ONLY_LAYOUTS = frozenset({LAYOUT_LEARNING_PATH})
"""Layouts ohne Markdown-Variante: Der Dialog graut „Markdown“ aus und setzt PDF."""


@dataclass(frozen=True)
class ExportSelectionResult:
    """Rückgabewerte des Exportdialogs."""

    scope: str
    layout: str
    output_format: str


class ExportSelectionDialog(ScrollablePopupWindow):
    """Dialog zur Auswahl von Exportinhalt, Darstellung und Ausgabeformat."""

    def __init__(self, master, *, theme_key: str | None = None):
        """Baut den Dialog mit Sequenzplan/PDF als Vorauswahl.

        Args:
            master: Elternfenster.
            theme_key: Aktives Theme.
        """
        super().__init__(
            master,
            title="Exportieren als...",
            geometry="520x390",
            minsize=(500, 350),
            theme_key=theme_key,
        )
        self.result: ExportSelectionResult | None = None

        self.scope_current_sequence_var = ui.BooleanVar(value=True)
        self.layout_var = ui.StringVar(value=LAYOUT_SEQUENCE_PLAN)
        self.output_format_var = ui.StringVar(value=FORMAT_PDF)
        self._initial_state = self._current_state()

        self._build_ui()
        self.layout_var.trace_add("write", lambda *_args: self._sync_format_with_layout())
        self.apply_theme()

    def _build_ui(self) -> None:
        container = widgets.Frame(self.content, padding=14)
        container.pack(fill="both", expand=True)

        scope_frame = widgets.LabelFrame(container, text="Was")
        scope_frame.pack(fill="x", pady=(0, 10))
        Checkbox(
            scope_frame,
            text="Aktuelle Sequenz",
            variable=self.scope_current_sequence_var,
            state="disabled",
        ).pack(anchor="w", padx=10, pady=8)

        layout_frame = widgets.LabelFrame(container, text="Wie")
        layout_frame.pack(fill="x", pady=(0, 10))
        layouts = (
            ("Sequenzplan", LAYOUT_SEQUENCE_PLAN),
            ("Lernstrecke", LAYOUT_LEARNING_PATH),
            ("Kompetenzhorizont", LAYOUT_EXPECTED_HORIZON),
        )
        for index, (text, value) in enumerate(layouts):
            widgets.Radiobutton(layout_frame, text=text, value=value, variable=self.layout_var).pack(
                anchor="w", padx=10, pady=(8 if index == 0 else 0, 8 if index == len(layouts) - 1 else 2)
            )

        format_frame = widgets.LabelFrame(container, text="Als was")
        format_frame.pack(fill="x")
        widgets.Radiobutton(
            format_frame,
            text="PDF",
            value=FORMAT_PDF,
            variable=self.output_format_var,
        ).pack(anchor="w", padx=10, pady=(8, 2))
        self._markdown_radio = widgets.Radiobutton(
            format_frame,
            text="Markdown",
            value=FORMAT_MARKDOWN,
            variable=self.output_format_var,
        )
        self._markdown_radio.pack(anchor="w", padx=10, pady=(0, 8))

        button_row = widgets.Frame(container)
        button_row.pack(fill="x", pady=(14, 0))
        widgets.Button(button_row, text="Abbrechen", command=self.destroy).pack(side="right")
        widgets.Button(button_row, text="Export starten", command=self._accept).pack(side="right", padx=(0, 8))

    def _sync_format_with_layout(self) -> None:
        """Erzwingt PDF für Layouts aus `PDF_ONLY_LAYOUTS` und graut Markdown dort aus.

        Beim Wechsel zurück auf ein anderes Layout wird Markdown wieder wählbar;
        die Formatwahl bleibt dann PDF, bis sie geändert wird.
        """
        pdf_only = self.layout_var.get().strip() in PDF_ONLY_LAYOUTS
        if pdf_only:
            self.output_format_var.set(FORMAT_PDF)
        self._markdown_radio.configure(state="disabled" if pdf_only else "normal")

    def _current_state(self) -> tuple[bool, str, str]:
        return (
            bool(self.scope_current_sequence_var.get()),
            self.layout_var.get().strip(),
            self.output_format_var.get().strip(),
        )

    def _requires_close_confirmation(self) -> bool:
        if self.result is not None:
            return False
        return self._current_state() != self._initial_state

    def _close_confirmation_title(self) -> str:
        return "Exportauswahl verwerfen?"

    def _close_confirmation_message(self) -> str:
        return "Die Exportauswahl wurde noch nicht übernommen. Wirklich schließen?"

    def _accept(self) -> None:
        self.result = ExportSelectionResult(
            scope="current_sequence",
            layout=self.layout_var.get().strip(),
            output_format=self.output_format_var.get().strip(),
        )
        self.destroy()


def ask_export_selection(master, *, theme_key: str | None = None) -> ExportSelectionResult | None:
    """Öffnet den Exportdialog modal und liefert die Auswahl oder ``None``."""
    dialog = ExportSelectionDialog(master, theme_key=theme_key)
    dialog.wait_window()
    return dialog.result
