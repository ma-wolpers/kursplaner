"""Golden-Bytes und Lese-Toleranz von ``JsonSettingsDocument`` (Einstellungsdateien über ``bw_gui.files``).

Das Format muss byte-gleich zum früheren ``bw_libs.app_paths.atomic_write_json`` bleiben
(charakterisiert in ``tests/test_atomic_write_text.py``): UTF-8 ohne BOM, ``indent=2``,
``ensure_ascii=False``, kein abschließender Zeilenumbruch, LF.
"""

from __future__ import annotations

import pytest

from kursplaner.infrastructure.config.json_settings_document import JsonSettingsDocument


def test_save_writes_same_bytes_as_before(tmp_path):
    target = tmp_path / "neu" / "ui_preferences.json"

    JsonSettingsDocument(target).save({"theme": "forest", "größe": [1, 2], "leer": {}})

    assert target.read_bytes() == (
        '{\n  "theme": "forest",\n  "größe": [\n    1,\n    2\n  ],\n  "leer": {}\n}'.encode()
    )


def test_save_leaves_no_temp_file_behind(tmp_path):
    target = tmp_path / "paths.json"
    JsonSettingsDocument(target).save({"a": "b"})
    assert [path.name for path in tmp_path.iterdir()] == ["paths.json"]


@pytest.mark.parametrize(
    "content",
    [None, b"{kaputt", b"[1, 2]", b"\xff\xfe\x00", b""],
    ids=["fehlt", "kaputtes-json", "kein-objekt", "nicht-utf8", "leer"],
)
def test_load_falls_back_to_empty_object(tmp_path, content):
    target = tmp_path / "sub" / "ui_preferences.json"
    if content is not None:
        target.parent.mkdir()
        target.write_bytes(content)

    assert JsonSettingsDocument(target).load() == {}
    assert target.parent.exists() == (content is not None)  # Laden legt nichts an


def test_load_round_trips_saved_object(tmp_path):
    document = JsonSettingsDocument(tmp_path / "x.json")
    document.save({"zahl": 3, "text": "ä"})
    assert document.load() == {"zahl": 3, "text": "ä"}
