"""Public GUI entry of Kursplaner: the main window as a module of the Schulpilot window.

Besides ``kursplaner.api`` (Tk-free) this is the only module other programs may import
(hub model: Schulpilot imports the programs, never the other way round). It holds the
one composition root of the main window *without* the event loop, shared by the
standalone start (``adapters.gui.main_window.main``) and bw-gui's ``ModuleHost``
(``MODULE_HOST_CONTRACT.md``).

What happens once per process, or only for a window of its own, stays in ``main``
(contract invariant 4): the Windows process identity, the interactive path check before
the first window (it needs a Tk root of its own) and bringing the window to the front.
"""

from __future__ import annotations

import pathlib
from datetime import date

from kursplaner.adapters.bootstrap.wiring import AppDependencies, build_gui_dependencies, configure_file_layer
from kursplaner.adapters.gui.main_window import KursplanerApp

__all__ = ["PathSetupRequired", "build_window"]


class PathSetupRequired(RuntimeError):
    """The managed paths are incomplete; the German message names the issue and what to do."""


def build_window(program_root: pathlib.Path, *, dependencies: AppDependencies | None = None) -> KursplanerApp:
    """Build Kursplaner's main window: standalone a window of its own, inside a ``ModuleHost`` a module.

    Order: set up the file layer (the bw-gui app context; a module built by a host
    configures it while it is built), the dependencies, a path check, the start-up jobs
    on the plans (lesson folders by date, file relation registry), then the window and
    its deferred first steps (course selection, focus, daily course log).

    Args:
        program_root: Program folder (holds ``config/``), from the start script (Prinzip F).
        dependencies: Already built dependencies (``main`` builds them first for its
            interactive path check); default ``build_gui_dependencies(program_root)``.

    Returns:
        The window, not yet running (standalone: ``run()``; embedded: the host runs the loop).

    Raises:
        PathSetupRequired: A managed path is missing or invalid. Standalone ``main`` has
            fixed the paths interactively before, so only a module inside Schulpilot gets
            here; the host shows the message in the module's place. GRENZE: the paths are
            set up in Kursplaner started alone, not inside Schulpilot.
    """
    configure_file_layer()
    deps = dependencies or build_gui_dependencies(program_root)
    issue = deps.path_settings_usecase.first_issue(deps.path_settings_usecase.load_values())
    if issue is not None:
        raise PathSetupRequired(
            f"{issue.message}\n\nBitte den Kursplaner einmal allein starten und die Pfade einstellen."
        )
    _run_startup_jobs(deps)
    app = KursplanerApp(dependencies=deps)
    app.after(240, lambda: app.overview_controller.ensure_course_selected(prefer_first=True))
    app.after(260, app.lesson_tree.focus_set)
    app.after(320, lambda: _export_daily_course_log(deps))
    return app


def _managed_paths(deps: AppDependencies):
    """The managed paths from the stored path values."""
    return deps.path_settings_usecase.to_managed_paths(deps.path_settings_usecase.load_values())


def _run_startup_jobs(deps: AppDependencies) -> None:
    """Start-up jobs on the plans; failures are only logged, so the start never fails on them.

    * ``SyncLessonFoldersByDateUseCase``: past units move to ``Alteinheiten/``, units that
      slid back into the future return to ``Einheiten/``.
    * The file relation registry is rebuilt once to warm the persistent registry.
    """
    try:
        unterricht_dir = _managed_paths(deps).unterricht_dir
        for table in deps.plan_repo.load_plan_tables(unterricht_dir):
            deps.sync_lesson_folders_by_date_usecase.execute(table)
    except Exception as exc:
        print(f"Startup lesson folder sync failed: {exc}")
    try:
        deps.rebuild_file_relation_registry_usecase.execute(_managed_paths(deps).unterricht_dir)
    except Exception as exc:
        print(f"Startup relation registry rebuild failed: {exc}")


def _export_daily_course_log(deps: AppDependencies) -> None:
    """Export a JSON snapshot of all current courses once a day; failures are only logged."""
    today = date.today()
    if not deps.daily_log_state_usecase.should_log_for_day(today):
        return
    try:
        result = deps.daily_course_log_usecase.export_for_day(
            unterricht_dir=_managed_paths(deps).unterricht_dir,
            export_day=today,
        )
        if result.created:
            deps.daily_log_state_usecase.mark_logged(today)
    except Exception as exc:
        print(f"Daily course log export failed: {exc}")
