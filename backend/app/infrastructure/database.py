from contextlib import contextmanager
from collections.abc import Iterator

import psycopg
from psycopg import Connection


@contextmanager
def transaction(database_url: str) -> Iterator[Connection]:
    with psycopg.connect(database_url, connect_timeout=2) as connection:
        with connection.transaction():
            yield connection
