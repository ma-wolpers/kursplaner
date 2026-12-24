"""Einstellungsdatei als JSON-Objekt über ``bw_gui.files`` (Implementierung von ``SettingsDocument``)."""

from __future__ import annotations

from pathlib import Path

from kursplaner.infrastructure.storage import atomic_write_json, read_json_or_default

# Eine Einstellungsdatei, die fehlt, sich nicht lesen lässt oder kaputt ist, ergibt die
# Defaults (bisheriges Verhalten von ``bw_libs.safe_read``); Programmierfehler laufen durch.
_TOLERATED = ("missing", "unreadable", "invalid")


class JsonSettingsDocument:
    """Ein JSON-Objekt in genau einer Datei, immer als Ganzes gelesen und atomar ersetzt.

    Format beim Schreiben wie bisher: UTF-8 ohne BOM, ``indent=2``, ``ensure_ascii=False``,
    kein abschließender Zeilenumbruch (Golden-Test ``tests/test_settings_document_golden.py``).
    """

    def __init__(self, path: Path) -> None:
        """Bindet das Dokument an *path*; der Elternordner entsteht erst beim ersten Speichern."""
        self.path = path

    def load(self) -> dict[str, object]:
        """Das gespeicherte Objekt; fehlt, ist unlesbar, kaputt oder kein Objekt → ``{}``."""
        payload = read_json_or_default(self.path, None, tolerate=_TOLERATED)
        return payload if isinstance(payload, dict) else {}

    def save(self, payload: dict[str, object]) -> None:
        """Ersetzt die Datei atomar.

        Raises:
            StorageError: Die Datei konnte nicht geschrieben werden.
        """
        atomic_write_json(self.path, payload)
