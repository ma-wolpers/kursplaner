import pytest

from kursplaner.core.ports.storage_errors import StorageError
from kursplaner.infrastructure.repositories import subject_source_repository as module
from kursplaner.infrastructure.repositories.subject_source_repository import (
    FileSystemSubjectSourceRepository,
)
from tests.settings_test_support import memory_path_values


def test_write_manifest_propagates_write_errors(tmp_path, monkeypatch):
    def _raise(*args, **kwargs):
        raise StorageError("disk full")

    monkeypatch.setattr(module, "atomic_write_json", _raise)

    repo = FileSystemSubjectSourceRepository(memory_path_values())

    with pytest.raises(StorageError):
        repo._write_manifest(tmp_path, files={}, dirs={})


def test_unset_roots_never_scan_or_write_the_working_directory(tmp_path, monkeypatch):
    """Ohne eingestellte Quellenordner bleibt der aktuelle Ordner unberührt.

    Früher stand ``Path()`` für „nicht eingestellt“; das ist der aktuelle Ordner, der
    dann gescannt und mit einem Manifest beschrieben wurde.
    """
    (tmp_path / "Fach").mkdir()
    (tmp_path / "Fach" / "Thema.md").write_text("x", encoding="utf-8")
    monkeypatch.chdir(tmp_path / "Fach")
    repo = FileSystemSubjectSourceRepository(memory_path_values())

    assert repo.resolve_subject_sources(tmp_path, "Fach") == ([], [])
    assert repo.rebuild_index(tmp_path) == 0
    assert not (tmp_path / "Fach" / FileSystemSubjectSourceRepository._MANIFEST_NAME).exists()


def test_scan_finds_nested_markdown_and_records_sub_folders(tmp_path):
    """Rekursiver Scan über ``find_files``/``list_entries`` wie früher mit ``rglob``."""
    root = tmp_path / "Mathe"
    (root / "A" / "B").mkdir(parents=True)
    (root / "eins.md").write_text("1", encoding="utf-8")
    (root / "A" / "B" / "zwei.md").write_text("2", encoding="utf-8")
    (root / "A" / "notiz.txt").write_text("-", encoding="utf-8")
    repo = FileSystemSubjectSourceRepository(memory_path_values())

    assert sorted(repo._scan_markdown_files(root)) == ["A/B/zwei.md", "eins.md"]
    assert sorted(repo._collect_dir_mtimes(root)) == [".", "A", "A/B"]
