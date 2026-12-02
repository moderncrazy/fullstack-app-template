"""Deterministic selection and actual credential scan of the staged index."""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts.checks.run import BACKEND, COMMANDS, FRONTEND
from scripts.ci.impact import selected_hook_tasks


def select(*paths):
    return selected_hook_tasks(paths, COMMANDS, BACKEND, FRONTEND)


class HookImpactTests(unittest.TestCase):
    def test_document_and_mixed_selection(self):
        self.assertEqual(select("README.md"), {"docs"})
        selected = select("backend/app/shared/new.py", "README.md")
        self.assertIn("backend-tests", selected)
        self.assertIn("docs", selected)
        self.assertNotIn("frontend-tests", selected)

    def test_engineering_and_lock_selection(self):
        for path in ("compose.yaml", "frontend/Dockerfile", "backend/uv.lock"):
            with self.subTest(path=path):
                self.assertIn("engineering-static", select(path))
                self.assertIn("toolchain", select(path))
        self.assertIn("dependency-lock", select("backend/uv.lock"))
        self.assertNotIn("backend-tests", select("compose.yaml"))

    def test_unknown_path_is_conservative(self):
        self.assertEqual(select("unclassified.file"), set(COMMANDS) - {"checker-tests"})

    def test_real_staged_secret_scan(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            fixture = root / "fixture.txt"
            # A deliberately synthetic GitHub-shaped token; no real credential.
            fixture.write_text("token = " + "gh" + "p_" + "0123456789abcdefghijklmnopqrstuvwxyz\n")
            subprocess.run(["git", "add", "fixture.txt"], cwd=root, check=True)
            fixture.write_text("safe unstaged content\n")
            result = subprocess.run(["gitleaks", "git", "--staged", "--redact=100", "--no-banner", "."],
                                    cwd=root, capture_output=True, text=True)
            self.assertEqual(result.returncode, 1, result.stderr)
            subprocess.run(["git", "add", "fixture.txt"], cwd=root, check=True)
            result = subprocess.run(["gitleaks", "git", "--staged", "--redact=100", "--no-banner", "."],
                                    cwd=root, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
