"""Arbeitsbereich für gespeicherte Pfadwerte: relativ speichern, absolut auflösen.

``config/paths.json`` speichert Pfade relativ zum Arbeitsbereich (z. B. ``Vault/Kurse``),
damit dieselbe Datei auf Rechnern mit anderem Laufwerk oder Benutzerordner stimmt. Pfade
auf einem anderen Laufwerk als der Arbeitsbereich werden als ``__abs__/<laufwerk>/…``
gespeichert.

Den Arbeitsbereich ermittelt der Kern nie selbst: Die Startskripte (``app.py``,
``planer_cli.py``, ``tools/``) kennen den Programmordner und reichen ihn über die
Verdrahtung herein (Prinzip F: ``__file__`` nur im Bootstrap und in ``AssetRoot``).
Regel seit jeher: Arbeitsbereich = zwei Ebenen über dem Programmordner
(:meth:`WorkspacePaths.for_program_root`).
"""

from __future__ import annotations

from dataclasses import dataclass
from os.path import relpath
from pathlib import Path

ABSOLUTE_PREFIX = "__abs__/"
"""Kennung gespeicherter Pfade auf einem anderen Laufwerk als der Arbeitsbereich."""


@dataclass(frozen=True)
class WorkspacePaths:
    """Übersetzt zwischen gespeicherten (relativen) und aufgelösten (absoluten) Pfaden.

    Attributes:
        root: Der Arbeitsbereich, auf den sich relative Werte beziehen.
    """

    root: Path

    @classmethod
    def for_program_root(cls, program_root: Path) -> WorkspacePaths:
        """Arbeitsbereich eines Programmordners: zwei Ebenen darüber.

        Args:
            program_root: Ordner des Kursplaner-Programms (enthält ``kursplaner/`` und ``config/``).

        Example:
            ``<Code>/kursplaner`` → Arbeitsbereich ist der Ordner über ``<Code>``.
        """
        return cls(program_root.parents[1])

    def resolve(self, raw: str | Path) -> Path:
        """Löst einen gespeicherten oder eingegebenen Pfadwert absolut auf.

        Relative Werte beziehen sich auf :attr:`root`, ``__abs__/<laufwerk>/…`` auf das
        genannte Laufwerk. Ein leerer Wert ergibt :attr:`root` selbst; Aufrufer prüfen
        „nicht eingestellt“ deshalb am Rohwert (siehe ``path_store.validate_paths``).
        """
        raw_text = str(raw).strip()
        if raw_text.startswith(ABSOLUTE_PREFIX):
            parts = [part for part in raw_text.split("/") if part]
            if len(parts) >= 2:
                drive = parts[1]
                tail_parts = parts[2:]
                if len(drive) == 1 and drive.isalpha():
                    if tail_parts:
                        return Path(f"{drive.upper()}:/", *tail_parts).expanduser().resolve()
                    return Path(f"{drive.upper()}:/").expanduser().resolve()

        path = Path(raw_text).expanduser()
        if not path.is_absolute():
            path = self.root / path
        return path.resolve()

    def serialize(self, path: Path) -> str:
        """Speicherform eines Pfads: relativ zu :attr:`root`, sonst ``__abs__/<laufwerk>/…``."""
        resolved = path.expanduser().resolve()
        try:
            return Path(relpath(resolved, self.root)).as_posix()
        except ValueError:
            drive = resolved.drive.rstrip(":").lower()
            tail_parts = list(resolved.parts)
            if resolved.drive:
                tail_parts = tail_parts[1:]
            if tail_parts and tail_parts[0] in {"\\", "/"}:
                tail_parts = tail_parts[1:]
            if len(drive) == 1 and drive.isalpha():
                if tail_parts:
                    return f"{ABSOLUTE_PREFIX}{drive}/" + "/".join(tail_parts)
                return f"{ABSOLUTE_PREFIX}{drive}"
            return resolved.as_posix().lstrip("/")

    def normalize(self, raw: str) -> str:
        """Speicherform eines eingegebenen Werts; leer bleibt leer (= nicht eingestellt)."""
        value = raw.strip()
        if not value:
            return ""
        return self.serialize(self.resolve(value))
