"""Verify real pytest collection and registered test ownership without running tests."""
import subprocess
import sys
from pathlib import Path

import pytest

from scripts.ci.impact import matches_path
from scripts.ci.suite_registry import ROOT, load
from scripts.ci.frontend_groups import frontend_issues

BACKEND_UNIT = {"configuration", "logging", "database", "api", "lifecycle"}
BACKEND_OWNERS = BACKEND_UNIT | {"database-real"}


class Collection:
    def __init__(self):
        self.items = []

    def pytest_collection_finish(self, session):
        for item in session.items:
            path = Path(item.path).relative_to(ROOT).as_posix()
            markers = {marker.name for marker in item.iter_markers()}
            self.items.append((path, markers))


def marker_name(suite):
    return "eng_" + suite.replace("-", "_")


def backend_owner(path, entries):
    return {name for name in BACKEND_OWNERS if matches_path(path, entries[name]["test_paths"])}


def marker_issues(path, marks, entries):
    owners = backend_owner(path, entries)
    actual = {mark for mark in marks if mark.startswith("eng_")}
    expected = {marker_name(name) for name in owners}
    if not owners:
        if "engineering" in marks or "real_resources" in marks or actual:
            return [path + ": engineering or real-resource test lacks registered ownership"]
        return []
    if len(owners) != 1 or actual != expected or "engineering" not in marks:
        return [path + ": engineering markers and registry disagree"]
    if ("real_resources" in marks) != ("database-real" in owners):
        return [path + ": real-resource classification differs from registry"]
    return []


def backend_issues(items, entries):
    errors = set()
    for path, marks in items:
        errors.update(marker_issues(path, marks, entries))
    return sorted(errors)


def collect():
    collector = Collection()
    args = ["-c", "backend/pyproject.toml", "backend/tests", "--collect-only", "-q", "-m", ""]
    result = pytest.main(args, plugins=[collector])
    if result != pytest.ExitCode.OK:
        raise RuntimeError("Pytest collection failed: " + str(result))
    return collector.items


def validate_classification(items, entries):
    errors = backend_issues(items, entries)
    errors.extend(frontend_issues(ROOT, entries))
    for error in errors:
        print(error, file=sys.stderr)
    if errors:
        return False
    print("Validated actual pytest collection and frontend suite ownership")
    return True


def run_business(items):
    eligible = [path for path, marks in items if not marks & {"engineering", "real_resources"}]
    if not eligible:
        print("No non-resource backend business tests are registered yet")
        return 0
    command = [sys.executable, "-m", "pytest", "-c", "backend/pyproject.toml", "backend/tests", "-q",
               "-m", "not engineering and not real_resources"]
    return subprocess.run(command, cwd=ROOT, check=False).returncode


def main():
    try:
        _, entries = load()
        items = collect()
        if not validate_classification(items, entries):
            return 1
        if sys.argv[1:] == ["--business"]:
            return run_business(items)
    except (OSError, ValueError, KeyError, RuntimeError) as exc:
        print("Test classification failed: " + str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
