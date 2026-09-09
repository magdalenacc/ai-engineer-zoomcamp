from datetime import datetime, timedelta

import pytest

from wfeed.feedback import FeedbackRun
from wfeed.render import html as html_renderer
from wfeed.render import markdown as md_renderer
from wfeed.snapshot import Commit, ProjectSnapshot, RepoActivity, WeekSnapshot

from tests.test_analyze import _feedback


@pytest.fixture
def snapshot(window):
    commit = Commit(
        sha="abc123abc123",
        author="A. Kowalska",
        email="m@example.com",
        date=window.start + timedelta(days=1),
        subject="feat: <parser> & testy",
        insertions=40,
        deletions=3,
        files=["src/parser.py"],
        files_changed=1,
    )
    repo = RepoActivity(
        name="repo", path="/tmp/repo", branch="main",
        commits=[commit], dirty_files=2, unpushed_commits=5,
    )
    return WeekSnapshot(
        week=window.label,
        since=window.start,
        until=window.end,
        generated_at=datetime.now(),
        projects=[
            ProjectSnapshot(name="Projekt badawczy", goal="cel", repos=[repo]),
            ProjectSnapshot(name="Artykuł", goal="wysłany draft"),
        ],
    )


@pytest.fixture
def run(snapshot):
    return FeedbackRun(
        week=snapshot.week, generated_at=datetime.now(),
        model="claude-opus-5", feedback=_feedback(snapshot.week),
    )


def test_markdown_without_analysis_states_that_plainly(snapshot):
    out = md_renderer.render(snapshot, None)

    assert "--no-llm" in out
    assert "Projekt badawczy" in out and "Artykuł" in out
    assert "Podsumowanie" not in out


def test_markdown_with_analysis_carries_the_plan(snapshot, run):
    out = md_renderer.render(snapshot, run)

    assert "Zamknąć parser segmentów." in out
    assert "wypchnąć zaległe commity" in out
    assert "claude-opus-5" in out


def test_markdown_flags_working_tree_signals(snapshot):
    out = md_renderer.render(snapshot, None)

    assert "2 brudnych plików" in out
    assert "5 niewypchniętych" in out


def test_html_escapes_content_from_repositories(snapshot, run):
    out = html_renderer.render(snapshot, run)

    assert "<parser>" not in out
    assert "&lt;parser&gt;" in out or "parser" in out


def test_html_defines_every_colour_token_in_bare_root(snapshot, run):
    out = html_renderer.render(snapshot, run)
    bare_root = out.split(":root {", 1)[1].split("}", 1)[0]

    for token in ("--ground", "--surface", "--ink", "--line", "--accent",
                  "--st-strong", "--st-bad", "--heat-0", "--heat-4"):
        assert token in bare_root, f"{token} nieuzdefiniowany w jasnym motywie"


def test_html_day_strip_covers_the_whole_week(snapshot, run):
    out = html_renderer.render(snapshot, run)

    for day in html_renderer.DAYS_PL:
        assert f">{day}</span>" in out


def test_html_without_analysis_still_renders_the_facts(snapshot):
    out = html_renderer.render(snapshot, None)

    assert "wfeed analyze" in out
    assert "Projekt badawczy" in out
    assert "Podsumowanie" not in out
