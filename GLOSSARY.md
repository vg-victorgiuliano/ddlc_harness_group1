# DDLC Harness

A set of skills that walks a data task through the Data Development Life Cycle.
Each skill leaves its results as files, so the next skill needs no memory of
the earlier conversation.

## Language

**DDLC**:
The Data Development Life Cycle: scope, discovery, plan, develop, validate, document.
_Avoid_: pipeline, workflow, SDLC

**Phase**:
One stage of the DDLC, run by exactly one skill.
_Avoid_: step, stage

**Task**:
One unit of requested data work, identified by a workstream and a task id.
_Avoid_: ticket, story, card

**Workstream**:
The business area a task belongs to, written in snake case (for example `supply_chain`).
_Avoid_: project, domain, team

**Task Folder**:
The directory `.harness-context/<workstream>__<task_id>/` holding everything a task produces.
_Avoid_: task directory, workspace

**Artifact**:
A numbered file in a task folder, written by one phase and read by later phases.
_Avoid_: output file, deliverable

**Task State**:
The artifact `00_task_state.yml`, recording each phase's status and whether the task is blocked or incomplete.
_Avoid_: manifest, progress file

**Acceptance Criterion**:
A checkable statement that must hold for the task to count as met.
_Avoid_: test case, requirement

**Discovery Item**:
One question the discovery phase must answer, with the method declared for answering it.
_Avoid_: investigation, research task

**Open Question**:
A question neither the AI nor the developer could answer yet.
_Avoid_: blocker, TODO

**Missing Asset**:
A data source, access grant or KPI definition the task needs that must be requested from responsible staff.
_Avoid_: gap, dependency

**Blocking**:
Set by the developer on a missing asset or acceptance criterion: leaving it unresolved (or failing it) means the task cannot proceed or has failed.
_Avoid_: critical, required

**Fix Loop**:
The cycle in which validation lists failures, development repairs them, and validation re-checks.
_Avoid_: rework, retry

**Fix Round**:
One pass through the Fix Loop: a develop run that works only on `10_fixes.yml`, counted in the task state. After the third the developer decides how to continue.
_Avoid_: iteration, attempt

**Override**:
The developer's recorded decision to start a phase although the previous one is `blocked` or validation `failed`. Valid only for that exact result.
_Avoid_: bypass, skip

**Known Gap**:
A missing asset, unchecked criterion or accepted-as-is failure that the task ships with, listed with what resolves it.
_Avoid_: caveat, limitation

**Pending Post-Merge**:
An acceptance criterion that can only hold after the merge, such as Sigma promotion or a prod deploy. It becomes a next step in the documentation.
_Avoid_: deferred, todo
