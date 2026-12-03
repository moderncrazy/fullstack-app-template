"""Deterministic fixed-path, operation and parameter policy."""
import re

from .documents import Issue, dereference

METHODS = {"get", "post", "put", "delete"}
HTTP = METHODS | {"patch", "head", "options", "trace"}
TECHNICAL = {"/health": "health", "/ready": "ready", "/version": "version"}
SEGMENT = r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*"
PATH = re.compile(r"^/api/v([1-9]\d*)/(" + SEGMENT + r")/(" + SEGMENT + r")(?:/(" + SEGMENT + r"))?$")
FIELD = re.compile(r"^[a-z][a-z0-9]*(?:_[a-z0-9]+)*$")
TECHNICAL_SEGMENTS = {"controller", "service", "repository"}


def operations(document):
    for path, raw in document.get("paths", {}).items():
        item = dereference(document, raw)
        if not isinstance(item, dict):
            continue
        for method, operation in item.items():
            if method.lower() in HTTP and isinstance(operation, dict):
                yield path, method, operation, item


def expected_id(path):
    if path in TECHNICAL:
        return TECHNICAL[path]
    match = PATH.fullmatch(path)
    if not match:
        return ""
    version = match.group(1)
    parts = [value.replace("-", "_") for value in match.groups()[1:] if value]
    result = "_".join(parts)
    if version != "1":
        result += "_v" + version
    return result


def path_issues(path, method, location):
    if path in TECHNICAL:
        if method != "get":
            yield Issue("API004", location, "technical health and version paths must use GET")
        return
    if not PATH.fullmatch(path):
        yield Issue("API003", location, "expected fixed /api/vN/module[/resource]/action path")
        return
    if TECHNICAL_SEGMENTS & set(path.split("/")[3:]):
        yield Issue("API003", location, "path exposes a technical implementation layer")


def identity_issues(path, operation, location, seen):
    identifier = operation.get("operationId")
    if not isinstance(identifier, str) or not FIELD.fullmatch(identifier):
        yield Issue("API005", location, "missing or invalid operationId")
        return
    if identifier in seen:
        yield Issue("API005", location, "duplicate operationId " + identifier)
    seen.add(identifier)
    expected = expected_id(path)
    if expected and expected != identifier:
        yield Issue("API005", location, "operationId must be " + expected)


def description_issues(path, operation, location):
    for name in ("summary", "description"):
        value = operation.get(name)
        if not isinstance(value, str) or not value.strip():
            yield Issue("API006", location, "missing " + name)
    match = PATH.fullmatch(path)
    if match and match.group(2) not in operation.get("tags", []):
        yield Issue("API006", location, "tags must include the business module")


def parameter_issues(document, method, parameters, location):
    for raw in parameters:
        value = dereference(document, raw)
        if not isinstance(value, dict):
            continue
        name = value.get("name", "")
        where = value.get("in")
        if where not in {"query", "header"}:
            yield Issue("API004", location, "unsupported parameter location " + str(where))
        if where == "query":
            if method not in {"get", "delete"}:
                yield Issue("API004", location, "business query parameters belong to GET/DELETE")
            if not FIELD.fullmatch(name):
                yield Issue("API008", location, "invalid query field " + name)


def request_issues(document, method, operation, location):
    if method not in METHODS:
        yield Issue("API004", location, "unsupported HTTP method " + method)
    if "requestBody" not in operation:
        return
    if method in {"get", "delete"}:
        yield Issue("API004", location, "GET/DELETE must not declare request body")
        return
    body = dereference(document, operation["requestBody"])
    if not isinstance(body, dict):
        return
    for media in body.get("content", {}):
        if media == "application/json":
            continue
        if media == "multipart/form-data" and method == "post":
            continue
        yield Issue("API018", location, "unsupported request media type " + media)


def operation_issues(document):
    seen = set()
    for path, method, operation, item in operations(document):
        location = method.upper() + " " + path
        yield from path_issues(path, method, location)
        yield from identity_issues(path, operation, location, seen)
        yield from description_issues(path, operation, location)
        parameters = item.get("parameters", []) + operation.get("parameters", [])
        yield from parameter_issues(document, method, parameters, location)
        yield from request_issues(document, method, operation, location)
