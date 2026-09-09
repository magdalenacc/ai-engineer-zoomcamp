"""Odczyt aktywności z repozytorium git przez porcelanowe komendy."""

from __future__ import annotations

import subprocess
from datetime import datetime
from pathlib import Path

from wfeed.config import RepoSpec, Settings
from wfeed.snapshot import Commit, RepoActivity

# Separatory rekordów i pól — znaki sterujące, których nie ma w treści commitów.
_REC = "\x1e"
_FLD = "\x1f"
_FORMAT = _REC + _FLD.join(["%H", "%cI", "%an", "%ae", "%s", "%b"])


class GitError(RuntimeError):
    pass


def _git(repo: Path, *args: str, check: bool = True) -> str:
    result = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        errors="replace",
        timeout=120,
    )
    if check and result.returncode != 0:
        raise GitError(f"git {' '.join(args[:2])} → {result.stderr.strip()[:200]}")
    return result.stdout


def _parse_log(raw: str, limit: int) -> list[Commit]:
    """Parsuje `git log --numstat` z własnym formatem rekordu.

    Rekord ma postać: <sep>sha|data|autor|mail|temat|body\n<linie numstat>
    """
    commits: list[Commit] = []
    for chunk in raw.split(_REC):
        if not chunk.strip():
            continue
        header, _, numstat = chunk.partition("\n")
        fields = header.split(_FLD)
        if len(fields) < 6:
            continue
        sha, iso_date, author, email, subject, body = fields[:6]

        files, insertions, deletions = [], 0, 0
        for line in numstat.splitlines():
            parts = line.split("\t")
            if len(parts) != 3:
                continue
            added, removed, path = parts
            # "-" oznacza plik binarny; liczymy go jako zmieniony, ale bez churnu.
            insertions += int(added) if added.isdigit() else 0
            deletions += int(removed) if removed.isdigit() else 0
            files.append(path)

        commits.append(
            Commit(
                sha=sha[:12],
                author=author,
                email=email,
                date=datetime.fromisoformat(iso_date),
                subject=subject.strip(),
                body=body.strip()[:1000],
                files_changed=len(files),
                insertions=insertions,
                deletions=deletions,
                files=files[:50],
            )
        )
        if len(commits) >= limit:
            break
    return commits


def _diff_sample(repo: Path, shas: list[str], spec: RepoSpec, budget: int) -> tuple[str, bool]:
    """Diff tygodnia obcięty do budżetu znaków, bez plików generowanych."""
    if not shas:
        return "", False

    args = [
        "log", "--no-merges", "--patch", "--unified=3", "--no-color",
        "--pretty=format:%n=== %h %s ===",
        f"{shas[-1]}^..{shas[0]}" if len(shas) > 1 else f"{shas[0]}^!",
        "--",
        *spec.exclude_paths,
    ]
    try:
        raw = _git(repo, *args)
    except GitError:
        # Pierwszy commit w repo nie ma rodzica — wtedy diff pomijamy.
        return "", False

    if len(raw) <= budget:
        return raw, False
    return raw[:budget], True


def _upstream_gap(repo: Path) -> int:
    out = _git(repo, "rev-list", "--count", "@{upstream}..HEAD", check=False).strip()
    return int(out) if out.isdigit() else 0


def collect_repo(spec: RepoSpec, window, settings: Settings) -> RepoActivity:
    repo = spec.path
    activity = RepoActivity(name=spec.label, path=str(repo))

    if not (repo / ".git").exists():
        activity.ok = False
        activity.error = f"{repo} nie jest repozytorium git"
        return activity

    try:
        activity.branch = _git(repo, "rev-parse", "--abbrev-ref", "HEAD").strip()

        log_args = [
            "log", "--no-merges", "--numstat", f"--pretty=format:{_FORMAT}",
            f"--since={window.since_iso}", f"--until={window.until_iso}",
        ]
        if spec.branches == "all":
            log_args.append("--all")
        activity.commits = _parse_log(_git(repo, *log_args), settings.max_commits)

        shas = [c.sha for c in activity.commits]
        activity.diff_sample, activity.diff_truncated = _diff_sample(
            repo, shas, spec, settings.max_diff_bytes
        )

        dirty = _git(repo, "status", "--porcelain").strip()
        activity.dirty_files = len(dirty.splitlines()) if dirty else 0
        activity.unpushed_commits = _upstream_gap(repo)

        last = _git(repo, "log", "-1", "--pretty=format:%cI", check=False).strip()
        if last:
            activity.last_commit_date = datetime.fromisoformat(last)
    except (GitError, subprocess.TimeoutExpired, ValueError) as exc:
        activity.ok = False
        activity.error = str(exc)[:300]

    return activity
