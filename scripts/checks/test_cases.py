"""Business case gates run in the staged snapshot and in Quality."""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.test_cases.catalog import coverage
from scripts.test_cases.delivery import affected, changed, policy, retired_ids
from scripts.test_cases.validation import validate
from scripts.wiki.documents import Issue
from scripts.wiki.git_context import repository
from scripts.wiki.index import KnowledgeIndex


def gaps(index, records, base):
    report = coverage(index, (row[0] for row in records), affected(index, records, base))
    for kind, code in (("ac", 30), ("feature", 31), ("flow", 32)):
        for name in report[kind]["missing"]:
            doc = index.by_id[name.partition("#")[0]]
            yield Issue(f"CASE{code:03}", doc.path, 1, "uncovered " + name)


def warning(issue, stage, edits):
    code = int(issue.rule[4:])
    if code in (13, 29):
        return True
    if 14 <= code <= 19 and stage in ("hook", "push"):
        return issue.path not in edits
    return code >= 30 and stage == "push"


def check(root):
    repo = repository(root)
    stage, base = policy(repo, os.environ)
    index = KnowledgeIndex.load(root)
    issues = []
    list(validate(index, set(), issues, example=True))
    records = list(validate(index, retired_ids(repo, base), issues))
    if stage in ("pr", "push"):
        issues.extend(gaps(index, records, base))
    edits = set()
    if stage == "hook":
        edits = set(os.environ["CASE_STAGED"].splitlines())
    elif stage == "push":
        edits = changed(root, base)
    failed = False
    for issue in issues:
        level = "warning"
        if not warning(issue, stage, edits):
            level = "error"
            failed = True
        print(f"{level}: {issue.path}:{issue.line} {issue.rule} {issue.message}")
    print(f"Business cases: {len(records)}, stage={stage}")
    return int(failed)


if __name__ == "__main__":
    try:
        sys.exit(check(ROOT))
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        sys.exit(f"case check failed: {exc}")
