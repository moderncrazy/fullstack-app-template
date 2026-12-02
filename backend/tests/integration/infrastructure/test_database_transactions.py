"""Real PostgreSQL acceptance of the public pool and transaction boundary."""
import pytest

from app.core.config import Settings
from app.infrastructure.database import transaction
from app.infrastructure.database.pool import create_pool

pytestmark = [pytest.mark.real_resources, pytest.mark.engineering, pytest.mark.eng_database_real]


def test_commit_rollback_and_connection_reuse(isolated_database_url):
    settings = Settings.load(environ={
        "DATABASE_URL": isolated_database_url, "TELEMETRY_ENABLED": "false",
    }).database
    settings = settings.model_copy(update={"pool_min_size": 0, "pool_max_size": 1})
    pool = create_pool(settings)
    pool.open(wait=False)
    try:
        exercise_transaction(pool)
    finally:
        pool.close()
    assert pool.closed


def exercise_transaction(pool):
    with transaction(pool) as connection:
        connection.execute("CREATE TABLE txn_fixture (id integer PRIMARY KEY)")
        connection.execute("INSERT INTO txn_fixture VALUES (1)")
        pid = connection.info.backend_pid
    with pytest.raises(ValueError, match="fixture rollback"):
        with transaction(pool) as connection:
            connection.execute("INSERT INTO txn_fixture VALUES (2)")
            connection.execute("INSERT INTO txn_fixture VALUES (3)")
            raise ValueError("fixture rollback")
    with transaction(pool) as connection:
        assert connection.info.backend_pid == pid
        assert connection.execute("SELECT id FROM txn_fixture ORDER BY id").fetchall() == [(1,)]
        connection.execute("INSERT INTO txn_fixture VALUES (4)")
    with transaction(pool) as connection:
        assert connection.execute("SELECT id FROM txn_fixture ORDER BY id").fetchall() == [(1,), (4,)]
