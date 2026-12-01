"""Fresh target-schema databases for real-resource integration tests."""
import os
from pathlib import Path

import pytest

from scripts.database.isolated import execute, isolated_database

ROOT = Path(__file__).resolve().parents[3]


@pytest.fixture
def isolated_database_url():
    address = os.environ["DB_VERIFY_PORT"]
    with isolated_database(address) as name:
        execute(name, (ROOT / "docs/design/database/schema.sql").read_text(encoding="utf-8"))
        yield "postgresql://template:template@" + address + "/" + name
