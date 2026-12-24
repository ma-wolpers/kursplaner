from dataclasses import dataclass
from os.path import relpath
from pathlib import Path

from kursplaner.core.ports.settings_document import SettingsDocument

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
    UNTERRICHT_DIR_KEY as UNTERRICHT_DIR_KEY,
)
from .path_field_definitions import (
    PathFieldDefinition as PathFieldDefinition,
)
from .settings import (
    DEFAULT_BAUKASTEN_DIR,
    DEFAULT_FACHDIDAKTIK_DIR,
    DEFAULT_FACHINHALTE_DIR,
    DEFAULT_KOMPETENZ_MANIFEST_PATH,
    DEFAULT_MATERIALIEN_DIR,
    DEFAULT_UNTERRICHT_DIR,
    WORKSPACE_ROOT,
)


def _resolve_workspace_path(raw: str | Path) -> Path:
    raw_text = str(raw).strip()
    if raw_text.startswith("__abs__/"):
        parts = [part for part in raw_text.split("/") if part]
        if len(parts) >= 2:
            drive = parts[1]
            tail_parts = parts[2:]
            if len(drive) == 1 and drive.isalpha():
                if tail_parts:
                    return Path(f"{drive.upper()}:/", *tail_parts).expanduser().resolve()
                return Path(f"{drive.upper()}:/").expanduser().resolve()

    path = Path(raw_text).expanduser()
    if not path.is_absolute():
        path = WORKSPACE_ROOT / path
    return path.resolve()


def _to_workspace_relative(path: Path) -> str:
    try:
        relative = Path(relpath(path, WORKSPACE_ROOT))
        return relative.as_posix()
    except ValueError:
        drive = path.drive.rstrip(":").lower()
        tail_parts = list(path.parts)
        if path.drive:
            tail_parts = tail_parts[1:]
        if tail_parts and tail_parts[0] in {"\\", "/"}:
            tail_parts = tail_parts[1:]
        if len(drive) == 1 and drive.isalpha():
            if tail_parts:
                return f"__abs__/{drive}/" + "/".join(tail_parts)
            return f"__abs__/{drive}"
        return path.as_posix().lstrip("/")


def normalize_path_value(raw: str) -> str:
    value = raw.strip()
    if not value:
        return ""
    return _to_workspace_relative(_resolve_workspace_path(value))


def resolve_path_value(raw: str) -> Path:
    return _resolve_workspace_path(raw)


def infer_workspace_root_from_path(path: Path) -> Path:
    """Infer workspace root from a file or directory path without folder-name coupling."""

    resolved = path.expanduser().resolve()
    start = resolved if resolved.is_dir() else resolved.parent

    for candidate in (start, *start.parents):
        if candidate.name.casefold() == "7thvault":
            return candidate.parent
        vault_dir = candidate / "7thVault"
        if vault_dir.exists() and vault_dir.is_dir():
            return candidate

    if resolved.anchor:
        return Path(resolved.anchor)
    return start


def infer_obsidian_vault_root(path: Path) -> Path | None:
    """Findet die Obsidian-Vault-Wurzel (Ordner mit ``.obsidian``) oberhalb eines Pfads.

    Anders als `infer_workspace_root_from_path` (liefert den Ordner *über* dem
    Vault) ist dies die Basis, relativ zu der Obsidian Pfad-Links wie
    ``[[Ordner/Datei]]`` auflöst.

    Returns:
        Die Vault-Wurzel oder ``None``, wenn kein Vorfahre einen ``.obsidian``-Ordner hat.
    """
    resolved = path.expanduser().resolve()
    start = resolved if resolved.is_dir() else resolved.parent
    for candidate in (start, *start.parents):
        if (candidate / ".obsidian").is_dir():
            return candidate
    return None


def serialize_workspace_relative_path(path: Path) -> str:
    """Serialisiert Pfade konsistent relativ zum konfigurierten Workspace-Stamm."""
    return _to_workspace_relative(path.expanduser().resolve())


DEFAULT_PATH_VALUES = {
    UNTERRICHT_DIR_KEY: normalize_path_value(str(DEFAULT_UNTERRICHT_DIR)),
    # Kein geratener Default: der Kalenderordner ist rein lokale Konfiguration
    # (siehe validate_paths) und wird beim ersten Start interaktiv erfragt.
    CALENDAR_DIR_KEY: "",
    BAUKASTEN_DIR_KEY: normalize_path_value(str(DEFAULT_BAUKASTEN_DIR)),
    FACHINHALTE_DIR_KEY: normalize_path_value(str(DEFAULT_FACHINHALTE_DIR)),
    FACHDIDAKTIK_DIR_KEY: normalize_path_value(str(DEFAULT_FACHDIDAKTIK_DIR)),
    MATERIALIEN_DIR_KEY: normalize_path_value(str(DEFAULT_MATERIALIEN_DIR)),
    KOMPETENZ_MANIFEST_PATH_KEY: normalize_path_value(str(DEFAULT_KOMPETENZ_MANIFEST_PATH)),
}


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
    kompetenz_manifest_path: Path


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


def _normalized_values(raw_values: dict[str, object]) -> dict[str, str]:
    """Defaults, überschrieben von jedem nicht leeren, normalisierbaren Rohwert aus *raw_values*."""
    values = DEFAULT_PATH_VALUES.copy()
    for key in DEFAULT_PATH_VALUES:
        raw = raw_values.get(key)
        if isinstance(raw, str) and raw.strip():
            normalized = normalize_path_value(raw)
            if normalized:
                values[key] = normalized
    return values


class PathValuesStore:
    """Liest und schreibt die verwalteten Pfade (``config/paths.json``) über ein :class:`SettingsDocument`.

    Gespeichert werden nur workspace-relative Werte (siehe :func:`normalize_path_value`);
    die Composition-Root baut genau einen Store und reicht ihn an ``PathSettingsUseCase``
    und die Repositories weiter, die Pfade brauchen.
    """

    def __init__(self, document: SettingsDocument) -> None:
        """Bindet den Store an sein Dokument."""
        self._document = document

    def load_values(self) -> dict[str, str]:
        """Lädt Pfadwerte mit Fallback auf die Defaults.

        Stand ein Wert noch nicht in normalisierter Form in der Datei, wird die
        normalisierte Fassung sofort zurückgeschrieben (bisheriges Verhalten).
        """
        payload = self._document.load()
        if not payload:
            return DEFAULT_PATH_VALUES.copy()
        values = _normalized_values(payload)
        changed = any(
            isinstance(payload.get(key), str) and str(payload[key]).strip() and values[key] != str(payload[key]).strip()
            for key in DEFAULT_PATH_VALUES
        )
        if changed:
            self._document.save(dict(values))
        return values

    def save_values(self, values: dict[str, str]) -> dict[str, str]:
        """Normalisiert und persistiert Pfadwerte; liefert die gespeicherte Fassung."""
        merged = _normalized_values(dict(values))
        self._document.save(dict(merged))
        return merged


def get_managed_paths(values: dict[str, str] | None = None) -> ManagedPaths:
    """Konvertiert rohe Pfadwerte in ein aufgelöstes `ManagedPaths`-Objekt."""
    current = DEFAULT_PATH_VALUES.copy()
    if values:
        for key in DEFAULT_PATH_VALUES:
            raw = values.get(key)
            if isinstance(raw, str) and raw.strip():
                current[key] = raw.strip()
    return ManagedPaths(
        unterricht_dir=resolve_path_value(current[UNTERRICHT_DIR_KEY]),
        calendar_dir=resolve_path_value(current[CALENDAR_DIR_KEY]),
        baukasten_dir=resolve_path_value(current[BAUKASTEN_DIR_KEY]),
        fachinhalte_dir=resolve_path_value(current[FACHINHALTE_DIR_KEY]),
        fachdidaktik_dir=resolve_path_value(current[FACHDIDAKTIK_DIR_KEY]),
        materialien_dir=resolve_path_value(current[MATERIALIEN_DIR_KEY]),
        kompetenz_manifest_path=resolve_path_value(current[KOMPETENZ_MANIFEST_PATH_KEY]),
    )


def _find_named_child(parent: Path, keywords: tuple[str, ...]) -> Path | None:
    """Findet ein Unterverzeichnis, dessen Name eines der Keywords enthält (case-/leerzeichen-insensitiv).

    Zentrale Ablösung der zuvor identisch in
    `FileSystemSubjectSourceRepository._find_named_child` (Infrastructure-Schicht)
    implementierten Suchlogik -- lebt hier, da sie von mehr als einer
    Repository-Klasse benötigt wird und `core/config` die gemeinsame, von
    `infrastructure` abhängige Schicht darunter ist (nie umgekehrt).
    """
    if not parent.exists() or not parent.is_dir():
        return None

    normalized_keywords = [keyword.lower().replace(" ", "") for keyword in keywords]
    for child in parent.iterdir():
        if not child.is_dir():
            continue
        token = child.name.lower().replace(" ", "")
        if any(keyword in token for keyword in normalized_keywords):
            return child
    return None


def resolve_fachinhalte_root(unterricht_dir: Path, values: dict[str, str]) -> Path | None:
    """Löst den offiziellen "Fachinhalte"-Wurzelordner auf (z. B. für den Kompetenzgraph).

    Zentrale Ablösung der zuvor unabhängig in
    `FileSystemSubjectSourceRepository._subject_roots()` implementierten
    Fachinhalte-Hälfte dieser Logik -- der EINZIGE offizielle Weg, um an
    den Wurzelordner "34 Fachinhalte" zu gelangen. Erst wird der explizit
    konfigurierte `FACHINHALTE_DIR_KEY`-Pfad geprüft; existiert er nicht
    (leer/ungültig), wird unterhalb des Baukasten-Ordners (ebenfalls
    konfiguriert, mit Fallback auf `<unterricht_dir>/../30 Baukasten`)
    nach einem Unterordner gesucht, dessen Name "34 fachinhalte" (oder die
    im Vault vorkommende historische Falschschreibung "34 fachenhalte")
    enthält.

    Args:
        unterricht_dir: Unterrichts-Basisverzeichnis, nur für den
            Baukasten-Fallback relevant.
        values: Die gespeicherten Pfadwerte (``PathValuesStore.load_values``).

    Ein leerer/nur-Leerzeichen-Rohwert für einen der beiden Settings-Keys
    gilt explizit als "nicht konfiguriert" (nicht als impliziter
    Arbeitsverzeichnis-Pfad) -- `resolve_path_value("")` würde sonst auf
    den Workspace-Wurzelordner auflösen, der zufällig existiert und ein
    Verzeichnis ist, und damit fälschlich als gültiger Treffer durchgehen.

    Returns:
        Der aufgelöste Fachinhalte-Wurzelordner, oder `None`, wenn weder
        die Konfiguration noch die Fallback-Suche etwas Gültiges liefert.
    """
    baukasten_raw = values.get(BAUKASTEN_DIR_KEY, "").strip()
    baukasten_dir = resolve_path_value(baukasten_raw) if baukasten_raw else None
    if baukasten_dir is None or not baukasten_dir.exists() or not baukasten_dir.is_dir():
        baukasten_dir = unterricht_dir.parent / "30 Baukasten"

    fachinhalte_raw = values.get(FACHINHALTE_DIR_KEY, "").strip()
    if fachinhalte_raw:
        fachinhalte_candidate = resolve_path_value(fachinhalte_raw)
        if fachinhalte_candidate.exists() and fachinhalte_candidate.is_dir():
            return fachinhalte_candidate
    return _find_named_child(baukasten_dir, ("34 fachinhalte", "34 fachenhalte"))


def _contains_markdown_files(path: Path) -> bool:
    try:
        next(path.rglob("*.md"))
        return True
    except StopIteration:
        return False
    except Exception:
        return False


def validate_paths(paths: ManagedPaths, raw_values: dict[str, str] | None = None) -> list[PathIssue]:
    """Prüft alle verwalteten Pfade auf Existenz, Typ und Inhaltsregeln.

    Args:
        paths: Aufgelöste Pfade (siehe `get_managed_paths`).
        raw_values: Optional die rohen, unaufgelösten Werte (siehe `load_path_values`).
            Ein leerer Rohwert gilt als "nicht konfiguriert" und wird als eigener
            Issue gemeldet, statt über die (dann ggf. zufällig existierende)
            aufgelöste Pfadauflösung stillschweigend als gültig durchzugehen.
    """
    issues: list[PathIssue] = []

    value_by_key: dict[str, Path] = {
        UNTERRICHT_DIR_KEY: paths.unterricht_dir,
        CALENDAR_DIR_KEY: paths.calendar_dir,
        BAUKASTEN_DIR_KEY: paths.baukasten_dir,
        FACHINHALTE_DIR_KEY: paths.fachinhalte_dir,
        FACHDIDAKTIK_DIR_KEY: paths.fachdidaktik_dir,
        MATERIALIEN_DIR_KEY: paths.materialien_dir,
        KOMPETENZ_MANIFEST_PATH_KEY: paths.kompetenz_manifest_path,
    }

    for field in PATH_FIELD_DEFINITIONS:
        if raw_values is not None and not raw_values.get(field.key, "").strip():
            issues.append(
                PathIssue(
                    key=field.key,
                    label=field.label,
                    path=value_by_key[field.key],
                    message=f"{field.label} ist nicht konfiguriert.",
                    pick_title=field.pick_title,
                )
            )
            continue

        path = value_by_key[field.key]
        if not path.exists():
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
            if not path.is_file():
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

        if not path.is_dir():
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

        if field.requires_markdown and not _contains_markdown_files(path):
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
