---
name: ddlc-6-document
description: DDLC phase 6. Writes the stakeholder-facing documentation of what was delivered, what was left, and what comes next.
disable-model-invocation: true
---

# DDLC document

`$ARGUMENTS` is the task folder. Read `.claude/skills/ddlc-0-shared/CONTRACT.md` in full first.

## 1. Start

```bash
uv run python .claude/skills/ddlc-0-shared/scripts/task_state.py check <folder> document
uv run python .claude/skills/ddlc-0-shared/scripts/task_state.py start <folder> document
```

Read every artifact in the task folder, `01` through `10`.

## 2. Write `11_documentation.md`

Fill the template for business stakeholders and the PR reviewer: plain language, no SQL,
prod locations (where things will live after the merge), not dev ones. Every acceptance
criterion appears in "How we know it is right" with its final result. Prod locations come
from each asset's `Prod relation` in `07_development_plan.md`; never infer one, and if a
built asset has none, ask the developer and say so in the gaps. Every decision from an
answered open question or a developer choice appears under decisions. Every known gap,
unresolved missing asset, and open question appears under gaps with what resolves it. Every
`pending_post_merge` item becomes a numbered next step; Sigma promotion is a checklist
(folder move, source swap from `REP_DEV.<DEV_SCHEMA>` to prod). Unresolved missing assets'
draft emails go in the appendix.

Done when a stakeholder who reads only this file knows what they got, how it was checked,
what is missing, and what happens next.

## 3. Check the technical docs

Every model built or changed has its `.yml` description and column descriptions filled in.
Fill any gap.

## 4. Finish

```bash
uv run python .claude/skills/ddlc-0-shared/scripts/task_state.py finish <folder> document done "<one line>"
```

Remind the developer to commit the task folder with the branch and open the PR to `dev`.
