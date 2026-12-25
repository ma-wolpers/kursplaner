"""Port für Dateisystem-Abfragen des Kerns (Prinzip F, Etappe B).

Der Kern fragt nie selbst ``Path.exists()``/``is_file()``/``resolve()`` usw.; er bekommt
ein `FileQueries`-Objekt über die Verdrahtung (Nutzerentscheidung 2026-12-25 „Port über
Verdrahtung“, wie die Stores). Use-Cases halten es als Feld, Domänenfunktionen nehmen es
als Parameter, `WorkspacePaths` bekommt es beim Bau. Die Implementierung liegt in
``infrastructure/file_queries.py`` (über die Speicher-Fassade auf ``bw_gui.files``).

Verbindlich für jede Implementierung:

- **Ja/Nein-Fragen werfen nie** (`exists`, `is_file`, `is_dir`): Wie ``Path``-Methoden,
  Links werden verfolgt; ein nicht prüfbarer Pfad gilt als nicht vorhanden.
- **Alles andere wirft nur Port-Fehler** (`core/ports/storage_errors`), nie ``OSError``.
- **Kein Zustand, kein Cache:** Jede Abfrage sieht den aktuellen Plattenstand.
"""

from __future__ import annotations

from pathlib import Path
from typing import Protocol


class FileQueries(Protocol):
    """Abfragen ohne Nebenwirkung: vorhanden, Art, echter Pfad, Dateiliste, Änderungszeit."""

    def exists(self, path: Path) -> bool:
        """Ob *path* existiert (Datei oder Ordner, Links verfolgt). Wirft nie."""
        ...

    def is_file(self, path: Path) -> bool:
        """Ob *path* eine vorhandene Datei ist (Links verfolgt). Wirft nie."""
        ...

    def is_dir(self, path: Path) -> bool:
        """Ob *path* ein vorhandener Ordner ist (Links verfolgt). Wirft nie."""
        ...

    def real_path(self, path: Path) -> Path:
        """Absoluter, echter Pfad wie ``Path.resolve()`` (nicht strikt: *path* darf fehlen).

        Unter Windows folgt das Junctions und Links und liefert die echte Schreibweise;
        Cache-Schlüssel und Pfadvergleiche hängen daran.

        Raises:
            StorageError: Der Pfad ist nicht auflösbar.
        """
        ...

    def find_files(self, folder: Path, pattern: str = "*", *, recursive: bool = False) -> list[Path]:
        """Dateien in *folder*, die zu *pattern* passen, sortiert; ``[]`` wenn *folder* fehlt.

        Nur Dateien (keine Ordner); mit *recursive* auch in allen Unterordnern.

        Raises:
            StorageError: *folder* existiert, ist aber nicht lesbar.
        """
        ...

    def mtime_ns(self, path: Path) -> int | None:
        """Änderungszeit von *path* in Nanosekunden, ``None`` wenn *path* fehlt.

        Raises:
            StorageError: *path* existiert, ist aber nicht prüfbar.
        """
        ...
