"""Tests für SyncLessonFoldersByDateUseCase und die Regel „Ordner folgt Datum“."""

from __future__ import annotations

from datetime import date
from pathlib import Path

from kursplaner.core.domain.plan_table import PlanTableData
from kursplaner.core.usecases.sync_lesson_folders_by_date_usecase import SyncLessonFoldersByDateUseCase
from kursplaner.infrastructure.repositories.lesson_file_repository import FileSystemLessonFileRepository
from kursplaner.infrastructure.repositories.lesson_repository import FileSystemLessonRepository
from tests.settings_test_support import FILE_QUERIES

_TODAY = date(2026, 3, 20)
_PAST = "10-03-26"  # 10 March 2026 → in der Vergangenheit
_FUTURE = "25-03-26"  # 25 March 2026 → in der Zukunft


def _make_table(plan_dir: Path, rows: list[list[str]]) -> PlanTableData:
    """Erstellt eine minimale PlanTableData mit 4-Spalten-Header."""
    plan_dir.mkdir(parents=True, exist_ok=True)
    plan_md = plan_dir / f"{plan_dir.name}.md"
    plan_md.write_text(
        '---\nLerngruppe: "[[li2]]"\nKursfach: "Informatik"\nStufe: 10\n---\n',
        encoding="utf-8",
    )
    return PlanTableData(
        markdown_path=plan_md,
        headers=["Datum", "Stunden", "Inhalt", "Thema/Ausfall"],
        rows=rows,
        start_line=0,
        end_line=0,
        source_lines=[],
        had_trailing_newline=True,
        metadata={"Lerngruppe": "[[li2]]"},
    )


def _make_lesson(einheiten: Path, stem: str, suffix: str = ".md") -> Path:
    """Legt eine minimale Stundendatei an (Ordner wird bei Bedarf erstellt)."""
    einheiten.mkdir(parents=True, exist_ok=True)
    p = einheiten / f"{stem}{suffix}"
    p.write_text("---\nStundentyp: Unterricht\n---\n", encoding="utf-8")
    return p


def _usecase() -> SyncLessonFoldersByDateUseCase:
    """Use Case mit den echten Dateisystem-Repositories (auf ``tmp_path``)."""
    return SyncLessonFoldersByDateUseCase(
        lesson_repo=FileSystemLessonRepository(),
        lesson_file_repo=FileSystemLessonFileRepository(),
        file_queries=FILE_QUERIES,
    )


class TestArchiveDirection:
    """Richtung Einheiten → Alteinheiten (vergangene Einheiten)."""

    def test_past_lesson_is_moved_to_alteinheiten(self, tmp_path):
        """Datei mit vergangenem Datum wird nach Alteinheiten/ verschoben."""
        plan_dir = tmp_path / "M li2 26-1"
        einheiten = plan_dir / "Einheiten"
        lesson = _make_lesson(einheiten, "ab12cd")
        table = _make_table(plan_dir, [[_PAST, "2", "[[ab12cd]]", ""]])

        moved = _usecase().execute(table, reference_date=_TODAY)

        assert moved == 1
        assert not lesson.exists()
        assert (plan_dir / "Alteinheiten" / "ab12cd.md").exists()

    def test_future_lesson_stays_in_einheiten(self, tmp_path):
        """Datei mit zukünftigem Datum bleibt in Einheiten/."""
        plan_dir = tmp_path / "M li2 26-1"
        einheiten = plan_dir / "Einheiten"
        lesson = _make_lesson(einheiten, "zz99aa")
        table = _make_table(plan_dir, [[_FUTURE, "2", "[[zz99aa]]", ""]])

        moved = _usecase().execute(table, reference_date=_TODAY)

        assert moved == 0
        assert lesson.exists()
        assert not (plan_dir / "Alteinheiten" / "zz99aa.md").exists()

    def test_today_lesson_stays_in_einheiten(self, tmp_path):
        """Datei mit heutigem Datum (= Referenzdatum) bleibt in Einheiten/."""
        plan_dir = tmp_path / "M li2 26-1"
        einheiten = plan_dir / "Einheiten"
        today_str = _TODAY.strftime("%d-%m-%y")
        lesson = _make_lesson(einheiten, "tt0day")
        table = _make_table(plan_dir, [[today_str, "2", "[[tt0day]]", ""]])

        moved = _usecase().execute(table, reference_date=_TODAY)

        assert moved == 0
        assert lesson.exists()

    def test_row_without_link_not_moved(self, tmp_path):
        """Zeilen ohne Wiki-Link erzeugen keine Verschiebung."""
        plan_dir = tmp_path / "M li2 26-1"
        table = _make_table(plan_dir, [[_PAST, "0", "", "X Ferien"]])

        moved = _usecase().execute(table, reference_date=_TODAY)

        assert moved == 0

    def test_already_in_alteinheiten_not_moved_again(self, tmp_path):
        """Dateien die schon in Alteinheiten/ liegen werden nicht erneut verschoben."""
        plan_dir = tmp_path / "M li2 26-1"
        alteinheiten = plan_dir / "Alteinheiten"
        alteinheiten.mkdir(parents=True, exist_ok=True)
        (alteinheiten / "already.md").write_text("---\nStundentyp: Unterricht\n---\n", encoding="utf-8")
        (plan_dir / "Einheiten").mkdir(parents=True, exist_ok=True)
        table = _make_table(plan_dir, [[_PAST, "2", "[[already]]", ""]])

        moved = _usecase().execute(table, reference_date=_TODAY)

        assert moved == 0
        assert (alteinheiten / "already.md").exists()

    def test_alteinheiten_dir_created_automatically(self, tmp_path):
        """Alteinheiten/ wird angelegt, wenn es noch nicht existiert."""
        plan_dir = tmp_path / "M li2 26-1"
        einheiten = plan_dir / "Einheiten"
        _make_lesson(einheiten, "new001")
        table = _make_table(plan_dir, [[_PAST, "2", "[[new001]]", ""]])

        _usecase().execute(table, reference_date=_TODAY)

        assert (plan_dir / "Alteinheiten").is_dir()

    def test_multiple_past_lessons_all_moved(self, tmp_path):
        """Alle vergangenen Lektionen einer Tabelle werden in einem Durchlauf archiviert."""
        plan_dir = tmp_path / "M li2 26-1"
        einheiten = plan_dir / "Einheiten"
        _make_lesson(einheiten, "aa1111")
        _make_lesson(einheiten, "bb2222")
        table = _make_table(
            plan_dir,
            [
                [_PAST, "2", "[[aa1111]]", ""],
                [_PAST, "2", "[[bb2222]]", ""],
                [_FUTURE, "2", "[[cc3333]]", ""],
            ],
        )

        moved = _usecase().execute(table, reference_date=_TODAY)

        assert moved == 2
        assert (plan_dir / "Alteinheiten" / "aa1111.md").exists()
        assert (plan_dir / "Alteinheiten" / "bb2222.md").exists()


class TestRestoreDirection:
    """Richtung Alteinheiten → Einheiten: wieder in die Zukunft gerutschte Einheiten."""

    def test_archived_lesson_with_future_date_returns_to_einheiten(self, tmp_path):
        """Regression: archiviert, dann durch Ausfall in die Zukunft gerutscht → zurück nach Einheiten/."""
        plan_dir = tmp_path / "Inf gr9 26-2"
        archived = _make_lesson(plan_dir / "Alteinheiten", "ki0001")
        (plan_dir / "Einheiten").mkdir(parents=True, exist_ok=True)
        table = _make_table(plan_dir, [[_FUTURE, "2", "[[ki0001]]", ""]])

        moved = _usecase().execute(table, reference_date=_TODAY)

        assert moved == 1
        assert not archived.exists()
        assert (plan_dir / "Einheiten" / "ki0001.md").exists()

    def test_archive_then_shift_then_sync_round_trip(self, tmp_path):
        """Ablauf wie im Fehlerbild: Start archiviert, Datum rutscht, nächster Start holt zurück."""
        plan_dir = tmp_path / "Inf gr9 26-2"
        _make_lesson(plan_dir / "Einheiten", "ki0002")
        table = _make_table(plan_dir, [[_PAST, "2", "[[ki0002]]", ""]])
        assert _usecase().execute(table, reference_date=_TODAY) == 1
        assert (plan_dir / "Alteinheiten" / "ki0002.md").exists()

        table.rows[0][0] = _FUTURE  # Ausfall nachgetragen: Einheit rutscht auf einen künftigen Termin

        assert _usecase().execute(table, reference_date=_TODAY) == 1
        assert (plan_dir / "Einheiten" / "ki0002.md").exists()
        assert not (plan_dir / "Alteinheiten" / "ki0002.md").exists()

    def test_archived_lesson_dated_today_returns(self, tmp_path):
        """Eine Einheit von heute gehört nach Einheiten/, auch wenn sie archiviert war."""
        plan_dir = tmp_path / "Inf gr9 26-2"
        _make_lesson(plan_dir / "Alteinheiten", "td0001")
        table = _make_table(plan_dir, [[_TODAY.strftime("%d-%m-%y"), "2", "[[td0001]]", ""]])

        assert _usecase().execute(table, reference_date=_TODAY) == 1
        assert (plan_dir / "Einheiten" / "td0001.md").exists()

    def test_ebw_lesson_returns(self, tmp_path):
        """Blattwerk-Kurzentwürfe (``.ebw``) wandern genauso zurück und behalten ihre Endung."""
        plan_dir = tmp_path / "Inf gr9 26-2"
        _make_lesson(plan_dir / "Alteinheiten", "eb0001", suffix=".ebw")
        table = _make_table(plan_dir, [[_FUTURE, "2", "[[eb0001]]", ""]])

        assert _usecase().execute(table, reference_date=_TODAY) == 1
        assert (plan_dir / "Einheiten" / "eb0001.ebw").exists()

    def test_occupied_target_is_not_overwritten(self, tmp_path):
        """Liegt am Ziel schon eine Datei gleichen Namens, wird nichts verschoben oder überschrieben."""
        plan_dir = tmp_path / "Inf gr9 26-2"
        archived = _make_lesson(plan_dir / "Alteinheiten", "dup001")
        _make_lesson(plan_dir / "Einheiten", "dup001")
        table = _make_table(plan_dir, [[_PAST, "2", "[[dup001]]", ""]])

        # Link löst auf Einheiten/dup001.md auf (Vorrang); Archivziel ist belegt.
        assert _usecase().execute(table, reference_date=_TODAY) == 0
        assert archived.exists()
        assert (plan_dir / "Einheiten" / "dup001.md").exists()


class TestLatestDateDecides:
    """Mehrere Zeilen auf dieselbe Datei: das späteste Datum entscheidet, unabhängig von der Reihenfolge."""

    def test_past_then_future_row_keeps_lesson_in_einheiten(self, tmp_path):
        plan_dir = tmp_path / "Inf gr9 26-2"
        lesson = _make_lesson(plan_dir / "Einheiten", "mu0001")
        table = _make_table(
            plan_dir,
            [[_PAST, "2", "[[mu0001]]", ""], [_FUTURE, "2", "[[mu0001]]", ""]],
        )

        assert _usecase().execute(table, reference_date=_TODAY) == 0
        assert lesson.exists()

    def test_future_then_past_row_restores_archived_lesson(self, tmp_path):
        plan_dir = tmp_path / "Inf gr9 26-2"
        _make_lesson(plan_dir / "Alteinheiten", "mu0002")
        table = _make_table(
            plan_dir,
            [[_FUTURE, "2", "[[mu0002]]", ""], [_PAST, "2", "[[mu0002]]", ""]],
        )

        assert _usecase().execute(table, reference_date=_TODAY) == 1
        assert (plan_dir / "Einheiten" / "mu0002.md").exists()


class TestFolderPrefixedLinksAreSkipped:
    """GRENZE: Links mit Ordnerpräfix würden durch Verschieben brechen und bleiben liegen."""

    def test_prefixed_link_is_not_moved(self, tmp_path):
        plan_dir = tmp_path / "Inf gr9 26-2"
        lesson = _make_lesson(plan_dir / "Einheiten", "px0001")
        table = _make_table(plan_dir, [[_PAST, "2", "[[Einheiten/px0001]]", ""]])

        assert _usecase().execute(table, reference_date=_TODAY) == 0
        assert lesson.exists()


class TestLessonDirNameForDate:
    """Domänenregel `lesson_dir_name_for_date` (einzige Quelle für „Ordner folgt Datum“)."""

    def test_yesterday_today_tomorrow(self):
        from datetime import timedelta

        from kursplaner.core.domain.lesson_directory import (
            LESSON_DIR_ARCHIVE,
            LESSON_DIR_PRIMARY,
            lesson_dir_name_for_date,
        )

        assert lesson_dir_name_for_date(_TODAY - timedelta(days=1), _TODAY) == LESSON_DIR_ARCHIVE
        assert lesson_dir_name_for_date(_TODAY, _TODAY) == LESSON_DIR_PRIMARY
        assert lesson_dir_name_for_date(_TODAY + timedelta(days=1), _TODAY) == LESSON_DIR_PRIMARY
