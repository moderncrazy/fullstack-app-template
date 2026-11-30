import ast
import os
import sys
from collections import Counter
from pathlib import Path

import yaml
from pglast import ast as sql
from pglast import parse_sql

ROOT = Path(__file__).resolve().parents[2]


def api_contract() -> None:
    os.environ["TELEMETRY_ENABLED"] = "false"
    sys.path.insert(0, str(ROOT / "backend"))
    from fastapi.testclient import TestClient
    from app.main import create_app

    contract = ROOT / "docs/design/api/openapi.yaml"
    with TestClient(create_app()) as client:
        runtime = client.get("/openapi.json")
    runtime.raise_for_status()
    expected = yaml.safe_load(contract.read_text())
    actual = runtime.json()
    if expected != actual:
        changed = [key for key in expected.keys() | actual.keys() if expected.get(key) != actual.get(key)]
        raise ValueError(f"API001: {contract}: differs from GET /openapi.json in {', '.join(sorted(changed))}")


def table_name(schema: str | None, name: str) -> str:
    if not schema or schema == "public":
        return name
    return f"{schema}.{name}"


def schema_tables(path: Path) -> dict[str, Counter]:
    tables: dict[str, Counter] = {}
    for parsed in parse_sql(path.read_text()):
        statement = parsed.stmt
        if not isinstance(statement, sql.CreateStmt):
            continue
        name = table_name(statement.relation.schemaname, statement.relation.relname)
        if name in tables:
            raise ValueError(f"DB001: {path}: duplicate table {name}")
        tables[name] = Counter(
            definition.colname for definition in statement.tableElts or () if isinstance(definition, sql.ColumnDef)
        )
    return tables


def dao_tables(directory: Path) -> dict[str, Counter]:
    tables: dict[str, Counter] = {}
    for path in directory.glob("*/repositories/**/*.py"):
        for cls in ast.walk(ast.parse(path.read_text())):
            if not isinstance(cls, ast.ClassDef):
                continue
            fields: Counter = Counter()
            names = []
            for node in cls.body:
                if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
                    if node.target.id == "__tablename__":
                        names.append(node.value)
                    else:
                        fields[node.target.id] += 1
                if isinstance(node, ast.Assign):
                    if any(isinstance(target, ast.Name) and target.id == "__tablename__" for target in node.targets):
                        names.append(node.value)
            if not names:
                continue
            if len(names) != 1 or not isinstance(names[0], ast.Constant) or not isinstance(names[0].value, str):
                raise ValueError(f"DB002: {path}:{cls.lineno}: expected one literal __tablename__")
            name = names[0].value.removeprefix("public.")
            if name in tables:
                raise ValueError(f"DB002: {path}:{cls.lineno}: duplicate DAO {name}")
            tables[name] = fields
    return tables


def database_contract() -> None:
    schema = ROOT / "docs/design/database/schema.sql"
    tables = schema_tables(schema)
    mappings = dao_tables(ROOT / "backend/app/features")
    for name in sorted(tables.keys() | mappings.keys()):
        columns = tables.get(name)
        fields = mappings.get(name)
        if columns is None or fields is None or columns != fields or any(count != 1 for count in columns.values()):
            raise ValueError(f"DB003: {schema}: {name}: DDL {columns}; DAO {fields}")


if __name__ == "__main__":
    try:
        if sys.argv[1] == "api":
            api_contract()
        else:
            database_contract()
    except ValueError as exc:
        sys.exit(str(exc))
