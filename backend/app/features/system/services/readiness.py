import psycopg

from app.infrastructure.config.models import DatabaseSettings

from app.features.system.repositories.postgres import ping_database
from app.infrastructure.database import transaction


class DatabaseUnavailable(Exception):
    """The readiness query did not succeed."""


def database_ready(database: DatabaseSettings) -> None:
    try:
        with transaction(database) as connection:
            if not ping_database(connection):
                raise DatabaseUnavailable()
    except psycopg.Error as exc:
        raise DatabaseUnavailable() from exc
