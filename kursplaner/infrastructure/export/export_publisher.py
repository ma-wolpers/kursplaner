"""Der eine Schreibweg der Kursplaner-Exporte: ``bw_gui.files.ExportService``.

Renderer liefern fertige Bytes; dieser Adapter implementiert `ExportPublisher`:

* vor dem Schreiben prüft der Dienst, ob das Ziel in einem anderen Programm
  geöffnet ist, und bricht nach der Einstellung „Gesperrte Zieldatei“ ab
  („Fehler melden“, Standard) oder schreibt „Name (neu)“ (bw-gui-Entscheidungen 44/46),
* er schreibt in eine versteckte Hilfsdatei neben dem Ziel und ersetzt das Ziel
  erst danach (nie eine halbe Datei),
* nach einem PDF öffnet er es, wenn „PDFs nach dem Export automatisch öffnen“ an ist.

Meldetexte kommen aus ``bw_gui.dialogs.export_feedback`` (alle Programme gleich); den Dienst selbst
reicht die Fassade ``infrastructure/storage`` herein (einzige ``bw_gui.files``-Stelle, §43).
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from bw_gui.dialogs.export_feedback import export_error_text, post_export_error_text, published_elsewhere_text

from kursplaner.core.ports.export_publisher import PublishedExport
from kursplaner.core.ports.storage_errors import ExportFailedError
from kursplaner.infrastructure.storage import ExportService, OnExisting, bytes_writer, ensure_dir


class ServiceExportPublisher:
    """Implementiert `ExportPublisher` über den ``ExportService`` des konfigurierten App-Kontexts."""

    def __init__(self, service_factory: Callable[[], ExportService] = ExportService) -> None:
        """Merkt sich, wie der Export-Dienst gebaut wird.

        Args:
            service_factory: Baut je Export einen Dienst; Standard ``ExportService``
                (konfigurierter App-Kontext). Tests geben eine Sperr-Probe mit.
        """
        self._service_factory = service_factory

    def publish(self, kind: str, target: Path, content: bytes) -> PublishedExport:
        """Schreibt *content* über den Export-Dienst; ein vorhandenes Ziel wird atomar ersetzt.

        Der Dienst wird je Export neu gebaut und liest den Einstellungs-Schnappschuss
        (``apply_export_settings``) einmal zu Beginn.

        Raises:
            ExportFailedError: Nichts geschrieben (gesperrt, schreibgeschützt, Platte ...).
            StorageError: Der Zielordner ließ sich nicht anlegen.
        """
        ensure_dir(target.parent)
        result = self._service_factory().export_file(
            kind, target, bytes_writer(content), on_existing=OnExisting.REPLACE
        )
        if not result.artifacts:
            error = result.failures[0].error if result.failures else None
            text = export_error_text(error) if error is not None else "Es wurde nichts exportiert."
            raise ExportFailedError(text) from error
        published = result.artifacts[0].path
        notices = (published_elsewhere_text(target, published), post_export_error_text(result.post_export))
        return PublishedExport(path=published, notices=tuple(text for text in notices if text))
