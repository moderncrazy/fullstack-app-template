import tempfile
import unittest
from pathlib import Path

from scripts.api.error_history import historical_issues
from scripts.api.errors import RegisteredError
from scripts.wiki.git_context import git


class ErrorHistoryTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        git(self.root, "init", "-q")
        git(self.root, "config", "user.email", "fixture@example.invalid")
        git(self.root, "config", "user.name", "Fixture")
        self.path = self.root / "backend/app/infrastructure/errors/definitions.py"
        self.path.parent.mkdir(parents=True)
        self.path.write_text('FIRST = ErrorDefinition(100020, "FIRST", 500, "first")\n')
        self.commit("allocate")

    def commit(self, message):
        git(self.root, "add", ".")
        git(self.root, "commit", "-qm", message)
        return git(self.root, "rev-parse", "HEAD").strip()

    def test_removed_code_cannot_be_reused(self):
        self.path.write_text("")
        base = self.commit("retire")
        result = list(historical_issues(self.root, base, [
            RegisteredError(100020, "NEW", 500, "system", str(self.path), 1)]))
        self.assertIn("API012", {issue.rule for issue in result})

    def test_retained_code_and_type_are_stable(self):
        base = git(self.root, "rev-parse", "HEAD").strip()
        entries = [RegisteredError(100020, "FIRST", 503, "system", str(self.path), 1)]
        self.assertEqual(list(historical_issues(self.root, base, entries)), [])
        entries = [RegisteredError(100020, "OTHER", 503, "system", str(self.path), 1)]
        self.assertTrue(list(historical_issues(self.root, base, entries)))
