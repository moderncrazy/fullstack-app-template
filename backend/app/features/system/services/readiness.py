import psycopg

from psycopg_pool import ConnectionPool

from app.features.system.repositories.postgres import ping_database
from app.infrastructure.database import transaction


class DatabaseUnavailable(Exception):
    """The readiness query did not succeed."""


def database_ready(database: object) -> None:
    if not isinstance(database, ConnectionPool):
        raise RuntimeError("application database pool unavailable")
    try:
        with transaction(database) as connection:
            if not ping_database(connection):
                raise DatabaseUnavailable()
    except psycopg.Error as exc:
        raise DatabaseUnavailable() from exc
