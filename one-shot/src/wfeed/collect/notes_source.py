"""Odczyt aktywności z katalogu notatek markdown (Obsidian, digesty, protokoły)."""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path

from wfeed.config import NotesSpec, Settings
from wfeed.snapshot import NoteActivity, NotesActivity

_HEADING = re.compile(r"^(#{1,3})\s+(.+?)\s*#*$")
_OPEN_TASK = re.compile(r"^\s*[-*]\s+\[\s\]\s+(.+)$")
_DONE_TASK = re.compile(r"^\s*[-*]\s+\[[xX]\]\s")
_FRONTMATTER = re.compile(r"^---\n.*?\n---\n", re.DOTALL)


def _is_excluded(path: Path, root: Path, patterns: list[str]) -> bool:
    parts = set(path.relative_to(root).parts)
    return any(pattern in parts for pattern in patterns)


def _read(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None


def _analyse_note(path: Path, root: Path, text: str) -> NoteActivity:
    body = _FRONTMATTER.sub("", text, count=1)
    headings, open_tasks, done = [], [], 0

    for line in body.splitlines():
        heading = _HEADING.match(line)
        if heading:
            headings.append(heading.group(2).strip())
            continue
        task = _OPEN_TASK.match(line)
        if task:
            open_tasks.append(task.group(1).strip())
        elif _DONE_TASK.match(line):
            done += 1

    title = headings[0] if headings else path.stem
    prose = "\n".join(
        line for line in body.splitlines()
        if line.strip() and not line.startswith(("#", "|", "```", ">"))
    )

    return NoteActivity(
        path=str(path.relative_to(root)),
        title=title,
        modified=datetime.fromtimestamp(path.stat().st_mtime),
        words=len(body.split()),
        headings=headings[:15],
        open_tasks=open_tasks[:15],
        done_tasks=done,
        excerpt=prose[:600],
    )


def collect_notes(spec: NotesSpec, window, settings: Settings) -> NotesActivity:
    root = spec.path
    activity = NotesActivity(path=str(root))

    if not root.is_dir():
        activity.ok = False
        activity.error = f"{root} nie istnieje albo nie jest katalogiem"
        return activity

    touched: list[NoteActivity] = []
    open_total, open_sample = 0, []

    for path in sorted(root.glob(spec.glob)):
        if not path.is_file() or _is_excluded(path, root, spec.exclude):
            continue

        text = _read(path)
        if text is None:
            continue

        note = _analyse_note(path, root, text)
        # Otwarte zadania zbieramy z całego katalogu — długi ogon niedokończonych
        # spraw jest sygnałem niezależnym od tego, czy plik ruszał się w tym tygodniu.
        open_total += len(note.open_tasks)
        if len(open_sample) < settings.max_open_tasks:
            open_sample.extend(f"{note.path}: {task}" for task in note.open_tasks[:3])

        if window.contains(note.modified):
            touched.append(note)

    touched.sort(key=lambda n: n.modified, reverse=True)
    activity.touched = touched[: settings.max_notes]
    activity.open_tasks_total = open_total
    activity.open_tasks_sample = open_sample[: settings.max_open_tasks]
    return activity
