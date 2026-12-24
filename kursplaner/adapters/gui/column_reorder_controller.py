from __future__ import annotations

import pathlib

from kursplaner.adapters.gui.dialog_services import messagebox
from kursplaner.adapters.gui.plan_partial_refresh import refresh_after_write
from kursplaner.adapters.gui.plan_tracked_write import run_plan_tracked_write
from kursplaner.core.domain.day_column import DayColumn
from kursplaner.core.domain.unterrichtsbesuch_policy import ub_link_stem
from kursplaner.core.ports.storage_errors import StorageError


class MainWindowColumnReorderController:
    """Owns day-column reordering actions for the main window."""

    def __init__(self, app):
        self.app = app
        deps = getattr(app, "gui_dependencies", None)
        if deps is None:
            raise RuntimeError("GUI Dependencies not available on app")
        self._tracked_write_uc = deps.tracked_write_usecase
        self._move_selected_columns_uc = deps.move_selected_columns

    def find_swap_partner(self, start_index: int, direction: int) -> int | None:
        return self._move_selected_columns_uc.find_swap_partner(self.app.day_columns, start_index, direction)

    @staticmethod
    def _has_ub_link(day: DayColumn) -> bool:
        return bool(ub_link_stem(day.yaml))

    def _requires_ub_confirmation(self, selected_index: int, partner_index: int) -> bool:
        if not (0 <= selected_index < len(self.app.day_columns)):
            return False
        if not (0 <= partner_index < len(self.app.day_columns)):
            return False
        selected_day = self.app.day_columns[selected_index]
        partner_day = self.app.day_columns[partner_index]
        return self._has_ub_link(selected_day) or self._has_ub_link(partner_day)

    def _confirm_ub_sensitive_move(self) -> bool:
        return bool(
            messagebox.askyesno(
                "Einheiten verschieben",
                "Mindestens eine der beiden Einheiten ist als Unterrichtsbesuch verknüpft.\n"
                "Beim Verschieben werden die UB-Referenzen und datumsbezogenen Verknüpfungen mit angepasst.\n\n"
                "Soll der Tausch trotzdem durchgeführt werden?",
                parent=self.app,
                default="no",
                icon="warning",
            )
        )

    def _run_tracked_write(
        self,
        *,
        label: str,
        action,
        extra_before: list[pathlib.Path] | None = None,
        extra_after: list[pathlib.Path] | None = None,
        extra_after_from_result=None,
    ):
        return run_plan_tracked_write(
            self.app,
            self._tracked_write_uc,
            label=label,
            action=action,
            extra_before=extra_before,
            extra_after=extra_after,
            extra_after_from_result=extra_after_from_result,
        )

    def move_selected_columns(self, direction: int):
        """Tauscht die ausgewählte Einheit mit der nächsten stattfindenden in *direction*.

        Danach werden nur die zwei getauschten Planzeilen neu eingelesen: der Tausch
        ändert deren Nutzlast und – bei Unterrichtsbesuchen – UB-Datei und
        UB-Verweis der Einheit (`MoveSelectedColumnsUseCase.execute`, Undo über
        `ub_paths_before`/`ub_paths`). Das Grid patcht der Diff-Refresh.
        """
        if self.app.current_table is None:
            return
        selected_index = self.app._get_single_selected_or_warn()
        if selected_index is None:
            return

        move_plan = self._move_selected_columns_uc.build_move_plan(
            self.app.day_columns,
            selected_index,
            direction,
        )
        if move_plan is None:
            return

        if self._requires_ub_confirmation(selected_index, move_plan.partner_index):
            if not self._confirm_ub_sensitive_move():
                return

        try:  # vor jedem Schreiben: ohne UB-Ordner lässt sich eine UB-Einheit nicht umdatieren
            ub_before = self._move_selected_columns_uc.ub_paths_before(
                self.app.current_table, move_plan.row_a, move_plan.row_b
            )
        except StorageError as exc:
            messagebox.showerror("Einheiten verschieben", str(exc), parent=self.app)
            return

        result = self._run_tracked_write(
            label="Einheiten verschieben",
            action=lambda: self._move_selected_columns_uc.execute(
                self.app.current_table,
                move_plan.row_a,
                move_plan.row_b,
            ),
            extra_before=list(ub_before),
            extra_after_from_result=lambda item: list(getattr(item, "ub_paths", ())),
        )
        if hasattr(result, "proceed") and not bool(getattr(result, "proceed", True)):
            messagebox.showerror(
                "Einheiten verschieben",
                getattr(result, "error_message", None) or "Verschieben fehlgeschlagen.",
                parent=self.app,
            )
            refresh_after_write(self.app, selected_index=selected_index)
            return

        refresh_after_write(
            self.app,
            selected_index=move_plan.partner_index,
            changed_rows={move_plan.row_a, move_plan.row_b},
        )
