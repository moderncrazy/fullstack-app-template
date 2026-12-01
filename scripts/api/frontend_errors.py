"""Generate public frontend error identities from the authoritative OpenAPI YAML."""
import argparse
import re
from pathlib import Path

from .documents import load_contract, dereference
from .operations import operations
from .schemas import ERROR_STATUS

ROOT = Path(__file__).resolve().parents[2]
TARGET = ROOT / "frontend/src/shared/api/errors.generated.ts"


def validate_error(entry):
    if not isinstance(entry, dict) or set(entry) != {"code", "type", "http_status"}:
        raise ValueError("API013: malformed public error identity")
    code, name, status = entry["code"], entry["type"], entry["http_status"]
    if type(code) is not int or not 100001 <= code <= 100999:
        raise ValueError("API013: invalid public error code")
    if not isinstance(name, str) or not re.fullmatch(r"[A-Z][A-Z0-9_]*", name):
        raise ValueError("API013: invalid public error type")
    if type(status) is not int or status not in ERROR_STATUS:
        raise ValueError("API013: invalid public error HTTP status")


def public_errors(document):
    values = document.get("x-public-errors")
    if not isinstance(values, list):
        raise ValueError("API013: x-public-errors must be an array")
    codes = set()
    names = set()
    for entry in values:
        validate_error(entry)
        code, name = entry["code"], entry["type"]
        if code in codes or name in names:
            raise ValueError("API013: duplicate public error identity")
        codes.add(code)
        names.add(name)
    return sorted(values, key=error_code)


def error_code(entry):
    return entry["code"]


def operation_identities(document):
    result = {}
    for _, _, operation, _ in operations(document):
        identifier = operation.get("operationId", "")
        if not re.fullmatch(r"[a-z][a-z0-9_]*", identifier):
            raise ValueError("API019: operationId cannot be generated")
        entries = []
        for status, raw in operation.get("responses", {}).items():
            if not status.isdigit() or int(status) < 400:
                continue
            response = dereference(document, raw)
            for entry in response.get("x-error-codes", []):
                entries.append(operation_error(entry, int(status)))
        result[identifier] = sorted(entries, key=error_code)
    return result


def operation_error(entry, status):
    code, name = entry.get("code"), entry.get("type")
    if type(code) is not int or not 100001 <= code <= 999999 or code % 1000 == 0:
        raise ValueError("API019: invalid operation error code")
    if not isinstance(name, str) or not re.fullmatch(r"[A-Z][A-Z0-9_]*", name):
        raise ValueError("API019: invalid operation error type")
    return {"code": code, "type": name, "http_status": status}


def render_operation_errors(document):
    lines = ["export const OPERATION_ERRORS = {"]
    for identifier, entries in sorted(operation_identities(document).items()):
        lines.append("  " + identifier + ": {")
        names = set()
        for entry in entries:
            code, name, status = entry["code"], entry["type"], entry["http_status"]
            if name in names:
                raise ValueError("API019: duplicate operation error type")
            names.add(name)
            lines.append(f"    {name}: {{ code: {code}, type: '{name}', httpStatus: {status} }},")
        lines.append("  },")
    lines.extend(["} as const", ""])
    return lines


def render_public_errors(document):
    lines = ["// Generated from docs/design/api/openapi.yaml. Do not edit.",
             "export const PUBLIC_ERRORS = {"]
    for entry in public_errors(document):
        code, name, status = entry["code"], entry["type"], entry["http_status"]
        lines.append(f"  {name}: {{ code: {code}, type: '{name}', httpStatus: {status} }},")
    lines.extend(["} as const", "", "export type PublicError = typeof PUBLIC_ERRORS[keyof typeof PUBLIC_ERRORS]", ""])
    lines.extend(render_operation_errors(document))
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--output", type=Path, default=TARGET)
    args = parser.parse_args()
    result = render_public_errors(load_contract(ROOT / "docs/design/api/openapi.yaml"))
    if args.check:
        if args.output.read_text(encoding="utf-8") != result:
            raise ValueError("API019: generated public error identities differ from OpenAPI")
        return
    args.output.write_text(result, encoding="utf-8")


if __name__ == "__main__":
    main()
