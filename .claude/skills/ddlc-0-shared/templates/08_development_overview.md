# Development overview: <workstream>__<task_id>

Appended, never rewritten: the initial build is the first section, each fix round adds its own.

## Initial build (<YYYY-MM-DD>, git <sha>)

### Files

| Layer | File | New / changed |
|---|---|---|
| MOD | `models/<...>.sql` | new |

### Dev runs

| Command | Result |
|---|---|
| `uv run --env-file .env dbt build -s <selection>` | <pass / fail: N models, N tests, N errors> |

### Built relations

| Relation | Row count | Grain check |
|---|---|---|
| `<DB>.<SCHEMA>.<model>` | <n> | <key count = row count: yes/no> |

### DCM

<`snow dcm plan` summary (creates / alters / drops) and whether it was deployed to DCM_DEV.
"Not in scope" otherwise.>

### Sigma

<Assets created or changed, their folder and dev data source, or "build spec only" with the
spec, or "not in scope".>

### Deviations from the plan

- <what changed versus 07, and why>

<!-- Fix rounds are appended below this line. -->

## Fix round <N> (<YYYY-MM-DD>, git <sha>)

| Fix | Change | Files | Rerun result |
|---|---|---|---|
| F-01 | <what was changed> | `<path>` | <pass / fail> |
