"""Actual Git changes and deterministic suite closure regression."""
import copy
import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts.ci.git_diff import change_paths
from scripts.ci.plan import build_plan
from scripts.ci.suite_registry import load, validate


def selected(plan):
    return {name for name, item in plan["suites"].items() if item["required"]}


def git(root, *args):
    return subprocess.check_output(["git", *args], cwd=root, text=True).strip()


class ImpactPlanTests(unittest.TestCase):
    def setUp(self):
        self.registry, self.entries = load()

    def plan(self, paths, stage="dev", reliable=True):
        comparison = {"base": "a", "head": "b", "paths": paths, "reliable": reliable}
        return build_plan(self.registry, self.entries, comparison, stage)

    def test_document_only_and_dependency_closure(self):
        self.assertEqual(selected(self.plan(["README.md"])), set(self.registry["always"]))
        plan = self.plan(["backend/app/core/config.py", "frontend/src/infrastructure/logging/parameters.server.ts"])
        self.assertTrue({"configuration", "logging", "database", "api", "lifecycle", "container"} <= selected(plan))
        self.assertNotIn("checkers", selected(plan))
        self.assertIn("depends on: configuration", plan["suites"]["logging"]["reasons"])

    def test_fallback_and_stage_policies(self):
        for paths in (["unclassified/new.py"], ["backend/app/shared/new.py"], ["backend/uv.lock"], ["scripts/ci/test-suites.yaml"]):
            self.assertEqual(selected(self.plan(paths)), set(self.entries))
        self.assertEqual(selected(self.plan([], reliable=False)), set(self.entries))
        self.assertEqual(selected(self.plan(["README.md"], "uat")), set(self.entries))
        self.assertTrue({"container", "database-real"} <= selected(self.plan(["README.md"], "test")))
        self.assertIn("container", selected(self.plan(["README.md"], "main")))

    def test_invalid_registry_is_not_accepted(self):
        for case in ("cycle", "unknown-command", "missing"):
            registry = copy.deepcopy(self.registry)
            if case == "cycle":
                registry["suites"][0]["depends_on"] = ["quality"]
            elif case == "unknown-command":
                registry["suites"][0]["command"] = ["true"]
            else:
                registry["suites"].pop()
            with self.assertRaises(ValueError):
                validate(registry)

    def test_real_git_add_delete_rename_and_missing_base(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            git(root, "init", "-q")
            git(root, "config", "user.name", "Verification")
            git(root, "config", "user.email", "verification@example.invalid")
            (root / "old.txt").write_text("rename me")
            (root / "delete.txt").write_text("delete me")
            git(root, "add", ".")
            git(root, "commit", "-qm", "test: base")
            base = git(root, "rev-parse", "HEAD")
            git(root, "mv", "old.txt", "new.txt")
            (root / "delete.txt").unlink()
            (root / "added.txt").write_text("added")
            git(root, "add", "-A")
            git(root, "commit", "-qm", "test: changes")
            actual = change_paths(root, base, "HEAD")
            self.assertTrue(actual["reliable"])
            self.assertEqual(actual["paths"], ["added.txt", "delete.txt", "new.txt", "old.txt"])
            missing = change_paths(root, "missing", "HEAD")
            self.assertFalse(missing["reliable"])
            self.assertIn("unavailable Git baseline", missing["fallback_reason"])
            non_ancestor = change_paths(root, "HEAD", base)
            self.assertFalse(non_ancestor["reliable"])
            self.assertIn("Git merge-base failed", non_ancestor["fallback_reason"])
            plan = build_plan(self.registry, self.entries, non_ancestor, "dev")
            self.assertEqual(selected(plan), set(self.entries))
            self.assertIn(non_ancestor["fallback_reason"], plan["suites"]["container"]["reasons"])
            empty = change_paths(root, "HEAD", "HEAD")
            self.assertTrue(empty["reliable"])
            self.assertEqual(empty["paths"], [])

    def test_explicit_business_domain_and_unit_paths(self):
        paths = ["backend/tests/unit/features/order/test_order.py",
                 "frontend/tests/unit/features/order/order.test.ts"]
        self.assertEqual(selected(self.plan(paths)), set(self.registry["always"]))
        self.assertEqual(selected(self.plan(["backend/app/features/order/domain/order.py"])), set(self.entries))
