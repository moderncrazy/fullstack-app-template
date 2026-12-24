"""Exercise the optional CLI gate with the project's actual Makefile."""

import subprocess
import tempfile
import unittest
from pathlib import Path

MAKEFILE = Path(__file__).resolve().parents[2] / "Makefile"


class IterationCliTests(unittest.TestCase):
    def run_gate(self, source=None, *, present=True):
        with tempfile.TemporaryDirectory() as workspace:
            root = Path(workspace)
            if present:
                tests = root / "tests" / "cli"
                tests.mkdir(parents=True)
                if source:
                    (tests / "test_command.py").write_text(source, encoding="utf-8")
            return subprocess.run(
                ["make", "-f", str(MAKEFILE), "test-cli"],
                cwd=root, capture_output=True, text=True, check=False,
            )

    def test_projects_without_cli_suite(self):
        self.assertEqual(self.run_gate(present=False).returncode, 0)

    def test_empty_suite_blocks(self):
        self.assertNotEqual(self.run_gate().returncode, 0)

    def test_failure_blocks(self):
        result = self.run_gate("import unittest\nclass TestCli(unittest.TestCase):\n def test_cli(self): self.fail('broken')\n")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("broken", result.stderr)

    def test_passing_suite_is_executed(self):
        result = self.run_gate("import unittest\nclass TestCli(unittest.TestCase):\n def test_cli(self): self.assertEqual(1, 1)\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Ran 1 test", result.stderr)
