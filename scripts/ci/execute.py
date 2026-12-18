"""Execute fixed CI groups and record actual subprocess results, never cached tests."""
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from scripts.ci.plan import current_plan
from scripts.ci.suite_registry import ROOT, load

GROUPS = {
    "quality": ("quality", "architecture", "architecture-checkers", "checkers"),
    "application": ("application", "configuration", "logging", "database", "api", "lifecycle"),
    "security": ("credentials", "dependency-audit"),
    "integration": ("container", "database-real"),
}


def fingerprint(plan):
    data = json.dumps(plan, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(data).hexdigest()


def decision(plan, suite):
    return plan["suites"][suite]["required"]


def expected_execution(plan, suite):
    if not decision(plan, suite):
        return "skipped"
    if suite == "database-real" and decision(plan, "container"):
        return "covered"
    return "executed"


def execution_environment(plan):
    environment = dict(os.environ)
    environment["SCAN_IMAGES"] = "1"
    environment["SECURITY_BASE"] = "0" * 40
    if plan["reliable"] and plan["base"]:
        environment["SECURITY_BASE"] = plan["base"]
    return environment


def prepare_suite(suite, environment):
    if suite == "container" and environment.get("GITHUB_ACTIONS") == "true":
        command = ["npm", "--prefix", "frontend", "exec", "--", "playwright", "install", "--with-deps", "chromium"]
        subprocess.run(command, cwd=ROOT, env=environment, check=True)


def execute_suite(suite, entry, environment):
    started = time.monotonic()
    prepare_suite(suite, environment)
    print("[ci] execute " + suite, flush=True)
    result = subprocess.run(entry["command"], cwd=ROOT, env=environment, check=False)
    return {"status": "executed", "command": entry["command"], "exit_code": result.returncode,
            "elapsed_seconds": round(time.monotonic() - started, 3)}


def execute_group(plan, entries, group, suites=None):
    if suites is None:
        suites = GROUPS[group]
    evidence = {}
    environment = execution_environment(plan)
    for suite in suites:
        status = expected_execution(plan, suite)
        if status == "skipped":
            evidence[suite] = {"status": status, "reasons": plan["suites"][suite]["reasons"]}
        elif status == "covered":
            if evidence.get("container", {}).get("exit_code") != 0:
                raise ValueError("Cannot cover database-real without successful container execution")
            evidence[suite] = {"status": status, "by": "container"}
        else:
            evidence[suite] = execute_suite(suite, entries[suite], environment)
            if evidence[suite]["exit_code"] != 0:
                break
    return {"group": group, "head": plan["head"], "plan_sha256": fingerprint(plan), "suites": evidence}


def group_succeeded(report, group, suites=None):
    if suites is None:
        suites = GROUPS[group]
    if set(report["suites"]) != set(suites):
        return False
    return all(item.get("exit_code", 0) == 0 for item in report["suites"].values())


def save_report(group, report):
    target = os.environ.get("CI_EVIDENCE_DIR")
    if target:
        directory = Path(target)
        directory.mkdir(parents=True, exist_ok=True)
        (directory / (group + ".json")).write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2), flush=True)


def run(group):
    if group != "all" and group not in GROUPS:
        raise ValueError("Unknown CI group: " + group)
    plan = current_plan()
    _, entries = load()
    if group == "all":
        groups = tuple(GROUPS)
    else:
        groups = (group,)
    success = True
    for name in groups:
        report = execute_group(plan, entries, name)
        save_report(name, report)
        if not group_succeeded(report, name):
            success = False
    return int(not success)


def main():
    try:
        return run(sys.argv[1])
    except (OSError, ValueError, KeyError, TypeError, IndexError, subprocess.CalledProcessError) as exc:
        print("CI execution failed: " + str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
