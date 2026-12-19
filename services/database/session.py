"""SQLAlchemy engine and session factory.

Engine construction is lazy with respect to database connectivity.
No network connection is attempted during module import.
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from services.database.config import get_database_url


def create_database_engine(url=None, **overrides):
    """Construct an engine. This does not itself connect to PostgreSQL."""

    database_url = url or get_database_url()

    if database_url is None:
        raise RuntimeError(
            "PostgreSQL is not configured. Set DATABASE_URL or PG* variables."
        )

    options = {
        "pool_pre_ping": True,
        "pool_size": 5,
        "max_overflow": 5,
        "pool_recycle": 1800,
    }
    options.update(overrides)

    return create_engine(database_url, **options)


def create_session_factory(engine):
    """Return a session factory with explicit transaction boundaries."""

    return sessionmaker(
        bind=engine,
        autoflush=False,
        expire_on_commit=False,
    )
