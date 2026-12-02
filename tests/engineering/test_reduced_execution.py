"""Real reduced CI and Hook runs in a disposable detached Git worktree."""
import json
import os
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

from scripts.ci.suite_registry import ROOT

MANDATORY = {"quality", "application", "credentials"}


def clean_environment():
    prefixes = ("GIT_", "GITHUB_", "WIKI_", "IMPACT_", "CI_")
    return {key: value for key, value in os.environ.items()
            if not key.startswith(prefixes) and key not in {"CI", "GITLAB_CI", "SECURITY_BASE"}}


class ReducedExecutionTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="impact-real-")
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.worktree = self.directory / "checkout"
        self.environment = clean_environment()
        self.base = self.git(ROOT, "rev-parse", "HEAD").stdout.strip()
        self.git(ROOT, "worktree", "add", "--detach", str(self.worktree), self.base)
        self.addCleanup(self.remove_worktree)
        for name in ("backend/.venv", "frontend/node_modules"):
            (self.worktree / name).symlink_to((ROOT / name).resolve(), target_is_directory=True)

    def git(self, root, *args):
        result = subprocess.run(["git", *args], cwd=root, env=self.environment,
                                capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result

    def remove_worktree(self):
        # Only the disposable fixture created by this test is removed.
        self.git(ROOT, "worktree", "remove", "--force", str(self.worktree))

    def commit(self, name, message):
        self.git(self.worktree, "add", name)
        started = time.monotonic()
        result = self.git(self.worktree, "-c", "core.hooksPath=.githooks",
                          "-c", "user.name=Verification", "-c", "user.email=verification@example.invalid",
                          "commit", "-m", message)
        elapsed = round(time.monotonic() - started, 3)
        print("Reduced fixture Hook seconds: " + str(elapsed), flush=True)
        return result.stderr

    def reduced_ci(self, base, label):
        evidence = self.directory / label
        env = dict(self.environment, CI="true", IMPACT_STAGE="dev", IMPACT_BASE=base,
                   WIKI_BASE=base, CI_EVIDENCE_DIR=str(evidence))
        started = time.monotonic()
        result = subprocess.run(["make", "ci"], cwd=self.worktree, env=env,
                                capture_output=True, text=True, check=False)
        elapsed = round(time.monotonic() - started, 3)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        executed = set()
        skipped = set()
        for path in evidence.glob("*.json"):
            report = json.loads(path.read_text())
            for suite, item in report["suites"].items():
                if item["status"] == "executed":
                    self.assertEqual(item["exit_code"], 0)
                    executed.add(suite)
                elif item["status"] == "skipped":
                    self.assertTrue(item["reasons"])
                    skipped.add(suite)
        self.assertEqual(executed, MANDATORY)
        self.assertTrue({"checkers", "dependency-audit", "container", "logging"} <= skipped)
        print("Reduced fixture " + label + " CI seconds: " + str(elapsed), flush=True)
        return result.stdout

    def test_real_document_extensions_and_business_source_changes(self):
        readme = self.worktree / "README.md"
        readme.write_text(readme.read_text() + "\n<!-- Isolated impact regression fixture -->\n")
        custom = self.worktree / "abc"
        custom.mkdir()
        (custom / "notes.md").write_text("No heading.\n[Personal note](missing.md)\n")
        docs = self.worktree / "docs/abc"
        docs.mkdir()
        (docs / "notes.md").write_text("No heading.\n[Personal note](missing.md)\n")
        self.git(self.worktree, "add", "docs/abc")
        (custom / "install.sh").write_text("#!/bin/sh\necho fixture\n")
        self.git(self.worktree, "add", "abc")
        log = self.commit("README.md", "docs: isolated extension regression")
        self.assertIn("[checks] docs", log)
        self.assertNotIn("[checks] backend-tests", log)
        self.reduced_ci(self.base, "documentation")
        base = self.git(self.worktree, "rev-parse", "HEAD").stdout.strip()
        self.create_business_source()
        name = "backend/tests/unit/features/fixture/test_order.py"
        path = self.worktree / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("from app.features.fixture.domain.order import subtotal\n\n"
                        "def test_subtotal():\n    assert subtotal(3, 7) == 21\n")
        log = self.commit(name, "test: isolated business unit regression")
        self.assertIn("[checks] backend-tests", log)
        result = self.reduced_ci(base, "business-unit")
        self.assertIn("1 passed", result)

    def create_business_source(self):
        feature = self.worktree / "backend/app/features/fixture"
        domain = feature / "domain"
        domain.mkdir(parents=True)
        (feature / "__init__.py").write_text("")
        (domain / "__init__.py").write_text("")
        (domain / "order.py").write_text("def subtotal(quantity: int, price: int) -> int:\n    return quantity * price\n")
        mapping = self.worktree / "docs/requirements/module-map.yaml"
        mapping.write_text(mapping.read_text().replace("frontend:", "  fixture:\n    technical: Isolated synthetic regression fixture.\nfrontend:"))
        self.git(self.worktree, "add", "backend/app/features/fixture", "docs/requirements/module-map.yaml")
