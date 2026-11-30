"""PDF-Renderer der Lernstrecke (A4 hoch, genau eine Seite).

Aufbau von oben nach unten: Thema der Sequenz klein und grau, darunter ein
hellgrau hinterlegter Zielkasten mit dem Sequenzziel (groß, fett) und den
Leitkompetenzen (kleiner, grau). Links läuft ein dicker Pfeil vom unteren Rand
bis direkt unter den Zielkasten. Je Einheit kreuzt ihn eine Markierung wie auf
einem Zahlenstrahl: links davon das Datum (rechtsbündig), rechts Stundenthema
(fett), Stundenziel und vorrangige Kompetenz (kleiner, grau). Die erste Stunde
steht unten, die letzte direkt unter dem Ziel.

Platzverteilung: `station_tops` setzt die Markierungen in gleichen Abständen,
solange jede Einheit in ihren Abschnitt passt, sonst nach Textmenge. Passt auch
das nicht, verkleinert der Renderer die Schrift der Einheiten schrittweise
(`FONT_SCALES`). GRENZE: Passt die Lernstrecke auch mit der kleinsten Stufe
nicht auf eine Seite, bricht der Export mit `RuntimeError` ab – es gibt bewusst
keinen Seitenumbruch (Entscheidung der Nutzerin 2026-11-30: immer eine Seite).

Benutzertext läuft wie im Sequenzplan über `topic_units_pdf_renderer.pdf_text`
bzw. `cell_markup` (Wiki-Links aufgelöst, XML-escaped); Schrift ausschließlich
aus `pdf_fonts.register_pdf_fonts` (ARCHITEKTUR_KERN §35).
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from kursplaner.core.usecases.export_learning_path_usecase import LearningPathDocument, LearningPathStation
from kursplaner.infrastructure.export.pdf_fonts import register_pdf_fonts
from kursplaner.infrastructure.export.topic_units_pdf_renderer import cell_markup, pdf_text

try:
    from reportlab.lib import colors  # type: ignore[import-not-found]
    from reportlab.lib.pagesizes import A4  # type: ignore[import-not-found]
    from reportlab.lib.styles import ParagraphStyle  # type: ignore[import-not-found]
    from reportlab.pdfbase.pdfmetrics import stringWidth  # type: ignore[import-not-found]
    from reportlab.pdfgen.canvas import Canvas  # type: ignore[import-not-found]
    from reportlab.platypus import Paragraph  # type: ignore[import-not-found]

    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False
"""Wie beim Sequenzplan: ohne `reportlab` importierbar, aber nicht instanziierbar;
die Verfügbarkeitsprüfung liegt bei `wiring.py`."""

FONT_SCALES: tuple[float, ...] = (1.0, 0.95, 0.9, 0.85, 0.8, 0.75, 0.7, 0.65)
"""Schriftstufen der Einheiten (Faktor auf `_STATION_SIZES`); die letzte ist die Mindestgröße."""

_MARGIN_X = 40.0
_MARGIN_TOP = 40.0
_MARGIN_BOTTOM = 36.0
_ARROW_WIDTH = 7.0
_HEAD_WIDTH = 24.0
_HEAD_HEIGHT = 22.0
_TICK_LEFT = 9.0
_TICK_RIGHT = 13.0
_TEXT_GAP = 22.0
_BOX_PADDING = 10.0
_MIN_GAP = 6.0
_STATION_SIZES = {"topic": 11.5, "goal": 10.5, "competency": 9.0, "date": 10.0}
_INK = "#222222"
_ARROW_COLOR = "#4A4A4A"
_MUTED = "#666666"
_BOX_FILL = "#F0F0F0"
_BOX_STROKE = "#9A9A9A"


def station_tops(heights: Sequence[float], available: float, min_gap: float) -> list[float] | None:
    """Verteilt die Einheiten über die Pfeilhöhe; liefert die Oberkante jeder Einheit.

    Werte zählen von der Unterkante des verfügbaren Bereichs nach oben, in
    Reihenfolge von *heights* (erste Einheit = unterste). Zwei Stufen:

    1. **Gleichmäßig (Zahlenstrahl):** Jede Einheit bekommt einen gleich hohen
       Abschnitt ``available / n``, die Oberkanten (und damit die Markierungen)
       liegen in gleichen Abständen – sofern die höchste Einheit plus
       *min_gap* in einen Abschnitt passt.
    2. **Nach Textmenge:** Sonst wird der freie Platz gleichmäßig als Abstand
       unter jede Einheit verteilt, sofern jeder Abstand mindestens *min_gap* ist.

    Args:
        heights: Höhe jeder Einheit (Textblock) in pt.
        available: Höhe des Bereichs am Pfeil in pt.
        min_gap: Mindestabstand unter jeder Einheit in pt.

    Returns:
        Die Oberkanten, oder ``None``, wenn die Einheiten nicht hineinpassen.

    Example::

        station_tops([20, 20], available=100, min_gap=5)   # -> [50.0, 100.0]
        station_tops([70, 10], available=100, min_gap=5)   # -> [80.0, 100.0]
        station_tops([70, 40], available=100, min_gap=5)   # -> None
    """
    count = len(heights)
    if count == 0:
        return []
    slot = available / count
    if max(heights) + min_gap <= slot:
        return [slot * (index + 1) for index in range(count)]
    gap = (available - sum(heights)) / count
    if gap < min_gap:
        return None
    tops: list[float] = []
    cursor = 0.0
    for height in heights:
        cursor += gap + height
        tops.append(cursor)
    return tops


class LearningPathPdfRenderer:
    """Rendert die Lernstrecke als einseitiges A4-PDF im Hochformat."""

    def __init__(self):
        """Registriert die gebündelte Schrift und baut die festen Kopf-Absatzformate."""
        self._fonts = register_pdf_fonts()
        regular, bold = self._fonts.regular, self._fonts.bold
        muted = colors.HexColor(_MUTED)
        self._topic_style = ParagraphStyle("LpTopic", fontName=regular, fontSize=11, leading=14, textColor=muted)
        self._goal_style = ParagraphStyle("LpGoal", fontName=bold, fontSize=16, leading=20)
        self._goal_focus_style = ParagraphStyle(
            "LpGoalFocus", fontName=regular, fontSize=10.5, leading=13.5, textColor=muted, spaceBefore=4
        )

    def _station_styles(self, scale: float) -> dict[str, ParagraphStyle]:
        """Absatzformate einer Einheit für eine Schriftstufe.

        Args:
            scale: Faktor aus `FONT_SCALES`.

        Returns:
            Formate ``topic`` (fett), ``goal`` und ``competency`` (grau).
        """
        sizes = {key: size * scale for key, size in _STATION_SIZES.items()}
        return {
            "topic": ParagraphStyle(
                "LpStTopic", fontName=self._fonts.bold, fontSize=sizes["topic"], leading=sizes["topic"] * 1.22
            ),
            "goal": ParagraphStyle(
                "LpStGoal", fontName=self._fonts.regular, fontSize=sizes["goal"], leading=sizes["goal"] * 1.22
            ),
            "competency": ParagraphStyle(
                "LpStFocus",
                fontName=self._fonts.regular,
                fontSize=sizes["competency"],
                leading=sizes["competency"] * 1.22,
                textColor=colors.HexColor(_MUTED),
            ),
        }

    @staticmethod
    def _station_paragraphs(station: LearningPathStation, styles: dict[str, ParagraphStyle]) -> list[Paragraph]:
        """Absätze einer Einheit (Thema, Ziel, Kompetenz); leere Teile entfallen.

        Ein Thema ohne Text wird als leere Zeile gesetzt, damit die Markierung
        immer eine erste Zeile hat, an der sie ausgerichtet ist.

        Args:
            station: Markierungsdaten.
            styles: Formate aus `_station_styles`.

        Returns:
            Die Absätze von oben nach unten.
        """
        paragraphs = [Paragraph(cell_markup(station.topic) or "&nbsp;", styles["topic"])]
        for key, cell in (("goal", station.goal), ("competency", station.competencies)):
            if cell:
                paragraphs.append(Paragraph(cell_markup(cell), styles[key]))
        return paragraphs

    def _draw_header(self, canvas: Canvas, document: LearningPathDocument, page_w: float, page_h: float) -> float:
        """Zeichnet Thema und Zielkasten und liefert die Unterkante des Kastens.

        Args:
            canvas: Ziel-Canvas.
            document: Renderdaten.
            page_w: Seitenbreite.
            page_h: Seitenhöhe.

        Returns:
            y-Koordinate der Kastenunterkante (Spitze des Pfeils).
        """
        width = page_w - 2 * _MARGIN_X
        topic = Paragraph(pdf_text(document.sequence_topic), self._topic_style)
        _w, topic_h = topic.wrap(width, page_h)
        y = page_h - _MARGIN_TOP - topic_h
        topic.drawOn(canvas, _MARGIN_X, y)

        inner = [Paragraph(cell_markup(document.goal), self._goal_style)]
        if document.goal_competencies:
            inner.append(Paragraph(cell_markup(document.goal_competencies), self._goal_focus_style))
        inner_width = width - 2 * _BOX_PADDING
        heights = [paragraph.wrap(inner_width, page_h)[1] for paragraph in inner]
        spacing = sum(paragraph.style.spaceBefore for paragraph in inner[1:])
        box_h = sum(heights) + spacing + 2 * _BOX_PADDING
        box_bottom = y - 6 - box_h
        canvas.setFillColor(colors.HexColor(_BOX_FILL))
        canvas.setStrokeColor(colors.HexColor(_BOX_STROKE))
        canvas.setLineWidth(0.8)
        canvas.roundRect(_MARGIN_X, box_bottom, width, box_h, 6, stroke=1, fill=1)
        cursor = box_bottom + box_h - _BOX_PADDING
        for index, (paragraph, height) in enumerate(zip(inner, heights)):
            cursor -= height + (paragraph.style.spaceBefore if index else 0)
            paragraph.drawOn(canvas, _MARGIN_X + _BOX_PADDING, cursor)
        return box_bottom

    def _draw_arrow(self, canvas: Canvas, x: float, bottom: float, tip: float) -> None:
        """Zeichnet den Pfeil (Schaft + Dreiecksspitze) von *bottom* bis *tip*.

        Args:
            canvas: Ziel-Canvas.
            x: Mittelachse des Pfeils.
            bottom: Unteres Ende des Schafts.
            tip: y-Koordinate der Spitze.
        """
        canvas.setFillColor(colors.HexColor(_ARROW_COLOR))
        canvas.setStrokeColor(colors.HexColor(_ARROW_COLOR))
        canvas.rect(x - _ARROW_WIDTH / 2, bottom, _ARROW_WIDTH, tip - _HEAD_HEIGHT - bottom + 1, stroke=0, fill=1)
        path = canvas.beginPath()
        path.moveTo(x - _HEAD_WIDTH / 2, tip - _HEAD_HEIGHT)
        path.lineTo(x + _HEAD_WIDTH / 2, tip - _HEAD_HEIGHT)
        path.lineTo(x, tip)
        path.close()
        canvas.drawPath(path, stroke=0, fill=1)

    def _layout_stations(
        self, stations: Sequence[LearningPathStation], text_width: float, available: float
    ) -> tuple[float, list[list[Paragraph]], list[float]]:
        """Sucht die größte Schriftstufe, mit der alle Einheiten auf die Seite passen.

        Args:
            stations: Einheiten in chronologischer Reihenfolge.
            text_width: Breite der Textspalte rechts vom Pfeil.
            available: Höhe des Bereichs am Pfeil.

        Returns:
            ``(Stufe, Absätze je Einheit, Oberkanten aus station_tops)``.

        Raises:
            RuntimeError: GRENZE – auch die kleinste Stufe passt nicht.
        """
        for scale in FONT_SCALES:
            styles = self._station_styles(scale)
            blocks = [self._station_paragraphs(station, styles) for station in stations]
            heights = [sum(p.wrap(text_width, available)[1] for p in block) for block in blocks]
            tops = station_tops(heights, available, _MIN_GAP * scale)
            if tops is not None:
                return scale, blocks, tops
        raise RuntimeError(
            f"Die Lernstrecke passt auch mit der kleinsten Schrift nicht auf eine Seite ({len(stations)} Stunden). "
            "Bitte Stundenthemen oder -ziele kürzen oder den Sequenzplan exportieren."
        )

    def render(self, document: LearningPathDocument, output_path: Path) -> None:
        """Schreibt die Lernstrecke als einseitiges PDF.

        Args:
            document: Medienneutrale Renderdaten.
            output_path: Zieldatei (Elternordner werden angelegt).

        Raises:
            RuntimeError: Wenn die Einheiten auch mit kleinster Schrift nicht passen.
        """
        page_w, page_h = A4
        date_size_max = _STATION_SIZES["date"]
        date_width = stringWidth("00.00.00", self._fonts.regular, date_size_max)
        arrow_x = _MARGIN_X + date_width + _TICK_LEFT + 6
        text_x = arrow_x + _TEXT_GAP
        text_width = page_w - _MARGIN_X - text_x

        output_path.parent.mkdir(parents=True, exist_ok=True)
        canvas = Canvas(str(output_path), pagesize=A4, initialFontName=self._fonts.regular)
        canvas.setTitle(f"{document.document_title} – {document.sequence_topic}")
        canvas.setAuthor("kursplaner")

        tip = self._draw_header(canvas, document, page_w, page_h) - 3
        region_bottom = _MARGIN_BOTTOM + 8
        region_top = tip - _HEAD_HEIGHT - 10
        scale, blocks, tops = self._layout_stations(document.stations, text_width, region_top - region_bottom)

        self._draw_arrow(canvas, arrow_x, _MARGIN_BOTTOM, tip)
        date_size = date_size_max * scale
        for station, block, top in zip(document.stations, blocks, tops):
            cursor = region_bottom + top
            first_leading = block[0].style.leading
            tick_y = cursor - first_leading / 2 - 1
            canvas.setStrokeColor(colors.HexColor(_INK))
            canvas.setLineWidth(1.6)
            canvas.line(arrow_x - _TICK_LEFT, tick_y, arrow_x + _TICK_RIGHT, tick_y)
            canvas.setFillColor(colors.HexColor(_INK))
            canvas.setFont(self._fonts.regular, date_size)
            canvas.drawRightString(arrow_x - _TICK_LEFT - 4, tick_y - date_size * 0.35, station.date_text)
            for paragraph in block:
                cursor -= paragraph.wrap(text_width, page_h)[1]
                paragraph.drawOn(canvas, text_x, cursor)
        canvas.showPage()
        canvas.save()
