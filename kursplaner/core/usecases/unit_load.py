"""Eine Einheit für den Plan laden – tolerant, ohne Schreibwirkung.

Einzige Stelle der Regel „verlinkte Einheit laden oder ihren Ladefehler
erfassen“ (Wunsch der Nutzerin 2026-12-06: fehlerhafte Pläne trotzdem
anzeigen). Eine nicht ladbare Einheit ergibt eine `UnitLoadIssue` (einzeilige
Meldung, Rohtext, Reparierbarkeit) statt einer Ausnahme, die den ganzen Plan
abbricht. Das Spiegeln der Meldung in den ``fehler``-Key der Datei ist ein
eigener Abgleich beim Kursladen (`SyncUnitErrorsUseCase`), damit der Ladepfad
schreibfrei bleibt (ARCHITEKTUR_KERN §41/§42).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from kursplaner.core.domain.plan_table import LessonYamlData
from kursplaner.core.domain.unit_status import UnitLoadIssue, single_line_error_text
from kursplaner.core.domain.yaml_registry import FrontmatterMissingError, RequiredKeysError
from kursplaner.core.ports.repositories import LessonLoadOutcome, LessonRepository

REPAIRABLE_ERRORS: tuple[type[Exception], ...] = (FrontmatterMissingError, RequiredKeysError)
"""Ladefehler, die „YAML-Kopf reparieren“ beheben kann (Kopf fehlt, Pflichtfelder fehlen/leer)."""


@dataclass(frozen=True)
class UnitLoad:
    """Ergebnis von `load_unit`: genau eines von ``lesson``/``issue`` ist gesetzt.

    Args:
        lesson: Kanonisierte Daten der ladbaren Einheit.
        issue: Ladefehler der nicht ladbaren Einheit.
    """

    lesson: LessonYamlData | None
    issue: UnitLoadIssue | None = None


def unit_error_message(outcome: LessonLoadOutcome, path: Path) -> str:
    """Einzeilige ``fehler``-Meldung eines fehlgeschlagenen Ladeversuchs (leer bei Erfolg).

    Einzige Formulierung der Meldung: Anzeige (`load_unit`) und Datei
    (`SyncUnitErrorsUseCase`) nutzen beide diese Funktion und stimmen so überein.

    Args:
        outcome: Ergebnis von `LessonRepository.load_lesson_outcome`.
        path: Pfad der Einheit (wird in der Meldung zum Dateinamen).

    Returns:
        Die Meldung oder ``""``.
    """
    if outcome.error is None:
        return ""
    return single_line_error_text(str(outcome.error), path)


def load_unit(lesson_repo: LessonRepository, path: Path) -> UnitLoad:
    """Lädt eine verlinkte Einheit tolerant, ohne die Datei zu verändern.

    Args:
        lesson_repo: Repository der Stunden-Dateien.
        path: Pfad der verlinkten (existierenden) Datei.

    Returns:
        Daten oder Ladefehler; der Rohtext ist der aktuelle Dateitext.
    """
    outcome = lesson_repo.load_lesson_outcome(path)
    if outcome.error is None:
        return UnitLoad(lesson=outcome.lesson)
    return UnitLoad(
        lesson=None,
        issue=UnitLoadIssue(
            message=unit_error_message(outcome, path),
            raw_text=outcome.raw_text,
            repairable=isinstance(outcome.error, REPAIRABLE_ERRORS),
        ),
    )
