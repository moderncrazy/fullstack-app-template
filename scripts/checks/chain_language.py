"""Structural validation shared by Python @chain and TypeScript @flow."""
import re

STEP = re.compile(r"^[A-Za-z_][A-Za-z0-9_-]*(?:\.[A-Za-z_][A-Za-z0-9_-]*)+$")
HTTP = re.compile(r"^(GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS) (/\S*)$")
REQUIREMENT = re.compile(r"^(?:FEAT|RULE)-[A-Z0-9-]+$")
MARKERS = {"@chain", "@flow", "@logic", "@concurrency"}


def sections(text):
    result = {}
    current = None
    for line in text.splitlines():
        if line.strip().startswith("@"):
            head, _, remainder = line.strip().partition(" ")
            current = None
            if head in MARKERS:
                if head in result:
                    raise ValueError("duplicate marker " + head)
                current = head
                result[head] = (remainder.strip(), [])
        elif current is not None and line.strip():
            result[current][1].append(line)
    return result


def line_item(line):
    indent = len(line) - len(line.lstrip(" "))
    if indent < 2 or indent % 2 or "\t" in line[:indent + 1]:
        raise ValueError("use two-space levels")
    kind, _, value = line.strip().partition(" ")
    if kind not in {"step", "branch", "boundary", "result"} or not value.strip():
        raise ValueError("expected nonempty step/branch/boundary/result")
    return indent // 2, kind, value.strip()


def validate_reference(kind, value, symbols, routes):
    if kind == "step":
        if not STEP.fullmatch(value) or symbols.get(value, 0) != 1:
            return "CHAIN003: step must resolve uniquely: " + value
    if kind == "boundary":
        match = HTTP.fullmatch(value)
        if not match and re.match(r"^(GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS)\b", value, re.I):
            return "CHAIN004: HTTP boundary must use METHOD /path: " + value
        if match and tuple(match.groups()) not in routes:
            return "CHAIN004: unknown HTTP boundary: " + value
    return ""


def close_branches(stack, depth, errors):
    while len(stack) >= depth:
        previous = stack.pop()
        if previous[0] == "branch" and not previous[1]:
            errors.append("CHAIN002: branch has no observable result")


def validate_tree(lines, symbols, routes):
    errors = []
    stack = []
    result_count = 0
    for line in lines:
        try:
            depth, kind, value = line_item(line)
        except ValueError as exc:
            errors.append("CHAIN002: " + str(exc))
            continue
        if depth > len(stack) + 1:
            errors.append("CHAIN002: indentation skipped a level")
            continue
        close_branches(stack, depth, errors)
        if stack and stack[-1][0] in {"boundary", "result"}:
            errors.append("CHAIN002: boundary/result cannot contain children")
        if kind == "result":
            result_count += 1
            for item in stack:
                item[1] = True
        stack.append([kind, kind == "result"])
        message = validate_reference(kind, value, symbols, routes)
        if message:
            errors.append(message)
    close_branches(stack, 1, errors)
    if not result_count:
        errors.append("CHAIN002: missing observable result")
    return errors


def fields(lines, allowed):
    result = {}
    for line in lines:
        if not line.startswith("  ") or line.startswith("   "):
            raise ValueError("marker fields use exactly two spaces")
        key, _, value = line.strip().partition(" ")
        if key not in allowed or not value.strip() or key in result:
            raise ValueError("invalid or duplicate marker field " + key)
        result[key] = value.strip()
    return result


def validate_logic(marker, requirements):
    summary, lines = marker
    if not summary:
        raise ValueError("@logic requires business semantics")
    values = fields(lines, {"requirement", "requires", "ensures", "rule", "error"})
    if "requirement" not in values:
        return
    for reference in values["requirement"].split(","):
        name = reference.strip()
        if not REQUIREMENT.fullmatch(name) or name not in requirements:
            raise ValueError("unknown active requirement " + name)


def validate_concurrency(marker):
    _, lines = marker
    values = fields(lines, {"strategy", "scope", "on_conflict"})
    if set(values) != {"strategy", "scope", "on_conflict"}:
        raise ValueError("@concurrency requires strategy, scope and on_conflict")


def validate_markers(text, required, symbols, routes, requirements):
    try:
        markers = sections(text)
    except ValueError as exc:
        return ["CHAIN002: " + str(exc)]
    errors = []
    if required and required not in markers:
        errors.append("CHAIN001: missing required " + required)
    for tag in ("@chain", "@flow"):
        if tag in markers:
            summary, lines = markers[tag]
            if summary:
                errors.append("CHAIN002: " + tag + " must be a standalone marker")
            errors.extend(validate_tree(lines, symbols, routes))
    try:
        if "@logic" in markers:
            validate_logic(markers["@logic"], requirements)
        if "@concurrency" in markers:
            validate_concurrency(markers["@concurrency"])
    except ValueError as exc:
        errors.append("CHAIN005: " + str(exc))
    return errors
