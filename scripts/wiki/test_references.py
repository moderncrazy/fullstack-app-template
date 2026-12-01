"""Explicit test AC references shared by the Wiki gate and read-only queries."""
import ast
import json
import re
import subprocess
from pathlib import Path

from scripts.checks.python_rules import imported_aliases
from scripts.checks.python_tests import test_functions
from .documents import ID, AC, Issue
from .references import Reference
from .structure import acceptance_ids

ROOT = Path(__file__).resolve().parents[2]
MARKER = re.compile(r"^\s*@ac\b(.*)$")
TS_FILE = re.compile(r"\.(test|spec)\.[cm]?[jt]sx?$")


def python_markers(root):
    for path in sorted((root / "backend/tests").rglob("*.py")):
        if not (path.name.startswith("test_") or path.name.endswith("_test.py")):
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        relative = path.relative_to(root).as_posix()
        for function, _ in test_functions(tree, imported_aliases(tree)):
            yield from docstring_markers(function, relative)


def docstring_markers(function, path):
    text = ast.get_docstring(function, clean=False)
    if text is None:
        return
    first = function.body[0].lineno
    for offset, line in enumerate(text.splitlines()):
        match = MARKER.fullmatch(line)
        if match:
            yield {"path": path, "line": first + offset, "value": match.group(1).strip()}


def typescript_markers(root):
    if not any(path.is_file() and TS_FILE.search(path.name)
               for path in (root / "frontend/tests").rglob("*")):
        return []
    command = ["node", str(ROOT / "scripts/checks/ts_test_references.mjs"), str(root)]
    result = subprocess.run(command, cwd=ROOT, text=True, capture_output=True, check=True)
    return json.loads(result.stdout)


def test_markers(root):
    yield from python_markers(root)
    yield from typescript_markers(root)


def split_reference(value):
    name, separator, criterion = value.partition("#")
    if separator and ID.fullmatch(name) and AC.fullmatch(criterion):
        return name, criterion
    return None


def reference_issues(index):
    for item in test_markers(index.root):
        value = item["value"]
        parts = split_reference(value)
        if parts is None:
            yield Issue("TEST004", item["path"], item["line"], "expected @ac KNOWLEDGE-ID#AC-NNN: " + value)
            continue
        name, criterion = parts
        document = index.by_id.get(name)
        if document is None or document.status != "active" or criterion not in acceptance_ids(document):
            yield Issue("TEST005", item["path"], item["line"], "unknown or inactive AC " + value)


def test_references(root, exact=False):
    seen = set()
    for item in test_markers(root):
        parts = split_reference(item["value"])
        if parts is None:
            continue
        target = parts[0]
        if exact:
            target = item["value"]
        edge = Reference(item["path"], target, "test_reference", item["path"], item["line"])
        if edge not in seen:
            seen.add(edge)
            yield edge


def acceptance_backlinks(index, identifier, status):
    parts = split_reference(identifier)
    if parts is None:
        raise ValueError("invalid acceptance reference: " + identifier)
    name, criterion = parts
    document = index.by_id.get(name)
    if document is None or (status != "all" and document.status != status):
        raise ValueError("knowledge not found in requested status: " + name)
    if criterion not in acceptance_ids(document):
        raise ValueError("unknown AC: " + identifier)
    from dataclasses import asdict
    return [asdict(edge) for edge in test_references(index.root, exact=True) if edge.target == identifier]
