# dbt SNOWFLAKE — Claude Code Instructions

## Project Overview
dbt project targeting Snowflake for client ExampleCo.
Cloud project-id: <PROJECT_ID>.

Layers: STG (staging) → MOD (intermediate/modeled) → REP (reporting).
Sources: SOURCE_A, SOURCE_B, SOURCE_C, and so on (one folder per source system).

## Code Style — Quick Reference

The canonical reference models are in `models/staging/sapdatasphere/`.
When in doubt, match `stg_sapdatasphere__customer.sql` visually.

**SQL rules (strict):**
- Lowercase all keywords and function names.
- 4-space indentation, leading commas, leading operators (`and`, `or`, `||`).
- No table/CTE aliases — reference CTEs by their full name always.
- Final assembly columns in PascalCase; all intermediate columns in snake_case.
- No trailing semicolon.
- Snowflake: `dateadd('day', 1, col)`, `!=` not `<>`, `coalesce` not `ifnull`.
- Comments: `/* */` only, ≤ 80 chars/line. Code: ≤ 120 chars/line.
- Deduplication: `qualify row_number() over (...) = 1`.
- Surrogate keys: `{{ generate_key([...]) }}`.

**Model SQL structure (in order):**
1. Functional header `/* */` (Description / Overview / Business logic)
2. Jinja constants (`organization_id`, `source_system`)
3. `with` block: source extracts → helpers → transformation → final assembly
4. `select * from stg_source__entity`

**YAML rules:**
- One `.yml` file per model, same folder.
- `version: 2`, `description: >` (block scalar, 80-char wrap).
- Column names in PascalCase, same order as SELECT output.
- `unique` + `not_null` tests on primary key.

## Key Macros
- `{{ generate_key([list]) }}` — SystemUnique[model]SourceId key
- `{{ calculate_date_offset(months_to_subtract=N) }}` — date offset
- `{{ append_undefined_row_if_dim() }}` — post-hook on intermediate dims

## Common Commands
```bash
uv run --env-file .env dbt run -s <model>
uv run --env-file .env dbt test -s <model>
uv run --env-file .env sqlfluff lint <path/to/model.sql>
uv run --env-file .env sqlfluff fix <path/to/model.sql>
```

## Claude Code Setup

This section documents how Claude Code is configured in this project so that
every team member gets the same experience after cloning.

### Configuration files

| File | In git | Purpose |
|---|---|---|
| `CLAUDE.md` (this file) | Yes | Project instructions, code style, macros |
| `.claude/settings.json` | Yes | Pre-authorized commands and project-level settings |
| `.claude/settings.local.json` | **No** | Personal/machine overrides — never commit |
| `.claude/skills/<name>/SKILL.md` | Yes | Slash-command skills shared with the whole team |

No setup is required after cloning — all shared Claude configuration is already
tracked in the repository.

### Skills

Skills extend Claude with reusable slash commands. Each skill is a `SKILL.md`
file in `.claude/skills/<skill-name>/` and is invoked by typing `/<skill-name>`
(optionally followed by arguments) in a message to Claude.

**Available skills:**

| Command | Purpose |
|---|---|
| `/standardize-base-model <path>` | Rewrites a base model `.sql` + `.yml` to project standard |
| `/standardize-stage-model <path>` | Rewrites a staging model `.sql` + `.yml` to project standard |
| `/test-azure-pipeline [file]` | Runs an Azure pipeline spec step-by-step in a fresh Docker ADO-agent container |
| `/ddlc-1-scope <clickup id \| folder>` | DDLC 1: scope, discovery plan, acceptance criteria, open questions |
| `/ddlc-2-discover <folder>` | DDLC 2: runs discovery; writes findings and missing assets |
| `/ddlc-3-plan <folder>` | DDLC 3: writes the development plan |
| `/ddlc-4-develop <folder>` | DDLC 4: builds in dev, or applies `10_fixes.yml` |
| `/ddlc-5-validate <folder>` | DDLC 5: checks every acceptance criterion; writes fixes on failure |
| `/ddlc-6-document <folder>` | DDLC 6: writes the stakeholder documentation |

**Examples:**
```
/standardize-base-model models/staging/source_b/base_source_b__i_customer.sql
/standardize-stage-model models/staging/source_a/stg_source_a__customer.sql
/test-azure-pipeline azure-pipelines-ci.yml
```

The `ddlc-*` skills form the DDLC harness. Each phase reads and writes numbered
artifacts in `.harness-context/<workstream>__<task_id>/`, so every phase can run in a
fresh conversation. Their shared rules, templates and scripts are in
`.claude/skills/ddlc-0-shared/` (start with `CONTRACT.md`); vocabulary is in
`GLOSSARY.md`, the design decision in `docs/adr/0001-file-based-phase-handoff.md`.
They need the Snowflake CLI connection `eis_dcm` from `dcm/README.md`, and ClickUp
via `.mcp.json` (log in once with `/mcp`). The Sigma connector is not in `.mcp.json`: add it
yourself as a claude.ai connector, otherwise Sigma items are skipped (never guessed).

`/test-azure-pipeline` needs a gitignored `ci.env` in the repo root holding
the same variable names as the `DBT_SNOWFLAKE_CI` / `DBT_SNOWFLAKE_CD`
variable groups, with values valid for whoever is testing.

If `<path>` is omitted, Claude will ask which model to standardize.

**Adding a new skill:**
1. Create `.claude/skills/<skill-name>/SKILL.md` with a frontmatter block
   containing `name:` and `description:`, followed by the full instructions.
2. Commit the file — it becomes available to the whole team immediately.

Use `.claude/skills/standardize-stage-model/SKILL.md` as a template for the
expected frontmatter and instruction format.

### Pre-authorized commands

`.claude/settings.json` lists the commands Claude may run without prompting
for confirmation. It covers the read-only and safe operations used in daily
work on this project:

- `uv run --env-file .env dbt *` — all dbt operations
- `uv run --env-file .env sqlfluff lint/fix *` — linting and auto-fix
- Read-only git: `git status`, `git diff*`, `git log*`, `git branch*`
- `ls*` — directory listing

Destructive operations (`git push`, `git reset --hard`, `rm`, etc.) are NOT
pre-authorized and will always prompt for confirmation before running.

The same file also sets two stricter rule types:

- **Always ask:** `snow dcm deploy*` prompts every time, even if allowed elsewhere.
- **Denied (never runs):**
  - dbt with `--target prod`, `--target=prod`, `-t prod` and the same three forms for
    `ci`. Dev is the only target Claude may build against.
  - ClickUp write tools matching `mcp__clickup__clickup_create*`, `..._update*` and
    `..._delete*`. ClickUp is read-only for Claude.

Other write-capable ClickUp tools (comments, chat messages, tags) are not covered by
these patterns; the DDLC contract forbids them, but the settings do not enforce it.

To add a personal override without affecting teammates, create
`.claude/settings.local.json` (gitignored):
```json
{
  "permissions": {
    "allow": ["Bash(your-custom-command *)"]
  }
}
```

### Memory

Claude maintains a persistent auto-memory for this project at:
```
~/.claude/projects/<project-hash>/memory/
```

This is machine-local and gitignored. Claude reads it at the start of every
session and writes to it when it learns something new. It records things like:
- Architecture decisions and layer patterns
- Code style confirmations and corrections
- Git commit conventions
- Any rule explicitly requested to be remembered

To ask Claude to remember something: _"remember that..."_
To ask Claude to forget something: _"forget that [rule]"_

### Hooks (optional automation)

Hooks run shell commands automatically on Claude Code events (e.g., after
every file write). They are configured under the `"hooks"` key in
`.claude/settings.json` (shared) or `.claude/settings.local.json` (personal).

Example — auto-run `sqlfluff fix` after Claude writes or edits any `.sql` file:
```json
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Write|Edit",
        "hooks": [
          {
            "type": "command",
            "command": "file=$(echo $CLAUDE_TOOL_INPUT | jq -r '.file_path // empty'); [[ \"$file\" == *.sql ]] && uv run --env-file .env sqlfluff fix \"$file\" || true"
          }
        ]
      }
    ]
  }
}
```

Add hooks to `.claude/settings.local.json` for personal automation, or to
`.claude/settings.json` to share them with the whole team.

## Git Workflow
Branch: `feature/<scope>`, `fix/<scope>`, `refactor/<scope>` or `chore/<scope>` from `dev`.
PR target: `dev`.

**Always commit** — these belong to the whole team:
```
CLAUDE.md
.claude/settings.json
.claude/skills/
.mcp.json
.harness-context/
```

**Never commit** — personal or machine-specific:
```
.claude/settings.local.json
.claude/projects/
.claude/todos/
.claude/agent-memory/
```
