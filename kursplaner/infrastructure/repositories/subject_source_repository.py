from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from kursplaner.core.config.path_store import (
    FACHDIDAKTIK_DIR_KEY,
    PathValuesStore,
    resolve_fachinhalte_root,
)
from kursplaner.infrastructure.repositories.file_signature import file_mtime_ns
from kursplaner.infrastructure.storage import (
    atomic_write_json,
    find_files,
    is_dir,
    is_file,
    list_entries,
    read_json_or_default,
    real_path,
)


@dataclass(frozen=True)
class _SubjectSourceCacheEntry:
    inhalte: list[str]
    methodik: list[str]
    inhalte_dir_key: str
    methodik_dir_key: str
    inhalte_dir_mtime_ns: int | None
    methodik_dir_mtime_ns: int | None


def _sub_folders(folder: Path) -> list[Path]:
    """Alle Unterordner von *folder*, rekursiv (wie früher ``rglob("*")`` + ``is_dir()``).

    Ein verlinkter Ordner zählt mit (``is_dir`` folgt dem Link), wird aber nicht betreten:
    ``list_entries`` meldet Links nicht als Ordner, so wie ``rglob`` ihnen nicht folgt.
    """
    found: list[Path] = []
    pending = [folder]
    while pending:
        for entry in list_entries(pending.pop()):
            if entry.is_dir:
                pending.append(entry.path)
            if is_dir(entry.path):
                found.append(entry.path)
    return found


class FileSystemSubjectSourceRepository:
    _MANIFEST_NAME = ".kursplaner_subject_index.json"

    def __init__(self, path_values: PathValuesStore):
        """Initialisiert den in-memory Cache pro Unterrichtspfad und Fach.

        Args:
            path_values: Gespeicherte Pfade (Baukasten, Fachinhalte, Fachdidaktik).
        """
        self._path_values = path_values
        self._cache: dict[tuple[str, str], _SubjectSourceCacheEntry] = {}

    @staticmethod
    def _dir_key(path: Path) -> str:
        """Erzeugt einen stabilen, case-insensitiven Schlüssel für Verzeichnisse."""
        return str(real_path(path)).lower()

    def _manifest_path(self, folder: Path) -> Path:
        """Liefert den Pfad zur Index-Manifestdatei eines Quellenordners."""
        return folder / self._MANIFEST_NAME

    def _load_manifest(self, folder: Path) -> dict[str, object] | None:
        """Lädt ein gültiges Manifest (Version 1) oder `None` bei Ungültigkeit."""
        manifest_path = self._manifest_path(folder)
        if not is_file(manifest_path):
            return None

        raw = read_json_or_default(manifest_path, None, tolerate=("missing", "unreadable", "invalid"))
        if not isinstance(raw, dict):
            return None
        if raw.get("version") != 1:
            return None
        return raw

    def _collect_dir_mtimes(self, folder: Path) -> dict[str, int]:
        """Erfasst `mtime`-Signaturen aller Unterordner relativ zum Root."""
        if not is_dir(folder):
            return {}

        mtimes: dict[str, int] = {".": file_mtime_ns(folder) or 0}
        for path in _sub_folders(folder):
            rel = path.relative_to(folder).as_posix()
            mtimes[rel] = file_mtime_ns(path) or 0
        return mtimes

    def _scan_markdown_files(self, folder: Path) -> dict[str, int]:
        """Scannt Markdown-Dateien rekursiv und liefert relative Pfade mit `mtime`."""
        if not is_dir(folder):
            return {}

        collected: dict[str, int] = {}
        for path in find_files(folder, "*.md", recursive=True):
            if path.name == self._MANIFEST_NAME:
                continue
            rel = path.relative_to(folder).as_posix()
            mtime = file_mtime_ns(path)
            if mtime is not None:
                collected[rel] = mtime
        return collected

    def _stems_from_files(self, files: dict[str, int]) -> list[str]:
        """Leitet eindeutige Dateistämme aus relativen Dateipfaden ab."""
        stems = [Path(rel).stem.strip() for rel in files.keys() if Path(rel).stem.strip()]
        return sorted(set(stems), key=lambda text: text.lower())

    def _write_manifest(self, folder: Path, files: dict[str, int], dirs: dict[str, int]) -> None:
        """Schreibt Manifestdaten atomar; I/O-Fehler propagieren."""
        payload = {
            "version": 1,
            "root_mtime_ns": file_mtime_ns(folder),
            "dirs": dirs,
            "files": files,
            "stems": self._stems_from_files(files),
        }
        atomic_write_json(self._manifest_path(folder), payload)

    def _load_stems_incremental(self, folder: Path | None) -> tuple[list[str], int | None]:
        """Lädt Themenstämme inkrementell über Manifest + Verzeichnisänderungen.

        Args:
            folder: Quellenordner eines Fachs; ``None`` = Wurzel nicht eingestellt (früher
                ``Path()``, das ist aber der aktuelle Ordner und wurde dann gescannt).
        """
        if folder is None or not is_dir(folder):
            return [], None

        current_root_mtime = file_mtime_ns(folder)
        manifest = self._load_manifest(folder)
        if manifest is not None:
            manifest_root_mtime = manifest.get("root_mtime_ns")
            stems = manifest.get("stems")
            if manifest_root_mtime == current_root_mtime and isinstance(stems, list):
                normalized_stems = [str(item).strip() for item in stems if str(item).strip()]
                return sorted(set(normalized_stems), key=lambda text: text.lower()), current_root_mtime

        if manifest is None:
            files = self._scan_markdown_files(folder)
            dirs = self._collect_dir_mtimes(folder)
            self._write_manifest(folder, files, dirs)
            return self._stems_from_files(files), current_root_mtime

        known_files_raw = manifest.get("files", {})
        known_dirs_raw = manifest.get("dirs", {})
        known_files_dict = known_files_raw if isinstance(known_files_raw, dict) else {}
        known_dirs_dict = known_dirs_raw if isinstance(known_dirs_raw, dict) else {}
        known_files: dict[str, int] = {str(rel): int(mtime) for rel, mtime in known_files_dict.items()}
        known_dirs: dict[str, int] = {str(rel): int(mtime) for rel, mtime in known_dirs_dict.items()}

        updated_files: dict[str, int] = {}
        for rel in list(known_files.keys()):
            path = folder / rel
            mtime = file_mtime_ns(path) if is_file(path) else None
            if mtime is not None:
                updated_files[rel] = mtime

        current_dirs = self._collect_dir_mtimes(folder)
        changed_dirs: set[str] = set()
        for rel, mtime in current_dirs.items():
            if known_dirs.get(rel) != mtime:
                changed_dirs.add(rel)
        for rel in known_dirs.keys():
            if rel not in current_dirs:
                changed_dirs.add(rel)

        def _is_under(rel_file: str, rel_dir: str) -> bool:
            if rel_dir in {"", "."}:
                return True
            return rel_file == rel_dir or rel_file.startswith(f"{rel_dir}/")

        if changed_dirs:
            for rel_dir in changed_dirs:
                for rel_file in list(updated_files.keys()):
                    if _is_under(rel_file, rel_dir):
                        updated_files.pop(rel_file, None)

            for rel_dir in changed_dirs:
                target_dir = folder if rel_dir in {"", "."} else (folder / rel_dir)
                if not is_dir(target_dir):
                    continue
                for path in find_files(target_dir, "*.md", recursive=True):
                    if path.name == self._MANIFEST_NAME:
                        continue
                    rel = path.relative_to(folder).as_posix()
                    mtime = file_mtime_ns(path)
                    if mtime is not None:
                        updated_files[rel] = mtime

        self._write_manifest(folder, updated_files, current_dirs)
        return self._stems_from_files(updated_files), current_root_mtime

    def _subject_roots(self) -> tuple[Path | None, Path | None]:
        """Fachinhalte- und Fachdidaktik-Ordner aus den Einstellungen (``None``: nicht eingestellt).

        Die Fachinhalte-Hälfte delegiert an `resolve_fachinhalte_root()`
        (`core/config/path_store.py`), den auch vom Kompetenzgraph genutzten
        offiziellen Weg; Ordnernamen werden nicht gesucht.
        """
        values = self._path_values.load_values()
        workspace = self._path_values.workspace
        fachinhalte_root = resolve_fachinhalte_root(values, workspace)

        fachdidaktik_raw = values.get(FACHDIDAKTIK_DIR_KEY, "").strip()
        fachdidaktik_candidate = workspace.resolve(fachdidaktik_raw) if fachdidaktik_raw else None
        fachdidaktik_root = (
            fachdidaktik_candidate if fachdidaktik_candidate and is_dir(fachdidaktik_candidate) else None
        )
        return fachinhalte_root, fachdidaktik_root

    def _available_subjects(self, fachinhalte_root: Path | None, fachdidaktik_root: Path | None) -> list[str]:
        """Vereinigt verfügbare Fachordner aus beiden Quellenwurzeln."""
        subjects: set[str] = set()
        for root in (fachinhalte_root, fachdidaktik_root):
            if root is None or not is_dir(root):
                continue
            for child in (entry.path for entry in list_entries(root)):
                if is_dir(child) and child.name.strip():
                    subjects.add(child.name.strip())
        return sorted(subjects, key=lambda text: text.lower())

    def rebuild_index(self, unterricht_dir: Path, subject_folder: str | None = None) -> int:
        """Baut Manifest-Indizes vollständig neu auf, optional nur für ein Fach."""
        resolved_dir = real_path(unterricht_dir.expanduser())
        if not is_dir(resolved_dir):
            return 0

        fachinhalte_root, fachdidaktik_root = self._subject_roots()
        if subject_folder is not None and subject_folder.strip():
            targets = [subject_folder.strip()]
        else:
            targets = self._available_subjects(fachinhalte_root, fachdidaktik_root)

        rebuilt = 0
        for subject in targets:
            inhalte_dir = (fachinhalte_root / subject) if fachinhalte_root is not None else None
            methodik_dir = (fachdidaktik_root / subject) if fachdidaktik_root is not None else None

            for folder in (inhalte_dir, methodik_dir):
                if folder is None or not is_dir(folder):
                    continue
                files = self._scan_markdown_files(folder)
                dirs = self._collect_dir_mtimes(folder)
                self._write_manifest(folder, files, dirs)
                rebuilt += 1

        self.invalidate_cache(unterricht_dir=resolved_dir, subject_folder=subject_folder)
        return rebuilt

    def resolve_subject_sources(self, unterricht_dir: Path, subject_folder: str) -> tuple[list[str], list[str]]:
        """Liefert Fachquellen (Inhalte/Methodik) für ein Fach mit Cache-Validierung."""
        key = (str(real_path(unterricht_dir.expanduser())).lower(), subject_folder.strip().lower())

        fachinhalte_root, fachdidaktik_root = self._subject_roots()

        # None = Wurzel nicht eingestellt; nie Path(), das wäre der aktuelle Ordner.
        inhalte_dir = (fachinhalte_root / subject_folder) if fachinhalte_root else None
        methodik_dir = (fachdidaktik_root / subject_folder) if fachdidaktik_root else None

        inhalte_dir_key = self._dir_key(inhalte_dir) if inhalte_dir is not None and is_dir(inhalte_dir) else ""
        methodik_dir_key = self._dir_key(methodik_dir) if methodik_dir is not None and is_dir(methodik_dir) else ""
        inhalte_mtime = file_mtime_ns(inhalte_dir) if inhalte_dir_key else None
        methodik_mtime = file_mtime_ns(methodik_dir) if methodik_dir_key else None

        cached = self._cache.get(key)
        if (
            cached is not None
            and cached.inhalte_dir_key == inhalte_dir_key
            and cached.methodik_dir_key == methodik_dir_key
            and cached.inhalte_dir_mtime_ns == inhalte_mtime
            and cached.methodik_dir_mtime_ns == methodik_mtime
        ):
            return cached.inhalte, cached.methodik

        inhalte, inhalte_current_mtime = self._load_stems_incremental(inhalte_dir)
        methodik, methodik_current_mtime = self._load_stems_incremental(methodik_dir)

        entry = _SubjectSourceCacheEntry(
            inhalte=inhalte,
            methodik=methodik,
            inhalte_dir_key=inhalte_dir_key,
            methodik_dir_key=methodik_dir_key,
            inhalte_dir_mtime_ns=inhalte_current_mtime,
            methodik_dir_mtime_ns=methodik_current_mtime,
        )
        self._cache[key] = entry
        return inhalte, methodik

    def invalidate_cache(self, unterricht_dir: Path | None = None, subject_folder: str | None = None) -> None:
        """Invalidiert den Quellen-Cache global oder gefiltert nach Pfad/Fach."""
        if unterricht_dir is None and subject_folder is None:
            self._cache.clear()
            return

        normalized_dir = str(real_path(unterricht_dir.expanduser())).lower() if unterricht_dir is not None else None
        normalized_subject = subject_folder.strip().lower() if subject_folder is not None else None

        to_remove: list[tuple[str, str]] = []
        for key_dir, key_subject in self._cache.keys():
            if normalized_dir is not None and key_dir != normalized_dir:
                continue
            if normalized_subject is not None and key_subject != normalized_subject:
                continue
            to_remove.append((key_dir, key_subject))

        for key in to_remove:
            self._cache.pop(key, None)
