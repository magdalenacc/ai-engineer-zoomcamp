"""Raport jako samodzielna strona HTML — do publikacji jako Artifact."""

from __future__ import annotations

import html
import json
from collections import Counter
from datetime import timedelta

from wfeed.feedback import FeedbackRun
from wfeed.snapshot import WeekSnapshot

DAYS_PL = ["pon", "wt", "śr", "czw", "pt", "sob", "ndz"]

# Status to skala uporządkowana, nie paleta kategorialna: kolor jedynie wzmacnia
# słowo i znak, więc czytelność nie zależy od rozróżnienia zieleni od bursztynu.
STATUS = {
    "rozpęd":    ("▲▲", "var(--st-strong)"),
    "stabilnie": ("▲",  "var(--st-good)"),
    "zwalnia":   ("▼",  "var(--st-warn)"),
    "stoi":      ("▼▼", "var(--st-bad)"),
    "uśpiony":   ("—",  "var(--st-idle)"),
}

VERDICT = {
    "zrobione":    ("✓", "var(--st-good)"),
    "częściowo":   ("~", "var(--st-warn)"),
    "nietknięte":  ("·", "var(--st-bad)"),
    "nieaktualne": ("×", "var(--st-idle)"),
}

CSS = """
:root {
  color-scheme: light dark;
  --ground:  #F6F8F7;
  --surface: #FFFFFF;
  --sunken:  #EDF1EF;
  --ink:     #16211E;
  --ink-2:   #47554F;
  --ink-3:   #7B8983;
  --line:    #DCE3DF;
  --line-2:  #C3CEC8;
  --accent:  #0F6E58;
  --st-strong: #0F6E58;
  --st-good:   #4E9B34;
  --st-warn:   #C08415;
  --st-bad:    #B3402A;
  --st-idle:   #7F8A86;
  --heat-0: #E9EFEC;
  --heat-1: #C6DED4;
  --heat-2: #8FC0AF;
  --heat-3: #4E9B87;
  --heat-4: #0F6E58;
  --display: "Fraunces", Georgia, "Times New Roman", serif;
  --body: "Archivo", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  --mono: "JetBrains Mono", ui-monospace, "SF Mono", Menlo, Consolas, monospace;
}
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
    --ground:  #101614;
    --surface: #18201D;
    --sunken:  #1F2926;
    --ink:     #E7EDEA;
    --ink-2:   #AFBCB6;
    --ink-3:   #7E8C86;
    --line:    #2A3531;
    --line-2:  #3B4843;
    --accent:  #5FBFA3;
    --st-strong: #5FBFA3;
    --st-good:   #86C46A;
    --st-warn:   #E0A83F;
    --st-bad:    #E0765C;
    --st-idle:   #8B9791;
    --heat-0: #1D2724;
    --heat-1: #274038;
    --heat-2: #34604F;
    --heat-3: #438068;
    --heat-4: #5FBFA3;
  }
}
:root[data-theme="dark"] {
  --ground:  #101614;
  --surface: #18201D;
  --sunken:  #1F2926;
  --ink:     #E7EDEA;
  --ink-2:   #AFBCB6;
  --ink-3:   #7E8C86;
  --line:    #2A3531;
  --line-2:  #3B4843;
  --accent:  #5FBFA3;
  --st-strong: #5FBFA3;
  --st-good:   #86C46A;
  --st-warn:   #E0A83F;
  --st-bad:    #E0765C;
  --st-idle:   #8B9791;
  --heat-0: #1D2724;
  --heat-1: #274038;
  --heat-2: #34604F;
  --heat-3: #438068;
  --heat-4: #5FBFA3;
}

* { box-sizing: border-box; }
body {
  margin: 0;
  background: var(--ground);
  color: var(--ink);
  font-family: var(--body);
  font-size: 16px;
  line-height: 1.6;
  -webkit-font-smoothing: antialiased;
}
.page { max-width: 60rem; margin: 0 auto; padding: 3rem 1.5rem 5rem; }

.eyebrow {
  font-family: var(--mono);
  font-size: 0.7rem;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: var(--ink-3);
  margin: 0 0 0.75rem;
}
h1 {
  font-family: var(--mono);
  font-size: clamp(2.4rem, 7vw, 3.6rem);
  font-weight: 700;
  letter-spacing: -0.03em;
  line-height: 1;
  margin: 0;
  color: var(--ink);
}
.range { color: var(--ink-2); margin: 0.6rem 0 0; font-size: 0.95rem; }

.totals {
  display: flex;
  flex-wrap: wrap;
  gap: 2.5rem;
  margin: 2.25rem 0 0;
  padding: 1.5rem 0;
  border-top: 1px solid var(--line);
  border-bottom: 1px solid var(--line);
}
.total .n {
  font-family: var(--mono);
  font-variant-numeric: tabular-nums;
  font-size: 2rem;
  font-weight: 600;
  line-height: 1;
  color: var(--ink);
}
.total .k {
  display: block;
  margin-top: 0.4rem;
  font-size: 0.78rem;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--ink-3);
}

section { margin-top: 3.25rem; }
h2 {
  font-family: var(--display);
  font-size: 1.45rem;
  font-weight: 600;
  letter-spacing: -0.01em;
  margin: 0 0 1.25rem;
  text-wrap: balance;
}
.prose { max-width: 34rem; color: var(--ink-2); }
.prose p { margin: 0 0 1rem; }

.focus {
  margin: 1.5rem 0 0;
  padding: 1.1rem 1.25rem;
  background: var(--sunken);
  border-left: 3px solid var(--accent);
}
.focus .k {
  font-family: var(--mono);
  font-size: 0.68rem;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: var(--ink-3);
  display: block;
  margin-bottom: 0.35rem;
}
.focus p { margin: 0; color: var(--ink); font-size: 1.05rem; }

.week-strip { display: flex; gap: 2px; margin-top: 0.75rem; }
.day { flex: 1; text-align: center; }
.day .cell {
  height: 2.6rem;
  border-radius: 3px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-family: var(--mono);
  font-size: 0.85rem;
  font-variant-numeric: tabular-nums;
  color: var(--ink);
}
.day .lbl {
  font-family: var(--mono);
  font-size: 0.68rem;
  color: var(--ink-3);
  margin-top: 0.3rem;
  display: block;
}

.bars { display: flex; flex-direction: column; gap: 0.6rem; margin-top: 0.5rem; }
.bar-row {
  display: grid;
  grid-template-columns: minmax(8rem, 15rem) 1fr auto;
  gap: 0.9rem;
  align-items: center;
}
.bar-row .name { font-size: 0.88rem; color: var(--ink-2); }
.bar-track { background: var(--sunken); height: 0.7rem; border-radius: 4px; }
.bar-fill { height: 100%; border-radius: 4px; background: var(--accent); min-width: 2px; }
.bar-row .val {
  font-family: var(--mono);
  font-variant-numeric: tabular-nums;
  font-size: 0.85rem;
  color: var(--ink-2);
}
figcaption {
  font-size: 0.8rem;
  color: var(--ink-3);
  margin-top: 0.9rem;
}
figure { margin: 0; }

.project { padding-top: 2.25rem; margin-top: 2.25rem; border-top: 1px solid var(--line); }
.project:first-of-type { border-top: none; margin-top: 0; padding-top: 0; }
.project-head { display: flex; align-items: baseline; gap: 0.85rem; flex-wrap: wrap; }
.project h3 {
  font-family: var(--display);
  font-size: 1.3rem;
  font-weight: 600;
  margin: 0;
  letter-spacing: -0.01em;
}
.pill {
  font-family: var(--mono);
  font-size: 0.7rem;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  padding: 0.2rem 0.55rem;
  border: 1px solid currentColor;
  border-radius: 2px;
  white-space: nowrap;
}
.headline {
  font-family: var(--display);
  font-size: 1.05rem;
  font-style: italic;
  color: var(--ink-2);
  margin: 0.85rem 0 0;
  max-width: 38rem;
  text-wrap: balance;
}
.facts {
  font-family: var(--mono);
  font-size: 0.78rem;
  font-variant-numeric: tabular-nums;
  color: var(--ink-3);
  margin-top: 0.7rem;
  display: flex;
  flex-wrap: wrap;
  gap: 1.1rem;
}
.facts .warn { color: var(--st-warn); }

.cols {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(15rem, 1fr));
  gap: 1.5rem 2.5rem;
  margin-top: 1.6rem;
}
.col h4 {
  font-family: var(--mono);
  font-size: 0.68rem;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: var(--ink-3);
  margin: 0 0 0.6rem;
  font-weight: 500;
}
.col ul { margin: 0; padding-left: 1.1rem; }
.col li { margin-bottom: 0.5rem; color: var(--ink-2); font-size: 0.93rem; }
.col li::marker { color: var(--line-2); }
.col.next li { color: var(--ink); }

.question {
  margin: 1.6rem 0 0;
  padding-left: 1.1rem;
  border-left: 2px solid var(--line-2);
  font-family: var(--display);
  font-size: 1.02rem;
  color: var(--ink);
  max-width: 36rem;
}

.followups { list-style: none; margin: 0; padding: 0; }
.followups li {
  display: grid;
  grid-template-columns: 1.5rem 1fr;
  gap: 0.5rem;
  padding: 0.7rem 0;
  border-bottom: 1px solid var(--line);
  align-items: start;
}
.followups .mark { font-family: var(--mono); font-weight: 700; }
.followups .what { color: var(--ink); }
.followups .why { color: var(--ink-3); font-size: 0.88rem; display: block; margin-top: 0.15rem; }

.table-wrap { overflow-x: auto; }
table { border-collapse: collapse; width: 100%; font-size: 0.86rem; }
th, td { text-align: left; padding: 0.55rem 0.9rem 0.55rem 0; border-bottom: 1px solid var(--line); }
th {
  font-family: var(--mono);
  font-size: 0.68rem;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: var(--ink-3);
  font-weight: 500;
}
td.num, th.num { text-align: right; font-family: var(--mono); font-variant-numeric: tabular-nums; }
td { color: var(--ink-2); }

.note {
  margin-top: 2rem;
  padding: 1rem 1.25rem;
  background: var(--sunken);
  color: var(--ink-2);
  font-size: 0.9rem;
}
footer {
  margin-top: 4rem;
  padding-top: 1.25rem;
  border-top: 1px solid var(--line);
  font-family: var(--mono);
  font-size: 0.72rem;
  color: var(--ink-3);
  line-height: 1.8;
}
@media (max-width: 34rem) {
  .bar-row { grid-template-columns: 1fr auto; }
  .bar-row .bar-track { grid-column: 1 / -1; }
}
"""


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def _daily_commits(snapshot: WeekSnapshot) -> list[tuple[str, int]]:
    counter: Counter[str] = Counter()
    for project in snapshot.projects:
        for repo in project.repos:
            for commit in repo.commits:
                counter[commit.date.date().isoformat()] += 1
    days = []
    for offset in range(7):
        day = (snapshot.since + timedelta(days=offset)).date()
        days.append((day.isoformat(), counter.get(day.isoformat(), 0)))
    return days


def _heat(count: int, peak: int) -> str:
    if count == 0:
        return "var(--heat-0)"
    step = min(4, 1 + int(3 * (count - 1) / max(1, peak - 1)))
    return f"var(--heat-{step})"


def _week_strip(snapshot: WeekSnapshot) -> str:
    days = _daily_commits(snapshot)
    peak = max((count for _, count in days), default=0)
    cells = []
    for index, (iso, count) in enumerate(days):
        cells.append(
            f'<div class="day"><div class="cell" style="background:{_heat(count, peak)}" '
            f'title="{esc(iso)}: {count} commitów">{count or ""}</div>'
            f'<span class="lbl">{DAYS_PL[index]}</span></div>'
        )
    return (
        '<figure><div class="week-strip">' + "".join(cells) + "</div>"
        f'<figcaption>Commity dzień po dniu. Szczyt tygodnia: {peak}.</figcaption></figure>'
    )


def _bars(snapshot: WeekSnapshot) -> str:
    rows = sorted(snapshot.projects, key=lambda p: p.commit_count, reverse=True)
    peak = max((p.commit_count for p in rows), default=0)
    if peak == 0:
        return '<p class="prose">Żaden projekt nie miał commitów w tym tygodniu.</p>'

    items = []
    for project in rows:
        width = 100 * project.commit_count / peak
        items.append(
            '<div class="bar-row">'
            f'<span class="name">{esc(project.name)}</span>'
            f'<span class="bar-track" title="{esc(project.name)}: {project.commit_count} commitów, '
            f'{project.churn} zmienionych linii">'
            f'<span class="bar-fill" style="width:{width:.1f}%"></span></span>'
            f'<span class="val">{project.commit_count}</span>'
            "</div>"
        )
    return (
        '<figure><div class="bars">' + "".join(items) + "</div>"
        f'<figcaption>Commity w tygodniu, projekt po projekcie. Najwięcej: {peak}.</figcaption></figure>'
    )


def _facts_table(snapshot: WeekSnapshot) -> str:
    rows = []
    for project in snapshot.projects:
        dirty = sum(r.dirty_files for r in project.repos)
        unpushed = sum(r.unpushed_commits for r in project.repos)
        open_tasks = sum(n.open_tasks_total for n in project.notes)
        flags = []
        if dirty:
            flags.append(f"{dirty} brudnych plików")
        if unpushed:
            flags.append(f"{unpushed} niewypchniętych")
        if open_tasks:
            flags.append(f"{open_tasks} otwartych zadań")
        rows.append(
            f"<tr><td>{esc(project.name)}</td>"
            f'<td class="num">{project.commit_count}</td>'
            f'<td class="num">{project.churn}</td>'
            f'<td class="num">{project.notes_touched}</td>'
            f"<td>{esc(', '.join(flags)) or '—'}</td></tr>"
        )
    return (
        '<div class="table-wrap"><table><thead><tr><th>Projekt</th>'
        '<th class="num">Commity</th><th class="num">Linie</th>'
        '<th class="num">Notatki</th><th>Sygnały</th></tr></thead>'
        "<tbody>" + "".join(rows) + "</tbody></table></div>"
    )


def _list_col(title: str, items: list[str], extra: str = "") -> str:
    body = "".join(f"<li>{esc(item)}</li>" for item in items) or '<li>—</li>'
    return f'<div class="col {extra}"><h4>{esc(title)}</h4><ul>{body}</ul></div>'


def _projects(run: FeedbackRun, snapshot: WeekSnapshot) -> str:
    by_name = {p.name: p for p in snapshot.projects}
    blocks = []

    for project in run.feedback.projects:
        glyph, color = STATUS.get(project.status, ("", "var(--st-idle)"))
        snap = by_name.get(project.project)

        facts = ""
        if snap:
            parts = [
                f"{snap.commit_count} commitów",
                f"{snap.churn} linii",
                f"{snap.notes_touched} notatek",
            ]
            dirty = sum(r.dirty_files for r in snap.repos)
            unpushed = sum(r.unpushed_commits for r in snap.repos)
            warns = []
            if dirty:
                warns.append(f'<span class="warn">{dirty} brudnych plików</span>')
            if unpushed:
                warns.append(f'<span class="warn">{unpushed} niewypchniętych</span>')
            facts = (
                '<div class="facts">'
                + "".join(f"<span>{esc(part)}</span>" for part in parts)
                + "".join(warns)
                + "</div>"
            )

        question = (
            f'<p class="question">{esc(project.question)}</p>' if project.question.strip() else ""
        )

        blocks.append(
            '<article class="project"><div class="project-head">'
            f"<h3>{esc(project.project)}</h3>"
            f'<span class="pill" style="color:{color}">{glyph} {esc(project.status)}</span>'
            "</div>"
            f'<p class="headline">{esc(project.headline)}</p>'
            f"{facts}"
            '<div class="cols">'
            + _list_col("Co ruszyło", project.what_moved)
            + _list_col("Na co uważać", project.concerns)
            + _list_col("Rozgrzebane wątki", project.open_loops)
            + _list_col("Na przyszły tydzień", project.next_week, extra="next")
            + "</div>"
            f"{question}</article>"
        )
    return "".join(blocks)


def _followups(run: FeedbackRun) -> str:
    if not run.feedback.followups:
        return ""
    items = []
    for item in run.feedback.followups:
        mark, color = VERDICT.get(item.verdict, ("?", "var(--st-idle)"))
        items.append(
            f'<li><span class="mark" style="color:{color}">{mark}</span>'
            f'<span><span class="what">{esc(item.item)}</span>'
            f'<span class="why">{esc(item.verdict)} — {esc(item.evidence)}</span></span></li>'
        )
    return (
        "<section><h2>Rozliczenie planu sprzed tygodnia</h2>"
        f'<ul class="followups">{"".join(items)}</ul></section>'
    )


def render(snapshot: WeekSnapshot, run: FeedbackRun | None) -> str:
    title = f"Feedback {snapshot.week}"

    head = (
        '<div class="page">'
        '<header><p class="eyebrow">Feedback tygodniowy</p>'
        f"<h1>{esc(snapshot.week)}</h1>"
        f'<p class="range">{snapshot.since.date()} — {snapshot.until.date()} · '
        f"zebrano {snapshot.generated_at.strftime('%d.%m.%Y, %H:%M')}</p>"
        '<div class="totals">'
        f'<div class="total"><span class="n">{snapshot.total_commits}</span>'
        '<span class="k">commitów</span></div>'
        f'<div class="total"><span class="n">{snapshot.total_churn}</span>'
        '<span class="k">zmienionych linii</span></div>'
        f'<div class="total"><span class="n">{snapshot.total_notes}</span>'
        '<span class="k">ruszonych notatek</span></div>'
        f'<div class="total"><span class="n">{len(snapshot.projects)}</span>'
        '<span class="k">projektów</span></div>'
        "</div></header>"
    )

    body = [head]

    if run:
        fb = run.feedback
        body.append(
            '<section><h2>Podsumowanie</h2>'
            f'<div class="prose"><p>{esc(fb.summary)}</p>'
            f'<p>{esc(fb.attention_note)}</p></div>'
            '<div class="focus"><span class="k">Priorytet na przyszły tydzień</span>'
            f"<p>{esc(fb.focus)}</p></div></section>"
        )

    body.append(
        "<section><h2>Rytm tygodnia</h2>"
        + _week_strip(snapshot)
        + "</section>"
        "<section><h2>Gdzie poszła praca</h2>"
        + _bars(snapshot)
        + "</section>"
    )

    if run:
        body.append(_followups(run))
        body.append("<section><h2>Projekty</h2>" + _projects(run, snapshot) + "</section>")
        if run.feedback.cross_cutting:
            body.append(
                "<section><h2>Przez wszystkie projekty</h2>"
                '<div class="col"><ul>'
                + "".join(f"<li>{esc(item)}</li>" for item in run.feedback.cross_cutting)
                + "</ul></div></section>"
            )

    body.append("<section><h2>Surowe liczby</h2>" + _facts_table(snapshot) + "</section>")

    if run is None:
        body.append(
            '<p class="note">Raport bez analizy modelu — powyżej same fakty zebrane '
            "z repozytoriów i notatek. Uruchom <code>wfeed analyze</code>, żeby dostać feedback.</p>"
        )

    footer = (
        "<footer>"
        + (
            f"model {esc(run.model)}"
            + (f" · tokeny {run.input_tokens} wejście "
               f"({run.cache_read_tokens} z cache) / {run.output_tokens} wyjście"
               if run.input_tokens else "")
            + f" · analiza {run.generated_at.strftime('%d.%m.%Y, %H:%M')}<br>"
            if run
            else ""
        )
        + "wygenerowane przez wfeed — dane z lokalnych repozytoriów git i katalogów notatek"
        "</footer></div>"
    )
    body.append(footer)

    return (
        f"<title>{esc(title)}</title>\n"
        '<link rel="preconnect" href="https://fonts.googleapis.com">\n'
        '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
        '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?'
        "family=Archivo:wght@400;500;600&family=Fraunces:ital,opsz,wght@0,9..144,500;0,9..144,600;1,9..144,500"
        '&family=JetBrains+Mono:wght@400;500;700&display=swap">\n'
        f"<style>{CSS}</style>\n" + "".join(body)
    )
