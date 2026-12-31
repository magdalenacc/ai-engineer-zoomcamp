import time
from datetime import UTC, date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest

from wfeed_chat.week import WeekError, parse_week

TZ = timezone(timedelta(hours=2))
TODAY = date(2026, 10, 2)  # Friday, 2026-W40
WARSAW = ZoneInfo("Europe/Warsaw")


def test_current():
    w = parse_week("current", TODAY, TZ)
    assert (w.year, w.number, w.label) == (2026, 40, "2026-W40")
    assert w.start == datetime(2026, 9, 28, tzinfo=TZ)
    assert w.end == datetime(2026, 10, 5, tzinfo=TZ)


@pytest.mark.parametrize("day", [date(2026, 9, 28), date(2026, 10, 4)])  # Monday, Sunday
def test_current_on_week_edges(day):
    assert parse_week("current", day, TZ).label == "2026-W40"


def test_last_and_relative():
    assert parse_week("last", TODAY, TZ).label == "2026-W39"
    assert parse_week("-1", TODAY, TZ) == parse_week("last", TODAY, TZ)
    assert parse_week("-3", TODAY, TZ).label == "2026-W37"


def test_explicit():
    w = parse_week("2026-W01", TODAY, TZ)
    assert w.start == datetime(2025, 12, 29, tzinfo=TZ)
    assert w.label == "2026-W01"


def test_year_boundary_relative():
    assert parse_week("last", date(2027, 1, 5), TZ).label == "2026-W53"


def test_future_week_is_accepted():
    assert parse_week("2027-W10", TODAY, TZ).label == "2027-W10"


DST_WEEKS = [("2026-W43", 2, 1, 169), ("2026-W13", 1, 2, 167)]


def assert_dst_week(w, start_offset, end_offset, hours):
    assert (w.start.hour, w.start.minute, w.end.hour, w.end.minute) == (0, 0, 0, 0)
    assert w.start.utcoffset() == timedelta(hours=start_offset)
    assert w.end.utcoffset() == timedelta(hours=end_offset)
    # Compare in UTC: subtracting datetimes that share a ZoneInfo ignores the offset change.
    assert w.end.astimezone(UTC) - w.start.astimezone(UTC) == timedelta(hours=hours)


@pytest.mark.parametrize("spec, start_offset, end_offset, hours", DST_WEEKS)
def test_dst_change_week(spec, start_offset, end_offset, hours):
    assert_dst_week(parse_week(spec, TODAY, WARSAW), start_offset, end_offset, hours)


@pytest.fixture
def system_zone_warsaw(monkeypatch):
    monkeypatch.setenv("TZ", "Europe/Warsaw")
    time.tzset()
    yield
    monkeypatch.undo()
    time.tzset()


@pytest.mark.parametrize("spec, start_offset, end_offset, hours", DST_WEEKS)
def test_dst_change_week_in_system_zone(
    system_zone_warsaw, spec, start_offset, end_offset, hours
):
    assert_dst_week(parse_week(spec, TODAY), start_offset, end_offset, hours)


@pytest.mark.parametrize(
    "bad",
    [
        "", "W40", "2026-W1", "2026-W00", "2025-W53", "2026-W54", "+1", "-0", "next",
        "2026-W40\n", "-999999", "-" + "9" * 30, "-" + "9" * 5000, "9999-W52",
    ],
)
def test_invalid(bad):
    with pytest.raises(WeekError) as e:
        parse_week(bad, TODAY, TZ)
    assert repr(bad) in str(e.value)


@pytest.mark.parametrize("bad", ["", "next", "+1", "-0", "W40", "2026-W1", "-999999"])
def test_error_lists_accepted_forms(bad):
    with pytest.raises(WeekError) as e:
        parse_week(bad, TODAY, TZ)
    for form in ("current", "last", "-N", "YYYY-Www"):
        assert form in str(e.value)
