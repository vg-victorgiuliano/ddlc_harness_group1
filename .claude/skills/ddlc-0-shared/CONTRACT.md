# DDLC harness contract

The rules every `ddlc-*` skill obeys. Read this file in full before doing anything else in a DDLC
skill. Vocabulary (task, phase, artifact, task state, fix loop, ...) is defined in `GLOSSARY.md`
at the repo root; why the phases hand off through files is in
`docs/adr/0001-file-based-phase-handoff.md`.

## The phases

| Phase | Skill | Reads | Writes |
|---|---|---|---|
| scope | `/ddlc-1-scope` | ClickUp task or `task_description.md` | `01`, `02`, `03`, `04` |
| discover | `/ddlc-2-discover` | `01`, `02`, `03`, `04` | `05`, `06`, updates `02` (item statuses) and `04` |
| plan | `/ddlc-3-plan` | `01`, `03`, `04`, `05`, `06` | `07` |
| develop | `/ddlc-4-develop` | `07` (+ `09`, `10` in a fix round) | code, `08` |
| validate | `/ddlc-5-validate` | `01`, `03`, `06`, `07`, `08` | `09`, `10` when a blocking criterion fails |
| document | `/ddlc-6-document` | every artifact | `11` |

Templates for artifacts `01`–`11` live in `.claude/skills/ddlc-0-shared/templates/`. Copy the
template, then fill it; keep every key the template has, in its order. `00_task_state.yml` is
created and updated only by `task_state.py`.

## Task folder

`.harness-context/<workstream>__<task_id>/`, both parts snake case (`supply_chain__86b1x2`).
The folder is committed to git with the feature branch.

Resolving the folder from `$ARGUMENTS`: accept a folder name, a path, or nothing. With nothing,
list the folders under `.harness-context/` with each one's `current_phase` from its task state
and ask which one. Only `/ddlc-1-scope` creates a task (its state file). With a manual task,
the developer first puts `task_description.md` in the new folder; `init` keeps it.

## Task state

`00_task_state.yml` is the first file a skill reads and the last file it writes. Use the script,
never hand-edit it:

```bash
uv run python .claude/skills/ddlc-0-shared/scripts/task_state.py check <folder> <phase>
uv run python .claude/skills/ddlc-0-shared/scripts/task_state.py start <folder> <phase>
uv run python .claude/skills/ddlc-0-shared/scripts/task_state.py finish <folder> <phase> <status> "<summary>"
```

- `check` exits non-zero and names the skill to run when a prerequisite phase is not `done`
  (or overridden). On a non-zero exit, stop and tell the developer exactly what it printed.
- Phase statuses: `pending`, `in_progress`, `done`, `blocked`, `incomplete`. `finish` needs the
  phase `in_progress` and accepts only: scope, plan, develop → `done` | `blocked`; discover →
  `done` | `blocked` | `incomplete`; validate, document → `done`. The outcome of validate is
  its `--validation-status` (required), not its phase status.
- `start` resets every later phase to `pending`, so an old result never unlocks a phase:
  re-running develop invalidates validate and document. Starting plan (or earlier) also clears
  `validation_status` and `fix_round` and deletes `10_fixes.yml`: it is a fresh start.
- `finish` stamps the time, the git SHA and a fingerprint of the uncommitted working tree
  (`worktree`). Develop does not commit, so the SHA alone does not identify the code. `check
  validate` warns when the tree changed since develop finished.
- A develop run while `validation_status` is `failed` is a fix round and finishes with
  `--fix-round` (the script refuses otherwise); `--fix-round` is refused anywhere else.
- An override (the developer explicitly chooses to proceed past a `blocked` phase or a `failed`
  validation) is recorded with `task_state.py override <folder> <phase> "<reason>"` before
  `start`. It is tied to the exact result it was given for: if the earlier phase finishes again,
  the override lapses and must be recorded again. It is refused when nothing is overridable.

## Preflight

Run right after `start` and act on its output (scope runs it first, before its folder exists;
document needs no tools and skips it):

```bash
uv run python .claude/skills/ddlc-0-shared/scripts/preflight.py <phase>
```

It reports each tool the phase needs as `ok` or `missing`. A `missing` tool degrades the phase,
never stops it silently:

- ClickUp MCP missing → scope reads `task_description.md` in the task folder.
- `snow` / connection `eis_dcm` missing → Snowflake items fall back to
  `uv run --env-file .env dbt show --inline "<sql>"`; if that fails too, the item is
  `status: skipped` with the reason.
- Sigma connector missing or unauthenticated → Sigma items are `status: skipped` with the reason.
  Never describe a Sigma asset you did not read.

## Talking to the developer

The developer owns every decision; the AI proposes, with a recommendation. Ask with
`AskUserQuestion` and batch independent questions into one call. These always need explicit
confirmation:

- the task folder name (scope)
- every acceptance criterion: confirmed or dropped, never left as a proposal (scope)
- blocking vs non-blocking for each missing asset (discover)
- the list of models, semantic views and Sigma assets to create or change, before the first
  write (develop)
- every `snow dcm deploy`, and any DROP in a DCM plan (develop)
- continuing after the third fix round (validate)

When the developer cannot answer a question, it goes into `04_open_questions.md` as `open`.

## Working files

The task folder holds only the numbered artifacts `00`–`11` (and `task_description.md` for a
manual task) or files that were explicitly asked to be kept by the developer. 
Everything else is a throwaway and must not reach the PR:

- A helper script (for a repetitive task), a scratch note, an intermediate export or an
  analysis write-up goes in `.harness-context/<folder>/_scratch/`, which is gitignored.
- Never create loose `.py`, `.md`, `.json` or `.csv` files elsewhere in the repo as a side
  effect. `__pycache__/` and `*.pyc` are gitignored; run helper scripts with `python -B`
  anyway.
- Before `task_state.py finish`, run `git status`. Delete every file you created that is not
  a planned deliverable (model, YAML, test, artifact) and tell the developer if you are unsure
  about one.

## Data in artifacts

Artifacts may hold structure (columns, types, keys, grain), counts (rows, distinct keys, nulls,
duplicates), date ranges, distributions, and summarized business values (a KPI total, a monthly
sum). They never hold row-level values: no individual names, emails, IDs, or per-record amounts.
Where a sample would help, write a text description of what the data is and its granularity.

## Snowflake access

Every discovery and validation query goes through the read-only wrapper:

```bash
uv run python .claude/skills/ddlc-0-shared/scripts/sf_query.py "<sql>"
uv run python .claude/skills/ddlc-0-shared/scripts/sf_query.py --file <path.sql>
```

It parses the SQL with sqlglot, refuses anything but `select` / `with ... select` / `show` /
`describe`, runs it on connection `eis_dcm`, and prints JSON. It caps output rows (default 200,
`--max-rows` to change). Aggregate in SQL; bring back counts, not rows. A query that needs a full
scan of a large RAW table needs the developer's go-ahead first.

`{{ ref() }}` / `{{ source() }}` in the SQL resolve to the relations in `target/manifest.json`:

- **Discover** passes `--env prod`: dev relations are often empty or stale, and discovery must
  describe the data stakeholders see today. Reads only; the role cannot write in prod. A model
  with no configured database and schema is refused: use its full relation name instead.
- **Validate** uses the default `dev`: it checks what develop built.

Writes happen in exactly two ways, both in develop, both against dev:

- dbt: `uv run --env-file .env dbt <build|run|test> -s <selection>` on the default `dev` target.
  `--target prod` and `--target ci` are out of bounds.
- DCM: `snow dcm plan|deploy` against target `DCM_DEV` only, following `dcm/README.md`.

`git push` and anything touching production Sigma stay with the developer. The Sigma connector
(a claude.ai connector each developer adds; `.mcp.json` only configures ClickUp) works in the
production Sigma org, so develop writes there only into the sandbox or personal folder the
developer named in the confirmed change list, and only on dev relations.

## Missing assets: blocked vs incomplete

Each entry in `06_missing_assets.md` is marked `blocking` or `non-blocking` by the developer.
Any unresolved blocking entry makes discover finish `blocked`, and `/ddlc-3-plan` refuses to start
unless the developer overrides. Only non-blocking entries → discover finishes `incomplete`;
the warning is carried into `07`, `09` and `11`.

## Fix loop

- validate finishes with one overall status:
  - `passed`: every criterion `passed`.
  - `passed_with_pending`: every criterion `passed` or `pending_post_merge` (Sigma promotion,
    prod deploy), at least one pending.
  - `incomplete`: no blocking criterion `failed`, but some criterion is `not_checked` (for
    example a skipped Sigma check), a non-blocking criterion `failed`, or a failure was
    accepted as-is. A blocking criterion that is `not_checked` can never give `passed` or
    `passed_with_pending`. List each in `known_gaps`.
  - `failed`: at least one blocking criterion `failed`. Only this writes `10_fixes.yml`.
- `failed` → `/ddlc-4-develop` reads `10_fixes.yml`, fixes, appends a `Fix round N` section to `08`
  → `/ddlc-5-validate` re-checks every criterion.
- `09` and `10` are overwritten each round; `fix_round` in the task state counts the rounds.
- After round 3 still `failed`, ask the developer: continue fixing, accept as-is (failures become
  known gaps, status `incomplete`), or return to `/ddlc-3-plan` (starting plan clears the fix
  state, so the new plan is built as an initial build, not a fix round).
- Any status but `failed` unlocks `/ddlc-6-document`.

## Code standards

Models, YAML, tests and semantic views follow `CLAUDE.md` and the reference models in
`models/staging/sapdatasphere/`. For staging and base models, apply the
`standardize-stage-model` / `standardize-base-model` skills' rules. Layers: STG → MOD → REP.
