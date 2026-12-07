"""Run one read-only query on Snowflake through the Snowflake CLI and print JSON.

Usage:
    sf_query.py "<sql>"
    sf_query.py --file <path.sql>
    sf_query.py "<sql>" --max-rows 500 --connection eis_dcm

`{{ ref('model') }}` and `{{ source('src', 'table') }}` in the SQL are replaced with the
relations in target/manifest.json: the developer's dev relations by default (validation),
or the prod relations with `--env prod` (discovery). Prod is read only; the role cannot
write there.

The SQL is parsed with sqlglot (Snowflake dialect) and refused unless it is exactly one
select / with-select / set operation / show / describe statement, with no SELECT ... INTO.
The check runs again on the SQL that is actually sent (after the row cap is applied).
Developer roles can write in dev, so this check is what keeps discovery and validation
read-only. `snow` templating is disabled for the call.

Output: {"rows": [...], "row_count": N, "truncated": bool}
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import sqlglot
from sqlglot import exp

DEFAULT_CONNECTION = os.environ.get("HARNESS_SNOW_CONNECTION", "eis_dcm")
READ_ONLY_TYPES = (exp.Select, exp.SetOperation, exp.Show, exp.Describe)
# sqlglot falls back to a bare Command for statements it cannot parse fully.
READ_ONLY_COMMANDS = {"SHOW", "DESC", "DESCRIBE"}


MANIFEST = Path("target/manifest.json")
# ref('model') or ref('package', 'model'): group 1 is the package (if given), group 2 the model.
REF_PATTERN = re.compile(r"\{\{\s*ref\(\s*(?:['\"](\w+)['\"]\s*,\s*)?['\"](\w+)['\"]\s*\)\s*\}\}")
SOURCE_PATTERN = re.compile(r"\{\{\s*source\(\s*['\"](\w+)['\"]\s*,\s*['\"](\w+)['\"]\s*\)\s*\}\}")


def refuse(message):
    print(json.dumps({"error": message}))
    sys.exit(2)


def relation(node, env="dev"):
    name = node.get("alias") or node.get("identifier") or node["name"]
    if env == "dev" or node["resource_type"] == "source":
        # Sources (RAW) live in the same place in every environment.
        return f"{node['database']}.{node['schema']}.{name}"
    # Prod naming, from macros/generate_database_name.sql and generate_schema_name.sql:
    # outside dev/ci the configured database and schema are used as written.
    database, schema = node["config"].get("database"), node["config"].get("schema")
    if not database or not schema:
        refuse(
            f"Cannot derive the prod relation of {node['name']}: it has no configured "
            "database and schema in dbt_project.yml / model config."
        )
    return f"{database}.{schema}.{name}"


def resolve_refs(sql, env="dev"):
    if not REF_PATTERN.search(sql) and not SOURCE_PATTERN.search(sql):
        return sql
    if not MANIFEST.exists():
        refuse("The SQL uses ref()/source() but target/manifest.json is missing; run `dbt parse --target dev`.")
    manifest = json.loads(MANIFEST.read_text())
    nodes = {}  # model name -> every node with that name, one per package
    for node in manifest["nodes"].values():
        if node["resource_type"] in ("model", "seed", "snapshot"):
            nodes.setdefault(node["name"], []).append(node)
    sources = {(node["source_name"], node["name"]): relation(node, env) for node in manifest["sources"].values()}

    def ref(match):
        package, name = match.group(1), match.group(2)
        candidates = [node for node in nodes.get(name, []) if package in (None, node["package_name"])]
        if not candidates:
            refuse(f"No model named {package + '.' if package else ''}{name} in the manifest.")
        if len(candidates) > 1:
            packages = ", ".join(sorted(node["package_name"] for node in candidates))
            refuse(f"Model {name} exists in several packages ({packages}); use ref('<package>', '{name}').")
        return relation(candidates[0], env)  # only the models actually referenced

    def source(match):
        key = (match.group(1), match.group(2))
        if key not in sources:
            refuse(f"No source {key[0]}.{key[1]} in the manifest.")
        return sources[key]

    return SOURCE_PATTERN.sub(source, REF_PATTERN.sub(ref, sql))


def check_read_only(sql):
    try:
        statements = [s for s in sqlglot.parse(sql, read="snowflake") if s is not None]
    except sqlglot.errors.ParseError as error:
        refuse(f"Could not parse the SQL: {error}")
    if len(statements) != 1:
        refuse(f"Exactly one statement is allowed; got {len(statements)}.")
    statement = statements[0]
    # `select ... into <table>` parses as a Select but is regenerated as CREATE TABLE AS.
    if statement.find(exp.Into) is not None:
        refuse("SELECT ... INTO is not allowed.")
    # Some SYSTEM$ functions change state (abort sessions, cancel queries) from inside a select.
    for function in statement.find_all(exp.Anonymous):
        if function.name.upper().startswith("SYSTEM$"):
            refuse(f"SYSTEM$ functions are not allowed: {function.name}.")
    if isinstance(statement, READ_ONLY_TYPES):
        return statement
    if isinstance(statement, exp.Command) and str(statement.this).upper() in READ_ONLY_COMMANDS:
        return statement
    refuse(f"Only read-only statements are allowed; got {type(statement).__name__}.")


def apply_row_cap(statement, sql, max_rows):
    """Limit select queries to max_rows + 1 so truncation can be detected."""
    if isinstance(statement, exp.Select) and statement.args.get("limit") is None:
        return statement.limit(max_rows + 1).sql(dialect="snowflake")
    if isinstance(statement, exp.SetOperation):
        # Wrap the regenerated SQL: a trailing `-- comment` in the raw text would hide the `)`.
        return f"select * from ({statement.sql(dialect='snowflake')}) limit {max_rows + 1}"
    return sql


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("sql", nargs="?")
    parser.add_argument("--file")
    parser.add_argument("--max-rows", type=int, default=200)
    parser.add_argument("--connection", default=DEFAULT_CONNECTION)
    parser.add_argument(
        "--env",
        choices=["dev", "prod"],
        default="dev",
        help="Which relations ref() resolves to: the developer's dev build (validation) or the "
        "prod relations (discovery, where dev may be empty or stale). Reads only.",
    )
    args = parser.parse_args()

    if bool(args.sql) == bool(args.file):
        refuse("Pass the SQL either inline or with --file, not both.")
    sql = Path(args.file).read_text() if args.file else args.sql
    sql = resolve_refs(sql.strip().rstrip(";"), args.env)

    statement = check_read_only(sql)
    capped_sql = apply_row_cap(statement, sql, args.max_rows)
    # Check what will actually run, not only what was submitted: the cap regenerates the SQL.
    check_read_only(capped_sql)

    if shutil.which("snow") is None:
        refuse("Snowflake CLI 'snow' not found on PATH. See dcm/README.md to install it.")

    result = subprocess.run(
        # Templating off: no <% %> / &{ } / {{ }} substitution of env vars inside the query.
        ["snow", "sql", "-c", args.connection, "--format", "json", "--enable-templating", "NONE", "-q", capped_sql],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        refuse(f"snow sql failed: {(result.stderr or result.stdout).strip()}")

    rows = json.loads(result.stdout or "[]")
    # A single statement may still come back wrapped in an outer list.
    if rows and isinstance(rows[0], list):
        rows = rows[-1]
    truncated = len(rows) > args.max_rows
    rows = rows[: args.max_rows]
    print(json.dumps({"rows": rows, "row_count": len(rows), "truncated": truncated}, default=str, indent=2))


if __name__ == "__main__":
    main()
