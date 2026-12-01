"""Select database change artifacts from the current Git comparison only."""
import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

SCHEMA = "docs/design/database/schema.sql"
TASKS = "development/tasks"
CHANGE = "database-change.sql"
ROLLBACK = "database-rollback.sql"


@dataclass(frozen=True)
class TaskChange:
    baseline: str
    change: Path
    rollback: Path | None


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], text=True)


def changed_paths(root, base):
    tracked = git(root, "diff", "--name-only", "--no-renames", base, "--", SCHEMA, TASKS)
    untracked = git(root, "ls-files", "--others", "--exclude-standard", "--", SCHEMA, TASKS)
    return set(tracked.splitlines() + untracked.splitlines())


def baseline_for(root, task, base):
    spec = task / "spec.md"
    if not spec.is_file():
        raise ValueError(f"DB008: {task}: missing spec.md")
    matches = re.findall(r"(?m)^Database baseline: ([0-9a-f]{40})\s*$", spec.read_text(encoding="utf-8"))
    if len(matches) != 1:
        raise ValueError(f"DB008: {spec}: declare one Database baseline: <full Git SHA>")
    baseline = matches[0]
    git(root, "merge-base", "--is-ancestor", baseline, base)
    if git(root, "show", baseline + ":" + SCHEMA) != git(root, "show", base + ":" + SCHEMA):
        raise ValueError(f"DB008: {spec}: database baseline differs from comparison base")
    return baseline


def current_changes(root, base):
    root = Path(root)
    if not base or set(base) == {"0"}:
        return []
    paths = changed_paths(root, base)
    directories = set()
    for name in paths:
        path = Path(name)
        if path.parent.parent == Path(TASKS) and path.name in {CHANGE, ROLLBACK}:
            directories.add(root / path.parent)
    if SCHEMA in paths and not directories:
        raise ValueError("DB008: changed schema requires current Task database-change.sql")
    if len(directories) > 1:
        raise ValueError("DB008: multiple current database changes require a single consolidated task baseline")
    results = []
    for directory in sorted(directories):
        change = directory / CHANGE
        if not change.is_file():
            raise ValueError(f"DB008: {directory}: missing database-change.sql")
        baseline = baseline_for(root, directory, base)
        rollback = directory / ROLLBACK
        if not rollback.is_file():
            rollback = None
        results.append(TaskChange(baseline, change, rollback))
    return results


def comparison_base(root):
    base = os.environ.get("DB_BASE") or os.environ.get("WIKI_BASE")
    if base:
        return base
    return git(root, "rev-parse", "HEAD").strip()
