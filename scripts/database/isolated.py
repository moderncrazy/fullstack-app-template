"""Fresh disposable databases in the E2E PostgreSQL container only."""
import os
import re
import shlex
import subprocess
from contextlib import contextmanager
from uuid import uuid4
from pathlib import Path

import psycopg
from psycopg import sql


ROOT = Path(__file__).resolve().parents[2]


def connection_options(address, name):
    host, separator, port = address.rpartition(":")
    if not separator or host != "127.0.0.1" or not port.isdecimal():
        raise ValueError("DB008: verification requires the isolated loopback PostgreSQL port")
    if not os.environ.get("DB_VERIFY_PROJECT", "").startswith("fullstack-verify-"):
        raise ValueError("DB008: verification requires the isolated E2E Compose project")
    return {"host": host, "port": int(port), "dbname": name, "user": "template", "password": "template",
            "connect_timeout": 5, "autocommit": True}


@contextmanager
def isolated_database(address):
    options = connection_options(address, "postgres")
    published = compose_command("port", "db", "5432").strip()
    if address != published:
        raise ValueError("DB008: PostgreSQL port must belong to the isolated Compose project")
    name = "verify_" + uuid4().hex
    with psycopg.connect(**options) as admin:
        admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
        try:
            yield name
        finally:
            admin.execute(sql.SQL("DROP DATABASE {} WITH (FORCE)").format(sql.Identifier(name)))


def compose_command(*args, source=None):
    command = shlex.split(os.environ.get("COMPOSE", "docker compose"))
    project = os.environ["DB_VERIFY_PROJECT"]
    command += ["--env-file", ".env.example", "-p", project, "-f", "compose.yaml",
                "-f", "tests/e2e/compose.yaml", *args]
    result = subprocess.run(command, input=source, text=True, capture_output=True, check=False, cwd=ROOT)
    if result.returncode:
        raise ValueError("DB008: isolated PostgreSQL command failed: " + result.stderr.strip())
    return result.stdout


def compose_exec(*args, source=None):
    return compose_command("exec", "-T", "db", *args, source=source)


def execute(name, source):
    if re.search(r"(?m)^\s*\\", source):
        raise ValueError("DB008: psql meta commands are not allowed in database SQL")
    compose_exec("psql", "-X", "-q", "-v", "ON_ERROR_STOP=1", "-U", "template", "-d", name, source=source)


def structure(name):
    dump = compose_exec("pg_dump", "--schema-only", "-U", "template", "-d", name)
    return normalize_dump(dump)


def normalize_dump(dump):
    """Remove only the matching outer pg_dump guard commands, not SQL body content."""
    lines = dump.splitlines(keepends=True)
    start = next((index for index, line in enumerate(lines)
                  if line.startswith("\\restrict ")), None)
    end = next((index for index, line in enumerate(reversed(lines))
                if line.startswith("\\unrestrict ")), None)
    if start is None or end is None:
        return dump
    last = len(lines) - 1 - end
    key = lines[start].strip().removeprefix("\\restrict ")
    if last <= start or lines[last].strip() != "\\unrestrict " + key:
        return dump
    del lines[last]
    del lines[start]
    return "".join(lines)
