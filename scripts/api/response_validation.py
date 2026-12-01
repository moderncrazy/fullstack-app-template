"""Validate an explicitly obtained HTTP response against the authority contract."""
import re
from datetime import time

from jsonschema import Draft202012Validator, FormatChecker

from .documents import Issue, dereference


def validation_issue(location, message):
    return Issue("API-RUNTIME", location, message)


def valid_local_time(value):
    if not isinstance(value, str):
        return True
    if not re.fullmatch(r"\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})?", value):
        return False
    try:
        time.fromisoformat(value)
    except ValueError:
        return False
    return True


def valid_bigint(value):
    if not isinstance(value, str):
        return True
    return bool(re.fullmatch(r"[1-9][0-9]{0,18}", value)) and int(value) <= 9223372036854775807


def format_checker():
    checker = FormatChecker()
    checker.checks("time")(valid_local_time)
    checker.checks("bigint-id")(valid_bigint)
    return checker


def json_schema_issues(document, schema, value, location):
    # Local references resolve against the same authoritative components.
    root_schema = dict(schema)
    root_schema["components"] = document.get("components", {})
    validator = Draft202012Validator(root_schema, format_checker=format_checker())
    for problem in validator.iter_errors(value):
        path = "/".join(str(part) for part in problem.absolute_path)
        # Do not echo response values, which may be sensitive.
        yield validation_issue(location, f"JSON schema violation at {path}: {problem.validator}")


def envelope_issues(value, status, declaration, location):
    if not isinstance(value, dict) or set(value) != {"code", "data", "error", "message"}:
        yield validation_issue(location, "invalid four-field envelope")
        return
    code = value["code"]
    if type(code) is not int or not isinstance(value["message"], str):
        yield validation_issue(location, "invalid code/message type")
        return
    if 200 <= status < 300:
        if code != 0 or value["error"] is not None:
            yield validation_issue(location, "success status conflicts with envelope")
        return
    if not 400 <= status < 600 or code == 0 or value["data"] is not None:
        yield validation_issue(location, "error status conflicts with envelope")
        return
    detail = value["error"]
    if not isinstance(detail, dict):
        yield validation_issue(location, "invalid error detail")
        return
    identities = declaration.get("x-error-codes", [])
    if {"code": code, "type": detail.get("type")} not in identities:
        yield validation_issue(location, "error identity is not declared for this HTTP status")


def header_issues(declaration, response, media, location):
    if not response.headers.get("x-request-id"):
        yield validation_issue(location, "missing X-Request-ID")
    for name, spec in declaration.get("headers", {}).items():
        if spec.get("required") and not response.headers.get(name):
            yield validation_issue(location, "missing required header " + name)
    if media == "text/event-stream" and "no-cache" not in response.headers.get("cache-control", "").lower():
        yield validation_issue(location, "SSE requires Cache-Control: no-cache")
    headers = {name.lower() for name in declaration.get("headers", {})}
    if "content-disposition" in headers and not response.headers.get("content-disposition"):
        yield validation_issue(location, "missing Content-Disposition")


def response_issues(document, path, method, response):
    location = method.upper() + " " + path + " HTTP " + str(response.status_code)
    item = dereference(document, document.get("paths", {}).get(path, {}))
    operation = item.get(method.lower())
    if operation is None:
        yield validation_issue(location, "operation is not declared")
        return
    raw = operation.get("responses", {}).get(str(response.status_code))
    if raw is None:
        yield validation_issue(location, "HTTP status is not declared")
        return
    declaration = dereference(document, raw)
    media = response.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    yield from header_issues(declaration, response, media, location)
    content = declaration.get("content", {})
    if media not in content:
        yield validation_issue(location, "response media type is not declared")
        return
    if media != "application/json":
        # Streaming consumers validate bytes/events in their own explicit test.
        return
    try:
        value = response.json()
    except ValueError:
        yield validation_issue(location, "response is not valid JSON")
        return
    yield from json_schema_issues(document, content[media].get("schema", {}), value, location)
    yield from envelope_issues(value, response.status_code, declaration, location)
