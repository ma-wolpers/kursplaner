from __future__ import annotations

from pathlib import Path

from kursplaner.core.config.path_store import UB_DIR_KEY, PathValuesStore
from kursplaner.core.domain.unterrichtsbesuch_policy import (
    UB_DEVELOPMENT_FIELDS,
    UB_OVERVIEW_FILE_NAME,
    UB_YAML_KEY_BEOBACHTUNG,
    UB_YAML_KEY_BEREICH,
    UB_YAML_KEY_EINHEIT,
    UB_YAML_KEY_LANGENTWURF,
)
from kursplaner.core.domain.yaml_registry import (
    YamlSchema,
    body_after_frontmatter,
    parse_yaml_frontmatter,
    render_yaml_frontmatter,
)
from kursplaner.core.ports.storage_errors import UbFolderMissingError
from kursplaner.infrastructure.storage import (
    atomic_write_text,
    delete_file,
    ensure_dir,
    find_files,
    is_file,
    move,
    path_exists,
    read_text,
    real_path,
)

_UB_SCHEMA = YamlSchema(
    label="UB-Datei",
    required_keys=(UB_YAML_KEY_BEREICH, UB_YAML_KEY_LANGENTWURF, UB_YAML_KEY_BEOBACHTUNG, UB_YAML_KEY_EINHEIT),
    non_empty_keys=(UB_YAML_KEY_EINHEIT,),
)
"""Kein geschlossenes Schluesselset: Altdateien mit einem inzwischen entfernten
`Jahrgangsstufe`-Feld (vor der Umstellung auf die Kurs-`Stufe` als Single
Source of Truth) laden weiterhin fehlerfrei, da nur `required_keys`/
`non_empty_keys` geprueft werden; das obsolete Feld faellt beim naechsten
Speichern automatisch weg (siehe `_UB_ORDERED_KEYS`)."""
_UB_ORDERED_KEYS = (
    UB_YAML_KEY_BEREICH,
    UB_YAML_KEY_LANGENTWURF,
    UB_YAML_KEY_BEOBACHTUNG,
    UB_YAML_KEY_EINHEIT,
    *UB_DEVELOPMENT_FIELDS,
)


class UbFileAccess:
    """Lesen, Schreiben, Umbenennen und Löschen einzelner UB-Dateien (Pfad gegeben).

    Kennt keinen UB-Ordner und keine Einstellungen; das Format (Frontmatter-Schema,
    Schlüsselreihenfolge) steht nur hier. `FileSystemUbRepository` ergänzt den
    eingestellten Ordner; Werkzeuge mit eigenem Ordner (``--ub-dir``) nutzen diese
    Klasse direkt, ohne die Konfiguration zu lesen.
    """

    @staticmethod
    def _render_yaml_frontmatter(yaml_data: dict[str, object]) -> str:
        """Rendert die UB-Frontmatter über die zentrale `yaml_registry.render_yaml_frontmatter`.

        UB-Dateien tragen immer alle Schlüssel aus `_UB_ORDERED_KEYS` (auch leer),
        anders als Lesson-Dateien, die fehlende Schlüssel überspringen — daher
        wird `values` hier vorab für jeden Key befüllt (Entwicklungslisten mit
        ``[]``, sonst ``""``), statt `yaml_data` direkt durchzureichen.
        """
        values = {key: yaml_data.get(key, [] if key in UB_DEVELOPMENT_FIELDS else "") for key in _UB_ORDERED_KEYS}
        return render_yaml_frontmatter(_UB_ORDERED_KEYS, values)

    def save_ub_markdown(self, ub_path: Path, yaml_data: dict[str, object], body: str) -> None:
        """Schreibt UB-Frontmatter plus *body* wörtlich (Struktur des Bodys: `ub_markdown_sections`).

        Das Repository rendert den Body nicht selbst: Use Cases reichen den
        bestehenden Body durch und ändern nur die Abschnitte, die sie betreffen,
        damit zusätzlicher Text der Nutzerin nie verloren geht.
        """
        ensure_dir(ub_path.parent)
        text = str(body or "").lstrip("\n")
        if text and not text.endswith("\n"):
            text += "\n"
        atomic_write_text(ub_path, self._render_yaml_frontmatter(yaml_data) + text, encoding="utf-8")

    def load_ub_markdown(self, ub_path: Path) -> tuple[dict[str, object], str]:
        """Liest UB-Frontmatter plus restlichen Markdown-Body."""
        text = read_text(ub_path)
        yaml_data, raw_text = parse_yaml_frontmatter(text, _UB_SCHEMA, source_label=str(ub_path))
        return yaml_data, body_after_frontmatter(raw_text)

    def rename_ub_markdown(self, source: Path, target: Path) -> Path:
        """Benennt eine UB-Datei um und gibt den Zielpfad zurück."""
        source_resolved = real_path(source.expanduser())
        target_resolved = real_path(target.expanduser())
        ensure_dir(target_resolved.parent)
        if source_resolved == target_resolved:
            return target_resolved
        move(source_resolved, target_resolved)
        return target_resolved

    def delete_ub_markdown(self, path: Path) -> None:
        """Löscht eine UB-Datei, falls sie vorhanden ist."""
        target = real_path(path.expanduser())
        if is_file(target):
            delete_file(target)


class FileSystemUbRepository(UbFileAccess):
    """Dateisystem-Repository für UB-Markdowns und die UB-Übersicht im eingestellten UB-Ordner.

    Der Ordner ist das Pfadfeld „UB-Ordner“ (``UB_DIR_KEY``) und wird bei jedem Zugriff
    frisch aus dem Pfad-Store gelesen, sodass eine Änderung in den Einstellungen sofort
    gilt. Leer: ``UbFolderMissingError``. Reine Pfad- und Leseabfragen legen keinen Ordner
    an; erst Schreiben (UB-Datei, Übersicht, Umbenennen) sorgt dafür.
    """

    def __init__(self, path_values: PathValuesStore) -> None:
        """Bindet das Repository an die gespeicherten Pfade (Feld „UB-Ordner“).

        Args:
            path_values: Pfad-Store der Verdrahtung; sein Arbeitsbereich löst relative Werte auf.
        """
        self._path_values = path_values

    def _configured_root(self) -> Path | None:
        raw = self._path_values.load_values().get(UB_DIR_KEY, "").strip()
        return self._path_values.workspace.to_path(raw) if raw else None

    def has_ub_folder(self) -> bool:
        """``True``, wenn im Pfadfeld „UB-Ordner“ ein Ordner eingestellt ist."""
        return self._configured_root() is not None

    def _ub_root(self) -> Path:
        root = self._configured_root()
        if root is None:
            raise UbFolderMissingError()
        return root

    def ensure_ub_root(self) -> Path:
        """Stellt den UB-Ordner sicher und liefert ihn zurück."""
        root = self._ub_root()
        ensure_dir(root)
        return root

    def ub_overview_path(self) -> Path:
        """Liefert den Zielpfad der UB-Übersichtsdatei."""
        return self._ub_root() / UB_OVERVIEW_FILE_NAME

    def ub_markdown_path(self, stem: str) -> Path:
        """Pfad der UB-Datei zu einem Dateistamm – einzige Stelle der Namensregel (``<UB-Ordner>/<stem>.md``)."""
        return self._ub_root() / f"{str(stem).strip()}.md"

    def unique_ub_markdown_path(self, stem: str) -> Path:
        """Ermittelt einen kollisionsfreien UB-Dateipfad mit .md-Endung."""
        cleaned = str(stem or "").strip() or "ub 00-00-00"
        base = self.ub_markdown_path(cleaned)
        if not path_exists(base):
            return base

        suffix = 2
        while True:
            candidate = self.ub_markdown_path(f"{cleaned} {suffix}")
            if not path_exists(candidate):
                return candidate
            suffix += 1

    def list_ub_markdown_files(self) -> list[Path]:
        """Listet UB-Markdowns sortiert nach Dateiname (leer, solange der Ordner noch nicht existiert)."""
        root = self._ub_root()
        return sorted(
            [path for path in find_files(root, "*.md") if path.name != UB_OVERVIEW_FILE_NAME],
            key=lambda item: item.name.lower(),
        )

    def save_ub_overview(self, markdown: str) -> Path:
        """Speichert die Übersichts-Markdown und liefert den Zielpfad zurück (legt den UB-Ordner an)."""
        path = self.ensure_ub_root() / UB_OVERVIEW_FILE_NAME
        text = str(markdown or "")
        if text and not text.endswith("\n"):
            text += "\n"
        atomic_write_text(path, text, encoding="utf-8")
        return path

    def load_ub_overview(self) -> str:
        """Liest die Übersichts-Markdown oder liefert leer bei Nichtvorhandensein."""
        path = self.ub_overview_path()
        if not is_file(path):
            return ""
        return read_text(path)
