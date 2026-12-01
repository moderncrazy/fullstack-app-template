"""Require explicit typed business input shapes, including nested JSON objects."""
from .documents import Issue, dereference


def typed(schema):
    if not isinstance(schema, dict):
        return False
    return any(name in schema for name in ("type", "anyOf", "oneOf", "allOf"))


def object_shape(schema):
    kind = schema.get("type")
    if kind == "object":
        return True
    return isinstance(kind, list) and "object" in kind


def array_shape(schema):
    kind = schema.get("type")
    if kind == "array":
        return True
    return isinstance(kind, list) and "array" in kind


def field_issues(document, name, raw, location, seen):
    schema = dereference(document, raw)
    description = raw.get("description")
    if not description and isinstance(schema, dict):
        description = schema.get("description")
    if not isinstance(description, str) or not description.strip():
        yield Issue("API006", location, "request field must describe its meaning: " + name)
    yield from input_shape_issues(document, schema, location, seen)


def nested_issues(document, schema, location, seen):
    if object_shape(schema):
        if schema.get("additionalProperties") is not False:
            yield Issue("API008", location, "request objects must reject unknown fields")
        if not isinstance(schema.get("properties"), dict):
            yield Issue("API008", location, "request object must declare named fields")
        for name, raw in schema.get("properties", {}).items():
            yield from field_issues(document, name, raw, location + "/" + name, seen)
    if array_shape(schema):
        yield from input_shape_issues(document, schema.get("items", {}), location + "/items", seen)


def input_shape_issues(document, raw, location, seen):
    schema = dereference(document, raw)
    if not typed(schema):
        yield Issue("API008", location, "request field must declare a concrete type")
        return
    identity = id(schema)
    if identity in seen:
        return
    seen.add(identity)
    yield from nested_issues(document, schema, location, seen)
    for key in ("anyOf", "oneOf", "allOf"):
        for branch in schema.get(key, []):
            yield from input_shape_issues(document, branch, location + "/" + key, seen)


def query_shape_issues(document, parameter, location):
    description = parameter.get("description")
    schema = dereference(document, parameter.get("schema", {}))
    if not description and isinstance(schema, dict):
        description = schema.get("description")
    if not isinstance(description, str) or not description.strip():
        yield Issue("API006", location, "query parameter requires a description")
    yield from input_shape_issues(document, schema, location, set())
