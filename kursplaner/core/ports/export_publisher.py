"""Port zum Veröffentlichen fertig gerenderter Exportdateien (PDF, Markdown).

Renderer erzeugen nur Bytes; geschrieben wird ausschließlich über diesen Port.
Die Infrastruktur (``infrastructure/export/export_publisher.py``, über
``bw_gui.files.ExportService``) prüft vor dem Schreiben, ob das Ziel in einem
anderen Programm geöffnet ist (Einstellung „Gesperrte Zieldatei“), schreibt nie
eine halbe Datei und öffnet ein PDF danach, wenn „PDFs nach dem Export
automatisch öffnen“ an ist.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


@dataclass(frozen=True)
class PublishedExport:
    """Ergebnis eines Exports.

    Attributes:
        path: Die tatsächlich geschriebene Datei; mit „Als ‚Name (neu)‘ speichern“
            kann sie vom angefragten Ziel abweichen.
        notices: Fertig formulierte Hinweise für die Erfolgsmeldung (anderer Name,
            PDF ließ sich danach nicht öffnen); leer im Normalfall.
    """

    path: Path
    notices: tuple[str, ...] = ()


class ExportPublisher(Protocol):
    """Schreibt eine fertig gerenderte Exportdatei an ihr Ziel."""

    def publish(self, kind: str, target: Path, content: bytes) -> PublishedExport:
        """Schreibt *content* nach *target* (ein vorhandenes Ziel wird ersetzt; der Speichern-Dialog hat gefragt).

        Args:
            kind: Inhaltsart (``"pdf"`` oder ``"md"``); nur nach einem PDF wird geöffnet.
            target: Im Speichern-Dialog gewählte bzw. abgeleitete Zieldatei; fehlende
                Elternordner werden angelegt.
            content: Vollständiger Dateiinhalt.

        Raises:
            ExportFailedError: Es wurde nichts geschrieben; der Text ist meldefertig.
        """
        ...
