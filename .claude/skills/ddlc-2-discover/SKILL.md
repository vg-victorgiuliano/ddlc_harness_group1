---
name: ddlc-2-discover
description: DDLC phase 2. Runs the discovery plan against the repo, Snowflake and Sigma; writes findings and missing assets.
disable-model-invocation: true
---

# DDLC discover

`$ARGUMENTS` is the task folder. Read `.claude/skills/ddlc-0-shared/CONTRACT.md` in full first.

## 1. Start

```bash
uv run python .claude/skills/ddlc-0-shared/scripts/task_state.py check <folder> discover
uv run python .claude/skills/ddlc-0-shared/scripts/task_state.py start <folder> discover
uv run python .claude/skills/ddlc-0-shared/scripts/preflight.py discover
```

Read `01_scope.md`, `02_discovery_plan.yml`, `03_acceptance_criteria.yml` and
`04_open_questions.md`. They are your whole context for the task.

## 2. Run every discovery item

Work through `02_discovery_plan.yml` in order, using each item's declared method:

- `repo_lookup`: `uv run python .claude/skills/ddlc-0-shared/scripts/repo_lookup.py <command> ...`.
  Run `uv run --env-file .env dbt parse --target dev` first if the manifest is missing, and
  `uv run --env-file .env dbt compile --target dev -s <model>` before `columns` / `column-lineage`.
- `snowflake_profile` / `snowflake_query`: `sf_query.py --env prod`, within the item's
  `limits`. Discovery describes the data as it is in prod today; dev relations may be empty
  or stale. A model `sf_query.py` cannot map to a prod relation is queried by its full name.
  A profile covers row count, key uniqueness (count vs count distinct), null rates of key and
  rule columns, date range, and the grain, all as aggregates.
- `sigma_inspect`: the Sigma connector. Record workbooks, pages, elements, their data
  sources, filters and controls, and how the KPI is calculated there.
- `manual`: ask the developer.

A query that errors is diagnosed and retried, not abandoned. An item you cannot answer is
`status: skipped` with the reason; record what you observed, never what you expected.

Follow the evidence: when a finding raises a question the plan did not ask (a duplicate key, a
second source, a filter in Sigma that changes the KPI), investigate it and record it under
`additional_findings`.

Done when every item has a status and every `answered` item cites the evidence that was run.

## 3. Write the findings

Fill `05_discovery_findings.yml` from its template, and set each item's `status` in
`02_discovery_plan.yml` to match its finding. Then update `04_open_questions.md`: mark
questions the findings answer as `answered`, citing the D-xx id, and add new questions the
findings raised.

## 4. Missing assets

List every source, access grant, or KPI definition the task needs that discovery showed is
absent or ambiguous. For each, propose `blocking` or `non-blocking` with the reasoning and ask
the developer to decide. Write `06_missing_assets.md` with a draft email per asset, addressed
to a literal `<owner>` placeholder.

Done when every missing asset has a developer-confirmed blocking flag and a draft request.
An empty list is fine; write "none missing".

## 5. Finish

Phase status: `blocked` if any blocking asset is open, `incomplete` if only non-blocking ones
are, else `done`.

```bash
uv run python .claude/skills/ddlc-0-shared/scripts/task_state.py finish <folder> discover <status> "<one line>"
```

Tell the developer what was found, what is missing, and the next step: `/ddlc-3-plan <folder>`,
or resolving the blocking assets first (or recording an override with `task_state.py
override <folder> plan "<reason>"`).
