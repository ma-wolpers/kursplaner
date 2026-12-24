#!/usr/bin/env python3
"""Startskript der Kursplaner-CLI (Terminplan anlegen).

Bootstrap (Ausnahmeklasse 2 von Prinzip F): Nur hier wird der Programmordner aus
``__file__`` bestimmt und an die Anwendung übergeben.
"""

from pathlib import Path

from kursplaner.adapters.cli.planer_cli import main

if __name__ == "__main__":
    main(Path(__file__).resolve().parent)
