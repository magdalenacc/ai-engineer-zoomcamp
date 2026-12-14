# ai-engineer-zoomcamp: course work

Course work for [AI Dev Tools Zoomcamp](https://github.com/DataTalksClub/ai-dev-tools-zoomcamp)
(DataTalksClub). Three directories, each self-contained.

| Directory | What it is |
|---|---|
| [`one-shot/`](one-shot) | A tool for weekly feedback on my own projects, built in a single session from a complete specification given up front. Works. |
| [`with-chat-assistant/`](with-chat-assistant) | The same task built iteratively, in dialogue with an assistant, together with a decision journal. |
| [`homework/`](homework) | Homework, module by module. |

## Why compare one-shot and iterative

The first two directories solve the same task with different methods. They start from the
same specification and the same environment: the same git repositories, the same notes
directories, the same model. If the results differ, the difference comes from the way of
working, not from the task.

Conclusions from the comparison go into [`with-chat-assistant/README.md`](with-chat-assistant/README.md),
and the process into [`with-chat-assistant/JOURNAL.md`](with-chat-assistant/JOURNAL.md).

## Course project

It lives in a separate repository, because it continues after the course:
[notes-consistency-checker](https://github.com/magdalenacc/notes-consistency-checker).

## Each directory is self-contained

Separate `pyproject.toml`, separate environment, separate tests. Nothing is imported
across directories: they share a specification, not code.

```bash
cd one-shot
uv venv --python 3.11 .venv
uv pip install --python .venv/bin/python -e ".[dev]"
cp projects.example.yaml projects.yaml
.venv/bin/python -m pytest
```

## Language

Everything in this repository is in English, except `one-shot/` code and output, which
were built in Polish and are kept as they are, as the comparison baseline. The early
commit messages are in Polish too.
