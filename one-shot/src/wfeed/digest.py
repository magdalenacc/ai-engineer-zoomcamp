"""Zamiana snapshotu na zwięzły brief tekstowy dla modelu.

Surowy JSON snapshotu jest za rozwlekły i pełen szumu; model dostaje
uporządkowany markdown, w którym każda liczba coś znaczy.
"""

from __future__ import annotations

from collections import Counter
from datetime import datetime

from wfeed.feedback import FeedbackRun
from wfeed.snapshot import ProjectSnapshot, RepoActivity, WeekSnapshot


def _top_dirs(repo: RepoActivity, limit: int = 6) -> list[str]:
    counter: Counter[str] = Counter()
    for commit in repo.commits:
        for path in commit.files:
            head = path.split("/")[0] if "/" in path else "(root)"
            counter[head] += 1
    return [f"{name} ({count} zmian)" for name, count in counter.most_common(limit)]


def _repo_block(repo: RepoActivity, now: datetime) -> list[str]:
    if not repo.ok:
        return [f"- repo **{repo.name}**: NIEDOSTĘPNE ({repo.error})"]

    lines = [f"- repo **{repo.name}** (gałąź {repo.branch or '?'})"]

    if repo.commits:
        lines.append(
            f"  - {len(repo.commits)} commitów, +{repo.insertions}/-{repo.deletions} "
            f"w {len(repo.touched_files)} plikach"
        )
        lines.append("  - obszary: " + (", ".join(_top_dirs(repo)) or "brak"))
        lines.append("  - commity:")
        for commit in repo.commits:
            stamp = commit.date.strftime("%a %d.%m")
            lines.append(f"    - `{commit.sha}` {stamp} +{commit.insertions}/-{commit.deletions} — {commit.subject}")
    else:
        stale = ""
        if repo.last_commit_date:
            days = (now - repo.last_commit_date.replace(tzinfo=None)).days
            stale = f"; ostatni commit {days} dni temu ({repo.last_commit_date.date()})"
        lines.append(f"  - zero commitów w tym tygodniu{stale}")

    if repo.dirty_files:
        lines.append(f"  - ⚠ {repo.dirty_files} niezacommitowanych plików w drzewie roboczym")
    if repo.unpushed_commits:
        lines.append(f"  - ⚠ {repo.unpushed_commits} commitów niewypchniętych na zdalne repo")

    return lines


def _notes_block(project: ProjectSnapshot) -> list[str]:
    lines: list[str] = []
    for notes in project.notes:
        if not notes.ok:
            lines.append(f"- notatki `{notes.path}`: NIEDOSTĘPNE ({notes.error})")
            continue

        lines.append(
            f"- notatki `{notes.path}`: {len(notes.touched)} plików ruszonych w tym tygodniu, "
            f"{notes.open_tasks_total} otwartych zadań w całym katalogu"
        )
        for note in notes.touched[:20]:
            heads = "; ".join(note.headings[:4])
            lines.append(
                f"  - `{note.path}` ({note.modified.strftime('%a %d.%m')}, {note.words} słów)"
                + (f" — {heads}" if heads else "")
            )
            if note.open_tasks:
                lines.append(f"    - otwarte: " + " | ".join(note.open_tasks[:4]))
        if len(notes.touched) > 20:
            lines.append(f"  - …oraz {len(notes.touched) - 20} kolejnych plików")
    return lines


def project_digest(project: ProjectSnapshot, now: datetime, max_diff_bytes: int) -> str:
    lines = [f"## Projekt: {project.name}"]
    if project.goal:
        lines.append(f"**Cel projektu:** {project.goal.strip()}")

    lines.append(
        f"**Skrót:** {project.commit_count} commitów, churn {project.churn} linii, "
        f"{project.notes_touched} notatek ruszonych."
    )

    if project.is_silent:
        days = project.days_since_last_commit(now)
        lines.append(
            "**Cisza w tym tygodniu.**"
            + (f" Ostatni ślad aktywności w kodzie: {days} dni temu." if days is not None else "")
        )

    for repo in project.repos:
        lines.extend(_repo_block(repo, now))
    lines.extend(_notes_block(project))

    diffs = [(r.name, r.diff_sample, r.diff_truncated) for r in project.repos if r.diff_sample]
    if diffs:
        budget = max_diff_bytes // len(diffs)
        lines.append("\n### Próbka zmian w kodzie")
        for name, diff, truncated in diffs:
            body = diff[:budget]
            note = " (obcięte)" if truncated or len(diff) > budget else ""
            lines.append(f"\n#### {name}{note}\n```diff\n{body}\n```")

    return "\n".join(lines)


def build(snapshot: WeekSnapshot, max_diff_bytes: int, previous: FeedbackRun | None = None) -> str:
    """Pełny brief dla modelu: kontekst tygodnia, plan sprzed tygodnia, dane per projekt."""
    now = snapshot.generated_at
    header = [
        f"# Tydzień {snapshot.week} ({snapshot.since.date()} — {snapshot.until.date()})",
        f"Zebrano: {now.strftime('%Y-%m-%d %H:%M')}.",
        f"Razem: {snapshot.total_commits} commitów, {snapshot.total_churn} linii zmian, "
        f"{snapshot.total_notes} notatek ruszonych, {len(snapshot.projects)} projektów pod obserwacją.",
    ]

    if previous:
        header.append(f"\n## Co model zaplanował tydzień wcześniej ({previous.week})")
        header.append(f"Priorytet: {previous.feedback.focus}")
        for project in previous.feedback.projects:
            if project.next_week:
                header.append(f"- {project.project}: " + "; ".join(project.next_week))
        header.append(
            "\nRozlicz każdy z tych punktów w polu `followups` na podstawie danych z tego tygodnia."
        )
    else:
        header.append("\n(Brak feedbacku z poprzedniego tygodnia — `followups` zostaw puste.)")

    sections = [project_digest(p, now, max_diff_bytes) for p in snapshot.projects]
    return "\n\n".join(header + [""] + sections)
