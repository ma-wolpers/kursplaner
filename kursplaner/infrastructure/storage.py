"""Dateizugriffe der Infrastruktur: ``bw_gui.files`` mit den Fehlerklassen der Ports.

Jede Funktion hier delegiert an die gleichnamige Funktion von ``bw_gui.files`` und
übersetzt deren ``FileServiceError`` in :mod:`kursplaner.core.ports.storage_errors`
(``FileMissingError`` → ``StorageMissingError``, ``FileAlreadyExistsError`` →
``StorageExistsError``, alles andere → ``StorageError``; das Original steht in
``__cause__``). Repositories greifen nur hierüber auf Dateien zu, damit keine Port-Methode
die Übersetzung vergessen kann. Signaturen und Verhalten sind die von ``bw_gui.files``
(Contract: bw-gui ``docs/FILE_SERVICE_CONTRACT.md``).

Abfragen (Etappe B von Prinzip F): ``file_entry``, ``list_entries``, ``find_files`` und
``real_path`` übersetzen wie oben. Die Ja/Nein-Fragen ``path_exists`` (= ``files.query.exists``,
umbenannt, damit es nicht mit lokalen ``exists``-Variablen kollidiert), ``is_file`` und
``is_dir`` werfen nie und werden unverändert weitergereicht. ``list_entries`` folgt Links
nicht (``Entry.is_dir``); wer einem verlinkten Ordner folgen will, fragt ``is_dir(entry.path)``.

Einzige Stelle der Infrastruktur, die ``bw_gui.files`` importiert: Auch der
Export-Publisher bekommt ``ExportService``/``bytes_writer`` von hier, und die gebündelten
Programmdateien unter ``kursplaner/resources`` (Schriften, Kompetenzkataloge,
Achievement-Vorgaben) liest die Infrastruktur nur über :func:`read_resource_bytes`,
:func:`read_resource_text` und :func:`resource_path` (``AssetRoot``, Ausnahmeklasse 4 von
Prinzip F: nur lesend). Die GUI liest ihre eigenen Ressourcen (Icons, Tastenkürzel) über
eigene ``AssetRoot``-Ordner, weil sie die Infrastruktur nicht importiert.
"""

from __future__ import annotations

import functools
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import ParamSpec, TypeVar

from bw_gui import files
from bw_gui.files import AssetRoot, ExternalOpener, FileAlreadyExistsError, FileMissingError, FileServiceError
from bw_gui.files import ExportService as ExportService
from bw_gui.files import OnExisting as OnExisting
from bw_gui.files import bytes_writer as bytes_writer

from kursplaner.core.ports.storage_errors import StorageError, StorageExistsError, StorageMissingError

__all__ = [
    "APP_ID",
    "EXPORT_KINDS",
    "ExportService",
    "OnExisting",
    "atomic_write_bytes",
    "atomic_write_json",
    "atomic_write_text",
    "bytes_writer",
    "configure_file_layer",
    "copy_file",
    "delete_file",
    "delete_tree",
    "ensure_dir",
    "file_entry",
    "find_files",
    "is_dir",
    "is_file",
    "list_entries",
    "move",
    "path_exists",
    "port_errors",
    "read_bytes",
    "read_json_or_default",
    "read_resource_bytes",
    "read_resource_text",
    "read_text",
    "read_text_or_default",
    "real_path",
    "resource_path",
]

APP_ID = "Kursplaner"
"""Name der App für ``bw_gui.files`` (Kontext von Exporten und Öffnern)."""

EXPORT_KINDS = ("pdf", "md")
"""Inhaltsarten, die Kursplaner exportiert; mit ``pdf`` bietet der Einstellungsdialog die Export-Felder an."""


def configure_file_layer(*, external_opener: ExternalOpener | None = None) -> None:
    """Richtet die Dateischicht für diesen Prozess ein (``configure_app``), vor dem ersten Export.

    Einzige Stelle mit App-Name und Exportarten; aufgerufen von der GUI beim Start
    (über ``adapters/bootstrap/wiring``) und von den Tests (mit aufzeichnendem Öffner).

    Args:
        external_opener: Öffner für PDFs nach dem Export; ``None`` = Standardprogramm des Systems.
    """
    files.configure_app(APP_ID, EXPORT_KINDS, external_opener=external_opener)


P = ParamSpec("P")
R = TypeVar("R")


@contextmanager
def port_errors() -> Iterator[None]:
    """Übersetzt ``FileServiceError`` im Block in die Fehlerklassen der Ports."""
    try:
        yield
    except FileMissingError as exc:
        raise StorageMissingError(str(exc)) from exc
    except FileAlreadyExistsError as exc:
        raise StorageExistsError(str(exc)) from exc
    except FileServiceError as exc:
        raise StorageError(str(exc)) from exc


def _translated(function: Callable[P, R]) -> Callable[P, R]:
    """*function* mit :func:`port_errors` um jeden Aufruf."""

    @functools.wraps(function)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        with port_errors():
            return function(*args, **kwargs)

    return wrapper


read_bytes = _translated(files.read_bytes)
read_text = _translated(files.read_text)
read_text_or_default = _translated(files.read_text_or_default)
read_json_or_default = _translated(files.read_json_or_default)
atomic_write_bytes = _translated(files.atomic_write_bytes)
atomic_write_text = _translated(files.atomic_write_text)
atomic_write_json = _translated(files.atomic_write_json)
ensure_dir = _translated(files.ensure_dir)
move = _translated(files.move)
delete_file = _translated(files.delete_file)
delete_tree = _translated(files.delete_tree)
copy_file = _translated(files.copy_file)
file_entry = _translated(files.file_entry)
list_entries = _translated(files.list_entries)
find_files = _translated(files.find_files)
real_path = _translated(files.query.real_path)

# Ja/Nein-Fragen werfen nie (``Path``-Semantik, Links werden verfolgt); ``""`` ist kein Pfad.
path_exists = files.query.exists
is_file = files.query.is_file
is_dir = files.query.is_dir


_RESOURCES = AssetRoot(__file__, "../resources")
"""Gebündelte Programmdateien der Infrastruktur (``kursplaner/resources``); einzige Ortsangabe."""


def read_resource_bytes(name: str) -> bytes:
    """Inhalt der gebündelten Datei *name* (relativ zu ``kursplaner/resources``, prozessweit gecacht).

    Args:
        name: Pfad unterhalb von ``kursplaner/resources``, z. B. ``"fonts/DejaVuSans.ttf"``.

    Returns:
        Die Bytes der Datei.

    Raises:
        StorageMissingError: Die Datei gehört zum Programm, fehlt aber (beschädigte Installation).
        StorageError: Sie ist nicht lesbar.
        ValueError: *name* verlässt den Ressourcen-Ordner (Programmierfehler).
    """
    with port_errors():
        return _RESOURCES.read_bytes(name)


def read_resource_text(name: str) -> str:
    """Gebündelte Datei *name* als UTF-8-Text (Zeilenenden vereinheitlicht); Fehler wie :func:`read_resource_bytes`.

    Raises:
        StorageError: Zusätzlich, wenn die Datei kein gültiges UTF-8 ist (Fassaden-Regel aus §43).
    """
    with port_errors():
        try:
            return _RESOURCES.read_text(name)
        except UnicodeDecodeError as exc:
            raise StorageError(f"Die Programmdatei „{name}“ ist kein UTF-8-Text.") from exc


def resource_path(name: str) -> Path:
    """Pfad der vorhandenen gebündelten Datei *name*, wo ein Pfad gebraucht wird.

    Beispiel: das Standard-Kompetenzmanifest, dessen Einträge relativ zu seinem Ordner
    aufgelöst werden, genau wie bei einem eingestellten Manifest außerhalb des Programms.

    Raises:
        StorageMissingError: Die Datei fehlt.
        ValueError: *name* verlässt den Ressourcen-Ordner (Programmierfehler).
    """
    with port_errors():
        return _RESOURCES.path_for_library(name)
