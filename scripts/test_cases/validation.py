"""Validate individual JSONL records, links and file ordering."""
import json
import re

from jsonschema import Draft202012Validator
from scripts.wiki.documents import Issue
from scripts.wiki.structure import acceptance_ids
from .catalog import SAMPLES, lines, natural, owner_path, rows

TOKEN = re.compile(r"\{\{\$\.([a-z][A-Za-z0-9]*)\}\}")
RULES = {"required": 3, "type": 4, "additionalProperties": 5, "enum": 6,
         "pattern": 7, "minItems": 8, "uniqueItems": 9, "minProperties": 8}
SPECIAL = {"id": 10, "acceptanceCriteria": 16, "order": 22, "action": 23,
           "execution": 24, "expected": 25, "variables": 26}


def schema_errors(validator, case):
    for error in validator.iter_errors(case):
        field = ""
        if error.path:
            field = error.path[-1]
        if error.validator == "required":
            field = error.message.split("'")[1]
        if error.validator == "pattern" and error.path and error.path[0] != "steps":
            field = error.path[0]
        code = SPECIAL.get(field, RULES.get(error.validator, 4))
        if field == "steps" and error.validator in ("minItems", "required"):
            code = 21
        yield code, f"{error.json_path} {error.message}"


def semantics(case):
    values = list(case.get("preconditions", []))
    for order, step in enumerate(case["steps"], 1):
        if step["order"] != order or type(step["order"]) is not int:
            yield 22, f"expected step {order}"
        values.extend([step["execution"], step["expected"]])
    yield from variable_errors(case, values)
    owners = set(case["features"] + case.get("flows", []))
    for ac in case["acceptanceCriteria"]:
        if ac.partition("#")[0] not in owners:
            yield 20, "missing AC owner " + ac


def variable_errors(case, values):
    used = set()
    for value in values:
        rest = TOKEN.sub("", value)
        if "{{" in rest or "}}" in rest or "{$." in rest:
            yield 27, "malformed variable reference"
        used.update(TOKEN.findall(value))
    declared = set(case.get("variables", {}))
    for name in sorted(used - declared):
        yield 28, "undefined variable " + name
    for name in sorted(declared - used):
        yield 29, "unused variable " + name


def links(case, path, index):
    owner = index.by_path.get(owner_path(path))
    if not owner or owner.status != "active":
        yield 19, "missing active page " + owner_path(path)
    elif owner.identifier not in case["features"] + case.get("flows", []):
        yield 18, "missing owner " + owner.identifier
    yield from reference_errors(case, index)


def reference_errors(case, index):
    for field, code in (("features", 14), ("flows", 15)):
        for name in case.get(field, []):
            doc = index.by_id.get(name)
            if not doc or doc.status != "active" or doc.metadata["type"] + "s" != field:
                yield code, "invalid reference " + name
    for ac in case["acceptanceCriteria"]:
        name, _, criterion = ac.partition("#")
        doc = index.by_id.get(name)
        if not doc or doc.status != "active" or criterion not in acceptance_ids(doc):
            yield 17, "invalid AC " + ac


def positions(case, path, seen, last, retired):
    name = case["id"]
    if name in seen:
        yield 11, "duplicate " + name
    seen.add(name)
    if name in retired:
        yield 12, "retired " + name
    if path in last and natural(name) < last[path]:
        yield 13, "out of order " + name
    last[path] = natural(name)


def validate(index, retired, issues, example=False):
    base = index.root / SAMPLES
    schema = json.loads((base / "schema.json").read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)
    source = rows(index.root, issues)
    if example:
        source = lines(base / "example.jsonl", SAMPLES + "/example.jsonl", issues)
    seen, last = set(), {}
    for case, path, number in source:
        errors = list(schema_errors(validator, case))
        if not errors:
            errors.extend(semantics(case))
            errors.extend(positions(case, path, seen, last, retired))
            if not example:
                errors.extend(links(case, path, index))
            yield case, path, number
        for code, message in errors:
            issues.append(Issue(f"CASE{code:03}", path, number, message))
