from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from kursplaner.core.domain.lesson_yaml_policy import observation_focus_from_ub
from kursplaner.core.domain.unterrichtsbesuch_policy import with_ub_development_list, with_ub_observation_focus
from kursplaner.core.ports.file_queries import FileQueries
from kursplaner.core.ports.repositories import LessonRepository, UbRepository
from kursplaner.core.usecases.ub_files import existing_ub_path


class SyncUbDevelopmentFocusUseCase:
    """Schreibt Grid-Zellen einer Einheit mit UB in deren UB-Datei.

    Betrifft die Entwicklungslisten (``Baustellen``/``Ressourcen``) und den
    Beobachtungsschwerpunkt (Grid-Zeile ``Beobachtungsschwerpunkte``).
    """

    def __init__(self, lesson_repo: LessonRepository, ub_repo: UbRepository, *, file_queries: FileQueries):
        """Bindet Einheiten- und UB-Repository.

        Args:
            lesson_repo: Liest die Einheit (UB-Link).
            ub_repo: Liest und schreibt die UB-Datei.
            file_queries: Dateisystem-Abfragen (Port, Prinzip F Etappe B).
        """
        self.file_queries = file_queries
        self.lesson_repo = lesson_repo
        self.ub_repo = ub_repo

    def _lesson_data(self, lesson_path: Path) -> dict[str, object]:
        lesson = self.lesson_repo.load_lesson_yaml(lesson_path)
        return lesson.data if isinstance(lesson.data, dict) else {}

    def save_list(self, *, lesson_path: Path, field: str, entries: Sequence[str]) -> bool:
        """Ersetzt eine Entwicklungsliste im Frontmatter der verknüpften UB-Datei.

        Die andere Liste, die übrigen Schlüssel und der Body (Reflexion, eigener
        Text) bleiben unverändert.

        Args:
            lesson_path: Stunden-Datei mit ``Unterrichtsbesuch``-Link.
            field: ``UB_STEPS_FIELD`` oder ``UB_RESOURCES_FIELD``.
            entries: Neue Einträge (bereits über `parse_list_cell` zerlegt).

        Returns:
            ``False``, wenn die Einheit keine existierende UB-Datei hat.

        Raises:
            UbFolderMissingError: Die Einheit hat einen UB-Link, aber kein UB-Ordner ist eingestellt.
            ValueError: *field* ist keine Entwicklungsliste.
            ListFieldViolationError: Ein Eintrag verletzt die Listen-Invariante.
        """
        ub_path = existing_ub_path(self.ub_repo, self._lesson_data(lesson_path), self.file_queries)
        if ub_path is None:
            return False

        yaml_data, body = self.ub_repo.load_ub_markdown(ub_path)
        self.ub_repo.save_ub_markdown(ub_path, with_ub_development_list(yaml_data, field, entries), body)
        return True

    def observation_focus_from_ub(self, lesson_path: Path) -> bool:
        """Ob der Beobachtungsschwerpunkt dieser Einheit in ihrer UB-Datei liegt.

        Liest die Stunden-YAML frisch und wendet die Domain-Regel
        `lesson_yaml_policy.observation_focus_from_ub` an.

        Args:
            lesson_path: Stunden-Datei der Grid-Spalte.

        Returns:
            ``True`` bei einer Einheit mit ``Unterrichtsbesuch``-Link.
        """
        return observation_focus_from_ub(self._lesson_data(lesson_path))

    def save_observation_focus(self, *, lesson_path: Path, text: str) -> bool:
        """Ersetzt den Beobachtungsschwerpunkt im Frontmatter der verknüpften UB-Datei.

        Die übrigen Schlüssel (auch die Entwicklungslisten) und der Body bleiben
        unverändert.

        Args:
            lesson_path: Stunden-Datei mit ``Unterrichtsbesuch``-Link.
            text: Neuer Beobachtungsschwerpunkt (wird getrimmt).

        Returns:
            ``False``, wenn die Einheit keine existierende UB-Datei hat.

        Raises:
            UbFolderMissingError: Die Einheit hat einen UB-Link, aber kein UB-Ordner ist eingestellt.
        """
        ub_path = existing_ub_path(self.ub_repo, self._lesson_data(lesson_path), self.file_queries)
        if ub_path is None:
            return False

        yaml_data, body = self.ub_repo.load_ub_markdown(ub_path)
        self.ub_repo.save_ub_markdown(ub_path, with_ub_observation_focus(yaml_data, text), body)
        return True
