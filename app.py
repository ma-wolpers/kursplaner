#!/usr/bin/env python3
"""Startskript der Kursplaner-GUI.

Bootstrap (Ausnahmeklasse 2 von Prinzip F): Nur hier wird der Programmordner aus
``__file__`` bestimmt und an die Anwendung übergeben; darunter liegt ``config/``, zwei
Ebenen darüber der Arbeitsbereich der relativ gespeicherten Pfade.

Prozessweites steht hier und nicht in ``kursplaner.gui_module`` (bw-gui
``MODULE_HOST_CONTRACT.md``, Invariante 4): die Windows-Prozessidentität, die
interaktive Pfadprüfung vor dem ersten Fenster (sie braucht eine eigene Tk-Root) und das
Holen des Fensters nach vorn.
"""

from pathlib import Path

from kursplaner.adapters.bootstrap.wiring import build_gui_dependencies, configure_file_layer
from kursplaner.adapters.gui.path_bootstrap import ensure_paths_interactive
from kursplaner.adapters.gui.window_identity import bring_window_to_front, configure_windows_process_identity
from kursplaner.gui_module import build_window


def main(program_root: Path) -> None:
    """Startet die GUI allein: Prozessidentität, interaktive Pfadprüfung, Fenster, Ereignisschleife.

    Args:
        program_root: Programmordner (Prinzip F: der Kursplaner ermittelt seinen Ort nie selbst).
    """
    configure_windows_process_identity()
    configure_file_layer()  # Dateischicht zuerst; die Pfadprüfung kann Dateien schreiben
    dependencies = build_gui_dependencies(program_root)
    if not ensure_paths_interactive(path_settings_usecase=dependencies.path_settings_usecase):
        return
    app = build_window(program_root, dependencies=dependencies)
    app.after(60, lambda: bring_window_to_front(app.tk_root))
    app.run()


if __name__ == "__main__":
    main(Path(__file__).resolve().parent)
