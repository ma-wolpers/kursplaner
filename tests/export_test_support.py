"""Test-Publisher für Export-Use-Cases ohne Plattenzugriff (`ExportPublisher`-Fake)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from kursplaner.core.ports.export_publisher import PublishedExport


@dataclass(frozen=True)
class PublishCall:
    """Ein aufgezeichneter `publish`-Aufruf."""

    kind: str
    target: Path
    content: bytes


class RecordingPublisher:
    """Zeichnet nur auf und schreibt nichts: für Spione und Zielpfade außerhalb von ``tmp_path``."""

    def __init__(self) -> None:
        self.calls: list[PublishCall] = []

    def publish(self, kind: str, target: Path, content: bytes) -> PublishedExport:
        """Merkt sich den Aufruf und meldet das Ziel als geschrieben."""
        self.calls.append(PublishCall(kind, target, content))
        return PublishedExport(path=target)
