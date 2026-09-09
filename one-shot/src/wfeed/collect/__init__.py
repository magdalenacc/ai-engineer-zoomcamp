"""Kolektory: zamieniają stan dysku na WeekSnapshot. Zero wywołań modelu."""

from wfeed.collect.git_source import collect_repo
from wfeed.collect.notes_source import collect_notes

__all__ = ["collect_repo", "collect_notes", "collect_week"]

from datetime import datetime

from wfeed.config import Config
from wfeed.snapshot import ProjectSnapshot, WeekSnapshot
from wfeed.window import Window


def collect_week(config: Config, window: Window) -> WeekSnapshot:
    """Zbiera aktywność wszystkich aktywnych projektów w oknie tygodnia."""
    projects = []
    for spec in config.active_projects:
        projects.append(
            ProjectSnapshot(
                name=spec.name,
                goal=spec.goal,
                repos=[collect_repo(repo, window, config.settings) for repo in spec.repos],
                notes=[collect_notes(notes, window, config.settings) for notes in spec.notes],
            )
        )
    return WeekSnapshot(
        week=window.label,
        since=window.start,
        until=window.end,
        generated_at=datetime.now(),
        projects=projects,
    )
