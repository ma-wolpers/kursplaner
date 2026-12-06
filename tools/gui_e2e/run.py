"""Sichtbarer GUI-Test des Kursplaners: Umgebung frisch bauen und Treiber bzw. App starten.

Aufruf aus dem Repo (mit der Projekt-venv)::

    python tools/gui_e2e/run.py              # automatischer Lauf, Exit-Code 0 = alles bestanden
    python tools/gui_e2e/run.py --manual     # nur die App mit dem Testkurs starten, selbst klicken
    python tools/gui_e2e/run.py --target D   # Umgebung unter D statt <Temp>/kursplaner_gui_e2e

Das Fenster ist sichtbar; im automatischen Lauf schließt es sich nach dem
letzten Schritt selbst. Siehe ``README.md`` in diesem Ordner.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

from build_env import COURSE_PLAN, DEFAULT_TARGET, build

HERE = Path(__file__).resolve().parent


def main(argv: list[str] | None = None) -> int:
    """Baut die Umgebung und startet Treiber (Standard) oder App (``--manual``).

    Returns:
        Exit-Code des gestarteten Prozesses.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--manual", action="store_true", help="nur die App starten, kein automatischer Lauf")
    parser.add_argument("--target", type=Path, default=DEFAULT_TARGET, help="Zielordner der Umgebung")
    args = parser.parse_args(argv)

    copy_root = build(args.target)
    env = {**os.environ, "APPDATA": str(copy_root.parent / "appdata")}
    if args.manual:
        command = [sys.executable, str(copy_root / "app.py")]
    else:
        command = [sys.executable, str(HERE / "drive_gui.py"), str(copy_root), str(copy_root.parent / COURSE_PLAN)]
    print(f"Umgebung: {copy_root.parent}", flush=True)
    return subprocess.run(command, cwd=copy_root, env=env, check=False).returncode


if __name__ == "__main__":
    raise SystemExit(main())
