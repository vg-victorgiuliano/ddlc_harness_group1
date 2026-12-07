# Development plan: platform__abc123xyz

- **Inputs:** 01_scope.md, 03_acceptance_criteria.yml, 04_open_questions.md,
  05_discovery_findings.yml, 06_missing_assets.md
- **Missing assets status:** incomplete: MA-01, MA-02 (non-blocking). MA-01 is planned
  around with the keys chosen below (the owner can still change them); MA-02 limits the
  time analysis to <PROD_DB> full-table builds of the last 7 days.

> **Amendment 2026-12-02 (developer): data tests only on models with a join.** The key-test
> parts of this plan (Key decisions, Asset 3 "Key test" column, "Existing tests are carried over
> verbatim", AC-04 row of the coverage table, the Dev run `dbt test` line) now apply to
> `model_09`, `model_02`, `model_05` and `model_04` only. The other
> 56 models are pass-throughs already tested in `models/intermediate/`, so their `data_tests`
> (including `dbt_utils.recency` on `model_18` and `model_12`, and the composite
> `unique_combination_of_columns` on `model_08`) were removed. Descriptions and column docs
> are unchanged. The text below is the original plan, kept for the record. See
> `08_development_overview.md`, section "Scope change".

## Approach

The batch is YAML-only: no `.sql` or `.py` file under `models/modeled_layer` changes, so data
cannot change (scope rule, AC-05). The 60 models are `select *` over intermediate models (D-02),
so column names cannot be read from the SQL. A generator script builds each YAML skeleton from
the prod column list (D-06) and takes the PascalCase spelling and order from the upstream
`int_` model; descriptions are then written by hand and reviewed by the developer. The 43
models in 13 consolidated `_core_<folder>__models.yml` files are split into one `.yml` each
(Q-06), keeping every description, column and test that exists today. Keys follow D-03: 56
models as profiled, four decided here (see Key decisions). The AC-01 inventory and backlog are
generated from the manifest by a re-runnable script (D-01, Q-05). The time analysis is a
report only (D-05): the slow models are intermediate, none is changed.

## Key decisions

Developer answers in this phase:

- **Column spelling:** PascalCase from the upstream `int_` SQL/YAML, else the real spelling
  (snake_case columns such as `column_14`, `column_15` stay as they are). Order = order in
  prod `information_schema`; names are checked case-insensitively against it.
- **Performance:** report only, no model changed.
- **Inventory home:** `docs/dbt_model_inventory/`.
- **MA-01 keys:** "composite key chosen in plan". Profiled in prod (aggregates only):
  - `model_08`: `column_8` + `column_5` + `column_9` is unique (about 30 thousand rows,
    same number of distinct, no nulls). Test `dbt_utils.unique_combination_of_columns` on those
    three; `not_null` on each. `column_1` keeps `not_null` only (fewer distinct values than rows).
  - `model_10`: `column_7` is unique and never null (dozens of rows, all distinct).
    `unique` + `not_null` on it. `column_3` keeps `not_null` only (about half distinct).
  - `model_09`: no composite works. `column_2` has one duplicated value (2 rows, both
    source_a, from `stg_source_a__model_09`); `column_7` has a small number of duplicates; the
    business-key triple has many rows with a null part. So `column_2` gets `not_null` and
    `unique` with `config: severity: warn`, and the description names the known duplicate.
    Fixing the duplicate changes data, so it is out of scope (open question Q-08 below).
  - `model_05`: keeps the existing `unique` + `not_null` on its key. The table
    is empty in prod, so the tests pass trivially; description notes it (MA-01 question).

New open question to add to 04 at the start of develop: **Q-08** model_09 has one duplicated
`column_2` value from the source_a source; who fixes it and when does the test move to `error`?

## Assets, in build order

### 1. `build_inventory.py` + `inventory.csv` + `backlog.md` (docs, new)

- **Path:** `docs/dbt_model_inventory/build_inventory.py`, `docs/dbt_model_inventory/inventory.csv`,
  `docs/dbt_model_inventory/backlog.md`
- **Prod relation:** none (repo files, not warehouse objects)
- **Grain:** inventory: one row per dbt model in `target/manifest.json` (about 1000 today, the
  few analyses included as D-01 counted them)
- **Primary key:** `unique_id` / model name, unique per row
- **Reads from:** `target/manifest.json` after `dbt parse --target dev --no-partial-parse`
- **Logic:** columns: name, path, layer, folder, yml file, consolidated yml (y/n),
  materialization, has description, has columns, share of columns described, has any test,
  has unique, has not_null. The CSVs from <DEVELOPER> only add Status, Developer and Priority
  where they match by name (Q-05); the manifest decides which models exist.
  `backlog.md`: the models outside `modeled_layer`, ranked by gaps (none of the three flags
  first, then missing description, then missing tests), grouped by folder as in D-01, with
  the 8 `dbt parse` warnings from D-04 as the orphaned-YAML section and the time analysis
  (below) as its last section.
- **Materialization:** n/a
- **Tests:** none; checked by AC-01 (row count equals manifest model count)
- **Satisfies:** AC-01, AC-07

Time analysis (inside `backlog.md`, section "Run time"): the top 10 average CTAS times from
D-05 re-run in develop on the same query, plus the slowest `modeled_layer` tables, the
MERGE/INSERT caveat and MA-02. It states that no model was changed. This covers AC-07's
list of slowest models; the "changed models keep row count" part holds because none changes.

### 2. `gen_modeled_yaml.py` (helper, new)

- **Path:** `docs/dbt_model_inventory/gen_modeled_yaml.py`
- **Prod relation:** none
- **Logic:** for each of the 60 models: read the prod relation from the manifest
  (`config.database`, `config.schema`; prod schema, not the dev one), read its columns from
  `<PROD_DB>.information_schema.columns` through `sf_query.py --env prod`, map each to the
  PascalCase name found in the parent `int_` model's SQL final select or YAML (else the
  warehouse name lower-cased only if the existing YAML already spelled it so, else as-is),
  and write a skeleton `<model>.yml` with `version: 2`, `description: >`, columns in prod
  order, and the tests from the key table below. It merges what exists today (descriptions,
  column docs, tests) and never overwrites a non-empty description. It prints models whose
  columns it cannot match. It is a one-off tool; kept in the repo so the split is auditable.
- **Satisfies:** AC-02, AC-03 (supports 3 to 15)

### 3. First batch: 60 model YAMLs (<PROD_DB>, change)

One `<model>.yml` next to each `<model>.sql` / `.py`. Layout rules (CLAUDE.md, reference
`stg_source_c__model_01.yml`): `version: 2`, `description: >` wrapped at 80 characters,
PascalCase column names in output order, descriptions on the model and on every column,
`data_tests` key as the repo uses today, `unique` + `not_null` on the key. Existing tests are
carried over verbatim: `dbt_utils.recency` on `model_18` and `model_12`, the
`relationships` and `accepted_values` tests of `model_05`,
`model_06`, `model_07`, the domain_a models and
`model_19`. Tests that other models' YAML declare against these models (for
example `relationships` to `model_01`) are not touched. SQL, config and aliases are untouched.

- **Path:** `models/modeled_layer/<folder>/<model>.yml` for every row below
- **Prod relation:** `<PROD_DB>.<SCHEMA>.<MODEL>` from `dbt_project.yml` + `generate_schema_name.sql`
  (database `<PROD_DB>`; in prod the custom schema is used, Q-07, D-06). Dev is
  `<DEV_DB>.<DEV_SCHEMA>.<model>`.
- **Grain:** one row per entity named by the model, found from the key; stated in each
  model description
- **Primary key:** the column in the table below (all are existing columns, not new keys; no
  `generate_key` change since SQL is untouched)
- **Reads from:** each model's own `int_` parent (unchanged)
- **Materialization:** unchanged (51 table, 9 incremental per D-02)
- **Satisfies:** AC-02, AC-03, AC-04 (AC-05, AC-06 are checked, not built)

| Folder | Prod schema | Models | Today | Key test |
|---|---|---|---|---|
| domain_a | <SCHEMA_A> | model_20, model_21, model_22, and so on (5 models) | own yml each | existing tests kept; add key unique + not_null where missing (first column per D-03) |
| domain_b | <SCHEMA_B> | model_23, model_24 | consolidated | first column |
| domain_c | <SCHEMA_X> (not the folder name) | model_14 | consolidated, 1 model | `column_10` |
| domain_d | <SCHEMA_D> | model_25 | consolidated, 1 model | first column |
| domain_e | <SCHEMA_E> | model_01, model_26, model_19, model_13, and so on (9 models) | own yml each | model_01 and a few others keep theirs, in PascalCase; `model_13` key is `column_6`; others first column |
| domain_f | <SCHEMA_F> | model_08, model_27, and so on (4 models) | consolidated | model_08 composite (see Key decisions); others first column |
| domain_g | <SCHEMA_G> | model_28, model_29 | consolidated | first column |
| domain_h | <SCHEMA_H> | model_15, model_16, model_17 | consolidated | `column_11`, `column_12`, `column_13` |
| domain_i | <SCHEMA_I> | model_02, model_05, model_30, and so on (5 models) | 1 own yml, 4 consolidated | first column; `model_05` keeps its own |
| domain_j | <SCHEMA_J> | model_09, model_10, model_11, and so on (8 models) | consolidated | `model_11`: `column_4`; `model_09`: `column_2`, `unique` at warn; `model_10`: `column_7`; others first column |
| domain_k | <SCHEMA_K> | model_31, model_32 | consolidated | first column |
| domain_l | <SCHEMA_L> | model_12, model_33 | consolidated | `model_12`: `column_5`; `model_33` first column; recency test on `model_12` kept |
| domain_m | <SCHEMA_M> | model_03, model_18, model_34 | consolidated | first column; recency on `model_18` kept |
| domain_n | <SCHEMA_N> | model_06, model_07, and so on (8 models) | 2 own yml, 6 consolidated | first column |
| domain_o | <SCHEMA_O> | model_04, model_35, and so on (5 models) | consolidated | first column |

"First column" means the first output column, which D-03 profiled as unique and never null for
these models. The generator checks that claim against the model's own YAML before writing and
reports any mismatch instead of guessing.

### 4. Delete 13 consolidated YAMLs (<PROD_DB>, change)

- **Path:** `models/modeled_layer/<folder>/_core_<folder>__models.yml` for domain_b, domain_c,
  domain_d, domain_f, domain_g, domain_h, domain_i, domain_j, domain_k, domain_l,
  domain_m, domain_n, domain_o (13 files; the domain_l, domain_m and domain_j files
  hold tests and column docs that move into the per-model YAMLs first)
- **Prod relation:** none (files)
- **Logic:** deleted only after every model in it has its own YAML and `dbt parse` shows
  no model lost its description, columns or tests. Each file is read before deletion.
- **Satisfies:** AC-03 (no consolidated YAML left in `modeled_layer`)

## Sigma

None. No source_m asset is read or changed (discovery found the source_m connector unavailable).

## Dev run

The exact commands develop will run, in order. Develop first confirms the model and file
list with the developer, as the contract requires.

```bash
uv run --env-file .env dbt parse --target dev --no-partial-parse
uv run --env-file .env dbt build -s path:models/modeled_layer
uv run --env-file .env dbt test -s path:models/modeled_layer
uv run --env-file .env dbt parse --target dev --no-partial-parse
uv run python docs/dbt_model_inventory/build_inventory.py
```

`dbt build` on 60 models includes the 9 incremental ones and the multi-million-row `model_11`;
the long-running ones are `model_09` (about a minute or two) and a few large detail tables. The
build is to dev only (`<DEV_DB>.<DEV_SCHEMA>`).

AC-05 comparison, one query per model through `sf_query.py`, generated by the generator from
the manifest relation (prod from `config.schema`, dev is `<DEV_DB>.<DEV_SCHEMA>`):

```sql
select
    (select count(*) from <PROD_DB>.<SCHEMA>.<MODEL>) as prod_rows
    , (select count(*) from <DEV_DB>.<DEV_SCHEMA>.<MODEL>) as dev_rows
    , (select listagg(column_name, ',') within group (order by ordinal_position)
       from <PROD_DB>.information_schema.columns
       where table_schema = '<SCHEMA>' and table_name = '<MODEL>') as prod_columns
    , (select listagg(column_name, ',') within group (order by ordinal_position)
       from <DEV_DB>.information_schema.columns
       where table_schema = '<DEV_SCHEMA>' and table_name = '<MODEL>') as dev_columns
```

Pass when `prod_rows = dev_rows` and the two column lists are equal. Prod rows move daily, so
a difference in rows is first checked against the age of the dev build; only a difference that
stays after rebuilding is a failure. `model_05` is 0 rows in prod and must be 0
in dev.

## Criteria coverage

| Criterion | Covered by |
|---|---|
| AC-01 | Asset 1: `inventory.csv` row count equals manifest model count; `backlog.md` |
| AC-02 | Assets 2 and 3; checked by manifest query after the final `dbt parse` (0 models without description, 0 undocumented columns) |
| AC-03 | Assets 3 and 4; reviewed against CLAUDE.md and the source_c reference; no `_core_*` file left |
| AC-04 | Asset 3 tests; `dbt test -s path:models/modeled_layer`. Warn-level `unique` on `model_09` is reported as a warning, not a failure; this is stated in 08 and 09 |
| AC-05 | Comparison query above, run for all 60 models after the dev build |
| AC-06 | Final `dbt parse` compared with the 8 baseline warnings in D-04 (they are outside `modeled_layer`) |
| AC-07 | Asset 1 "Run time" section; no model changed for performance, so the row-count part holds trivially. Partial coverage because of MA-02 |

## Deliberately out of scope

- Any change to `.sql` / `.py` models, data or config: scope rule.
- Fixing the duplicate `column_2` value, the `column_1` and `column_3` duplicates, or the
  empty `model_05`: data change; recorded as Q-08 and MA-01.
- Performance changes to intermediate models: developer chose report only (D-05).
- Models outside `modeled_layer` (940), including the 8 baseline `dbt parse` warnings (orphaned
  YAML entries): backlog only (AC-01).
- sqlfluff cleanup and deprecation fixes: not selected by the developer.
- The post-merge full-refresh Merge Job: Q-01, outside the repo.
- Possible orphan tables in prod <PROD_DB> with no model (D-06 additional finding): noted in the
  backlog, not investigated.
- Promotion to prod: after the merge the next prod run only changes the dbt docs, not tables.

## Risks

- **Column casing mismatch:** a PascalCase name that differs from the warehouse spelling would
  be a documented column dbt cannot match. The generator checks every name case-insensitively
  against prod `information_schema` and the final `dbt parse` must show 0 undocumented
  columns; models with columns missing from prod in dev stay for the developer to review.
- **Dropping existing tests or docs during the split:** the generator merges instead of
  overwriting, the three consolidated files with tests are read first, and the test count per
  model in the manifest before and after is compared (it must not go down except for the
  intended additions).
- **Warn-level `unique` hides the `model_09` duplicate:** the description and Q-08 name it so
  it is not forgotten.
- **Writing 60 descriptions is the long part:** 12 models are already fully documented and
  reused; the rest are written from the `int_` SQL and YAML. Descriptions are the AI's
  proposal and are reviewed by the developer before the final parse; none quotes row values.
- **Dev build length and cost:** run in batches by folder if the warehouse queue is long; the
  incremental models build in dev as full loads on first run.
- **`model_24` is a Python model:** it is built the same way, but a Python model needs
  its Snowpark setup in dev; if it fails to run it is reported, and only its YAML is judged.
