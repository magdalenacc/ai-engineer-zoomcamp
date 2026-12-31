# Fact collector `wfeed-chat collect`: implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

> **Status lives in GitHub issues**, label `with-chat-assistant`: Task 1 → [#1](https://github.com/magdalenacc/ai-engineer-zoomcamp/issues/1), Task 2 → [#2](https://github.com/magdalenacc/ai-engineer-zoomcamp/issues/2), Task 3a → [#3](https://github.com/magdalenacc/ai-engineer-zoomcamp/issues/3), Task 3b → [#4](https://github.com/magdalenacc/ai-engineer-zoomcamp/issues/4), Task 4 → [#5](https://github.com/magdalenacc/ai-engineer-zoomcamp/issues/5), Task 5 → [#6](https://github.com/magdalenacc/ai-engineer-zoomcamp/issues/6). Issue numbers differ from task numbers. The checkboxes below describe the steps and are not ticked off. Task 6 concerns a private directory, so it has no issue.

**Goal:** a `wfeed-chat collect` CLI that builds a facts-only `snapshot.json` per goal from `sources.yaml` and an ISO week, plus an extended `/tydzien` command that uses it.

**Architecture:** four independent modules of pure functions: week, configuration, git facts, notes facts. `snapshot.py` assembles them and `cli.py` is a thin argparse layer. Nothing calls a model. The assessment is done by the assistant in conversation, outside this repo.

**Tech Stack:** Python 3.14, pydantic 2, PyYAML, `git` via `subprocess`, pytest; environment, dependencies and running via uv.

**Spec:** `docs/superpowers/specs/2026-10-02-weekly-collect-design.md`

## Global Constraints

- `requires-python = ">=3.14"`, version pinned in `.python-version` (`uv python pin 3.14`). Runtime dependencies: only `pydantic>=2.7` and `PyYAML>=6.0` (remove `anthropic`).
- Everything via uv: environment `uv sync`, running `uv run`, dev dependencies in `[dependency-groups]`, `uv.lock` committed. No `uv pip`, no `.venv/bin/...` and no Anaconda Python.
- Everything committed to the repo is in English: code, identifiers, docstrings, messages, test names, commit messages. Exceptions: Polish test data that exercises UTF-8 handling (`Zażółć gęślą`, `zażółć.md`) and the private files of Task 6.
- Code, examples and tests without private names or paths; made-up ones only (`parser-prototype`, `~/projects/parser`).
- Week = ISO week, Monday 00:00 to the next Monday 00:00, interval `[start, end)`, in the local time zone.
- Commits filtered by **committer date** (`%cI`), not author date.
- Commits collected from **all local and remote branches** (`--branches --remotes`), not only HEAD. Not `--all`, because that pulls in `refs/stash`. Merge commits are left out (`--no-merges`); the commits they bring in are listed.
- Paths from git without octal quoting: `-c core.quotePath=false`, because file names can be Polish.
- Git tests isolated from the user's configuration: `GIT_CONFIG_GLOBAL=/dev/null`, `GIT_CONFIG_NOSYSTEM=1`.
- JSON written as UTF-8 with `ensure_ascii=False`: Polish commit subjects must stay readable.
- Snapshot keys in English: `week`, `start`, `end`, `generated_at`, `goals`, `warnings`.
- Commits: only the trailer `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`, **without** `Claude-Session`.
- After each task: an entry in `JOURNAL.md` in the format from its header (Prompt / Outcome / Decision / Correction).
- All commands from the `course/with-chat-assistant` directory. Tests: `uv run pytest`.

## Review Focus

1. **Repo without any commit** (fresh `git init`): no crash, `days_since_last_commit = null`, empty commit list. Tests in Tasks 3a and 3b.
2. **Commit in a time zone other than local** (`+00:00` with local `+02:00`) close to the week boundary: membership is decided by the instant in time, not the written hour. Test in Task 3a.
3. **Notes directory with hidden subdirectories** (`.git`, `.obsidian`) and non-`.md` files: skipped. Test in Task 4.
4. **The same path as repo and as notes** of one goal (the spec allows it): both sections filled, no path warnings (the "no upstream" warning is fine). Test in Task 5.
5. **A path in `sources.yaml` pointing to a file instead of a directory**: a warning, not an exception. Test in Task 5.
6. **A week with a DST change** (W43 2026, 25.10 in `Europe/Warsaw`): `start` has `+02:00`, `end` has `+01:00`. Boundaries must not be computed with a fixed offset from `datetime.now()`. Test in Task 1.
7. **Work on a side branch while HEAD is elsewhere**: the commit counts and carries the branch name. Test in Task 3a.
8. **A commit from the week under a commit with an older date**: it still counts. Plain `--since` stops at the older commit and loses it. Test in Task 3a.

---

### Task 1: ISO week and skeleton cleanup

**Files:**
- Create: `src/wfeed_chat/week.py`
- Test: `tests/test_week.py`
- Delete: `tests/test_placeholder.py`
- Modify: `pyproject.toml` (remove `"anthropic>=1.0"` from `dependencies`; `requires-python = ">=3.14"`; move `pytest` from `[project.optional-dependencies]` to `[dependency-groups] dev`)
- Modify: `README.md`: the "Running" section, to `uv sync` and `uv run pytest`
- Create: `.python-version`, `uv.lock`

**Interfaces:**
- Produces:
  - `@dataclass(frozen=True) class Week: year: int; number: int; start: datetime; end: datetime` (aware, `end` exclusive), property `label -> str` (`"2026-W40"`)
  - `parse_week(spec: str, today: date, tz: tzinfo | None = None) -> Week`, where `tz=None` means the system's local time zone
  - `class WeekError(ValueError)`

- [ ] **Step 1: Environment**

Run: `uv python pin 3.14 && uv sync`
Expected: `.venv` on Python 3.14 (`uv run python --version`), `uv.lock` created, installation without errors (after the changes in `pyproject.toml`).

- [ ] **Step 2: Write failing tests**

```python
TZ = timezone(timedelta(hours=2))
TODAY = date(2026, 10, 2)  # Friday, 2026-W40

def test_current():
    w = parse_week("current", TODAY, TZ)
    assert w.label == "2026-W40"
    assert w.start == datetime(2026, 9, 28, tzinfo=TZ)
    assert w.end == datetime(2026, 10, 5, tzinfo=TZ)

def test_last_and_relative():
    assert parse_week("last", TODAY, TZ).label == "2026-W39"
    assert parse_week("-3", TODAY, TZ).label == "2026-W37"

def test_explicit():
    assert parse_week("2026-W01", TODAY, TZ).start == datetime(2025, 12, 29, tzinfo=TZ)

def test_year_boundary_relative():
    assert parse_week("last", date(2027, 1, 5), TZ).label == "2026-W53"

@pytest.mark.parametrize("day", [date(2026, 9, 28), date(2026, 10, 4)])  # Monday, Sunday
def test_current_on_week_edges(day):
    assert parse_week("current", day, TZ).label == "2026-W40"

def test_future_week_is_accepted():
    assert parse_week("2027-W10", TODAY, TZ).label == "2027-W10"

@pytest.mark.parametrize("spec, start_offset, end_offset, hours", [
    ("2026-W43", 2, 1, 169),
    ("2026-W13", 1, 2, 167),
])
def test_dst_change_week(spec, start_offset, end_offset, hours):
    w = parse_week(spec, TODAY, ZoneInfo("Europe/Warsaw"))
    assert w.start.utcoffset() == timedelta(hours=start_offset)
    assert w.end.utcoffset() == timedelta(hours=end_offset)
    # Compare in UTC: subtracting datetimes that share a ZoneInfo ignores the offset change.
    assert w.end.astimezone(UTC) - w.start.astimezone(UTC) == timedelta(hours=hours)

@pytest.mark.parametrize("bad", [
    "", "W40", "2026-W1", "2026-W00", "2025-W53", "2026-W54", "+1", "-0", "next", "-999999",
])
def test_invalid(bad):
    with pytest.raises(WeekError) as e:
        parse_week(bad, TODAY, TZ)
    assert repr(bad) in str(e.value)

def test_invalid_text_lists_accepted_forms():
    with pytest.raises(WeekError) as e:
        parse_week("-0", TODAY, TZ)
    for form in ("current", "last", "-N", "YYYY-Www"):
        assert form in str(e.value)
```

- [ ] **Step 3: Run and confirm failure**

Run: `uv run pytest tests/test_week.py -v`
Expected: FAIL, `ModuleNotFoundError: wfeed_chat.week`

- [ ] **Step 4: Implement `parse_week` and `Week` in `src/wfeed_chat/week.py`**

Offsets computed with `date.fromisocalendar` and `timedelta(weeks=n)`. Validate `YYYY-Www` via `fromisocalendar`, which raises `ValueError`; convert it to `WeekError`. Going back too far raises `OverflowError`, which is not a `ValueError`: convert it too. `-N` starts from 1, so `-0` is an error. A future week is valid.

Boundaries computed **separately for each date**, not as `start + 7 days`. With `tz` given: `datetime.combine(d, time(), tzinfo=tz)` (works with `ZoneInfo`). With `tz=None`: `datetime.combine(d, time()).astimezone()`, which gives the offset in effect on that day.

- [ ] **Step 5: Run the tests**

Run: `uv run pytest -v`
Expected: all PASS.

- [ ] **Step 6: Commit**

```bash
git rm tests/test_placeholder.py
git add pyproject.toml .python-version uv.lock README.md src/wfeed_chat/week.py tests/test_week.py JOURNAL.md
git commit -m "ISO week as a [start, end) interval in the local time zone"
```

---

### Task 2: Source configuration (`sources.yaml`)

**Files:**
- Create: `src/wfeed_chat/config.py`
- Create: `sources.example.yaml`
- Modify: `.gitignore` (add `sources.yaml`, remove the stale `projects.yaml`, `out/`, `data/`)
- Test: `tests/test_config.py`

**Interfaces:**
- Produces:
  - `class GoalSources(BaseModel): repos: list[Path] = []; notes: list[Path] = []` with `extra="forbid"`; paths expanded with `os.path.expandvars` + `expanduser` in a validator
  - `class Sources(BaseModel): goals: dict[str, GoalSources]` with `extra="forbid"`, `goals` required and non-empty
  - `load_sources(path: Path) -> Sources`
  - `class ConfigError(Exception)`: the message contains the file name and the path to the invalid field (e.g. `goals.parser-prototype.repo`)

- [ ] **Step 1: Write failing tests**

```python
def test_loads_and_expands_home(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    f = write(tmp_path, "goals:\n  parser-prototype:\n    repos: [~/projects/parser]\n")
    s = load_sources(f)
    assert s.goals["parser-prototype"].repos == [tmp_path / "projects/parser"]
    assert s.goals["parser-prototype"].notes == []

def test_unknown_key_names_location(tmp_path):
    f = write(tmp_path, "goals:\n  parser-prototype:\n    repo: [~/x]\n")
    with pytest.raises(ConfigError, match=r"parser-prototype.*repo"):
        load_sources(f)

@pytest.mark.parametrize("text", ["", "projects: []\n", "goals: {}\n", "goals: [1, 2]\n", ":\n- ["])
def test_invalid_files(tmp_path, text):
    with pytest.raises(ConfigError, match="sources.yaml"):   # the message names the file
        load_sources(write(tmp_path, text))

def test_missing_config_file(tmp_path):
    with pytest.raises(ConfigError, match="missing.yaml"):
        load_sources(tmp_path / "missing.yaml")

def test_missing_paths_are_not_config_errors(tmp_path):
    f = write(tmp_path, "goals:\n  a:\n    notes: [/does/not/exist]\n")
    assert load_sources(f).goals["a"].notes == [Path("/does/not/exist")]

def test_example_file_is_valid():
    load_sources(Path(__file__).parent.parent / "sources.example.yaml")
```

(`write(tmp_path, text) -> Path` is a local helper that writes `sources.yaml`.)

- [ ] **Step 2: Run and confirm failure**

Run: `uv run pytest tests/test_config.py -v`
Expected: FAIL, `ModuleNotFoundError: wfeed_chat.config`

- [ ] **Step 3: Implement `config.py` and `sources.example.yaml`**

Convert a YAML error (`yaml.YAMLError`), `ValidationError` and `OSError` when reading the file into `ConfigError`. An empty file (`safe_load` returns `None`) also gives `ConfigError`. For `ValidationError` the location comes from `err["loc"]` joined with dots. Example: two goals with made-up names as in the spec (`parser-prototype` with a repo and notes, `method-paper` with notes only).

- [ ] **Step 4: Run the tests**

Run: `uv run pytest -v`
Expected: all PASS.

- [ ] **Step 5: Commit**

```bash
git add src/wfeed_chat/config.py sources.example.yaml .gitignore tests/test_config.py JOURNAL.md
git commit -m "Source configuration: goal to repos and notes, validation with error location"
```

---

### Task 3a: Commits of the week from a git repository

**Files:**
- Create: `src/wfeed_chat/git_facts.py`
- Create: `tests/conftest.py` (fixtures for building repos)
- Test: `tests/test_git_facts.py`

**Interfaces:**
- Consumes: `Week` (Task 1)
- Produces:
  - `class Commit(BaseModel): date: datetime; subject: str; files_changed: int; branch: str`, where `branch` is the ref through which the commit was reached (`%S`), without the `refs/heads/` prefix (remote ones stay as `origin/...`)
  - `class RepoFacts(BaseModel): path: str; commits: list[Commit]` (local state fields are added in Task 3b)
  - `collect_repo(path: Path, week: Week, now: datetime) -> tuple[RepoFacts | None, list[str]]`: the second element is a list of problem descriptions; `None` when the path does not exist or is not a repo. `now` is not used yet, it is needed in Task 3b; the signature is final from the start so that Task 3b does not change any calls.
- Fixtures in `conftest.py`, also used in Task 3b and Task 5:
  - autouse: `monkeypatch.setenv("GIT_CONFIG_GLOBAL", "/dev/null")` and `GIT_CONFIG_NOSYSTEM=1`, so that a global gpgsign or hooks do not break the tests
  - `git_repo(tmp_path) -> Path`: `git init -b main` with `user.name`/`user.email` set
  - `commit(repo: Path, message: str, when: str, files: dict[str, str], author_when: str | None = None) -> None`: `when` in ISO 8601 as `GIT_COMMITTER_DATE`, `author_when or when` as `GIT_AUTHOR_DATE`

- [ ] **Step 1: Write failing tests**

`WEEK = parse_week("2026-W40", date(2026, 10, 2), TZ)`, `NOW = datetime(2026, 10, 4, 12, tzinfo=TZ)`, `TZ = +02:00`.

```python
def test_week_boundaries(git_repo):
    commit(git_repo, "previous week", "2026-09-27T23:59:00+02:00", {"a.txt": "1"})
    commit(git_repo, "Zażółć gęślą", "2026-09-28T00:00:00+02:00", {"a.txt": "2", "b.txt": "x"})
    commit(git_repo, "sunday night", "2026-10-04T23:59:00+02:00", {"a.txt": "3"})
    commit(git_repo, "next week", "2026-10-05T00:00:00+02:00", {"a.txt": "4"})
    facts, _ = collect_repo(git_repo, WEEK, NOW)
    assert sorted(c.subject for c in facts.commits) == ["Zażółć gęślą", "sunday night"]
    assert {c.subject: c.files_changed for c in facts.commits}["Zażółć gęślą"] == 2
    assert all(c.branch == "main" for c in facts.commits)

def test_committer_date_not_author_date(git_repo):
    # written last week, rebased this week → counts
    commit(git_repo, "after rebase", "2026-09-30T10:00:00+02:00", {"a.txt": "1"},
           author_when="2026-09-20T10:00:00+02:00")
    # the other way round: authored this week, committed next week → does not count
    commit(git_repo, "committed later", "2026-10-06T10:00:00+02:00", {"a.txt": "2"},
           author_when="2026-09-30T10:00:00+02:00")
    facts, _ = collect_repo(git_repo, WEEK, NOW)
    assert [c.subject for c in facts.commits] == ["after rebase"]

def test_side_branch_counts(git_repo):
    commit(git_repo, "base", "2026-09-20T10:00:00+02:00", {"a.txt": "1"})
    run(["git", "-C", git_repo, "switch", "-c", "experiment"])
    commit(git_repo, "on the side", "2026-09-30T10:00:00+02:00", {"b.txt": "1"})
    run(["git", "-C", git_repo, "switch", "main"])
    facts, _ = collect_repo(git_repo, WEEK, NOW)
    assert [(c.subject, c.branch) for c in facts.commits] == [("on the side", "experiment")]

def test_other_timezone_at_boundary(git_repo):
    # 2026-09-27T22:30Z == 2026-09-28T00:30+02:00 → in the week
    commit(git_repo, "from UTC", "2026-09-27T22:30:00+00:00", {"a.txt": "1"})
    facts, _ = collect_repo(git_repo, WEEK, NOW)
    assert [c.subject for c in facts.commits] == ["from UTC"]

def test_commit_under_older_dated_tip(git_repo):
    commit(git_repo, "in the week", "2026-09-30T10:00:00+02:00", {"a.txt": "1"})
    commit(git_repo, "older date on top", "2026-09-10T10:00:00+02:00", {"a.txt": "2"})
    facts, _ = collect_repo(git_repo, WEEK, NOW)
    assert [c.subject for c in facts.commits] == ["in the week"]

def test_merge_commit_skipped(git_repo, monkeypatch):
    commit(git_repo, "base", "2026-09-20T10:00:00+02:00", {"a.txt": "1"})
    run(["git", "-C", git_repo, "switch", "-c", "feature"])
    commit(git_repo, "real work", "2026-09-29T10:00:00+02:00", {"b.txt": "1"})
    run(["git", "-C", git_repo, "switch", "main"])
    monkeypatch.setenv("GIT_COMMITTER_DATE", "2026-09-30T10:00:00+02:00")
    run(["git", "-C", git_repo, "merge", "--no-ff", "-m", "merge feature", "feature"])
    facts, _ = collect_repo(git_repo, WEEK, NOW)
    assert [c.subject for c in facts.commits] == ["real work"]

def test_empty_repo(git_repo):
    facts, _ = collect_repo(git_repo, WEEK, NOW)   # no crash
    assert facts.commits == []

def test_not_a_repo_and_missing(tmp_path):
    assert collect_repo(tmp_path, WEEK, NOW) == (None, ["not a git repository"])
    assert collect_repo(tmp_path / "missing", WEEK, NOW) == (None, ["path does not exist"])
```

- [ ] **Step 2: Run and confirm failure**

Run: `uv run pytest tests/test_git_facts.py -v`
Expected: FAIL, `ModuleNotFoundError: wfeed_chat.git_facts`

- [ ] **Step 3: Implement `collect_repo` in `src/wfeed_chat/git_facts.py`**

Commands via `subprocess.run(["git", "-c", "core.quotePath=false", "-C", path, ...], capture_output=True, text=True)`. First `git rev-parse --git-dir`: a failure gives the problem "not a git repository".

Commits: `git log --branches --remotes --no-merges --source --since-as-filter=<start - 1 day> --format=%x1e%cI%x1f%S%x1f%s --name-only`, then filter in Python with `week.start <= date < week.end`. The one-day margin catches time zone differences, the final filter is exact. Not `--since`: it stops at the first older commit and loses newer ones below it. `git log` deduplicates commits reachable from several branches by itself. Strip `refs/heads/` and `refs/remotes/` from `%S`. In an empty repo no ref matches, `git log` falls back to HEAD and exits with code 128. In that case: an empty list, no problem.

- [ ] **Step 4: Run the tests**

Run: `uv run pytest -v`
Expected: all PASS.

- [ ] **Step 5: Commit**

```bash
git add src/wfeed_chat/git_facts.py tests/conftest.py tests/test_git_facts.py JOURNAL.md
git commit -m "Git facts: commits of the week by committer date from all branches"
```

---

### Task 3b: Local state of a git repository

**Files:**
- Modify: `src/wfeed_chat/git_facts.py`
- Test: `tests/test_git_facts.py` (add tests)

**Interfaces:**
- Consumes: `collect_repo`, `RepoFacts`, fixtures from `conftest.py` (Task 3a)
- Produces: `RepoFacts` extended with `uncommitted: list[str]; unpushed: int | None; days_since_last_commit: int | None`; a new problem "no upstream, unpushed commits unknown"

- [ ] **Step 1: Write failing tests**

The same `WEEK`, `NOW`, `TZ` as in Task 3a.

```python
def test_no_upstream_is_a_problem(git_repo):
    commit(git_repo, "only one", "2026-09-30T10:00:00+02:00", {"a.txt": "1"})
    facts, problems = collect_repo(git_repo, WEEK, NOW)
    assert facts.unpushed is None
    assert problems == ["no upstream, unpushed commits unknown"]

def test_days_since_counts_all_branches(git_repo):
    commit(git_repo, "base", "2026-09-20T10:00:00+02:00", {"a.txt": "1"})
    run(["git", "-C", git_repo, "switch", "-c", "experiment"])
    commit(git_repo, "on the side", "2026-09-30T10:00:00+02:00", {"b.txt": "1"})
    run(["git", "-C", git_repo, "switch", "main"])
    facts, _ = collect_repo(git_repo, WEEK, NOW)
    assert facts.days_since_last_commit == 4   # from the side branch, not from HEAD

def test_uncommitted_and_days_since(git_repo):
    commit(git_repo, "old", "2026-09-30T10:00:00+02:00", {"a.txt": "1"})
    (git_repo / "zażółć.md").write_text("x")
    run(["git", "-C", git_repo, "mv", "a.txt", "b.txt"])
    facts, _ = collect_repo(git_repo, WEEK, NOW)
    assert sorted(facts.uncommitted) == ["b.txt", "zażółć.md"]   # no \305\274, new name after mv
    assert facts.days_since_last_commit == 4

def test_unpushed_against_local_remote(git_repo, tmp_path):
    commit(git_repo, "pushed", "2026-09-29T10:00:00+02:00", {"a.txt": "1"})
    origin = tmp_path / "origin.git"
    run(["git", "init", "--bare", origin]); run(["git", "-C", git_repo, "remote", "add", "origin", origin])
    run(["git", "-C", git_repo, "push", "-u", "origin", "HEAD"])
    commit(git_repo, "local 1", "2026-09-30T10:00:00+02:00", {"a.txt": "2"})
    commit(git_repo, "local 2", "2026-10-01T10:00:00+02:00", {"a.txt": "3"})
    facts, problems = collect_repo(git_repo, WEEK, NOW)
    assert facts.unpushed == 2 and problems == []

def test_empty_repo_local_state(git_repo):
    facts, _ = collect_repo(git_repo, WEEK, NOW)
    assert facts.days_since_last_commit is None and facts.uncommitted == []
```

- [ ] **Step 2: Run and confirm failure**

Run: `uv run pytest tests/test_git_facts.py -v`
Expected: FAIL on the new tests (missing fields in `RepoFacts`); the tests from Task 3a still PASS.

- [ ] **Step 3: Extend `collect_repo`**

The same rules for calling git as in Task 3a:
- uncommitted: `git status --porcelain=v1 -z`. Records separated by `\0`, path without the three-character prefix. For `R`/`C` the next record is the old name and must be skipped.
- unpushed: `git rev-list --count @{u}..HEAD`. A non-zero exit code gives `None` and the problem from the test.
- last commit: `git for-each-ref --sort=-committerdate --count=1 --format=%(committerdate:iso-strict) refs/heads refs/remotes`. Empty output (empty repo) gives `None`, no problem.
- `days_since_last_commit = (now - date).days`.

- [ ] **Step 4: Run the tests**

Run: `uv run pytest -v`
Expected: all PASS.

- [ ] **Step 5: Commit**

```bash
git add src/wfeed_chat/git_facts.py tests/test_git_facts.py JOURNAL.md
git commit -m "Git facts: uncommitted, unpushed, days since last commit"
```

---

### Task 4: Facts from a notes directory

**Files:**
- Create: `src/wfeed_chat/note_facts.py`
- Test: `tests/test_note_facts.py`

**Interfaces:**
- Consumes: `Week` (Task 1)
- Produces:
  - `class NoteChange(BaseModel): path: str; title: str`, where `path` is relative to the notes directory
  - `class NotesFacts(BaseModel): path: str; changed: list[NoteChange]; open_checkboxes: int`
  - `collect_notes(path: Path, week: Week) -> tuple[NotesFacts | None, list[str]]`: problems `"path does not exist"`, `"not a directory"`

- [ ] **Step 1: Write failing tests**

```python
def test_changed_in_week_with_titles(tmp_path):
    note(tmp_path, "a.md", "# Research plan\n- [ ] step\n", mtime="2026-09-30T12:00:00+02:00")
    note(tmp_path, "sub/b.md", "no heading\n", mtime="2026-09-29T08:00:00+02:00")
    note(tmp_path, "old.md", "# Old\n- [ ] x\n- [x] y\n", mtime="2026-09-01T12:00:00+02:00")
    facts, problems = collect_notes(tmp_path, WEEK)
    assert sorted((n.path, n.title) for n in facts.changed) == [("a.md", "Research plan"), ("sub/b.md", "b")]
    assert facts.open_checkboxes == 2   # from the whole directory, not only changed files
    assert problems == []

def test_skips_hidden_dirs_and_non_markdown(tmp_path):
    note(tmp_path, ".obsidian/workspace.md", "- [ ] x", mtime="2026-09-30T12:00:00+02:00")
    note(tmp_path, ".git/x.md", "- [ ] x", mtime="2026-09-30T12:00:00+02:00")
    note(tmp_path, "image.png", "- [ ] x", mtime="2026-09-30T12:00:00+02:00")
    facts, _ = collect_notes(tmp_path, WEEK)
    assert facts.changed == [] and facts.open_checkboxes == 0

def test_indented_checkboxes_count(tmp_path):
    note(tmp_path, "a.md", "  - [ ] indented\n* [ ] asterisk\n- [X] done\n", mtime="2026-09-01T00:00:00+02:00")
    assert collect_notes(tmp_path, WEEK)[0].open_checkboxes == 2

def test_missing_and_file(tmp_path):
    (tmp_path / "file.md").write_text("x")
    assert collect_notes(tmp_path / "missing", WEEK) == (None, ["path does not exist"])
    assert collect_notes(tmp_path / "file.md", WEEK) == (None, ["not a directory"])
```

(`note(root, rel, text, mtime)` is a local helper: it creates the file and sets `os.utime`.)

- [ ] **Step 2: Run and confirm failure**

Run: `uv run pytest tests/test_note_facts.py -v`
Expected: FAIL, `ModuleNotFoundError: wfeed_chat.note_facts`

- [ ] **Step 3: Implement `collect_notes` in `src/wfeed_chat/note_facts.py`**

`os.walk`, removing names that start with `.` from `dirs`; only `*.md`. A checkbox is the regex `^\s*[-*] \[ \]` with the `re.MULTILINE` flag (without it, only the first line of a file would count). The title is the first line starting with `# `, otherwise `Path.stem`. Files read with `errors="replace"`.

- [ ] **Step 4: Run the tests**

Run: `uv run pytest -v`
Expected: all PASS.

- [ ] **Step 5: Commit**

```bash
git add src/wfeed_chat/note_facts.py tests/test_note_facts.py JOURNAL.md
git commit -m "Notes facts: changed in the week and open checkboxes"
```

---

### Task 5: Snapshot and the `collect` CLI

**Files:**
- Create: `src/wfeed_chat/snapshot.py`, `src/wfeed_chat/cli.py`
- Test: `tests/test_snapshot.py`, `tests/test_cli.py`
- Modify: `README.md`: a new "Usage" section; keep the specification in the README and add below it a link to `docs/superpowers/specs/2026-10-02-weekly-collect-design.md` with one sentence saying that the scope has changed

**Interfaces:**
- Consumes: `Week`, `parse_week`, `WeekError` (1); `Sources`, `load_sources`, `ConfigError` (2); `collect_repo`, `RepoFacts` (3a, 3b); `collect_notes`, `NotesFacts` (4)
- Produces:
  - `class SourceWarning(BaseModel): goal: str; path: str; problem: str` (not `Warning`, which would shadow the built-in)
  - `class GoalFacts(BaseModel): repos: list[RepoFacts]; notes: list[NotesFacts]`
  - `class Snapshot(BaseModel): week: str; start: datetime; end: datetime; generated_at: datetime; goals: dict[str, GoalFacts]; warnings: list[SourceWarning]`
  - `build_snapshot(sources: Sources, week: Week, now: datetime) -> Snapshot`
  - `main(argv: list[str] | None = None) -> int`, subcommand `collect --config PATH --week SPEC [--out PATH]`; `--week` defaults to `current`; without `--out` JSON goes to stdout; with `--out` it creates parent directories and prints the path. Exit codes: `0` (also with warnings), `2` for `ConfigError`/`WeekError` with a message on stderr.

- [ ] **Step 1: Write failing tests**

```python
# test_snapshot.py
def test_groups_by_goal_and_collects_warnings(git_repo, tmp_path):
    commit(git_repo, "work", "2026-09-30T10:00:00+02:00", {"n.md": "# N\n"})
    file = tmp_path / "file.txt"; file.write_text("x")
    sources = Sources(goals={
        "parser-prototype": GoalSources(repos=[git_repo], notes=[git_repo]),   # the same path
        "method-paper": GoalSources(notes=[file, tmp_path / "missing"]),
    })
    snap = build_snapshot(sources, WEEK, NOW)
    p = snap.goals["parser-prototype"]
    assert len(p.repos) == 1 and len(p.notes) == 1
    assert snap.goals["method-paper"].notes == []
    assert {(w.goal, w.problem) for w in snap.warnings} >= {
        ("method-paper", "not a directory"),
        ("method-paper", "path does not exist"),
    }
    assert not any(w.goal == "parser-prototype" and "directory" in w.problem for w in snap.warnings)

# test_cli.py
def test_collect_writes_utf8_json(tmp_path, git_repo):
    commit(git_repo, "Zażółć", "<now, in the current week>", {"a": "1"})
    cfg = write_cfg(tmp_path, {"goal": {"repos": [str(git_repo)]}})
    out = tmp_path / "logs/snapshots/x.json"
    assert main(["collect", "--config", str(cfg), "--out", str(out)]) == 0
    text = out.read_text(encoding="utf-8")
    assert "Zażółć" in text                     # no \u escape
    assert json.loads(text)["goals"]["goal"]["repos"][0]["commits"][0]["subject"] == "Zażółć"

def test_bad_config_exit_2(tmp_path, capsys):
    cfg = tmp_path / "s.yaml"; cfg.write_text("goals:\n  a:\n    repo: []\n")
    assert main(["collect", "--config", str(cfg)]) == 2
    assert "repo" in capsys.readouterr().err

def test_bad_week_exit_2(tmp_path):
    cfg = write_cfg(tmp_path, {"a": {}})
    assert main(["collect", "--config", str(cfg), "--week", "next"]) == 2
```

In `test_collect_writes_utf8_json` take the commit date from `datetime.now().astimezone()` so that it falls in `--week current`.

- [ ] **Step 2: Run and confirm failure**

Run: `uv run pytest tests/test_snapshot.py tests/test_cli.py -v`
Expected: FAIL, `ModuleNotFoundError`

- [ ] **Step 3: Implement `snapshot.py` and `cli.py`**

Serialization: `json.dumps(snap.model_dump(mode="json"), ensure_ascii=False, indent=2)`. `cli.main` calls `parse_week(spec, date.today())` and `build_snapshot(..., datetime.now().astimezone())`.

- [ ] **Step 4: Run everything and check by hand**

Run: `uv run pytest -v`
Expected: all PASS.

Run: `uv run wfeed-chat collect --config sources.example.yaml --week last`
Expected: exit code 0, JSON on stdout, `path does not exist` warnings for the made-up paths.

Check on a real repository (each item yes/no). A temporary configuration outside the repo, e.g. in a temporary directory, with a single goal `course` and `repos: [~/kursy/ai-engineer-zoomcamp/course]` (a public repo, nothing private):

Run: `uv run wfeed-chat collect --config <temporary>.yaml --week last`
- [ ] the commit list matches `git -C ~/kursy/ai-engineer-zoomcamp/course log --branches --remotes --since=... --until=...` for the same week (by committer date);
- [ ] `unpushed` and `uncommitted` match `git status` in that repo;
- [ ] branch names and Polish characters in subjects are readable, no `\u` and no `\305`.

A mismatch is a bug to fix in this task, before the commit. The result of the check goes into the `JOURNAL.md` entry.

- [ ] **Step 5: Commit**

```bash
git add src/wfeed_chat/snapshot.py src/wfeed_chat/cli.py tests/test_snapshot.py tests/test_cli.py README.md JOURNAL.md
git commit -m "wfeed-chat collect: per-goal fact snapshot with warnings"
```

---

### Task 6: `/tydzien` in the assistant's private directory

Outside this repo: files in the assistant's private directory (hereafter `$ASSISTANT`; the person executing the plan knows the real path), which has no remote. **Nothing from here goes into the course repo.** The private files are in Polish and stay in Polish.
Following `$ASSISTANT/CLAUDE.md`, every change is shown as a diff and written only after the user's consent.

**Files:**
- Modify: `$ASSISTANT/.claude/commands/tydzien.md`
- Create: `$ASSISTANT/sources.yaml` (skeleton with goal ids; the user fills in the paths)
- Create: `$ASSISTANT/logi/snapshots/` (directory)

**Interfaces:**
- Consumes: `wfeed-chat collect --config $ASSISTANT/sources.yaml --week <spec> --out $ASSISTANT/logi/snapshots/<YYYY-Www>.json` (Task 5)

**Acceptance criteria** (checked at the first real `/tydzien`, each yes/no):
- [ ] Every item in the "Plan na …" section ends with the goal id in parentheses, e.g. `(parser-prototype)`, or `(inne)` ("other") when it does not belong to any goal. The id is one of the keys in `sources.yaml`.
- [ ] In step 5, for a goal that had a completed plan item (`[x]` or `[~]`), the assistant mentions that item next to the movement from the data.
- [ ] A goal with no movement in the data but with a completed plan item does not end up on the "no movement" line.
- [ ] Unfinished items (`[ ]` and `[~]`) do not carry over to the next plan automatically. In step 6 the assistant lists them and asks about each one: carry over, change or drop.
- [ ] An item that is unfinished for the third week in a row is named plainly by the assistant ("third week in the plan"), without judgement and without suggesting a reason.
- [ ] Last week's plan is reviewed item by item; every goal with movement references a specific commit, note or comment.
- [ ] The weekly log can be read without the chat, and it was written only after consent.
- [ ] The list of changed notes contains only notes I actually worked on this week. A change is detected by the file modification time (Task 4), which is also touched by syncing, `git pull` and copying. If the list contains notes I did not work on, that is a signal to change the method, not a bug in Task 4.

**Out of scope:** deadline and owner for a plan item, item priorities, automatically counting how many weeks an item has been pending (the assistant reads the previous logs itself).

- [ ] **Step 1: Install the CLI so that it is visible outside the venv**

Run: `uv tool install --python 3.14 --editable ~/kursy/ai-engineer-zoomcamp/course/with-chat-assistant`
Expected: `wfeed-chat --help` works from any directory.

- [ ] **Step 2: Rewrite `tydzien.md` following steps 1–7 of the spec ("Components" section, point 4)**

Keep the `description` frontmatter and the tone of the current version (no judgement, one question at a time). Include:
- the exact command from Interfaces;
- reading the latest `logi/YYYY-Www.md` before the current week;
- the short version at energy 1–2;
- the log format from the spec, section "logi/YYYY-Www.md";
- checking that goal ids match: `sources.yaml` ↔ the table in `kontekst.md`;
- reviewing against the nearest monthly milestone;
- the goal id in parentheses on every plan item and the user's decision on every unfinished item (see "Acceptance criteria").

- [ ] **Step 3: Show the diff to the user, write it after consent**

- [ ] **Step 4: Dry run**

Run: `wfeed-chat collect --config $ASSISTANT/sources.yaml --week last`
Expected: exit code 0. A goal without filled-in paths is valid (Task 2: `repos` and `notes` default to empty) and has empty fact lists. Exit code 2 with a readable message, not a traceback, only for an error in the file (unknown key, wrong type, invalid YAML).

- [ ] **Step 5: Entry in `JOURNAL.md` (course repo), without private paths, and commit the journal**

```bash
git add JOURNAL.md
git commit -m "Journal: hooking the collector into the weekly ritual"
```

---

## Outside this plan

- **Goals for the current quarter with monthly milestones in `kontekst.md`** and the paths in `sources.yaml`: a separate conversation with the user, a prerequisite for the first real `/tydzien`.
- `/miesiac`, `/kwartal` and `collect --month`: the "Next steps" section of the spec, after about 4 weeks of logs.
