"""Fresh disposable databases in the E2E PostgreSQL container only."""
import os
import re
import shlex
import subprocess
from contextlib import contextmanager
from uuid import uuid4

import psycopg
from psycopg import sql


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
    name = "verify_" + uuid4().hex
    with psycopg.connect(**connection_options(address, "postgres")) as admin:
        admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
        try:
            yield name
        finally:
            admin.execute(sql.SQL("DROP DATABASE {} WITH (FORCE)").format(sql.Identifier(name)))


def compose_exec(*args, source=None):
    command = shlex.split(os.environ.get("COMPOSE", "docker compose"))
    project = os.environ["DB_VERIFY_PROJECT"]
    command += ["--env-file", ".env.example", "-p", project, "-f", "compose.yaml",
                "-f", "tests/e2e/compose.yaml", "exec", "-T", "db", *args]
    result = subprocess.run(command, input=source, text=True, capture_output=True, check=False)
    if result.returncode:
        raise ValueError("DB008: isolated PostgreSQL command failed: " + result.stderr.strip())
    return result.stdout


def execute(name, source):
    if re.search(r"(?m)^\s*\\", source):
        raise ValueError("DB008: psql meta commands are not allowed in database SQL")
    compose_exec("psql", "-X", "-q", "-v", "ON_ERROR_STOP=1", "-U", "template", "-d", name, source=source)


def structure(name):
    dump = compose_exec("pg_dump", "--schema-only", "-U", "template", "-d", name)
    # pg_dump versions may emit random security guard keys. Ignore only these and blank lines.
    return "\n".join(line for line in dump.splitlines()
                     if line.strip() and not line.startswith(("\\restrict ", "\\unrestrict ")))
