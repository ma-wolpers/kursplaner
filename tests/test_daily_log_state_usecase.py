from __future__ import annotations

import json
from datetime import date

from kursplaner.core.config.app_state_store import AppStateStore
from kursplaner.core.usecases.daily_log_state_usecase import DailyLogStateUseCase
from kursplaner.infrastructure.config.json_settings_document import JsonSettingsDocument


def _usecase(state_file) -> DailyLogStateUseCase:
    return DailyLogStateUseCase(AppStateStore(JsonSettingsDocument(state_file)))


def test_daily_log_state_marks_day_and_prevents_duplicate(tmp_path):
    state_file = tmp_path / "logs" / "app_state.json"
    usecase = _usecase(state_file)
    day = date(2026, 3, 31)

    assert usecase.should_log_for_day(day) is True
    usecase.mark_logged(day)
    assert usecase.should_log_for_day(day) is False
    assert state_file.read_bytes() == b'{\n  "last_daily_log_date": "2026-03-31"\n}'


def test_daily_log_state_handles_invalid_json_gracefully(tmp_path):
    state_file = tmp_path / "app_state.json"
    state_file.write_text("{invalid json", encoding="utf-8")
    usecase = _usecase(state_file)
    day = date(2026, 3, 31)

    assert usecase.should_log_for_day(day) is True
    usecase.mark_logged(day)
    assert usecase.should_log_for_day(day) is False


def test_daily_log_state_keeps_other_string_entries(tmp_path):
    state_file = tmp_path / "app_state.json"
    state_file.write_text(json.dumps({"other": "x", "number": 3}), encoding="utf-8")

    _usecase(state_file).mark_logged(date(2026, 3, 31))

    assert json.loads(state_file.read_text(encoding="utf-8")) == {"other": "x", "last_daily_log_date": "2026-03-31"}
