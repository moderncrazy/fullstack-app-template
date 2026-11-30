from dataclasses import dataclass
from datetime import datetime

from psycopg import Connection


@dataclass(frozen=True)
class ServiceMetadataRow:
    __tablename__ = "service_metadata"

    id: int
    created_at: datetime


def ping_database(connection: Connection[tuple[object, ...]]) -> bool:
    row = connection.execute("SELECT %s::integer", (1,)).fetchone()
    return row == (1,)
