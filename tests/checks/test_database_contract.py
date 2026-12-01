"""Regression contract for centralized DAO structure, types and nullability."""
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = """CREATE TABLE orders (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    amount numeric(18,2) NOT NULL,
    remark text,
    created_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""
VALID = """from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

@dataclass
class OrderRow:
    __tablename__ = "orders"
    id: int
    amount: Decimal
    remark: str | None
    created_at: datetime
"""


class DatabaseContractTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.write("docs/design/database/schema.sql", SCHEMA)
        self.dao = "backend/app/infrastructure/database/dao/orders.py"

    def write(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def check_contract(self):
        return subprocess.run(
            [str(ROOT / "backend/.venv/bin/python"), "-c",
             "from pathlib import Path; import sys; "
             "from scripts.checks import contracts; contracts.ROOT = Path(sys.argv[1]); "
             "contracts.database_contract()", str(self.root)],
            cwd=ROOT, text=True, capture_output=True,
        )

    def assert_rejected(self, code):
        result = self.check_contract()
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn(code, result.stderr)

    def test_centralized_mapping_matches_types_and_nullability(self):
        self.write(self.dao, VALID)
        result = self.check_contract()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_legacy_module_dao_location_is_rejected(self):
        self.write("backend/app/features/order/repositories/models.py", VALID)
        self.assert_rejected("DB005")

    def test_decimal_cannot_map_to_float(self):
        self.write(self.dao, VALID.replace("amount: Decimal", "amount: float"))
        self.assert_rejected("DB006")

    def test_nullable_column_requires_optional_annotation(self):
        self.write(self.dao, VALID.replace("remark: str | None", "remark: str"))
        self.assert_rejected("DB007")

    def test_primary_key_is_implicitly_not_null(self):
        self.write(self.dao, VALID.replace("id: int", "id: int | None"))
        self.assert_rejected("DB007")

    def test_missing_field_still_rejected(self):
        self.write(self.dao, VALID.replace("    remark: str | None\n", ""))
        self.assert_rejected("DB003")

    def test_duplicate_table_dao_still_rejected(self):
        self.write(self.dao, VALID)
        self.write("backend/app/infrastructure/database/dao/duplicate.py", VALID)
        self.assert_rejected("DB002")

    def test_aliases_and_table_level_primary_key(self):
        source = SCHEMA.replace("id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY", "id bigint")
        source = source.replace("CURRENT_TIMESTAMP\n);", "CURRENT_TIMESTAMP, PRIMARY KEY (id)\n);")
        self.write("docs/design/database/schema.sql", source)
        model = VALID.replace("from decimal import Decimal", "from decimal import Decimal as Money\nfrom typing import Optional")
        self.write(self.dao, model.replace("amount: Decimal", "amount: Money").replace("remark: str | None", "remark: Optional[str]"))
        result = self.check_contract()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_extra_field_is_rejected(self):
        self.write(self.dao, VALID + "    extra: str\n")
        self.assert_rejected("DB003")

    def test_unknown_sql_type_is_rejected(self):
        self.write("docs/design/database/schema.sql", SCHEMA.replace("numeric(18,2)", "unmapped_type"))
        self.write(self.dao, VALID)
        self.assert_rejected("DB006")

    def test_target_schema_rejects_data_insert(self):
        self.write("docs/design/database/schema.sql", SCHEMA + "INSERT INTO orders(amount) VALUES (1);")
        self.write(self.dao, VALID)
        self.assert_rejected("DB004")

    def test_schema_cannot_hide_tables_in_create_schema(self):
        self.write("docs/design/database/schema.sql", SCHEMA + "CREATE SCHEMA hidden CREATE TABLE hidden.extra (id int);")
        self.write(self.dao, VALID)
        self.assert_rejected("DB004")

    def test_structural_alter_still_rejected(self):
        self.write("docs/design/database/schema.sql", SCHEMA + "ALTER TABLE orders ADD COLUMN hidden int;")
        self.write(self.dao, VALID)
        self.assert_rejected("DB004")

    def test_explicit_nonpublic_table_is_supported(self):
        self.write("docs/design/database/schema.sql", "CREATE SCHEMA sales;\n" + SCHEMA.replace("CREATE TABLE orders", "CREATE TABLE sales.orders"))
        self.write(self.dao, VALID.replace('"orders"', '"sales.orders"'))
        result = self.check_contract()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_target_schema_rejects_non_ddl(self):
        self.write(self.dao, VALID)
        for statement in (
            "UPDATE orders SET amount = 1;",
            "DELETE FROM orders;",
            "TRUNCATE orders;",
            "SELECT 1;",
            "COPY orders TO STDOUT;",
            "CALL initialize_data();",
            "MERGE INTO orders USING orders AS source ON orders.id = source.id WHEN MATCHED THEN DO NOTHING;",
        ):
            with self.subTest(statement=statement):
                self.write("docs/design/database/schema.sql", SCHEMA + statement)
                self.assert_rejected("DB004")

    def test_implicit_schema_redirection_is_rejected(self):
        source = "CREATE SCHEMA hidden; SET search_path TO hidden;\n" + SCHEMA
        self.write("docs/design/database/schema.sql", source)
        self.write(self.dao, VALID)
        self.assert_rejected("DB004")

    def test_drop_schema_cannot_remove_declared_tables(self):
        self.write("docs/design/database/schema.sql", SCHEMA + "DROP SCHEMA public CASCADE;")
        self.write(self.dao, VALID)
        self.assert_rejected("DB004")
