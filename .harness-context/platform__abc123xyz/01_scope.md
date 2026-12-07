# Scope: dbt - best practices and yml descriptions

- **Task:** `platform__abc123xyz`
- **Source:** ClickUp https://app.clickup.com/t/abc123xyz
- **Requester / stakeholders:** <STAKEHOLDER_1> (creator), <STAKEHOLDER_2> and <STAKEHOLDER_3>
  (agreed the scope on 08/06), <STAKEHOLDER_4> (built the model inventory); assignee <DEVELOPER>
- **Scoped on:** 2026-11-25

## Business goal

Raise the maintainability of the dbt project: models should have descriptions, documented
columns and key tests, and slow models should be found and improved. The work is done
whenever the team has free time (<STAKEHOLDER_2>), not urgently.

## Requested outcome

An assessment of the whole project (YAML descriptions and tests, run time), a prioritised
backlog of what is left, and the first batch of fixes implemented: the `modeled_layer`
models (60) documented, and tested where the model itself transforms data (see Scope change
2026-12-02), with no change to their data.

## In scope

- Inventory of all models (about 1000 in the manifest) with description, column docs and test status.
- Prioritised backlog of models outside the first batch.
- First batch: every model in `models/modeled_layer/` gets a YAML following the standard,
  model and column descriptions, `unique` + `not_null` on the primary key (only for the
  models with a join, see Scope change 2026-12-02). The existing consolidated YAMLs (e.g. `_domain_a__models.yml`) are split into one `.yml` per model
  (confirmed by the developer, Q-06).
- The inventory is built from the manifest, which is current; <STAKEHOLDER_4>'s CSVs are outdated and
  serve only as a reference (Q-05).
- Time analysis: list of slowest models; performance changes where a clear win exists.
- Baseline of `dbt parse` warnings and a check that no new ones appear.

## Out of scope

- SQL style / sqlfluff cleanup and dbt deprecation fixes: not selected by the developer.
  Deprecation warnings are only baselined (AC-06), not fixed.
- Models outside `modeled_layer` (they go to the backlog).
- New Merge Job that full-refreshes tables after the PR merge (checklist item): lives outside
  the repo; kept as open question Q-01.
- Changing model logic or output data.

## Data subjects

| Entity / KPI | Expected grain | Likely source system(s) | Notes |
|---|---|---|---|
| Model inventory | one row per dbt model | `target/manifest.json` | description, column docs, tests |
| modeled_layer models | one row per model (60) | dbt project | grain of each model found in discovery |
| Model run time | one row per model run | `target/run_results.json` / dbt Cloud | source decided in discovery |

## Business rules stated by the requester

- Follow the project best practices and tools aligned with <STAKEHOLDER_3> and <STAKEHOLDER_5> (checklist item
  done; the rules are the ones in `CLAUDE.md`).
- Work on it when there is free time; it is not urgent (<STAKEHOLDER_2>).

## Assets expected to be built or changed

| Layer | Asset | New / change | Purpose |
|---|---|---|---|
| <PROD_DB> | `models/modeled_layer/**` YAML files (up to 60) | new / change | descriptions, PascalCase columns, key tests |
| docs | inventory and backlog file | new | coverage per model; location decided in plan |
| <PROD_DB> | slow models found by the time analysis | change | only where a clear win exists |

## Assumptions

- Coverage today (manifest, about 1000 models): about 650 with description, about 800 with column docs, about 620
  with a test. `modeled_layer`: 60 models, 14 described, 14 with columns, 15 with tests.
- Adding YAML does not change data, so batch row counts and columns must equal prod.
- A model's primary key is found in discovery; unknown keys go to the open questions.

## Scope change 2026-12-02 (developer): data tests only where the model joins

A `modeled_layer` model that is a plain pass-through (`select *` over its `intermediate` model,
no join) is already tested in `models/intermediate/`, so repeating the tests there only costs
warehouse time. Rule: **a `modeled_layer` model keeps data tests only if its SQL contains a
join.** Descriptions and column docs are unchanged for all 60 models.

- Keep tests (4): `model_01`, `model_02`, `model_03`, `model_04`.
- Tests removed (56 models, one YAML each): `unique`, `not_null`, `dbt_utils.recency` and
  `dbt_utils.unique_combination_of_columns` (`model_05`).
- Effect on this scope: the "unique + not_null on the primary key" deliverable now applies to
  the 4 join models only. Join detection was a case-insensitive search for the word `join` in
  each `.sql`, not a hand review of each model.
- Still out of scope: changing model SQL or data.

## Links

- ClickUp: https://app.clickup.com/t/abc123xyz (parent xxxx, status internal review)
- <STAKEHOLDER_4>'s model inventory: six CSVs in this folder (`[ExampleCo] dbt Models Overview -
  Base|Bronze|Intermediate|Modeled|Reporting|Staging.csv`, about 1300 rows in all, columns incl.
  Status, Developer, Priority Level). Modeled: 44 rows, 3 described, 43 YAML consolidated.
  Differs from the manifest count (60); see Q-05
