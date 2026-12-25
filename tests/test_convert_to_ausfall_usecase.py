"""Ausfall markieren: Einheit behalten (unverändert), löschen (mit Link) oder verschieben (mit Warnung bei LZK/UB)."""

from __future__ import annotations

from pathlib import Path

import pytest

from kursplaner.core.domain.plan_table import PlanTableData
from kursplaner.core.domain.unit_status import UNIT_WARNING_KEY
from kursplaner.core.usecases.convert_to_ausfall_usecase import (
    DATELESS_TARGET_TEXT,
    AusfallUnit,
    ConvertToAusfallUseCase,
    shifted_warning_text,
)
from kursplaner.core.usecases.lesson_edit_usecase import LessonEditUseCase
from kursplaner.core.usecases.plan_commands_usecase import PlanCommandsUseCase
from kursplaner.core.usecases.ub_markdown_sections import new_ub_body
from kursplaner.core.usecases.unit_warnings_usecase import UnitWarningsUseCase
from kursplaner.infrastructure.repositories.lesson_file_repository import FileSystemLessonFileRepository
from kursplaner.infrastructure.repositories.lesson_repository import FileSystemLessonRepository
from tests.settings_test_support import FILE_QUERIES, ub_repo_in

HEADERS = ["Datum", "Inhalt", "Thema/Ausfall"]
_UNIT = '---\nStundentyp: Unterricht\nDauer: 2\nOberthema: "Brüche"\nStundenziel: "Ziel"\n---\n\nBody\n'
_LZK = "---\nStundentyp: LZK\nDauer: 2\n---\n"
_UB = '---\nStundentyp: Unterricht\nDauer: 2\nUnterrichtsbesuch: "[[ub 26-11-03]]"\n---\n'


class _PlanRepo:
    def save_plan_table(self, _table: PlanTableData) -> None:
        pass


class _Course:
    """Synthetischer Kurs mit Einheiten im Vault-Layout (für die UB-Wurzel)."""

    def __init__(self, tmp_path: Path, rows: list[tuple[str, str, str, str | None]]) -> None:
        self.workspace = tmp_path / "arbeitsbereich"
        plan_dir = self.workspace / "Unterricht" / "Kurs"
        self.units = plan_dir / "Einheiten"
        self.units.mkdir(parents=True)
        body = []
        for datum, inhalt, thema, text in rows:
            if text is not None:
                (self.units / f"{inhalt.strip('[]')}.md").write_text(text, encoding="utf-8")
            body.append([datum, inhalt, thema])
        self.table = PlanTableData(plan_dir / "Kurs.md", list(HEADERS), body, 0, 0, [], True, {})
        self.lesson_repo = FileSystemLessonRepository()
        self.ub_repo = ub_repo_in(self.workspace / "UBs")
        self.usecase = ConvertToAusfallUseCase(
            plan_commands=PlanCommandsUseCase(self.lesson_repo, file_queries=FILE_QUERIES),
            lesson_repo=self.lesson_repo,
            plan_repo=_PlanRepo(),
            lesson_file_repo=FileSystemLessonFileRepository(),
            ub_repo=self.ub_repo,
            unit_warnings=UnitWarningsUseCase(self.lesson_repo, LessonEditUseCase(self.lesson_repo)),
            file_queries=FILE_QUERIES,
        )

    def unit(self, stem: str) -> Path:
        return self.units / f"{stem}.md"

    def pairs(self) -> list[tuple[str, str]]:
        return [(row[1], row[2]) for row in self.table.rows]

    def warnings(self, stem: str) -> tuple[str, ...]:
        data = self.lesson_repo.load_lesson_yaml(self.unit(stem)).data
        return tuple(data.get(UNIT_WARNING_KEY, ()))


def test_keep_leaves_the_unit_file_untouched(tmp_path):
    course = _Course(tmp_path, [("03-11-26", "[[aa11aa]]", "[[g Brüche]]", _UNIT)])

    result = course.usecase.execute(course.table, 0, "Wandertag", unit=AusfallUnit.KEEP)

    assert course.unit("aa11aa").read_text(encoding="utf-8") == _UNIT
    assert course.pairs() == [("[[aa11aa]]", "X Wandertag")]
    assert result.shadow_link == course.unit("aa11aa")
    assert course.usecase.paths_before(course.table, 0, AusfallUnit.KEEP) == []


def test_delete_removes_link_and_file(tmp_path):
    course = _Course(tmp_path, [("03-11-26", "[[aa11aa]]", "[[g Brüche]]", _UNIT)])
    assert course.usecase.paths_before(course.table, 0, AusfallUnit.DELETE) == [course.unit("aa11aa")]

    course.usecase.execute(course.table, 0, "Krank", unit=AusfallUnit.DELETE)

    assert not course.unit("aa11aa").exists()
    assert course.pairs() == [("", "X Krank")]


def test_shift_moves_unit_and_followers_without_warning_for_normal_units(tmp_path):
    course = _Course(
        tmp_path,
        [
            ("03-11-26", "[[aa11aa]]", "[[g A]]", _UNIT),
            ("05-11-26", "[[bb22bb]]", "[[g B]]", _UNIT),
            ("10-11-26", "", "", None),
        ],
    )
    assert course.usecase.shift_count(course.table, 0) == 2

    result = course.usecase.execute(course.table, 0, "Wandertag", unit=AusfallUnit.SHIFT)

    assert course.pairs() == [("", "X Wandertag"), ("[[aa11aa]]", "[[g A]]"), ("[[bb22bb]]", "[[g B]]")]
    assert result.moved_to_row == 1 and result.written == ()
    assert course.warnings("aa11aa") == ()


def test_shift_takes_a_pinned_lzk_along_with_warning_but_later_lzk_stays(tmp_path):
    course = _Course(
        tmp_path,
        [
            ("03-11-26", "[[lz1111]]", "LZK [[g A]]", _LZK),
            ("05-11-26", "[[lz2222]]", "LZK [[g A]]", _LZK),
            ("10-11-26", "[[aa11aa]]", "[[g A]]", _UNIT),
        ],
    )
    assert course.usecase.unit_is_pinned(course.table, 0)

    course.usecase.execute(course.table, 0, "Krank", unit=AusfallUnit.SHIFT)

    assert course.pairs()[:3] == [("", "X Krank"), ("[[lz2222]]", "LZK [[g A]]"), ("[[lz1111]]", "LZK [[g A]]")]
    assert course.pairs()[3] == ("[[aa11aa]]", "[[g A]]")
    assert course.table.rows[3][0] == ""
    assert course.warnings("lz1111") == (shifted_warning_text("03-11-26", "10-11-26"),)
    assert course.warnings("lz2222") == ()


def test_shift_of_a_ub_unit_redates_the_ub_file(tmp_path):
    course = _Course(tmp_path, [("03-11-26", "[[ub1111]]", "[[g A]]", _UB), ("05-11-26", "", "", None)])
    ub_path = course.ub_repo.unique_ub_markdown_path("ub 26-11-03")
    course.ub_repo.save_ub_markdown(
        ub_path,
        {"Bereich": ["Mathematik"], "Langentwurf": False, "Beobachtungsschwerpunkt": "", "Einheit": "[[ub1111]]"},
        new_ub_body(""),
    )
    before = course.usecase.paths_before(course.table, 0, AusfallUnit.SHIFT)

    result = course.usecase.execute(course.table, 0, "Konferenz", unit=AusfallUnit.SHIFT)

    new_ub = ub_path.with_name("ub 26-11-05.md")
    assert before[:2] == [course.unit("ub1111"), ub_path]
    assert result.written == (new_ub,) and new_ub.is_file() and not ub_path.exists()
    assert course.warnings("ub1111") == (shifted_warning_text("03-11-26", "05-11-26"),)


def test_shift_at_plan_end_names_the_dateless_row_in_the_warning(tmp_path):
    course = _Course(tmp_path, [("03-11-26", "[[lz1111]]", "LZK [[g A]]", _LZK)])

    course.usecase.execute(course.table, 0, "Krank", unit=AusfallUnit.SHIFT)

    assert course.pairs() == [("", "X Krank"), ("[[lz1111]]", "LZK [[g A]]")]
    assert DATELESS_TARGET_TEXT in course.warnings("lz1111")[0]


def test_shift_from_an_existing_cancel_is_refused(tmp_path):
    course = _Course(tmp_path, [("03-11-26", "[[aa11aa]]", "X Krank", _UNIT)])

    with pytest.raises(RuntimeError):
        course.usecase.execute(course.table, 0, "Krank", unit=AusfallUnit.SHIFT)
