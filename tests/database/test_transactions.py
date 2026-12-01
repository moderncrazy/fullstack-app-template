"""Real PostgreSQL acceptance of the public connection pool and transaction boundary."""
import os
import sys
import unittest
from pathlib import Path

from scripts.database.isolated import connection_options, isolated_database

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))

from app.core.config import Settings
from app.infrastructure.database import transaction
from app.infrastructure.database.pool import create_pool


class TransactionTests(unittest.TestCase):
    def test_commit_rollback_and_connection_reuse(self):
        address = os.environ["DB_VERIFY_PORT"]
        with isolated_database(address) as name:
            connection_options(address, name)
            url = "postgresql://template:template@" + address + "/" + name
            settings = Settings.load(environ={"DATABASE_URL": url, "TELEMETRY_ENABLED": "false"}).database
            settings = settings.model_copy(update={"pool_min_size": 0, "pool_max_size": 1})
            pool = create_pool(settings)
            pool.open(wait=False)
            try:
                self.exercise_transaction(pool)
            finally:
                pool.close()
            self.assertTrue(pool.closed)

    def exercise_transaction(self, pool):
        with transaction(pool) as connection:
            connection.execute("CREATE TABLE txn_fixture (id integer PRIMARY KEY)")
            connection.execute("INSERT INTO txn_fixture VALUES (1)")
            pid = connection.info.backend_pid
        with self.assertRaisesRegex(ValueError, "fixture rollback"):
            with transaction(pool) as connection:
                connection.execute("INSERT INTO txn_fixture VALUES (2)")
                connection.execute("INSERT INTO txn_fixture VALUES (3)")
                raise ValueError("fixture rollback")
        with transaction(pool) as connection:
            self.assertEqual(connection.info.backend_pid, pid)
            self.assertEqual(connection.execute("SELECT id FROM txn_fixture ORDER BY id").fetchall(), [(1,)])
            connection.execute("INSERT INTO txn_fixture VALUES (4)")
        with transaction(pool) as connection:
            self.assertEqual(connection.execute("SELECT id FROM txn_fixture ORDER BY id").fetchall(), [(1,), (4,)])
