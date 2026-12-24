"""Persistenz für schulweite Ausfall-Einträge (``schulweite_ausfaelle.json``).

Folgt dem Muster der Einstellungsdateien (flaches JSON, defensives Laden), aber in
eigener Datei, da diese Einträge wachsende strukturierte Fachdaten sind, keine
Einstellungen.

Speicherort bewusst außerhalb des Projekt-Repos (Standard ``~/.kursplaner``) und über
:meth:`FileSchoolWideCancellationsStore.change_location` frei wählbar; der gewählte Ort
steht in den UI-Einstellungen. Pfadauflösung und Migration leben vollständig hier;
Konsumenten kennen nur den Port ``SchoolWideCancellationsStore``. Dateizugriffe laufen
über ``infrastructure/storage`` (``bw_gui.files``, Prinzip F).
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

from kursplaner.core.config.ui_preferences_store import UiPreferencesStore
from kursplaner.core.domain.school_wide_cancellation import (
    CourseApplicationLedger,
    RowLocation,
    SchoolWideCancellationEntry,
    UnitMove,
    UnitReference,
)
from kursplaner.core.ports.storage_errors import StorageError
from kursplaner.infrastructure.config.json_settings_document import JsonSettingsDocument
from kursplaner.infrastructure.storage import (
    OnExisting,
    atomic_write_bytes,
    atomic_write_json,
    copy_file,
    delete_file,
    ensure_dir,
    file_entry,
    path_exists,
    read_bytes,
    real_path,
)

STORE_FILE = "schulweite_ausfaelle.json"


def default_store_path() -> Path:
    """Standardablage außerhalb des Projekt-Repos (nutzerspezifisch, kein Henne-Ei mit ``paths.json``)."""
    return Path.home() / ".kursplaner" / STORE_FILE


def _copy_verified(old_path: Path, new_path: Path) -> bool:
    """Kopiert *old_path* nach *new_path* (Ziel darf nicht existieren) und prüft die Größe."""
    ensure_dir(new_path.parent)
    copy_file(old_path, new_path, on_existing=OnExisting.REFUSE)
    old_entry, new_entry = file_entry(old_path), file_entry(new_path)
    return old_entry is not None and new_entry is not None and new_entry.size == old_entry.size


def _probe_writable(path: Path) -> None:
    """Prüft, ob an *path* geschrieben werden kann, ohne einen bestehenden Inhalt zu verändern."""
    if path_exists(path):
        read_bytes(path)
        return
    ensure_dir(path.parent)
    atomic_write_bytes(path, b"", on_existing=OnExisting.REFUSE)
    delete_file(path)


class FileSchoolWideCancellationsStore:
    """Schulweite Ausfälle als JSON-Datei; Speicherort aus den UI-Einstellungen."""

    def __init__(self, preferences: UiPreferencesStore, *, default_path: Path, legacy_path: Path) -> None:
        """Bindet den Store an die Einstellungen (Ort-Override) und seine Standard- und Altpfade.

        Args:
            preferences: Hält den frei gewählten Speicherort (leer = *default_path*).
            default_path: Standardablage, siehe :func:`default_store_path`.
            legacy_path: Früherer, fehlerhafter Standardort im Repo (``config/``); nur für
                die einmalige automatische Migration bestehender Installationen.
        """
        self._preferences = preferences
        self._default_path = default_path
        self._legacy_path = legacy_path

    def _migrate_legacy_default_if_needed(self) -> None:
        """Einmalige, automatische Migration vom fehlerhaften Alt-Standardort zum Standard.

        Kopiert nur, wenn am neuen Ort noch nichts liegt und am alten Ort etwas
        existiert; löscht die Altdatei ausschließlich nach verifiziertem
        Kopiererfolg (kein Datenverlust, kein dauerhaftes Nebeneinander).
        """
        if path_exists(self._default_path) or not path_exists(self._legacy_path):
            return
        if _copy_verified(self._legacy_path, self._default_path):
            delete_file(self._legacy_path)

    def _store_path(self) -> Path:
        """Der aktive Speicherort (Override oder Standard, nach eventueller Migration)."""
        override = self._preferences.load_school_wide_cancellations_path_override()
        if override:
            return Path(override).expanduser()
        self._migrate_legacy_default_if_needed()
        return self._default_path

    def location_override(self) -> str:
        """Der eingestellte Speicherort (leer = Standardort)."""
        return self._preferences.load_school_wide_cancellations_path_override()

    def change_location(self, new_value: str) -> None:
        """Ändert den Speicherort und migriert bestehende Daten dorthin (kopieren, dann bei Erfolg löschen).

        Ist das Ziel nicht beschreibbar oder die Migration nicht verifizierbar, wird
        der Override NICHT gespeichert - der bisherige, funktionierende Pfad bleibt
        aktiv, ein Fehler wird geworfen statt einen scheinbar erfolgreichen, aber
        kaputten Zustand zu persistieren.

        Args:
            new_value: Neuer absoluter Pfad, oder leerer String für den Standardort.

        Raises:
            RuntimeError: Der neue Ort ist nicht nutzbar.
        """
        old_path = self._store_path()
        new_value = new_value.strip()
        new_path = Path(new_value).expanduser() if new_value else self._default_path

        if real_path(new_path) == real_path(old_path):
            self._preferences.save_school_wide_cancellations_path_override(new_value)
            return

        migrated = False
        try:
            if path_exists(old_path) and not path_exists(new_path):
                if not _copy_verified(old_path, new_path):
                    raise RuntimeError(
                        f"Neuer Speicherort ist nicht nutzbar: Kopie nach {new_path} konnte nicht verifiziert werden."
                    )
                migrated = True
            else:
                _probe_writable(new_path)
        except StorageError as exc:
            raise RuntimeError(f"Neuer Speicherort ist nicht nutzbar: {exc}") from exc

        if migrated:
            delete_file(old_path)
        self._preferences.save_school_wide_cancellations_path_override(new_value)

    def load(self) -> list[SchoolWideCancellationEntry]:
        """Lädt alle persistierten schulweiten Ausfall-Einträge.

        Korrupte oder unlesbare Einzeleinträge werden übersprungen statt die
        gesamte Liste zu verwerfen.
        """
        raw_entries = JsonSettingsDocument(self._store_path()).load().get("entries")
        if not isinstance(raw_entries, list):
            return []
        entries: list[SchoolWideCancellationEntry] = []
        for raw_entry in raw_entries:
            if isinstance(raw_entry, dict):
                entry = _deserialize_entry(raw_entry)
                if entry is not None:
                    entries.append(entry)
        return entries

    def save(self, entries: list[SchoolWideCancellationEntry]) -> None:
        """Persistiert die vollständige Liste schulweiter Ausfall-Einträge.

        Raises:
            StorageError: Die Datei konnte nicht geschrieben werden.
        """
        payload: dict[str, object] = {"entries": [_serialize_entry(entry) for entry in entries]}
        atomic_write_json(self._store_path(), payload)


def _serialize_row_location(location: RowLocation | None) -> dict[str, object] | None:
    if location is None:
        return None
    return {"date": location.date, "position_in_date": location.position_in_date}


def _deserialize_row_location(raw: object) -> RowLocation | None:
    if not isinstance(raw, dict):
        return None
    raw_date = raw.get("date")
    date_value = str(raw_date) if isinstance(raw_date, str) and raw_date.strip() else None
    try:
        position = int(raw.get("position_in_date", 0))
    except (TypeError, ValueError):
        position = 0
    return RowLocation(date=date_value, position_in_date=position)


def _serialize_reference(reference: UnitReference | None) -> dict[str, object] | None:
    if reference is None:
        return None
    return {"kind": reference.kind, "value": reference.value}


def _deserialize_reference(raw: object) -> UnitReference | None:
    if not isinstance(raw, dict):
        return None
    kind = raw.get("kind")
    if kind not in ("link", "raw_text"):
        return None
    return UnitReference(kind=kind, value=str(raw.get("value", "")))


def _serialize_move(move: UnitMove) -> dict[str, object]:
    return {
        "source": _serialize_row_location(move.source),
        "reference": _serialize_reference(move.reference),
        "target": _serialize_row_location(move.target),
    }


def _deserialize_move(raw: dict[str, object]) -> UnitMove | None:
    source = _deserialize_row_location(raw.get("source"))
    if source is None:
        return None
    return UnitMove(
        source=source,
        reference=_deserialize_reference(raw.get("reference")),
        target=_deserialize_row_location(raw.get("target")),
    )


def _serialize_ledger(ledger: CourseApplicationLedger) -> dict[str, object]:
    return {"moves": [_serialize_move(move) for move in ledger.moves]}


def _deserialize_ledger(raw: dict[str, object]) -> CourseApplicationLedger:
    raw_moves = raw.get("moves")
    moves: list[UnitMove] = []
    if isinstance(raw_moves, list):
        for raw_move in raw_moves:
            if isinstance(raw_move, dict):
                move = _deserialize_move(raw_move)
                if move is not None:
                    moves.append(move)
    return CourseApplicationLedger(moves=tuple(moves))


def _serialize_entry(entry: SchoolWideCancellationEntry) -> dict[str, object]:
    return {
        "entry_id": entry.entry_id,
        "reason": entry.reason,
        "date_from": entry.date_from.isoformat(),
        "date_to": entry.date_to.isoformat(),
        "grade_levels": sorted(entry.grade_levels),
        "created_at": entry.created_at,
        "course_ledgers": {
            course_key: _serialize_ledger(ledger) for course_key, ledger in entry.course_ledgers.items()
        },
    }


def _deserialize_entry(raw: dict[str, object]) -> SchoolWideCancellationEntry | None:
    """Deserialisiert einen Eintrag; liefert `None` bei korrupten/unlesbaren Daten.

    Einzelne kaputte Eintraege werden vom Aufrufer uebersprungen statt die
    gesamte Liste zu verwerfen (defensives Laden, siehe `ui_preferences_store.py`).
    """
    try:
        entry_id = str(raw["entry_id"])
        reason = str(raw["reason"])
        date_from = date.fromisoformat(str(raw["date_from"]))
        date_to = date.fromisoformat(str(raw["date_to"]))
    except (KeyError, ValueError, TypeError):
        return None
    created_at = str(raw.get("created_at", ""))

    grade_levels_raw = raw.get("grade_levels", [])
    grade_levels = (
        frozenset(
            int(g) for g in grade_levels_raw if isinstance(g, (int, str)) and str(g).strip().lstrip("-").isdigit()
        )
        if isinstance(grade_levels_raw, list)
        else frozenset()
    )

    course_ledgers_raw = raw.get("course_ledgers", {})
    course_ledgers: dict[str, CourseApplicationLedger] = {}
    if isinstance(course_ledgers_raw, dict):
        for course_key, ledger_raw in course_ledgers_raw.items():
            if isinstance(ledger_raw, dict):
                course_ledgers[str(course_key)] = _deserialize_ledger(ledger_raw)

    return SchoolWideCancellationEntry(
        entry_id=entry_id,
        reason=reason,
        date_from=date_from,
        date_to=date_to,
        grade_levels=grade_levels,
        created_at=created_at,
        course_ledgers=course_ledgers,
    )
