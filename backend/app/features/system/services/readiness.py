import psycopg

from app.features.system.repositories.postgres import ping_database
from app.infrastructure.database import transaction


class DatabaseUnavailable(Exception):
    """The readiness query did not succeed."""


def database_ready(database_url: str) -> None:
    try:
        with transaction(database_url) as connection:
            if not ping_database(connection):
                raise DatabaseUnavailable()
    except psycopg.Error as exc:
        raise DatabaseUnavailable() from exc
