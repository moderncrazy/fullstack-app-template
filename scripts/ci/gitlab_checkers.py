"""GitLab partitions of the existing quality group, driven by the same impact plan."""
import subprocess
import sys
import unittest

from scripts.checks.run import run
from scripts.ci.execute import GROUPS, execute_group, group_succeeded, save_report
from scripts.ci.plan import current_plan
from scripts.ci.suite_registry import ROOT, load

HOOKS = ("hooks-1", "hooks-2", "hooks-3")


def cases(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from cases(item)
        else:
            yield item


def checker_suite(part):
    selected = unittest.TestSuite()
    index = 0
    for test in cases(unittest.TestLoader().discover("tests/checks")):
        owner = "regression"
        if test.id().startswith("test_hook_contracts."):
            owner = HOOKS[index % len(HOOKS)]
            index += 1
        if owner == part:
            selected.addTest(test)
    if not selected.countTestCases():
        raise ValueError("Empty checker partition: " + part)
    return selected


def run_part(part):
    subprocess.run(["make", "init"], check=True)
    if part == "engineering":
        return subprocess.call(["backend/.venv/bin/python", "-m", "unittest", "discover",
                                "-s", "tests/engineering", "-v"])
    if part == "regression":
        run({"case-regression", "wiki-tests", "api-tests"}, ROOT)
        subprocess.run(["python3", "-m", "scripts.ci.frontend_groups", "checkers"], check=True)
    result = unittest.TextTestRunner(verbosity=2).run(checker_suite(part))
    return int(not result.wasSuccessful())


def dispatch(part):
    plan = current_plan()
    _, entries = load()
    if part == "quality":
        suites = tuple(name for name in GROUPS["quality"] if name != "checkers")
    elif part in ("engineering", "regression", *HOOKS):
        suites = ("checkers",)
        entries["checkers"] = {"command": [sys.executable, "-m", "scripts.ci.gitlab_checkers", "run", part]}
    else:
        raise ValueError("Unknown quality partition: " + part)
    report = execute_group(plan, entries, part, suites)
    save_report(part, report)
    return int(not group_succeeded(report, part, suites))


if __name__ == "__main__":
    if sys.argv[1] == "run":
        sys.exit(run_part(sys.argv[2]))
    sys.exit(dispatch(sys.argv[1]))
