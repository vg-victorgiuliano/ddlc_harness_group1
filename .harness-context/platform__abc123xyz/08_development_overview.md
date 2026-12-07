# Development overview: platform__abc123xyz

Appended, never rewritten: the initial build is the first section, each fix round adds its own.

## Initial build (2026-11-25, git abc1234, working tree not committed)

### Files

| Layer | File | New / changed |
|---|---|---|
| MOD | `models/modeled_layer/<folder>/<model>.yml` for the 60 modeled_layer models | most new, some rewritten |
| MOD | 13 `models/modeled_layer/<folder>/_core_<folder>__models.yml` (one per domain folder: domain_a, domain_b, domain_c and so on) | deleted |
| Docs | `docs/dbt_model_inventory/inventory.csv` (about 1000 model rows) | new |
| Docs | `docs/dbt_model_inventory/backlog.md` (about 940 models outside modeled_layer, orphaned YAML, run time) | new |
| Docs | `docs/dbt_model_inventory/run_time.md`, `run_time.sql` | new |
| Docs | `docs/dbt_model_inventory/gen_modeled_yaml.py`, `build_inventory.py`, `descriptions/*.json`, `drafts/*.json` | new (generators and inputs, re-runnable) |

No `.sql` or `.py` model file changed. Each YAML has PascalCase column names in prod column order,
a description on the model and on every column, and `unique` + `not_null` on the key
(model_01: composite `dbt_utils.unique_combination_of_columns`; model_01 and model_02
surrogate keys `not_null` only; model_03 `column_1` `unique` at `severity: warn`; keys of
model_04, model_05, model_06 and model_07 kept as they were).

### Dev runs

| Command | Result |
|---|---|
| `dbt parse --target dev --no-partial-parse` | pass; warnings identical to the D-04 baseline (see AC-06 below) |
| `dbt build -s path:models/modeled_layer` (first try) | fail: errors and skips. Upstream relations did not exist in dev. Developer chose to build upstream too. |
| `dbt build -s +path:models/modeled_layer --exclude "path:models/reporting"` | about 2000 pass, 1 warn, 1 error, some skips (about an hour). The error is `stg_source_k__model_08` (see Deviations); the skips are its descendants. The warn is `unique_model_03_column_1` (expected, Q-08). |
| `dbt run --full-refresh -s stg_source_k__model_08` | fail, same error (numeric overflow on `column_5`, very large source value) |
| `dbt build -s "stg_source_k__model_08+,+path:models/modeled_layer"` (rerun after the developer pulled the staging fix) | pass: 0 errors, 0 skips. The 3 skipped modeled models are now built. |
| `dbt test -s path:models/modeled_layer` (before the staging fix) | every test on the built modeled models passes, except model_03 `unique` at warn (1 duplicate group). Failures only on: tests of the 3 unbuilt models (table missing) and `relationships` tests in `models/reporting` YAML (reporting tables not built in dev). |

AC checks:

- AC-02: 60 modeled models, 60 own YAML files, 0 consolidated files, 0 undocumented columns, 0 models
  without a description, 0 models without a key test (from `target/manifest.json`).
- AC-06: 7 parse warnings, the exact set listed in D-04 (macro `macro_01` patch, patches
  for `base_source_i__model_09` and `int_model_10`, 4 dependent tests).
  D-04 says "8" but lists 7 items; the set is unchanged and none is in modeled_layer.
- AC-05 columns: for all 60 models, dev and prod have the same column set. The order differs in
  7 models (model_11, model_12, model_13, model_07, model_14, model_08, model_15): the YAML follows
  prod order as 07 says.
- AC-05 row counts: below. About half equal, about half differ, 0 not built. No SQL changed, so no
  difference comes from this task; the causes below are not verified and are for validate to judge.

### Built relations

Counts by `sf_query.py` (prod: `<PROD_DB>.<SCHEMA_n>.<TABLE_n>`, `--env prod`; dev:
`<DEV_DB>.<DEV_SCHEMA>.<TABLE_n>`). Grain check: key tests passed in dev for every built model
(unique + not_null), except model_03 (known duplicate, warn). `model_04` has 0 rows in both, as
expected. The full table listed every one of the 60 models; it is collapsed here to a
representative sample.

| Model | Prod relation | Prod rows | Dev rows | Diff |
|---|---|---|---|---|
| model_01 | `<PROD_DB>.<SCHEMA_1>.<TABLE_1>` | thousands | same | 0 |
| model_02 | `<PROD_DB>.<SCHEMA_2>.<TABLE_2>` | tens | same | 0 |
| model_03 | `<PROD_DB>.<SCHEMA_3>.<TABLE_3>` | millions | millions | a few more |
| model_04 | `<PROD_DB>.<SCHEMA_4>.<TABLE_4>` | 0 | 0 | 0 |
| model_05 | `<PROD_DB>.<SCHEMA_5>.<TABLE_5>` | hundreds of thousands | hundreds of thousands | a few more |
| model_06 | `<PROD_DB>.<SCHEMA_4>.<TABLE_6>` | millions | millions | fewer in dev |
| model_07 | `<PROD_DB>.<SCHEMA_6>.<TABLE_7>` | millions | millions | fewer in dev |
| model_11 | `<PROD_DB>.<SCHEMA_3>.<TABLE_8>` | millions | hundreds of thousands | far fewer in dev |
| model_16 | `<PROD_DB>.<SCHEMA_3>.<TABLE_9>` | hundreds of thousands | hundreds of thousands | more than prod, by a large share |
| and so on | | | | |

Reading the differences (hypotheses, not verified here):

- Small positive differences: dev was built from live sources later than the last prod
  run, so a few new rows are expected.
- Larger differences (model_11, model_06, model_13, model_07, model_08, model_12, model_16): these
  tables are incremental, snapshot-based or history-dependent, so a first dev build need not match
  accumulated prod. model_16 is larger in dev and should be looked at first in validate.

### DCM

Not in scope (no semantic view or DCM definition changed).

### source_i (BI tool)

Not in scope.

### Deviations from the plan

- The upstream chain had to be built in dev (developer's choice) because dev held none of the
  `int_` and `stg_` relations the modeled tables read from. This took about an hour.
- `stg_source_k__model_08` first failed in dev with a numeric overflow on `column_5`
  (very large source value), also after `--full-refresh`, and skipped 3 modeled models
  (model_14, model_15 and one more). It was a staging problem outside this task
  (YAML only); the developer had already solved it in dev, pulled it, and the rerun above is green.
  The staging fix is not part of this task's changes. After the rerun all 60 models are built:
  counts are in the table and their key tests pass. Columns: same set as prod for all 3;
  two differ in order, one matches.
  AC-05 totals are now: about half equal, about half differ, 0 not built (the 3 are slightly below
  prod).
- The inventory has about 1000 model nodes in the manifest, close to the estimate in 07.
- Key tests are written under `data_tests:` (dbt 1.11 syntax), as in the existing YAML.
- D-04 states 8 baseline parse warnings but lists 7; the parse still gives the same 7.
- No model was changed for performance; `run_time.md` is a report only (slowest modeled table:
  model_03, about a minute and a half on average).
- Lint: sqlfluff applies to `.sql` only and no `.sql` file changed.

<!-- Fix rounds are appended below this line. -->

## Fix round 1 (2026-11-25)

Fixes applied: F-01 (AC-01, inventory rows fewer than the manifest model count by 5).

| Command | Result |
|---|---|
| `dbt parse --target dev --no-partial-parse` | pass; same 7 baseline warnings |
| `uv run python docs/dbt_model_inventory/build_inventory.py` | all manifest models (about 1000) written to `inventory.csv` |

Changed: `docs/dbt_model_inventory/inventory.csv` (5 rows added) and `backlog.md`
(header now: about 1000 models, 60 first batch, about 940 backlog). The five models added by the
merge of dev: `stg_source_i__model_17`, `stg_source_i__model_18`,
`base_source_i__model_19`, `base_source_i__model_20`,
`base_source_j__model_21`. The four source_i ones are in the backlog; `base_source_j__model_21` is
fully documented and tested, so it is in the inventory only.

Check run: model names in `target/manifest.json` equal the `name` column of `inventory.csv`
(counts equal, no duplicates, sets equal). No model, YAML under `models/` or Snowflake object
changed in this round. The inventory count in the Files table above is superseded.

## Scope change (2026-12-02): data tests only on models with a join

Requested by the developer after validation and documentation. Not a validation fix round:
`fix_round` stays 1. Committed as `abc1234` ("took off unecessary tests"). Rule: a
`modeled_layer` model keeps data tests only if its SQL contains a join; pass-throughs are tested
in `models/intermediate/`.

### Files

| Layer | File | New / changed |
|---|---|---|
| MOD | 56 `models/modeled_layer/<folder>/<model>.yml` (every modeled_layer YAML except the 4 below; a few had been stripped by hand before the scripted pass over the others) | changed: all `data_tests:` blocks removed |
| MOD | 4 YAML files (model_01, model_02, model_08, model_09) | changed: model description no longer mentions the removed tests |
| Docs | `docs/dbt_model_inventory/inventory.csv` | regenerated: 56 rows changed (test flags of the 56 models without a join); `backlog.md` unchanged |

Kept with tests (the models whose `.sql` contains a join): `model_03`, `model_06`,
`model_04`, `model_07`. Join detection: case-insensitive search for
`join` in each `.sql` of `models/modeled_layer`, not a hand review. No `.sql`, `.py` or config
file changed; model descriptions and column docs are untouched.

### Dev runs

| Command | Result |
|---|---|
| `dbt parse --target dev --no-partial-parse` | pass; same 7 baseline warnings (AC-06) |
| manifest query, `models/modeled_layer` | 60 models, 0 without description, 0 undocumented columns (AC-02) |
| manifest query, tests by `attached_node` | 20 tests on the 4 join models (`model_04` 14, `model_06` 2, `model_07` 2, `model_03` 2); 0 on the other 56 |
| `dbt test --target dev -s model_03 model_06 model_04 model_07` | 19 of the 20 own tests pass, 1 warns (`unique_model_03_column_1`, known duplicate, Q-08). The selection also pulls in 3 `relationships` tests from `models/reporting` YAML that error because the `<REP_DB>` dev tables do not exist in dev (same known gap as before, not counted) |
| `uv run python -B docs/dbt_model_inventory/build_inventory.py` | all manifest models written; 56 rows differ from the previous file |

Tests that other models' YAML declare against `model_05`, `model_22` and `model_03`
(`relationships`) are unchanged.

### Deviations from the plan

- The plan (07) put `unique` + `not_null` on the key of all 60 models; this is now 4 models
  (amendment at the top of 07, AC-04 amended in 03).
- The composite key test on `model_01`, the key tests on `model_02`, and the `dbt_utils.recency`
  tests on `model_08` and `model_09` are gone, so freshness of those two tables is no
  longer checked in `modeled_layer`.
- `00_task_state.yml` was not changed: it is written by `task_state.py` only. Its `worktree`
  fingerprint no longer matches the tree, so `task_state.py check validate` will warn.
