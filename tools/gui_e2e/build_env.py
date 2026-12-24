"""Baut eine isolierte Kursplaner-Kopie mit dem synthetischen Testkurs für sichtbare GUI-Tests.

Warum eine Kopie: `config/paths.json` liegt im Programmordner neben dem Code
und zeigt im Arbeits-Repo auf echte Kurse; der Start verschiebt außerdem
vergangene Einheiten (Archiv-Abgleich). Ein Fenstertest darf deshalb nie aus dem
Repo laufen. Die Kopie wird bei jedem Lauf frisch aus dem aktuellen Stand gebaut
(wenige Sekunden) und ist kein Teil des Repos – im Repo liegt nur, was sie
definiert: die Fixture (`fixture/`) und dieses Skript.

Inhalt der Umgebung (unter *target*):

* ``kursplaner/`` – Code-Kopie mit eigener ``config/paths.json``;
* ``bw-gui/src/`` – Kopie der GUI-Bibliothek (Geschwisterlage, `ensure_bw_gui_on_path`);
* ``Arbeitsbereich/…``, ``Kalender/`` – Kopie der Fixture plus die UB-Datei und
  UB-Übersicht in ``Arbeitsbereich/UBs``, die über das UB-Repository erzeugt
  werden (Format nur dort);
* ``appdata/`` – Ziel für ``APPDATA`` beim Start (eigene Einstellungen).
"""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
FIXTURE_DIR = Path(__file__).resolve().parent / "fixture"
DEFAULT_TARGET = Path(tempfile.gettempdir()) / "kursplaner_gui_e2e"
WORKSPACE_DIR = Path("Arbeitsbereich")
"""Arbeitsbereich der Umgebung (Kurse, Baukasten, UB-Ordner) relativ zu *target*."""
UB_DIR = WORKSPACE_DIR / "UBs"
"""UB-Ordner der Umgebung (Pfadfeld „UB-Ordner“) relativ zu *target*."""
COURSE_PLAN = WORKSPACE_DIR / "Unterricht" / "Testkurs 26-2" / "Testkurs 26-2.md"
"""Plandatei des Testkurses relativ zur Umgebung (einzige Angabe; der Treiber bekommt sie übergeben)."""

UB_STEM = "ub 27-01-21"
UB_UNIT_STEM = "aa0006"
_CODE_DIRS = ("kursplaner", "bw_libs", "assets")

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from bw_libs.shared_gui_core import ensure_bw_gui_on_path  # noqa: E402

BW_GUI_SRC = ensure_bw_gui_on_path()

from kursplaner.core.config.path_store import UB_DIR_KEY, PathValuesStore, WorkspacePaths  # noqa: E402
from kursplaner.core.usecases.ub_markdown_sections import new_ub_body  # noqa: E402
from kursplaner.core.usecases.ub_overview_builder import build_ub_overview_markdown  # noqa: E402
from kursplaner.infrastructure.config.json_settings_document import JsonSettingsDocument  # noqa: E402
from kursplaner.infrastructure.repositories.ub_repository import FileSystemUbRepository  # noqa: E402


def _copy_code(copy_root: Path, target: Path) -> None:
    """Kopiert den aktuellen Code und bw-gui in die Umgebung (ohne Caches und lokale Config)."""
    ignore = shutil.ignore_patterns("__pycache__", "*.pyc")
    for name in _CODE_DIRS:
        if (REPO_ROOT / name).is_dir():
            shutil.copytree(REPO_ROOT / name, copy_root / name, ignore=ignore)
    shutil.copy2(REPO_ROOT / "app.py", copy_root / "app.py")
    if BW_GUI_SRC is None:
        raise RuntimeError("bw-gui nicht gefunden (erwartet als Geschwisterordner des Repos).")
    shutil.copytree(BW_GUI_SRC, target / "bw-gui" / "src", ignore=ignore)


def _write_ub(copy_root: Path) -> None:
    """Legt die UB-Datei der UB-Einheit und die UB-Übersicht über das UB-Repository an.

    Das Repository liest den UB-Ordner aus der eben geschriebenen ``paths.json`` der
    Kopie, also genau so wie die App beim Start.
    """
    document = JsonSettingsDocument(copy_root / "config" / "paths.json")
    path_values = PathValuesStore(document, WorkspacePaths.for_program_root(copy_root))
    if not path_values.load_values().get(UB_DIR_KEY):
        raise RuntimeError("paths.json der Kopie hat keinen UB-Ordner.")
    ub_repo = FileSystemUbRepository(path_values)
    ub_repo.save_ub_markdown(
        ub_repo.ub_markdown_path(UB_STEM),
        {
            "Bereich": ["Mathematik"],
            "Langentwurf": False,
            "Beobachtungsschwerpunkt": "",
            "Einheit": f"[[{UB_UNIT_STEM}]]",
        },
        new_ub_body(""),
    )
    ub_repo.save_ub_overview(build_ub_overview_markdown(ub_repo))


def _write_paths(copy_root: Path, target: Path) -> None:
    """Schreibt die `paths.json` der Kopie: alles zeigt in die Umgebung."""
    workspace = target / WORKSPACE_DIR
    baukasten = workspace / "Baukasten"
    values = {
        "unterricht_dir": workspace / "Unterricht",
        "calendar_dir": target / "Kalender",
        "baukasten_dir": baukasten,
        "fachinhalte_dir": baukasten / "Fachinhalte",
        "fachdidaktik_dir": baukasten / "Fachdidaktik",
        "materialien_dir": baukasten / "Materialien",
        "kompetenz_manifest_path": copy_root
        / "kursplaner"
        / "resources"
        / "kompetenzkataloge"
        / "catalog_manifest.json",
        UB_DIR_KEY: target / UB_DIR,
    }
    config = copy_root / "config"
    config.mkdir(parents=True, exist_ok=True)
    payload = {key: str(path) for key, path in values.items()}
    (config / "paths.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def build(target: Path = DEFAULT_TARGET) -> Path:
    """Baut die Umgebung neu (eine vorhandene unter *target* wird ersetzt).

    Args:
        target: Zielordner; Standard ist ``<Temp>/kursplaner_gui_e2e``.

    Returns:
        Wurzel der Code-Kopie (dort liegt ``app.py``).
    """
    target = target.resolve()
    if target.exists():
        shutil.rmtree(target)
    copy_root = target / "kursplaner"
    _copy_code(copy_root, target)
    shutil.copytree(FIXTURE_DIR, target, dirs_exist_ok=True)
    (target / "Kalender" / ".gitkeep").unlink(missing_ok=True)
    _write_paths(copy_root, target)
    _write_ub(copy_root)
    (target / "appdata").mkdir()
    return copy_root


if __name__ == "__main__":
    root = build(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_TARGET)
    print(f"Umgebung gebaut: {root.parent}")
