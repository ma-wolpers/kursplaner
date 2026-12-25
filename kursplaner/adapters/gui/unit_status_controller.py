"""Aktionen rund um den Fehler-/Warnzustand einer Einheit (Hauptfenster).

Bündelt die Aktionen, die am `DayColumn.status` einer Spalte hängen: „YAML-Kopf
reparieren“ für Fehler-Einheiten (früher ein Dialog beim Laden des Plans) und
die Warnungs-Aktionen. Jede Schreibaktion läuft über den einzigen Undo-Weg
`plan_tracked_write.run_plan_tracked_write` und danach über den einzigen
Refresh-Weg `plan_partial_refresh.refresh_after_write`.
"""

from __future__ import annotations

import pathlib
from typing import Callable

from bw_gui.files import query as file_query

from kursplaner.adapters.gui.dialog_services import ChoiceOption, choicedialog, messagebox, simpledialog
from kursplaner.adapters.gui.plan_partial_refresh import refresh_after_write
from kursplaner.adapters.gui.plan_tracked_write import run_plan_tracked_write
from kursplaner.core.domain.day_column import DayColumn
from kursplaner.core.usecases.repair_lesson_yaml_frontmatter_usecase import REPAIR_KIND_CHOICES
from kursplaner.core.usecases.unit_warnings_usecase import warning_text_violation

REPAIR_TITLE = "YAML-Kopf reparieren"
WARNING_ADD_TITLE = "Warnung hinzufügen"
WARNING_EDIT_TITLE = "Warnung bearbeiten"
WARNING_DELETE_TITLE = "Warnung löschen"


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
        self._warnings_uc = deps.unit_warnings_usecase

    def _selected_day(self) -> tuple[int, DayColumn] | None:
        """Einzeln ausgewählte Spalte (warnt sonst über die App) samt `DayColumn`."""
        if self.app.current_table is None:
            return None
        selected_index = self.app._get_single_selected_or_warn()
        if selected_index is None:
            return None
        return selected_index, self.app.day_columns[selected_index]

    def _tracked_write(self, label: str, action: Callable[[], object], lesson_path: pathlib.Path) -> bool:
        """Führt eine Schreibaktion als Undo-Eintrag aus und aktualisiert die Spalte.

        Einziger Schreibweg dieses Controllers (Guardrail `tools/ci/guardrail_checks.py`).

        Returns:
            ``True`` bei Erfolg; ein Fehler wird als Meldung gezeigt.
        """
        try:
            run_plan_tracked_write(
                self.app, self._tracked_write_uc, label=label, action=action, extra_before=[lesson_path]
            )
        except Exception as exc:
            messagebox.showerror(label, str(exc), parent=self.app)
            return False
        selected = self._selected_index_for(lesson_path)
        refresh_after_write(self.app, selected_index=selected)
        return True

    def _selected_index_for(self, lesson_path: pathlib.Path) -> int | None:
        """Spaltenposition der einzeln ausgewählten Spalte, wenn sie *lesson_path* zeigt."""
        indices = list(self.app.selected_day_indices)
        if len(indices) == 1 and 0 <= indices[0] < len(self.app.day_columns):
            link = self.app.day_columns[indices[0]].link
            if link is not None and file_query.real_path(link) == file_query.real_path(lesson_path):
                return indices[0]
        return None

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
        _index, day = selected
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
        self._tracked_write(
            REPAIR_TITLE, lambda: self._repair_uc.execute(lesson_path=link, stundentyp=stundentyp), link
        )

    def _selected_loadable_unit(self, title: str) -> pathlib.Path | None:
        """Pfad der einzeln ausgewählten, ladbaren Einheit; sonst Hinweis und ``None``.

        Warnungen gibt es nur in Einheiten mit Datei, deren YAML ladbar ist: In
        einer Fehler-Einheit würde jedes Speichern den kaputten Kopf ersetzen.
        """
        selected = self._selected_day()
        if selected is None:
            return None
        _index, day = selected
        if not day.is_valid_unterricht_file or day.link is None:
            messagebox.showinfo(title, "Die ausgewählte Spalte hat keine Einheitsdatei.", parent=self.app)
            return None
        if day.load_issue is not None:
            messagebox.showinfo(
                title, "Die Einheit ist nicht ladbar. Bitte zuerst den Fehler beheben.", parent=self.app
            )
            return None
        return day.link

    def _ask_warning_text(self, title: str, initial: str = "") -> str | None:
        """Fragt einen Warnungstext; ungültige Eingaben erklärt der Dialog selbst."""
        text = simpledialog.askstring(
            title, "Warnung:", initialvalue=initial, validate=warning_text_violation, parent=self.app
        )
        return None if text is None else text.strip()

    def _choose_warning(self, title: str, warnings: tuple[str, ...]) -> int | None:
        """Position der gewählten Warnung (ohne Rückfrage bei genau einer)."""
        if len(warnings) == 1:
            return 0
        options = [ChoiceOption(str(index), text) for index, text in enumerate(warnings)]
        key = choicedialog.askchoice(title, "Welche Warnung?", options, parent=self.app)
        return None if key is None else int(key)

    def _existing_warnings(self, title: str, lesson_path: pathlib.Path) -> tuple[str, ...] | None:
        """Warnungen der Einheit; ohne Warnung Hinweis und ``None``."""
        warnings = self._warnings_uc.warnings(lesson_path)
        if not warnings:
            messagebox.showinfo(title, "Die ausgewählte Einheit hat keine Warnung.", parent=self.app)
            return None
        return warnings

    def add_warning(self) -> None:
        """Versieht die ausgewählte Einheit mit einer weiteren Warnung (undo-fähig)."""
        lesson_path = self._selected_loadable_unit(WARNING_ADD_TITLE)
        if lesson_path is None:
            return
        text = self._ask_warning_text(WARNING_ADD_TITLE)
        if text is None:
            return
        self._tracked_write(WARNING_ADD_TITLE, lambda: self._warnings_uc.add(lesson_path, text), lesson_path)

    def edit_warning(self) -> None:
        """Ändert eine Warnung der ausgewählten Einheit (Auswahl bei mehreren, undo-fähig)."""
        lesson_path = self._selected_loadable_unit(WARNING_EDIT_TITLE)
        warnings = None if lesson_path is None else self._existing_warnings(WARNING_EDIT_TITLE, lesson_path)
        if lesson_path is None or warnings is None:
            return
        index = self._choose_warning(WARNING_EDIT_TITLE, warnings)
        if index is None:
            return
        text = self._ask_warning_text(WARNING_EDIT_TITLE, warnings[index])
        if text is None or text == warnings[index]:
            return
        self._tracked_write(
            WARNING_EDIT_TITLE, lambda: self._warnings_uc.replace(lesson_path, index, text), lesson_path
        )

    def delete_warning(self) -> None:
        """Löscht eine Warnung der ausgewählten Einheit nach Rückfrage (undo-fähig)."""
        lesson_path = self._selected_loadable_unit(WARNING_DELETE_TITLE)
        warnings = None if lesson_path is None else self._existing_warnings(WARNING_DELETE_TITLE, lesson_path)
        if lesson_path is None or warnings is None:
            return
        index = self._choose_warning(WARNING_DELETE_TITLE, warnings)
        if index is None:
            return
        if not messagebox.askyesno(WARNING_DELETE_TITLE, f"Warnung löschen?\n\n{warnings[index]}", parent=self.app):
            return
        self._tracked_write(WARNING_DELETE_TITLE, lambda: self._warnings_uc.remove(lesson_path, index), lesson_path)
