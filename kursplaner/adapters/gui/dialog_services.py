from __future__ import annotations

from bw_gui.dialogs import (
    ChoiceDialogService,
    ChoiceOption,
    FileDialogService,
    MessageDialogService,
    TextPromptDialogService,
)

messagebox = MessageDialogService()
simpledialog = TextPromptDialogService()
filedialog = FileDialogService()
choicedialog = ChoiceDialogService()
"""Knopf-Auswahldialog (bw-gui `askchoice`); Optionen als `ChoiceOption`."""

REPORTLAB_MISSING_MESSAGE = "PDF-Export benötigt das Paket 'reportlab', das in dieser Umgebung nicht installiert ist."
"""Einzige Fehlermeldung aller PDF-Exporte, wenn der Use Case ohne reportlab fehlt (``None``)."""

# Compatibility constants used by a few existing callsites.
NO = "no"
WARNING = "warning"

__all__ = [
    "NO",
    "REPORTLAB_MISSING_MESSAGE",
    "WARNING",
    "ChoiceOption",
    "choicedialog",
    "filedialog",
    "messagebox",
    "simpledialog",
]
