from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path

from kursplaner.core.domain.course_rhythm import RHYTHM_YAML_KEY, parse_rhythm
from kursplaner.core.domain.day_column import DayColumn
from kursplaner.core.domain.lesson_directory import is_valid_unterricht_link
from kursplaner.core.domain.plan_table import PlanTableData
from kursplaner.core.domain.unterrichtsbesuch_policy import ub_link_stem
from kursplaner.core.domain.wiki_links import first_wiki_link_label, strip_wiki_link
from kursplaner.core.ports.file_queries import FileQueries
from kursplaner.core.ports.repositories import LessonRepository, PlanRepository, UbRepository
from kursplaner.core.usecases.ub_files import load_ub_grid_values
from kursplaner.core.usecases.unit_load import load_unit


@dataclass(frozen=True)
class PlanDetailResult:
    """Ergebnis eines Detail-Ladevorgangs für eine Planungsdatei."""

    table: PlanTableData
    day_columns: list[DayColumn]


class LoadPlanDetailUseCase:
    """Lädt Planungstabelle und bereitet UI-unabhängige Tages-Spalten auf.

    Der Use Case ist schreibfrei: fehlende YAML-Felder werden nur in-memory
    ergänzt. Eine nicht ladbare Einheit bricht den Plan nicht ab, sondern trägt
    ihren Fehler in `DayColumn.load_issue` (`unit_load`); den ``fehler``-Key der
    Datei gleicht danach `SyncUnitErrorsUseCase` beim Kursladen ab.
    """

    def __init__(
        self,
        plan_repo: PlanRepository,
        lesson_repo: LessonRepository,
        ub_repo: UbRepository | None = None,
        *,
        file_queries: FileQueries,
    ):
        """Initialisiert den Use Case mit Plan- und Lesson-Repository-Port.

        Args:
            file_queries: Dateisystem-Abfragen (Port, Prinzip F Etappe B).
        """
        self.file_queries = file_queries
        self.plan_repo = plan_repo
        self.lesson_repo = lesson_repo
        self.ub_repo = ub_repo

    @staticmethod
    def _extract_markdown_link_target(text: str) -> str:
        """Extrahiert das sichtbare Linkziel (Alias bevorzugt) aus `[[...]]`."""
        return first_wiki_link_label(text)

    @classmethod
    def _header_content_label(cls, inhalt: str) -> tuple[str, bool]:
        """Leitet Headertext ab und kennzeichnet, ob er aus einem Link stammt."""
        raw = str(inhalt).strip()
        if not raw:
            return "—", False
        link_target = cls._extract_markdown_link_target(raw)
        if link_target:
            return link_target, True
        return raw, False

    def execute(self, markdown_path: Path) -> PlanDetailResult:
        """Lädt Tabelle und erzeugt Spalten-Daten für die Detailansicht."""
        table = self.load_table(markdown_path)
        return PlanDetailResult(table=table, day_columns=self.build_day_columns(table))

    def load_table(self, markdown_path: Path) -> PlanTableData:
        """Liest nur die Planungstabelle frisch von der Platte (ohne Tagesspalten).

        Für den gezielten Refresh nach Undo/Redo (`plan_partial_refresh.refresh_after_history_step`):
        die Tagesspalten baut dann `build_day_columns_incremental` nur für geänderte Zeilen.
        """
        return self.plan_repo.load_plan_table(markdown_path)

    def _header_indices(self, table: PlanTableData) -> tuple[int, int, int | None]:
        """Liest die Spaltenindizes von Datum/Inhalt/Thema-Ausfall aus den Tabellen-Headern."""
        header_map = {name.lower(): idx for idx, name in enumerate(table.headers)}
        return header_map.get("datum", 0), header_map.get("inhalt", 1), header_map.get("thema/ausfall")

    def _plan_level_context(self, table: PlanTableData) -> tuple[str, tuple]:
        """Leitet die planweiten (nicht pro-Zeile variierenden) Baukontext-Werte ab."""
        group_name = strip_wiki_link(str(table.metadata.get("Lerngruppe", "")))
        rhythm = parse_rhythm(table.metadata.get(RHYTHM_YAML_KEY, []))
        return group_name, rhythm

    def _build_one_day_column(
        self,
        table: PlanTableData,
        row_index: int,
        *,
        idx_datum: int,
        idx_inhalt: int,
        idx_thema_ausfall: int | None,
        group_name: str,
        rhythm: tuple,
    ) -> DayColumn:
        """Baut EIN `DayColumn` für genau eine Planzeile (I/O-Orchestrierung, gemeinsamer

        Helfer für :meth:`build_day_columns` und :meth:`build_day_columns_incremental` —
        beide Pfade müssen dieselbe Zeilen-Konstruktionslogik verwenden, damit ein
        vollständiger Rebuild und ein Einzelzeilen-Patch niemals auseinanderlaufen.
        Liest den verlinkten Stunden-YAML tatsächlich von der Festplatte (der
        eigentliche I/O-Kern dieses Use Cases); ruft `row_index`, um kein
        `DayColumn` unabsichtlich mit dem falschen Index zu bauen.
        """
        row = table.rows[row_index]
        datum = row[idx_datum] if idx_datum < len(row) else ""
        inhalt = row[idx_inhalt] if idx_inhalt < len(row) else ""
        thema_ausfall = row[idx_thema_ausfall] if idx_thema_ausfall is not None and idx_thema_ausfall < len(row) else ""

        link = self.lesson_repo.resolve_row_link_path(table, row_index)

        yaml_data: dict[str, object] = {}
        load_issue = None
        link_is_file = isinstance(link, Path) and self.file_queries.is_file(link)
        if is_valid_unterricht_link(link, link_is_file=link_is_file) and isinstance(link, Path):
            unit = load_unit(self.lesson_repo, link)
            load_issue = unit.issue
            yaml_data = unit.lesson.data if unit.lesson is not None else {}
            if self.ub_repo is not None and ub_link_stem(yaml_data):
                ub_values = load_ub_grid_values(self.ub_repo, yaml_data, self.file_queries)
                yaml_data = {**yaml_data, **ub_values}

        return DayColumn(
            row_index=row_index,
            datum=datum,
            inhalt=inhalt,
            thema_ausfall=thema_ausfall,
            link=link,
            yaml=yaml_data,
            group_name=group_name,
            rhythm=rhythm,
            load_issue=load_issue,
            link_is_file=link_is_file,
        )

    def build_day_columns(self, table: PlanTableData) -> list[DayColumn]:
        """Erzeugt `DayColumn`-Objekte inkl. geladener YAML-Daten für JEDE Planzeile.

        Reine I/O-Orchestrierung: löst Links auf, lädt/kanonisiert YAML
        verlinkter Stunden-Dateien (inkl. UB-Entwicklungslisten) und baut
        daraus ein `DayColumn` je Zeile — über `_build_one_day_column()`, den
        gemeinsamen Helfer mit `build_day_columns_incremental()`. Alle
        fachlichen Ableitungen (Ausfall-/Hospitation-/Unterricht-/LZK-
        Erkennung, Stunden/Startzeit aus dem Rhythmus, Kopfzeilentext,
        Oberthema, …) leben als Methoden auf `DayColumn` selbst
        (`core.domain.day_column`), nicht hier.

        Liest aus dem 3-Spalten-Format (Datum | Inhalt | Thema/Ausfall):
        - Inhalt (col 1): Wiki-Link zur Stundendatei oder leer
        - Thema/Ausfall (col 2): ``X Grund`` für Ausfall, ``X Grund X`` für
          Ferien/Feiertag, ``[[gruppe thema]]`` für Unterricht/Hospitation,
          ``LZK [[...]]`` für LZK, sonst leer

        Jedes `DayColumn` trägt den kompletten geparsten `Rhythmus` (nicht
        nur den für seine Zeile relevanten Ausschnitt) — `DayColumn.stunden()`/
        `startzeit()` lösen live gegen ihr eigenes `datum` auf.

        Teuer bei großen Plänen: liest für JEDE verlinkte Zeile die YAML-Datei
        neu von der Festplatte, auch wenn sich nur eine einzige Zeile geändert
        hat. Für den Hot Path "eine Zelle bearbeiten" `build_day_columns_incremental()`
        verwenden, das nur die tatsächlich betroffene(n) Zeile(n) neu liest.
        """
        idx_datum, idx_inhalt, idx_thema_ausfall = self._header_indices(table)
        group_name, rhythm = self._plan_level_context(table)

        return [
            self._build_one_day_column(
                table,
                row_index,
                idx_datum=idx_datum,
                idx_inhalt=idx_inhalt,
                idx_thema_ausfall=idx_thema_ausfall,
                group_name=group_name,
                rhythm=rhythm,
            )
            for row_index in range(len(table.rows))
        ]

    def build_day_columns_incremental(
        self,
        table: PlanTableData,
        previous_day_columns: list[DayColumn] | None,
        changed_row_indices: set[int],
    ) -> list[DayColumn]:
        """Baut `DayColumn`-Objekte, liest aber nur für tatsächlich geänderte Zeilen neu.

        Primärfix des Performance-Problems "eine Zellbearbeitung liest den
        gesamten Plan neu ein" (statt nur die Ursache mit einem Cache zu
        kaschieren): unveränderte Zeilen bekommen ihr bisheriges `DayColumn`-
        Objekt zurück (sicher wiederverwendbar, da `DayColumn` per Konvention
        ein unveränderlicher Snapshot ist, der bei jeder Datenänderung ohnehin
        neu gebaut wird — s. `DayColumn`-Klassendocstring) statt eines
        erneuten Festplatten-Lesevorgangs. Nutzt exakt denselben
        Zeilen-Konstruktionshelfer (`_build_one_day_column`) wie
        `build_day_columns()` für tatsächlich neu zu bauende Zeilen — keine
        zweite, potenziell auseinanderlaufende Bau-Logik.

        Fällt auf einen vollständigen `build_day_columns()`-Aufruf zurück,
        sobald eine der Sicherheitsannahmen nicht zutrifft (kein vorheriger
        Stand, andere Zeilenanzahl, geänderte Lerngruppe/Rhythmus) — lieber
        einmal zu viel neu lesen als eine strukturelle Änderung übersehen.

        Behandelt zusätzlich den Randfall "mehrere Zeilen verlinken dieselbe
        Datei" (von `FileSystemLessonRepository.load_lessons_for_rows()` an
        anderer Stelle bereits als möglich behandelt): jede Zeile, deren
        aufgelöster Link-Pfad mit dem alten ODER neuen Link-Pfad einer
        geänderten Zeile übereinstimmt, wird ebenfalls neu gebaut statt aus
        dem alten Bestand übernommen.

        Args:
            table: Aktuell geladene Planungstabelle.
            previous_day_columns: Zuvor gebaute `DayColumn`-Liste (`app.raw_day_columns`),
                oder ``None``, wenn noch keine existiert.
            changed_row_indices: Zeilenindizes, die seit `previous_day_columns`
                tatsächlich editiert wurden (typischerweise eine einzelne Zeile).

        Returns:
            Vollständige `DayColumn`-Liste für `table`, teils wiederverwendet,
            teils frisch gebaut.
        """
        idx_datum, idx_inhalt, idx_thema_ausfall = self._header_indices(table)
        group_name, rhythm = self._plan_level_context(table)

        def _full_rebuild() -> list[DayColumn]:
            return [
                self._build_one_day_column(
                    table,
                    row_index,
                    idx_datum=idx_datum,
                    idx_inhalt=idx_inhalt,
                    idx_thema_ausfall=idx_thema_ausfall,
                    group_name=group_name,
                    rhythm=rhythm,
                )
                for row_index in range(len(table.rows))
            ]

        if previous_day_columns is None or len(previous_day_columns) != len(table.rows):
            return _full_rebuild()
        if previous_day_columns and (
            previous_day_columns[0].group_name != group_name or previous_day_columns[0].rhythm != rhythm
        ):
            return _full_rebuild()
        for idx in changed_row_indices:
            if not (0 <= idx < len(previous_day_columns)):
                return _full_rebuild()

        if not changed_row_indices:
            # Nichts geändert (Aufrufer behauptet keine Edits) -- der gesamte
            # vorherige Bestand bleibt gültig, kein Rebuild und schon gar kein
            # Festplatten-Zugriff nötig. Eigener Zweig statt still im
            # allgemeinen Pfad mitzulaufen: dirty_paths bliebe sonst leer und
            # jede Zeile würde denselben (überflüssigen) resolve_row_link_path()-
            # Aufruf durchlaufen wie im "es gibt geänderte Zeilen"-Fall.
            return list(previous_day_columns)

        dirty_paths: set[Path] = set()
        for idx in changed_row_indices:
            old_link = previous_day_columns[idx].link
            if isinstance(old_link, Path):
                dirty_paths.add(self.file_queries.real_path(old_link))
            new_link = self.lesson_repo.resolve_row_link_path(table, idx)
            if isinstance(new_link, Path):
                dirty_paths.add(self.file_queries.real_path(new_link))

        # Kein erneutes resolve_row_link_path() (Dateisystemzugriff) fuer die uebrigen
        # Zeilen noetig: eine nicht in changed_row_indices enthaltene Zeile hat ihre
        # Inhalt-Zelle per Definition nicht angefasst, ihr Link ist also noch derselbe
        # wie beim Bau von previous_day_columns (bereits aufgeloest). Externe
        # Aenderungen an NICHT betroffenen Dateien sind ausserhalb des Scopes dieses
        # Einzelzeilen-Patches -- ein voller Reload deckt sie ab, dieselbe Grenze wie
        # beim mtime-Cache.
        rebuild_rows = set(changed_row_indices) | self.rows_linking(previous_day_columns, dirty_paths)

        collected: list[DayColumn] = []
        for row_index in range(len(table.rows)):
            if row_index in rebuild_rows:
                collected.append(
                    self._build_one_day_column(
                        table,
                        row_index,
                        idx_datum=idx_datum,
                        idx_inhalt=idx_inhalt,
                        idx_thema_ausfall=idx_thema_ausfall,
                        group_name=group_name,
                        rhythm=rhythm,
                    )
                )
            else:
                collected.append(previous_day_columns[row_index])

        return collected

    def rows_linking(self, day_columns: Sequence[DayColumn], paths: Iterable[Path]) -> set[int]:
        """Tabellenzeilen, deren verlinkte Datei eine von *paths* ist (einzige Vergleichsregel).

        `DayColumn.link` ist beim Bau bereits aufgelöst; *paths* werden hier aufgelöst,
        damit relative/abweichend geschriebene Pfade dieselbe Datei treffen. Genutzt
        vom inkrementellen Neuaufbau (Zeilen mit derselben Datei wie eine geänderte
        Zeile) und vom gezielten Refresh nach Schreibvorgängen der Sequenzleiter.

        Args:
            day_columns: Ungefilterte Tagesspalten (`app.raw_day_columns`).
            paths: Geschriebene bzw. betroffene Dateien.

        Returns:
            ``DayColumn.row_index`` aller Spalten mit einem dieser Links.
        """
        resolved = {self.file_queries.real_path(path) for path in paths}
        if not resolved:
            return set()
        return {day.row_index for day in day_columns if isinstance(day.link, Path) and day.link in resolved}
