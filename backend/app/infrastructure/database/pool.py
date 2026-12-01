"""Application-scoped synchronous PostgreSQL pool, opened by the lifespan."""
from psycopg import Connection
from psycopg_pool import ConnectionPool

from app.infrastructure.config.models import DatabaseSettings

type DatabasePool = ConnectionPool[Connection[tuple[object, ...]]]


def create_pool(settings: DatabaseSettings) -> DatabasePool:
    return ConnectionPool(
        conninfo=settings.url.get_secret_value(),
        kwargs={"connect_timeout": settings.connect_timeout_seconds},
        min_size=settings.pool_min_size,
        max_size=settings.pool_max_size,
        timeout=settings.pool_timeout_seconds,
        open=False,
        check=ConnectionPool.check_connection,
    )
