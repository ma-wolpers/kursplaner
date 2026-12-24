"""Sichtbarer E2E-Lauf in der gebauten Umgebung: Fehler/Warnungen, Nachrücken, Ausfall-Verschieben.

Aufruf (über `run.py`): ``python drive_gui.py <Code-Kopie> <Plandatei>``. Läuft in der
Code-Kopie (nie im Arbeits-Repo, siehe `build_env`). Nur die Dialoge werden durch
vorgegebene Antworten ersetzt (`dialog_services` – alle Controller teilen diese
Instanzen); Intents, Use Cases, Undo und Dateien sind die echte App. Jeder
unerwartete Dialog und jede Fehlermeldung zählen als Fehlschlag. Exit-Code 0 nur,
wenn alle Prüfungen bestehen.
"""

from __future__ import annotations

import os
import sys
import traceback
from pathlib import Path

copy_root = Path(sys.argv[1]).resolve()
PLAN = Path(sys.argv[2]).resolve()
os.environ["APPDATA"] = str(copy_root.parent / "appdata")
os.chdir(copy_root)
sys.path.insert(0, str(copy_root))

from kursplaner.adapters.bootstrap.wiring import build_gui_dependencies  # noqa: E402
from kursplaner.adapters.gui import dialog_services as ds  # noqa: E402
from kursplaner.adapters.gui.main_window import KursplanerApp  # noqa: E402
from kursplaner.adapters.gui.ui_intents import UiIntent  # noqa: E402
from kursplaner.core.domain.unit_status import UnitStatusLevel  # noqa: E402

# Kursplaner ist zusätzlich bearbeitbar installiert (-e .). Die Kopie gewinnt, weil
# sie vorne in sys.path steht; käme der Code doch aus dem Arbeits-Repo, prüfte der
# Lauf unbemerkt anderen Code – dann sofort abbrechen.
_LOADED_FROM = Path(sys.modules["kursplaner"].__file__).resolve()
if not _LOADED_FROM.is_relative_to(copy_root):
    raise SystemExit(f"Falscher Kursplaner-Code geladen: {_LOADED_FROM} liegt nicht in der Kopie {copy_root}.")

UNITS = PLAN.parent / "Einheiten"
WORKSPACE = PLAN.parents[2]  # Arbeitsbereich der Umgebung (enthält Unterricht/ und den UB-Ordner)
STEP_MS = 1500
UNEXPECTED = "UNERWARTET"

answers: dict[str, list] = {"askyesno": [], "askyesnocancel": [], "askstring": [], "askchoice": []}
dialog_log: list[str] = []
results: list[tuple[bool, str, str]] = []


def _answer(kind: str, title: str):
    """Nächste vorgegebene Antwort; ohne Vorgabe gilt der Dialog als unerwartet (Abbruch)."""
    if not answers[kind]:
        dialog_log.append(f"{UNEXPECTED} {kind} '{title}'")
        return None
    value = answers[kind].pop(0)
    dialog_log.append(f"{kind} '{title}' -> {value!r}")
    return value


def _message(kind: str, title: str, message: str = "") -> None:
    prefix = f"{UNEXPECTED} " if kind != "showinfo" else ""
    dialog_log.append(f"{prefix}{kind} '{title}': {message}")


ds.messagebox.askyesno = lambda title, *a, **k: _answer("askyesno", title)
ds.messagebox.askyesnocancel = lambda title, *a, **k: _answer("askyesnocancel", title)
ds.simpledialog.askstring = lambda title, *a, **k: _answer("askstring", title)
ds.choicedialog.askchoice = lambda title, *a, **k: _answer("askchoice", title)
for _kind in ("showinfo", "showerror", "showwarning"):
    setattr(ds.messagebox, _kind, lambda title, message="", *a, _k=_kind, **kw: _message(_k, title, message))


def check(name: str, ok: bool, detail: object = "") -> None:
    """Hält ein Prüfergebnis fest und gibt es sofort aus."""
    results.append((bool(ok), name, str(detail)))
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  [{detail}]"), flush=True)


app = KursplanerApp(dependencies=build_gui_dependencies(copy_root))


def col(stem: str) -> int:
    return next(index for index, day in enumerate(app.day_columns) if stem in day.inhalt)


def day(stem: str):
    return app.day_columns[col(stem)]


def select(stem: str) -> None:
    app._set_single_column_selection(col(stem), ensure_visible=True)


def plan_rows() -> list[tuple[str, ...]]:
    return [tuple(row[:3]) for row in app.current_table.rows]


def row_of(stem: str) -> int | None:
    return next((index for index, row in enumerate(plan_rows()) if stem in row[1]), None)


def text(stem: str) -> str:
    return (UNITS / f"{stem}.md").read_text(encoding="utf-8")


def step_open() -> None:
    app.lesson_tree.selection_set(str(PLAN))
    app.lesson_tree.focus(str(PLAN))
    app.overview_controller.load_selected_table()
    check("Kurs mit kaputten Einheiten öffnet", app.current_table is not None and len(app.day_columns) == 11)
    check("aa0001 unauffällig", day("aa0001").status.level is UnitStatusLevel.NONE)
    check("aa0002 Warnung", day("aa0002").status.is_warning, day("aa0002").status)
    check("aa0003 Fehler, reparierbar", day("aa0003").status.is_error and day("aa0003").load_issue.repairable)
    check("aa0004 Fehler, nicht reparierbar", day("aa0004").status.is_error and not day("aa0004").load_issue.repairable)
    check("fehlt00 Fehler 'Datei nicht gefunden'", day("fehlt00").status.messages == ("Datei nicht gefunden",))
    states = {stem: app.grid_renderer._header_visual_state(col(stem))[1] for stem in ("aa0002", "aa0003", "aa0005")}
    check("Kopfzustände warning/error/lzk", states == {"aa0002": "warning", "aa0003": "error", "aa0005": "lzk"}, states)
    check("Zeile 'Rohtext' sichtbar", "Rohtext" in app.row_labels, list(app.row_labels))
    tip = app.grid_renderer._tooltip_text(col("aa0002"))
    check("Tooltip zeigt Warnung", "Warnung: Material fehlt noch" in tip, tip)
    check("fehler in aa0003 geschrieben", text("aa0003").startswith('---\nfehler: "Fehlende YAML-Felder'))
    check("fehler in aa0004 geschrieben", "\nfehler: " in text("aa0004"))


def step_repair() -> None:
    select("aa0003")
    answers["askchoice"].append("Unterricht")
    app._handle_ui_intent(UiIntent.UNIT_REPAIR_YAML)
    check("Reparatur: aa0003 ladbar", day("aa0003").status.level is UnitStatusLevel.NONE, day("aa0003").status)
    repaired = text("aa0003")
    check(
        "Reparatur: Body erhalten, fehler weg",
        repaired.endswith("# Notizen ohne YAML-Kopf\nHier fehlt der Kopf.\n") and "fehler" not in repaired,
        repaired[:120],
    )


def step_warnings() -> None:
    select("aa0001")
    answers["askstring"].append("Raum 204 prüfen")
    app._handle_ui_intent(UiIntent.WARNING_ADD)
    check("Warnung hinzugefügt", day("aa0001").status.messages == ("Raum 204 prüfen",), day("aa0001").status)
    select("aa0002")
    answers["askstring"].append("Material liegt bereit")
    app._handle_ui_intent(UiIntent.WARNING_EDIT)
    check("Warnung bearbeitet", day("aa0002").status.messages == ("Material liegt bereit",), day("aa0002").status)
    answers["askyesno"].append(True)
    app._handle_ui_intent(UiIntent.WARNING_DELETE)
    check("Warnung gelöscht", day("aa0002").status.level is UnitStatusLevel.NONE, day("aa0002").status)
    app._handle_ui_intent(UiIntent.TOOLBAR_UNDO)
    check("Undo stellt Warnung wieder her", day("aa0002").status.messages == ("Material liegt bereit",))


def step_delete_pull() -> None:
    select("aa0001")
    answers["askyesno"].append(True)
    answers["askyesnocancel"].append(True)
    app._handle_ui_intent(UiIntent.TOOLBAR_CLEAR)
    print("  nachher:", [row[1] for row in plan_rows()], flush=True)
    check("Löschen: aa0001-Datei weg", not (UNITS / "aa0001.md").exists())
    check("Nachrücken: aa0002 auf Termin 1", row_of("aa0002") == 0, row_of("aa0002"))
    check("Nachrücken: aa0003 auf Termin 2", row_of("aa0003") == 1, row_of("aa0003"))
    check("Fehler-Einheit aa0004 bleibt", row_of("aa0004") == 3, row_of("aa0004"))
    check("LZK bleibt", row_of("aa0005") == 4, row_of("aa0005"))
    check("UB bleibt", row_of("aa0006") == 5, row_of("aa0006"))
    check("Link ohne Datei bleibt", row_of("fehlt00") == 7, row_of("fehlt00"))
    check("Nachrücken endet an der Lücke", row_of("aa0009") == 10, row_of("aa0009"))


def step_ausfall_lzk() -> None:
    select("aa0005")
    answers["askchoice"].append("shift")
    answers["askstring"].append("Krank")
    app._handle_ui_intent(UiIntent.TOOLBAR_AUSFALL)
    check("Ausfall-Marker auf altem LZK-Termin", plan_rows()[4][2] == "X Krank", plan_rows()[4])
    check("LZK wandert mit", (row_of("aa0005") or 0) > 5, row_of("aa0005"))
    check("UB bleibt beim LZK-Ausfall stehen", row_of("aa0006") == 5, row_of("aa0006"))
    warnings = day("aa0005").status.messages
    check("LZK bekommt Warnung", any(w.startswith("Wegen Ausfall am") for w in warnings), warnings)


def step_ausfall_ub() -> None:
    old_ub = next(WORKSPACE.rglob("ub 27-01-21.md"), None)
    select("aa0006")
    answers["askchoice"].append("shift")
    answers["askstring"].append("Konferenz")
    app._handle_ui_intent(UiIntent.TOOLBAR_AUSFALL)
    new_row = row_of("aa0006")
    new_date = plan_rows()[new_row][0] if new_row is not None else ""
    expected = "ub " + "-".join(reversed(new_date.split("-")))
    ub_files = sorted(path.stem for path in WORKSPACE.rglob("ub *.md"))
    check("UB-Einheit verschoben", (new_row or 0) > 5, new_row)
    check("alte UB-Datei umbenannt", old_ub is not None and not old_ub.exists(), ub_files)
    check("UB-Datei trägt neues Datum", expected in ub_files, (expected, ub_files))
    check("UB-Einheit verweist auf neue Datei", f"[[{expected}]]" in text("aa0006"))


def step_restore_pull() -> None:
    cancel_index = next(index for index, d in enumerate(app.day_columns) if d.thema_ausfall == "X Krank")
    app._set_single_column_selection(cancel_index, ensure_visible=True)
    answers["askyesno"].append(True)
    answers["askyesnocancel"].append(True)
    app._handle_ui_intent(UiIntent.TOOLBAR_AUSFALL)
    after = plan_rows()
    print("  nachher:", [(row[1], row[2]) for row in after], flush=True)
    check("Rücknahme: Marker weg", "X Krank" not in [row[2] for row in after])
    check("Rücknahme: Termin wieder gefüllt", after[4][1] != "", after[4])
    check("Rücknahme: Link ohne Datei rückt nicht nach", "fehlt00" not in after[4][1], after[4])


def _too_wide_cells() -> list[str]:
    """Zellen, die mehr Breite anfordern als ihre Spalte (dann liefe das Grid gegen die Kopfzeile)."""
    app.update_idletasks()
    width = app.day_column_width
    return [
        f"{key}: {cell.winfo_reqwidth()}px" for key, cell in app.cell_widgets.items() if cell.winfo_reqwidth() > width
    ]


def step_text_font() -> None:
    """Einstellung „Schrift der Textfelder“: Zellen folgen ihr und passen bei jeder Schrift in ihre Spalte."""
    from bw_gui.dialogs import TEXT_FONT_FAMILY_KEY, TEXT_FONT_SIZE_KEY
    from bw_gui.theming import TEXT_FONT_ITALIC_NAME, TEXT_FONT_NAME

    from kursplaner.core.config.ui_preferences_store import TextFontSettings

    fonts = {str(cell.cget("font")) for cell in app.cell_widgets.values()}
    check("Zellen nutzen die Textfeld-Schrift", fonts <= {TEXT_FONT_NAME, TEXT_FONT_ITALIC_NAME}, fonts)
    check("Standardschrift: Zellen passen in die Spalte", not _too_wide_cells(), _too_wide_cells()[:3])
    controller = app.path_settings_controller
    for family, size in (("Segoe UI", 20), ("Consolas", 20), ("Consolas", 10)):
        values = {TEXT_FONT_FAMILY_KEY: family, TEXT_FONT_SIZE_KEY: size}
        controller.on_text_font_live(values)
        controller.on_shared_settings_commit(values)
        too_wide = _too_wide_cells()
        check(f"{family} {size} pt: Zellen passen in die Spalte", not too_wide, too_wide[:3])
    stored = app.ui_preferences.load_text_font_settings()
    check("Schrift gespeichert", stored == TextFontSettings("Consolas", 10), stored)


STEPS = [
    step_open,
    step_repair,
    step_warnings,
    step_delete_pull,
    step_ausfall_lzk,
    step_ausfall_ub,
    step_restore_pull,
    step_text_font,
]


def run_step(index: int = 0) -> None:
    """Führt die Schritte nacheinander mit Pause aus (zum Mitsehen), dann `finish`."""
    if index >= len(STEPS):
        finish()
        return
    print(f"--- {STEPS[index].__name__}", flush=True)
    try:
        STEPS[index]()
    except Exception:
        check(f"{STEPS[index].__name__} ohne Ausnahme", False, traceback.format_exc())
    app.after(STEP_MS, lambda: run_step(index + 1))


def finish() -> None:
    """Gibt das Dialogprotokoll aus, wertet unerwartete Dialoge als Fehlschlag und schließt das Fenster."""
    print("--- Dialoge/Meldungen:", flush=True)
    for line in dialog_log:
        print("  " + line, flush=True)
    unexpected = [line for line in dialog_log if line.startswith(UNEXPECTED)]
    check("keine unerwarteten Dialoge", not unexpected, unexpected)
    failed = sum(1 for ok, _name, _detail in results if not ok)
    print(f"=== {len(results) - failed}/{len(results)} PASS", flush=True)
    app.after(3000, app.destroy)


app.after(1500, run_step)
app.run()
sys.exit(0 if all(ok for ok, _name, _detail in results) else 1)
