"""Representative registry/marker consistency and shadow evidence checks."""
import copy
import unittest

from scripts.ci.classification import marker_issues
from scripts.ci.frontend_groups import executor, frontend_issues, owners
from scripts.ci.quality_gate import REQUIRED
from scripts.ci.shadow_evidence import reconcile
from scripts.ci.suite_registry import ROOT, load


class ClassificationTests(unittest.TestCase):
    def setUp(self):
        self.registry, self.entries = load()

    def test_backend_marker_ownership(self):
        path = "backend/tests/unit/infrastructure/test_configuration.py"
        marks = {"engineering", "eng_configuration"}
        self.assertEqual(marker_issues(path, marks, self.entries), [])
        self.assertTrue(marker_issues(path, {"engineering"}, self.entries))
        self.assertTrue(marker_issues(path, marks | {"real_resources"}, self.entries))
        self.assertTrue(marker_issues("backend/tests/test_unknown.py", marks, self.entries))

    def test_frontend_file_groups(self):
        self.assertEqual(frontend_issues(ROOT, self.entries), [])
        self.assertEqual(owners("frontend/tests/requestLog.test.ts", self.entries), {"logging"})
        self.assertEqual(executor("frontend/tests/e2e/status.spec.ts"), "playwright")
        entries = copy.deepcopy(self.entries)
        entries["application"]["test_paths"].append("frontend/tests/requestLog.test.ts")
        self.assertTrue(frontend_issues(ROOT, entries))

    def test_shadow_reconciliation_requires_real_job_success_and_sha(self):
        plan = {"mode": "shadow", "head": "current", "base": "base", "stage": "dev",
                "suites": dict.fromkeys(self.entries, {"required": True, "reasons": ["fixture"]})}
        results = dict.fromkeys(REQUIRED, {"result": "success"})
        evidence = reconcile(plan, results, "current", self.entries)
        self.assertEqual(set(evidence["suites"]), set(self.entries))
        self.assertEqual(evidence["suites"]["checkers"]["actual_jobs"], ["quality", "application"])
        with self.assertRaises(ValueError):
            reconcile(plan, results, "different", self.entries)
        results["integration"] = {"result": "failure"}
        with self.assertRaises(ValueError):
            reconcile(plan, results, "current", self.entries)
