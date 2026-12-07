---
name: ddlc-5-validate
description: DDLC phase 5. Checks every acceptance criterion against dev; writes the validation report, and fixes when anything fails.
disable-model-invocation: true
---

# DDLC validate

`$ARGUMENTS` is the task folder. Read `.claude/skills/ddlc-0-shared/CONTRACT.md` in full first.

## 1. Start

```bash
uv run python .claude/skills/ddlc-0-shared/scripts/task_state.py check <folder> validate
uv run python .claude/skills/ddlc-0-shared/scripts/task_state.py start <folder> validate
uv run python .claude/skills/ddlc-0-shared/scripts/preflight.py validate
```

Read `01_scope.md`, `03_acceptance_criteria.yml`, `07_development_plan.md`,
`08_development_overview.md` and `06_missing_assets.md`. Run
`uv run --env-file .env dbt parse --target dev` so `ref()` in criteria queries resolves to the current dev
relations.

## 2. Check every criterion

Run each criterion's `check` independently of what `08` claims:

- `sql`: `sf_query.py` (default `--env dev`, the relations develop built) with the criterion's
  query; compare with `expected` and `tolerance`.
- `dbt_test`: `uv run --env-file .env dbt test -s <selection>`.
- `sigma`: read the dev workbook with the Sigma connector and compare. Criteria that can only
  hold after the merge (prod promotion) are `pending_post_merge`. With no connector, the
  result is `not_checked` with the reason; never describe a workbook you did not read.
- `manual`: ask the developer for the outcome and record who confirmed it.

Then sanity-check beyond the list: the full `dbt build` selection from the plan passes, and
every new model's key is unique.

Done when every criterion has a result with the evidence that was actually run.

## 3. Decide the overall status

Apply the rules in CONTRACT.md: `passed`, `passed_with_pending`, `incomplete` or `failed`.
A `not_checked` criterion, blocking or not, always caps the status at `incomplete` and goes
into `known_gaps`. Fill `09_validation_report.yml`, overwriting the previous one.

On `failed`: write `10_fixes.yml` (overwrite), one fix per root cause, each with a diagnosis
and the exact recheck. Before that, check the task state's `fix_round`: at 3 or more, ask the
developer to continue fixing, accept as-is (the failures become `known_gaps`, the status
`incomplete`, and no `10` is written), or return to `/ddlc-3-plan`.

On any other status: delete a stale `10_fixes.yml` if one exists.

## 4. Finish

```bash
uv run python .claude/skills/ddlc-0-shared/scripts/task_state.py finish <folder> validate done "<one line>" --validation-status <overall_status>
```

Next step: `failed` → `/ddlc-4-develop <folder>`; anything else → `/ddlc-6-document <folder>`.
