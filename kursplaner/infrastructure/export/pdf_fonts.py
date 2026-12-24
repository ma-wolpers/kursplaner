"""Gemeinsame PDF-Schrift (DejaVu Sans) für alle reportlab-Renderer.

Die reportlab-Standardschrift Helvetica kennt nur WinAnsi: Zeichen wie
``→ ≤ α`` erscheinen dort als Kästchen. Alle PDF-Exporte (Sequenzplan,
Kompetenzhorizont, Achievement-Report) registrieren deshalb über dieses Modul
die im Repo gebündelte DejaVu Sans (Herkunft, Version, Prüfsummen und Lizenz:
``kursplaner/resources/fonts/SOURCE.md``) und verwenden ausschließlich die
hier gelieferten Schriftnamen.

Fehlt eine Schriftdatei, schlägt die Registrierung mit einer klaren
`RuntimeError` fehl — es gibt bewusst keinen stillen Rückfall auf Helvetica,
der Sonderzeichen unbemerkt zerstören würde.

``reportlab`` wird erst in `register_pdf_fonts` importiert, damit dieses Modul
wie die Renderer auch ohne installiertes ``reportlab`` importierbar bleibt
(Verfügbarkeitsprüfung in ``wiring.py``).

Die Schriftdateien liest das Modul über die Fassade (``read_resource_bytes``, gebündelte
Programmdateien, Prinzip F) und übergibt sie reportlab aus dem Speicher: kein Pfad,
kein offener Datei-Handle.
"""

from __future__ import annotations

import io
from collections.abc import Callable
from dataclasses import dataclass

from kursplaner.core.ports.storage_errors import StorageMissingError
from kursplaner.infrastructure.storage import read_resource_bytes

FONTS_RESOURCE_DIR = "fonts"
"""Unterordner der gebündelten Schriftdateien in ``kursplaner/resources``."""

FONT_FAMILY = "DejaVuSans"

FONT_FILES: dict[str, str] = {
    "DejaVuSans": "DejaVuSans.ttf",
    "DejaVuSans-Bold": "DejaVuSans-Bold.ttf",
    "DejaVuSans-Oblique": "DejaVuSans-Oblique.ttf",
    "DejaVuSans-BoldOblique": "DejaVuSans-BoldOblique.ttf",
}
"""Registrierter reportlab-Schriftname → Dateiname."""


@dataclass(frozen=True)
class PdfFonts:
    """Die von allen Renderern zu verwendenden reportlab-Schriftnamen.

    Attributes:
        regular: Normalschnitt.
        bold: Fettschnitt (auch für ``<b>`` im Paragraph-Markup).
        italic: Kursivschnitt (auch für ``<i>``).
        bold_italic: Fett-kursiv.
    """

    regular: str = "DejaVuSans"
    bold: str = "DejaVuSans-Bold"
    italic: str = "DejaVuSans-Oblique"
    bold_italic: str = "DejaVuSans-BoldOblique"


def _read_bundled_font(file_name: str) -> bytes:
    """Bytes der gebündelten Schriftdatei *file_name* (prozessweit gecacht)."""
    return read_resource_bytes(f"{FONTS_RESOURCE_DIR}/{file_name}")


def register_pdf_fonts(read_font: Callable[[str], bytes] = _read_bundled_font) -> PdfFonts:
    """Registriert DejaVu Sans (alle vier Schnitte) bei reportlab, idempotent.

    Registriert jede Schrift nur einmal pro Prozess und meldet die Familie per
    ``registerFontFamily`` an, damit ``<b>``/``<i>`` in Paragraph-Markup auf
    die DejaVu-Schnitte statt auf Helvetica abgebildet werden.

    Args:
        read_font: Liefert die Bytes einer Schriftdatei zu ihrem Dateinamen und wirft
            ``StorageMissingError``, wenn sie fehlt (für Tests austauschbar). Alle vier
            Dateien werden bei jedem Aufruf geprüft; die gebündelten sind gecacht.

    Returns:
        Die zu verwendenden Schriftnamen.

    Raises:
        RuntimeError: Wenn eine der Schriftdateien fehlt.

    Example::

        fonts = register_pdf_fonts()
        ParagraphStyle("X", fontName=fonts.regular)
    """
    font_bytes: dict[str, bytes] = {}
    missing: list[str] = []
    for font_name, file_name in FONT_FILES.items():
        try:
            font_bytes[font_name] = read_font(file_name)
        except StorageMissingError:
            missing.append(file_name)
    if missing:
        raise RuntimeError(
            f"PDF-Schriftdateien fehlen in kursplaner/resources/{FONTS_RESOURCE_DIR}: {', '.join(missing)}. "
            "Siehe kursplaner/resources/fonts/SOURCE.md zur Wiederherstellung."
        )

    from reportlab.pdfbase import pdfmetrics  # type: ignore[import-not-found]
    from reportlab.pdfbase.ttfonts import TTFont  # type: ignore[import-not-found]

    registered = set(pdfmetrics.getRegisteredFontNames())
    for font_name in FONT_FILES:
        if font_name not in registered:
            pdfmetrics.registerFont(TTFont(font_name, io.BytesIO(font_bytes[font_name])))

    fonts = PdfFonts()
    pdfmetrics.registerFontFamily(
        FONT_FAMILY,
        normal=fonts.regular,
        bold=fonts.bold,
        italic=fonts.italic,
        boldItalic=fonts.bold_italic,
    )
    return fonts
