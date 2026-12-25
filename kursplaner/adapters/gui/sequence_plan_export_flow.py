"""GUI-Ablauf der Sequenzexporte aus „Exportieren als…“: Sequenzplan und Lernstrecke.

Orchestriert nur: (Lernstrecke: Dokument vorbereiten →) Speichern-Dialog →
Use Case → Meldung. Alle fachlichen Regeln (Sequenzauswahl, Satzformen,
Pflicht-Sequenzziel der Lernstrecke) liegen in den Use Cases
(`ExportTopicUnitsPdfUseCase`, `ExportLearningPathUseCase`). Ausgelagert aus
`action_controller.py`, damit dieser nicht weiter wächst (wie
`expected_horizon_export_flow.py`).

Beide Wege arbeiten mit `raw_day_columns` und dem stabilen ``row_index`` der
gewählten Spalte, damit ausgeblendete Spalten nicht im Export fehlen.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

from bw_gui.files import query as file_query

from kursplaner.adapters.gui.dialog_services import REPORTLAB_MISSING_MESSAGE, filedialog, messagebox
from kursplaner.adapters.gui.export_message import show_export_success
from kursplaner.adapters.gui.export_selection_dialog import FORMAT_PDF

_TITLE = "Exportieren als..."


class SequencePlanExportFlow:
    """Führt die Dialogfolge von Sequenzplan- und Lernstrecken-Export aus."""

    def __init__(self, app, *, pdf_usecase, markdown_usecase, learning_path_usecase) -> None:
        """Initialisiert den Ablauf.

        Args:
            app: Hauptfenster (liefert Tabelle, `raw_day_columns`,
                `sequence_fields_visible_var`, Elternfenster).
            pdf_usecase: PDF-`ExportTopicUnitsPdfUseCase` oder ``None`` ohne reportlab.
            markdown_usecase: Markdown-`ExportTopicUnitsPdfUseCase`.
            learning_path_usecase: `ExportLearningPathUseCase` oder ``None`` ohne reportlab.
        """
        self._app = app
        self._pdf_usecase = pdf_usecase
        self._markdown_usecase = markdown_usecase
        self._learning_path_usecase = learning_path_usecase

    def _ask_path(self, *, base_name: str, extension: str, label: str) -> Path | None:
        """Speichern-Dialog mit Vorschlag ``"<base_name>-Export JJJJ-MM-TT<extension>"``.

        Args:
            base_name: Exportart, z. B. ``"Sequenzplan"`` oder ``"Lernstrecke"``.
            extension: Dateiendung inkl. Punkt.
            label: Anzeigename des Dateityps.

        Returns:
            Der gewählte, aufgelöste Pfad oder ``None`` bei Abbruch.
        """
        selected = filedialog.asksaveasfilename(
            parent=self._app,
            title=_TITLE,
            defaultextension=extension,
            initialfile=f"{base_name}-Export {date.today().strftime('%Y-%m-%d')}{extension}",
            filetypes=[(label, f"*{extension}")],
        )
        return file_query.real_path(Path(selected).expanduser()) if selected else None

    def _show_success(self, text: str, *, leitkompetenzen_empty: bool, notices: tuple[str, ...]) -> None:
        """Erfolgsmeldung, bei Bedarf als Warnung mit den gemeinsamen Hinweisen.

        Hinweise: ausgeblendete Sequenzfelder und leere Leitkompetenzen (im
        Sequenzplan fehlt dann die Kompetenzzeile, in der Lernstrecke die
        „Wir“-Zeilen unter dem Sequenzziel), dazu die des Exports selbst.

        Args:
            text: Erfolgstext.
            leitkompetenzen_empty: Ob die Sequenz keine Leitkompetenzen hat.
            notices: Hinweise des Exports (`PublishedExport.notices`).
        """
        warnings: list[str] = []
        if not bool(self._app.sequence_fields_visible_var.get()):
            warnings.append("Die Sequenzfelder sind in der Ansicht aktuell ausgeblendet.")
        if leitkompetenzen_empty:
            warnings.append("Die Leitkompetenzen sind für diese Sequenz noch leer.")
        show_export_success(_TITLE, text, [*warnings, *notices], parent=self._app)

    def export_sequence_plan(self, *, row_index: int, output_format: str) -> None:
        """Sequenzplan (Tabelle) als PDF oder Markdown exportieren.

        Ein leeres Sequenzziel entfällt im Sequenzplan ohne Hinweis (Wunsch der
        Nutzerin 2026-11-29).

        Args:
            row_index: Stabiler Zeilenindex der ausgewählten Einheit.
            output_format: `FORMAT_PDF` oder `FORMAT_MARKDOWN`.
        """
        is_pdf = output_format == FORMAT_PDF
        usecase = self._pdf_usecase if is_pdf else self._markdown_usecase
        if usecase is None:
            messagebox.showerror(_TITLE, REPORTLAB_MISSING_MESSAGE, parent=self._app)
            return
        label = "PDF" if is_pdf else "Markdown"
        output_path = self._ask_path(base_name="Sequenzplan", extension=".pdf" if is_pdf else ".md", label=label)
        if output_path is None:
            return
        try:
            result = usecase.execute(
                table=self._app.current_table,
                day_columns=list(self._app.raw_day_columns),
                selected_row_index=row_index,
                output_path=output_path,
                export_date=date.today(),
            )
        except Exception as exc:
            messagebox.showerror(_TITLE, str(exc), parent=self._app)
            return
        self._show_success(
            f"{label} erfolgreich exportiert:\n{result.output_path}\n\n"
            f"Einheiten: {result.row_count}\nTitel: {result.title}",
            leitkompetenzen_empty=not result.leitkompetenzen,
            notices=result.notices,
        )

    def export_learning_path(self, *, row_index: int) -> None:
        """Lernstrecke (nur PDF) exportieren; ohne Sequenzziel vor dem Speichern-Dialog abbrechen.

        Args:
            row_index: Stabiler Zeilenindex der ausgewählten Einheit.
        """
        usecase = self._learning_path_usecase
        if usecase is None:
            messagebox.showerror(_TITLE, REPORTLAB_MISSING_MESSAGE, parent=self._app)
            return
        try:
            document = usecase.prepare(
                table=self._app.current_table,
                day_columns=list(self._app.raw_day_columns),
                selected_row_index=row_index,
            )
        except RuntimeError as exc:  # u. a. MissingSequenceGoalError
            messagebox.showerror(_TITLE, str(exc), parent=self._app)
            return
        output_path = self._ask_path(base_name=document.document_title, extension=".pdf", label="PDF")
        if output_path is None:
            return
        try:
            published = usecase.render(document, output_path)
        except Exception as exc:
            messagebox.showerror(_TITLE, str(exc), parent=self._app)
            return
        self._show_success(
            f"Lernstrecke erfolgreich exportiert:\n{published.path}\n\n"
            f"Thema: {document.sequence_topic}\nEinheiten: {len(document.stations)}",
            leitkompetenzen_empty=not document.goal_competencies,
            notices=published.notices,
        )
