from __future__ import annotations

from pathlib import Path

from kursplaner.core.config.path_store import (
    BAUKASTEN_DIR_KEY,
    CALENDAR_DIR_KEY,
    FACHDIDAKTIK_DIR_KEY,
    FACHINHALTE_DIR_KEY,
    KOMPETENZ_MANIFEST_PATH_KEY,
    MATERIALIEN_DIR_KEY,
    PATH_FIELD_BY_KEY,
    PATH_FIELD_DEFINITIONS,
    UB_DIR_KEY,
    UNTERRICHT_DIR_KEY,
    ManagedPaths,
    PathFieldDefinition,
    PathIssue,
    PathValuesStore,
    WorkspacePaths,
    get_managed_paths,
    validate_paths,
)


class PathSettingsUseCase:
    """Kapselt Pfad-Konfiguration inkl. Laden, Validieren und Persistenz."""

    UNTERRICHT_KEY = UNTERRICHT_DIR_KEY
    CALENDAR_KEY = CALENDAR_DIR_KEY
    BAUKASTEN_KEY = BAUKASTEN_DIR_KEY
    FACHINHALTE_KEY = FACHINHALTE_DIR_KEY
    FACHDIDAKTIK_KEY = FACHDIDAKTIK_DIR_KEY
    MATERIALIEN_KEY = MATERIALIEN_DIR_KEY
    KOMPETENZ_MANIFEST_KEY = KOMPETENZ_MANIFEST_PATH_KEY
    UB_KEY = UB_DIR_KEY

    def __init__(self, path_values: PathValuesStore) -> None:
        """Bindet den Use Case an den Pfad-Store aus der Composition-Root."""
        self._path_values = path_values

    def load_values(self) -> dict[str, str]:
        """Lädt persistierte Pfadwerte aus dem Path-Store."""
        return self._path_values.load_values()

    def save_values(self, values: dict[str, str]) -> dict[str, str]:
        """Persistiert Pfadwerte und gibt die normalisierte Version zurück."""
        return self._path_values.save_values(values)

    @property
    def workspace(self) -> WorkspacePaths:
        """Arbeitsbereich, auf den sich die gespeicherten (relativen) Pfadwerte beziehen."""
        return self._path_values.workspace

    def resolve_value(self, raw: str) -> Path:
        """Löst einen gespeicherten oder eingegebenen Pfadwert absolut auf (relativ zum Arbeitsbereich)."""
        return self.workspace.to_path(raw)

    def to_managed_paths(self, values: dict[str, str] | None = None) -> ManagedPaths:
        """Konvertiert rohe Stringwerte in das typisierte `ManagedPaths`-Modell."""
        return get_managed_paths(values, self.workspace)

    def validate_values(self, values: dict[str, str]) -> list[PathIssue]:
        """Validiert Pfadwerte und liefert strukturierte Issues zurück."""
        return validate_paths(get_managed_paths(values, self.workspace), self.workspace.queries, values)

    @staticmethod
    def path_field_definitions() -> tuple[PathFieldDefinition, ...]:
        """Liefert alle im UI pflegbaren Pfadfelder in stabiler Reihenfolge."""
        return PATH_FIELD_DEFINITIONS

    @staticmethod
    def path_field_by_key(key: str) -> PathFieldDefinition | None:
        """Liefert Metadaten zu einem bekannten Pfadkey oder `None`."""
        return PATH_FIELD_BY_KEY.get(key)

    def first_issue(self, values: dict[str, str]) -> PathIssue | None:
        """Liefert das erste Validierungsproblem oder `None` bei gültigen Pfaden."""
        issues = self.validate_values(values)
        return issues[0] if issues else None

    def suggest_initial_dir(self, problem_path: Path) -> str:
        """Schlägt ein sinnvolles Startverzeichnis für Dateidialoge vor (Abfragen über den Arbeitsbereich)."""
        queries = self.workspace.queries
        if queries.is_dir(problem_path):
            return str(problem_path)
        if queries.is_dir(problem_path.parent):
            return str(problem_path.parent)
        return str(Path.home())

    def apply_selected_path(self, values: dict[str, str], key: str, selected: str) -> tuple[dict[str, str], bool]:
        """Übernimmt eine Nutzerauswahl für bekannte Pfadkeys inkl. Änderungsflag."""
        if key not in PATH_FIELD_BY_KEY:
            return values, False
        normalized = self.workspace.normalize(selected)
        if not normalized:
            return values, False
        updated = dict(values)
        changed = updated.get(key, "") != normalized
        updated[key] = normalized
        return updated, changed

    def resolve_unterricht_dir(self, values: dict[str, str]) -> Path:
        """Liefert den aufgelösten Unterrichtspfad aus den gespeicherten Werten."""
        return self.to_managed_paths(values).unterricht_dir

    def resolve_calendar_dir(self, values: dict[str, str]) -> Path:
        """Liefert den aufgelösten Kalenderpfad aus den gespeicherten Werten."""
        return self.to_managed_paths(values).calendar_dir

    def resolve_for_key(self, values: dict[str, str], key: str) -> Path | None:
        """Liefert den aufgelösten Pfad für einen bekannten Path-Key, ``None`` für ein leeres Feld.

        Ein leerer (oder nur aus Leerzeichen bestehender) Wert heißt „nicht eingestellt“,
        für jedes Feld. ``ManagedPaths`` löst ihn dagegen auf den Arbeitsbereich auf (die
        Pfadprüfung beim Start); hier würde das ein Ordnerfeld als vorhanden ausgeben,
        und Hinweise wie „Baukastenordner fehlt“ erschienen nie.

        Raises:
            KeyError: *key* ist kein bekannter Path-Key.
        """
        raw = (values or {}).get(key)
        if key in PATH_FIELD_BY_KEY and not (isinstance(raw, str) and raw.strip()):
            return None
        paths = self.to_managed_paths(values)
        mapping = {
            UNTERRICHT_DIR_KEY: paths.unterricht_dir,
            CALENDAR_DIR_KEY: paths.calendar_dir,
            BAUKASTEN_DIR_KEY: paths.baukasten_dir,
            FACHINHALTE_DIR_KEY: paths.fachinhalte_dir,
            FACHDIDAKTIK_DIR_KEY: paths.fachdidaktik_dir,
            MATERIALIEN_DIR_KEY: paths.materialien_dir,
            KOMPETENZ_MANIFEST_PATH_KEY: paths.kompetenz_manifest_path,
            UB_DIR_KEY: paths.ub_dir,
        }
        if key not in mapping:
            raise KeyError(f"Unbekannter Path-Key: {key}")
        return mapping[key]
