"""Static error registry and OpenAPI declarations; code definitions are authoritative."""
import ast
import re
from dataclasses import dataclass

from .documents import Issue, dereference
from .operations import operations
from .schemas import ERROR_STATUS

ERROR_TYPE = re.compile(r"^[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)*$")
FIELDS = ("code", "type", "http_status", "message")


@dataclass(frozen=True)
class RegisteredError:
    code: int
    type: str
    status: int
    module: str
    path: str
    line: int


def read_definition(node, module, path):
    values = {}
    for field, value in zip(FIELDS, node.args):
        values[field] = ast.literal_eval(value)
    for keyword in node.keywords:
        if keyword.arg not in FIELDS or keyword.arg in values:
            raise ValueError("invalid ErrorDefinition keyword")
        values[keyword.arg] = ast.literal_eval(keyword.value)
    if set(values) != set(FIELDS) or len(node.args) > len(FIELDS):
        raise ValueError("ErrorDefinition requires four explicit fields")
    if not isinstance(values["message"], str) or not values["message"].strip():
        raise ValueError("ErrorDefinition requires a public message")
    if type(values["code"]) is not int or type(values["http_status"]) is not int:
        raise ValueError("error code and HTTP status must be integers")
    if not isinstance(values["type"], str):
        raise ValueError("error type must be a string")
    return RegisteredError(values["code"], values["type"], values["http_status"], module, path, node.lineno)


def error_calls(text):
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, ast.Call):
            name = node.func
            if isinstance(name, ast.Name) and name.id == "ErrorDefinition":
                yield node


def registry_files(root):
    public = root / "backend/app/infrastructure/errors/definitions.py"
    if public.is_file():
        yield public, "system"
    for path in sorted((root / "backend/app/features").glob("*/domain/errors.py")):
        yield path, path.parents[1].name


def read_registry(root):
    entries = []
    issues = []
    for path, module in registry_files(root):
        name = path.relative_to(root).as_posix()
        for node in error_calls(path.read_text(encoding="utf-8")):
            try:
                entries.append(read_definition(node, module, name))
            except (ValueError, TypeError, SyntaxError) as exc:
                issues.append(Issue("API012", name + ":" + str(node.lineno), str(exc)))
    return entries, issues


def mapping_issues(mapping):
    if mapping.get("system") != 100:
        yield Issue("API012", "module-map.yaml", "public error range must be 100")
    seen = set()
    for module, number in mapping.items():
        if type(number) is not int or not 100 <= number <= 999 or number in seen:
            yield Issue("API012", "module-map.yaml", "invalid or duplicate module prefix: " + str(module))
        seen.add(number)


def definition_issues(entries, mapping):
    yield from mapping_issues(mapping)
    seen_codes = set()
    seen_types = set()
    for entry in entries:
        location = entry.path + ":" + str(entry.line)
        code = entry.code
        prefix = mapping.get(entry.module)
        if not 100001 <= code <= 999999 or code % 1000 == 0 or code // 1000 != prefix:
            yield Issue("API012", location, "error code outside assigned module range")
        if code in seen_codes or entry.type in seen_types:
            yield Issue("API012", location, "duplicate error code or type")
        if not ERROR_TYPE.fullmatch(entry.type) or entry.status not in ERROR_STATUS:
            yield Issue("API012", location, "invalid error type or HTTP status")
        seen_codes.add(code)
        seen_types.add(entry.type)


def declared_errors(document, operation, location):
    for status, raw in operation.get("responses", {}).items():
        if not status.isdigit() or int(status) < 400:
            continue
        response = dereference(document, raw)
        values = response.get("x-error-codes", [])
        if not isinstance(values, list) or not values:
            yield int(status), None, location + "/responses/" + status
            continue
        for value in values:
            yield int(status), value, location + "/responses/" + status


def contract_error_issues(document, entries):
    by_code = {entry.code: entry for entry in entries}
    for path, method, operation, _ in operations(document):
        location = method.upper() + " " + path
        for status, value, position in declared_errors(document, operation, location):
            if not isinstance(value, dict):
                yield Issue("API013", position, "missing declared error codes")
                continue
            entry = by_code.get(value.get("code"))
            if entry is None or entry.type != value.get("type") or entry.status != status:
                yield Issue("API013", position, "error code/type/status does not match definition")


def public_error_issues(document, entries):
    from .frontend_errors import public_errors
    try:
        declared = public_errors(document)
    except ValueError as exc:
        yield Issue("API013", "/x-public-errors", str(exc))
        return
    expected = {(entry.code, entry.type, entry.status) for entry in entries if entry.module == "system"}
    actual = {(entry["code"], entry["type"], entry["http_status"]) for entry in declared}
    if expected != actual:
        yield Issue("API013", "/x-public-errors", "public error identities differ from registered definitions")
