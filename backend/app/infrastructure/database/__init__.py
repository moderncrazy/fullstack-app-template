from collections.abc import Iterator
from contextlib import contextmanager

from psycopg import Connection

from app.infrastructure.database.pool import DatabasePool


@contextmanager
def transaction(database: DatabasePool) -> Iterator[Connection[tuple[object, ...]]]:
    with database.connection() as connection:
        with connection.transaction():
            yield connection
