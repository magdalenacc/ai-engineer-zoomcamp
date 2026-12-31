"""ISO week as a [start, end) interval in local time."""

import re
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, tzinfo

_ACCEPTED_FORMS = "current, last, -N (N weeks ago, N from 1), YYYY-Www (e.g. 2026-W40)"
_RELATIVE = re.compile(r"-([1-9][0-9]*)")
_EXPLICIT = re.compile(r"([0-9]{4})-W([0-9]{2})")


class WeekError(ValueError):
    """The text does not name a week."""


@dataclass(frozen=True)
class Week:
    year: int
    number: int
    start: datetime
    end: datetime  # exclusive

    @property
    def label(self) -> str:
        return f"{self.year:04d}-W{self.number:02d}"


def parse_week(spec: str, today: date, tz: tzinfo | None = None) -> Week:
    """Turn `spec` into a week; `tz=None` means the system's local time zone."""
    try:
        monday = _monday(spec, today)
        year, number, _ = monday.isocalendar()
        return Week(
            year,
            number,
            _midnight(monday, tz),
            _midnight(monday + timedelta(weeks=1), tz),
        )
    except (ValueError, OverflowError) as error:
        # OverflowError: the week lies beyond the range of `date`.
        raise WeekError(
            f"invalid week {spec!r}; accepted forms: {_ACCEPTED_FORMS}"
        ) from error


def _monday(spec: str, today: date) -> date:
    if match := _EXPLICIT.fullmatch(spec):
        return date.fromisocalendar(int(match[1]), int(match[2]), 1)

    if spec == "current":
        weeks_ago = 0
    elif spec == "last":
        weeks_ago = 1
    elif match := _RELATIVE.fullmatch(spec):
        weeks_ago = int(match[1])
    else:
        raise ValueError("unknown form")
    return today - timedelta(days=today.weekday(), weeks=weeks_ago)


def _midnight(day: date, tz: tzinfo | None) -> datetime:
    # Each boundary gets its own offset, so a clock change inside the week is kept.
    if tz is None:
        return datetime.combine(day, time()).astimezone()
    return datetime.combine(day, time(), tzinfo=tz)
