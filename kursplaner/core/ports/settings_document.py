"""Ports für die Einstellungsdateien des Kursplaners (von der Infrastruktur implementiert).

Die typisierten Stores im Kern (``core/config``: UI-Einstellungen, Pfade, App-Zustand)
kennen nur Schlüssel, Defaults und das Parsen. Woher das JSON-Objekt kommt und wie es
geschrieben wird, entscheidet die Infrastruktur (``infrastructure/config``, über
``bw_gui.files``); der Kern importiert dafür nie ``bw_gui`` (Prinzip F).
"""

from __future__ import annotations

from typing import Protocol

from kursplaner.core.domain.school_wide_cancellation import SchoolWideCancellationEntry


class SettingsDocument(Protocol):
    """Ein JSON-Objekt, das immer als Ganzes gelesen und ersetzt wird (eine Einstellungsdatei)."""

    def load(self) -> dict[str, object]:
        """Liefert das gespeicherte Objekt; fehlt, ist unlesbar oder kein Objekt → ``{}``.

        Eine Einstellungsdatei, die sich nicht lesen lässt, fällt auf die Defaults zurück,
        statt den Start zu verhindern (bisheriges Verhalten).
        """
        ...

    def save(self, payload: dict[str, object]) -> None:
        """Ersetzt das gespeicherte Objekt atomar.

        Raises:
            Exception: Die Implementierung meldet, dass nicht geschrieben werden konnte
                (``bw_gui.files.FileServiceError``); der Kern behandelt das nicht.
        """
        ...


class SchoolWideCancellationsStore(Protocol):
    """Ablage der schulweiten Ausfall-Einträge samt frei wählbarem Speicherort."""

    def load(self) -> list[SchoolWideCancellationEntry]:
        """Alle lesbaren Einträge; korrupte Einzeleinträge werden übersprungen."""
        ...

    def save(self, entries: list[SchoolWideCancellationEntry]) -> None:
        """Ersetzt die gespeicherte Liste vollständig."""
        ...

    def location_override(self) -> str:
        """Der eingestellte Speicherort (leer = Standardort)."""
        ...

    def change_location(self, new_value: str) -> None:
        """Wechselt den Speicherort und zieht vorhandene Daten mit um.

        Raises:
            RuntimeError: Der neue Ort ist nicht nutzbar; der alte bleibt aktiv.
        """
        ...
