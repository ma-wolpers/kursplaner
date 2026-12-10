"""Charakterisierung von ``bw_libs/app_paths.py`` (Plan Schritt 4.0, Commit 0a).

Die fünf Kopien in Blattwerk, Korrektor, Kursplaner, Namenfit und Kartograph sind
byte-gleich (``test_consumer_bw_libs_in_sync.py`` in bw-gui); dieser Test steht
stellvertretend für alle. Er hält das **heutige** Verhalten fest, bevor es nach
``bw_gui.files`` wandert:

* Golden Bytes: UTF-8 ohne BOM, Zeilenenden unverändert (``newline=""``), JSON mit
  ``indent=2``, ``ensure_ascii=False``, Schlüsselreihenfolge wie übergeben und
  **ohne** abschließenden Zeilenumbruch.
* Temp-Datei ``tmp*{suffix}.tmp`` im Zielordner; bei einer Ausnahme bleibt sie
  liegen (bekannter Fehler, ``bw_gui.files`` räumt sie künftig weg; dann ändert sich
  dieser Test bewusst).
* ``AppPaths.discover`` legt den Datenordner immer an, sucht Portable-Marker nach
  oben und fällt ohne ``APPDATA`` auf ``~/.{name}`` zurück.

Alle Pfade liegen in ``tmp_path``; ``APPDATA`` wird umgebogen, der echte
Nutzer-Datenordner wird nie berührt.
"""

from __future__ import annotations

import os

import pytest

from bw_libs.app_paths import AppPaths, atomic_write_json, atomic_write_text


def test_atomic_write_text_keeps_lf_line_endings(tmp_path):
    target = tmp_path / "sub" / "datei.md"

    atomic_write_text(target, "---\nx: 1\n---\n\nText\n")

    assert target.read_bytes() == b"---\nx: 1\n---\n\nText\n"
    assert list(tmp_path.joinpath("sub").iterdir()) == [target]


def test_atomic_write_text_writes_utf8_without_bom_and_keeps_crlf_as_given(tmp_path):
    target = tmp_path / "datei.txt"

    atomic_write_text(target, "Äpfel\r\nß")

    assert target.read_bytes() == "Äpfel\r\nß".encode("utf-8")


def test_atomic_write_text_replaces_an_existing_target(tmp_path):
    target = tmp_path / "datei.md"
    target.write_bytes(b"alt")

    atomic_write_text(target, "neu")

    assert target.read_bytes() == b"neu"
    assert list(tmp_path.iterdir()) == [target]


def test_atomic_write_json_golden_bytes(tmp_path):
    target = tmp_path / "einstellungen.json"

    atomic_write_json(target, {"zweiter": "Ä", "erster": [1, {"x": None}]})

    assert target.read_bytes() == (
        '{\n  "zweiter": "Ä",\n  "erster": [\n    1,\n    {\n      "x": null\n    }\n  ]\n}'
    ).encode("utf-8")


@pytest.mark.parametrize(("name", "temp_suffix"), [("datei.md", ".md.tmp"), ("ohne_endung", ".tmp")])
def test_failed_write_leaves_the_temp_file_behind_and_the_target_untouched(tmp_path, name, temp_suffix):
    """Ist-Verhalten (Fehler): Die Temp-Datei bleibt nach einer Ausnahme liegen."""
    target = tmp_path / name
    target.write_bytes(b"alt")

    with pytest.raises(TypeError):
        atomic_write_text(target, 123)  # type: ignore[arg-type]

    assert target.read_bytes() == b"alt"
    leftovers = [p.name for p in tmp_path.iterdir() if p != target]
    assert len(leftovers) == 1
    assert leftovers[0].startswith("tmp") and leftovers[0].endswith(temp_suffix)


def test_discover_creates_the_data_dir_under_appdata(tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path / "appdata"))
    start = tmp_path / "start"
    start.mkdir()

    paths = AppPaths.discover("Testprogramm", start_dir=start)

    if os.name == "nt":
        assert paths.data_dir == tmp_path / "appdata" / "Testprogramm"
    assert paths.data_dir.is_dir()
    assert paths.portable_root is None


def test_discover_finds_a_portable_marker_above_the_start_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path / "appdata"))
    root = tmp_path / "stick"
    (root / "a" / "b").mkdir(parents=True)
    (root / ".portable").write_text("")

    paths = AppPaths.discover("Testprogramm", start_dir=root / "a" / "b")

    assert paths.portable_root == root.resolve()
    assert paths.data_dir == root.resolve() / ".appdata" / "Testprogramm"
    assert paths.data_dir.is_dir()
    assert not (tmp_path / "appdata").exists()


@pytest.mark.skipif(os.name != "nt", reason="APPDATA-Fallback gibt es nur unter Windows")
def test_discover_without_appdata_falls_back_to_a_dot_dir_in_home(tmp_path, monkeypatch):
    monkeypatch.delenv("APPDATA", raising=False)
    monkeypatch.setenv("USERPROFILE", str(tmp_path / "home"))
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    start = tmp_path / "start"
    start.mkdir()

    paths = AppPaths.discover("Testprogramm", start_dir=start)

    assert paths.data_dir == tmp_path / "home" / ".testprogramm"
    assert paths.data_dir.is_dir()


@pytest.mark.parametrize("name", ["", "   "])
def test_discover_rejects_an_empty_app_name(name):
    with pytest.raises(ValueError):
        AppPaths.discover(name)
