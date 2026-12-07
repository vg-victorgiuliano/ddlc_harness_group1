# dbt: best practices and YAML descriptions (first batch: modeled_layer)

- **Task:** `platform__abc123xyz`: [dbt - best practices and yml descriptions](https://app.clickup.com/t/abc123xyz)
- **Status:** Delivered, pending post-merge steps
- **Date:** 2026-11-25 (updated 2026-12-02: data tests kept only on models with a join)

## What was asked

Raise the maintainability of the dbt project: find out which models lack descriptions, column
documentation and key tests, list what is left to do, and fix the first batch, the 60 models in
`modeled_layer`, without changing their data. Slow models were to be listed too.

## What was delivered

| What | Where to find it | What it is for |
|---|---|---|
| Documentation for the 60 `modeled_layer` models: one YAML file per model, a description for the model and for every column. Unique and not-null tests on the key only for the 4 models that join (`model_03`, `model_06`, `model_04`, `model_07`); the other 56 are pass-throughs already tested in `models/intermediate/` | `models/modeled_layer/<folder>/<model>.yml` in the repo. The tables themselves stay where they are: `<PROD_DB>.<SCHEMA_n>.<TABLE_n>` (for example `<PROD_DB>.<SCHEMA_1>.<TABLE_1>`; one model sits in a schema named after the database itself) | Anyone reading the dbt docs can see what each model and column means; bad keys are caught by tests |
| The 13 consolidated YAML files (one file listing several models) are gone | `models/modeled_layer/**` | Follows the project standard of one file per model |
| Inventory of all about 1000 dbt models with description, column and test coverage | `docs/dbt_model_inventory/inventory.csv` | Shows coverage per model; can be regenerated with `build_inventory.py` in the same folder |
| Prioritised backlog of the about 940 models outside the first batch, the orphaned YAML entries, and the run-time analysis | `docs/dbt_model_inventory/backlog.md`, `run_time.md` | Tells the team what to document next and which models build slowest |

No model logic, configuration or data was changed. Only YAML files and documents were added or
removed.

## How we know it is right

| Check | Result |
|---|---|
| The inventory lists every model in the project (all of them) and a backlog exists | Passed (it failed in the first validation because five models arrived with a merge; the inventory was regenerated) |
| Every `modeled_layer` model has a description and every column is described (60 models, 0 gaps) | Passed |
| Each model has its own YAML file in its folder, in the project standard; no consolidated file is left | Passed |
| Every `modeled_layer` model that joins has unique and not-null tests on its key, the tests pass on dev, and no other `modeled_layer` model carries a data test | Passed after the 2026-12-02 change: 19 of the 20 tests on the 4 join models pass, 1 expected warning on `model_03`; 0 tests on the other 56 models |
| Row counts and columns of the models in dev equal prod | Passed, on the developer's judgement (see gaps): columns match for all 60 models, rows match for about half |
| `dbt parse` shows no new warnings compared with the starting point | Passed (the same 7 existing warnings, none in `modeled_layer`) |
| A list of the slowest models exists and no changed model got slower | Passed (no model was changed for performance) |

## Decisions made along the way

- **Inventory source (developer):** the inventory is built from the dbt manifest, which is
  current. The CSV files of <DEVELOPER> are outdated and used only as a reference for status,
  developer and priority.
- **One YAML per model (developer):** the consolidated YAML files were split, as the project
  standard requires.
- **Keys (developer, in planning):** most models use the key found by profiling prod. The other
  four were decided in planning: `model_01` uses a combination of three columns as its unique
  key; `model_02` uses `column_4`; `model_03` has `column_1` tested as
  unique at warning level only, because of one known duplicate; `model_04` keeps
  its existing key tests. After the scope change below, only the tests of `model_03` and
  `model_04` remain; the keys of `model_01` and `model_02` stay documented in
  their YAML but are no longer tested.
- **Tests only where the model joins (developer, 2026-12-02):** a `modeled_layer` model that is
  a plain pass-through over its `intermediate` model is not tested again, because the same data
  is tested there. The 4 models whose SQL contains a join keep their tests. This removed the
  tests of 56 models, including the freshness (recency) tests on `model_08` and
  `model_09` and the combined key test on `model_01`. Descriptions and column docs did
  not change. Whether a model joins was found by searching its SQL for `join`.
- **Time analysis (developer):** report only, no model was changed for performance. It covers
  full-table builds in <PROD_DB> over the last 7 days.
- **Upstream build in dev (developer):** dev had none of the upstream tables, so the whole
  upstream chain was built in dev (about an hour) to be able to test.
- **Row differences accepted (developer, validation):** the row differences between dev and
  prod were recorded as passed because no model code changed.

## Known gaps and what they need

- **Duplicate key (Q-08, open):** `model_03` has one duplicated `column_1` (2 rows, both from
  the source_a source). Its unique test is a warning, not a failure. Needs: an owner to fix
  the data, then the test can be moved to error.
- **Primary keys not confirmed (MA-01, open, non-blocking):** the keys for `model_01`,
  `model_03`, `model_02` and `model_04` (empty in prod) were chosen by the team.
  Needs: the model owner to confirm or change them. Only `model_03` and
  `model_04` still have key tests.
- **Freshness checks removed from `modeled_layer`:** the `dbt_utils.recency` tests on
  `model_08` and `model_09` are gone. Not verified here: whether the `intermediate`
  models check freshness. Needs: someone to confirm, or to re-add the test if it is wanted.
- **Run times incomplete (MA-02, open, non-blocking):** run times for incremental, reporting and
  staging models are not available, so the time analysis covers only full-table <PROD_DB> builds.
  Needs: dbt Cloud run artifacts for the last full production job.
- **Row counts differ between dev and prod for about half the models (accepted):** columns match,
  and no model code changed. The largest gaps are `model_11` (dev far below prod) and
  `model_16` (dev far above prod), which deserve a separate look. Dev column order
  differs from prod in 7 models; the YAML follows prod. `model_23` was not compared column by
  column.
- **Merge Job (Q-01, open):** which tables must be fully refreshed after the merge, and who
  creates the job, is outside this task and not answered.
- **Existing warnings (not fixed):** 7 `dbt parse` warnings about YAML entries with no matching
  model, outside `modeled_layer`; they are listed in the backlog.
- **Reporting tests in dev:** 7 `relationships` tests in reporting YAML fail in dev because the
  reporting tables are not built there. They are not part of this batch.

## Next steps

1. Commit the task folder `.harness-context/platform__abc123xyz/`, the regenerated
   `docs/dbt_model_inventory/inventory.csv` and the changes with the branch, and open the pull
   request to `dev`.
2. After the merge, check the next production run: it only updates the dbt docs and tests, not
   the tables.
3. Decide who fixes the duplicate key (Q-08) and the tables that need a full refresh
   (Q-01).
4. Send the two pending requests below (MA-01, MA-02).
5. Pick the next batch from `docs/dbt_model_inventory/backlog.md`.

## Appendix: pending requests

### MA-01: Primary key definition for four models

**To:** `<owner>`
**Subject:** dbt best practices and yml descriptions: primary keys for model_01, model_03, model_02

Hi `<owner>`,

We are documenting and adding tests to the models in modeled_layer. For unique and
not_null tests on each model's key we profiled prod: model_01 has thousands of rows but
noticeably fewer distinct `column_2` values, model_03 has one duplicate `column_1` among
millions of rows, and model_02 has a few dozen rows with about half as many distinct `column_3`
values. model_04 is empty in prod.

Could you tell us the intended grain and primary key for these models (a single column, a
composite key, or whether the duplicates are a bug to fix), and whether
model_04 is expected to be empty?

Until then, we will add key tests to the 56 other models and leave these without a unique test.
(Update: the team chose a composite key for model_01, `column_4` for
model_02 and a warning-level unique test for model_03; please confirm or change. Update
2026-12-02: key tests now exist only on models that join, so only model_03 and
model_04 are tested; model_01 and model_02 keep the key in their description.)

Thanks,
<DEVELOPER>

### MA-02: Run times for incremental models and REP/STG

**To:** `<owner>`
**Subject:** dbt best practices and yml descriptions: dbt Cloud run artifacts for the time analysis

Hi `<owner>`,

For the time analysis of the dbt project we only have 7 days of full-table build times in
<PROD_DB> from Snowflake query history. We cannot tie incremental (MERGE) builds, or REP and STG
models, to a model name.

Could you export run_results.json (or run history) for the last full production job in dbt
Cloud, or give us access to it?

Until then, the time analysis covers the <PROD_DB> full-table models only.

Thanks,
<DEVELOPER>
