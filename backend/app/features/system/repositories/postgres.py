from psycopg import Connection


def ping_database(connection: Connection[tuple[object, ...]]) -> bool:
    row = connection.execute("SELECT %s::integer", (1,)).fetchone()
    return row == (1,)
