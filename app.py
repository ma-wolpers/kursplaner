#!/usr/bin/env python3
"""Startskript der Kursplaner-GUI.

Bootstrap (Ausnahmeklasse 2 von Prinzip F): Nur hier wird der Programmordner aus
``__file__`` bestimmt und an die Anwendung übergeben; darunter liegt ``config/``, zwei
Ebenen darüber der Arbeitsbereich der relativ gespeicherten Pfade.
"""

from pathlib import Path

from kursplaner.adapters.gui.main_window import main

if __name__ == "__main__":
    main(Path(__file__).resolve().parent)
