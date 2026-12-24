import pytest

from kursplaner.core.domain.unterrichtsbesuch_policy import UB_OVERVIEW_FILE_NAME, ub_development_lists
from kursplaner.core.ports.storage_errors import UbFolderMissingError
from kursplaner.core.usecases.ub_markdown_sections import new_ub_body
from tests.settings_test_support import ub_repo_in


def test_ub_repository_uses_the_configured_folder(tmp_path):
    repo = ub_repo_in(tmp_path / "UBs")
    root = repo.ensure_ub_root()

    assert repo.has_ub_folder()
    assert root == (tmp_path / "UBs").resolve()
    assert root.is_dir()


def test_ub_repository_unique_path_adds_suffix(tmp_path):
    repo = ub_repo_in(tmp_path / "UBs")
    first = repo.unique_ub_markdown_path("UB 26-03-31 Test")
    first.parent.mkdir(parents=True, exist_ok=True)
    first.write_text("x", encoding="utf-8")

    second = repo.unique_ub_markdown_path("UB 26-03-31 Test")
    assert second.name == "UB 26-03-31 Test 2.md"


def test_ub_repository_save_and_load_roundtrip(tmp_path):
    repo = ub_repo_in(tmp_path / "UBs")
    path = repo.unique_ub_markdown_path("UB 26-03-31 Funktionen")

    repo.save_ub_markdown(
        path,
        {
            "Bereich": ["Pädagogik", "Mathematik"],
            "Langentwurf": True,
            "Beobachtungsschwerpunkt": "Aktivierung",
            "Einheit": "[[gruen-6 03-31 Funktionen]]",
            "Baustellen": ["Ich plane klarere Übergänge."],
        },
        new_ub_body("Reflexionstext"),
    )

    yaml_data, body = repo.load_ub_markdown(path)
    assert yaml_data["Einheit"] == "[[gruen-6 03-31 Funktionen]]"
    assert "Reflexionstext" in body
    assert ub_development_lists(yaml_data) == (["Ich plane klarere Übergänge."], [])
    assert "Ressourcen:\n---" in path.read_text(encoding="utf-8")


def test_ub_repository_overview_io(tmp_path):
    repo = ub_repo_in(tmp_path / "UBs")
    target = repo.save_ub_overview("# UB Übersicht")

    assert target.name == UB_OVERVIEW_FILE_NAME
    assert repo.load_ub_overview().startswith("# UB Übersicht")


def test_ub_repository_loads_legacy_jahrgangsstufe_field_and_drops_it_on_resave(tmp_path):
    """Migration zur Kurs-`Stufe` als Single Source of Truth: Altdateien mit dem inzwischen
    entfernten `Jahrgangsstufe`-Feld laden weiterhin fehlerfrei (kein geschlossenes
    Schluesselset), verlieren das obsolete Feld aber beim naechsten Speichern automatisch."""
    repo = ub_repo_in(tmp_path / "UBs")
    path = tmp_path / "ub 26-03-31.md"
    path.write_text(
        "---\n"
        'Bereich:\n  - "Pädagogik"\n'
        "Langentwurf: false\n"
        "Beobachtungsschwerpunkt: \n"
        "Jahrgangsstufe: 7\n"
        'Einheit: "[[gruen-6 03-31 Funktionen]]"\n'
        "---\n\n# Reflexion\n",
        encoding="utf-8",
    )

    yaml_data, _ = repo.load_ub_markdown(path)
    assert yaml_data["Einheit"] == "[[gruen-6 03-31 Funktionen]]"

    repo.save_ub_markdown(
        path,
        yaml_data,
        new_ub_body(),
    )

    resaved_text = path.read_text(encoding="utf-8")
    assert "Jahrgangsstufe" not in resaved_text


def test_without_ub_folder_every_folder_access_names_the_setting(tmp_path):
    """Leeres Pfadfeld: keine Suche nach Ordnernamen, sondern ein Fehler mit Weg zur Einstellung."""
    repo = ub_repo_in(None)

    assert not repo.has_ub_folder()
    for access in (
        repo.ensure_ub_root,
        repo.ub_overview_path,
        repo.list_ub_markdown_files,
        repo.load_ub_overview,
        lambda: repo.ub_markdown_path("ub 26-11-02"),
        lambda: repo.save_ub_overview("# UB Übersicht"),
    ):
        with pytest.raises(UbFolderMissingError, match="Einstellungen → Pfade"):
            access()


def test_path_queries_do_not_create_the_folder(tmp_path):
    repo = ub_repo_in(tmp_path / "UBs")

    assert repo.ub_markdown_path("ub 26-11-02").parent == (tmp_path / "UBs").resolve()
    assert repo.list_ub_markdown_files() == []
    assert repo.load_ub_overview() == ""
    assert not (tmp_path / "UBs").exists()
