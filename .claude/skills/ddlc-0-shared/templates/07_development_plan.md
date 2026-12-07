# Development plan: <workstream>__<task_id>

- **Inputs:** 01_scope.md, 03_acceptance_criteria.yml, 04_open_questions.md,
  05_discovery_findings.yml, 06_missing_assets.md
- **Missing assets status:** <none | incomplete: MA-xx, MA-yy (non-blocking) | override: reason>

## Approach

<Three to six sentences: the shape of the solution and why this shape, citing the findings
(D-xx) that drove it.>

## Assets, in build order

One block per asset, ordered by dependency: sources → STG → MOD → REP → semantic views → Sigma.

### 1. `<model_name>` (<layer>, new | change)

- **Path:** `models/<...>/<model_name>.sql` (+ `.yml`) | `dcm/sources/definitions/semantic_views/<file>.sql`
- **Prod relation:** `<DB>.<SCHEMA>.<NAME>` where it will live after the merge
- **Grain:** one row per <...>
- **Primary key:** `<PascalCaseKey>` via `{{ generate_key([...]) }}`
- **Reads from:** <refs / sources>
- **Logic:** <joins, filters, business rules, with their source (scope rule, Q-xx answer, D-xx)>
- **Materialization:** <view | table | incremental>
- **Tests:** <unique + not_null on key, relationships, accepted_values, custom>
- **Satisfies:** <AC-xx, AC-yy>

## Sigma

<Workbook / page / element to create or change, its data source in dev, filters and controls,
and which criterion each element proves. Add the prod folder and prod data source it will be
promoted to ("to be confirmed" if unknown, with the open question). "None" when not in scope.>

## Dev run

The exact commands develop will run, in order:

```bash
uv run --env-file .env dbt build -s <selection>
```

## Criteria coverage

| Criterion | Covered by |
|---|---|
| AC-01 | <asset or step> |

Every criterion in 03 appears here. Criteria that cannot be covered (missing asset, open
question) are listed with the reason.

## Deliberately out of scope

- <item, and why: scope decision, missing asset, open question>

## Risks

- <risk and mitigation>
