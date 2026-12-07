---
name: ddlc-1-scope
description: DDLC phase 1. Turns a ClickUp task or task_description.md into scope, discovery plan, acceptance criteria and open questions.
disable-model-invocation: true
---

# DDLC scope

`$ARGUMENTS` is a ClickUp task id or URL, or a task folder (`<workstream>__<task_id>`) that
already holds a `task_description.md`. Empty: ask which.

Read `.claude/skills/ddlc-0-shared/CONTRACT.md` in full first. It defines the task folder, task
state, preflight, data rules and confirmation rules this skill relies on.

## 1. Get the task

- Run `preflight.py scope`. If it reports the manifest missing, run
  `uv run --env-file .env dbt parse --target dev`: `repo_lookup.py` in step 3 needs it.
- ClickUp id or URL and the ClickUp MCP is available: read the task, its description,
  comments, checklists, attachments' names, custom fields, and its list and folder names.
- Otherwise: read `task_description.md` from the task folder. If there is none, ask the
  developer to create it (or to connect ClickUp via `/mcp`) and stop.

Done when you hold the full task text and know its source.

## 2. Create the task folder

Propose `<workstream>__<task_id>` in snake case, suggesting the ClickUp list name as the
workstream, and confirm it with the developer.

**New task** (no `.harness-context/<folder>/00_task_state.yml` yet):

```bash
uv run python .claude/skills/ddlc-0-shared/scripts/task_state.py init <folder> --workstream <w> --task-id <id> --source <clickup|manual> --title "<title>"
uv run python .claude/skills/ddlc-0-shared/scripts/task_state.py start <folder> scope
```

With a manual description, the folder already exists; `init` keeps `task_description.md`.

**Re-scoping an existing task** (the state file exists, for example scope finished `blocked`
or the task changed): do not run `init`, it refuses to overwrite. Run only
`task_state.py start <folder> scope`. That resets every later phase to `pending` and clears
the validation and fix state, so tell the developer that earlier discovery, plan and build
results no longer apply. Update the existing artifacts `01`-`04` rather than starting blank.

## 3. Interrogate the task

Read the task as a data engineer about to build it. For every deliverable, find out: the
grain, the source systems, the business rules, the KPI definitions, the consumers, and what
"done" looks like. Look things up in the repo before asking: `repo_lookup.py find <text>`
names existing models and sources that match the task's entities.

Ask the developer, in batched rounds with a recommended answer each, about everything you are
unsure of. Questions they cannot answer become open questions.

Done when every deliverable has a known or explicitly open grain, source, and rule set.

## 4. Write the four artifacts

Copy each template from `.claude/skills/ddlc-0-shared/templates/` and fill it:

- `01_scope.md`: the structured task. Plan and validate read it as their definition of the
  task, so state rules and grains precisely.
- `03_acceptance_criteria.yml`: take the task's criteria (`origin: task`), then add what a
  careful reviewer would check (`origin: proposed`): source-to-final grain and row
  reconciliation, every asset exists, every KPI matches its definition or the current Sigma
  number, key data-quality rules. Give each a runnable `check`. Present the full list to the
  developer; each one is confirmed (with `blocking` set) or dropped. Keep only confirmed ones.
- `02_discovery_plan.yml`: one item per fact the plan will need and nobody knows yet:
  existing models and lineage, RAW sources and their grain, data profiles, how a KPI behaves
  today, the Sigma workbook, its elements and filters. Every criterion's check must be
  runnable after discovery, and every open question that data could answer gets an item.
  Prefer a deterministic method; `manual` only when no tool can answer. Confirm the list with
  the developer.
- `04_open_questions.md`: everything still unanswered, each linked to what it blocks.

Done when all four files exist, every criterion is confirmed, and every open question that
data could answer has a discovery item pointing at it.

## 5. Finish

```bash
uv run python .claude/skills/ddlc-0-shared/scripts/task_state.py finish <folder> scope done "<one line>"
```

Tell the developer the counts (criteria, discovery items, open questions) and that the next
step is `/ddlc-2-discover <folder>`, ideally in a fresh conversation.
