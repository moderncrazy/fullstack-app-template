"""Validated suite declarations; JSON syntax is a strict subset of YAML."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COMMANDS = {
    "architecture": "architecture-check", "architecture-checkers": "test-architecture-checkers",
    "quality": "ci-static", "application": "test-business", "credentials": "secret-check",
    "dependency-audit": "dependency-audit", "configuration": "test-engineering-config",
    "logging": "test-engineering-logging", "database": "test-engineering-database",
    "api": "test-engineering-api", "lifecycle": "test-engineering-lifecycle",
    "checkers": "test-engineering-checkers", "database-real": "test-integration",
    "container": "verify-integration",
}
ENVIRONMENTS = {"static", "unit", "security", "checker", "resources"}
ALWAYS = {"quality", "application", "credentials"}


def validate_entry(entry):
    name = entry["id"]
    if name not in COMMANDS or entry["command"] != ["make", COMMANDS[name]]:
        raise ValueError("Unregistered suite or command: " + name)
    if entry["environment"] not in ENVIRONMENTS:
        raise ValueError("Unknown suite environment: " + name)
    for key in ("paths", "test_paths", "depends_on"):
        values = entry[key]
        if not isinstance(values, list) or not all(isinstance(value, str) and value for value in values):
            raise ValueError("Invalid suite field: " + name + "/" + key)


def visit(name, entries, active, visited):
    if name in active:
        raise ValueError("Suite dependency cycle: " + name)
    if name in visited:
        return
    if name not in entries:
        raise ValueError("Unknown suite dependency: " + name)
    active.add(name)
    for dependency in entries[name]["depends_on"]:
        visit(dependency, entries, active, visited)
    active.remove(name)
    visited.add(name)


def validate(registry):
    if registry["version"] != 1 or set(registry["always"]) != ALWAYS:
        raise ValueError("Invalid suite registry version or mandatory suites")
    entries = {}
    for entry in registry["suites"]:
        validate_entry(entry)
        name = entry["id"]
        if name in entries:
            raise ValueError("Duplicate suite: " + name)
        entries[name] = entry
    if set(entries) != set(COMMANDS):
        raise ValueError("Incomplete suite registry")
    for name in entries:
        visit(name, entries, set(), set())
    for field in ("global_paths", "ordinary_paths", "runtime_paths"):
        paths = registry[field]
        if not isinstance(paths, list) or not all(isinstance(path, str) and path for path in paths):
            raise ValueError("Invalid path mapping: " + field)
    return entries


def load(root=ROOT):
    registry = json.loads((root / "scripts/ci/test-suites.yaml").read_text(encoding="utf-8"))
    return registry, validate(registry)
