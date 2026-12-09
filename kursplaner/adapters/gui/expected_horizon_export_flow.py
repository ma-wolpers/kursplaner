"""GUI-Ablauf der beiden Kompetenzhorizont-Exporte (LZK-Button und "Exportieren als…").

Orchestriert nur: Daten holen → Themendialog → Speichern-Dialog → Use Case →
Meldung. Alle fachlichen Regeln (Stichtag, Reihenfolge, Identität,
Default-Name, Link-Form, Merge-Quelle) liegen in den Use Cases
(`ExportLzkExpectedHorizonUseCase`, `ExpectedHorizonTopicQueryUseCase`,
`ExportExpectedHorizonUseCase`). Ausgelagert aus `action_controller.py`, damit
dieser nicht weiter wächst.

Beide Wege arbeiten mit `raw_day_columns` und dem stabilen ``row_index`` der
gewählten Spalte, damit ausgeblendete Spalten nicht im KH fehlen.
"""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path
from typing import Callable

from kursplaner.adapters.gui.dialog_services import REPORTLAB_MISSING_MESSAGE, filedialog, messagebox
from kursplaner.adapters.gui.expected_horizon_topic_dialog import ask_expected_horizon_topics
from kursplaner.adapters.gui.export_selection_dialog import FORMAT_PDF
from kursplaner.core.domain.expected_horizon_export_choice import (
    HorizonExportChoice,
    HorizonExportFormat,
    HorizonGoalSelection,
)

_LZK_TITLE = "LZK-Kompetenzhorizont"
_ADHOC_TITLE = "Exportieren als..."


class ExpectedHorizonExportFlow:
    """Führt die Dialogfolge der KH-Exporte aus und delegiert an die Use Cases."""

    def __init__(
        self,
        app,
        *,
        lzk_usecase,
        markdown_usecase,
        pdf_usecase,
        topic_query,
        run_tracked_write: Callable,
        refresh_after_write: Callable,
    ) -> None:
        """Initialisiert den Ablauf.

        Args:
            app: Hauptfenster (liefert Tabelle, `raw_day_columns`, Theme, Elternfenster).
            lzk_usecase: `ExportLzkExpectedHorizonUseCase` oder ``None`` ohne reportlab.
            markdown_usecase: Markdown-`ExportExpectedHorizonUseCase` (mit Leser).
            pdf_usecase: PDF-`ExportExpectedHorizonUseCase` oder ``None`` ohne reportlab.
            topic_query: `ExpectedHorizonTopicQueryUseCase`.
            run_tracked_write: Undo-fähiger Schreibwrapper des Action-Controllers.
            refresh_after_write: Aktualisiert Grid/Auswahl nach dem Schreiben.
        """
        self._app = app
        self._lzk_usecase = lzk_usecase
        self._markdown_usecase = markdown_usecase
        self._pdf_usecase = pdf_usecase
        self._topic_query = topic_query
        self._run_tracked_write = run_tracked_write
        self._refresh_after_write = refresh_after_write

    def _ask_topics(
        self,
        options,
        *,
        with_pdf_layout: bool,
        goals: HorizonGoalSelection = HorizonGoalSelection(),
        export_format: HorizonExportFormat | None = None,
    ):
        """Öffnet den Themendialog (Zielarten immer, Dateiwahl nur mit *export_format*, PDF-Layout bei PDF)."""
        return ask_expected_horizon_topics(
            self._app,
            options,
            theme_key=self._app.theme_var.get(),
            with_pdf_layout=with_pdf_layout,
            goals=goals,
            export_format=export_format,
        )

    def _ask_path(self, *, title: str, default: Path, extension: str, label: str) -> Path | None:
        selected = filedialog.asksaveasfilename(
            parent=self._app,
            title=title,
            initialdir=str(default.parent),
            initialfile=default.name,
            defaultextension=extension,
            filetypes=[(label, f"*{extension}")],
        )
        return Path(selected).expanduser().resolve() if selected else None

    def export_lzk(self, *, anchor_row_index: int, selected_index: int) -> None:
        """LZK-Button: Themen, Zielarten und Dateien wählen, Speicherort wählen, schreiben, LZK aktualisieren."""
        if self._lzk_usecase is None:
            messagebox.showerror(_LZK_TITLE, REPORTLAB_MISSING_MESSAGE, parent=self._app)
            return
        table = self._app.current_table
        raw_days = list(self._app.raw_day_columns)
        try:
            proposal = self._lzk_usecase.build_proposal(
                table=table, raw_day_columns=raw_days, anchor_row_index=anchor_row_index
            )
        except RuntimeError as exc:
            messagebox.showerror(_LZK_TITLE, str(exc), parent=self._app)
            return

        stored = proposal.stored_choice
        choice = self._ask_topics(
            proposal.options, with_pdf_layout=True, goals=stored.goals, export_format=stored.export_format
        )
        if choice is None or not choice.topics:
            return
        selection = choice.topics
        export_choice = HorizonExportChoice(choice.goals, choice.export_format or HorizonExportFormat.BOTH)
        fmt = export_choice.export_format
        default = proposal.default_output_path(selection, fmt, now=datetime.now())
        extension = fmt.primary_extension
        output_path = self._ask_path(
            title=_LZK_TITLE, default=default, extension=extension, label="Markdown" if fmt.writes_markdown else "PDF"
        )
        if output_path is None:
            return
        # History capture is text-based; tracking binary PDFs would crash UTF-8 decoding.
        tracked = [output_path.with_suffix(".md")] if fmt.writes_markdown else []

        try:
            result = self._run_tracked_write(
                label="LZK-Kompetenzhorizont exportieren",
                action=lambda: self._lzk_usecase.execute(
                    table=table,
                    raw_day_columns=raw_days,
                    proposal=proposal,
                    selection=selection,
                    output_path=output_path,
                    export_date=date.today(),
                    pdf_layout=choice.pdf_layout,
                    choice=export_choice,
                ),
                extra_before=tracked,
                extra_after=tracked,
            )
        except Exception as exc:
            messagebox.showerror(_LZK_TITLE, str(exc), parent=self._app)
            return

        self._refresh_after_write(selected_index=selected_index)
        self._show_lzk_result(result, export_choice.goals)

    def _show_lzk_result(self, result, goals: HorizonGoalSelection) -> None:
        """Erfolgsmeldung: nur die tatsächlich geschriebenen Dateien, Themen, Zielarten, Zeilen."""
        files = [
            f"{label}: {path}" for label, path in (("Markdown", result.markdown_path), ("PDF", result.pdf_path)) if path
        ]
        lines = [
            "Kompetenzhorizont erfolgreich exportiert:",
            *files,
            "",
            f"Oberthemen: {', '.join(result.oberthemen)}",
            f"Inhalt: {goals_text(goals)}",
            f"Zeilen: {result.row_count}",
        ]
        notes: list[str] = []
        if result.removed_unavailable:
            notes.append(f"Nicht mehr verfügbare Themen aus der LZK entfernt: {', '.join(result.removed_unavailable)}")
        if not result.link_written:
            notes.append("Die Datei liegt außerhalb des Obsidian-Vaults; die LZK verlinkt sie deshalb nicht.")
        if notes:
            messagebox.showwarning(
                _LZK_TITLE, "\n".join(lines + ["", "Hinweis:"] + [f"- {n}" for n in notes]), parent=self._app
            )
        else:
            messagebox.showinfo(_LZK_TITLE, "\n".join(lines), parent=self._app)

    def export_adhoc(self, *, anchor_row_index: int, output_format: str) -> None:
        """ "Exportieren als… → Kompetenzhorizont": Ad-hoc-Export ohne Änderung an einer LZK."""
        is_pdf = output_format == FORMAT_PDF
        usecase = self._pdf_usecase if is_pdf else self._markdown_usecase
        if usecase is None:
            messagebox.showerror(_ADHOC_TITLE, REPORTLAB_MISSING_MESSAGE, parent=self._app)
            return
        table = self._app.current_table
        raw_days = list(self._app.raw_day_columns)
        try:
            options = self._topic_query.query(raw_day_columns=raw_days, anchor_row_index=anchor_row_index)
        except RuntimeError as exc:
            messagebox.showerror(_ADHOC_TITLE, str(exc), parent=self._app)
            return

        choice = self._ask_topics(options, with_pdf_layout=is_pdf)
        if choice is None or not choice.topics:
            return
        selection = choice.topics
        extension = ".pdf" if is_pdf else ".md"
        topics = options.ordered_selection(selection)
        default = usecase.default_adhoc_output_path(
            table, topics=topics, cutoff=options.cutoff, now=datetime.now(), extension=extension
        )
        output_path = self._ask_path(
            title=_ADHOC_TITLE, default=default, extension=extension, label="PDF" if is_pdf else "Markdown"
        )
        if output_path is None:
            return

        try:
            result = usecase.execute(
                table=table,
                raw_day_columns=raw_days,
                oberthemen=topics,
                cutoff=options.cutoff,
                output_path=output_path,
                export_date=date.today(),
                # Eine bereits existierende Zieldatei ist Merge-Quelle (der Leser liefert sonst []).
                merge_source=output_path,
                layout=choice.pdf_layout,
                goals=choice.goals,
            )
        except Exception as exc:
            messagebox.showerror(_ADHOC_TITLE, str(exc), parent=self._app)
            return
        messagebox.showinfo(
            _ADHOC_TITLE,
            f"{'PDF' if is_pdf else 'Markdown'} erfolgreich exportiert:\n{result.output_path}\n\n"
            f"Oberthemen: {', '.join(result.oberthemen)}\nInhalt: {goals_text(choice.goals)}\n"
            f"Zeilen: {result.row_count}",
            parent=self._app,
        )


def goals_text(goals: HorizonGoalSelection) -> str:
    """Zielarten für Meldungen, z. B. ``"Stundenziele, Teilziele"``."""
    return ", ".join(["Stundenziele", *(name for _kind, name in goals.included_fields())])
