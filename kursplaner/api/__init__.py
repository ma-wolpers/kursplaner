"""Public, Tk-free entry point of Kursplaner for other programs (Schulpilot).

Schulpilot (the hub that shows several apps in one window) imports exactly two
things from Kursplaner: this package (domain data, no Tk) and
``kursplaner.gui_module`` (``build_window``, the GUI entry for the module window,
following bw-gui's ``MODULE_HOST_CONTRACT.md``).
Everything else in ``kursplaner`` is internal and may change without notice.

Rules, enforced by ``tests/test_public_api.py``:

* importing ``kursplaner.api`` never loads ``tkinter``;
* nothing in Kursplaner imports ``schulpilot``: the hub depends on the apps,
  never the other way round, so Kursplaner keeps running on its own;
* a name is added here only when a Schulpilot bridge needs it (Stufe 4: the
  learning-group info), each with a docstring stating its contract. Like every
  other caller, a bridge goes through Kursplaner's use cases, never around them.
"""

from __future__ import annotations

from kursplaner.app_info import APP_INFO, AppInfo

__all__ = ["APP_INFO", "AppInfo"]
