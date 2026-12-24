"""Public, Tk-free entry point of Kursplaner for other programs (Schulpilot).

Schulpilot (the hub that shows several apps in one window) imports exactly two
things from Kursplaner: this package (domain data, no Tk) and, from Schulpilot
Stufe 1 on, ``kursplaner.gui_module`` (the GUI entry for the module window; its
shape follows bw-gui's ModuleHost contract, which is written before that code).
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
