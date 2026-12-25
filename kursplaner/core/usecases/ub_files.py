"""UB-Datei einer Einheit finden und ihre Grid-Werte lesen – je eine Stelle.

Stamm aus dem Lesson-YAML: `unterrichtsbesuch_policy.ub_link_stem`; Dateiname:
`UbRepository.ub_markdown_path`; Listen im Frontmatter:
`unterrichtsbesuch_policy.ub_development_lists`; Beobachtungsschwerpunkt:
`unterrichtsbesuch_policy.ub_observation_focus`.
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path

from kursplaner.core.domain.unterrichtsbesuch_policy import (
    UB_RESOURCES_FIELD,
    UB_STEPS_FIELD,
    UB_YAML_KEY_BEOBACHTUNG,
    ub_development_lists,
    ub_link_stem,
    ub_observation_focus,
)
from kursplaner.core.ports.file_queries import FileQueries
from kursplaner.core.ports.repositories import UbRepository
from kursplaner.core.ports.storage_errors import StorageError


def existing_ub_path(ub_repo: UbRepository, lesson_data: Mapping[str, object], queries: FileQueries) -> Path | None:
    """Pfad der verknüpften UB-Datei, wenn die Einheit eine hat und die Datei existiert.

    Args:
        ub_repo: UB-Repository (Namensregel der UB-Datei).
        lesson_data: YAML-Daten der Einheit (UB-Link).
        queries: Dateisystem-Abfragen (Port, Prinzip F Etappe B).

    Raises:
        UbFolderMissingError: Die Einheit hat einen UB-Link, aber kein UB-Ordner ist eingestellt.
    """
    stem = ub_link_stem(lesson_data)
    if not stem:
        return None
    path = ub_repo.ub_markdown_path(stem)
    return path if queries.is_file(path) else None


def load_ub_grid_values(
    ub_repo: UbRepository, lesson_data: Mapping[str, object], queries: FileQueries
) -> dict[str, object]:
    """Grid-Werte der verknüpften UB-Datei, zum Einmischen in die Stunden-YAML einer Spalte.

    Liefert immer alle drei Schlüssel: ``Baustellen`` und ``Ressourcen`` (Listen)
    sowie `UB_YAML_KEY_BEOBACHTUNG` (Text, gelesen über `ub_observation_focus`).
    Ohne lesbare UB-Datei (auch ohne eingestellten UB-Ordner) sind alle leer.

    Ein Eintrag, der die Listen-Invariante verletzt, gilt wie eine nicht lesbare
    Datei (`ListFieldViolationError` ist ein `RuntimeError`): die Einheit bleibt
    ladbar, die UB-Zellen bleiben leer.

    Args:
        ub_repo: Zugriff auf UB-Dateien.
        lesson_data: Stunden-YAML der Einheit (mit ``Unterrichtsbesuch``-Link).
        queries: Dateisystem-Abfragen (Port, Prinzip F Etappe B).

    Returns:
        ``{Baustellen: [...], Ressourcen: [...], Beobachtungsschwerpunkt: "..."}``.
    """
    empty: dict[str, object] = {UB_STEPS_FIELD: [], UB_RESOURCES_FIELD: [], UB_YAML_KEY_BEOBACHTUNG: ""}
    try:
        path = existing_ub_path(ub_repo, lesson_data, queries)
        if path is None:
            return empty
        ub_yaml, _body = ub_repo.load_ub_markdown(path)
        steps, resources = ub_development_lists(ub_yaml, source_label=str(path))
    except (StorageError, RuntimeError, ValueError):
        return empty
    return {
        UB_STEPS_FIELD: steps,
        UB_RESOURCES_FIELD: resources,
        UB_YAML_KEY_BEOBACHTUNG: ub_observation_focus(ub_yaml),
    }
