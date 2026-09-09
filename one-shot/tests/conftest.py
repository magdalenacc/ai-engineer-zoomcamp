import os
import subprocess
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from wfeed.config import NotesSpec, RepoSpec, Settings
from wfeed.window import week_of


@pytest.fixture
def settings() -> Settings:
    return Settings(max_diff_bytes=5000, max_commits=50, max_notes=20, max_open_tasks=20)


@pytest.fixture
def window():
    """Tydzień zawierający „dziś” — commity w fixture'ach datujemy względem niego."""
    return week_of(datetime.now().date())


def _run(repo: Path, *args: str, when: str | None = None) -> None:
    """Uruchamia git; `when` ustawia datę autora i commitera (log filtruje po tej drugiej)."""
    env = None
    if when:
        env = {**os.environ, "GIT_AUTHOR_DATE": when, "GIT_COMMITTER_DATE": when}
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, env=env)


@pytest.fixture
def git_repo(tmp_path, window) -> Path:
    """Repo z jednym commitem w oknie tygodnia i jednym dawno temu."""
    repo = tmp_path / "repo"
    repo.mkdir()
    _run(repo, "init", "-q", "-b", "main")
    _run(repo, "config", "user.email", "test@example.com")
    _run(repo, "config", "user.name", "Testerka")

    old = (window.start - timedelta(days=40)).isoformat()
    (repo / "README.md").write_text("# projekt\n")
    _run(repo, "add", "README.md")
    _run(repo, "commit", "-q", "-m", "start", when=old)

    inside = (window.start + timedelta(days=1, hours=10)).isoformat()
    (repo / "kod.py").write_text("def a():\n    return 1\n\n\ndef b():\n    return 2\n")
    _run(repo, "add", "kod.py")
    _run(repo, "commit", "-q", "-m", "feat: dwie funkcje", when=inside)

    (repo / "brudny.txt").write_text("praca w toku\n")
    return repo


@pytest.fixture
def notes_dir(tmp_path, window) -> Path:
    root = tmp_path / "notatki"
    (root / "podkatalog").mkdir(parents=True)

    fresh = root / "biezaca.md"
    fresh.write_text(
        "---\ntag: test\n---\n"
        "# Notatka tygodnia\n\n"
        "Treść wprowadzająca.\n\n"
        "## Zadania\n"
        "- [ ] dokończyć parser\n"
        "- [x] zrobione dawno\n"
        "- [ ] napisać test\n"
    )
    inside = (window.start + timedelta(days=2)).timestamp()
    os.utime(fresh, (inside, inside))

    stale = root / "podkatalog" / "stara.md"
    stale.write_text("# Stara\n- [ ] wisi od miesięcy\n")
    old = (window.start - timedelta(days=60)).timestamp()
    os.utime(stale, (old, old))

    return root


@pytest.fixture
def repo_spec(git_repo) -> RepoSpec:
    return RepoSpec(path=git_repo, name="testowe")


@pytest.fixture
def notes_spec(notes_dir) -> NotesSpec:
    return NotesSpec(path=notes_dir)
