from __future__ import annotations

from bw_gui.dialogs import FileDialogService, MessageDialogService, TextPromptDialogService

messagebox = MessageDialogService()
simpledialog = TextPromptDialogService()
filedialog = FileDialogService()

REPORTLAB_MISSING_MESSAGE = "PDF-Export benötigt das Paket 'reportlab', das in dieser Umgebung nicht installiert ist."
"""Einzige Fehlermeldung aller PDF-Exporte, wenn der Use Case ohne reportlab fehlt (``None``)."""

# Compatibility constants used by a few existing callsites.
NO = "no"
WARNING = "warning"
