---
name: ddlc-3-plan
description: DDLC phase 3. Turns scope, criteria, findings, missing assets and open questions into a detailed development plan.
disable-model-invocation: true
---

# DDLC plan

`$ARGUMENTS` is the task folder. Read `.claude/skills/ddlc-0-shared/CONTRACT.md` in full first.

## 1. Start

```bash
uv run python .claude/skills/ddlc-0-shared/scripts/task_state.py check <folder> plan
uv run python .claude/skills/ddlc-0-shared/scripts/task_state.py start <folder> plan
uv run python .claude/skills/ddlc-0-shared/scripts/preflight.py plan
```

Read `01_scope.md`, `03_acceptance_criteria.yml`, `04_open_questions.md`,
`05_discovery_findings.yml` and `06_missing_assets.md`.

## 2. Resolve what is still open

Open questions that change the design get one more round with the developer, each with your
recommendation. What stays open is planned around and named in the plan.

## 3. Design

Study the existing models the findings name (`repo_lookup.py model` / `lineage`) and the
reference models in `models/staging/sapdatasphere/`. Design the smallest set of assets that
meets every criterion, reusing and extending existing models before adding new ones. Decide
per asset: layer, grain, key, inputs, logic, materialization, tests, and its prod relation.
The prod relation is where the asset lives after the merge, so document can state it
without guessing:

- Models: the configured database and schema, without the `_DEV` suffix or the developer's
  schema (see `macros/generate_database_name.sql` and `generate_schema_name.sql`), plus the
  alias or name. A model with no configured schema gets one in the plan, as a design choice.
  For existing models, take it from the manifest (`config.database`, `config.schema`).
- Semantic views: `REP.SEMANTIC.<VIEW>` (target `DCM_PROD` in `dcm/README.md`).
- Sigma: the prod folder, or "to be confirmed" with an open question.

Semantic views follow
`dcm/README.md` (one file per view under `dcm/sources/definitions/semantic_views/`, the
`{{ mod_db }}.{{ schema_override or '<BU>' }}.<TABLE>` pattern).

Present the asset list and approach to the developer and settle their changes before writing.

## 4. Write the plan

Fill `07_development_plan.md` from its template. Its criteria coverage table lists every
criterion in `03`; anything uncovered is named with its reason, and everything left out on
purpose is under "Deliberately out of scope". If discover finished `incomplete` or was
overridden, the plan's header carries that warning.

Done when develop could build every asset from the plan alone, every asset has a prod
relation, and every criterion is covered or explicitly uncovered.

## 5. Finish

```bash
uv run python .claude/skills/ddlc-0-shared/scripts/task_state.py finish <folder> plan done "<one line>"
```

Next step: `/ddlc-4-develop <folder>`.
