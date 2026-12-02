"""Representative registry/marker consistency checks."""
import copy
import unittest

from scripts.ci.classification import marker_issues
from scripts.ci.frontend_groups import executor, frontend_issues, owners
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
        self.assertTrue(marker_issues("backend/tests/test_unknown.py", {"real_resources"}, self.entries))

    def test_frontend_file_groups(self):
        self.assertEqual(frontend_issues(ROOT, self.entries), [])
        self.assertEqual(owners("frontend/tests/requestLog.test.ts", self.entries), {"logging"})
        self.assertEqual(executor("frontend/tests/e2e/status.spec.ts"), "playwright")
        self.assertEqual(owners("frontend/tests/components/features/order/Order.test.tsx", self.entries), {"application"})
        self.assertEqual(owners("frontend/tests/components/features/system/StatusPage.test.tsx", self.entries), {"lifecycle"})
        entries = copy.deepcopy(self.entries)
        entries["application"]["test_paths"].append("frontend/tests/requestLog.test.ts")
        self.assertTrue(frontend_issues(ROOT, entries))
