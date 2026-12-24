"""Fehler, mit denen Ports melden, dass ein Speicherzugriff gescheitert ist.

Use Cases fangen diese Klassen, nie ``OSError``: Die Infrastruktur arbeitet über
``bw_gui.files``, dessen ``FileServiceError`` bewusst kein ``OSError`` ist, und der Kern
importiert ``bw_gui`` nicht (Prinzip F). Übersetzt wird an genau einer Stelle,
``kursplaner/infrastructure/storage.py``; die ursprüngliche Ausnahme steht in ``__cause__``.
"""

from __future__ import annotations


class StorageError(Exception):
    """Ein Speicherzugriff ist gescheitert (Zugriff verweigert, gesperrt, nicht lesbar, ...).

    Die Meldung ist für Menschen lesbar und nennt den betroffenen Pfad.
    """


class StorageMissingError(StorageError):
    """Die Datei oder der Ordner existiert nicht."""


class StorageExistsError(StorageError):
    """Am Ziel liegt bereits etwas; es wurde nichts überschrieben."""
