"""Feste Wochentags-Tabellen des Kursplaners.

Keine Pfade: Den Programmordner reichen die Startskripte herein (`WorkspacePaths`,
`build_settings_stores`), Standardpfade gibt es nicht (alle Pfade sind Einstellungen).
"""

WEEKDAY_MAP = {
    "montag": 0,
    "dienstag": 1,
    "mittwoch": 2,
    "donnerstag": 3,
    "freitag": 4,
    "samstag": 5,
    "sonntag": 6,
}

WEEKDAY_ORDER = [
    "Montag",
    "Dienstag",
    "Mittwoch",
    "Donnerstag",
    "Freitag",
    "Samstag",
    "Sonntag",
]

WEEKDAY_SHORT_OPTIONS = [
    ("Mo", 0),
    ("Di", 1),
    ("Mi", 2),
    ("Do", 3),
    ("Fr", 4),
]
