"""Aktionen rund um den Fehler-/Warnzustand einer Einheit (Hauptfenster).

Bündelt die Aktionen, die am `DayColumn.status` einer Spalte hängen: „YAML-Kopf
reparieren“ für Fehler-Einheiten (früher ein Dialog beim Laden des Plans) und
die Warnungs-Aktionen. Jede Schreibaktion läuft über den einzigen Undo-Weg
`plan_tracked_write.run_plan_tracked_write` und danach über den einzigen
Refresh-Weg `plan_partial_refresh.refresh_after_write`.
"""

from __future__ import annotations

from kursplaner.adapters.gui.dialog_services import ChoiceOption, choicedialog, messagebox
from kursplaner.adapters.gui.plan_partial_refresh import refresh_after_write
from kursplaner.adapters.gui.plan_tracked_write import run_plan_tracked_write
from kursplaner.core.domain.day_column import DayColumn
from kursplaner.core.usecases.repair_lesson_yaml_frontmatter_usecase import REPAIR_KIND_CHOICES

REPAIR_TITLE = "YAML-Kopf reparieren"


class MainWindowUnitStatusController:
    """Aktionen für Fehler- und Warnzustand der ausgewählten Einheit."""

    def __init__(self, app):
        """Liest die benötigten Use Cases aus den GUI-Abhängigkeiten der App.

        Args:
            app: Hauptfenster mit ``gui_dependencies``, ``day_columns`` und Auswahl.
        """
        self.app = app
        deps = getattr(app, "gui_dependencies", None)
        if deps is None:
            raise RuntimeError("GUI Dependencies not available on app")
        self._tracked_write_uc = deps.tracked_write_usecase
        self._repair_uc = deps.repair_lesson_yaml_frontmatter_usecase

    def _selected_day(self) -> tuple[int, DayColumn] | None:
        """Einzeln ausgewählte Spalte (warnt sonst über die App) samt `DayColumn`."""
        if self.app.current_table is None:
            return None
        selected_index = self.app._get_single_selected_or_warn()
        if selected_index is None:
            return None
        return selected_index, self.app.day_columns[selected_index]

    def _ask_repair_type(self) -> str | None:
        """Fragt die Art für eine Datei ohne gültigen ``Stundentyp`` (Knopf je Art)."""
        options = [ChoiceOption(stundentyp, stundentyp) for stundentyp in REPAIR_KIND_CHOICES]
        return choicedialog.askchoice(
            REPAIR_TITLE,
            "Die Einheit hat keinen gültigen Stundentyp. Welche Art ist sie?",
            options,
            parent=self.app,
        )

    def repair_selected_unit_yaml(self) -> None:
        """Ergänzt den YAML-Kopf der ausgewählten Fehler-Einheit (undo-fähig).

        Nur für Ladefehler, die eine Reparatur beheben kann
        (`UnitLoadIssue.repairable`); sonst erklärt ein Hinweis, dass die Datei
        von Hand korrigiert werden muss. Fragt nur dann nach der Art, wenn der
        vorhandene Kopf keinen gültigen ``Stundentyp`` trägt.
        """
        selected = self._selected_day()
        if selected is None:
            return
        selected_index, day = selected
        issue = day.load_issue
        if issue is None or day.link is None:
            messagebox.showinfo(REPAIR_TITLE, "Die ausgewählte Einheit hat keinen Ladefehler.", parent=self.app)
            return
        if not issue.repairable:
            messagebox.showinfo(
                REPAIR_TITLE,
                f"Diesen Fehler kann die Reparatur nicht beheben:\n\n{issue.message}\n\n"
                "Bitte die Datei im Editor korrigieren und den Plan neu laden.",
                parent=self.app,
            )
            return
        link = day.link
        stundentyp = None
        if self._repair_uc.existing_type(link) is None:
            stundentyp = self._ask_repair_type()
            if stundentyp is None:
                return
        try:
            run_plan_tracked_write(
                self.app,
                self._tracked_write_uc,
                label=REPAIR_TITLE,
                action=lambda: self._repair_uc.execute(lesson_path=link, stundentyp=stundentyp),
                extra_before=[link],
            )
        except Exception as exc:
            messagebox.showerror(REPAIR_TITLE, str(exc), parent=self.app)
            return
        refresh_after_write(self.app, selected_index=selected_index, changed_rows={day.row_index})
