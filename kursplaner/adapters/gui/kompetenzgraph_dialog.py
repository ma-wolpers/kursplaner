from __future__ import annotations

import dataclasses
import re

from bw_gui.contracts import EventResult, KeySpec
from bw_gui.runtime import WindowShortcutBinder, widgets
from bw_gui.runtime.overlay_stack import OverlayCategory
from bw_gui.theming import theme_canvas

from kursplaner.adapters.gui.dialog_services import messagebox
from kursplaner.adapters.gui.help_catalog import KOMPETENZGRAPH_HELP
from kursplaner.adapters.gui.kompetenzgraph_canvas_area import KompetenzGraphCanvasArea
from kursplaner.adapters.gui.kompetenzgraph_canvas_colors import assign_bereich_hues
from kursplaner.adapters.gui.kompetenzgraph_canvas_recenter import (
    recenter_on_selection,
    recenter_on_selection_if_offscreen,
)
from kursplaner.adapters.gui.kompetenzgraph_canvas_selection import (
    handle_double_click_or_enter,
    select_nearest_in_direction,
)
from kursplaner.adapters.gui.kompetenzgraph_diagnostics_banner import (
    KompetenzGraphDiagnosticsBanner,
    duplicate_title_summary,
)
from kursplaner.adapters.gui.kompetenzgraph_import_bar import CompetenceImportTarget, KompetenzGraphImportBar
from kursplaner.adapters.gui.kompetenzgraph_sidebar_tabs import KompetenzGraphSidebarTabs
from kursplaner.adapters.gui.kompetenzgraph_ui_state import KompetenzGraphUiState
from kursplaner.adapters.gui.kompetenzgraph_view_mode_toggle import KompetenzGraphViewModeToggle
from kursplaner.adapters.gui.popup_window import ScrollablePopupWindow
from kursplaner.core.domain.course_kc_context import CourseKcContext
from kursplaner.core.domain.kompetenzgraph_ebene import is_hauptkompetenz
from kursplaner.core.domain.kompetenzgraph_filter import KompetenzGraphFilter, compute_visible_node_ids
from kursplaner.core.domain.kompetenzgraph_layout import compute_layered_layout
from kursplaner.core.domain.kompetenzgraph_node import KompetenzNode
from kursplaner.core.domain.kompetenzgraph_view_mode import MODE_ABHAENGIGKEITEN
from kursplaner.core.ports.file_queries import FileQueries
from kursplaner.core.usecases.kompetenzgraph_load_body_usecase import LoadKompetenzNodeBodyUseCase
from kursplaner.core.usecases.kompetenzgraph_load_usecase import KompetenzGraphLoadResult
from kursplaner.core.usecases.kompetenzgraph_text_search_usecase import (
    KompetenzTextSearchIndex,
    compute_text_search_matches,
)
from kursplaner.core.usecases.kompetenzgraph_view_usecase import ComputeKompetenzGraphViewUseCase


class KompetenzGraphDialog(ScrollablePopupWindow):
    """Nicht-modales Popup für das Kompetenznetz mit interaktivem Canvas-Graphen.

    Nicht-modal (kein `grab_set()`/`wait_window()`), damit ein kopiertes
    `kc_verweis`-Zitat direkt ins Stundenziel-Feld des weiterhin
    bedienbaren Hauptfensters eingefügt werden kann. Jede Filter-/
    Ansichts-/Auswahländerung ruft ausschließlich `ComputeKompetenzGraphViewUseCase`
    (Filter/Matchingtiefe/Fokus) bzw. die reine Domain-Funktion
    `compute_layered_layout()` (Layout) auf -- keine eigene Verdrahtung
    dieser Schritte in dieser Klasse.

    View-Mode-Umschaltung als Segmented-Control (`Segmented.TButton`/
    `SegmentedActive.TButton`, dieselben von Blattwerk und Kursplaner
    gemeinsam genutzten `bw_gui`-Styles) sowie per Tastenkürzel
    (`Strg+Tab`, lokal auf dieses Popup beschränkt).
    """

    def __init__(
        self,
        master,
        *,
        load_result: KompetenzGraphLoadResult,
        initial_filter: KompetenzGraphFilter,
        compute_view_usecase: ComputeKompetenzGraphViewUseCase,
        load_body_usecase: LoadKompetenzNodeBodyUseCase | None,
        file_queries: FileQueries,
        theme_key: str | None = None,
        import_target: CompetenceImportTarget | None = None,
    ):
        # scrollable=False: Graph-Canvas und Sidebar (KompetenzGraphSidebarScroll) verwalten ihr
        # eigenes Scrollen bereits selbst -- ein zusaetzlicher, fensterweiter Scroll-Layer wuerde
        # nur konkurrierende Mausrad-Erfassung erzeugen (siehe kompetenzgraph_sidebar_scroll.py).
        super().__init__(
            master,
            title="Kompetenznetz",
            geometry="1180x720",
            minsize=(900, 560),
            theme_key=theme_key,
            scrollable=False,
            # Werkzeugfenster neben dem bedienbaren Hauptfenster: sperrt dessen Kuerzel nicht.
            overlay_category=OverlayCategory.NON_MODAL_POPUP,
        )
        self._snapshot = load_result.snapshot
        self._compute_view_usecase = compute_view_usecase
        self._state = KompetenzGraphUiState(
            filter=initial_filter, bereich_hues=assign_bereich_hues(self._snapshot.bereiche.keys())
        )
        self._text_search_index = KompetenzTextSearchIndex(load_body_usecase, file_queries=file_queries)
        self._last_view = None
        self._last_layout = None
        self._import_target = import_target
        self._haupt_ids = self._compute_haupt_ids()

        self._build_ui(load_result, load_body_usecase)
        self.apply_theme()
        theme_canvas(self.canvas, theme_key)
        WindowShortcutBinder(self).bind(
            KeySpec.parse("Ctrl+Tab (tolerate: Shift)"),
            self._on_toggle_view_mode_shortcut,
            binding_id="graph.view_mode",
            intent="graph.view_mode",
            allow_when_text_input=True,
        )
        self._refresh()
        self.canvas.focus_set()
        duplicates = duplicate_title_summary(load_result)
        if duplicates:
            self.after_idle(lambda: messagebox.showwarning("Doppelte Kompetenz-Titel", duplicates, parent=self))

    def _requires_close_confirmation(self) -> bool:
        """Reine Leseansicht ohne ungespeicherten Zustand -- schließt immer ohne Rückfrage."""
        return False

    def _build_ui(
        self, load_result: KompetenzGraphLoadResult, load_body_usecase: LoadKompetenzNodeBodyUseCase | None
    ) -> None:
        root = widgets.Frame(self.content, padding=8)
        root.pack(fill="both", expand=True)

        self._diagnostics_banner = KompetenzGraphDiagnosticsBanner(root)
        self._diagnostics_banner.update(load_result)

        paned = widgets.Panedwindow(root, orient="horizontal")
        paned.pack(fill="both", expand=True)

        self._sidebar_tabs = KompetenzGraphSidebarTabs(
            paned,
            snapshot=self._snapshot,
            initial_filter=self._state.filter,
            on_filter_changed=self._on_filter_changed,
            on_text_search_triggered=self._on_text_search_triggered,
            load_body_usecase=load_body_usecase,
        )
        paned.add(self._sidebar_tabs.notebook, weight=0)

        right = widgets.Frame(paned)
        paned.add(right, weight=1)

        toolbar = widgets.Frame(right)
        toolbar.pack(fill="x", pady=(0, 6))
        self._view_mode_toggle = KompetenzGraphViewModeToggle(
            toolbar,
            initial_mode=self._state.view_mode,
            on_mode_selected=self._on_view_mode_selected,
            mode_help_text={MODE_ABHAENGIGKEITEN: KOMPETENZGRAPH_HELP["abhaengigkeiten_ansicht"]},
        )
        self._import_bar = KompetenzGraphImportBar(
            toolbar,
            state=self._state,
            snapshot=self._snapshot,
            current_view=lambda: self._last_view,
            on_marks_changed=self._reapply_selection,
            target=self._import_target,
        )

        canvas_area = KompetenzGraphCanvasArea(
            right,
            on_node_click=self._on_node_selected,
            on_node_double_click=self._on_node_double_clicked,
            on_arrow_direction=self._on_arrow_direction,
            on_enter_key=self._on_enter_key,
            on_node_mark=self._import_bar.toggle,
            on_space_key=self._on_space_key,
        )
        self.canvas = canvas_area.canvas
        self._renderer = canvas_area.renderer
        self._zoom_pan = canvas_area.zoom_pan

    def set_import_target(self, target: CompetenceImportTarget | None) -> None:
        """Bindet ein neues Übernahme-Ziel; Filter und Markierung bleiben erhalten."""
        self._import_target = target
        self._haupt_ids = self._compute_haupt_ids()
        self._import_bar.set_target(target)

    def _compute_haupt_ids(self) -> frozenset[str]:
        """Hauptkompetenzen im KC-Kontext des Übernahme-Ziels (doppelter Rahmen; dieselbe Regel wie die Sperre)."""
        context = self._import_target.kc_context() if self._import_target is not None else CourseKcContext()
        return frozenset(node_id for node_id, node in self._snapshot.nodes.items() if is_hauptkompetenz(node, context))

    def _on_space_key(self, _event) -> EventResult:
        """Leertaste: Übernahme-Markierung des gewählten Knotens umschalten."""
        if self._state.selected_id is not None:
            self._import_bar.toggle(self._state.selected_id)
        return EventResult.HANDLED

    def _on_toggle_view_mode_shortcut(self, _event) -> EventResult:
        """Strg+Tab: zyklisch zur nächsten Ansicht (`next_mode()`, mit Wraparound über alle `VIEW_MODES`)."""
        self._on_view_mode_selected(self._view_mode_toggle.next_mode())
        return EventResult.HANDLED

    def _on_view_mode_selected(self, mode_key: str) -> None:
        if mode_key == self._state.view_mode:
            return
        self._state.view_mode = mode_key
        self._view_mode_toggle.refresh(mode_key)
        self._refresh()
        self.canvas.focus_set()

    def _on_filter_changed(self, new_structural_filter: KompetenzGraphFilter) -> None:
        """Übernimmt eine strukturelle Filteränderung, OHNE die Textsuchfelder zurückzusetzen.

        `KompetenzGraphFilterPanel.current_filter()` baut bei jeder eigenen
        Interaktion einen komplett neuen `KompetenzGraphFilter` aus seinen
        eigenen Widgets zusammen -- ohne diesen Merge würden Jahrgangs-/
        Fach-/etc.-Änderungen die zuletzt gesuchten Textfelder stillschweigend
        auf die Default-Werte zurücksetzen.
        """
        self._state.filter = dataclasses.replace(
            new_structural_filter,
            text_query=self._state.filter.text_query,
            text_search_kc_verweis=self._state.filter.text_search_kc_verweis,
            text_search_titel=self._state.filter.text_search_titel,
            text_search_beispiel=self._state.filter.text_search_beispiel,
            text_search_rest=self._state.filter.text_search_rest,
        )
        self._refresh()

    def _on_text_search_triggered(
        self,
        raw_text: str,
        compiled_pattern: re.Pattern[str] | None,
        text_search_kc_verweis: bool,
        text_search_titel: bool,
        text_search_beispiel: bool,
        text_search_rest: bool,
    ) -> None:
        """Wertet die Textsuche aus -- ausschließlich auf Klick des "Suchen"-Buttons/Enter im Feld.

        Ein ungültiges, nicht-leeres Regex lässt die sichtbare Menge exakt
        wie vor dem Klick (der rote Rahmen im Suchfeld zeigt den Fehler
        bereits an) -- kein stiller Fallback, keine Änderung.
        """
        if not raw_text:
            self._state.text_search_matches = None
            self._refresh()
            return
        if compiled_pattern is None:
            return

        candidate_ids = compute_visible_node_ids(self._snapshot, self._state.filter)
        self._state.filter = dataclasses.replace(
            self._state.filter,
            text_query=raw_text,
            text_search_kc_verweis=text_search_kc_verweis,
            text_search_titel=text_search_titel,
            text_search_beispiel=text_search_beispiel,
            text_search_rest=text_search_rest,
        )
        self._state.text_search_matches = compute_text_search_matches(
            self._snapshot, candidate_ids, self._state.filter, self._text_search_index
        )
        self._refresh()

    def _render_detail_panel(self, node) -> None:
        """Delegiert an `KompetenzGraphSidebarTabs.render_detail_panel()` -- aktualisiert nur den
        Inhalt, wechselt bewusst NICHT den aktiven Sidebar-Tab (siehe dortiger Docstring)."""
        self._sidebar_tabs.render_detail_panel(node)

    def _on_node_selected(self, node_id: str) -> None:
        """Einfacher Klick: ändert nur die Selektion, niemals die sichtbare Menge -- siehe `_reapply_selection()`."""
        self._state.selected_id = node_id
        self._render_detail_panel(self._snapshot.nodes.get(node_id))
        self._reapply_selection()
        self.canvas.focus_set()

    def _selected_node(self) -> KompetenzNode | None:
        """Liefert den aktuell ausgewählten `KompetenzNode` (`None` ohne Auswahl) -- bündelt den
        `str | None`-Guard vor `MappingProxyType.get()`, statt ihn an mehreren Aufrufstellen zu wiederholen."""
        return self._snapshot.nodes.get(self._state.selected_id) if self._state.selected_id is not None else None

    def _on_node_double_clicked(self, node_id: str) -> None:
        """Doppelklick: togglet den Fokus (siehe `kompetenzgraph_canvas_selection.py`) -- kann die sichtbare Menge ändern."""
        handle_double_click_or_enter(self._state, node_id)
        self._render_detail_panel(self._selected_node())
        self._recompute_and_redraw()
        recenter_on_selection(self.canvas, self._state.selected_id)
        self.canvas.focus_set()

    def _on_enter_key(self, _event) -> EventResult:
        """Enter: togglet den Fokus wie ein Doppelklick, zentriert die Ansicht danach auf den Knoten
        (das Layout wird beim Fokus-Toggle neu berechnet, der Knoten kann woanders landen)."""
        handle_double_click_or_enter(self._state)
        self._recompute_and_redraw()
        recenter_on_selection(self.canvas, self._state.selected_id)
        return EventResult.HANDLED

    def _on_arrow_direction(self, direction: tuple[float, float]) -> None:
        """Pfeiltaste: bewegt die Auswahl mittels `select_nearest_in_direction()`, zentriert bei Erfolg.

        Ändert nur die Selektion, daher `_reapply_selection()` statt Neuberechnung.
        """
        if self._last_layout is None or self._last_view is None:
            return
        if not select_nearest_in_direction(self._state, self._last_layout, self._last_view, direction):
            return
        self._render_detail_panel(self._selected_node())
        self._reapply_selection()
        recenter_on_selection(self.canvas, self._state.selected_id)

    def _refresh(self) -> None:
        """Berechnet die Sichtbarkeits-Ansicht neu und synchronisiert Canvas + Detailbereich.

        Gültigkeitsregel: verschwindet die Auswahl/der Fokus durch einen Filter-/Ansichtswechsel
        aus der sichtbaren Menge, wird sie automatisch aufgehoben (keine Geisterauswahl)."""
        view = self._current_view()
        if self._state.selected_id is not None and self._state.selected_id not in view.visible.all_ids:
            self._state.selected_id = None
        if self._state.focus_id is not None and self._state.focus_id not in view.visible.all_ids:
            self._state.focus_id = None

        self._recompute_and_redraw()
        self._render_detail_panel(self._selected_node())

    def _current_view(self):
        return self._compute_view_usecase.execute(
            self._snapshot,
            self._state.filter,
            self._state.view_mode,
            self._state.focus_id,
            text_search_matches=self._state.text_search_matches,
        )

    def _recompute_and_redraw(self) -> None:
        """Berechnet Sichtbarkeit + Layout frisch und zeichnet den Canvas neu.

        Genutzt bei Filter-/Ansichtswechseln und Fokus-Toggles -- diese
        KÖNNEN die sichtbare Menge verändern. Für reine Selektions-
        änderungen (Klick, Pfeiltasten) siehe `_reapply_selection()`.
        """
        view = self._current_view()
        layout = compute_layered_layout(
            self._snapshot, self._state.view_mode, view.visible.all_ids, view.visible_bereich_ids
        )
        self._last_view = view
        self._last_layout = layout
        self._render_canvas(view, layout)
        recenter_on_selection_if_offscreen(self.canvas, self._state.selected_id)

    def _reapply_selection(self) -> None:
        """Zeichnet mit der zwischengespeicherten Momentaufnahme neu, OHNE Sichtbarkeit/Layout neu zu berechnen.

        Eine reine Selektionsänderung verändert nachweislich weder die sichtbare Menge noch das
        Layout -- das Überspringen der teuren Pipeline ist der zentrale Fix gegen die frühere
        Navigations-Ruckelei. Fällt defensiv auf `_recompute_and_redraw()` zurück, falls noch
        keine Momentaufnahme existiert (praktisch unerreichbar, `_refresh()` läuft im Konstruktor)."""
        if self._last_view is None or self._last_layout is None:
            self._recompute_and_redraw()
            return
        self._render_canvas(self._last_view, self._last_layout)

    def _render_canvas(self, view, layout) -> None:
        """Gemeinsamer Render-Aufruf für `_recompute_and_redraw()` und `_reapply_selection()`."""
        self._renderer.render(
            self._snapshot,
            view,
            layout,
            mode_key=self._state.view_mode,
            selected_id=self._state.selected_id,
            focus_id=self._state.focus_id,
            bereich_hues=self._state.bereich_hues,
            marked_ids=self._state.marked_ids,
            haupt_ids=self._haupt_ids,
        )
        self._zoom_pan.reapply_zoom()
        self._zoom_pan.reapply_label_visibility()


def ask_kompetenz_graph(
    master,
    *,
    load_result: KompetenzGraphLoadResult,
    initial_filter: KompetenzGraphFilter,
    compute_view_usecase: ComputeKompetenzGraphViewUseCase,
    load_body_usecase: LoadKompetenzNodeBodyUseCase | None,
    file_queries: FileQueries,
    theme_key: str | None = None,
    import_target: CompetenceImportTarget | None = None,
) -> KompetenzGraphDialog:
    """Öffnet das Kompetenzgraph-Popup nicht-modal und gibt die Dialog-Instanz zurück.

    Anders als die übrigen `ask_xyz(...)`-Konvenienzfunktionen im Projekt
    blockiert dies NICHT über `wait_window()` und liefert kein
    `Result`-Objekt -- das Popup ist ein dauerhaft geöffnetes,
    nicht-modales Fenster, kein einmaliger Eingabedialog. Der Aufrufer
    (`action_controller.py::show_kompetenzgraph`) registriert die
    zurückgegebene Instanz explizit als `dialog.non_blocking`.
    """
    return KompetenzGraphDialog(
        master,
        load_result=load_result,
        initial_filter=initial_filter,
        compute_view_usecase=compute_view_usecase,
        load_body_usecase=load_body_usecase,
        file_queries=file_queries,
        theme_key=theme_key,
        import_target=import_target,
    )
