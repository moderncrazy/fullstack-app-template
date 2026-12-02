import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from scripts.checks.contracts import schema_tables


pytestmark = [pytest.mark.engineering, pytest.mark.eng_database]


@pytest.mark.parametrize("extra", [
    "ALTER TABLE orders ADD COLUMN status text;",
    "ALTER TABLE orders DROP COLUMN id;",
    "ALTER TABLE orders RENAME COLUMN id TO old_id;",
    "ALTER TABLE orders RENAME TO archived_orders;",
    "ALTER TABLE orders SET SCHEMA public;",
    "DROP TABLE orders;",
    "CREATE TABLE copy AS SELECT * FROM orders;",
    "CREATE TABLE child () INHERITS (orders);",
    "CREATE TABLE child (LIKE orders);",
])
def test_schema_rejects_implicit_or_changed_table_definitions(tmp_path, extra) -> None:
    path = tmp_path / "schema.sql"
    path.write_text("CREATE TABLE orders (id bigint PRIMARY KEY);" + extra)
    with pytest.raises(ValueError, match="DB004"):
        schema_tables(path)


def test_final_fields_are_explicit_and_constraints_can_be_added(tmp_path) -> None:
    path = tmp_path / "schema.sql"
    path.write_text("CREATE TABLE orders (id bigint, status text); ALTER TABLE orders ADD CONSTRAINT orders_pk PRIMARY KEY (id);")
    assert schema_tables(path) == {"orders": {"id": 1, "status": 1}}
