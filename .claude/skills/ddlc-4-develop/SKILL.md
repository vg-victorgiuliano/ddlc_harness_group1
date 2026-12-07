---
name: ddlc-4-develop
description: DDLC phase 4. Builds the planned models, tests, semantic views and Sigma assets in dev, or applies 10_fixes.yml in a fix round.
disable-model-invocation: true
---

# DDLC develop

`$ARGUMENTS` is the task folder. Read `.claude/skills/ddlc-0-shared/CONTRACT.md` in full first.

## 1. Start

```bash
uv run python .claude/skills/ddlc-0-shared/scripts/task_state.py check <folder> develop
uv run python .claude/skills/ddlc-0-shared/scripts/task_state.py start <folder> develop
uv run python .claude/skills/ddlc-0-shared/scripts/preflight.py develop
```

Read `07_development_plan.md`. If `10_fixes.yml` exists and the task state's
`validation_status` is `failed`, this is a **fix round**: read `10_fixes.yml` and
`09_validation_report.yml` too, and work only on the fixes.

## 2. Confirm the change list

List every file, relation, semantic view and Sigma asset you are about to create or change,
and get the developer's go-ahead before the first write.

## 3. Build

- **dbt models and YAML:** one `.sql` and one `.yml` per model, following `CLAUDE.md` and
  the sapdatasphere reference models. Lint each file:
  `uv run --env-file .env sqlfluff lint <path>` (and `fix`), until it is clean.
- **Tests:** the plan's tests, at least `unique` + `not_null` on every key.
- **Run in dev:** the plan's commands, typically `uv run --env-file .env dbt build -s <selection>`.
  A failure is diagnosed and fixed, then rerun, until the build is green.
- **Semantic views:** edit `dcm/sources/definitions/semantic_views/`, then run
  `snow dcm plan` against `DCM_DEV` exactly as `dcm/README.md` shows. Show the plan to the
  developer; any DROP stops until they confirm it. Deploy with `snow dcm deploy` to
  `DCM_DEV` only after their go-ahead.
- **Sigma:** check what the Sigma connector can do. If it can write, build the workbook only
  in the sandbox or personal folder the developer named in the confirmed change list (the
  connector works in the production Sigma org), on the dev objects. If it is read-only, or no
  folder was named, write a build spec
  (workbook, pages, elements, data sources, filters, the criterion each element proves) into
  `08` for the developer to build by hand.

Done when the dev build is green, every planned asset exists in dev (or is a written Sigma
spec), and every file lints clean.

## 4. Record

Initial build: fill `08_development_overview.md` from its template, with commands, results and
built-relation row counts from `sf_query.py`. Fix round: append a `Fix round N` section to
`08`; keep everything above it.

## 5. Finish

```bash
# initial build
uv run python .claude/skills/ddlc-0-shared/scripts/task_state.py finish <folder> develop done "<one line>"
# fix round
uv run python .claude/skills/ddlc-0-shared/scripts/task_state.py finish <folder> develop done "<one line>" --fix-round
```

Next step: `/ddlc-5-validate <folder>`. Committing and pushing stay with the developer.
