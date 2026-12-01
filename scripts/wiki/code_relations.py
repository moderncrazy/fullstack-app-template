"""Existing AST/TypeScript indexes feed explicit code and impact relationships."""
import ast
import re
import subprocess
import json

from scripts.checks.python_imports import load_modules, imports
from scripts.checks.python_chain_index import python_records
from scripts.checks.chain_language import sections, fields
from .documents import Issue, ID
from .references import Reference

TEST_ID = re.compile(ID.pattern + r"(?:#AC-\d+)?")
METHOD = re.compile(r"^(GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS) (/\S*)$")


def frontend_data(root):
    if not (root / "scripts/checks/ts_chain_index.mjs").is_file():
        return {"records": [], "routes": []}
    command = ["node", "scripts/checks/ts_chain_index.mjs"]
    result = subprocess.run(command, cwd=root, text=True, capture_output=True, check=True)
    return json.loads(result.stdout)


def records(root):
    return python_records(root) + frontend_data(root)["records"]


def knowledge_refs(record):
    try:
        markers = sections(record["text"])
        if "@logic" not in markers:
            return []
        values = fields(markers["@logic"][1], {"requirement", "requires", "ensures", "rule", "error"})
    except ValueError:
        return []
    return [value.strip() for value in values.get("requirement", "").split(",") if value.strip()]


def requirement_issues(index, entries):
    active = index.active_ids()
    for record in entries:
        for name in knowledge_refs(record):
            if name not in active or not name.startswith(("FEAT-", "RULE-")):
                yield Issue("WIKI015", record["path"], record["line"], "unknown active requirement " + name)


def python_edges(root):
    modules = load_modules(root)
    for module in modules.values():
        path = module.path.relative_to(root).as_posix()
        for item in imports(module, modules):
            if item.target in modules:
                target = modules[item.target].path.relative_to(root).as_posix()
                yield Reference(path, target, "python_import", path, item.line)
        for node in ast.walk(module.tree):
            if isinstance(node, ast.Assign):
                for edge in dao_edges(node, path):
                    yield edge
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                yield from api_edges(node, path)


def dao_edges(node, path):
    if not isinstance(node.value, ast.Constant) or not isinstance(node.value.value, str):
        return
    for target in node.targets:
        if isinstance(target, ast.Name) and target.id == "__tablename__":
            yield Reference(path, "table:" + node.value.value.removeprefix("public."), "dao_table", path, node.lineno)


def api_edges(node, path):
    for decorator in node.decorator_list:
        if not isinstance(decorator, ast.Call):
            continue
        for keyword in decorator.keywords:
            if keyword.arg == "operation_id" and isinstance(keyword.value, ast.Constant):
                if isinstance(keyword.value.value, str):
                    yield Reference(path, "operationId:" + keyword.value.value, "api_operation", path, node.lineno)


def code_edges(entries, route_operations):
    for record in entries:
        name, path, line = record["name"], record["path"], record["line"]
        yield Reference(path, name, "defines_method", path, line)
        for knowledge in knowledge_refs(record):
            yield Reference(name, knowledge, "requirement", path, line)
        for raw in record["text"].splitlines():
            value = raw.strip()
            if value.startswith("step "):
                yield Reference(name, value[5:], "chain_step", path, line)
            if value.startswith("boundary "):
                match = METHOD.fullmatch(value[9:])
                if match and match.groups() in route_operations:
                    yield Reference(name, "operationId:" + route_operations[match.groups()], "http_boundary", path, line)


def test_edges(root):
    for directory in ("backend/tests", "frontend/tests", "tests/e2e"):
        for path in sorted((root / directory).rglob("*")):
            if not path.is_file() or path.suffix not in {".py", ".ts", ".tsx", ".mjs"}:
                continue
            relative = path.relative_to(root).as_posix()
            for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                for match in TEST_ID.finditer(line):
                    value = match.group()
                    yield Reference(relative, value.split("#")[0], "test_reference", relative, number)


def frontend_edges(root):
    if not (root / "scripts/checks/ts_dependencies.mjs").is_file():
        return
    command = ["node", "scripts/checks/ts_dependencies.mjs", "--edges"]
    data = json.loads(subprocess.run(command, cwd=root, text=True, capture_output=True, check=True).stdout)
    for edge in data:
        yield Reference(edge["path"], edge["target"], "typescript_import", edge["path"], edge["line"])
