"""UB-Dateien: Schreibwege ändern nur ihre Felder, eigener Text und Reflexion bleiben (synthetisch)."""

from __future__ import annotations

from pathlib import Path

import pytest

from kursplaner.core.domain.list_cell_text import ListFieldViolationError
from kursplaner.core.domain.unterrichtsbesuch_policy import (
    UB_RESOURCES_FIELD,
    UB_STEPS_FIELD,
    UB_YAML_KEY_BEOBACHTUNG,
    ub_development_lists,
    ub_link_stem,
    ub_observation_focus,
    with_ub_development_list,
    with_ub_observation_focus,
)
from kursplaner.core.usecases.sync_ub_development_focus_usecase import SyncUbDevelopmentFocusUseCase
from kursplaner.core.usecases.ub_files import existing_ub_path, load_ub_grid_values
from kursplaner.core.usecases.ub_markdown_sections import new_ub_body, parse_reflection
from kursplaner.infrastructure.repositories.lesson_repository import FileSystemLessonRepository
from tests.settings_test_support import FILE_QUERIES, ub_repo_in

YAML = {"Bereich": ["Pädagogik"], "Langentwurf": False, "Beobachtungsschwerpunkt": "", "Einheit": "[[u]]"}
CUSTOM = "\n## Eigene Notizen\n\nNicht verlieren!\n"


def test_development_lists_live_in_frontmatter_and_follow_list_invariant():
    ub_yaml = with_ub_development_list(YAML, UB_STEPS_FIELD, ["Neu 1", "Neu 2"])

    assert ub_development_lists(ub_yaml) == (["Neu 1", "Neu 2"], [])
    assert ub_development_lists(YAML) == ([], [])
    with pytest.raises(ListFieldViolationError):
        with_ub_development_list(YAML, UB_RESOURCES_FIELD, ["---"])
    with pytest.raises(ListFieldViolationError):
        ub_development_lists({UB_STEPS_FIELD: "Einzeltext"})
    with pytest.raises(ValueError):
        with_ub_development_list(YAML, "Bereich", ["x"])


def test_ub_link_stem_and_path_come_from_one_place(tmp_path: Path):
    repo = ub_repo_in(tmp_path / "UBs")
    assert ub_link_stem({"Unterrichtsbesuch": "[[ub 26-11-02]]"}) == "ub 26-11-02"
    assert ub_link_stem({}) == ""
    path = repo.ub_markdown_path("ub 26-11-02")
    assert path.name == "ub 26-11-02.md"
    assert existing_ub_path(repo, {"Unterrichtsbesuch": "[[ub 26-11-02]]"}, FILE_QUERIES) is None
    ub_yaml = with_ub_development_list(with_ub_development_list(YAML, UB_STEPS_FIELD, ["S"]), UB_RESOURCES_FIELD, ["Q"])
    repo.save_ub_markdown(path, ub_yaml, new_ub_body("R"))
    assert existing_ub_path(repo, {"Unterrichtsbesuch": "[[ub 26-11-02]]"}, FILE_QUERIES) == path
    ub_yaml = with_ub_observation_focus(ub_yaml, "  Classroom-Management ")
    repo.save_ub_markdown(path, ub_yaml, new_ub_body("R"))
    assert load_ub_grid_values(repo, {"Unterrichtsbesuch": "[[ub 26-11-02]]"}, FILE_QUERIES) == {
        UB_STEPS_FIELD: ["S"],
        UB_RESOURCES_FIELD: ["Q"],
        UB_YAML_KEY_BEOBACHTUNG: "Classroom-Management",
    }
    assert load_ub_grid_values(repo, {}, FILE_QUERIES) == {
        UB_STEPS_FIELD: [],
        UB_RESOURCES_FIELD: [],
        UB_YAML_KEY_BEOBACHTUNG: "",
    }


def test_grid_sync_replaces_only_one_list(tmp_path: Path):
    ub_repo = ub_repo_in(tmp_path / "UBs")
    ub_path = ub_repo.ub_markdown_path("ub 26-11-02")
    ub_yaml = with_ub_development_list(YAML, UB_RESOURCES_FIELD, ["Bleibt"])
    ub_repo.save_ub_markdown(ub_path, ub_yaml, new_ub_body("Meine Reflexion") + CUSTOM)
    lessons = tmp_path / "Kurs" / "Einheiten"
    lessons.mkdir(parents=True)
    lesson = lessons / "u.md"
    lesson.write_text(
        '---\nStundentyp: Unterricht\nDauer: 2\nStundenthema: X\nUnterrichtsbesuch: "[[ub 26-11-02]]"\n---\n',
        encoding="utf-8",
    )
    sync = SyncUbDevelopmentFocusUseCase(FileSystemLessonRepository(), ub_repo, file_queries=FILE_QUERIES)

    assert sync.save_list(lesson_path=lesson, field=UB_STEPS_FIELD, entries=["Neu"])

    saved_yaml, body = ub_repo.load_ub_markdown(ub_path)
    assert parse_reflection(body) == "Meine Reflexion" and "Nicht verlieren!" in body
    assert ub_development_lists(saved_yaml) == (["Neu"], ["Bleibt"])
    assert saved_yaml["Einheit"] == "[[u]]"


def test_grid_sync_replaces_only_observation_focus(tmp_path: Path):
    """Die Zeile „Beobachtungsschwerpunkte“ schreibt bei einer Einheit mit UB nur diesen Schlüssel der UB-Datei."""
    ub_repo = ub_repo_in(tmp_path / "UBs")
    ub_path = ub_repo.ub_markdown_path("ub 26-11-02")
    ub_yaml = with_ub_development_list(YAML, UB_RESOURCES_FIELD, ["Bleibt"])
    ub_repo.save_ub_markdown(ub_path, ub_yaml, new_ub_body("Meine Reflexion") + CUSTOM)
    lessons = tmp_path / "Kurs" / "Einheiten"
    lessons.mkdir(parents=True)
    with_ub = lessons / "u.md"
    with_ub.write_text(
        '---\nStundentyp: Unterricht\nDauer: 2\nStundenthema: X\nUnterrichtsbesuch: "[[ub 26-11-02]]"\n---\n',
        encoding="utf-8",
    )
    without_ub = lessons / "h.md"
    without_ub.write_text("---\nStundentyp: Hospitation\nDauer: 2\nStundenthema: Y\n---\n", encoding="utf-8")
    sync = SyncUbDevelopmentFocusUseCase(FileSystemLessonRepository(), ub_repo, file_queries=FILE_QUERIES)

    assert sync.observation_focus_from_ub(with_ub) is True
    assert sync.observation_focus_from_ub(without_ub) is False
    assert sync.save_observation_focus(lesson_path=with_ub, text=" Sprache ")
    assert not sync.save_observation_focus(lesson_path=without_ub, text="x")

    saved_yaml, body = ub_repo.load_ub_markdown(ub_path)
    assert ub_observation_focus(saved_yaml) == "Sprache"
    assert parse_reflection(body) == "Meine Reflexion" and "Nicht verlieren!" in body
    assert ub_development_lists(saved_yaml) == ([], ["Bleibt"])
    assert saved_yaml["Einheit"] == "[[u]]"


def test_grid_values_stay_empty_without_ub_folder():
    """Ohne eingestellten UB-Ordner lädt die Einheit trotzdem; die UB-Zellen bleiben leer."""
    assert load_ub_grid_values(ub_repo_in(None), {"Unterrichtsbesuch": "[[ub 26-11-02]]"}, FILE_QUERIES) == {
        UB_STEPS_FIELD: [],
        UB_RESOURCES_FIELD: [],
        UB_YAML_KEY_BEOBACHTUNG: "",
    }
