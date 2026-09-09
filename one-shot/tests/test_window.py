from datetime import date

import pytest

from wfeed import window


def test_current_week_starts_on_monday():
    win = window.resolve("current", date(2026, 9, 9))  # środa
    assert win.label == "2026-W37"
    assert win.start.date() == date(2026, 9, 7)
    assert win.end.date() == date(2026, 9, 13)
    assert (win.end - win.start).days == 6


def test_last_and_offset_go_backwards():
    today = date(2026, 9, 9)
    assert window.resolve("last", today).label == "2026-W36"
    assert window.resolve("-3", today).label == "2026-W34"


def test_explicit_week_label_round_trips():
    assert window.resolve("2026-W37").label == "2026-W37"
    assert window.resolve("2026W37").label == "2026-W37"


def test_previous_of_first_week_crosses_year():
    first = window.resolve("2026-W01")
    assert window.previous(first).label == "2025-W52"


def test_window_boundaries_are_inclusive():
    win = window.resolve("2026-W37")
    assert win.contains(win.start)
    assert win.contains(win.end)
    assert not win.contains(win.end.replace(hour=23, minute=59, second=59) .replace(day=14))


def test_garbage_spec_is_rejected():
    with pytest.raises(ValueError):
        window.resolve("w zeszłym miesiącu")
