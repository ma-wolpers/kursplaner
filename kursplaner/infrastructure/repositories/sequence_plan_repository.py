from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from kursplaner.core.domain.list_cell_text import raise_on_violation
from kursplaner.core.domain.markdown_sections import find_heading_line_index
from kursplaner.core.domain.markdown_tables import is_separator_row, table_blocks
from kursplaner.core.domain.plan_table import PlanTableData
from kursplaner.core.domain.sequence_ladder import SequenceLadder
from kursplaner.core.domain.sequence_ladder_codec import LADDER_HEADING, format_ablage_section, parse_ablage_section
from kursplaner.core.domain.sequence_planning import (
    SEQUENCE_YAML_COURSE_PLAN_KEY,
    SEQUENCE_YAML_FOCUS_COMPETENCIES_KEY,
    build_sequence_stem,
    course_plan_wiki_link,
    extract_halfyear_token_from_table,
    list_sequence_document_paths,
    sequence_directory_for_plan,
)
from kursplaner.core.domain.yaml_registry import SEQUENCE_PLAN_SCHEMA, parse_yaml_frontmatter
from kursplaner.core.domain.yaml_scalars import yaml_double_quote
from kursplaner.core.ports.sequence_export import ExportTableRow
from kursplaner.infrastructure.export.markdown_text import markdown_table_lines
from kursplaner.infrastructure.file_queries import STORAGE_FILE_QUERIES
from kursplaner.infrastructure.repositories.markdown_section_files import read_body_section, write_body_section
from kursplaner.infrastructure.storage import (
    atomic_write_text,
    delete_file,
    ensure_dir,
    is_file,
    path_exists,
    read_text,
    real_path,
)

_GOAL_KEY = "Sequenzziel"
_FOCUS_COMPETENCIES_KEY = SEQUENCE_YAML_FOCUS_COMPETENCIES_KEY


class FileSystemSequencePlanRepository:
    """Create and update per-course sequence markdown files."""

    _BRAINSTORMING_HEADING = "## Brainstorming"
    _EXPORT_HEADING = "## Export"

    @staticmethod
    def _yaml_quote(value: str) -> str:
        """Quotet einen Frontmatter-Wert über die zentrale `yaml_double_quote`.

        Leere/``None``-Werte werden als leerer String geschrieben (``""``).
        Schreiben und Lesen (`decode_yaml_scalar` im Parser) bleiben so
        symmetrisch, auch für Backslash und ``"`` im Wert.
        """
        return yaml_double_quote(str(value or ""))

    @staticmethod
    def _table_blocks(lines: list[str]) -> list[tuple[int, int]]:
        """Echte Tabellen (Kopf + Trennzeile) über die eine Tabellenregel `markdown_tables`."""
        return [(start, end) for start, end in table_blocks(lines) if is_separator_row(lines[start + 1])]

    @staticmethod
    def _section_name(heading: str) -> str:
        """Überschriftstext ohne ``#`` (die Klassenkonstanten tragen das ``## ``-Präfix)."""
        return heading.strip().lstrip("#").strip()

    @classmethod
    def _find_heading_line(cls, lines: list[str], heading: str) -> int:
        """Duenner Wrapper um `markdown_sections.py::find_heading_line_index()` (Ebene 2)."""
        return find_heading_line_index(lines, cls._section_name(heading), target_level=2)

    def resolve_sequence_path(self, *, table: PlanTableData, sequence_name: str) -> Path:
        """Resolve canonical sequence markdown path for one plan and sequence name."""
        group_name = str(table.metadata.get("Lerngruppe", "")).strip()
        halfyear_token = extract_halfyear_token_from_table(table)
        stem = build_sequence_stem(
            sequence_name=sequence_name,
            group_name=group_name,
            halfyear_token=halfyear_token,
        )
        return sequence_directory_for_plan(table) / f"{stem}.md"

    def ensure_sequence_document(self, *, table: PlanTableData, sequence_name: str) -> Path:
        """Create a sequence file if missing and return its path."""
        target_path = real_path(self.resolve_sequence_path(table=table, sequence_name=sequence_name).expanduser())
        ensure_dir(target_path.parent)
        if is_file(target_path):
            return target_path

        group_name = str(table.metadata.get("Lerngruppe", "")).strip()
        halfyear_token = extract_halfyear_token_from_table(table)
        title = target_path.stem

        lines = [
            "---",
            f"{SEQUENCE_YAML_COURSE_PLAN_KEY}: {self._yaml_quote(course_plan_wiki_link(table))}",
            f"Sequenzname: {self._yaml_quote(sequence_name)}",
            f"Lerngruppe: {self._yaml_quote(group_name)}",
            f"Halbjahr: {self._yaml_quote(halfyear_token)}",
            f"{_GOAL_KEY}: {self._yaml_quote('')}",
            # Leere Liste = Key ohne Wert (der Projektparser liest `[]` als Text "[]").
            f"{_FOCUS_COMPETENCIES_KEY}:",
            "---",
            "",
            f"# {title}",
            "",
            self._BRAINSTORMING_HEADING,
            "",
            self._EXPORT_HEADING,
            "",
        ]
        atomic_write_text(target_path, "\n".join(lines).rstrip() + "\n", encoding="utf-8")
        return target_path

    def list_sequence_documents(self, table: PlanTableData) -> list[Path]:
        """Listet alle vorhandenen Sequenz-Markdown-Dateien dieses Kursplans."""
        return list_sequence_document_paths(sequence_directory_for_plan(table), STORAGE_FILE_QUERIES)

    def read_sequence_name(self, sequence_path: Path) -> str:
        """Liest den `Sequenzname`-Frontmatter-Wert einer Sequenzdatei.

        Wirft wie die übrigen Lesemethoden dieser Klasse (`read_goal_and_focus_competencies`,
        `write_goal_and_focus_competencies`) bei fehlendem/kaputtem Frontmatter durch —
        kein abweichendes Fehlerverhalten nur für diese eine Methode einführen. Der
        `Sequenzen/`-Ordner enthält per Konstruktion ausschließlich über
        `ensure_sequence_document()` erzeugte, schema-konforme Dateien.
        """
        path = real_path(sequence_path.expanduser())
        text = read_text(path)
        data, _ = parse_yaml_frontmatter(text, SEQUENCE_PLAN_SCHEMA, source_label=str(path))
        return self._coerce_frontmatter_text(data.get("Sequenzname", ""))

    def read_brainstorming(self, sequence_path: Path) -> str:
        """Read the editable brainstorming section (indentation kept, outer blank lines dropped)."""
        lines = read_body_section(
            real_path(sequence_path.expanduser()), self._section_name(self._BRAINSTORMING_HEADING)
        )
        return "\n".join(lines) if lines else ""

    def write_brainstorming(self, *, sequence_path: Path, brainstorming_text: str) -> None:
        """Update only the brainstorming section (before ``## Export``); the heading stays when empty.

        Über `markdown_section_files`: Frontmatter byte-genau, Rest unverändert,
        unveränderter Inhalt wird nicht geschrieben.
        """
        normalized = str(brainstorming_text or "").replace("\r\n", "\n").replace("\r", "\n")
        write_body_section(
            real_path(sequence_path.expanduser()),
            self._section_name(self._BRAINSTORMING_HEADING),
            normalized.split("\n") if normalized else [],
            insert_before=self._section_name(self._EXPORT_HEADING),
            remove_when_empty=False,
        )

    def replace_trailing_table(self, *, sequence_path: Path, table_lines: list[str]) -> None:
        """Replace only the trailing markdown table while preserving all other content.

        Skips the actual write if the resulting content is byte-identical to
        what's already on disk. This is called on *every* grid rebuild for
        *every* recognized topic sequence (`SyncTopicSequencePlansUseCase`,
        which itself runs after every single cell edit anywhere in the plan)
        — without this check, a plan with N sequences would touch N sequence
        files on disk per edit even when the edit has nothing to do with any
        of them, since the previous code always wrote unconditionally.
        """
        if not table_lines:
            return

        path = real_path(sequence_path.expanduser())
        original_text = read_text(path)
        lines = original_text.splitlines()
        blocks = self._table_blocks(lines)

        if blocks:
            start, end = blocks[-1]
            lines = lines[:start] + list(table_lines) + lines[end + 1 :]
        else:
            export_line = self._find_heading_line(lines, self._EXPORT_HEADING)
            if export_line < 0:
                lines.extend(["", self._EXPORT_HEADING, ""])
            elif export_line + 1 >= len(lines) or lines[export_line + 1].strip():
                lines.insert(export_line + 1, "")
            if lines and lines[-1].strip():
                lines.append("")
            lines.extend(table_lines)

        new_text = "\n".join(lines).rstrip() + "\n"
        if new_text == original_text:
            return
        atomic_write_text(path, new_text, encoding="utf-8")

    @staticmethod
    def render_markdown_table(*, headers: Sequence[str], rows: Sequence[ExportTableRow]) -> list[str]:
        """Rendert die generierte Export-Tabelle der Sequenzdatei als Zeilenliste.

        Delegiert an `infrastructure/export/markdown_text.markdown_table_lines`,
        damit die Tabelle in der Sequenzdatei exakt wie der Markdown-Export
        aussieht (HTML-neutral, ``\\|``-Tabellen-Escape, mehrzeilige Zellen mit
        ``<br>``).

        Args:
            headers: Spaltenüberschriften.
            rows: Tabellenzeilen aus `ExportCell`-Tupeln.

        Returns:
            Die Markdown-Tabellenzeilen.
        """
        return markdown_table_lines(headers, rows)

    @staticmethod
    def _coerce_frontmatter_text(raw_value: object) -> str:
        """Normalisiert einen geparsten Frontmatter-Wert auf reinen Text.

        `parse_yaml_frontmatter` interpretiert eine leere Zeile (``Schluessel: ""``)
        als Beginn einer YAML-Liste, weil dasselbe Parsing auch echte Listenfelder
        (z. B. ``Kompetenzen``) bedienen muss. Für die reinen Textfelder dieses
        Repositories wird ein solches Leer-Listen-Ergebnis auf einen leeren String
        zurückgeführt.
        """
        if isinstance(raw_value, list):
            return ""
        return str(raw_value or "").strip()

    def read_goal_and_focus_competencies(self, sequence_path: Path) -> tuple[str, tuple[str, ...]]:
        """Liest Sequenzziel und Leitkompetenzen aus dem YAML-Frontmatter einer Sequenzdatei.

        ``Leitkompetenzen`` ist Pflichtfeld des `SEQUENCE_PLAN_SCHEMA` und eine
        reine YAML-Liste: Ein Skalar oder ein Eintrag, der die Listen-Invariante
        verletzt, ist ungültiger Datenbestand und wird nicht umgedeutet
        (`ListFieldViolationError`). Eine Datei ohne ``Leitkompetenzen`` (z. B.
        nicht migrierter Altbestand) scheitert an der regulären Schema-Prüfung.

        Args:
            sequence_path: Pfad der Sequenz-Markdown-Datei.

        Returns:
            Tupel ``(sequenzziel, leitkompetenzen)``; leer, wenn (noch) nicht gesetzt.

        Raises:
            RuntimeError: Bei fehlendem/kaputtem Frontmatter oder fehlenden Pflichtfeldern.
            ListFieldViolationError: Bei einem ungültigen ``Leitkompetenzen``-Wert.
        """
        path = real_path(sequence_path.expanduser())
        text = read_text(path)
        data, _ = parse_yaml_frontmatter(text, SEQUENCE_PLAN_SCHEMA, source_label=str(path))
        sequenzziel = self._coerce_frontmatter_text(data.get(_GOAL_KEY, ""))
        leitkompetenzen = raise_on_violation(
            _FOCUS_COMPETENCIES_KEY, data.get(_FOCUS_COMPETENCIES_KEY), source_label=str(path), allow_scalar=False
        )
        return sequenzziel, tuple(leitkompetenzen)

    @staticmethod
    def _without_key_blocks(frontmatter_lines: list[str], keys: tuple[str, ...]) -> list[str]:
        """Entfernt komplette Key-Blöcke (Key-Zeile + eingerückte/``-``-Folgezeilen).

        Eine Listen-Key-Zeile (``Leitkompetenzen:``) hat ihre Einträge in den
        Folgezeilen; würde nur die Key-Zeile entfernt, blieben verwaiste
        ``- …``-Zeilen unter dem vorherigen Key stehen.

        Args:
            frontmatter_lines: Zeilen zwischen den ``---``-Markern.
            keys: Zu entfernende Top-Level-Keys.

        Returns:
            Die Zeilen ohne die Blöcke dieser Keys.
        """
        result: list[str] = []
        skipping = False
        for line in frontmatter_lines:
            is_key_line = bool(line) and line[0] not in " \t-" and ":" in line
            if is_key_line:
                skipping = line.split(":", 1)[0].strip() in keys
            elif skipping and line.strip() and line[0] not in " \t-":
                skipping = False
            if not skipping:
                result.append(line)
        return result

    def write_goal_and_focus_competencies(
        self, *, sequence_path: Path, sequenzziel: str, leitkompetenzen: tuple[str, ...]
    ) -> None:
        """Schreibt Sequenzziel/Leitkompetenzen chirurgisch in das Frontmatter zurück.

        Ersetzt ausschließlich die Blöcke dieser beiden Felder zwischen den
        ``---``-Markern; alle anderen Frontmatter-Felder sowie der gesamte
        Dateikörper (Titel, Brainstorming, Export-Tabelle) bleiben unverändert.
        ``Leitkompetenzen`` wird immer als YAML-Liste geschrieben (leer: Key
        ohne Wert).

        Args:
            sequence_path: Pfad der Sequenz-Markdown-Datei.
            sequenzziel: Neuer Text für das Sequenzziel-Feld.
            leitkompetenzen: Neue Einträge; müssen die Listen-Invariante erfüllen.

        Raises:
            RuntimeError: Wenn die Datei kein (geschlossenes) YAML-Frontmatter besitzt.
            ListFieldViolationError: Wenn ein Eintrag die Listen-Invariante verletzt.
        """
        path = real_path(sequence_path.expanduser())
        entries = raise_on_violation(_FOCUS_COMPETENCIES_KEY, list(leitkompetenzen), source_label=str(path))
        lines = read_text(path).splitlines()
        if not lines or lines[0].strip() != "---":
            raise RuntimeError(f"Fehlendes YAML-Frontmatter in Sequenzdatei: {path}")

        closing_index = next((idx for idx in range(1, len(lines)) if lines[idx].strip() == "---"), None)
        if closing_index is None:
            raise RuntimeError(f"YAML-Frontmatter nicht geschlossen in Sequenzdatei: {path}")

        frontmatter_body = self._without_key_blocks(lines[1:closing_index], (_GOAL_KEY, _FOCUS_COMPETENCIES_KEY))
        frontmatter_body.append(f"{_GOAL_KEY}: {self._yaml_quote(sequenzziel)}")
        frontmatter_body.append(f"{_FOCUS_COMPETENCIES_KEY}:")
        frontmatter_body.extend(f"  - {self._yaml_quote(entry)}" for entry in entries)

        new_lines = ["---"] + frontmatter_body + lines[closing_index:]
        atomic_write_text(path, "\n".join(new_lines).rstrip() + "\n", encoding="utf-8")

    def read_ladder_ablage(self, sequence_path: Path) -> SequenceLadder:
        """Liest die Leiter-Ablage einer Sequenzdatei (Sprosse 0 = „Ablage 1“; leer ohne Abschnitt).

        Raises:
            LadderFormatError: Der Abschnitt weicht vom Format ab (§37); nichts wird umgedeutet.
        """
        section = read_body_section(real_path(sequence_path.expanduser()), LADDER_HEADING)
        return parse_ablage_section("\n".join(section)) if section else SequenceLadder()

    def write_ladder_ablage(self, *, sequence_path: Path, ablage: SequenceLadder) -> None:
        """Schreibt nur den Ablage-Abschnitt (vor ``## Export``); eine leere Ablage entfernt ihn.

        Über `markdown_section_files`: alle anderen Inhalte (Frontmatter byte-genau,
        Brainstorming, Export-Tabelle) bleiben unverändert; unveränderter Inhalt
        wird nicht geschrieben.
        """
        write_body_section(
            real_path(sequence_path.expanduser()),
            LADDER_HEADING,
            format_ablage_section(ablage),
            insert_before=self._section_name(self._EXPORT_HEADING),
        )

    def is_trivial(self, sequence_path: Path) -> bool:
        """Prüft, ob eine Sequenzdatei außer Struktur keinen echten Inhalt trägt.

        "Inhalt" umfasst Brainstorming-Text, Sequenzziel, Leitkompetenzen,
        Sequenzleiter und Export-Tabellenzeilen. Die Leiter wird roh geprüft
        (nicht geparst): eine Leiter schützt die Datei vor dem automatischen
        Aufräumen, und ein Formatfehler darin legt den Sync nicht lahm. Frontmatter-Metadaten (Sequenzname, Lerngruppe,
        Halbjahr, Kursplan-Link) und die Titelzeile zählen nicht, da sie beim
        Anlegen immer gesetzt werden und für sich keinen fachlichen Inhalt tragen.

        Args:
            sequence_path: Pfad der zu prüfenden Sequenz-Markdown-Datei.

        Returns:
            True, wenn die Datei existiert und keinen der obigen Inhalte trägt;
            False bei nicht-existenter Datei oder vorhandenem Inhalt.
        """
        path = real_path(sequence_path.expanduser())
        if not path_exists(path):
            return False
        if self.read_brainstorming(path).strip():
            return False
        if any(line.strip() for line in read_body_section(path, LADDER_HEADING) or ()):
            return False
        sequenzziel, leitkompetenzen = self.read_goal_and_focus_competencies(path)
        if sequenzziel.strip() or leitkompetenzen:
            return False
        lines = read_text(path).splitlines()
        blocks = self._table_blocks(lines)
        if blocks:
            start, end = blocks[-1]
            if end - start + 1 > 2:  # mehr als Header- + Trennzeile
                return False
        return True

    def delete_if_trivial(self, sequence_path: Path) -> bool:
        """Löscht eine Sequenzdatei, wenn `is_trivial()` keinen Inhalt mehr findet.

        Args:
            sequence_path: Pfad der zu prüfenden/ggf. zu löschenden Sequenzdatei.

        Returns:
            True, wenn die Datei gelöscht wurde.
        """
        if not self.is_trivial(sequence_path):
            return False
        delete_file(real_path(sequence_path.expanduser()), missing_ok=True)
        return True
