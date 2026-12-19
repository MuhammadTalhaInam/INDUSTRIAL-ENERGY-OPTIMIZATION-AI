"""Alembic environment with secure Google Colab Secrets support."""

import os

from alembic import context
from sqlalchemy.engine import make_url

from services.database.base import Base
import services.database.models
from services.database.config import get_database_url
from services.database.session import create_database_engine

config = context.config
target_metadata = Base.metadata


def get_runtime_database_url():
    """Resolve credentials from Colab Secrets first, then environment."""

    raw_url = None

    try:
        from google.colab import userdata
        raw_url = userdata.get("DATABASE_URL")
    except Exception:
        raw_url = os.environ.get("DATABASE_URL")

    if raw_url:
        url = make_url(raw_url.strip())

        if url.drivername in ("postgres", "postgresql"):
            url = url.set(drivername="postgresql+psycopg")

        if url.get_backend_name() != "postgresql":
            raise RuntimeError("DATABASE_URL must target PostgreSQL.")

        return url

    # Preserve existing project configuration fallback.
    url = get_database_url()

    if url is None:
        raise RuntimeError(
            "PostgreSQL is not configured. Set DATABASE_URL securely."
        )

    return url


def run_migrations_offline():
    """Generate SQL without connecting or changing the database."""

    url = get_runtime_database_url()

    context.configure(
        url=url.render_as_string(hide_password=False),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        compare_server_default=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    """Connect using the resolved runtime URL."""

    url = get_runtime_database_url()
    engine = create_database_engine(url=url)

    try:
        with engine.connect() as connection:
            context.configure(
                connection=connection,
                target_metadata=target_metadata,
                compare_type=True,
                compare_server_default=True,
            )

            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
