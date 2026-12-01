"""Git change selection regressions: only current database task artifacts."""
import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts.database.task_changes import current_changes


class TaskChangeTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.git("init", "-q")
        self.git("config", "user.name", "Fixture")
        self.git("config", "user.email", "fixture@example.invalid")
        self.write("docs/design/database/schema.sql", "CREATE TABLE sample (id int);")
        self.write("development/tasks/old/database-change.sql", "SELECT 1;")
        self.git("add", ".")
        self.git("commit", "-qm", "fixture baseline")
        self.base = self.git("rev-parse", "HEAD").strip()

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.root), *args], text=True)

    def write(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)

    def test_current_task_only_and_explicit_baseline(self):
        task = "development/tasks/current"
        self.write(task + "/spec.md", "# Fixture\nDatabase baseline: " + self.base + "\n")
        self.write(task + "/database-change.sql", "ALTER TABLE sample ADD COLUMN label text;")
        self.write("docs/design/database/schema.sql", "CREATE TABLE sample (id int, label text);")
        result = current_changes(self.root, self.base)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].baseline, self.base)
        self.assertEqual(result[0].change, self.root / task / "database-change.sql")
        self.assertIsNone(result[0].rollback)

    def test_schema_change_requires_current_change_file(self):
        self.write("docs/design/database/schema.sql", "CREATE TABLE sample (id int, label text);")
        with self.assertRaisesRegex(ValueError, "database-change.sql"):
            current_changes(self.root, self.base)

    def test_unchanged_schema_does_not_replay_history(self):
        self.assertEqual(current_changes(self.root, self.base), [])
