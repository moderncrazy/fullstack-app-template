from contextlib import contextmanager
from collections.abc import Iterator

import psycopg
from psycopg import Connection

from app.infrastructure.config.models import DatabaseSettings


@contextmanager
def transaction(database: DatabaseSettings) -> Iterator[Connection[tuple[object, ...]]]:
    with psycopg.connect(database.url.get_secret_value(), connect_timeout=database.connect_timeout_seconds) as connection:
        with connection.transaction():
            yield connection
