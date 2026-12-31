# Weekly goal review: fact collector + conversational ritual

Date: 2026-10-02 · Status: approved in conversation, awaiting review of this document

## Goal

Once a week, review progress against **quarterly goals** (the main purpose), agree on a plan
for the next week, and notice goals where nothing is happening. The assessment happens in
a conversation with the assistant in Claude Code, not in an API call. The code only
collects facts.

## Departure from the shared specification

The shared specification in `README.md` assumes the tool sends data to a model itself
(point 3) and renders HTML (point 5). After brainstorming, both points were dropped:

- the assessment is done by the assistant in conversation, without the API,
- the output is a markdown file in the assistant's private directory, without an HTML report.

This is a result of the iterative method, not a change of task. How it happened is
described in `JOURNAL.md`, entry 1.

## Decisions

| Area | Decision |
|---|---|
| Purpose | review against goals (main), weekly plan, "no movement" signal |
| Sources | local git repositories + notes directories **and** the user's comment in conversation |
| Structure | area → 1–3 quarterly goals; review per goal |
| Goal record | one sentence + deadline + "done" criterion |
| Monthly level | monthly milestones under each quarterly goal (date + criterion); the week is reviewed against the nearest milestone |
| Assessment | **no verdict and no scale**: a description of what moved relative to the criterion and the deadline |
| Plan | the assistant proposes, the user edits or approves, reviewed a week later |
| Ritual | the `/tydzien` command in the assistant's private directory (Claude Code) |
| Memory | files, not chat history |
| Data scope | only projects on this computer; work projects are out |

## Components

### 1. `wfeed-chat collect` (this repository)

Input: a sources file (`sources.yaml`) and an ISO week (`current`, `last`, `-N`, `YYYY-Www`).
Output: `snapshot.json` containing facts only, grouped per goal:

- commits in the week from all local and remote branches: committer date, repo,
  branch, subject, number of files changed; merge commits are left out,
- uncommitted files, commits not pushed to upstream,
- days since the last commit in each repo,
- `.md` notes changed in the week (path, title = first heading or file name),
- number of open checkboxes `- [ ]` in each notes directory,
- `warnings`: a list of problems with the sources (see below).

No diffs. The assistant in Claude Code opens files itself when the conversation needs it.
The snapshot is an inventory, not content.

The collector knows nothing about the user's projects. Everything comes from configuration;
the repository only contains `sources.example.yaml` with made-up names.

### 2. `sources.yaml` (assistant's private directory)

Maps a goal id to paths. Contains no goal descriptions.

```yaml
goals:
  parser-prototype:
    repos: [~/projects/parser]
    notes: [~/notes/parser]
  method-paper:
    notes: [~/notes/paper]
```

### 3. `kontekst.md` (private, already exists)

The quarterly goals table gets the columns **id**, **deadline** and **"done" criterion**.
The `id` must match a key in `sources.yaml`. This file is read by the assistant, not the parser.

Below the table, per goal, a list of monthly milestones (optional but recommended).
The private files are written in Polish, so the examples keep their Polish wording:

```markdown
**parser-prototype** — kamienie:
- do 31.10: parser czyta format wejściowy bez błędów na 10 próbkach
- do 30.11: parser przechodzi 50 próbek
```

A goal without milestones is reviewed against its quarterly deadline.

### 4. `.claude/commands/tydzien.md` (private, already exists, to be extended)

Flow:

1. **Energy** (1–5). At 1–2, a short version: only steps 2 and 6.
2. **Comment** from the user: what she did, including what is not visible in files,
   plus the latest entry from `inbox-z-pracy.md`.
3. **Data**: run `wfeed-chat collect`, read the snapshot and the previous log.
4. **Review of last week's plan**: `[x]` / `[~]` / `[ ]`, without judgement.
   A reason for `[ ]` is optional.
5. **Goals**: for each goal with movement, 1–2 sentences on what moved towards the
   **nearest monthly milestone** (or the quarterly criterion when there are no milestones)
   and how much time is left until its date. Goals without movement go on a single line,
   without comment.
6. **Plan**: a proposal of 1–3 items that the user edits or approves. Each item has the
   goal id in parentheses, or `(inne)` ("other"). Unfinished items from the previous plan do not
   carry over automatically: for each one the user decides whether to carry it over,
   change it or drop it.
7. **Save**: a diff to `logi/YYYY-Www.md` and a row in the log in `kontekst.md`, written
   only after consent.

### 5. `logi/YYYY-Www.md` (private)

In Polish, like the rest of the private files: *Energia* = energy, *Komentarz* = comment,
*rozliczenie* = review, *Cele* = goals, *bez ruchu* = no movement, *Plan na* = plan for.

```markdown
# 2026-W40
Energia: 3

## Komentarz
…

## Plan z W39 — rozliczenie
- [x] …
- [~] … — połowa
- [ ] … — powód: …

## Cele
- parser-prototype (kamień do 31.10: 10 próbek bez błędów; kwartał do 15.12): …
- bez ruchu: method-paper

## Plan na W41
- [ ] … (parser-prototype)
- [ ] … (inne)
```

The only structure read in the following week is the checkboxes in the "Plan na …" section.

## Error handling

| Situation | Behaviour |
|---|---|
| path does not exist / directory is not a git repo | entry in `warnings`, the rest is still collected |
| invalid `sources.yaml` (unknown key, missing `goals`, wrong type) | error with a message pointing to the location, no snapshot, non-zero exit code |
| repo without upstream | no unpushed count, entry in `warnings` |
| id in `sources.yaml` missing from `kontekst.md` (or the other way round) | caught by the assistant in conversation; the CLI does not read `kontekst.md` |
| no log from the previous week | the assistant skips step 4 and says so explicitly |

## Tests (pytest)

- A real git repo in `tmp_path`: commits with a set committer date, an uncommitted file,
  an unpushed commit against a second local repo acting as the remote.
- ISO week boundaries: a commit on Sunday at 23:59 is in the week, one on the following
  Monday at 00:00 is not.
- Notes: mtime inside and outside the week, counting `- [ ]` checkboxes (not `- [x]`).
- `sources.yaml`: valid, with an unknown key, with a non-existent path (a warning, not an error).
- The conversational ritual is not tested automatically. The first real run of `/tydzien`
  is the verification.
- Tests and examples use made-up names and paths only.

## Scope of the first version

In scope: `collect`, `sources.example.yaml`, the extended `tydzien.md`, id, deadline and
criterion columns in the goals table, monthly milestones under goals.

Out of scope: diffs in the snapshot, HTML report, API calls, automatic scheduling,
trends across weeks, Zotero, monthly and quarterly reviews (see "Next steps").

The `anthropic` dependency in `pyproject.toml` is no longer needed and will be removed.

## Prerequisite (outside the code)

Before the first `/tydzien`: set goals for the current quarter (id, deadline, criterion,
milestones for the coming months) in `kontekst.md` and fill in `sources.yaml`. Goals from
previous quarters have expired.

## When we consider it working

- `/tydzien` goes through all steps on real data.
- Every goal with movement references a specific commit, note or comment.
- Last week's plan is reviewed item by item.
- The weekly log can be read without the chat.

## Next steps (after the first month of logs)

The decision to build them is made after about 4 real runs of `/tydzien`, once it is
clear what is missing in practice. The direction is already set:

- **`/miesiac`**: reads the weekly logs for the month and the monthly milestones, reviews
  the milestones (`[x]` / `[~]` / `[ ]`), proposes milestones for the next month for
  approval and writes `logi/YYYY-MM.md` after consent.
- **`/kwartal`**: reads the monthly logs, reviews quarterly goals against their "done"
  criteria and leads the goal setting for the next quarter.
- **`wfeed-chat collect --month YYYY-MM`**: the same snapshot for a monthly period, added
  together with `/miesiac`. The collector's data model does not change, only the time window.
