"""UB-Datei einer Einheit an deren (neuen) Termin anpassen – einzige Stelle dieser Regel.

UB-Dateien heißen nach ihrem Datum (``ub yy-mm-dd``, `build_ub_stem`) und
verweisen gegenseitig mit der Einheit (``Einheit`` in der UB-Datei,
``Unterrichtsbesuch`` in der Einheit). Ändert sich der Termin der Einheit
(Spaltentausch, Ausfall-Verschiebung) oder ihr Dateiname (Umbenennen), wird die
UB-Datei umbenannt, beide Verweise werden angeglichen und die UB-Übersicht neu
gebaut. Früher stand das nur in `RenameLinkedFileForRowUseCase`; der Spaltentausch
behauptete im Dialog, UB-Referenzen anzupassen, tat es aber nicht.

Für Undo liefert `ub_files_of_unit` den Vorher-Stand (alte UB-Datei, Übersicht,
Einheit) und `redate_ub_of_unit` den neuen UB-Pfad.
"""

from __future__ import annotations

from pathlib import Path

from kursplaner.core.domain.plan_table import parse_plan_row_date
from kursplaner.core.domain.unterrichtsbesuch_policy import (
    UB_LESSON_KEY,
    UB_YAML_KEY_EINHEIT,
    build_ub_stem,
    ub_link_stem,
)
from kursplaner.core.domain.wiki_links import build_wiki_link
from kursplaner.core.ports.file_queries import FileQueries
from kursplaner.core.ports.repositories import LessonRepository, UbRepository
from kursplaner.core.usecases.ub_overview_builder import build_ub_overview_markdown


def _existing_ub_path(
    lesson_repo: LessonRepository, ub_repo: UbRepository, lesson_path: Path, queries: FileQueries
) -> Path | None:
    """Pfad der existierenden UB-Datei einer ladbaren Einheit mit UB-Link, sonst ``None``.

    Raises:
        UbFolderMissingError: Die Einheit hat einen UB-Link, aber kein UB-Ordner ist eingestellt.
    """
    lesson = lesson_repo.load_lesson_outcome(lesson_path).lesson
    ub_stem = ub_link_stem(lesson.data) if lesson is not None else ""
    if not ub_stem:
        return None
    ub_path = ub_repo.ub_markdown_path(ub_stem)
    return ub_path if queries.is_file(ub_path) else None


def ub_files_of_unit(
    lesson_repo: LessonRepository, ub_repo: UbRepository, lesson_path: Path, queries: FileQueries
) -> tuple[Path, ...]:
    """Dateien, die `redate_ub_of_unit` ändern kann (Vorher-Stand für Undo); leer ohne UB.

    Args:
        lesson_repo: Lesson-Repository.
        ub_repo: UB-Repository.
        lesson_path: Einheitsdatei.
        queries: Dateisystem-Abfragen (Port, Prinzip F Etappe B).

    Returns:
        UB-Datei, UB-Übersicht und Einheit oder ``()``.

    Raises:
        UbFolderMissingError: Die Einheit hat einen UB-Link, aber kein UB-Ordner ist eingestellt
            (der Undo-Vorher-Stand wird vor dem Schreiben erfragt, also bricht die Aktion sauber ab).
    """
    ub_path = _existing_ub_path(lesson_repo, ub_repo, lesson_path, queries)
    if ub_path is None:
        return ()
    return (ub_path, ub_repo.ub_overview_path(), lesson_path)


def redate_ub_of_unit(
    *,
    lesson_repo: LessonRepository,
    ub_repo: UbRepository,
    lesson_path: Path,
    date_text: str,
    queries: FileQueries,
) -> Path | None:
    """Benennt die UB-Datei der Einheit nach *date_text* und gleicht beide Verweise an.

    Ohne gültiges Datum (datumslose Zeile) bleibt der Dateiname; die Verweise
    werden trotzdem angeglichen (die Einheit kann umbenannt worden sein). Ist der
    Zielname belegt, vergibt `UbRepository.unique_ub_markdown_path` einen freien.

    Args:
        lesson_repo: Lesson-Repository.
        ub_repo: UB-Repository.
        lesson_path: Einheitsdatei (aktueller Name).
        date_text: Datum der Planzeile, in der die Einheit jetzt steht.
        queries: Dateisystem-Abfragen (Port, Prinzip F Etappe B).

    Returns:
        Der (neue) Pfad der UB-Datei, oder ``None`` ohne UB.
    """
    ub_path = _existing_ub_path(lesson_repo, ub_repo, lesson_path, queries)
    if ub_path is None:
        return None
    lesson = lesson_repo.load_lesson_yaml(lesson_path)
    ub_yaml, ub_body = ub_repo.load_ub_markdown(ub_path)

    final_ub_path = ub_path
    if parse_plan_row_date(date_text) is not None:
        desired_stem = build_ub_stem(date_text)
        desired = ub_path.parent / f"{desired_stem}.md"
        current = queries.real_path(ub_path)
        if queries.exists(desired) and queries.real_path(desired) != current:
            desired = ub_repo.unique_ub_markdown_path(desired_stem)
        if queries.real_path(desired) != current:
            final_ub_path = ub_repo.rename_ub_markdown(ub_path, desired)

    ub_yaml[UB_YAML_KEY_EINHEIT] = build_wiki_link(lesson_path.stem)
    ub_repo.save_ub_markdown(final_ub_path, ub_yaml, ub_body)  # nur der Einheit-Link ändert sich
    lesson.data[UB_LESSON_KEY] = build_wiki_link(final_ub_path.stem)
    lesson_repo.save_lesson_yaml(lesson)
    ub_repo.save_ub_overview(build_ub_overview_markdown(ub_repo))
    return final_ub_path
