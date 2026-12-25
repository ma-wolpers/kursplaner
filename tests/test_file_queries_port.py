"""Kern-Port `FileQueries` und seine Implementierung `StorageFileQueries` (Prinzip F, Etappe B).

Nur ``tmp_path``. Geprüft wird der verbindliche Vertrag aus ``core/ports/file_queries.py``:
Ja/Nein-Fragen werfen nie, alles andere wirft nur Port-Fehler, ``find_files`` liefert nur
Dateien und ``[]`` ohne Ordner, ``mtime_ns`` ``None`` für fehlende Pfade.
"""

from __future__ import annotations

from pathlib import Path

from kursplaner.core.config.workspace_paths import WorkspacePaths
from kursplaner.core.ports.file_queries import FileQueries
from kursplaner.infrastructure.file_queries import STORAGE_FILE_QUERIES, StorageFileQueries


def _tree(root: Path) -> None:
    (root / "a" / "b").mkdir(parents=True)
    (root / "eins.md").write_text("1", encoding="utf-8")
    (root / "a" / "zwei.md").write_text("2", encoding="utf-8")
    (root / "a" / "b" / "drei.md").write_text("3", encoding="utf-8")
    (root / "notiz.txt").write_text("-", encoding="utf-8")
    (root / "ordner.md").mkdir()  # Ordner mit Dateiendung zählt nie als Datei


def test_the_implementation_satisfies_the_port():
    queries: FileQueries = StorageFileQueries()
    assert isinstance(STORAGE_FILE_QUERIES, StorageFileQueries)
    assert callable(queries.real_path)


def test_yes_no_questions_never_raise_and_follow_path_semantics(tmp_path):
    _tree(tmp_path)
    q = STORAGE_FILE_QUERIES

    assert q.exists(tmp_path / "eins.md") and q.is_file(tmp_path / "eins.md")
    assert q.is_dir(tmp_path / "a") and not q.is_file(tmp_path / "a")
    assert not q.exists(tmp_path / "fehlt") and not q.is_file(tmp_path / "fehlt") and not q.is_dir(tmp_path / "fehlt")


def test_find_files_lists_only_files_and_is_empty_without_folder(tmp_path):
    _tree(tmp_path)
    q = STORAGE_FILE_QUERIES

    assert [p.name for p in q.find_files(tmp_path, "*.md")] == ["eins.md"]
    assert sorted(p.name for p in q.find_files(tmp_path, "*.md", recursive=True)) == ["drei.md", "eins.md", "zwei.md"]
    assert q.find_files(tmp_path / "fehlt", "*.md") == []


def test_mtime_ns_is_none_for_missing_paths(tmp_path):
    _tree(tmp_path)
    q = STORAGE_FILE_QUERIES

    assert isinstance(q.mtime_ns(tmp_path / "eins.md"), int)
    assert q.mtime_ns(tmp_path / "fehlt.md") is None


def test_real_path_matches_path_resolve_also_for_missing_paths(tmp_path):
    q = STORAGE_FILE_QUERIES

    assert q.real_path(tmp_path / "x" / ".." / "y.md") == (tmp_path / "y.md").resolve()


def test_workspace_paths_resolve_through_the_port(tmp_path):
    """`WorkspacePaths.to_path` nutzt den mitgegebenen Port (ein Aufrufzähler beweist es)."""
    calls: list[Path] = []

    class CountingQueries(StorageFileQueries):
        def real_path(self, path: Path) -> Path:
            calls.append(path)
            return super().real_path(path)

    workspace = WorkspacePaths(tmp_path, CountingQueries())

    assert workspace.to_path("Kurse") == (tmp_path / "Kurse").resolve()
    assert calls == [tmp_path / "Kurse"]
    assert workspace == WorkspacePaths(tmp_path, STORAGE_FILE_QUERIES)  # Port zählt nicht zum Wert
