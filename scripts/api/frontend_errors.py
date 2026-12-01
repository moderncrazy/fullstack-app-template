"""Generate public frontend error identities from the authoritative OpenAPI YAML."""
import argparse
import re
from pathlib import Path

from .documents import load_contract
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


def render_public_errors(document):
    lines = ["// Generated from docs/design/api/openapi.yaml. Do not edit.",
             "export const PUBLIC_ERRORS = {"]
    for entry in public_errors(document):
        code, name, status = entry["code"], entry["type"], entry["http_status"]
        lines.append(f"  {name}: {{ code: {code}, type: '{name}', httpStatus: {status} }},")
    lines.extend(["} as const", "", "export type PublicError = typeof PUBLIC_ERRORS[keyof typeof PUBLIC_ERRORS]", ""])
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
