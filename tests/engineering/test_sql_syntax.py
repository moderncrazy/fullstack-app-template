import tempfile
import unittest
from pathlib import Path

from scripts.checks.contracts import check_sql_syntax


class DatabaseSyntaxTests(unittest.TestCase):
    def test_sql_syntax_does_not_require_an_existing_database(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            seed = root / "docs/design/database/seed.sql"
            seed.parent.mkdir(parents=True)
            seed.write_text("INSERT INTO unavailable_table VALUES (1);")
            check_sql_syntax(root)

    def test_invalid_task_rollback_reports_the_file(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            rollback = root / "development/tasks/task/database-rollback.sql"
            rollback.parent.mkdir(parents=True)
            rollback.write_text("SELECT FROM ;")
            with self.assertRaisesRegex(ValueError, "database-rollback.sql: invalid PostgreSQL syntax"):
                check_sql_syntax(root)
