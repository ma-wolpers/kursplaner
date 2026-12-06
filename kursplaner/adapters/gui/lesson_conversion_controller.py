from __future__ import annotations

import logging
import pathlib
import re

from kursplaner.adapters.gui.dialog_services import ChoiceOption, choicedialog, filedialog, messagebox, simpledialog
from kursplaner.adapters.gui.lesson_builder_dialog import ask_lesson_builder
from kursplaner.adapters.gui.lzk_column_dialog import ask_lzk_column_dialog
from kursplaner.adapters.gui.plan_partial_refresh import refresh_after_write
from kursplaner.adapters.gui.plan_tracked_write import run_plan_tracked_write
from kursplaner.core.config.path_store import (
    BAUKASTEN_DIR_KEY,
    FACHDIDAKTIK_DIR_KEY,
    FACHINHALTE_DIR_KEY,
    infer_workspace_root_from_path,
)
from kursplaner.core.config.ui_preferences_store import load_lesson_builder_field_settings
from kursplaner.core.domain.course_subject import normalize_course_subject
from kursplaner.core.domain.day_column import DayColumn
from kursplaner.core.domain.lesson_yaml_policy import lesson_list_entries
from kursplaner.core.domain.plan_table import read_yaml_oberthema
from kursplaner.core.domain.wiki_links import remove_wiki_links, strip_wiki_link
from kursplaner.core.flows.lzk_lesson_flow import LzkLessonFlowWriteRequest
from kursplaner.core.usecases.convert_to_ausfall_usecase import AusfallUnit
from kursplaner.core.usecases.day_label_format import short_day_label
from kursplaner.core.usecases.plan_commands_usecase import PINNED_UNITS_HINT


class MainWindowLessonConversionController:
    """Handles lesson-type conversion actions for the main window.

    This controller owns conversion flows (regular lesson, absence, hospitation,
    LZK) and delegates all fachliche decisions to injected use cases/flows.
    """

    def __init__(self, app):
        self.app = app
        deps = getattr(app, "gui_dependencies", None)
        if deps is None:
            raise RuntimeError("GUI Dependencies not available on app")
        self.convert_to_ausfall = deps.convert_to_ausfall
        self.convert_to_hospitation = deps.convert_to_hospitation
        self.lesson_commands = deps.lesson_commands
        self.find_markdown_for_selected = deps.find_markdown_for_selected
        self.plan_regular_lesson = deps.plan_regular_lesson
        self.convert_to_lzk = deps.convert_to_lzk
        self.lzk_lesson_flow = deps.lzk_lesson_flow
        self.lesson_transfer = deps.lesson_transfer
        self.subject_sources = deps.subject_sources
        self._load_last_ub_insights_uc = deps.load_last_ub_insights_usecase
        self._tracked_write_uc = deps.tracked_write_usecase
        self._logger = logging.getLogger(__name__)
        self._last_ub_sections_error_hint = ""

    @staticmethod
    def _workspace_root_from_path(path: pathlib.Path) -> pathlib.Path:
        """Leitet den Workspace-Stamm robust aus einem Projektpfad ab."""
        return infer_workspace_root_from_path(path)

    def _lesson_builder_ub_sections(self) -> list[tuple[str, list[str]]]:
        """Liefert die zuletzt dokumentierten UB-Impulse für den Builder-Dialog."""
        table = self.app.current_table
        self._last_ub_sections_error_hint = ""
        if table is None:
            return []

        try:
            workspace_root = self._workspace_root_from_path(table.markdown_path)
            subject_name = self.subject_folder_name()
            insights = self._load_last_ub_insights_uc.execute(
                workspace_root=workspace_root,
                subject_name=subject_name,
            )
        except Exception as exc:
            self._logger.exception("lesson_builder.ub_sections_load_failed")
            self._last_ub_sections_error_hint = (
                f"Die letzten UB-Punkte konnten nicht geladen werden. Details: {type(exc).__name__}"
            )
            return []

        return [*insights.subject.labeled_lists(), *insights.paedagogik.labeled_lists()]

    def subject_folder_name(self) -> str:
        if self.app.current_table is None:
            return "Informatik"

        raw = str(self.app.current_table.metadata.get("Kursfach", "")).strip()
        return normalize_course_subject(raw)

    @staticmethod
    def markdown_stems_from_folder(folder: pathlib.Path) -> list[str]:
        if not folder.exists() or not folder.is_dir():
            return []
        stems = [path.stem.strip() for path in folder.rglob("*.md") if path.is_file() and path.stem.strip()]
        return sorted(set(stems), key=lambda text: text.lower())

    @staticmethod
    def find_named_child(parent: pathlib.Path, keywords: tuple[str, ...]) -> pathlib.Path | None:
        if not parent.exists() or not parent.is_dir():
            return None

        normalized = [keyword.lower().replace(" ", "") for keyword in keywords]
        for child in parent.iterdir():
            if not child.is_dir():
                continue
            token = child.name.lower().replace(" ", "")
            if any(keyword in token for keyword in normalized):
                return child
        return None

    def resolve_subject_sources(self) -> tuple[list[str], list[str], str, str]:
        unterricht_dir = self.app.gui_dependencies.path_settings_usecase.resolve_unterricht_dir(self.app.path_values)
        fach = self.subject_folder_name()
        inhalte, methodik = self.subject_sources.resolve_subject_sources(unterricht_dir, fach)

        path_settings = self.app.gui_dependencies.path_settings_usecase
        baukasten_dir = path_settings.resolve_for_key(self.app.path_values, BAUKASTEN_DIR_KEY)
        fachinhalte_root = path_settings.resolve_for_key(self.app.path_values, FACHINHALTE_DIR_KEY)
        fachdidaktik_root = path_settings.resolve_for_key(self.app.path_values, FACHDIDAKTIK_DIR_KEY)
        inhalte_dir = (fachinhalte_root / fach) if fachinhalte_root is not None else None
        methodik_dir = (fachdidaktik_root / fach) if fachdidaktik_root is not None else None

        inhalte_hint = ""
        if not inhalte:
            if not baukasten_dir.exists():
                inhalte_hint = f"Ursache: Baukastenordner fehlt ({baukasten_dir})."
            elif fachinhalte_root is None:
                inhalte_hint = "Ursache: Fachinhalte-Root (34 Fachinhalte) nicht gefunden."
            elif inhalte_dir is None or not inhalte_dir.exists():
                inhalte_hint = f"Ursache: Fachordner für Inhalte fehlt ({fach})."
            else:
                inhalte_hint = f"Ursache: Keine Markdown-Quellen in {inhalte_dir}."

        methodik_hint = ""
        if not methodik:
            if not baukasten_dir.exists():
                methodik_hint = f"Ursache: Baukastenordner fehlt ({baukasten_dir})."
            elif fachdidaktik_root is None:
                methodik_hint = "Ursache: Fachdidaktik-Root (33 Fachdidaktik) nicht gefunden."
            elif methodik_dir is None or not methodik_dir.exists():
                methodik_hint = f"Ursache: Fachordner für Methodik fehlt ({fach})."
            else:
                methodik_hint = f"Ursache: Keine Markdown-Quellen in {methodik_dir}."

        return inhalte, methodik, inhalte_hint, methodik_hint

    def resolve_kompetenz_options(self) -> tuple[list[str], list[str], str]:
        if self.app.current_table is None:
            return [], [], "Ursache: Keine aktive Tabelle geladen."

        fach = str(self.app.current_table.metadata.get("Kursfach", "")).strip()
        if fach != "Informatik":
            return [], [], "Ursache: Kompetenzen aus KC sind aktuell nur für Informatik aktiviert."

        stufe_raw = str(self.app.current_table.metadata.get("Stufe", "")).strip()
        match = re.search(r"(\d{1,2})", stufe_raw)
        if match is None:
            return [], [], "Ursache: Stufe im Plan-Metadatenfeld konnte nicht gelesen werden."
        grade_level = int(match.group(1))

        options = self.app.new_lesson_form_usecase.get_informatik_competency_options(
            grade_level,
            resolve_missing_catalog=self._resolve_missing_catalog_file,
        )
        if not options.profile_ids:
            warning_text = " | ".join(options.warnings)
            if warning_text:
                return [], [], f"Ursache: Keine nutzbaren KC-Profile für Stufe {grade_level}. {warning_text}"
            return [], [], f"Ursache: Für Stufe {grade_level} ist kein Informatik-KC-Profil verfügbar."

        profile_id = options.profile_ids[0]
        return (
            list(options.process_display_lines_by_profile.get(profile_id, ())),
            list(options.content_display_lines_by_profile.get(profile_id, ())),
            "",
        )

    def _resolve_missing_catalog_file(self, profile_label: str, expected_path: pathlib.Path) -> pathlib.Path | None:
        decision = messagebox.askyesno(
            "Kompetenzdatei nicht verfügbar",
            "Die Kompetenzdatei für folgendes Profil fehlt oder ist ungültig:\n\n"
            f"{profile_label}\n{expected_path}\n\n"
            "Möchten Sie jetzt eine andere JSON-Datei auswählen?\n"
            "(Nein = ohne diese Datei fortfahren)",
            parent=self.app,
        )
        if not decision:
            return None
        selected = filedialog.askopenfilename(
            parent=self.app,
            title=f"Kompetenzdatei wählen: {profile_label}",
            initialdir=str(expected_path.parent) if expected_path.parent.exists() else str(pathlib.Path.home()),
            filetypes=[("JSON", "*.json"), ("Alle Dateien", "*.*")],
        )
        if not selected:
            return None
        return pathlib.Path(selected)

    def last_oberthema_before_row(self, row_index: int) -> str:
        if self.app.current_table is None:
            return ""
        return self.app.gui_dependencies.lesson_context_query.last_oberthema_before_row(
            self.app.current_table, row_index
        )

    def _run_tracked_write(
        self,
        *,
        label: str,
        action,
        extra_before: list[pathlib.Path] | None = None,
        extra_after: list[pathlib.Path] | None = None,
        extra_after_from_result=None,
    ):
        return run_plan_tracked_write(
            self.app,
            self._tracked_write_uc,
            label=label,
            action=action,
            extra_before=extra_before,
            extra_after=extra_after,
            extra_after_from_result=extra_after_from_result,
        )

    def _refresh_after_write(self, *, selected_index: int | None = None) -> None:
        """Delegiert an den einzigen Refresh-Weg `plan_partial_refresh.refresh_after_write`."""
        refresh_after_write(self.app, selected_index=selected_index)

    @staticmethod
    def _prefill_ausfall_reason_from_content(content: str) -> str:
        cleaned = remove_wiki_links(content).strip()
        if not cleaned:
            return ""
        lowered = cleaned.lower()
        if lowered == "x":
            return ""
        if lowered.startswith("x "):
            return cleaned[2:].strip(" :\t")
        if lowered.startswith("ausfall"):
            return cleaned[len("ausfall") :].strip(" :\t")
        return cleaned

    def _unterricht_prefill_values(self, *, day: DayColumn, row_index: int) -> dict[str, object]:
        topic_initial = str(self.app._field_value(day, "Stundenthema") or "").strip()
        oberthema_initial = day.oberthema() or self.last_oberthema_before_row(row_index)
        stundenziel_initial = ""
        kompetenzen_initial: list[str] = []
        inhalte_initial: list[str] = []
        methodik_initial: list[str] = []

        existing_link = self.plan_regular_lesson.resolve_existing_link(self.app.current_table, row_index)
        if isinstance(existing_link, pathlib.Path) and existing_link.exists() and existing_link.is_file():
            try:
                lesson = self.lesson_commands.lesson_repo.load_lesson_yaml(existing_link)
                yaml_data = lesson.data if isinstance(lesson.data, dict) else {}
            except Exception:
                yaml_data = {}

            topic_initial = str(yaml_data.get("Stundenthema", "")).strip() or topic_initial
            group_name = strip_wiki_link(str(self.app.current_table.metadata.get("Lerngruppe", "")))
            oberthema_initial = read_yaml_oberthema(yaml_data, group_name) or oberthema_initial
            stundenziel_initial = str(yaml_data.get("Stundenziel", "")).strip()
            kompetenzen_initial = list(lesson_list_entries(yaml_data, "Kompetenzen"))
            inhalte_initial, methodik_initial = self.lesson_commands.read_lesson_sections(existing_link)

        return {
            "topic_initial": topic_initial,
            "oberthema_initial": oberthema_initial,
            "stundenziel_initial": stundenziel_initial,
            "kompetenzen_initial": kompetenzen_initial,
            "inhalte_initial": inhalte_initial,
            "methodik_initial": methodik_initial,
        }

    def convert_selected_to_ausfall(self, *, from_column_shortcut: bool = False):
        if self.app.current_table is None:
            return
        selected_index = self.app._get_single_selected_or_warn()
        if selected_index is None:
            return
        day = self.app.day_columns[selected_index]
        row_index = day.row_index

        unit = self._ask_ausfall_unit(day)
        if unit is None:
            return

        initial_reason = ""
        if from_column_shortcut:
            initial_reason = self._prefill_ausfall_reason_from_content(day.inhalt)
        reason = simpledialog.askstring(
            "Fällt aus",
            "Grund für den Ausfall:",
            initialvalue=initial_reason,
            parent=self.app,
        )
        if reason is None:
            return

        try:
            self._run_tracked_write(
                label="Als Ausfall markieren",
                action=lambda: self.convert_to_ausfall.execute(self.app.current_table, row_index, reason, unit=unit),
                extra_before=self.convert_to_ausfall.paths_before(self.app.current_table, row_index, unit),
                extra_after_from_result=lambda result: list(result.written),
            )
        except Exception as exc:
            messagebox.showerror("Als Ausfall markieren", str(exc), parent=self.app)
        self._refresh_after_write(selected_index=selected_index)

    def _ask_ausfall_unit(self, day) -> AusfallUnit | None:
        """Fragt, was beim Ausfall mit der Einheit des Termins geschieht (ohne Einheit: nichts zu fragen).

        Returns:
            Die Entscheidung oder ``None`` bei Abbruch.
        """
        table = self.app.current_table
        if not self.convert_to_ausfall.has_unit(table, day.row_index):
            return AusfallUnit.KEEP
        count = self.convert_to_ausfall.shift_count(table, day.row_index)
        pinned_note = (
            " Diese Einheit ist terminfest und bekommt beim Verschieben eine Warnung."
            if self.convert_to_ausfall.unit_is_pinned(table, day.row_index)
            else ""
        )
        options = [
            ChoiceOption(
                AusfallUnit.SHIFT.value,
                "Einheit verschieben",
                f"{count} Einheit(en) rücken um einen Termin nach hinten; {PINNED_UNITS_HINT}.{pinned_note}",
            ),
            ChoiceOption(AusfallUnit.KEEP.value, "Im Ausfall behalten", "Die Einheit bleibt unverändert im Termin."),
        ]
        if day.is_valid_unterricht_file:
            options.append(
                ChoiceOption(AusfallUnit.DELETE.value, "Einheit löschen", "Die Einheitsdatei wird gelöscht.")
            )
        key = choicedialog.askchoice(
            "In Ausfall umwandeln",
            f"Der Termin {short_day_label(day.datum)} enthält eine Einheit. Was soll mit ihr geschehen?",
            options,
            parent=self.app,
        )
        return None if key is None else AusfallUnit(key)

    def convert_selected_to_unterricht(self, *, from_column_shortcut: bool = False):
        if self.app.current_table is None:
            return
        selected_index = self.app._get_single_selected_or_warn()
        if selected_index is None:
            return

        day = self.app.day_columns[selected_index]
        row_index = day.row_index
        was_lzk = self.app._is_lzk_row(row_index)
        content_before = day.inhalt.strip()

        existing_link = self.plan_regular_lesson.resolve_existing_link(self.app.current_table, row_index)
        should_open_builder = from_column_shortcut or not self.plan_regular_lesson.has_existing_link(existing_link)

        prefill_values = self._unterricht_prefill_values(day=day, row_index=row_index)
        topic = str(prefill_values["topic_initial"])
        oberthema_input = str(prefill_values["oberthema_initial"])
        stundenziel_input = str(prefill_values["stundenziel_initial"])
        kompetenzen_refs = list(prefill_values["kompetenzen_initial"])
        inhalte_refs = list(prefill_values["inhalte_initial"])
        methodik_refs = list(prefill_values["methodik_initial"])

        if should_open_builder:
            lesson_builder_field_settings = load_lesson_builder_field_settings()
            kompetenzen_options, stundenziel_options, kompetenzen_hint = self.resolve_kompetenz_options()
            inhalte_options, methodik_options, inhalte_hint, methodik_hint = self.resolve_subject_sources()
            ub_sections = self._lesson_builder_ub_sections()
            builder = ask_lesson_builder(
                parent=self.app,
                date_label=day.datum.strip(),
                topic_initial=topic,
                oberthema_initial=oberthema_input,
                kompetenzen_options=kompetenzen_options,
                stundenziel_options=stundenziel_options,
                inhalte_options=inhalte_options,
                methodik_options=methodik_options,
                kompetenzen_hint=kompetenzen_hint,
                stundenziel_hint=kompetenzen_hint,
                inhalte_hint=inhalte_hint,
                methodik_hint=methodik_hint,
                kompetenzen_initial=kompetenzen_refs,
                stundenziel_initial=stundenziel_input,
                inhalte_initial=inhalte_refs,
                methodik_initial=methodik_refs,
                ub_sections=ub_sections,
                ub_error_hint=self._last_ub_sections_error_hint,
                show_kompetenzen_field=lesson_builder_field_settings.show_kompetenzen,
                show_stundenziel_field=lesson_builder_field_settings.show_stundenziel,
                theme_key=self.app.theme_var.get(),
            )
            if builder is None:
                return
            topic = builder.topic
            oberthema_input = builder.oberthema
            stundenziel_input = builder.stundenziel
            kompetenzen_refs = builder.kompetenzen_refs
            inhalte_refs = builder.inhalte_refs
            methodik_refs = builder.methodik_refs
        else:
            topic_input = simpledialog.askstring(
                "In Unterricht umwandeln",
                f"Stundenthema für {day.datum}:",
                initialvalue=topic,
                parent=self.app,
            )
            if topic_input is None:  # Abbrechen; ein leeres Thema ist erlaubt
                return
            topic = topic_input.strip()

        write_result = self._run_tracked_write(
            label="Als Unterricht markieren",
            action=lambda: self.plan_regular_lesson.execute_write(
                table=self.app.current_table,
                row_index=row_index,
                topic=topic,
                stunden_raw=str(day.stunden()),
                oberthema_input=oberthema_input,
                stundenziel_input=stundenziel_input,
                was_lzk=was_lzk,
                content_before=content_before,
                kompetenzen_refs=kompetenzen_refs,
                inhalte_refs=inhalte_refs,
                methodik_refs=methodik_refs,
                allow_create_link=True,
                allow_yaml_save=True,
                allow_sections_save=should_open_builder,
                allow_plan_save=True,
            ),
            extra_after_from_result=lambda item: (
                [item.lesson_path] if isinstance(getattr(item, "lesson_path", None), pathlib.Path) else []
            ),
        )

        if not write_result.proceed:
            messagebox.showerror(
                "Plan konnte nicht gespeichert werden",
                write_result.error_message or "Unbekannter Fehler",
                parent=self.app,
            )
            return

        self._refresh_after_write(selected_index=selected_index)

    def convert_selected_to_lzk(self, *, from_column_shortcut: bool = False):
        if self.app.current_table is None:
            return
        selected_index = self.app._get_single_selected_or_warn()
        if selected_index is None:
            return

        next_no = self.app._next_lzk_number()

        day = self.app.day_columns[selected_index]
        row_index = day.row_index
        title = self.convert_to_lzk.build_lzk_title(self.app.current_table, next_no)
        current_content = day.inhalt.strip()
        existing_link = self.lesson_transfer.resolve_existing_link(self.app.current_table, row_index)
        default_hours = day.stunden()

        if from_column_shortcut:
            dialog_result = ask_lzk_column_dialog(
                self.app,
                date_label=day.datum.strip(),
                suggested_title=title,
                theme_key=self.app.theme_var.get(),
            )
            if dialog_result is None:
                return
            if dialog_result.title_override:
                title = dialog_result.title_override

        decision = "move"
        allow_delete = False
        if current_content:
            choice = messagebox.askyesnocancel(
                "In LZK umwandeln",
                "Die Zielspalte enthält bereits Inhalt.\n\n"
                "Ja: bestehende Einheiten nach hinten verschieben\n"
                "Nein: bestehende Stunde als Schattenstunde behalten\n"
                "Abbrechen: optional löschen oder Vorgang abbrechen",
                parent=self.app,
            )
            if choice is True:
                decision = "move"
            elif choice is False:
                decision = "shadow"
            else:
                delete_existing = messagebox.askyesno(
                    "Bestehende Stunde löschen?",
                    "Soll die bestehende Ziel-Stunde gelöscht und durch die LZK ersetzt werden?",
                    parent=self.app,
                )
                if delete_existing:
                    decision = "delete"
                    allow_delete = True
                else:
                    return

        result = self._run_tracked_write(
            label="Als LZK markieren",
            action=lambda: self.lzk_lesson_flow.execute_write(
                LzkLessonFlowWriteRequest(
                    table=self.app.current_table,
                    row_index=row_index,
                    current_content=current_content,
                    decision=decision,
                    existing_link=existing_link,
                    title=title,
                    default_hours=default_hours,
                    allow_delete=allow_delete,
                )
            ),
            extra_after_from_result=lambda item: (
                [item.link] if isinstance(getattr(item, "link", None), pathlib.Path) else []
            ),
        )

        if not result.proceed:
            if result.error_message:
                messagebox.showerror("In LZK umwandeln", result.error_message, parent=self.app)
            return

        self._refresh_after_write(selected_index=selected_index)

    def convert_selected_to_hospitation(self, *, from_column_shortcut: bool = False):
        if self.app.current_table is None:
            return
        selected_index = self.app._get_single_selected_or_warn()
        if selected_index is None:
            return

        day = self.app.day_columns[selected_index]
        row_index = day.row_index
        default_hours = day.stunden()
        focus_initial = ""
        if from_column_shortcut:
            existing_link = self.lesson_transfer.resolve_existing_link(self.app.current_table, row_index)
            if isinstance(existing_link, pathlib.Path) and existing_link.exists() and existing_link.is_file():
                try:
                    lesson = self.lesson_commands.lesson_repo.load_lesson_yaml(existing_link)
                    yaml_data = lesson.data if isinstance(lesson.data, dict) else {}
                    focus_initial = str(yaml_data.get("Beobachtungsschwerpunkte", "")).strip()
                except Exception:
                    focus_initial = ""

        focus_text = simpledialog.askstring(
            "Als Hospitation",
            "Beobachtungsschwerpunkt (optional):",
            initialvalue=focus_initial,
            parent=self.app,
        )
        if focus_text is None:
            return

        result = self._run_tracked_write(
            label="Als Hospitation markieren",
            action=lambda: self.convert_to_hospitation.execute_write(
                table=self.app.current_table,
                row_index=row_index,
                focus_text=focus_text,
                default_hours=default_hours,
                allow_create_link=True,
                allow_yaml_save=True,
                allow_plan_save=True,
            ),
            extra_after_from_result=lambda item: (
                [item.lesson_path] if isinstance(getattr(item, "lesson_path", None), pathlib.Path) else []
            ),
        )
        if not result.proceed:
            messagebox.showerror(
                "Als Hospitation", result.error_message or "Umwandlung fehlgeschlagen.", parent=self.app
            )
            return

        self._refresh_after_write(selected_index=selected_index)
