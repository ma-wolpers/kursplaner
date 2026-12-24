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


class ExportFailedError(StorageError):
    """Ein Export wurde nicht geschrieben (z. B. Zieldatei in einem anderen Programm geöffnet).

    Der Text ist schon für die Meldung formuliert (inklusive Ausweg, etwa die
    Einstellung „Gesperrte Zieldatei“); die Ursache steht in ``__cause__``.
    """


UB_FOLDER_MISSING_MESSAGE = (
    "Der UB-Ordner ist nicht eingestellt. Bitte unter Einstellungen → Pfade den UB-Ordner wählen."
)
"""Meldetext, wenn eine UB-Aktion den UB-Ordner braucht, er aber nicht eingestellt ist."""


class UbFolderMissingError(StorageError):
    """Eine UB-Aktion braucht den UB-Ordner, das Pfadfeld „UB-Ordner“ ist aber leer.

    Lesende Übersichten prüfen vorher ``UbRepository.has_ub_folder()`` und zeigen dann
    einfach keine UB-Daten; schreibende Aktionen melden diesen Fehler sichtbar.
    """

    def __init__(self, message: str = UB_FOLDER_MISSING_MESSAGE) -> None:
        """Fehler mit dem Standard-Meldetext (Weg zur Einstellung)."""
        super().__init__(message)
