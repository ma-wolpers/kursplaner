"""Programmordner für die Werkzeuge unter ``tools/`` (Bootstrap, Ausnahmeklasse 2 von Prinzip F).

Die Werkzeuge laufen als Modul vom Repo-Wurzelverzeichnis (``python -m tools.<name>``)
und reichen diesen Ordner an ``build_settings_stores``/``build_gui_dependencies`` weiter,
genau wie ``app.py`` und ``planer_cli.py``; der Kursplaner selbst ermittelt ihn nie.
"""

from pathlib import Path

PROGRAM_ROOT = Path(__file__).resolve().parents[1]
"""Der Kursplaner-Programmordner (enthält ``kursplaner/``, ``config/`` und ``tools/``)."""
