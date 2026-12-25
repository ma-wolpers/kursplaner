from kursplaner.core.usecases.row_display_mode_usecase import RowDisplayModeUseCase
from tests.settings_test_support import FILE_QUERIES


def test_lzk_mode_contains_oberthema_row():
    usecase = RowDisplayModeUseCase(file_queries=FILE_QUERIES)

    row_defs = usecase.row_defs_for_mode(usecase.MODE_LZK)
    keys = [field for field, _ in row_defs]

    assert "Oberthema" in keys


def test_labels_come_from_the_requested_mode():
    usecase = RowDisplayModeUseCase(file_queries=FILE_QUERIES)

    assert dict(usecase.row_defs_for_mode(usecase.MODE_LZK))["Stundenthema"] == "Welche LZK"
    assert dict(usecase.row_defs_for_mode(usecase.MODE_UNTERRICHT))["Stundenthema"] == "Welches Stundenthema"


def test_unterricht_mode_places_teilziele_after_stundenziel_and_treats_as_list():
    usecase = RowDisplayModeUseCase(file_queries=FILE_QUERIES)

    row_defs = usecase.row_defs_for_mode(usecase.MODE_UNTERRICHT)
    keys = [field for field, _ in row_defs]

    assert "Teilziele" in keys
    assert keys.index("Teilziele") == keys.index("Stundenziel") + 1
    assert "Teilziele" in usecase.list_like_fields()


def test_hospitation_mode_contains_stundenthema_row():
    usecase = RowDisplayModeUseCase(file_queries=FILE_QUERIES)

    row_defs = usecase.row_defs_for_mode(usecase.MODE_HOSPITATION)
    keys = [field for field, _ in row_defs]

    assert "Stundenthema" in keys


def test_hospitation_mode_contains_oberthema_row():
    usecase = RowDisplayModeUseCase(file_queries=FILE_QUERIES)

    row_defs = usecase.row_defs_for_mode(usecase.MODE_HOSPITATION)
    keys = [field for field, _ in row_defs]

    assert "Oberthema" in keys
