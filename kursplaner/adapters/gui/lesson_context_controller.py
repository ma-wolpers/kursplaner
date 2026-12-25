from __future__ import annotations

import pathlib
import re
from datetime import datetime

from bw_gui.files import query as file_query

from kursplaner.core.config.path_store import infer_obsidian_vault_root
from kursplaner.core.domain.content_markers import normalize_marker_text
from kursplaner.core.domain.day_column import DayColumn
from kursplaner.core.domain.expected_horizon_files import existing_horizon_file, resolve_horizon_link
from kursplaner.core.domain.lesson_naming import build_lesson_stem, parse_mmdd
from kursplaner.core.domain.lesson_yaml_policy import (
    OBSERVATION_FOCUS_KEY,
    infer_stundentyp,
    observation_focus_from_ub,
)
from kursplaner.core.domain.list_cell_text import format_list_cell
from kursplaner.core.domain.plan_table import sanitize_hour_title
from kursplaner.core.domain.unterrichtsbesuch_policy import ub_observation_focus
from kursplaner.core.domain.wiki_links import strip_wiki_link
from kursplaner.core.usecases.row_display_mode_usecase import RAW_TEXT_FIELD, RowDisplayModeUseCase


class MainWindowLessonContextController:
    """Kapselt fachnahe Kontext- und Namenshilfen der Hauptansicht.

    Nutzt ausschließlich Use Cases/Flows aus `app.gui_dependencies` (keine direkten Repos).
    """

    def __init__(self, app):
        """Initialisiert den Controller mit den benötigten Read-/Rename-Use-Cases."""
        self.app = app
        deps = getattr(app, "gui_dependencies", None)
        if deps is None:
            raise RuntimeError("GUI Dependencies not available on app")
        self.lesson_context_query = deps.lesson_context_query
        self.lesson_transfer = deps.lesson_transfer
        self.rename_linked_file_for_row_usecase = getattr(deps, "rename_linked_file_for_row", None)
        self._cached_group_token: str | None = None
        self._cached_group_token_table_id: int | None = None

    def field_value(self, day: DayColumn, field_key: str) -> str:
        """Projiziert den Zellwert eines Feldes aus `day_columns` in UI-Text."""
        if field_key == "inhalt":
            return self._display_content_text(day)
        if field_key == RAW_TEXT_FIELD:
            return day.load_issue.raw_text if day.load_issue is not None else ""

        if field_key == "Stundenthema":
            if not day.is_valid_unterricht_file:
                return ""
            topic = str(day.yaml.get("Stundenthema", "")).strip()
            if topic:
                return topic
            return ""

        if field_key == "stunden":
            return str(day.stunden())
        if field_key == "startzeit":
            return day.startzeit()

        if field_key == "Ausfallgrund":
            if not day.is_cancel():
                return ""
            return day.header_content().strip()

        yaml_data = day.yaml
        if field_key == "Oberthema":
            # Anzeige inkl. Plantabellen-Fallback (Einheit noch ohne Datei),
            # mehrerer LZK-Themen (`` | ``) und Warnmarker bei ungültigem
            # Wert — zentral in `DayColumn.oberthema_display`.
            return day.oberthema_display()
        if field_key == OBSERVATION_FOCUS_KEY and observation_focus_from_ub(yaml_data):
            # Einheit mit UB: Wert stammt aus der UB-Datei (beim Laden eingemischt).
            return ub_observation_focus(yaml_data)
        if field_key in {
            "Stundenziel",
            "Inhaltsübersicht",
            OBSERVATION_FOCUS_KEY,
        }:
            return str(yaml_data.get(field_key, "")).strip()
        if field_key == "Kompetenzhorizont":
            if day.is_lzk():
                return self._expected_horizon_status_text(day, yaml_data)
            return str(yaml_data.get(field_key, "")).strip()

        if field_key in RowDisplayModeUseCase.list_like_fields():
            entries = yaml_data.get(field_key, [])
            if not isinstance(entries, list):
                return ""
            # Listenfelder (Stunden-YAML wie UB-Frontmatter) sind beim Laden
            # bereits gegen die Listen-Invariante geprüft
            # (`canonicalize_lesson_yaml` bzw. `ub_development_lists`) und werden
            # unverändert mit `--`-Trennzeilen angezeigt.
            return format_list_cell([item for item in entries if isinstance(item, str)])

        return ""

    @staticmethod
    def _parse_iso_datetime(value: object) -> datetime | None:
        text = str(value or "").strip()
        if not text:
            return None
        try:
            if text.endswith("Z"):
                text = f"{text[:-1]}+00:00"
            return datetime.fromisoformat(text)
        except ValueError:
            return None

    @staticmethod
    def _format_status_datetime(value: datetime) -> str:
        return value.astimezone().strftime("%d.%m.%y um %H:%M")

    def _expected_horizon_status_text(self, day: DayColumn, yaml_data: dict[str, object]) -> str:
        """Status des verlinkten KH einer LZK: „erstellt am …“ oder „leer“.

        Link-Auflösung (`resolve_horizon_link`, auch Vault-relative Links) und
        Existenz (`existing_horizon_file`: ``.md`` oder ``.pdf`` desselben Stamms)
        kommen aus `expected_horizon_files` – dieselben Regeln wie Export und
        Aufräumen.
        """
        lesson_path = day.link
        if not isinstance(lesson_path, pathlib.Path):
            return "leer"

        course_dir = file_query.real_path(lesson_path).parent.parent
        linked = resolve_horizon_link(
            yaml_data.get("Kompetenzhorizont", ""),
            course_dir=course_dir,
            vault_root=infer_obsidian_vault_root(course_dir, self.app.gui_dependencies.file_queries),
        )
        existing = existing_horizon_file(linked, self.app.gui_dependencies.file_queries) if linked is not None else None
        if existing is None:
            return "leer"

        created_at = self._parse_iso_datetime(yaml_data.get("created_at", ""))
        if created_at is None:
            entry = file_query.file_entry(existing)
            if entry is None:  # zwischen Suchen und Prüfen verschwunden
                return "leer"
            created_at = datetime.fromtimestamp(entry.mtime_ns / 1_000_000_000).astimezone()
        return f"erstellt am {self._format_status_datetime(created_at)}"

    def _display_content_text(self, day: DayColumn) -> str:
        """Bereinigt Inhaltsanzeige um Linksyntax sowie Lerngruppe/Datum-Präfix."""
        text = normalize_marker_text(day.inhalt)
        text = text.replace("[", "").replace("]", "").strip()
        text = re.sub(r"\s+", " ", text)
        if not text:
            return ""

        group = self.parse_group_token()
        mmdd = parse_mmdd(day.datum.strip())
        prefix = f"{group} {mmdd} "
        if text.lower().startswith(prefix.lower()):
            text = text[len(prefix) :].strip()
        return text

    def estimate_visual_lines(self, text: str) -> int:
        """Schätzt die benötigten Anzeigezeilen für umbrochenen Zelltext."""
        if not text:
            return 1
        # Intentionally conservative to avoid underestimating long prose fields
        # (e.g. Stundenziel/Kompetenzen), otherwise expand controls stay hidden.
        chars_per_line = max(10, self.app.day_column_width // 12)
        estimated = 0
        for paragraph in text.splitlines() or [text]:
            length = len(paragraph.strip())
            if length <= 0:
                estimated += 1
            else:
                estimated += max(1, (length + chars_per_line - 1) // chars_per_line)
        return max(1, estimated)

    @staticmethod
    def keyword_match(text: str, keywords: list[str]) -> bool:
        """Prüft case-insensitiv auf Keywords im Text."""
        lowered = text.lower()
        return any(key in lowered for key in keywords)

    @staticmethod
    def contains_markdown_link(text: str) -> bool:
        """Prüft, ob der Text eine Obsidian/Wiki-Link-Syntax enthält."""
        stripped = text.strip()
        return "[[" in stripped and "]]" in stripped

    def parse_halfyear_token(self) -> str:
        """Liest das Halbjahrstoken aus dem aktuellen Plan-Dateinamen."""
        if self.app.current_table is None:
            return "??-?"
        text = self.app.current_table.markdown_path.stem
        match = re.search(r"\b(\d{2}-[12])\b", text)
        return match.group(1) if match else "??-?"

    def parse_group_token(self) -> str:
        """Liest und normalisiert den Lerngruppen-Token aus Plan-Metadaten.

        Das Ergebnis wird per `id(current_table)` gecacht: `current_table` wird
        bei jedem Kurslade-Vorgang neu zugewiesen (nie mutiert), sodass der
        Objekt-Identitätsvergleich zuverlässig auf einen neuen Kurs reagiert.
        Während der Grid-Navigation — wo diese Methode ~100× pro Grid-Refresh
        aufgerufen werden kann — bleibt der Cache gültig und vermeidet
        redundante Stringoperationen.

        Returns:
            Normalisierter Gruppenname (z.B. ``"9a"``), Fallback ``"gruppe"``.
        """
        current_id = id(self.app.current_table) if self.app.current_table is not None else None
        if current_id is not None and current_id == self._cached_group_token_table_id:
            return self._cached_group_token  # type: ignore[return-value]
        if self.app.current_table is None:
            return "gruppe"
        group = strip_wiki_link(str(self.app.current_table.metadata.get("Lerngruppe", "gruppe")))
        result = sanitize_hour_title(group) or "gruppe"
        self._cached_group_token = result
        self._cached_group_token_table_id = current_id
        return result

    def build_regular_stem(self, topic: str, date_label: str = "") -> str:
        """Erzeugt den Standard-Dateistamm für reguläre Stunden."""
        gruppe = self.parse_group_token()
        return build_lesson_stem(gruppe, parse_mmdd(date_label), sanitize_hour_title(topic))

    def is_lzk_row(self, row_index: int) -> bool:
        """Ermittelt, ob eine Tabellenzeile fachlich als LZK zu behandeln ist."""
        if self.app.current_table is None:
            return False
        if not (0 <= row_index < len(self.app.current_table.rows)):
            return False

        link = self.lesson_transfer.resolve_existing_link(self.app.current_table, row_index)
        if isinstance(link, pathlib.Path) and file_query.exists(link):
            yaml_data = self.lesson_transfer.load_lesson_yaml_data(link)
            return infer_stundentyp(yaml_data) == "LZK"

        return False

    def next_lzk_number(self) -> int:
        """Delegiert die nächste LZK-Nummer an den fachlichen Query-Use-Case."""
        if self.app.current_table is None:
            return 1
        return self.lesson_context_query.next_lzk_number(self.app.current_table)

    def replace_plan_link(self, row_index: int, new_stem: str):
        """Ersetzt oder ergänzt den ersten Wiki-Link einer Planzeile."""
        if self.app.current_table is None:
            return
        self.lesson_transfer.replace_or_append_first_link(self.app.current_table, row_index, new_stem)

    def rename_linked_file_for_row(self, row_index: int, desired_stem: str) -> pathlib.Path | None:
        """Benennt die verlinkte Datei einer Zeile über den dedizierten Use Case um."""
        if self.app.current_table is None:
            return None
        if self.rename_linked_file_for_row_usecase is None:
            return None

        result = self.rename_linked_file_for_row_usecase.execute(
            table=self.app.current_table,
            row_index=row_index,
            desired_stem=desired_stem,
            allow_rename=True,
            allow_plan_save=True,
        )

        if not result.proceed:
            return None

        return result.target_path
