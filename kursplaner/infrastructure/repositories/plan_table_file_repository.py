from __future__ import annotations

from pathlib import Path

from kursplaner.core.domain.lesson_directory import (
    managed_lesson_dir_names,
    resolve_lesson_dir,
)
from kursplaner.core.domain.lesson_files import BLATTWERK_MARKER_KEY, lesson_stems, resolve_lesson_file
from kursplaner.core.domain.lesson_naming import generate_random_lesson_stem
from kursplaner.core.domain.lesson_yaml_policy import (
    allowed_keys_for_type,
    canonicalize_lesson_yaml,
    infer_stundentyp,
)
from kursplaner.core.domain.oberthema_values import (
    OBERTHEMA_KEY,
    ensure_oberthema_write_allowed,
    read_oberthema_state,
)
from kursplaner.core.domain.plan_table import (
    COLUMN_INHALT,
    COLUMN_THEMA_AUSFALL,
    LessonYamlData,
    PlanTableData,
)
from kursplaner.core.domain.unit_status import UNIT_ERROR_KEY
from kursplaner.core.domain.wiki_links import build_dataview_lesson_link, first_wiki_link, strip_wiki_link
from kursplaner.core.domain.yaml_registry import (
    LESSON_PARTIAL_SCHEMA,
    LESSON_SCHEMA,
    FrontmatterMissingError,
    FrontmatterUnclosedError,
    LessonHeadRepairRequired,
    body_after_frontmatter,
    parse_yaml_frontmatter,
    render_yaml_frontmatter,
)
from kursplaner.infrastructure.file_queries import STORAGE_FILE_QUERIES
from kursplaner.infrastructure.repositories.plan_table_markdown_io import (
    PLAN_DATE_RE,
    _parse_plan_metadata,
    load_last_plan_table,
    save_plan_table,
)
from kursplaner.infrastructure.storage import (
    atomic_write_text,
    ensure_dir,
    is_dir,
    is_file,
    list_entries,
    path_exists,
    read_text,
    real_path,
)

__all__ = [
    "PLAN_DATE_RE",
    "load_last_plan_table",
    "save_plan_table",
    "load_linked_lesson",
    "load_linked_lesson_yaml",
    "load_partial_lesson_frontmatter",
    "save_linked_lesson_yaml",
    "load_raw_linked_lesson_frontmatter",
    "create_linked_lesson_file",
    "new_lesson_path",
    "managed_lesson_stems",
    "sync_thema_ausfall_to_plan_row",
    "get_row_link_path",
    "validate_managed_markdown_yaml",
]


def _resolve_hours_link(plan_path: Path, content: str) -> Path | None:
    link = first_wiki_link(content)
    target = link[0] if link is not None else ""
    if not target:
        return None

    # Ziel ohne Endung: `.md`, dann `.ebw` (Blattwerk-Kurzentwurf), siehe `lesson_files`.
    candidate = resolve_lesson_file(plan_path.parent, target, STORAGE_FILE_QUERIES)
    if candidate is not None:
        return candidate

    target_lower = target.lower()
    managed_prefixes = tuple(f"{name.lower()}/" for name in managed_lesson_dir_names())
    if not target_lower.startswith(managed_prefixes):
        for dir_name in managed_lesson_dir_names():
            alt = resolve_lesson_file(plan_path.parent / dir_name, target, STORAGE_FILE_QUERIES)
            if alt is not None:
                return alt

    return None


def _parse_yaml_frontmatter(path: Path) -> tuple[dict[str, object], str]:
    text = read_text(path)
    return parse_yaml_frontmatter(text, LESSON_SCHEMA, source_label=str(path))


def validate_managed_markdown_yaml(base_dir: Path):
    if not is_dir(base_dir):
        raise RuntimeError(f"Unterrichtsordner fehlt oder ist ungültig: {base_dir}")

    children = (entry.path for entry in list_entries(base_dir))
    for child in sorted(children, key=lambda item: item.name.lower()):
        if not is_dir(child):
            continue

        plan_md = child / f"{child.name}.md"
        if not is_file(plan_md):
            raise RuntimeError(f"Fehlende Plan-Datei im Unterrichtsordner: {child}\nErwartet: {plan_md.name}")

        _parse_plan_metadata(plan_md)
        table = load_last_plan_table(plan_md)
        idx_inhalt = table.column_index_optional(COLUMN_INHALT)
        if idx_inhalt is None:
            continue

        checked_links: set[Path] = set()
        for row in table.rows:
            if idx_inhalt >= len(row):
                continue
            content = row[idx_inhalt].strip()
            if first_wiki_link(content) is None:
                continue
            link_path = _resolve_hours_link(plan_md, content)
            if not isinstance(link_path, Path):
                continue
            resolved = real_path(link_path)
            if resolved in checked_links:
                continue
            checked_links.add(resolved)
            _parse_yaml_frontmatter(link_path)


def _render_yaml_frontmatter(data: dict[str, object], *, blattwerk_marker: object = None) -> str:
    """Rendert die Lesson-Frontmatter mit Stundentyp-abhängiger Schlüsselauswahl.

    Dünner Wrapper um die zentrale `yaml_registry.render_yaml_frontmatter` —
    nur die Lesson-spezifische Policy (welche Keys, in welcher Reihenfolge)
    lebt hier, die Rendering-Mechanik selbst ist zentralisiert.

    Args:
        data: Lesson-YAML (wird kanonisiert).
        blattwerk_marker: Wert von ``document_type`` aus der Datei auf der
            Platte. Ist er ein nicht-leerer String, wird er als letzte Zeile
            unverändert durchgereicht, damit Blattwerk-Kurzentwürfe (``.ebw``)
            ihren Pflicht-Marker beim Speichern im Kursplaner behalten.
    """
    canonical = canonicalize_lesson_yaml(data)
    ordered_keys = list(allowed_keys_for_type(infer_stundentyp(canonical)))
    if isinstance(blattwerk_marker, str) and blattwerk_marker.strip():
        canonical[BLATTWERK_MARKER_KEY] = blattwerk_marker.strip()
        ordered_keys.append(BLATTWERK_MARKER_KEY)
    return render_yaml_frontmatter(ordered_keys, canonical)


def get_row_link_path(table: PlanTableData, row_index: int) -> Path | None:
    if row_index < 0 or row_index >= len(table.rows):
        return None

    idx_inhalt = table.column_index_optional(COLUMN_INHALT)
    if idx_inhalt is None:
        return None

    return _resolve_hours_link(table.markdown_path, table.rows[row_index][idx_inhalt])


def load_linked_lesson(path: Path) -> tuple[LessonYamlData, bool]:
    """Lädt und kanonisiert eine Stunden-Datei und meldet einen veralteten ``fehler``-Key.

    Args:
        path: Pfad zur Stunden-Datei.

    Returns:
        Die kanonisierten Daten (ohne ``fehler``) und ``True``, wenn das rohe
        Frontmatter noch `UNIT_ERROR_KEY` trägt, obwohl die Datei ladbar ist.

    Raises:
        OSError, UnicodeDecodeError, RuntimeError: wenn die Datei nicht ladbar ist.
    """
    data, _ = _parse_yaml_frontmatter(path)
    normalized = canonicalize_lesson_yaml(data, source_label=str(path))
    return LessonYamlData(lesson_path=path, data=normalized), UNIT_ERROR_KEY in data


def load_linked_lesson_yaml(path: Path) -> LessonYamlData:
    """Lädt und kanonisiert eine Stunden-Datei (siehe `load_linked_lesson`)."""
    return load_linked_lesson(path)[0]


def load_partial_lesson_frontmatter(path: Path) -> dict[str, object]:
    """Vorhandene Frontmatter-Keys ohne Pflichtfeld-Prüfung (`LESSON_PARTIAL_SCHEMA`).

    Returns:
        Das rohe Dict; ``{}`` ohne YAML-Kopf oder bei nicht geschlossenem Kopf.
    """
    return _partial_frontmatter(read_text(path), path)


def _partial_frontmatter(text: str, path: Path) -> dict[str, object]:
    """Lesbare Kopf-Felder von *text* ohne Pflichtfeld-Prüfung; ``{}`` ohne (geschlossenen) Kopf."""
    try:
        data, _ = parse_yaml_frontmatter(text, LESSON_PARTIAL_SCHEMA, source_label=str(path))
    except (FrontmatterMissingError, FrontmatterUnclosedError):
        return {}
    return data


def load_raw_linked_lesson_frontmatter(path: Path) -> dict[str, object]:
    """Liefert das geparste, aber nicht kanonisierte Frontmatter einer Stunden-Datei."""
    data, _ = _parse_yaml_frontmatter(path)
    return data


def save_linked_lesson_yaml(lesson: LessonYamlData, *, repair_oberthema: bool = False, repair_head: bool = False):
    """Schreibt das kanonisierte Frontmatter einer Stunden-Datei und erhält den Body.

    Setzt vor dem Schreiben zwei Schreib-Invarianten durch:

    * Oberthema (`ensure_oberthema_write_allowed`): ein ungültiger Plattenwert
      wird ohne ``repair_oberthema=True`` nie überschrieben.
    * Kopf (Entscheidung 39): ein ungültiger YAML-Kopf auf der Platte wird ohne
      ``repair_head=True`` nie ersetzt, sonst gingen seine Felder still verloren.
      Normale Schreibpfade erreichen eine solche Datei nicht (sie laden vorher
      über denselben Parser, der dann wirft); die Sperre hält auch den Fall fest,
      dass die Datei zwischen Laden und Speichern von außen kaputtging. Mit
      ``repair_head`` gelten die lesbaren Felder des alten Kopfs als Plattenwerte
      (Blattwerk-Marker, Oberthema-Prüfung).

    Der Body ist immer der Text nach einem vorhandenen YAML-Kopf
    (`body_after_frontmatter`), auch wenn dieser Kopf ungültig ist (z. B. nur
    ``fehler:`` oder fehlende Pflichtfelder). Früher galt bei unparsbarem Kopf
    der ganze Text als Body, und vor den alten Kopf kam ein zweiter.

    Raises:
        OberthemaRepairRequired: Wenn ein ungültiges Oberthema still ersetzt würde.
        LessonHeadRepairRequired: Wenn ein ungültiger Kopf ohne ``repair_head`` ersetzt würde.
    """
    body = ""
    on_disk_data: dict[str, object] = {}
    if path_exists(lesson.lesson_path):
        raw = read_text(lesson.lesson_path)
        body = body_after_frontmatter(raw)
        try:
            on_disk_data, _ = parse_yaml_frontmatter(raw, LESSON_SCHEMA, source_label=str(lesson.lesson_path))
        except RuntimeError as exc:
            if not repair_head:
                raise LessonHeadRepairRequired(
                    f"{lesson.lesson_path.name}: Der YAML-Kopf ist ungültig, die Datei bleibt unverändert.\n"
                    f"{exc}\nBitte zuerst „YAML-Kopf reparieren“ (Menü Aktion) ausführen."
                ) from exc
            on_disk_data = _partial_frontmatter(raw, lesson.lesson_path)

    normalized = canonicalize_lesson_yaml(lesson.data)
    ensure_oberthema_write_allowed(
        on_disk_data.get(OBERTHEMA_KEY),
        normalized.get(OBERTHEMA_KEY),
        repair=repair_oberthema,
    )
    frontmatter = _render_yaml_frontmatter(normalized, blattwerk_marker=on_disk_data.get(BLATTWERK_MARKER_KEY))
    atomic_write_text(lesson.lesson_path, frontmatter + body, encoding="utf-8")


def managed_lesson_stems(plan_dir: Path) -> set[str]:
    """Alle vergebenen Einheiten-Stems einer Planung – einzige Quelle für Namenskollisionen.

    Ein Wiki-Link ``[[stem]]`` wird über beide Einheitenordner
    (`managed_lesson_dir_names`: ``Einheiten/`` vor ``Alteinheiten/``) und beide
    Endungen (``.md`` vor ``.ebw``) aufgelöst. Zwei Dateien mit gleichem Stem
    teilen sich also einen Link, egal in welchem Ordner und mit welcher Endung
    sie liegen. Diese Menge nutzen `new_lesson_path` (neue Einheiten) und das
    Umbenennen (Port `LessonRepository.taken_lesson_stems`).

    Args:
        plan_dir: Ordner der Plan-Datei.

    Returns:
        Stems (ohne Endung) aller Stundendateien in beiden Einheitenordnern;
        fehlende Ordner tragen nichts bei.
    """
    stems: set[str] = set()
    for dir_name in managed_lesson_dir_names():
        stems |= lesson_stems(plan_dir / dir_name, STORAGE_FILE_QUERIES)
    return stems


def new_lesson_path(plan_dir: Path, suffix: str = ".md") -> Path:
    """Pfad für eine neue Einheit – **einzige** Stelle, die neue Einheiten-Dateinamen vergibt.

    Der Stem ist ein 6-stelliger Zufallscode aus ``[a-z0-9]`` (z. B. ``md38md``),
    eindeutig über beide Einheitenordner (``Einheiten/`` und ``Alteinheiten/``)
    und über beide Endungen (``.md``/``.ebw``: gleicher Stem = gleicher Link).
    Anlegen (`create_linked_lesson_file`) und Einfügen einer kopierten Einheit
    nutzen beide diese Funktion. Die Datei selbst wird nicht angelegt, nur das
    Einheitenverzeichnis.

    Args:
        plan_dir: Ordner der Plan-Datei.
        suffix: Endung der neuen Datei (``.md`` oder ``.ebw`` einer eingefügten Kopie).

    Returns:
        Kollisionsfreier Pfad im Einheitenverzeichnis.
    """
    stunden_dir = resolve_lesson_dir(plan_dir)
    ensure_dir(stunden_dir)
    return stunden_dir / f"{generate_random_lesson_stem(managed_lesson_stems(plan_dir))}{suffix}"


def create_linked_lesson_file(
    plan_table: PlanTableData,
    row_index: int,
    lesson_topic: str,
    default_hours: int,
    lesson_path: Path | None = None,
) -> Path:
    """Legt eine neue Stundendatei mit Zufallsstem an und verknüpft sie in der Plantabelle.

    Der Dateiname kommt aus `new_lesson_path` – oder ist *lesson_path*, wenn der
    Aufrufer ihn vorher dort geholt hat (damit Undo die neue Datei erfassen kann).

    Args:
        plan_table: Planungstabelle, in die der Link eingetragen wird.
        row_index: Index der Tabellenzeile, die den Link erhalten soll.
        lesson_topic: Fachlicher Stundenthemen-Titel (wird unverändert ins YAML
            geschrieben; leer bleibt leer, es gibt keinen Platzhalter).
        default_hours: Stundenzahl als Standardwert im YAML-Feld ``Dauer``.
        lesson_path: Vorab vergebener Pfad aus `new_lesson_path`; ``None`` vergibt einen.

    Returns:
        Pfad der neu angelegten Stundendatei.
    """
    candidate = lesson_path if lesson_path is not None else new_lesson_path(plan_table.markdown_path.parent)

    initial: dict[str, object] = {
        "Stundentyp": "Unterricht",
        "Dauer": str(default_hours),
        "Stundenthema": str(lesson_topic or "").strip(),
        "Oberthema": "",
        "Stundenziel": "",
        "Teilziele": [],
        "Kompetenzen": [],
        "Material": [],
    }
    lesson = LessonYamlData(lesson_path=candidate, data=initial)
    save_linked_lesson_yaml(lesson)

    idx_inhalt = plan_table.column_index_optional(COLUMN_INHALT)
    idx_thema_ausfall = plan_table.column_index_optional(COLUMN_THEMA_AUSFALL)
    if idx_inhalt is not None and 0 <= row_index < len(plan_table.rows):
        link_text = build_dataview_lesson_link(candidate.stem)
        if link_text:
            plan_table.rows[row_index][idx_inhalt] = link_text
    if idx_thema_ausfall is not None and 0 <= row_index < len(plan_table.rows):
        row = plan_table.rows[row_index]
        if idx_thema_ausfall < len(row):
            row[idx_thema_ausfall] = ""

    return candidate


def sync_thema_ausfall_to_plan_row(
    table: PlanTableData,
    row_index: int,
    yaml_data: dict[str, object],
    group_name: str,
) -> None:
    """Aktualisiert die Thema/Ausfall-Spalte einer Planzeile anhand der YAML-Stundendaten.

    Ermittelt aus ``Stundentyp`` und ``Oberthema`` im YAML-Dictionary den
    Inhalt der vierten Planungsspalte und schreibt ihn direkt in die Zeile.
    Die Persistenz liegt beim Aufrufer (dieser ruft anschließend
    :func:`save_plan_table` auf).

    Zuordnungsregeln:
    * Unterricht / Hospitation mit Oberthema → ``[[gruppe oberthema]]``
    * LZK mit Oberthema                      → ``LZK [[gruppe oberthema]]``
    * Ausfall                                → Feld unverändert lassen
    * Kein Oberthema                         → Feld leeren

    Args:
        table: Planungstabelle, deren Zeile aktualisiert wird.
        row_index: Index der zu aktualisierenden Zeile in ``table.rows``.
        yaml_data: Normalisiertes YAML-Dictionary der verlinkten Stundendatei,
            z. B. aus :func:`load_linked_lesson_yaml`.
        group_name: Lerngruppen-Bezeichnung; darf als Wiki-Link vorliegen
            (z. B. ``"[[li2]]"``) und wird automatisch bereinigt.

    Example::

        sync_thema_ausfall_to_plan_row(
            table,
            row_index=2,
            yaml_data={"Stundentyp": "Unterricht", "Oberthema": "Kodierung"},
            group_name="[[li2]]",
        )
        # → table.rows[2][3] == "[[li2 Kodierung]]"
    """
    if row_index < 0 or row_index >= len(table.rows):
        return
    idx_thema_ausfall = table.column_index_optional(COLUMN_THEMA_AUSFALL)
    if idx_thema_ausfall is None:
        return
    row = table.rows[row_index]
    if idx_thema_ausfall >= len(row):
        return

    stundentyp = str(yaml_data.get("Stundentyp", "Unterricht")).strip()
    oberthema_state = read_oberthema_state(yaml_data, group_name)
    oberthema = oberthema_state.primary
    group_plain = strip_wiki_link(str(group_name or "").strip())

    if stundentyp == "Ausfall":
        return
    if oberthema_state.is_invalid:
        # Ungültiges Oberthema: Planzelle nicht still leeren (Schreib-Invariante).
        return

    if not oberthema:
        row[idx_thema_ausfall] = ""
        return

    seq_stem = f"{group_plain} {oberthema}"
    if stundentyp == "LZK":
        row[idx_thema_ausfall] = f"LZK [[{seq_stem}]]"
    else:
        row[idx_thema_ausfall] = f"[[{seq_stem}]]"
