# with-chat-assistant

The same task as in `../one-shot`: a tool for weekly feedback on my own projects. The
difference is in the method of building it, not in the goal.

- **one-shot**: one prompt, one session, a complete specification up front. The model got
  the context of the environment and built everything, including tests, before a single
  question about an implementation detail was asked.
- **with-chat-assistant** (this directory): building in dialogue: a small step, a run,
  a fix, the next step. Decisions are made along the way, not at the start.

The point of the comparison is that both start from the same specification and the same
environment. If their results differ, the difference comes from the method.

## What we compare

Filled in while working: we do not guess up front.

| Dimension | one-shot | with-chat-assistant |
|---|---|---|
| Time to the first working run | | |
| Number of conversation turns | | |
| Lines of production code / tests | | |
| Tests passing at the end | | |
| Bugs found only when running | | |
| Design decisions made by the model without asking | | |
| Things that had to be undone | | |

## Journal

The build process is recorded in [`JOURNAL.md`](JOURNAL.md): that is the real artifact of
this directory. The code shows *what* was built; the journal shows *why this way* and where
the iterative method worked better or worse than a single shot.

## Specification (shared by both approaches)

A CLI tool that once a week:

1. reads a configured list of projects, where a project = a set of local git repositories
   plus markdown notes directories, described by a one-sentence goal,
2. collects their activity for an ISO week (Monday–Sunday): commits, line changes,
   movement in notes, warning signals such as uncommitted files,
3. sends the collected material to a model and gets structured feedback: project status,
   what moved, risks, 1–3 actions for next week,
4. reviews the plan proposed a week earlier,
5. renders the report to markdown and to an HTML page.

Data collection must work without access to the model: a report made of facts alone is
a valid result, not a fallback mode.

## Running

```bash
uv venv --python 3.11 .venv
uv pip install --python .venv/bin/python -e ".[dev]"
.venv/bin/python -m pytest
```
