"""Course count above the overview table: singular for one course (Altfund „1 Kurspläne“)."""

from types import SimpleNamespace

import pytest

from kursplaner.adapters.gui.overview_controller import MainWindowOverviewController


@pytest.mark.parametrize(
    ("visible", "total", "former", "expected"),
    [
        (0, 0, False, "0 Kurspläne"),
        (1, 1, False, "1 Kursplan"),
        (3, 3, False, "3 Kurspläne"),
        (1, 4, True, "1 Kursplan"),
        (1, 4, False, "1 von 4 Kursplänen"),
        (2, 5, False, "2 von 5 Kursplänen"),
    ],
)
def test_course_count_text(visible, total, former, expected):
    controller = SimpleNamespace(app=SimpleNamespace(show_former_courses=former))
    text = MainWindowOverviewController._formatted_count(controller, visible_count=visible, total_count=total)
    assert text == expected
