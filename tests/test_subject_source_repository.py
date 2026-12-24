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
