"""Raport w markdownie — do wrzucenia do Obsidiana albo przeczytania w terminalu."""

from __future__ import annotations

from wfeed.feedback import FeedbackRun
from wfeed.snapshot import WeekSnapshot

_STATUS_MARK = {
    "rozpęd": "▲▲",
    "stabilnie": "▲",
    "zwalnia": "▼",
    "stoi": "▼▼",
    "uśpiony": "—",
}

_VERDICT_MARK = {
    "zrobione": "[x]",
    "częściowo": "[~]",
    "nietknięte": "[ ]",
    "nieaktualne": "[-]",
}


def _bullets(items: list[str], indent: str = "") -> list[str]:
    return [f"{indent}- {item}" for item in items] or [f"{indent}- (brak)"]


def stats_table(snapshot: WeekSnapshot) -> list[str]:
    rows = [
        "| Projekt | Commity | Zmiany linii | Notatki | Uwagi |",
        "|---|--:|--:|--:|---|",
    ]
    for project in snapshot.projects:
        flags = []
        dirty = sum(r.dirty_files for r in project.repos)
        unpushed = sum(r.unpushed_commits for r in project.repos)
        open_tasks = sum(n.open_tasks_total for n in project.notes)
        if dirty:
            flags.append(f"{dirty} brudnych plików")
        if unpushed:
            flags.append(f"{unpushed} niewypchniętych")
        if open_tasks:
            flags.append(f"{open_tasks} otwartych zadań")
        rows.append(
            f"| {project.name} | {project.commit_count} | {project.churn} | "
            f"{project.notes_touched} | {', '.join(flags) or '—'} |"
        )
    return rows


def render(snapshot: WeekSnapshot, run: FeedbackRun | None) -> str:
    lines = [
        f"# Feedback tygodniowy — {snapshot.week}",
        "",
        f"*{snapshot.since.date()} — {snapshot.until.date()}. "
        f"Zebrano {snapshot.generated_at.strftime('%Y-%m-%d %H:%M')}.*",
        "",
        f"**{snapshot.total_commits}** commitów · **{snapshot.total_churn}** zmienionych linii · "
        f"**{snapshot.total_notes}** ruszonych notatek",
        "",
        *stats_table(snapshot),
        "",
    ]

    if run is None:
        lines += [
            "> Raport bez analizy modelu (`--no-llm`). Powyżej same fakty z gita i notatek.",
            "",
        ]
        return "\n".join(lines)

    fb = run.feedback
    lines += [
        "## Podsumowanie",
        "",
        fb.summary,
        "",
        f"**Priorytet na przyszły tydzień:** {fb.focus}",
        "",
        f"**Gdzie poszła uwaga:** {fb.attention_note}",
        "",
    ]

    if fb.followups:
        lines += ["## Rozliczenie planu z poprzedniego tygodnia", ""]
        for item in fb.followups:
            lines.append(f"- {_VERDICT_MARK.get(item.verdict, '[?]')} **{item.item}** — {item.evidence}")
        lines.append("")

    lines += ["## Projekty", ""]
    for project in fb.projects:
        mark = _STATUS_MARK.get(project.status, "")
        lines += [
            f"### {mark} {project.project} — {project.status}",
            "",
            f"*{project.headline}*",
            "",
            "**Co ruszyło**",
            *_bullets(project.what_moved),
            "",
            "**Na co uważać**",
            *_bullets(project.concerns),
            "",
            "**Rozgrzebane wątki**",
            *_bullets(project.open_loops),
            "",
            "**Na przyszły tydzień**",
            *_bullets(project.next_week),
            "",
        ]
        if project.question.strip():
            lines += [f"> {project.question}", ""]

    if fb.cross_cutting:
        lines += ["## Przez wszystkie projekty", "", *_bullets(fb.cross_cutting), ""]

    usage = (
        f" · tokeny: {run.input_tokens} wejście ({run.cache_read_tokens} z cache) "
        f"/ {run.output_tokens} wyjście"
        if run.input_tokens
        else ""
    )
    lines += [
        "---",
        "",
        f"*Model: {run.model}{usage} · "
        f"wygenerowano {run.generated_at.strftime('%Y-%m-%d %H:%M')}.*",
    ]
    return "\n".join(lines)
