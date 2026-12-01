"""Regression for default pytest isolation and explicit real-resource selection."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class BackendTestSelection(unittest.TestCase):
    def test_default_and_explicit_resource_collection_are_disjoint(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            shutil.copyfile(ROOT / "backend/pyproject.toml", project / "pyproject.toml")
            tests = project / "tests"
            (tests / "unit").mkdir(parents=True)
            (tests / "integration").mkdir()
            (tests / "unit/test_logic.py").write_text(
                "def test_logic():\n    assert 2 + 3 == 5\n", encoding="utf-8")
            (tests / "integration/test_services.py").write_text(
                "import pytest\n\ndef test_without_resources():\n    assert 4 + 1 == 5\n\n"
                "@pytest.mark.real_resources\ndef test_with_resources():\n    assert 3 + 2 == 5\n",
                encoding="utf-8")
            ordinary = self.collect(project)
            self.assertIn("::test_logic", ordinary)
            self.assertIn("::test_without_resources", ordinary)
            self.assertNotIn("::test_with_resources", ordinary)
            isolated = self.collect(project, "-m", "real_resources")
            self.assertIn("::test_with_resources", isolated)
            self.assertNotIn("::test_logic", isolated)
            self.assertNotIn("::test_without_resources", isolated)

    def collect(self, project, *args):
        command = [str(ROOT / "backend/.venv/bin/python"), "-m", "pytest",
                   "--collect-only", "-q", *args]
        result = subprocess.run(command, cwd=project, text=True, capture_output=True, check=False)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout
