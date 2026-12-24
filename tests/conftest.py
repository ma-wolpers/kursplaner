"""Gemeinsame pytest-Fixtures für die Kursplaner-Testsuite."""

from __future__ import annotations

import tkinter as tk

import pytest

from bw_libs.shared_gui_core import ensure_bw_gui_on_path

ensure_bw_gui_on_path()
from bw_gui.files.context import reset_app_context  # noqa: E402
from bw_gui.runtime import create_root  # noqa: E402

# Tk-Testfenster geben den OS-Vordergrund sofort an das Fenster des Entwicklers
# zurück (keine "geklauten" Tastendrücke während eines Testlaufs); mit
# TK_FOCUS_TESTS=1 deaktiviert. Siehe bw-gui docs/KEYBINDING_CONTRACT.md.
from bw_gui.testing.background_windows import pytest_configure, pytest_unconfigure  # noqa: E402,F401
from bw_gui.testing.external_open import RecordingOpener, block_real_external_open  # noqa: E402,F401
from bw_gui.testing.tk_root import create_tk_root  # noqa: E402

from kursplaner.infrastructure.storage import configure_file_layer  # noqa: E402


@pytest.fixture(autouse=True)
def recorded_opener():
    """Jeder Test: Dateischicht wie in der App (``configure_file_layer``), der Öffner zeichnet nur auf.

    Export-Einstellungen sind dann die bw-gui-Standards (PDFs öffnen: an, gesperrte
    Zieldatei: Fehler melden), solange kein Test oder gebautes Hauptfenster andere
    anwendet; danach wird der Kontext zurückgesetzt. ``block_real_external_open``
    (oben importiert) lässt jeden Test scheitern, der den echten Öffner erreichen würde.
    """
    opener = RecordingOpener()
    configure_file_layer(external_opener=opener)
    yield opener
    reset_app_context()


@pytest.fixture(scope="session")
def tk_root():
    """Off-screen positionierter Tk-Root ohne Tastatur-Router, geteilt von der ganzen Testsuite.

    Für Tests, die nur Widgets brauchen. Bewusst NICHT `withdraw()`t (lässt
    `winfo_width()`/`winfo_height()` bei 1 hängen, da das Fenster nie eine echte
    Geometrie bekommt), sondern weit außerhalb des sichtbaren Bildschirmbereichs
    positioniert. Erzeugt über ``create_tk_root`` (bw-gui): eine Markerliste fürs
    Tcl-Init-Rennen, ohne Anzeige wird übersprungen, jeder andere ``TclError`` bleibt
    ein echter Fehler.
    """
    root = create_tk_root(tk.Tk)
    root.geometry("400x300+3000+3000")
    yield root
    root.destroy()


@pytest.fixture(scope="module")
def root():
    """Versteckter Tk-Root mit bw-gui-Tastatur-Router, je Testdatei ein eigener.

    Nicht geteilt: Testdateien hängen hier Tastenkürzel und Attribute an, die sonst in
    andere Dateien durchschlagen würden.
    """
    instance = create_tk_root(create_root)
    instance.withdraw()
    yield instance
    instance.destroy()
