# DDLC Harness — EIS Project (course copy)

> **This repository is a copy of a harness, not a working project.**
> It exists only as the hands-on activity for the **Advanced SDLC & Harness
> Engineering** course (certificate track).

## What this is

The harness was built by me to speed up development inside the **EIS project**
at **Indicium**, a dbt + Snowflake data project. The original lives inside the
EIS dbt repository. Here, only the harness files were copied out so they can be
reviewed as the course deliverable.

There is no dbt code, no models and no client data in this repo.

## What the harness does

It is a six-phase **DDLC** (Data Development Life Cycle) driven by Claude Code
skills. Each phase reads and writes numbered artifacts in
`.harness-context/<workstream>__<task_id>/`, so every phase can run in a fresh
conversation with no hidden state.

| Command | Phase |
|---|---|
| `/ddlc-1-scope` | Scope, discovery plan, acceptance criteria, open questions |
| `/ddlc-2-discover` | Runs discovery; writes findings and missing assets |
| `/ddlc-3-plan` | Writes the development plan |
| `/ddlc-4-develop` | Builds in dev, or applies fixes from `10_fixes.yml` |
| `/ddlc-5-validate` | Checks every acceptance criterion; writes fixes on failure |
| `/ddlc-6-document` | Writes the stakeholder documentation |

Safety rails: dbt may only build against `dev`, and ClickUp is read-only for
Claude (enforced in `.claude/settings.json`).

## Repository map

| Path | Purpose |
|---|---|
| `CLAUDE.md` | Project instructions: code style, macros, git workflow, Claude setup |
| `GLOSSARY.md` | Harness vocabulary |
| `.claude/skills/ddlc-1…6-*/` | One `SKILL.md` per phase |
| `.claude/skills/ddlc-0-shared/` | Shared `CONTRACT.md`, templates and scripts |
| `.claude/settings.json` | Pre-authorized, always-ask and denied commands |
| `.mcp.json` | MCP servers (ClickUp) |
| `.harness-context/` | Example phase artifacts from a real workstream, modified for privacy (see below) |

Start with `.claude/skills/ddlc-0-shared/CONTRACT.md`.

## Privacy note

The harness context in `.harness-context/` was modified for privacy reasons.
Client, system, database and model names, task and project ids, developer
identifiers, row counts and run times were replaced with placeholders or
rounded values. The structure and flow of the artifacts are unchanged, but the
content is illustrative and does not reflect the real client environment.

## Running it

This copy is not meant to run end to end. The skills expect the EIS dbt
project, a Snowflake CLI connection (`eis_dcm`) and ClickUp access, none of
which are included here.

## Context

- **Author:** Victor Giuliano
- **Company / project:** Indicium, EIS
- **Course:** Advanced SDLC & Harness Engineering
