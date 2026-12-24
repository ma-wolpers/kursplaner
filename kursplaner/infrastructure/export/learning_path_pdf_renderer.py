"""PDF-Renderer der Lernstrecke (A4 hoch, genau eine Seite).

Aufbau von oben nach unten: ein hellgrau hinterlegter Zielkasten, der wie eine
vergrößerte Station (`HEADER_SCALE`) aufgebaut ist: Thema der Sequenz als
Überschrift, Sequenzziel, Leitkompetenzen. Links läuft ein dicker Pfeil vom
unteren Rand bis direkt unter den Zielkasten. Je Einheit kreuzt ihn eine
Markierung wie auf einem Zahlenstrahl: links davon das Datum (rechtsbündig),
rechts der Textblock der Stunde. Die erste Stunde steht unten, die letzte direkt
unter dem Ziel.

Kopf und Stationen teilen einen Textblock-Aufbau (`_block_styles`,
`_block_paragraphs`): Thema fett, Ziel mit `GOAL_SYMBOL`, jede Kompetenz mit
`COMPETENCY_SYMBOL` in Grau, aber so groß wie das Ziel. Unterschieden wird über
Schnitt und Symbol, nicht über nach unten abnehmende Größe (Probevariante D,
Entscheidung der Nutzerin 2026-11-30).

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

import io
from collections.abc import Sequence
from dataclasses import dataclass

from kursplaner.core.ports.sequence_export import ExportCell
from kursplaner.core.usecases.export_learning_path_usecase import LearningPathDocument, LearningPathStation
from kursplaner.infrastructure.export.pdf_fonts import register_pdf_fonts
from kursplaner.infrastructure.export.topic_units_pdf_renderer import cell_markup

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

HEADER_SCALE = 1.55
"""Größe des Zielkastens relativ zu einer Station: gleicher Aufbau, nur größer."""

GOAL_SYMBOL = "◎"
"""Symbol vor jedem Ziel (Sequenz- und Stundenziel)."""

COMPETENCY_SYMBOL = "◆"
"""Symbol vor jeder Kompetenz (Leitkompetenzen und vorrangige Kompetenz)."""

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
_STATION_SIZES = {"topic": 11.5, "goal": 10.5, "competency": 10.5, "date": 10.0}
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


@dataclass(frozen=True)
class _PathGeometry:
    """Waagerechte Lage von Pfeil und Textspalte sowie die Unterkante des Stationsbereichs."""

    arrow_x: float
    text_x: float
    text_width: float
    region_bottom: float


def _block_height(block: Sequence[Paragraph], width: float) -> float:
    """Höhe eines Textblocks inkl. der Absatzabstände (``spaceBefore`` ab dem zweiten Absatz).

    Args:
        block: Absätze von oben nach unten.
        width: Satzbreite.

    Returns:
        Gesamthöhe in pt.
    """
    return sum(p.wrap(width, 10_000)[1] + (p.style.spaceBefore if i else 0) for i, p in enumerate(block))


def _draw_block(canvas: Canvas, block: Sequence[Paragraph], x: float, top: float, width: float) -> None:
    """Setzt einen Textblock mit Oberkante *top* (gleiche Abstände wie `_block_height`).

    Args:
        canvas: Ziel-Canvas.
        block: Absätze von oben nach unten.
        x: Linke Kante.
        top: Oberkante.
        width: Satzbreite.
    """
    cursor = top
    for index, paragraph in enumerate(block):
        cursor -= paragraph.wrap(width, 10_000)[1] + (paragraph.style.spaceBefore if index else 0)
        paragraph.drawOn(canvas, x, cursor)


class LearningPathPdfRenderer:
    """Rendert die Lernstrecke als einseitiges A4-PDF im Hochformat."""

    export_kind = "pdf"
    """Inhaltsart für `ExportPublisher`."""

    def __init__(self):
        """Registriert die gebündelte Schrift."""
        self._fonts = register_pdf_fonts()

    def _block_styles(self, scale: float) -> dict[str, ParagraphStyle]:
        """Absatzformate eines Textblocks (Station oder Kopf) für eine Größenstufe.

        Kopf und Stationen nutzen dieselben Formate – der Kopf mit
        `HEADER_SCALE`, die Stationen mit einer Stufe aus `FONT_SCALES` –, damit
        Thema, Ziel und Kompetenz überall gleich aussehen. Unterschieden werden
        sie über Schnitt und Symbol statt über abnehmende Größe (Entscheidung
        der Nutzerin 2026-11-30, Probevariante D): Thema fett, Ziel mit
        `GOAL_SYMBOL`, Kompetenz mit `COMPETENCY_SYMBOL` in Grau, aber so groß
        wie das Ziel. Die Symbole hängen links aus, Folgezeilen fluchten mit dem Text.

        Args:
            scale: Faktor auf `_STATION_SIZES`.

        Returns:
            Formate ``topic``, ``goal`` und ``competency``.
        """
        sizes = {key: size * scale for key, size in _STATION_SIZES.items()}
        bullet = {"leftIndent": 14 * scale, "bulletIndent": 0, "bulletFontName": self._fonts.regular}

        def style(name: str, key: str, font: str, color: str = _INK, **extra) -> ParagraphStyle:
            return ParagraphStyle(
                name,
                fontName=font,
                fontSize=sizes[key],
                leading=sizes[key] * 1.25,
                textColor=colors.HexColor(color),
                spaceBefore=2 * scale if key != "topic" else 0,
                **extra,
            )

        return {
            "topic": style("LpTopic", "topic", self._fonts.bold),
            "goal": style(
                "LpGoal",
                "goal",
                self._fonts.regular,
                bulletText=GOAL_SYMBOL,
                bulletFontSize=sizes["goal"] * 0.95,
                **bullet,
            ),
            "competency": style(
                "LpFocus",
                "competency",
                self._fonts.regular,
                _MUTED,
                bulletText=COMPETENCY_SYMBOL,
                bulletFontSize=sizes["competency"] * 0.95,
                bulletColor=colors.HexColor(_MUTED),
                **bullet,
            ),
        }

    @staticmethod
    def _block_paragraphs(
        topic: ExportCell, goal: ExportCell, competencies: ExportCell, styles: dict[str, ParagraphStyle]
    ) -> list[Paragraph]:
        """Absätze eines Blocks (Thema, Ziel, Kompetenzen); leere Ziel-/Kompetenzteile entfallen.

        Ein Thema ohne Text wird als leere Zeile gesetzt, damit eine Markierung
        immer eine erste Zeile hat, an der sie ausgerichtet ist. Das Ziel ist
        ein Absatz (mehrzeilige Ziele bleiben ein Ziel mit einem Symbol); jede
        Kompetenz ist ein eigener Absatz mit eigenem Symbol.

        Args:
            topic: Themenzeilen.
            goal: Zielzeilen.
            competencies: Kompetenzen, je Eintrag eine.
            styles: Formate aus `_block_styles`.

        Returns:
            Die Absätze von oben nach unten.
        """
        paragraphs = [Paragraph(cell_markup(topic) or "&nbsp;", styles["topic"])]
        if goal:
            paragraphs.append(Paragraph(cell_markup(goal), styles["goal"]))
        paragraphs.extend(Paragraph(cell_markup((entry,)), styles["competency"]) for entry in competencies)
        return paragraphs

    def _draw_header(self, canvas: Canvas, document: LearningPathDocument, page_w: float, page_h: float) -> float:
        """Zeichnet den Zielkasten (Thema, Sequenzziel, Leitkompetenzen) und liefert seine Unterkante.

        Der Kasten ist wie eine Station aufgebaut, nur in `HEADER_SCALE`.

        Args:
            canvas: Ziel-Canvas.
            document: Renderdaten.
            page_w: Seitenbreite.
            page_h: Seitenhöhe.

        Returns:
            y-Koordinate der Kastenunterkante (Spitze des Pfeils).
        """
        width = page_w - 2 * _MARGIN_X
        block = self._block_paragraphs(
            (document.sequence_topic,),
            document.goal,
            document.goal_competencies,
            self._block_styles(HEADER_SCALE),
        )
        inner_width = width - 2 * _BOX_PADDING
        box_h = _block_height(block, inner_width) + 2 * _BOX_PADDING
        box_bottom = page_h - _MARGIN_TOP - box_h
        canvas.setFillColor(colors.HexColor(_BOX_FILL))
        canvas.setStrokeColor(colors.HexColor(_BOX_STROKE))
        canvas.setLineWidth(0.8)
        canvas.roundRect(_MARGIN_X, box_bottom, width, box_h, 6, stroke=1, fill=1)
        _draw_block(canvas, block, _MARGIN_X + _BOX_PADDING, box_bottom + box_h - _BOX_PADDING, inner_width)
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
            styles = self._block_styles(scale)
            blocks = [
                self._block_paragraphs(station.topic, station.goal, station.competencies, styles)
                for station in stations
            ]
            heights = [_block_height(block, text_width) for block in blocks]
            tops = station_tops(heights, available, _MIN_GAP * scale)
            if tops is not None:
                return scale, blocks, tops
        raise RuntimeError(
            f"Die Lernstrecke passt auch mit der kleinsten Schrift nicht auf eine Seite ({len(stations)} Stunden). "
            "Bitte Stundenthemen oder -ziele kürzen oder den Sequenzplan exportieren."
        )

    def _draw_station(
        self,
        canvas: Canvas,
        geometry: _PathGeometry,
        station: LearningPathStation,
        block: list[Paragraph],
        top: float,
        scale: float,
    ) -> None:
        """Zeichnet eine Station: Markierung am Pfeil, Datum links, Textblock rechts.

        Args:
            canvas: Ziel-Canvas.
            geometry: Lage von Pfeil und Textspalte.
            station: Markierungsdaten.
            block: Absätze aus `_layout_stations`.
            top: Oberkante der Station (absolute y-Koordinate).
            scale: Gewählte Schriftstufe.
        """
        tick_y = top - block[0].style.leading / 2 - 1
        canvas.setStrokeColor(colors.HexColor(_INK))
        canvas.setLineWidth(1.6)
        canvas.line(geometry.arrow_x - _TICK_LEFT, tick_y, geometry.arrow_x + _TICK_RIGHT, tick_y)
        self._draw_date(canvas, geometry, station.date_text, tick_y, scale)
        _draw_block(canvas, block, geometry.text_x, top, geometry.text_width)

    def _draw_date(self, canvas: Canvas, geometry: _PathGeometry, text: str, tick_y: float, scale: float) -> None:
        """Setzt das Datum rechtsbündig links neben die Markierung.

        Args:
            canvas: Ziel-Canvas.
            geometry: Lage des Pfeils.
            text: Datumstext.
            tick_y: Höhe der Markierung.
            scale: Gewählte Schriftstufe.
        """
        size = _STATION_SIZES["date"] * scale
        canvas.setFillColor(colors.HexColor(_INK))
        canvas.setFont(self._fonts.regular, size)
        canvas.drawRightString(geometry.arrow_x - _TICK_LEFT - 4, tick_y - size * 0.35, text)

    def render(self, document: LearningPathDocument) -> bytes:
        """Rendert die Lernstrecke als einseitiges PDF im Speicher (geschrieben wird über `ExportPublisher`).

        Args:
            document: Medienneutrale Renderdaten.

        Raises:
            RuntimeError: Wenn die Einheiten auch mit kleinster Schrift nicht passen.
        """
        page_w, page_h = A4
        date_width = stringWidth("00.00.00", self._fonts.regular, _STATION_SIZES["date"])
        arrow_x = _MARGIN_X + date_width + _TICK_LEFT + 6
        text_x = arrow_x + _TEXT_GAP
        geometry = _PathGeometry(arrow_x, text_x, page_w - _MARGIN_X - text_x, _MARGIN_BOTTOM + 8)

        buffer = io.BytesIO()
        canvas = Canvas(buffer, pagesize=A4, initialFontName=self._fonts.regular)
        canvas.setTitle(f"{document.document_title} – {document.sequence_topic}")
        canvas.setAuthor("kursplaner")

        tip = self._draw_header(canvas, document, page_w, page_h) - 3
        region_top = tip - _HEAD_HEIGHT - 10
        scale, blocks, tops = self._layout_stations(
            document.stations, geometry.text_width, region_top - geometry.region_bottom
        )

        self._draw_arrow(canvas, arrow_x, _MARGIN_BOTTOM, tip)
        for station, block, top in zip(document.stations, blocks, tops):
            self._draw_station(canvas, geometry, station, block, geometry.region_bottom + top, scale)
        canvas.showPage()
        canvas.save()
        return buffer.getvalue()
