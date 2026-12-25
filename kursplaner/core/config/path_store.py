"""Verwaltete Pfade (``config/paths.json``): laden, speichern, auflösen, prüfen.

Es gibt keine Standardpfade: Jeder Ort ist eine Einstellung und beim ersten Start leer
(die Pfadprüfung fragt dann danach). Gespeichert wird relativ zum Arbeitsbereich
(:class:`WorkspacePaths`), den die Verdrahtung aus dem Programmordner baut.
"""

from dataclasses import dataclass
from pathlib import Path

from kursplaner.core.ports.file_queries import FileQueries
from kursplaner.core.ports.settings_document import SettingsDocument
from kursplaner.core.ports.storage_errors import StorageError

from .path_field_definitions import (
    BAUKASTEN_DIR_KEY as BAUKASTEN_DIR_KEY,
)
from .path_field_definitions import (
    CALENDAR_DIR_KEY as CALENDAR_DIR_KEY,
)
from .path_field_definitions import (
    FACHDIDAKTIK_DIR_KEY as FACHDIDAKTIK_DIR_KEY,
)
from .path_field_definitions import (
    FACHINHALTE_DIR_KEY as FACHINHALTE_DIR_KEY,
)
from .path_field_definitions import (
    KOMPETENZ_MANIFEST_PATH_KEY as KOMPETENZ_MANIFEST_PATH_KEY,
)
from .path_field_definitions import (
    MATERIALIEN_DIR_KEY as MATERIALIEN_DIR_KEY,
)
from .path_field_definitions import (
    PATH_FIELD_BY_KEY as PATH_FIELD_BY_KEY,
)
from .path_field_definitions import (
    PATH_FIELD_DEFINITIONS as PATH_FIELD_DEFINITIONS,
)
from .path_field_definitions import (
    UB_DIR_KEY as UB_DIR_KEY,
)
from .path_field_definitions import (
    UNTERRICHT_DIR_KEY as UNTERRICHT_DIR_KEY,
)
from .path_field_definitions import (
    PathFieldDefinition as PathFieldDefinition,
)
from .workspace_paths import WorkspacePaths as WorkspacePaths


def infer_obsidian_vault_root(path: Path, queries: FileQueries) -> Path | None:
    """Findet die Obsidian-Vault-Wurzel (Ordner mit ``.obsidian``) oberhalb eines Pfads.

    Das ist die Basis, relativ zu der Obsidian Pfad-Links wie ``[[Ordner/Datei]]``
    auflöst (erkannt am ``.obsidian``-Ordner, nicht an einem Ordnernamen).

    Args:
        path: Datei oder Ordner, von dem aus nach oben gesucht wird.
        queries: Dateisystem-Abfragen (Port).

    Returns:
        Die Vault-Wurzel oder ``None``, wenn kein Vorfahre einen ``.obsidian``-Ordner hat.

    Raises:
        StorageError: *path* ist nicht auflösbar.
    """
    resolved = queries.real_path(path.expanduser())
    start = resolved if queries.is_dir(resolved) else resolved.parent
    for candidate in (start, *start.parents):
        if queries.is_dir(candidate / ".obsidian"):
            return candidate
    return None


DEFAULT_PATH_VALUES = {field.key: "" for field in PATH_FIELD_DEFINITIONS}
"""Keine geratenen Orte: alle Pfade leer, bis sie eingestellt sind (Pfadprüfung beim Start).

Leer heißt beim Kompetenz-Manifest „das mitgelieferte“ (``PathFieldDefinition.optional``).
"""


@dataclass(frozen=True)
class ManagedPaths:
    """Beschreibt Konfigurationsdaten für Managed Paths.

    Die Klasse bündelt Pfad- und Prüfwerte in einem stabilen Datentyp.
    """

    unterricht_dir: Path
    calendar_dir: Path
    baukasten_dir: Path
    fachinhalte_dir: Path
    fachdidaktik_dir: Path
    materialien_dir: Path
    kompetenz_manifest_path: Path | None
    """``None``: nicht eingestellt, es gilt das mitgelieferte Manifest."""
    ub_dir: Path | None = None
    """``None``: kein UB-Ordner eingestellt (UB-Aktionen melden das)."""


@dataclass(frozen=True)
class PathIssue:
    """Beschreibt Konfigurationsdaten für Path Issue.

    Die Klasse bündelt Pfad- und Prüfwerte in einem stabilen Datentyp.
    """

    key: str
    label: str
    path: Path
    message: str
    pick_title: str


def _normalized_values(raw_values: dict[str, object], workspace: WorkspacePaths) -> dict[str, str]:
    """Leere Werte, überschrieben von jedem nicht leeren, normalisierbaren Rohwert aus *raw_values*."""
    values = DEFAULT_PATH_VALUES.copy()
    for key in DEFAULT_PATH_VALUES:
        raw = raw_values.get(key)
        if isinstance(raw, str) and raw.strip():
            normalized = workspace.normalize(raw)
            if normalized:
                values[key] = normalized
    return values


class PathValuesStore:
    """Liest und schreibt die verwalteten Pfade (``config/paths.json``) über ein :class:`SettingsDocument`.

    Gespeichert werden nur Werte relativ zum Arbeitsbereich (:meth:`WorkspacePaths.normalize`);
    die Composition-Root baut genau einen Store und reicht ihn an ``PathSettingsUseCase``
    und die Repositories weiter, die Pfade brauchen.
    """

    def __init__(self, document: SettingsDocument, workspace: WorkspacePaths) -> None:
        """Bindet den Store an sein Dokument und den Arbeitsbereich der gespeicherten Werte.

        Args:
            document: Die Einstellungsdatei (``config/paths.json``).
            workspace: Bezug relativer Werte; aus dem Programmordner der Startskripte.
        """
        self._document = document
        self.workspace = workspace

    def load_values(self) -> dict[str, str]:
        """Lädt Pfadwerte mit Fallback auf die Defaults.

        Stand ein Wert noch nicht in normalisierter Form in der Datei, wird die
        normalisierte Fassung sofort zurückgeschrieben (bisheriges Verhalten).
        """
        payload = self._document.load()
        if not payload:
            return DEFAULT_PATH_VALUES.copy()
        values = _normalized_values(payload, self.workspace)
        changed = any(
            isinstance(payload.get(key), str) and str(payload[key]).strip() and values[key] != str(payload[key]).strip()
            for key in DEFAULT_PATH_VALUES
        )
        if changed:
            self._document.save(dict(values))
        return values

    def save_values(self, values: dict[str, str]) -> dict[str, str]:
        """Normalisiert und persistiert Pfadwerte; liefert die gespeicherte Fassung."""
        merged = _normalized_values(dict(values), self.workspace)
        self._document.save(dict(merged))
        return merged


def get_managed_paths(values: dict[str, str] | None, workspace: WorkspacePaths) -> ManagedPaths:
    """Konvertiert rohe Pfadwerte in ein aufgelöstes `ManagedPaths`-Objekt.

    Args:
        values: Gespeicherte Werte (``PathValuesStore.load_values``); fehlende gelten als leer.
        workspace: Bezug relativer Werte.

    Ein leerer Ordnerwert löst auf den Arbeitsbereich selbst auf (nicht eingestellt; die
    Pfadprüfung beim Start lässt so nichts durch). Ein leeres Manifest ergibt ``None``.
    """
    current = DEFAULT_PATH_VALUES.copy()
    if values:
        for key in DEFAULT_PATH_VALUES:
            raw = values.get(key)
            if isinstance(raw, str) and raw.strip():
                current[key] = raw.strip()
    manifest_raw = current[KOMPETENZ_MANIFEST_PATH_KEY]
    ub_raw = current[UB_DIR_KEY]
    return ManagedPaths(
        unterricht_dir=workspace.to_path(current[UNTERRICHT_DIR_KEY]),
        calendar_dir=workspace.to_path(current[CALENDAR_DIR_KEY]),
        baukasten_dir=workspace.to_path(current[BAUKASTEN_DIR_KEY]),
        fachinhalte_dir=workspace.to_path(current[FACHINHALTE_DIR_KEY]),
        fachdidaktik_dir=workspace.to_path(current[FACHDIDAKTIK_DIR_KEY]),
        materialien_dir=workspace.to_path(current[MATERIALIEN_DIR_KEY]),
        kompetenz_manifest_path=workspace.to_path(manifest_raw) if manifest_raw else None,
        ub_dir=workspace.to_path(ub_raw) if ub_raw else None,
    )


def resolve_fachinhalte_root(values: dict[str, str], workspace: WorkspacePaths) -> Path | None:
    """Löst den eingestellten Fachinhalte-Ordner auf (z. B. für den Kompetenzgraph).

    Der einzige offizielle Weg zu diesem Ordner: das Pfadfeld „Fachinhalte“
    (``FACHINHALTE_DIR_KEY``). Es gibt keine Suche nach Ordnernamen mehr; der
    Startdialog verlangt ohnehin einen gültigen Wert.

    Args:
        values: Die gespeicherten Pfadwerte (``PathValuesStore.load_values``).
        workspace: Bezug relativer Werte (``PathValuesStore.workspace``).

    Ein leerer Rohwert gilt als „nicht eingestellt“ – ``workspace.to_path("")``
    würde sonst den Arbeitsbereich selbst liefern, der als Ordner existiert und
    fälschlich als Treffer durchginge.

    Returns:
        Der Fachinhalte-Ordner, oder ``None``, wenn nicht eingestellt oder kein Ordner.
    """
    raw = values.get(FACHINHALTE_DIR_KEY, "").strip()
    if not raw:
        return None
    candidate = workspace.to_path(raw)
    return candidate if workspace.queries.is_dir(candidate) else None


def _contains_markdown_files(path: Path, queries: FileQueries) -> bool:
    """Ob unter *path* (rekursiv) mindestens eine ``.md``-Datei liegt; nicht lesbar zählt als nein.

    Früher ``next(rglob)`` mit ``except Exception``; jetzt fängt es nur den Port-Fehler,
    Programmierfehler laufen durch.
    """
    try:
        return bool(queries.find_files(path, "*.md", recursive=True))
    except StorageError:
        return False


def validate_paths(
    paths: ManagedPaths, queries: FileQueries, raw_values: dict[str, str] | None = None
) -> list[PathIssue]:
    """Prüft alle verwalteten Pfade auf Existenz, Typ und Inhaltsregeln.

    Args:
        paths: Aufgelöste Pfade (siehe `get_managed_paths`).
        queries: Dateisystem-Abfragen (Port) für Existenz, Art und Markdown-Inhalt.
        raw_values: Optional die rohen, unaufgelösten Werte (siehe `load_path_values`).
            Ein leerer Rohwert gilt als "nicht konfiguriert" und wird als eigener
            Issue gemeldet, statt über die (dann ggf. zufällig existierende)
            aufgelöste Pfadauflösung stillschweigend als gültig durchzugehen.
    """
    issues: list[PathIssue] = []

    value_by_key: dict[str, Path | None] = {
        UNTERRICHT_DIR_KEY: paths.unterricht_dir,
        CALENDAR_DIR_KEY: paths.calendar_dir,
        BAUKASTEN_DIR_KEY: paths.baukasten_dir,
        FACHINHALTE_DIR_KEY: paths.fachinhalte_dir,
        FACHDIDAKTIK_DIR_KEY: paths.fachdidaktik_dir,
        MATERIALIEN_DIR_KEY: paths.materialien_dir,
        KOMPETENZ_MANIFEST_PATH_KEY: paths.kompetenz_manifest_path,
        UB_DIR_KEY: paths.ub_dir,
    }

    for field in PATH_FIELD_DEFINITIONS:
        path = value_by_key[field.key]
        if path is None or (field.optional and raw_values is not None and not raw_values.get(field.key, "").strip()):
            continue  # optionales Feld leer: es gilt das Mitgelieferte
        if raw_values is not None and not raw_values.get(field.key, "").strip():
            issues.append(
                PathIssue(
                    key=field.key,
                    label=field.label,
                    path=path,
                    message=f"{field.label} ist nicht konfiguriert.",
                    pick_title=field.pick_title,
                )
            )
            continue

        if not queries.exists(path):
            issues.append(
                PathIssue(
                    key=field.key,
                    label=field.label,
                    path=path,
                    message=f"{field.label} fehlt:\n{path}",
                    pick_title=field.pick_title,
                )
            )
            continue

        if field.kind == "file":
            if not queries.is_file(path):
                issues.append(
                    PathIssue(
                        key=field.key,
                        label=field.label,
                        path=path,
                        message=f"{field.label} ist keine Datei:\n{path}",
                        pick_title=field.pick_title,
                    )
                )
            continue

        if not queries.is_dir(path):
            issues.append(
                PathIssue(
                    key=field.key,
                    label=field.label,
                    path=path,
                    message=f"{field.label} ist kein Verzeichnis:\n{path}",
                    pick_title=field.pick_title,
                )
            )
            continue

        if field.requires_markdown and not _contains_markdown_files(path, queries):
            issues.append(
                PathIssue(
                    key=field.key,
                    label=field.label,
                    path=path,
                    message=(
                        f"In {field.label} wurden keine Markdown-Dateien gefunden:\n{path}\n\n"
                        "Bitte einen anderen Ort wählen."
                    ),
                    pick_title=field.pick_title,
                )
            )

    return issues
