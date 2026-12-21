import argparse
import json
import subprocess
from pathlib import Path

OUTPUT = Path(__file__).parent / "v1"
QUERY = """
SELECT row_to_json(c) FROM (
    SELECT table_schema || '.' || table_name AS relation, column_name AS name,
           data_type AS type, is_nullable = 'YES' AS nullable,
           numeric_precision AS precision, numeric_scale AS scale,
           datetime_precision, character_maximum_length AS length,
           column_default AS "default", is_identity = 'YES' AS identity
    FROM information_schema.columns
    WHERE table_schema IN ('ingestion', 'catalog', 'collections', 'insights', 'reviews')
      AND table_name <> 'flyway_schema_history'
    ORDER BY table_schema, table_name, ordinal_position
) c
"""


def sql(database, query):
    return subprocess.check_output([
        "docker", "compose", "exec", "-T", "postgres", "psql", "-XAt",
        "-v", "ON_ERROR_STOP=1", "-U", "postgres", "-d", database, "-c", query
    ], text=True)


def inspect(database):
    tables = {}
    for line in sql(database, QUERY).splitlines():
        column = json.loads(line)
        tables.setdefault(column.pop("relation"), []).append(column)
    if {name.split('.')[0] for name in tables} != {'catalog', 'ingestion', 'collections', 'insights', 'reviews'}:
        raise SystemExit("Missing schema objects. Run make migrate.")
    return {"version": 1, "tables": tables}


def spark(contract):
    types = {"bigint": "LongType()", "integer": "IntegerType()", "text": "StringType()",
             "character varying": "StringType()", "boolean": "BooleanType()",
             "timestamp with time zone": "TimestampType()", "date": "DateType()"}
    lines = ["from pyspark.sql import types as T", "", "schemas = {"]
    for table, columns in contract["tables"].items():
        lines.append(f"    {table!r}: T.StructType([")
        for c in columns:
            kind = types.get(c["type"])
            if c["type"] == "numeric" and c["precision"] and 0 <= c["scale"] <= c["precision"] <= 38:
                kind = f"DecimalType({c['precision']}, {c['scale']})"
            if not kind:
                raise ValueError(f"Unsupported Spark column: {table}.{c['name']} {c['type']}")
            lines.append(f"        T.StructField({c['name']!r}, T.{kind}, {c['nullable']}),")
        lines.append("    ]),")
    return "\n".join(lines + ["}", ""])


def incompatible(old, new):
    def index(contract):
        return {(t, c["name"]): c for t, cols in contract["tables"].items() for c in cols}

    before, after = index(old), index(new)
    for key, c in before.items():
        name = ".".join(key)
        if key not in after:
            yield f"removed: {name}"
            continue
        current = after[key]
        if any(c[k] != current[k] for k in ("type", "precision", "scale", "length", "datetime_precision")):
            yield f"type changed: {name}"
        if c["nullable"] and not current["nullable"]:
            yield f"nullability tightened: {name}"
    for key, c in after.items():
        if key not in before and key[0] in old["tables"] and not c["nullable"] and c["default"] is None and not c["identity"]:
            yield f"required without default: {'.'.join(key)}"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["generate", "validate", "compatibility"])
    parser.add_argument("--database", default="library")
    args = parser.parse_args()
    current = inspect(args.database)
    manifest = OUTPUT / "contract.json"
    structs = OUTPUT / "schemas.py"
    if manifest.exists() or args.action != "generate":
        baseline = json.loads(manifest.read_text())
        errors = list(incompatible(baseline, current))
        if args.action == "validate" and (current != baseline or structs.read_text() != spark(current)):
            errors.append("Schema drift detected")
        if errors:
            raise SystemExit("\n".join(errors))
    if args.action == "generate":
        source = spark(current)
        OUTPUT.mkdir(exist_ok=True)
        manifest.write_text(json.dumps(current, indent=2) + "\n")
        structs.write_text(source)


if __name__ == "__main__":
    main()
