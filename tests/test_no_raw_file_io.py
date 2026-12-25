"""Prinzip F im Kursplaner: Dateizugriffe nur über ``bw_gui.files``, in der Infrastruktur nur über die Fassade.

Etappe A verbindlich seit dem bw-gui-Plan 4.2 (Kursplaner-Block): Handles, Schreiben,
Prozesse, Temp, Drittbibliotheken, ``__file__`` und ``bw_gui``-Importe im Kern. Keine
Opt-outs: Den Programmordner reichen die Startskripte (``app.py``, ``planer_cli.py``,
``tools/program_root.py``) herein, gebündelte Dateien gehen über ``AssetRoot``.
Etappe B (Abfragen: ``exists``, ``is_file``, ``stat``, ``resolve`` ...) verbindlich seit
4.3 (2026-12-25): Infrastruktur über die Fassade, GUI/CLI über ``bw_gui.files.query``,
der Kern über den Port ``FileQueries`` aus der Verdrahtung.

ARCHITEKTUR_KERN §43: ``kursplaner/infrastructure/storage.py`` ist die einzige Stelle der
Infrastruktur, die ``bw_gui.files`` importiert (und dessen Fehler in Port-Fehler übersetzt).
"""

from __future__ import annotations

import ast
from pathlib import Path

from bw_gui.testing.filesystem_guard import BINDING, RULE, find_offenders, opt_outs

REPO_ROOT = Path(__file__).resolve().parents[1]
INFRASTRUCTURE = REPO_ROOT / "kursplaner" / "infrastructure"
FACADE = INFRASTRUCTURE / "storage.py"


def _imports_bw_gui_files(tree: ast.Module) -> list[int]:
    """Zeilen, die ``bw_gui.files`` (oder ein Untermodul) importieren."""
    lines: list[int] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            if node.module == "bw_gui.files" or node.module.startswith("bw_gui.files."):
                lines.append(node.lineno)
            elif node.module == "bw_gui" and any(alias.name == "files" for alias in node.names):
                lines.append(node.lineno)
        elif isinstance(node, ast.Import):
            if any(alias.name == "bw_gui.files" or alias.name.startswith("bw_gui.files.") for alias in node.names):
                lines.append(node.lineno)
    return lines


def test_only_the_facade_imports_bw_gui_files_in_infrastructure():
    offenders = {
        str(path.relative_to(REPO_ROOT)): lines
        for path in sorted(INFRASTRUCTURE.rglob("*.py"))
        if path != FACADE and (lines := _imports_bw_gui_files(ast.parse(path.read_text(encoding="utf-8"))))
    }
    assert offenders == {}


def test_the_rule_check_sees_all_import_forms():
    sources = ["from bw_gui.files import read_text", "from bw_gui import files", "import bw_gui.files.assets"]
    assert all(_imports_bw_gui_files(ast.parse(source)) == [1] for source in sources)
    assert _imports_bw_gui_files(ast.parse("from bw_gui.dialogs.export_feedback import export_error_text")) == []


def test_package_has_no_raw_file_access():
    """Etappe A und B (``BINDING``): keine rohen Zugriffe und keine rohen Abfragen."""
    assert find_offenders(REPO_ROOT / "kursplaner", BINDING, core_dirs=("core",)) == {}, RULE


def test_there_are_no_opt_outs():
    assert opt_outs(REPO_ROOT / "kursplaner") == {}
