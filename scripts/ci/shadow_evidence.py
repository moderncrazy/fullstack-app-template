"""Reconcile the shadow plan with actual full CI job results and checked-out SHA."""
import json
import os
import subprocess
import sys
from pathlib import Path

from scripts.ci.quality_gate import gate_errors
from scripts.ci.suite_registry import ROOT, load

# The complete entrypoints cover these capabilities in the current workflow.
# This is job-level evidence, not separate executions or timing per suite.
COVERAGE = {
    "quality": ("quality",),
    "application": ("application",),
    "credentials": ("security",),
    "dependency-audit": ("security",),
    "configuration": ("application",),
    "logging": ("application",),
    "database": ("application",),
    "api": ("application",),
    "lifecycle": ("application",),
    "checkers": ("quality", "application"),
    "database-real": ("integration",),
    "container": ("integration",),
}


def reconcile(plan, results, head, entries):
    errors = gate_errors(results)
    if errors:
        raise ValueError("; ".join(errors))
    if plan.get("mode") != "shadow" or plan.get("head") != head:
        raise ValueError("Shadow plan mode or source SHA differs from this CI run")
    suites = plan["suites"]
    if set(suites) != set(entries) or set(COVERAGE) != set(entries):
        raise ValueError("Shadow plan, registry and full job coverage differ")
    evidence = {}
    for name, item in suites.items():
        if type(item.get("required")) is not bool or not item.get("reasons"):
            raise ValueError("Incomplete shadow decision: " + name)
        evidence[name] = {"planned_required": item["required"], "reasons": item["reasons"],
                          "actual_jobs": list(COVERAGE[name]), "result": "success"}
    return {"mode": "shadow", "head": head, "actual_policy": "full",
            "stage": plan["stage"], "base": plan["base"], "suites": evidence}


def main():
    try:
        _, entries = load()
        head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
        plan = json.loads(Path(os.environ["IMPACT_PLAN_FILE"]).read_text())
        results = json.loads(os.environ["NEEDS_JSON"])
        print(json.dumps(reconcile(plan, results, head, entries), ensure_ascii=False, indent=2))
    except (OSError, KeyError, TypeError, ValueError, subprocess.CalledProcessError) as exc:
        print("Shadow reconciliation failed: " + str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
