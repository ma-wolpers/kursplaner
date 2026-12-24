"""Erfolgsmeldung eines Exports: eine Form für Hinweise in allen Export-Abläufen.

Hinweise sind fachliche Anmerkungen des Ablaufs (z. B. leere Leitkompetenzen)
und die des Exports selbst (`PublishedExport.notices`: unter anderem Namen
gespeichert, PDF ließ sich danach nicht öffnen). Mit Hinweisen wird die Meldung
als Warnung gezeigt, sonst als Info.
"""

from __future__ import annotations

from collections.abc import Iterable

from kursplaner.adapters.gui.dialog_services import messagebox


def message_with_notes(text: str, notes: Iterable[str]) -> tuple[str, bool]:
    """Hängt Hinweise als Liste an *text* an.

    Args:
        text: Erfolgstext.
        notes: Hinweise; leere Einträge werden übergangen.

    Returns:
        ``(Meldungstext, ist_warnung)``; ohne Hinweise unverändert und ``False``.
    """
    entries = [note for note in notes if note]
    if not entries:
        return text, False
    return text + "\n\nHinweis:\n- " + "\n- ".join(entries), True


def show_export_success(title: str, text: str, notes: Iterable[str], *, parent) -> None:
    """Zeigt die Erfolgsmeldung; mit Hinweisen als Warnung.

    Args:
        title: Fenstertitel.
        text: Erfolgstext (mit dem tatsächlich geschriebenen Pfad).
        notes: Hinweise des Ablaufs und des Exports.
        parent: Elternfenster.
    """
    message, is_warning = message_with_notes(text, notes)
    if is_warning:
        messagebox.showwarning(title, message, parent=parent)
    else:
        messagebox.showinfo(title, message, parent=parent)
