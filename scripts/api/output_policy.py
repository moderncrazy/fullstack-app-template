"""Check explicit success data types and recognized framework model names."""
import re

from .documents import Issue, dereference

PASCAL = re.compile(r"^[A-Z][A-Za-z0-9]*$")
GENERICS = re.compile(r"^(?:Cursor)?PaginatedData_[A-Z][A-Za-z0-9]*_$")
GENERIC_TITLE = re.compile(r"^(?:Cursor)?PaginatedData\[[A-Z][A-Za-z0-9]*\]$")


def component_name_valid(name, schema, multipart):
    if PASCAL.fullmatch(name) or name in multipart:
        return True
    if not isinstance(schema, dict) or not GENERICS.fullmatch(name):
        return False
    title = schema.get("title", "")
    if not isinstance(title, str) or not GENERIC_TITLE.fullmatch(title):
        return False
    expected = title.replace("[", "_").replace("]", "_")
    return name == expected and {"items", "pagination"} <= set(schema.get("properties", {}))


def enum_branches(schema):
    if schema.get("type") == "string" and isinstance(schema.get("enum"), list):
        values = schema["enum"]
        if values and all(isinstance(value, str) for value in values):
            return set(values)
        return set()
    branches = schema.get("anyOf", [])
    if not branches:
        return set()
    values = set()
    for branch in branches:
        if branch.get("type") == "null":
            continue
        allowed = enum_branches(branch)
        if not allowed:
            return set()
        values.update(allowed)
    return values


def concrete_type(schema):
    return any(name in schema for name in ("type", "anyOf", "oneOf", "allOf"))


def output_shape_issues(document, raw, location, seen):
    schema = dereference(document, raw)
    if not isinstance(schema, dict) or not concrete_type(schema):
        yield Issue("API010", location, "success data requires an explicit type")
        return
    identity = id(schema)
    if identity in seen:
        return
    seen.add(identity)
    yield from object_and_array_issues(document, schema, location, seen)
    for key in ("anyOf", "oneOf", "allOf"):
        for index, branch in enumerate(schema.get(key, [])):
            yield from output_shape_issues(document, branch, location + "/" + key + "/" + str(index), seen)


def object_and_array_issues(document, schema, location, seen):
    if schema.get("type") == "object":
        if not isinstance(schema.get("properties"), dict):
            yield Issue("API010", location, "success data objects require named fields")
        for name, field in schema.get("properties", {}).items():
            yield from output_shape_issues(document, field, location + "/" + name, seen)
    if schema.get("type") == "array":
        yield from output_shape_issues(document, schema.get("items", {}), location + "/items", seen)
