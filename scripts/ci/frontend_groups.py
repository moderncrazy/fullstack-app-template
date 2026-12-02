"""Frontend file groups derived from the same suite registry as impact plans."""
import subprocess
import sys

from scripts.ci.impact import matches_path
from scripts.ci.suite_registry import ROOT, load

UNIT_GROUPS = {"application", "configuration", "logging", "database", "api", "lifecycle", "checkers"}


def test_files(root):
    paths = set()
    for path in (root / "frontend/tests").rglob("*"):
        if path.is_file() and path.name.endswith((".test.ts", ".test.tsx", ".spec.ts", ".spec.tsx")):
            paths.add(path.relative_to(root).as_posix())
    return sorted(paths)


def owners(path, entries):
    groups = {name for name, entry in entries.items() if matches_path(path, entry["test_paths"])}
    if not groups and matches_path(path, entries["application"]["paths"]):
        return {"application"}
    return groups


def executor(path):
    parts = path.split("/")
    if len(parts) == 3 and path.endswith(".test.ts"):
        return "node"
    if matches_path(path, ("frontend/tests/unit/*.test.ts", "frontend/tests/unit/*.test.tsx",
                           "frontend/tests/components/*.test.ts", "frontend/tests/components/*.test.tsx")):
        return "vitest"
    if path.startswith("frontend/tests/e2e/") and path.endswith(".spec.ts"):
        return "playwright"
    return None


def frontend_issues(root, entries):
    errors = []
    for path in test_files(root):
        groups = owners(path, entries)
        engine = executor(path)
        if len(groups) != 1 or engine is None:
            errors.append(path + ": missing or ambiguous frontend test ownership/runner")
        elif (engine == "playwright") != ("container" in groups):
            errors.append(path + ": real-resource test assigned to a non-resource group")
    return errors


def execute_group(name, entries):
    selected = [path for path in test_files(ROOT) if name in owners(path, entries)]
    for engine in ("node", "vitest"):
        files = [path.removeprefix("frontend/") for path in selected if executor(path) == engine]
        if not files:
            continue
        command = ["node", "--experimental-strip-types", "--test", *files]
        if engine == "vitest":
            command = ["npm", "run", "test:vitest", "--", *files]
        subprocess.run(command, cwd=ROOT / "frontend", check=True)
    if not selected:
        print("No frontend tests registered for " + name)


def main():
    try:
        _, entries = load()
        name = sys.argv[1]
        if name == "business":
            name = "application"
        if name not in UNIT_GROUPS:
            raise ValueError("Unknown frontend unit group")
        errors = frontend_issues(ROOT, entries)
        if errors:
            raise ValueError("; ".join(errors))
        execute_group(name, entries)
    except (OSError, ValueError, KeyError, IndexError, subprocess.CalledProcessError) as exc:
        print("Frontend test group failed: " + str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
