"""Execute database verification regressions only inside the isolated E2E database."""
import os
import tempfile
import unittest
from pathlib import Path

from scripts.database.verification import verify_change, verify_seed

BASE = """
CREATE TABLE fixture_rows (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    label text NOT NULL
);
COMMENT ON TABLE fixture_rows IS 'fixture';
"""
TARGET = BASE + """
ALTER TABLE fixture_rows ADD COLUMN amount numeric(12,2);
COMMENT ON COLUMN fixture_rows.amount IS 'amount';
CREATE INDEX idx_fixture_rows_amount ON fixture_rows(amount);
"""
CHANGE = """
ALTER TABLE fixture_rows ADD COLUMN amount numeric(12,2);
COMMENT ON COLUMN fixture_rows.amount IS 'amount';
CREATE INDEX idx_fixture_rows_amount ON fixture_rows(amount);
"""
ROLLBACK = "ALTER TABLE fixture_rows DROP COLUMN amount;"


class DatabaseVerificationTests(unittest.TestCase):
    def setUp(self):
        self.address = os.environ["DB_VERIFY_PORT"]
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)

    def test_increment_and_rollback_match_actual_database_structure(self):
        verify_change(self.address, BASE, TARGET, CHANGE, ROLLBACK)

    def test_wrong_column_precision_rejected(self):
        with self.assertRaisesRegex(ValueError, "structure"):
            verify_change(self.address, BASE, TARGET, CHANGE.replace("12,2", "10,2"), None)

    def test_missing_index_rejected(self):
        with self.assertRaisesRegex(ValueError, "structure"):
            verify_change(self.address, BASE, TARGET,
                          CHANGE.replace("CREATE INDEX idx_fixture_rows_amount ON fixture_rows(amount);", ""), None)

    def test_incomplete_rollback_rejected(self):
        with self.assertRaisesRegex(ValueError, "rollback"):
            verify_change(self.address, BASE, TARGET, CHANGE, "DROP INDEX idx_fixture_rows_amount;")

    def test_rollback_optional(self):
        verify_change(self.address, BASE, TARGET, CHANGE, None)

    def test_seed_repeat_is_stable(self):
        seed = "INSERT INTO fixture_rows (label) SELECT 'initial' WHERE NOT EXISTS (SELECT 1 FROM fixture_rows);"
        verify_seed(self.address, BASE, seed)

    def test_nonrepeatable_seed_rejected(self):
        with self.assertRaisesRegex(ValueError, "seed"):
            verify_seed(self.address, BASE, "INSERT INTO fixture_rows(label) VALUES ('duplicate');")

    def test_seed_cannot_modify_structure(self):
        with self.assertRaisesRegex(ValueError, "seed"):
            verify_seed(self.address, BASE, "CREATE TABLE unexpected_seed_table (id int);")

    def test_multiline_comment_content_is_not_normalized_away(self):
        target = BASE + "COMMENT ON TABLE fixture_rows IS 'first\n\nsecond';"
        change = "COMMENT ON TABLE fixture_rows IS 'first\nsecond';"
        with self.assertRaisesRegex(ValueError, "structure"):
            verify_change(self.address, BASE, target, change, None)


if __name__ == "__main__":
    unittest.main()
