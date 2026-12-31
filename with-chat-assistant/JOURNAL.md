# Build journal

One entry per conversation turn that changed something in the code or the plan. An entry
without a decision or without consequences is not an entry: this is material for comparing
methods, not a changelog.

Entries 0–8 were written in Polish and translated on 2026-12-14 (entry 9). Prompts are
quoted in translation, and file names are the current ones.

Format:

```
## [number] — [what we did]
**Prompt:** what I asked for (brief but faithful)
**Outcome:** files, functions, tests
**Decision:** what the model settled itself and what it referred back to me
**Correction:** what had to be undone or reworked, and why
```

---

## 0 — starting point

**Prompt:** —
**Outcome:** empty repo, specification copied from `../one-shot` into the README.
**Decision:** we start from the same specification, so that the comparison measures the
method, not a difference in requirements.
**Correction:** —

## 1 — brainstorming the scope (2026-10-02)

**Prompt:** "Help me define the scope precisely. Give different options, ask one question
at a time, be concise" (as in the workshop from 19:35).
**Outcome:** `docs/superpowers/specs/2026-10-02-weekly-collect-design.md`. No code.
**Decision:** 10 questions, each with options and the model's recommendation. I settled all
of them; the model only proposed defaults. My choices differed from the recommendation
twice: a ritual in conversation with the assistant instead of a note in Obsidian, and
dropping the verdict instead of a softened scale.
**Correction:** along the way it turned out that I already have a private assistant with
a `/tydzien` ("week") command. Instead of building a ritual from scratch, the tool became
a fact collector for that command. Because of that, **the specification stopped being
shared with one-shot**: the API call and the HTML report were dropped. First observation
for the comparison: the iterative method changed not only how the tool is built but the
task itself. One-shot built exactly what it was asked for.

## 2 — reviewing the plan before execution (2026-10-19)

**Prompt:** "Let's review the plan first": a review of the 2026-10-02 plan against the
specification, before anything is implemented.
**Outcome:** fixes in `docs/superpowers/plans/2026-10-02-weekly-collect.md` and one sentence
in the specification. No code.
**Decision:** the model found gaps in the tests and edge cases, and referred one decision
back to me: count commits only from HEAD, or from all branches. I chose all branches, with
the branch name on each commit, because the tool is meant to answer whether anything moved
on a goal, and work on a side branch is movement too. The model refined it itself:
`--branches --remotes` instead of `--all`, because `--all` pulls in the stash (`refs/stash`).
**Correction:** the plan had gone through its own self-review and still had holes that
only showed up when read with knowledge of the environment:
- the DST change week (W43, 25.10): the tests used a fixed `+02:00`;
- the "by committer date" test set both dates to the same value, so it distinguished nothing;
- `git status` quotes Polish file names as `\305\274`;
- no test for a missing configuration file (traceback instead of exit code 2);
- no "Sunday 23:59" boundary, which the specification required.
Observation for the comparison: in one-shot nobody read the plan, so none of this would
have been noticed before the first run.

## 3 — splitting work between models (2026-10-19)

**Prompt:** "What can we delegate to Sonnet/Perplexity? We care about accuracy, but also
about saving tokens."
**Outcome:** an assignment of the plan's tasks. No code.
**Decision:** the selection criterion: the more precisely the plan specifies a task (ready
tests), the cheaper the executor can be, because accuracy is decided by the tests, not
the model.
- Sonnet (one agent, sequentially): Tasks 1, 2, 4, 5. Five goes last because it depends on three.
- Opus (main session): Task 3 (git), the most subtleties that can slip through despite
  green tests; Task 6 (`/tydzien`), because it needs private context and my consent.
- After each Sonnet task, Opus reads only the diff and the pytest output, not the whole
  implementation.
- One agent for four tasks instead of one agent per task: every new agent starts without
  context and reads the plan and the specification (~10k tokens), which for small tasks
  costs as much as the work itself.
- Perplexity: no use. Git and Python behaviour is cheaper and more reliable to check
  locally, library docs through context7.
**Correction:** —
**To measure:** how many post-review fixes the Sonnet tasks needed versus the Opus task.
Add the result in the execution entries.

## 4 — the spec versus the workshop: user level and implementation (2026-11-02)

**Prompt:** compare our specification with the 17:45 chapter of the recording (from
a local transcript, which is not in the repo).
**Outcome:** this entry. No changes to the specification and no code.
**Decision:** Alexey separates the project specification (what the tool does from the
user's point of view, no technology) from feature specifications (per task). Our spec mixes
these levels in about 20% of its content: the list of `snapshot.json` fields, rows about
CLI exit codes in error handling, the Tests section, a line about the `anthropic`
dependency. All of these details are already in the plan. The spec stays unchanged
because, as the workshop says (48:03), the plan and the specification are a seed for the
tasks and go stale once the tasks exist. Rewriting it now would not change a single line
of code.
**Correction:** —
**Takeaway:** we write the acceptance criteria for Task 6 (`/tydzien`) at the user level
only. Implementation details belong in the plan.

## 5 — acceptance criteria for Task 6 (2026-11-02)

**Prompt:** compare the flow of `/tydzien` with the retrospective process from the
workshop (24:37–29:53) and add the two gaps found to the criteria of Task 6.
**Outcome:** the "Acceptance criteria" and "Out of scope" sections in Task 6 of the plan;
step 6 and the log example in the specification. No code.
**Decision:** the model pointed out two gaps, I settled both (choosing its recommendations):
- a plan item carries the goal id in parentheses, or `(inne)` ("other"), so that step 5 can
  connect a completed plan item with movement on a goal. In Alexey's version an action has
  a description, an owner and a deadline; for us an owner makes no sense, but the link to
  a goal was missing;
- unfinished items do not carry over automatically: for each one I decide whether to carry
  it over, change it or drop it. After three weeks in a row the assistant says so plainly,
  without judgement.
Criteria in a yes/no format (workshop, 1:16:54: "you can point at the screen and say yes
or no"), at the user level only, following the takeaway from entry 4.
**Correction:** the specification was changed despite the decision in entry 4, because
this is a new user-level decision, not moving an implementation detail.

## 6 — stack options after the fact (2026-12-02)

**Prompt:** the prompt from the workshop (37:08): "read the plan, propose several stack
options and explain each, no code". In Alexey's version the stack is chosen before the plan;
ours was already in the plan, so this was a check of a decision, not a choice from scratch.
**Outcome:** nothing in the files apart from this entry.
**Decision:** the model laid out four options:
- A: Python + pydantic + PyYAML + `git` via `subprocess` + argparse (the current plan),
- B: stdlib only (`tomllib`, dataclasses), zero dependencies, at the cost of manual
  validation and changing the spec to a TOML sources file,
- C: GitPython/pygit2 + Typer: a nicer API, but the same edge cases to handle and worse
  isolation of git configuration in tests,
- D: no collector, Claude calls `git log` itself in `/tydzien`: zero code, but
  non-repeatable week boundaries, branches and time zones, no tests.
Go/Rust/Node rejected straight away. Recommendation A, because the spec requires
configuration errors that point to the location, and pydantic gives that. I chose A,
the plan stays unchanged.
**Correction:** —

## 7 — line-by-line stack review, everything via uv (2026-12-02)

**Prompt:** following the workshop (around 46:00): question every line of the technical
decisions, because the model has a knowledge cutoff and may have given outdated versions.
Then: "everything via uv".
**Outcome:** changes in the plan (Tech Stack, Global Constraints, Task 1 step 1 and commit,
Task 6 step 1, all test commands). No code.
**Decision:** the model checked versions on PyPI and endoflife.date, and what is installed:
- pydantic (2.14), PyYAML (6.0.4), pytest (9.2), hatchling, git flags (2.53), argparse,
  `zoneinfo` unchanged; we do not raise the lower bounds, exact versions are held in `uv.lock`;
- Python 3.11 → **3.14**: the only 3.11 on the computer is Anaconda's (3.11.5), and
  `uv venv --python 3.11` would pick it, as happened in `one-shot/`. 3.14 is on the system,
  supported until 2030; 3.15 is newer but gives nothing and would have to be downloaded;
- I added: everything via uv. Hence `.python-version`, `uv sync`, `uv run pytest`,
  `[dependency-groups] dev` instead of extras, `uv.lock` in the repo, `uv tool install --python 3.14`.
**Correction:** the README assumes "the same environment" as `one-shot/`, which runs on
Anaconda's 3.11. The Python version difference is now explicit; it should not affect the
comparison of methods, but it has to be remembered for the comparison table.

## 8 — reviewing the plan as a backlog (2026-12-14)

**Prompt:** following the workshop (48:03): the plan becomes a backlog of tasks, each of
which is independent, fits in one session, is neither too small nor too big, and is
a concrete feature with a goal, judged from the product perspective rather than the
technical one. We went through the plan's 6 tasks one by one, each against these criteria.
**Outcome:** changes in the plan (Task 3 split, a check on a real repository in Task 5,
a new criterion and a corrected expectation in Task 6), one sentence in the specification.
No code.
**Decision:** I settled all of them, each time in line with the model's recommendation:
- **slicing by layers stays** (week → configuration → git → notes → snapshot and CLI →
  `/tydzien`). Alexey's tasks are vertical, each gives something you can run. Here the
  working tool appears only after Task 5. Rewriting the plan into vertical slices would
  cost more than an earlier first run would give, because the tool is small and the
  modules are pure functions with tests. The homework and the project get vertical
  slicing, for comparison;
- **Task 3 split into 3a and 3b**: it answered two of the user's questions ("what moved"
  and "what is left unfinished") and was the biggest in the plan. 3a (commits of the week,
  all the time zone and branch pitfalls) stays with Opus, 3b (local state) goes to Sonnet,
  following the criterion from entry 3;
- Tasks 1, 2 and 4 unchanged. Task 2 is small, but merging it with 1 gives nothing,
  because the same agent does both in sequence;
- **Task 5 gets a check on the course repository** (yes/no: commits, unpushed, Polish
  characters). With layered slicing this is the first place the modules meet, and the
  example configuration with made-up paths would only show warnings;
- **Task 6 gets a criterion about modification times**: a "changed" note is detected by
  mtime, which syncing and `git pull` also touch. Check it at the first real `/tydzien`
  instead of fixing it up front;
- the GitHub issues step from the workshop skipped: the course repo is public and shared
  by both methods, and Task 6 concerns a private directory. The plan stays the backlog.
**Correction:** the review caught two things that had slipped through the review in entry 2:
- the spec and the plan talked about Q4 goals with milestones for October and November.
  The collector will be built after Q4, so now it says "goals for the current quarter".
  Changed in the spec, because it is the user level (entry 4);
- Task 6 promised exit code 2 for empty paths in the sources file, while Task 2 treats
  a goal without paths as valid. An agent following the plan could start "fixing"
  correct behaviour. Now: exit code 0 with empty lists, exit code 2 only for an error in
  the file.
Observation for the comparison: both errors are mismatches between tasks, or between the
plan and the calendar. Reviewing one task at a time does not see them; reviewing the
whole thing as a backlog does.

## 9 — the repository switches to English (2026-12-14)

**Prompt:** "I'm wondering whether what goes to GitHub should be in English." The reason:
the repository is meant to work as a portfolio.
**Outcome:** the spec, the plan, this journal and the READMEs translated; the spec and the
plan renamed (`tydzien-collect` → `weekly-collect`); in the plan, English snapshot keys
(`week`, `start`, `end`, `generated_at`, `goals`, `warnings`) and field names,
`zrodla.yaml` → `sources.yaml`, problem messages in English, and a global constraint that
everything committed is in English. No code.
**Decision:** the model proposed the rule "conversation in Polish, files in the repo in
English from the start", with no two language versions to keep in sync, which would drift
apart the same way the workshop's spec drifts from the code. I accepted it, and decided:
- translate once, now: there is no code yet, so the change touches only documents;
- keep Polish where it is data or private: test data that exercises Polish characters
  (`Zażółć gęślą`, `zażółć.md`), the private `/tydzien` command and its files (`kontekst.md`,
  `logi/`), whose examples in the spec stay in Polish with a glossary;
- leave the 14 Polish commit messages already on GitHub as they are; new ones are in English;
- `one-shot/` code stays as it was built (it is the comparison baseline), only its README
  is translated;
- the rule goes into `AGENTS.md`, but in the course chapter about it (1:03:07), not earlier.
**Correction:** the first translation of the spec turned the examples of private files
(the weekly log, the milestones) into English. That would have silently changed what
the Polish ritual writes, so they went back to Polish with a glossary.

## 10 — the backlog moves to GitHub issues (2026-12-30)

**Prompt:** "Why did we skip the issues?", asked when coming back to the project, before
watching the workshop chapter on issues (55:42).
**Outcome:** six issues (#1–#6) with the label `with-chat-assistant`, one for each of the
plan's Tasks 1, 2, 3a, 3b, 4 and 5; a note at the top of the plan. No code.
**Decision:** this reverses the last point of entry 8. The model gave two options: keep
the plan as the backlog, or create issues for everything except Task 6. I chose issues:
- later chapters build on them: the process document, the PM who grooms a task and the
  orchestrator that takes tasks from a pool;
- the reasons from entry 8 have simpler answers: a label separates this tool from the rest
  of the shared repo, and Task 6 stays local because it concerns a private directory;
- the plan stays as source material, and status is kept only in the issues, so there are
  not two places to update;
- the issues are short on purpose. Acceptance criteria come with the PM persona (1:14:48);
- no task numbers in the titles, because GitHub numbers issues itself (58:50).
**Correction:** entry 8 recorded why issues were skipped, but not what skipping them would
cost in the later chapters. The model found that only when I asked, by searching the transcript.
Risk to handle in `AGENTS.md`: in the workshop (1:01:08) the agent was told to implement
"task number one" and took it from the file instead of GitHub. Here the plan also stays in
the repo, and issue #6 is Task 5, so the instructions have to say "issue", not "task".

## 11 — AGENTS.md and process.md (2026-12-30)

**Prompt:** following the workshop (1:03:07 and 1:09:46): write down what an agent needs
to know in this repo. Then, about the line on this journal: "would it fit better in
process.md, and why?"
**Outcome:** `AGENTS.md` and a one-line `CLAUDE.md` that imports it, both in the root of the
repo; `docs/process.md`. No code.
**Decision:** the model wrote the drafts, following one test from the workshop: does every
session need this line?
- `AGENTS.md` keeps what always applies: language, privacy, where tasks are, the baseline
  that must not change, commands. The project description stays in the README, and the git
  and time zone rules stay in the plan;
- `process.md` holds the steps for one issue, in order. The pointer in `AGENTS.md` says when
  to read it, because a bare "see process.md" is easy to skip;
- an agent waits for my approval before each commit;
- acceptance criteria are not mentioned yet. They come with the PM persona (1:14:48).
**Correction:** the first draft of `AGENTS.md` told every session to write in this journal.
My question moved that to `process.md`: it is a step at a specific moment, not a standing
rule. "One issue per session" and "status only in issues" moved with it.

## 12 — the product manager persona and the first groomed issue (2026-12-31)

**Prompt:** following the workshop (1:14:48): write the PM persona and try it on one issue.
Then: "how does this relate to our mentor-pm skill?"
**Outcome:** `docs/team/product-manager.md`, `docs/team/issue-template.md`, a grooming step
in `docs/process.md`; issue #3 rewritten with acceptance criteria; spec and plan corrected.
No code.
**Decision:** the model proposed, I approved:
- an issue describes behaviour and has to be enough on its own; function names, commands
  and tests stay in the plan. The issue decides behaviour, the plan decides technique;
- the PM proposes follow-up issues but does not create them. In the workshop (1:20:57) the
  agent created them unasked and they had to be reviewed and labelled afterwards;
- merge commits are left out: they show 0 changed files, and the work they bring in is
  already listed;
- the file is called `product-manager.md`, not `pm.md`, so that it is not confused with a
  private skill that is about project management.
**Correction:** grooming found a bug in the plan before any code existed. The model tried
the plan's `git log --since` on a throwaway repository: a commit from the week disappears
when a commit with an older date sits on top of it. The plan now uses `--since-as-filter`
and has a test for it.

## 13 — grooming issue #1 (2026-12-31)

**Prompt:** "Groom issue #1 following product-manager.md", then "let's go through this one
by one" about the open questions.
**Outcome:** issue #1 rewritten with acceptance criteria; Task 1 and one line of Task 5
corrected in the plan. No code.
**Decision:** the spec left three questions open. The model asked them one at a time, and
I chose its recommendation each time:
- a week that has not started yet is accepted: every existing week is valid, and
  the report is just empty. The cost: a typo in the year does not give an error;
- `-0` is an error, because the current week already has a name, `current`. The message
  lists the accepted forms;
- the README's "Running" section is fixed in #1, not in #6, because #1 is what breaks it.
**Correction:** the model ran the date arithmetic before writing the draft and found
mistakes in the plan's Task 1:
- the clock change test would have failed on correct code. Python ignores the offset change
  when it subtracts two datetimes that share a `ZoneInfo`, so it gives 7 days, not 7 days
  and 1 hour. The test now compares in UTC and also covers the March change;
- going back too far raises `OverflowError`, which the plan did not mention;
- a comment called 2026-10-02 a Thursday; it is a Friday.
The clock change test came from the plan review in entry 2: a test added to catch a bug
had a bug itself, and reading it was not enough to notice.

## 14 — the product manager tries out the plan's assumptions (2026-12-31)

**Prompt:** "add the rule and push it", after looking at how the grooming of issue #1 went.
**Outcome:** a new step 2 in `docs/team/product-manager.md`. No code.
**Decision:** the model proposed the rule, I approved it. Both groomed issues had a mistake
in the plan (entries 12 and 13), and both were found by running something, not by reading.
Nothing in the persona required that, so the next agent could have skipped it.
**Correction:** —

## 15 — ISO week and skeleton cleanup, issue #1 (2026-12-31)

**Prompt:** "Implement issue #1".
**Outcome:** `src/wfeed_chat/week.py` (`Week`, `parse_week`, `WeekError`) and
`tests/test_week.py`, 32 tests passing, also on a fresh clone. Python 3.14, `uv.lock`,
`anthropic` removed, placeholder test deleted, README "Running" section on uv.
**Decision:** the model followed the plan's technique and settled two details itself:
- tests for the system time zone (`tz=None`). The plan tested only an explicit zone, while
  the tool will run without one;
- the list of accepted forms is in every week error, also for weeks that do not exist.
**Correction:** —
