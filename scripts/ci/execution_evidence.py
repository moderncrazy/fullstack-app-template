"""Require exact coverage and fresh successful execution for every planned suite."""
import json
import os
import sys
from pathlib import Path

from scripts.ci.execute import GROUPS, expected_execution, fingerprint
from scripts.ci.plan import current_plan
from scripts.ci.quality_gate import gate_errors
from scripts.ci.suite_registry import load
from scripts.ci.image_evidence import git
from scripts.ci.verified_images import reconcile_images


def verify_item(plan, entries, suite, item):
    status = expected_execution(plan, suite)
    if item.get("status") != status:
        raise ValueError("Unexpected suite execution state: " + suite)
    if status == "executed":
        if item.get("command") != entries[suite]["command"] or item.get("exit_code") != 0:
            raise ValueError("Missing or unsuccessful suite command: " + suite)
        seconds = item.get("elapsed_seconds")
        if not isinstance(seconds, (int, float)) or seconds < 0:
            raise ValueError("Missing execution duration: " + suite)
    elif status == "covered":
        if item.get("by") != "container":
            raise ValueError("Invalid resource coverage: " + suite)
    elif item.get("reasons") != plan["suites"][suite]["reasons"]:
        raise ValueError("Missing or inconsistent skip reasons: " + suite)


def verify_group(plan, entries, group, report):
    if report.get("group") != group or report.get("head") != plan["head"]:
        raise ValueError("Job evidence group or SHA mismatch: " + group)
    if report.get("plan_sha256") != fingerprint(plan):
        raise ValueError("Job evidence does not match the recomputed plan: " + group)
    items = report["suites"]
    if set(items) != set(GROUPS[group]):
        raise ValueError("Missing or unexpected suite evidence: " + group)
    for suite, item in items.items():
        verify_item(plan, entries, suite, item)


def reconcile(plan, entries, results, reports):
    errors = gate_errors(results)
    if errors:
        raise ValueError("; ".join(errors))
    covered = set()
    for suites in GROUPS.values():
        if covered.intersection(suites):
            raise ValueError("Duplicate suite in CI execution groups")
        covered.update(suites)
    if covered != set(entries) or set(plan["suites"]) != set(entries):
        raise ValueError("Plan, registry and CI groups do not match")
    if set(reports) != set(GROUPS):
        raise ValueError("Missing or unexpected CI job evidence")
    for group, report in reports.items():
        verify_group(plan, entries, group, report)
    return {"plan": plan, "actual": reports, "result": "success"}


def main():
    try:
        plan = current_plan()
        _, entries = load()
        results = json.loads(os.environ["NEEDS_JSON"])
        directory = Path(os.environ["CI_EVIDENCE_DIR"])
        reports = {}
        for group in GROUPS:
            reports[group] = json.loads((directory / (group + ".json")).read_text())
        evidence = reconcile(plan, entries, results, reports)
        if os.environ.get("GITHUB_ACTIONS") == "true" and plan["suites"]["container"]["required"]:
            images = json.loads((directory / "image-evidence.json").read_text())
            evidence["verified_images"] = reconcile_images(
                images, directory, plan["head"], git("rev-parse", "HEAD^{tree}"),
                os.environ["GITHUB_REPOSITORY"], os.environ["GITHUB_RUN_ID"],
            )
        print(json.dumps(evidence, indent=2, ensure_ascii=False))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print("CI reconciliation failed: " + str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
