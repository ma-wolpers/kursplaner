"""Guards of the hub model: ``kursplaner.api`` stays Tk-free, Kursplaner never imports Schulpilot.

Schulpilot imports the apps, never the other way round (Schulpilot plan,
Stufe 0.5). These checks keep Kursplaner runnable on its own and keep its public
entry usable from a process that has not set up Tk yet. The checks themselves
live in bw-gui (``bw_gui.testing.hub_guards``), shared by every embedded app.
"""

from __future__ import annotations

from pathlib import Path

from bw_gui.testing.hub_guards import assert_import_loads_no_tk, find_imports_of

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_api_import_does_not_load_tk():
    """A fresh interpreter importing ``kursplaner.api`` has no ``tkinter`` module loaded."""
    assert_import_loads_no_tk("kursplaner.api", cwd=REPO_ROOT)


def test_kursplaner_never_imports_schulpilot():
    """No module of the package and neither start script (GUI, CLI) import ``schulpilot``."""
    start_scripts = [REPO_ROOT / "app.py", REPO_ROOT / "planer_cli.py"]
    assert find_imports_of(REPO_ROOT / "kursplaner", "schulpilot", extra_files=start_scripts) == []
