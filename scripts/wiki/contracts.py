"""Validate explicitly tagged references using existing design contracts."""
import yaml

from scripts.checks.contracts import schema_tables
from .documents import Issue


def api_identifiers(root):
    path = root / "docs/design/api/openapi.yaml"
    if not path.is_file():
        return set()
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    identifiers = set()
    for methods in data.get("paths", {}).values():
        for operation in methods.values():
            if isinstance(operation, dict) and isinstance(operation.get("operationId"), str):
                identifiers.add(operation["operationId"])
    return identifiers


def database_identifiers(root):
    path = root / "docs/design/database/schema.sql"
    if not path.is_file():
        return set(), set()
    tables = schema_tables(path)
    fields = set()
    for table, columns in tables.items():
        for column in columns:
            fields.add(table + "." + column)
    return set(tables), fields


def contract_issues(root, references):
    if not any(ref.kind == "contract" for ref in references):
        return
    api = api_identifiers(root)
    tables, fields = database_identifiers(root)
    allowed = {"operationId": api, "table": tables, "field": fields}
    for ref in references:
        if ref.kind != "contract":
            continue
        kind, value = ref.target.split(":", 1)
        if value not in allowed[kind]:
            rule = "WIKI013"
            if kind != "operationId":
                rule = "WIKI014"
            yield Issue(rule, ref.path, ref.line, "unknown " + ref.target)
