# wfeed: weekly feedback on your own projects

Once a week it collects traces of your work from local git repositories and notes
directories, sends them to Claude and returns feedback: what moved, what is stuck, what is
worth doing next week, plus a review of the plan from a week ago.

It is not a `git log` summary. The model gets **the goal of each project** and judges the
week through it: 40 commits fixing typos is not a week of work towards the goal.

> This directory is the baseline for the comparison with `../with-chat-assistant`, so it is
> kept exactly as it was built: the code, the prompts and the report are in Polish. Only
> this README has been translated.

## How it works

```
projects.yaml ──► collect ──► snapshot.json ──► analyze ──► feedback.json ──► report ──► .md + .html
                  (git,                          (Claude,
                   notes)                         structured output)
```

The three layers are separated on purpose:

- **collect** does not touch the model: it is a pure function from the state of the disk
  to JSON. It can be tested, replayed and inspected without spending a penny.
- **analyze** is the only place that talks to the API. The result is enforced by a schema
  (`output_format`), so the report never gets loose text to parse.
- **report** renders saved data. Changing the look does not require asking the model again.

Snapshots stay on disk, so the feedback for week N+1 can review the plan from week N.

## Installation

```bash
uv venv --python 3.11 .venv
uv pip install --python .venv/bin/python -e ".[dev]"
```

Project configuration (the file with your paths does not go into the repo):

```bash
cp projects.example.yaml projects.yaml
```

API credentials:

```bash
ant auth login          # or: export ANTHROPIC_API_KEY=...
```

## Usage

```bash
wfeed run                       # collect + analyze + render the current week
wfeed run --week last           # the same for the previous week
wfeed collect                   # data collection only
wfeed analyze                   # analysis of the collected snapshot only
wfeed report --no-llm           # a report of facts only, without the model
wfeed report --to ~/Documents/"Obsidian Vault"/Notatki   # copy of the note into the vault
wfeed show                      # which weeks have already been collected
```

### Without API credits

`wfeed analyze` calls the model through the API and pays for tokens. If you do not want
to pay, the same path splits into two steps with a chat assistant in between:

```bash
wfeed brief                     # writes brief/<week>.brief.md
# …you hand the brief to the assistant and save the answer as
#   brief/<week>.feedback.json
wfeed ingest                    # validates against the schema and saves it like an API result
wfeed report
```

The brief contains the instruction, the response schema with the allowed field values,
and the full data for the week. `ingest` validates the response with **the same pydantic
model** that the API uses to enforce the structure, so both paths produce an identical
object and the renderer cannot tell them apart. The `brief/` directory is in `.gitignore`.

Choosing the week: `--week current` (default), `last`, `-3` (three weeks back) or
`2026-W37`. The week is an ISO week: Monday–Sunday.

Without the installed script: `.venv/bin/python -m wfeed …`.

## Configuration

`projects.yaml` describes what a project is and where to read signals from:

```yaml
projects:
  - name: Projekt badawczy
    goal: >
      Działający pipeline przetwarzania danych od surowego wejścia do wyników
      i artykuł opisujący metodę. Cel na kwartał: pierwsze wyniki na realnym zbiorze.
    repos:
      - path: ~/praca/pipeline
      - path: ~/praca/eksperymenty
    notes:
      - path: ~/praca/notatki-badawcze
```

(The example is in Polish, like `projects.example.yaml`: "a research project; a working
data pipeline from raw input to results and a paper describing the method; quarterly goal:
first results on a real dataset".)

The tool knows nothing about what you work on: everything comes from `projects.yaml`,
which stays on your disk. The repository only contains a neutral example.

`goal` is the most important field: without it the model can only summarize activity.
The same directory can be both a repository and a notes source: commits tell you about
pace, notes about direction.

Useful settings in `settings`:

| key | meaning |
|---|---|
| `max_diff_bytes` | how many characters of diff per project go to the model (default 30,000) |
| `max_notes` | how many touched notes to describe per directory |
| `effort` | the model's reasoning depth (`low`…`max`) |
| `data_dir` / `out_dir` | where snapshots and reports go |
| `context` | who is working and in what circumstances: goes into the prompt as context |

## What the tool counts as a signal

Besides the obvious commits and churn, it collects things that usually slip by:

- **uncommitted files**: work that exists only on your disk,
- **commits not pushed to the remote**: work that exists only locally,
- **days since the last commit** in projects that were quiet this week,
- **open checkboxes in the whole notes directory**, not only in files touched this
  week: the long tail of unfinished things grows independently of current work,
- **a diff sample**, so the feedback can be about the code, not only statistics.

Date filtering uses the **committer** date, not the author date, the same as
`git log --since`. After a rebase, what counts is the moment the work landed in the tree.

## Cost

One `analyze` run is about 40k input tokens (with `max_diff_bytes: 30000` and six projects)
and a few thousand output tokens. The fixed system instruction is cached between weeks.
The report shows token usage in its footer, so you can see whether the budget is slipping.

Collecting and rendering are free: `wfeed report --no-llm` gives the full facts without
the API, and the `brief` → `ingest` path gives full feedback without a single API request.

## Tests

```bash
.venv/bin/python -m pytest
```

The collector tests build a real git repository in `tmp_path`, so they check git's
behaviour, not a mock. The analysis tests substitute the client: they do not call the API.

## Limitations

- The diff is truncated to the budget, so the model sees a fragment of the week and is
  told so in the prompt. For very large weeks it is worth raising `max_diff_bytes`.
- Notes activity is based on file modification time. Moving a file or a `git checkout`
  refreshes the mtime and raises a false alarm.
- The tool reads local directories only. Work that is not on disk (comments in merge
  requests, meetings, emails) is invisible to it.
