from wfeed.collect.git_source import collect_repo


def test_only_commits_inside_the_window_are_collected(repo_spec, window, settings):
    activity = collect_repo(repo_spec, window, settings)

    assert activity.ok, activity.error
    assert [c.subject for c in activity.commits] == ["feat: dwie funkcje"]
    assert activity.branch == "main"


def test_churn_and_files_are_counted(repo_spec, window, settings):
    activity = collect_repo(repo_spec, window, settings)
    commit = activity.commits[0]

    assert commit.files == ["kod.py"]
    assert commit.insertions == 6
    assert commit.deletions == 0
    assert commit.churn == 6


def test_working_tree_noise_is_reported(repo_spec, window, settings):
    activity = collect_repo(repo_spec, window, settings)

    assert activity.dirty_files == 1          # brudny.txt
    assert activity.unpushed_commits == 0     # brak upstreamu
    assert activity.last_commit_date is not None


def test_diff_sample_contains_the_change(repo_spec, window, settings):
    activity = collect_repo(repo_spec, window, settings)

    assert "def a():" in activity.diff_sample
    assert not activity.diff_truncated


def test_diff_sample_respects_the_budget(repo_spec, window, settings):
    settings.max_diff_bytes = 40
    activity = collect_repo(repo_spec, window, settings)

    assert len(activity.diff_sample) <= 40
    assert activity.diff_truncated


def test_missing_repo_degrades_instead_of_raising(repo_spec, window, settings, tmp_path):
    repo_spec.path = tmp_path / "nie-ma-takiego"
    activity = collect_repo(repo_spec, window, settings)

    assert not activity.ok
    assert "nie jest repozytorium git" in activity.error
    assert activity.commits == []
