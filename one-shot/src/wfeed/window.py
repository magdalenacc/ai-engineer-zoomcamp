"""Okno czasowe raportu — tygodnie ISO (poniedziałek 00:00 → niedziela 23:59:59)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta

_WEEK_RE = re.compile(r"^(\d{4})-?W(\d{1,2})$", re.IGNORECASE)


@dataclass(frozen=True)
class Window:
    """Zamknięty przedział czasu, którego dotyczy raport."""

    label: str          # "2026-W37"
    start: datetime     # poniedziałek 00:00:00
    end: datetime       # niedziela 23:59:59

    @property
    def since_iso(self) -> str:
        return self.start.isoformat(timespec="seconds")

    @property
    def until_iso(self) -> str:
        return self.end.isoformat(timespec="seconds")

    @property
    def human(self) -> str:
        return f"{self.start.date().isoformat()} — {self.end.date().isoformat()}"

    def contains(self, moment: datetime) -> bool:
        return self.start <= moment <= self.end


def _from_monday(monday: date) -> Window:
    year, week, _ = monday.isocalendar()
    start = datetime.combine(monday, datetime.min.time())
    end = start + timedelta(days=7) - timedelta(seconds=1)
    return Window(label=f"{year}-W{week:02d}", start=start, end=end)


def week_of(day: date) -> Window:
    """Tydzień ISO zawierający podany dzień."""
    return _from_monday(day - timedelta(days=day.isoweekday() - 1))


def resolve(spec: str | None, today: date | None = None) -> Window:
    """Zamienia specyfikację z CLI na okno czasowe.

    Akceptuje: None/"current" (bieżący tydzień), "last"/"prev" (poprzedni),
    "2026-W37" lub "2026W37" (konkretny), "-2" (dwa tygodnie wstecz).
    """
    today = today or date.today()
    spec = (spec or "current").strip().lower()

    if spec in {"current", "this", "teraz", "ten"}:
        return week_of(today)
    if spec in {"last", "prev", "previous", "poprzedni"}:
        return week_of(today - timedelta(days=7))

    if spec.startswith("-") and spec[1:].isdigit():
        return week_of(today - timedelta(weeks=int(spec[1:])))

    match = _WEEK_RE.match(spec)
    if match:
        year, week = int(match.group(1)), int(match.group(2))
        try:
            monday = datetime.strptime(f"{year}-{week}-1", "%G-%V-%u").date()
        except ValueError as exc:
            raise ValueError(f"Nie ma tygodnia {spec} w kalendarzu ISO") from exc
        return _from_monday(monday)

    raise ValueError(
        f"Nie rozumiem specyfikacji tygodnia: {spec!r}. "
        "Użyj: current, last, -N albo RRRR-Wnn (np. 2026-W37)."
    )


def previous(window: Window) -> Window:
    """Okno tygodnia poprzedzającego podane."""
    return week_of((window.start - timedelta(days=1)).date())
