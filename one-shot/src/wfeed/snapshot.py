"""Model danych: surowy obraz tygodnia (bez udziału modelu językowego)."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from pydantic import BaseModel, Field

SCHEMA_VERSION = 1


class Commit(BaseModel):
    sha: str
    author: str
    email: str
    date: datetime
    subject: str
    body: str = ""
    files_changed: int = 0
    insertions: int = 0
    deletions: int = 0
    files: list[str] = Field(default_factory=list)

    @property
    def churn(self) -> int:
        return self.insertions + self.deletions


class RepoActivity(BaseModel):
    name: str
    path: str
    ok: bool = True
    error: str | None = None

    branch: str = ""
    commits: list[Commit] = Field(default_factory=list)
    diff_sample: str = ""
    diff_truncated: bool = False

    dirty_files: int = 0
    """Niezacommitowane zmiany w drzewie roboczym — sygnał 'praca w toku'."""
    unpushed_commits: int = 0
    last_commit_date: datetime | None = None
    """Ostatni commit w ogóle, także spoza okna — pozwala policzyć jak długo repo stoi."""

    @property
    def insertions(self) -> int:
        return sum(c.insertions for c in self.commits)

    @property
    def deletions(self) -> int:
        return sum(c.deletions for c in self.commits)

    @property
    def touched_files(self) -> set[str]:
        return {f for c in self.commits for f in c.files}


class NoteActivity(BaseModel):
    path: str
    title: str
    modified: datetime
    words: int = 0
    headings: list[str] = Field(default_factory=list)
    open_tasks: list[str] = Field(default_factory=list)
    done_tasks: int = 0
    excerpt: str = ""


class NotesActivity(BaseModel):
    path: str
    ok: bool = True
    error: str | None = None
    touched: list[NoteActivity] = Field(default_factory=list)
    open_tasks_total: int = 0
    """Otwarte checkboxy w całym katalogu, nie tylko w plikach ruszonych w tym tygodniu."""
    open_tasks_sample: list[str] = Field(default_factory=list)


class ProjectSnapshot(BaseModel):
    name: str
    goal: str = ""
    repos: list[RepoActivity] = Field(default_factory=list)
    notes: list[NotesActivity] = Field(default_factory=list)

    @property
    def commit_count(self) -> int:
        return sum(len(r.commits) for r in self.repos)

    @property
    def churn(self) -> int:
        return sum(c.churn for r in self.repos for c in r.commits)

    @property
    def notes_touched(self) -> int:
        return sum(len(n.touched) for n in self.notes)

    @property
    def is_silent(self) -> bool:
        return self.commit_count == 0 and self.notes_touched == 0

    def days_since_last_commit(self, now: datetime) -> int | None:
        dates = [r.last_commit_date for r in self.repos if r.last_commit_date]
        if not dates:
            return None
        newest = max(dates)
        if newest.tzinfo is not None:
            newest = newest.replace(tzinfo=None)
        return (now - newest).days


class WeekSnapshot(BaseModel):
    schema_version: int = SCHEMA_VERSION
    week: str
    since: datetime
    until: datetime
    generated_at: datetime
    projects: list[ProjectSnapshot] = Field(default_factory=list)

    @property
    def total_commits(self) -> int:
        return sum(p.commit_count for p in self.projects)

    @property
    def total_churn(self) -> int:
        return sum(p.churn for p in self.projects)

    @property
    def total_notes(self) -> int:
        return sum(p.notes_touched for p in self.projects)

    def save(self, directory: Path) -> Path:
        directory.mkdir(parents=True, exist_ok=True)
        target = directory / f"{self.week}.snapshot.json"
        target.write_text(self.model_dump_json(indent=2), encoding="utf-8")
        return target

    @classmethod
    def load(cls, directory: Path, week: str) -> "WeekSnapshot | None":
        source = directory / f"{week}.snapshot.json"
        if not source.exists():
            return None
        return cls.model_validate_json(source.read_text(encoding="utf-8"))
