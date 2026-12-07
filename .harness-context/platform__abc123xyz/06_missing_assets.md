# Missing assets: platform__abc123xyz

Data sources, access, or KPI definitions the task needs and nobody on the team has.
`Blocking` is decided by the developer. Status: `open` | `requested` | `resolved` | `waived`.

**Overall:** incomplete

| ID | Asset | Type | Needed for | Blocking | Status | Owner |
|---|---|---|---|---|---|---|
| MA-01 | Primary key definition for model_08, model_09, model_10 (and model_05, empty in prod) | kpi_definition | AC-04 | no | open | `<owner>` |
| MA-02 | Per-model run times for incremental models and for <REP_DB>/<STG_DB> (dbt Cloud run artifacts) | source_data | AC-07 | no | open | `<owner>` |

## Impact if unresolved

- **MA-01:** these models get no unique test, or a composite key chosen in the plan, with the
  reason recorded; AC-04 for them is judged against that. The other 56 models are
  unaffected. Update 2026-12-02: after the scope change only model_09 and
  model_05 still carry key tests (they join); model_08 and model_10 have no
  data test in modeled_layer, so the owner's answer only changes the key named in the YAML.
- **MA-02:** the time analysis covers full-table builds in <PROD_DB> for the last 7 days only.
  AC-07 is non-blocking.

## Draft requests

### MA-01: Primary key definition for four models

**To:** `<owner>`
**Subject:** dbt best practices and yml descriptions: primary keys for model_08, model_09, model_10

Hi `<owner>`,

We are documenting and adding tests to the models in modeled_layer. For unique and
not_null tests on each model's key we profiled prod: model_08 has about 30 thousand rows but
noticeably fewer distinct column_1 values, model_09 has one duplicate column_2 value among
millions of rows, and model_10 has dozens of rows with about half as many distinct column_3
values. model_05 is empty in prod.

Could you tell us the intended grain and primary key for these models (a single column, a
composite key, or whether the duplicates are a bug to fix), and whether
model_05 is expected to be empty?

Until then, we will add key tests to the 56 other models and leave these without a unique test.

Thanks,
<DEVELOPER>

### MA-02: Run times for incremental models and <REP_DB>/<STG_DB>

**To:** `<owner>`
**Subject:** dbt best practices and yml descriptions: dbt Cloud run artifacts for the time analysis

Hi `<owner>`,

For the time analysis of the dbt project we only have 7 days of full-table build times in <PROD_DB>
from Snowflake query history. We cannot tie incremental (MERGE) builds, or <REP_DB> and <STG_DB>
models, to a model name.

Could you export run_results.json (or run history) for the last full production job in dbt
Cloud, or give us access to it?

Until then, the time analysis covers the <PROD_DB> full-table models only.

Thanks,
<DEVELOPER>
