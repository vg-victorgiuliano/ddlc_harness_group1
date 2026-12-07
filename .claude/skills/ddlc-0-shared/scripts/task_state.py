"""Read and write a DDLC task's 00_task_state.yml.

Usage:
    task_state.py init <folder> --workstream W --task-id ID --source clickup|manual --title "T"
    task_state.py show <folder>
    task_state.py check <folder> <phase>
    task_state.py start <folder> <phase>
    task_state.py finish <folder> <phase> <status> "<summary>"
        [--fix-round] [--validation-status S]
    task_state.py override <folder> <phase> "<reason>"

<folder> is a task folder name (supply_chain__123) or a path to it.

Rules enforced here (see CONTRACT.md):
  - Starting a phase resets every later phase to pending, so stale results never unlock
    a phase. Starting develop outside a fix round, or any phase up to plan, also clears the
    validation status; up to plan it also resets fix_round and deletes 10_fixes.yml.
  - An override is only valid for the exact result it was recorded against. If the earlier
    phase finishes again, the override no longer applies.
  - finish needs the phase to be in_progress and the status to be one its phase allows.
"""

import argparse
import hashlib
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml

ROOT = Path(".harness-context")
STATE_FILE = "00_task_state.yml"
FIXES_FILE = "10_fixes.yml"

PHASES = ["scope", "discover", "plan", "develop", "validate", "document"]
SKILLS = {phase: f"/ddlc-{number}-{phase}" for number, phase in enumerate(PHASES, start=1)}
PHASE_STATUSES = ["pending", "in_progress", "done", "blocked", "incomplete"]
# What each phase may finish as. validate is always `done`; its outcome is validation_status.
FINISH_STATUSES = {
    "scope": ["done", "blocked"],
    "discover": ["done", "blocked", "incomplete"],
    "plan": ["done", "blocked"],
    "develop": ["done", "blocked"],
    "validate": ["done"],
    "document": ["done"],
}
VALIDATION_STATUSES = ["passed", "passed_with_pending", "incomplete", "failed"]
MAX_FIX_ROUNDS = 3

# Statuses of the previous phase that let the next one start without an override.
PROCEED_STATUSES = {"done", "incomplete"}


def now():
    # Microseconds: overrides compare finished_at values, which must differ between runs.
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def git(*arguments):
    result = subprocess.run(["git", *arguments], capture_output=True, check=False)
    return result.stdout


def git_sha():
    return git("rev-parse", "--short", "HEAD").decode().strip() or None


def worktree_fingerprint():
    """Hash of every modified or untracked file outside .harness-context/, or 'clean'.

    Develop does not commit, so HEAD alone does not identify the code that was built or
    validated; this does.
    """
    names = sorted(
        name
        for name in git("ls-files", "-m", "-o", "--exclude-standard", "-z").decode().split("\0")
        if name and not name.startswith(".harness-context/")
    )
    if not names:
        return "clean"
    digest = hashlib.sha256()
    for name in names:
        path = Path(name)
        digest.update(name.encode() + b"\0")
        digest.update(path.read_bytes() if path.is_file() else b"<deleted>")
    return digest.hexdigest()[:12]


def resolve(folder):
    path = Path(folder)
    if len(path.parts) == 1:
        path = ROOT / folder
    return path


def load(folder):
    state_path = resolve(folder) / STATE_FILE
    if not state_path.exists():
        sys.exit(f"No task state at {state_path}. Run /ddlc-1-scope first.")
    return yaml.safe_load(state_path.read_text())


def save(folder, state):
    state_path = resolve(folder) / STATE_FILE
    state_path.write_text(yaml.safe_dump(state, sort_keys=False, allow_unicode=True))


def empty_phase():
    return {
        "status": "pending",
        "started_at": None,
        "finished_at": None,
        "git_sha": None,
        "worktree": None,
        "summary": None,
    }


def previous_phase(phase):
    index = PHASES.index(phase)
    return PHASES[index - 1] if index else None


def has_override(state, phase):
    """True when an override was recorded against the previous phase's current result."""
    previous = previous_phase(phase)
    if previous is None:
        return False
    current = state["phases"][previous]["finished_at"]
    return any(
        item["phase"] == phase and item.get("against_finished_at") == current and current is not None
        for item in state.get("overrides", [])
    )


def blocking_reasons(state, phase):
    """Return (message, overridable) for every reason `phase` may not start."""
    previous = previous_phase(phase)
    if previous is None:
        return []
    reasons = []
    previous_status = state["phases"][previous]["status"]
    if previous_status not in PROCEED_STATUSES:
        reasons.append(
            (
                f"{previous} is '{previous_status}'. Run {SKILLS[previous]} first"
                + (", or record an override." if previous_status == "blocked" else "."),
                previous_status == "blocked",
            )
        )
    if phase == "document" and state["validation_status"] == "failed":
        reasons.append(
            ("Validation status is 'failed'. Run /ddlc-4-develop on 10_fixes.yml, then /ddlc-5-validate.", True)
        )
    return reasons


def prerequisite_problems(state, phase):
    """Return the reasons `phase` may not start; empty when it may."""
    overridden = has_override(state, phase)
    return [message for message, overridable in blocking_reasons(state, phase) if not (overridable and overridden)]


def cmd_init(args):
    folder = resolve(args.folder)
    if (folder / STATE_FILE).exists():
        sys.exit(f"{folder / STATE_FILE} already exists.")
    folder.mkdir(parents=True, exist_ok=True)
    state = {
        "task": {
            "folder": folder.name,
            "workstream": args.workstream,
            "task_id": args.task_id,
            "source": args.source,
            "title": args.title,
        },
        "current_phase": "scope",
        "fix_round": 0,
        "validation_status": None,
        "phases": {phase: empty_phase() for phase in PHASES},
        "overrides": [],
    }
    save(args.folder, state)
    print(f"Created {folder / STATE_FILE}")


def cmd_show(args):
    print(yaml.safe_dump(load(args.folder), sort_keys=False, allow_unicode=True))


def cmd_check(args):
    state = load(args.folder)
    problems = prerequisite_problems(state, args.phase)
    if problems:
        for problem in problems:
            print(f"BLOCKED: {problem}")
        sys.exit(1)
    print(
        f"OK: {args.phase} may start. fix_round={state['fix_round']}, "
        f"validation_status={state['validation_status']}"
    )
    if args.phase == "validate":
        built = state["phases"]["develop"].get("worktree")
        if built and built != worktree_fingerprint():
            print(
                "WARNING: the working tree changed since develop finished "
                f"(then {built}, now {worktree_fingerprint()}). Validation will cover the current "
                "code, not what 08_development_overview.md describes."
            )


def cmd_start(args):
    state = load(args.folder)
    problems = prerequisite_problems(state, args.phase)
    if problems:
        sys.exit("BLOCKED: " + " ".join(problems))
    index = PHASES.index(args.phase)

    # Later phases hold results of an earlier run; they no longer apply.
    reset = [phase for phase in PHASES[index + 1 :] if state["phases"][phase]["status"] != "pending"]
    for phase in PHASES[index + 1 :]:
        state["phases"][phase] = empty_phase()

    fix_round = args.phase == "develop" and state["validation_status"] == "failed"
    if index <= PHASES.index("plan"):
        # A new plan (or earlier) starts a fresh validation history.
        state["validation_status"] = None
        state["fix_round"] = 0
        fixes = resolve(args.folder) / FIXES_FILE
        if fixes.exists():
            fixes.unlink()
            print(f"Removed stale {FIXES_FILE}.")
    elif args.phase == "develop" and not fix_round:
        state["validation_status"] = None

    entry = empty_phase()  # a restarted phase drops its previous run's sha, summary and timestamps
    entry["status"] = "in_progress"
    entry["started_at"] = now()
    state["phases"][args.phase] = entry
    state["current_phase"] = args.phase
    save(args.folder, state)
    print(f"{args.phase} started.")
    if reset:
        print(f"Reset to pending (earlier results no longer apply): {', '.join(reset)}.")
    if fix_round:
        print("Fix round: work only on 10_fixes.yml.")


def cmd_finish(args):
    state = load(args.folder)
    phase = args.phase
    entry = state["phases"][phase]
    if entry["status"] != "in_progress":
        sys.exit(f"{phase} is '{entry['status']}', not in_progress. Run task_state.py start first.")
    if args.status not in FINISH_STATUSES[phase]:
        sys.exit(f"{phase} may finish as one of {FINISH_STATUSES[phase]}, not '{args.status}'.")

    if phase == "validate":
        if args.validation_status not in VALIDATION_STATUSES:
            sys.exit(f"validate needs --validation-status, one of {VALIDATION_STATUSES}.")
    elif args.validation_status:
        sys.exit("--validation-status belongs to validate only.")

    fix_round_pending = phase == "develop" and state["validation_status"] == "failed"
    if args.fix_round and not fix_round_pending:
        sys.exit("--fix-round is for develop while the validation status is 'failed'.")
    if fix_round_pending and not args.fix_round and args.status == "done":
        sys.exit("This develop run is a fix round: finish it with --fix-round.")

    entry["status"] = args.status
    entry["finished_at"] = now()
    entry["git_sha"] = git_sha()
    entry["worktree"] = worktree_fingerprint()
    entry["summary"] = args.summary
    if args.fix_round:
        state["fix_round"] += 1
    if phase == "validate":
        state["validation_status"] = args.validation_status
    save(args.folder, state)
    print(f"{phase} finished as {args.status}. fix_round={state['fix_round']}")
    if args.validation_status == "failed" and state["fix_round"] >= MAX_FIX_ROUNDS:
        print(f"FIX_ROUND_LIMIT: {state['fix_round']} rounds reached. Ask the developer how to proceed.")


def cmd_override(args):
    state = load(args.folder)
    reasons = blocking_reasons(state, args.phase)
    if not any(overridable for _, overridable in reasons):
        sys.exit(
            f"Nothing to override: {args.phase} is not blocked by a 'blocked' phase or a "
            "'failed' validation. " + " ".join(message for message, _ in reasons)
        )
    previous = previous_phase(args.phase)
    state["overrides"].append(
        {
            "phase": args.phase,
            "reason": args.reason,
            "at": now(),
            "against_phase": previous,
            "against_finished_at": state["phases"][previous]["finished_at"],
        }
    )
    save(args.folder, state)
    print(f"Override recorded for {args.phase}, valid until {previous} finishes again.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    init = sub.add_parser("init")
    init.add_argument("folder")
    init.add_argument("--workstream", required=True)
    init.add_argument("--task-id", required=True)
    init.add_argument("--source", required=True, choices=["clickup", "manual"])
    init.add_argument("--title", required=True)
    init.set_defaults(func=cmd_init)

    show = sub.add_parser("show")
    show.add_argument("folder")
    show.set_defaults(func=cmd_show)

    for name, func in [("check", cmd_check), ("start", cmd_start)]:
        command = sub.add_parser(name)
        command.add_argument("folder")
        command.add_argument("phase", choices=PHASES)
        command.set_defaults(func=func)

    finish = sub.add_parser("finish")
    finish.add_argument("folder")
    finish.add_argument("phase", choices=PHASES)
    finish.add_argument("status", choices=PHASE_STATUSES[2:])
    finish.add_argument("summary")
    finish.add_argument("--fix-round", action="store_true")
    finish.add_argument("--validation-status")
    finish.set_defaults(func=cmd_finish)

    override = sub.add_parser("override")
    override.add_argument("folder")
    override.add_argument("phase", choices=PHASES)
    override.add_argument("reason")
    override.set_defaults(func=cmd_override)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
