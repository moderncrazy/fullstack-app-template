"""Compute evidence-rich CI plans; shadow mode never suppresses a required job."""
import json
import os
import sys
from pathlib import Path

from scripts.ci.git_diff import change_paths
from scripts.ci.impact import matches_path
from scripts.ci.suite_registry import load

ROOT = Path(__file__).resolve().parents[2]
STAGES = {"dev", "test", "uat", "main"}


def add(reasons, name, reason):
    reasons.setdefault(name, set()).add(reason)


def all_suites(reasons, entries, reason):
    for name in entries:
        add(reasons, name, reason)


def path_selection(path, registry, entries, reasons):
    if matches_path(path, registry["global_paths"]):
        all_suites(reasons, entries, "global change: " + path)
        return
    matched = False
    for name, entry in entries.items():
        if matches_path(path, entry["paths"] + entry["test_paths"]):
            add(reasons, name, "changed path: " + path)
            matched = True
    if not matched and not matches_path(path, registry["ordinary_paths"]):
        all_suites(reasons, entries, "unclassified change: " + path)


def propagate(reasons, entries):
    pending = list(reasons)
    while pending:
        dependency = pending.pop()
        for name, entry in entries.items():
            if dependency in entry["depends_on"]:
                fresh = name not in reasons
                add(reasons, name, "depends on: " + dependency)
                if fresh:
                    pending.append(name)


def stage_selection(stage, entries, reasons):
    if stage == "uat" or stage not in STAGES:
        all_suites(reasons, entries, "full stage policy: " + stage)
    elif stage in {"test", "main"}:
        # No cross-run artifact reuse until provenance/digest verification exists.
        add(reasons, "container", "stage image verification; rebuild until reuse is verified")
        if stage == "test":
            add(reasons, "database-real", "test stage database verification")


def build_plan(registry, entries, comparison, stage):
    reasons = {}
    for name in registry["always"]:
        add(reasons, name, "mandatory regular CI")
    if not comparison["reliable"]:
        all_suites(reasons, entries, comparison.get("fallback_reason", "unavailable or non-ancestor Git baseline"))
    for path in comparison["paths"]:
        path_selection(path, registry, entries, reasons)
    stage_selection(stage, entries, reasons)
    propagate(reasons, entries)
    suites = {}
    for name in sorted(entries):
        required = name in reasons
        detail = ["no matching changed path, dependency or stage requirement"]
        if required:
            detail = sorted(reasons[name])
        suites[name] = {"required": required, "reasons": detail}
    return {"mode": "shadow", "stage": stage, **comparison, "suites": suites}


def context(environment):
    stage = environment.get("GITHUB_BASE_REF") or environment.get("GITHUB_REF_NAME") or environment.get("IMPACT_STAGE")
    base = environment.get("IMPACT_BASE")
    if environment.get("GITLAB_CI") == "true":
        stage = environment.get("CI_MERGE_REQUEST_TARGET_BRANCH_NAME") or environment.get("CI_COMMIT_BRANCH")
        base = environment.get("CI_MERGE_REQUEST_DIFF_BASE_SHA") or environment.get("CI_COMMIT_BEFORE_SHA")
    return stage or "unknown", base


def main():
    try:
        registry, entries = load(ROOT)
        stage, base = context(os.environ)
        comparison = change_paths(ROOT, base, "HEAD")
        print(json.dumps(build_plan(registry, entries, comparison, stage), ensure_ascii=False, indent=2))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print("Invalid impact plan: " + str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
