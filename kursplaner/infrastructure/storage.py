"""Dateizugriffe der Infrastruktur: ``bw_gui.files`` mit den Fehlerklassen der Ports.

Jede Funktion hier delegiert an die gleichnamige Funktion von ``bw_gui.files`` und
übersetzt deren ``FileServiceError`` in :mod:`kursplaner.core.ports.storage_errors`
(``FileMissingError`` → ``StorageMissingError``, ``FileAlreadyExistsError`` →
``StorageExistsError``, alles andere → ``StorageError``; das Original steht in
``__cause__``). Repositories greifen nur hierüber auf Dateien zu, damit keine Port-Methode
die Übersetzung vergessen kann. Signaturen und Verhalten sind die von ``bw_gui.files``
(Contract: bw-gui ``docs/FILE_SERVICE_CONTRACT.md``).
"""

from __future__ import annotations

import functools
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from typing import ParamSpec, TypeVar

from bw_gui import files
from bw_gui.files import ExternalOpener, FileAlreadyExistsError, FileMissingError, FileServiceError, OnExisting

from kursplaner.core.ports.storage_errors import StorageError, StorageExistsError, StorageMissingError

__all__ = [
    "APP_ID",
    "EXPORT_KINDS",
    "OnExisting",
    "atomic_write_bytes",
    "atomic_write_json",
    "atomic_write_text",
    "configure_file_layer",
    "copy_file",
    "delete_file",
    "delete_tree",
    "ensure_dir",
    "file_entry",
    "move",
    "port_errors",
    "read_bytes",
    "read_json_or_default",
    "read_text",
    "read_text_or_default",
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
