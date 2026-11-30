import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

import yaml

if __package__:
    from .chain_language import validate_markers
    from .python_chain_index import python_records
else:
    from chain_language import validate_markers
    from python_chain_index import python_records

ROOT = Path(__file__).resolve().parents[2]
HTTP = {"get", "post", "put", "patch", "delete", "head", "options"}


def active_requirements(root):
    result = set()
    for path in (root / "docs/requirements").rglob("*.md"):
        text = path.read_text(encoding="utf-8")
        if not text.startswith("---\n"):
            continue
        parts = text.split("---", 2)
        if len(parts) != 3:
            continue
        data = yaml.safe_load(parts[1])
        if isinstance(data, dict) and data.get("status") == "active":
            if isinstance(data.get("id"), str):
                result.add(data["id"])
    return result


def backend_routes(root):
    data = yaml.safe_load((root / "docs/design/api/openapi.yaml").read_text(encoding="utf-8"))
    result = set()
    for path, operations in data.get("paths", {}).items():
        for method in operations:
            if method in HTTP:
                result.add((method.upper(), path))
    return result


def frontend_index(root):
    result = subprocess.run(["node", "scripts/checks/ts_chain_index.mjs"], cwd=root, text=True, capture_output=True, check=True)
    return json.loads(result.stdout)


def inspect_repository(root):
    front = frontend_index(root)
    records = python_records(root) + front["records"]
    symbols = Counter(record["name"] for record in records)
    routes = backend_routes(root) | {tuple(route) for route in front["routes"]}
    requirements = active_requirements(root)
    for record in records:
        for message in validate_markers(record["text"], record["required"], symbols, routes, requirements):
            yield record["path"], record["line"], message


def main():
    errors = list(inspect_repository(ROOT))
    for path, line, message in errors:
        print(f"{path}:{line}: {message}", file=sys.stderr)
    return int(bool(errors))


if __name__ == "__main__":
    sys.exit(main())
