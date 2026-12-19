"""Safe PostgreSQL connection configuration.

Reads secrets from environment variables without printing them.
No connection is opened by importing this module.
"""

import os
from sqlalchemy.engine import URL, make_url


def get_database_url():
    """Return a SQLAlchemy URL, or None if configuration is incomplete."""

    raw_url = os.getenv("DATABASE_URL", "").strip()

    if raw_url:
        url = make_url(raw_url)

        # Normalize common PostgreSQL URL formats to Psycopg 3.
        if url.drivername in ("postgres", "postgresql"):
            url = url.set(drivername="postgresql+psycopg")

        if url.drivername not in (
            "postgresql+psycopg",
            "postgresql+psycopg2",
        ):
            raise ValueError("DATABASE_URL must use PostgreSQL.")

        if not url.host or not url.database or not url.username:
            raise ValueError("DATABASE_URL is incomplete.")

        return url

    host = os.getenv("PGHOST")
    database = os.getenv("PGDATABASE")
    username = os.getenv("PGUSER")
    password = os.getenv("PGPASSWORD")
    port = os.getenv("PGPORT", "5432")

    if not all([host, database, username, password]):
        return None

    return URL.create(
        drivername="postgresql+psycopg",
        username=username,
        password=password,
        host=host,
        port=int(port),
        database=database,
    )
