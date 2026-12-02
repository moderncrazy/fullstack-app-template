"""Exercise actual subprocess dispatch and evidence reconciliation."""
import copy
import sys
import unittest

from scripts.ci.execute import GROUPS, execute_group, expected_execution, fingerprint, group_succeeded
from scripts.ci.execution_evidence import reconcile
from scripts.ci.plan import build_plan
from scripts.ci.quality_gate import REQUIRED
from scripts.ci.suite_registry import load


def successful_reports(plan, entries):
    reports = {}
    for group, suites in GROUPS.items():
        items = {}
        for suite in suites:
            status = expected_execution(plan, suite)
            item = {"status": status}
            if status == "executed":
                item.update(command=entries[suite]["command"], exit_code=0, elapsed_seconds=0.1)
            elif status == "covered":
                item["by"] = "container"
            else:
                item["reasons"] = plan["suites"][suite]["reasons"]
            items[suite] = item
        reports[group] = {"group": group, "head": plan["head"],
                          "plan_sha256": fingerprint(plan), "suites": items}
    return reports


class ExecutionEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.registry, self.entries = load()

    def plan(self, paths, stage="dev"):
        comparison = {"base": "base", "head": "current", "paths": paths, "reliable": True}
        return build_plan(self.registry, self.entries, comparison, stage)

    def test_real_dispatch_runs_mandatory_and_skips_unrelated_audit(self):
        plan = self.plan(["README.md"])
        entries = copy.deepcopy(self.entries)
        entries["credentials"]["command"] = [sys.executable, "-c", "print('executed fixture')"]
        entries["dependency-audit"]["command"] = [sys.executable, "-c", "raise SystemExit(3)"]
        report = execute_group(plan, entries, "security")
        self.assertTrue(group_succeeded(report, "security"))
        self.assertEqual(report["suites"]["credentials"]["exit_code"], 0)
        self.assertEqual(report["suites"]["dependency-audit"]["status"], "skipped")
        required = self.plan(["backend/uv.lock"])
        report = execute_group(required, entries, "security")
        self.assertFalse(group_succeeded(report, "security"))
        self.assertEqual(report["suites"]["dependency-audit"]["exit_code"], 3)

    def test_complete_and_reduced_plan_evidence(self):
        results = dict.fromkeys(REQUIRED, {"result": "success"})
        for plan in (self.plan(["README.md"]), self.plan(["README.md"], "uat")):
            reports = successful_reports(plan, self.entries)
            self.assertEqual(reconcile(plan, self.entries, results, reports)["result"], "success")
        full = self.plan(["README.md"], "uat")
        reports = successful_reports(full, self.entries)
        self.assertEqual(reports["integration"]["suites"]["database-real"]["by"], "container")

    def test_failed_missing_or_wrong_evidence_is_blocked(self):
        plan = self.plan(["README.md"], "uat")
        results = dict.fromkeys(REQUIRED, {"result": "success"})
        for case in ("sha", "missing", "exit", "coverage", "skip"):
            reports = successful_reports(plan, self.entries)
            if case == "sha":
                reports["quality"]["head"] = "old"
            elif case == "missing":
                reports["security"]["suites"].pop("credentials")
            elif case == "exit":
                reports["application"]["suites"]["api"]["exit_code"] = 1
            elif case == "coverage":
                reports["integration"]["suites"]["database-real"]["by"] = "unverified"
            else:
                reports["quality"]["suites"]["checkers"]["status"] = "skipped"
            with self.assertRaises(ValueError):
                reconcile(plan, self.entries, results, reports)
        reports = successful_reports(plan, self.entries)
        results["integration"] = {"result": "failure"}
        with self.assertRaises(ValueError):
            reconcile(plan, self.entries, results, reports)
