"""Report which tools a DDLC phase needs and whether each is available.

Usage:
    preflight.py <phase>

Prints one line per tool: `ok`, `missing` (with the fallback from CONTRACT.md) or
`session` (an MCP connector the script cannot see; check your own tool list).
Always exits 0: a missing tool degrades the phase, it does not stop it.
"""

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

MIN_SNOW_VERSION = (3, 24, 0)
CONNECTION = os.environ.get("HARNESS_SNOW_CONNECTION", "eis_dcm")
MANIFEST = Path("target/manifest.json")

NEEDS = {
    "scope": ["clickup", "manifest"],
    "discover": ["snow", "connection", "manifest", "sigma"],
    "plan": ["manifest"],
    "develop": ["dbt", "snow", "connection", "sigma"],
    "validate": ["snow", "connection", "dbt", "sigma"],
    "document": [],
}


def run(command):
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    return result.returncode, (result.stdout + result.stderr).strip()


def check_snow():
    if shutil.which("snow") is None:
        return "missing", "Snowflake CLI not on PATH; install per dcm/README.md (uv tool install)."
    _, output = run(["snow", "--version"])
    match = re.search(r"(\d+)\.(\d+)\.(\d+)", output)
    if not match:
        return "missing", "Could not read the snow version."
    version = tuple(int(part) for part in match.groups())
    if version < MIN_SNOW_VERSION:
        return "missing", f"snow {match.group(0)} is older than 3.24.0; run `uv tool upgrade snowflake-cli`."
    return "ok", f"snow {match.group(0)}"


def check_connection():
    if shutil.which("snow") is None:
        return "missing", "No snow CLI; fall back to `dbt show --inline`."
    code, _ = run(["snow", "connection", "test", "-c", CONNECTION])
    if code != 0:
        return "missing", f"Connection {CONNECTION} failed; fall back to `dbt show --inline`."
    return "ok", f"connection {CONNECTION}"


def check_dbt():
    code, output = run(["uv", "run", "--env-file", ".env", "dbt", "--version"])
    if code != 0:
        return "missing", "dbt not runnable through uv."
    installed = next((line.strip() for line in output.splitlines() if "installed" in line), "dbt")
    return "ok", f"dbt {installed}"


def check_manifest():
    if not MANIFEST.exists():
        return "missing", "No target/manifest.json; run `uv run --env-file .env dbt parse --target dev`."
    return "ok", f"{MANIFEST} present"


CHECKS = {
    "snow": check_snow,
    "connection": check_connection,
    "dbt": check_dbt,
    "manifest": check_manifest,
    "clickup": lambda: ("session", "ClickUp MCP: check your tools; fallback is task_description.md."),
    "sigma": lambda: ("session", "Sigma connector: check your tools; fallback is status: skipped."),
}


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in NEEDS:
        sys.exit(f"Usage: preflight.py <{'|'.join(NEEDS)}>")
    phase = sys.argv[1]
    print(f"Preflight for {phase}:")
    for tool in NEEDS[phase]:
        status, detail = CHECKS[tool]()
        print(f"  {tool:<11} {status:<8} {detail}")


if __name__ == "__main__":
    main()
