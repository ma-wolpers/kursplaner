"""Port-Fehlervertrag der Datei-Schicht (Plan Schritt 4.2, Kursplaner Teil 1b).

Der Kern fängt nur `StorageError` und seine Unterklassen, nie ``OSError``. Die
eine Übersetzung steckt in `kursplaner.infrastructure.storage`; diese Tests
halten sie und die daraus folgenden Repository-Verträge fest (nur ``tmp_path``).
"""

from __future__ import annotations

import pytest
from bw_gui.files import FileServiceError

from kursplaner.core.ports.storage_errors import StorageError, StorageExistsError, StorageMissingError
from kursplaner.infrastructure import storage
from kursplaner.infrastructure.repositories.command_repository import FileSystemCommandRepository
from kursplaner.infrastructure.repositories.file_signature import file_signature
from kursplaner.infrastructure.repositories.lesson_file_repository import FileSystemLessonFileRepository
from kursplaner.infrastructure.repositories.lesson_setup_repository import FileSystemLessonSetupRepository


def test_port_errors_are_no_os_errors():
    assert not issubclass(StorageError, OSError)
    assert issubclass(StorageMissingError, StorageError)
    assert issubclass(StorageExistsError, StorageError)


def test_missing_file_becomes_storage_missing_error_with_cause(tmp_path):
    with pytest.raises(StorageMissingError) as info:
        storage.read_text(tmp_path / "fehlt.md")
    assert isinstance(info.value.__cause__, FileServiceError)


def test_undecodable_text_becomes_storage_error_not_unicode_error(tmp_path):
    target = tmp_path / "kaputt.md"
    target.write_bytes(b"\xff\xfe\xfa")
    with pytest.raises(StorageError) as info:
        storage.read_text(target)
    assert not isinstance(info.value, ValueError)


def test_refuse_on_existing_becomes_storage_exists_error(tmp_path):
    target = tmp_path / "da.md"
    target.write_text("alt", encoding="utf-8")
    with pytest.raises(StorageExistsError):
        storage.atomic_write_text(target, "neu", on_existing=storage.OnExisting.REFUSE)
    assert target.read_text(encoding="utf-8") == "alt"


def test_programming_errors_pass_through_untranslated():
    with pytest.raises(TypeError):
        storage.read_text(None)  # type: ignore[arg-type]


def test_move_file_never_overwrites_an_existing_target(tmp_path):
    source = tmp_path / "Einheiten" / "a.md"
    target = tmp_path / "Archiv" / "a.md"
    source.parent.mkdir()
    target.parent.mkdir()
    source.write_text("quelle", encoding="utf-8")
    target.write_text("ziel", encoding="utf-8")

    with pytest.raises(StorageExistsError):
        FileSystemLessonFileRepository().move_file(source, target)

    assert source.read_text(encoding="utf-8") == "quelle"
    assert target.read_text(encoding="utf-8") == "ziel"


def test_move_file_creates_target_folder_and_moves(tmp_path):
    source = tmp_path / "a.md"
    source.write_text("x", encoding="utf-8")
    target = tmp_path / "neu" / "a.md"

    assert FileSystemLessonFileRepository().move_file(source, target) == target
    assert not source.exists()
    assert target.read_text(encoding="utf-8") == "x"


def test_rename_file_refuses_existing_target(tmp_path):
    source = tmp_path / "a.md"
    target = tmp_path / "b.md"
    source.write_text("a", encoding="utf-8")
    target.write_text("b", encoding="utf-8")

    with pytest.raises(StorageExistsError):
        FileSystemLessonFileRepository().rename_file(source, target)
    assert target.read_text(encoding="utf-8") == "b"


def test_move_directory_refuses_merging_two_folders(tmp_path):
    source = tmp_path / "Kurs"
    target = tmp_path / "Archiv" / "Kurs"
    source.mkdir()
    target.mkdir(parents=True)

    with pytest.raises(StorageExistsError):
        FileSystemLessonFileRepository().move_directory(source, target)
    assert source.is_dir()


def test_lesson_setup_reports_missing_and_existing_with_port_errors(tmp_path):
    repo = FileSystemLessonSetupRepository()
    with pytest.raises(StorageMissingError):
        repo.validate_required_paths(tmp_path / "fehlt", tmp_path / "auch")

    (tmp_path / "Kurs").mkdir()
    with pytest.raises(StorageExistsError):
        repo.create_lesson_folder(tmp_path, "Kurs")

    lesson_dir = repo.create_lesson_folder(tmp_path, "Neu")
    plan = repo.create_plan_markdown(lesson_dir, "Neu")
    assert plan.read_bytes() == b""
    with pytest.raises(StorageExistsError):
        repo.create_plan_markdown(lesson_dir, "Neu")


def test_command_repository_restores_lf_bytes_and_leaves_no_temp(tmp_path):
    target = tmp_path / "plan.md"
    repo = FileSystemCommandRepository()

    repo.write_file_content(target, "a\nb\n")

    assert target.read_bytes() == b"a\nb\n"
    assert [p.name for p in tmp_path.iterdir()] == ["plan.md"]
    assert repo.read_file_content(target) == "a\nb\n"
    repo.write_file_content(target, None)
    assert not target.exists()


def test_file_signature_reports_missing_file_as_port_error(tmp_path):
    with pytest.raises(StorageMissingError):
        file_signature(tmp_path / "weg.md")
    present = tmp_path / "da.md"
    present.write_bytes(b"12345")
    assert file_signature(present)[1] == 5
