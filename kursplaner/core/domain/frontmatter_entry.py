"""Einen einzelnen skalaren Frontmatter-Key setzen oder entfernen, ohne den Rest anzufassen.

Der reguläre Speicherweg einer Einheit (`save_linked_lesson_yaml`) kanonisiert
und rendert das **ganze** Frontmatter neu. Für den Ladefehler-Key ``fehler``
(`unit_status.UNIT_ERROR_KEY`) taugt das nicht: Gerade eine Datei, die nicht
ladbar ist, darf nicht umgebaut werden, und bei unparsbarem Kopf würde der
reguläre Weg den ganzen alten Text als Body behalten und einen zweiten Kopf
davorsetzen. Dieses Modul ändert deshalb nur genau die eine Key-Zeile (samt
eingerückter Folgezeilen eines früheren Blockwerts) und lässt alle übrigen
Zeichen der Datei unverändert. Grenz-Erkennung über
`yaml_registry.split_frontmatter_block` (einzige Stelle dafür).
"""

from __future__ import annotations

from kursplaner.core.domain.yaml_registry import split_frontmatter_block
from kursplaner.core.domain.yaml_scalars import yaml_double_quote

_OPENING = "---\n"
_CLOSING = "\n---"


def _is_key_line(line: str, key: str) -> bool:
    """``True``, wenn *line* eine nicht eingerückte Zeile ``key:`` ist."""
    if not line or line[0] in " \t-":
        return False
    left, sep, _ = line.partition(":")
    return bool(sep) and left.strip() == key


def _without_key(lines: list[str], key: str) -> tuple[list[str], int | None]:
    """Entfernt die Key-Zeile und die eingerückten/Listen-Folgezeilen ihres Werts.

    Returns:
        Die übrigen Zeilen und die Position der ersten entfernten Key-Zeile
        (``None``, wenn der Key nicht vorkam) – dort wird ein neuer Wert
        eingesetzt, damit ein unveränderter Wert den Text nicht verschiebt.
    """
    kept: list[str] = []
    position: int | None = None
    skipping = False
    for line in lines:
        if _is_key_line(line, key):
            if position is None:
                position = len(kept)
            skipping = True
            continue
        if skipping and line and line[0] in " \t-":
            continue
        skipping = False
        kept.append(line)
    return kept, position


def set_frontmatter_scalar(raw_text: str, key: str, value: str | None) -> str | None:
    """Setzt ``key: "value"`` im Frontmatter bzw. entfernt den Key (``value=None``).

    * Kopf vorhanden: Eine bestehende Key-Zeile wird an ihrer Stelle ersetzt
      (bzw. entfernt); ein neuer Key kommt als letzte Zeile vor das
      schließende ``---``.
    * Kein Kopf: Bei einem Wert wird ein neuer Kopf nur mit diesem Key
      vorangestellt; ohne Wert bleibt der Text unverändert.
    * Kopf geöffnet, aber nicht geschlossen: nicht schreibbar (``None``), weil
      unklar ist, wo der Block endet.

    Args:
        raw_text: Vollständiger Dateitext (Zeilenenden ``\\n``).
        key: Zu setzender Key.
        value: Einzeiliger Wert oder ``None`` zum Entfernen.

    Returns:
        Der neue Dateitext (identisch, wenn sich nichts ändert) oder ``None``.

    Example::

        set_frontmatter_scalar("---\\nDauer: 2\\n---\\n\\nBody", "fehler", "kaputt")
        # -> '---\\nDauer: 2\\nfehler: "kaputt"\\n---\\n\\nBody'
    """
    new_line = None if value is None else f"{key}: {yaml_double_quote(value)}"
    head, rest = split_frontmatter_block(raw_text)
    if not head:
        if raw_text.splitlines()[:1] == ["---"] or raw_text.startswith(_OPENING):
            return None
        if new_line is None:
            return raw_text
        return f"{_OPENING}{new_line}\n---\n\n{raw_text}"
    inner = head[len(_OPENING) : len(head) - len(_CLOSING)]
    lines, position = _without_key(inner.split("\n") if inner else [], key)
    if new_line is not None:
        lines.insert(len(lines) if position is None else position, new_line)
    return f"{_OPENING}{chr(10).join(lines)}{_CLOSING}{rest}"
