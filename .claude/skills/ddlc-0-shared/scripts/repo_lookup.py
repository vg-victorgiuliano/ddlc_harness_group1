"""Deterministic discovery over the dbt project: manifest lookups and sqlglot parsing.

Usage:
    repo_lookup.py find <text>              models, sources, seeds whose name or path contains text
    repo_lookup.py model <model_name>       materialization, relation, columns, tests, parents
    repo_lookup.py lineage <model_name>     upstream and downstream nodes (full depth)
    repo_lookup.py sources [<source_name>]  source tables with their RAW relations
    repo_lookup.py columns <model_name>     output columns and tables read, parsed from compiled SQL
    repo_lookup.py column-lineage <model_name> <column>

Reads target/manifest.json (`dbt parse --target dev`) and, for columns / column-lineage, the
model's compiled SQL (`dbt compile --target dev -s <model>`). Prints JSON.
"""

import json
import sys
from pathlib import Path

import sqlglot
from sqlglot import exp
from sqlglot.lineage import lineage

MANIFEST = Path("target/manifest.json")


def load_manifest():
    if not MANIFEST.exists():
        sys.exit("No target/manifest.json. Run `uv run --env-file .env dbt parse --target dev` first.")
    return json.loads(MANIFEST.read_text())


def all_nodes(manifest):
    return {**manifest["nodes"], **manifest["sources"]}


def model_id(manifest, name):
    for unique_id, node in manifest["nodes"].items():
        if node["resource_type"] in ("model", "seed", "snapshot") and node["name"] == name:
            return unique_id
    sys.exit(f"No model, seed or snapshot named {name} in the manifest.")


def relation(node):
    return ".".join(part for part in (node.get("database"), node.get("schema"), node.get("alias") or node.get("identifier") or node.get("name")) if part)


def summary(node):
    return {
        "unique_id": node["unique_id"],
        "type": node["resource_type"],
        "path": node.get("original_file_path"),
        "relation": relation(node),
    }


def compiled_sql(manifest, name):
    node = manifest["nodes"][model_id(manifest, name)]
    path = Path("target/compiled") / node["package_name"] / node["original_file_path"]
    if path.exists():
        return path.read_text()
    if node.get("compiled_code"):
        return node["compiled_code"]
    sys.exit(f"No compiled SQL for {name}. Run `uv run --env-file .env dbt compile --target dev -s {name}` first.")


def cmd_find(manifest, text):
    text = text.lower()
    found = [
        summary(node)
        for node in all_nodes(manifest).values()
        if node["resource_type"] in ("model", "seed", "snapshot", "source")
        and (text in node["name"].lower() or text in (node.get("original_file_path") or "").lower())
    ]
    return sorted(found, key=lambda item: item["unique_id"])


def cmd_model(manifest, name):
    unique_id = model_id(manifest, name)
    node = manifest["nodes"][unique_id]
    tests = [
        {
            "test": child.split(".")[2],
            "column": manifest["nodes"][child].get("column_name"),
        }
        for child in manifest["child_map"].get(unique_id, [])
        if child.startswith("test.")
    ]
    return {
        **summary(node),
        "materialized": node["config"].get("materialized"),
        "tags": node.get("tags"),
        "description": node.get("description"),
        "columns": {column: meta.get("description") for column, meta in node.get("columns", {}).items()},
        "parents": manifest["parent_map"].get(unique_id, []),
        "tests": tests,
    }


def walk(graph, start):
    seen, stack = [], list(graph.get(start, []))
    while stack:
        current = stack.pop()
        if current in seen or current.startswith("test."):
            continue
        seen.append(current)
        stack.extend(graph.get(current, []))
    return sorted(seen)


def cmd_lineage(manifest, name):
    unique_id = model_id(manifest, name)
    return {
        "model": unique_id,
        "upstream": walk(manifest["parent_map"], unique_id),
        "downstream": walk(manifest["child_map"], unique_id),
    }


def cmd_sources(manifest, source_name=None):
    return [
        {**summary(node), "source": node["source_name"], "loaded_at_field": node.get("loaded_at_field")}
        for node in manifest["sources"].values()
        if source_name is None or node["source_name"] == source_name
    ]


def output_columns(select, ctes):
    """Follow `select * from <cte>` chains (the project's final-select pattern) to real names."""
    columns = select.named_selects
    source = select.args.get("from_")
    if columns == ["*"] and source is not None and isinstance(source.this, exp.Table) and source.this.name in ctes:
        return output_columns(ctes[source.this.name], ctes)
    return columns


def cmd_columns(manifest, name):
    parsed = sqlglot.parse_one(compiled_sql(manifest, name), read="snowflake")
    ctes = {cte.alias: cte.this for cte in parsed.find_all(exp.CTE)}
    tables = sorted(
        {
            ".".join(part for part in (table.catalog, table.db, table.name) if part)
            for table in parsed.find_all(exp.Table)
            if table.db or table.name not in ctes
        }
    )
    return {"model": name, "output_columns": output_columns(parsed, ctes), "tables_read": tables}


def cmd_column_lineage(manifest, name, column):
    node = lineage(column, compiled_sql(manifest, name), schema=None, dialect="snowflake")
    steps = [{"name": step.name, "source": step.source.sql(dialect="snowflake")[:200]} for step in node.walk()]
    return {"model": name, "column": column, "lineage": steps}


COMMANDS = {
    "find": (cmd_find, 1),
    "model": (cmd_model, 1),
    "lineage": (cmd_lineage, 1),
    "sources": (cmd_sources, 0),
    "columns": (cmd_columns, 1),
    "column-lineage": (cmd_column_lineage, 2),
}


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        sys.exit(__doc__)
    func, required = COMMANDS[sys.argv[1]]
    arguments = sys.argv[2:]
    if len(arguments) < required:
        sys.exit(__doc__)
    print(json.dumps(func(load_manifest(), *arguments), indent=2, default=str))


if __name__ == "__main__":
    main()
