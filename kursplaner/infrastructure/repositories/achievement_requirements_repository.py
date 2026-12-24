from __future__ import annotations

import json
from collections.abc import Callable

from kursplaner.core.domain.achievement_requirements import (
    AchievementRequirementsParseError,
    DomainAchievementRequirements,
    parse_achievement_requirements,
)
from kursplaner.core.ports.storage_errors import StorageMissingError
from kursplaner.infrastructure.storage import read_resource_text


class FileSystemAchievementRequirementsRepository:
    """Laedt Achievement-Vorgaben (Schwellenwerte + Jahrgangsstufen-Gruppen) je Fach aus JSON."""

    RESOURCE_NAME = "achievements/requirements.json"
    """Gebündelte Vorgaben-Datei, relativ zu ``kursplaner/resources``."""

    def __init__(self, read_resource: Callable[[str], str] = read_resource_text) -> None:
        """Bindet das Repository an den Leser gebündelter Programmdateien.

        Args:
            read_resource: Liest eine Datei relativ zu ``kursplaner/resources`` als Text und
                wirft ``StorageMissingError``, wenn sie fehlt (Standard: die Fassade; Tests
                reichen einen eigenen Leser herein).
        """
        self._read_resource = read_resource

    def load_requirements(self) -> dict[str, DomainAchievementRequirements]:
        """Liest und validiert die Achievement-Anforderungen-Datei.

        Die Datei ist Teil des Repos und liefert Pflichtdaten (half/full-
        Schwellenwerte fuer jedes Fach) -- fehlt sie oder ist sie ungueltig,
        wird das als echter Konfigurationsfehler gemeldet statt still ein
        leeres Ergebnis zu liefern.
        """
        try:
            text = self._read_resource(self.RESOURCE_NAME)
        except StorageMissingError as exc:
            raise AchievementRequirementsParseError(
                f"Achievement-Anforderungen-Datei fehlt: kursplaner/resources/{self.RESOURCE_NAME}"
            ) from exc
        raw = json.loads(text)
        return parse_achievement_requirements(raw)
