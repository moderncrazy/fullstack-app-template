"""Verify actual schema, repeatable seed and task SQL in disposable PostgreSQL."""
import difflib
import os
from pathlib import Path

import psycopg
from psycopg import sql
from pglast import ast as ddl, parse_sql

from scripts.database.isolated import connection_options, execute, isolated_database, structure
from scripts.database.task_changes import SCHEMA, comparison_base, current_changes, git


def equal_structure(actual, expected, label):
    left = structure(actual)
    right = structure(expected)
    if left != right:
        differences = "\n".join(difflib.unified_diff(right.splitlines(), left.splitlines(),
                                                     fromfile="expected", tofile="actual", lineterm=""))
        raise ValueError(f"DB008: {label} structure differs:\n{differences}")


def verify_change(address, base, target, change, rollback):
    with isolated_database(address) as actual, isolated_database(address) as expected:
        execute(actual, base)
        execute(expected, target)
        execute(actual, change)
        equal_structure(actual, expected, "increment")
        if rollback is not None:
            with isolated_database(address) as original:
                execute(original, base)
                execute(actual, rollback)
                equal_structure(actual, original, "rollback")


def seed_statements(source):
    allowed = (ddl.InsertStmt, ddl.UpdateStmt, ddl.DeleteStmt, ddl.SelectStmt, ddl.TransactionStmt)
    for entry in parse_sql(source):
        if not isinstance(entry.stmt, allowed):
            raise ValueError("DB008: seed must contain only initialization DML")


def rows_snapshot(address, name):
    tables = {}
    query = """
    SELECT n.nspname, c.relname
    FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
    WHERE c.relkind IN ('r', 'p') AND n.nspname NOT IN ('pg_catalog', 'information_schema')
      AND n.nspname NOT LIKE 'pg_toast%'
    ORDER BY n.nspname, c.relname
    """
    with psycopg.connect(**connection_options(address, name)) as conn:
        for schema, table in conn.execute(query).fetchall():
            statement = sql.SQL("SELECT to_jsonb(t)::text FROM {} t ORDER BY 1").format(sql.Identifier(schema, table))
            tables[(schema, table)] = conn.execute(statement).fetchall()
    return tables


def verify_seed(address, schema, seed):
    seed_statements(seed)
    with isolated_database(address) as name:
        execute(name, schema)
        original = structure(name)
        execute(name, seed)
        first = rows_snapshot(address, name)
        execute(name, seed)
        if structure(name) != original or rows_snapshot(address, name) != first:
            raise ValueError("DB008: seed changes structure or is not safely repeatable")


def verify_repository(root, address):
    target = (root / SCHEMA).read_text(encoding="utf-8")
    with isolated_database(address) as name:
        execute(name, target)
    seed = root / "docs/design/database/seed.sql"
    if seed.is_file():
        verify_seed(address, target, seed.read_text(encoding="utf-8"))
    for task in current_changes(root, comparison_base(root)):
        baseline = git(root, "show", task.baseline + ":" + SCHEMA)
        rollback = None
        if task.rollback is not None:
            rollback = task.rollback.read_text(encoding="utf-8")
        verify_change(address, baseline, target, task.change.read_text(encoding="utf-8"), rollback)
        print("Verified isolated database change:", task.change.relative_to(root))
    print("Verified target database initialization and applicable task SQL")


if __name__ == "__main__":
    verify_repository(Path.cwd(), os.environ["DB_VERIFY_PORT"])
