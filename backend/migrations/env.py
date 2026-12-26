"""Alembic environment. The database URL always comes from application settings."""

from alembic import context
from sqlalchemy import create_engine, pool

import app.models  # noqa: F401  registers every table
from app.core.config import get_settings
from app.core.database import Base

target_metadata = Base.metadata
OPTIONS = {"target_metadata": target_metadata, "compare_type": True, "compare_server_default": False}


def run_offline() -> None:
    context.configure(
        url=get_settings().database_url, literal_binds=True, dialect_opts={"paramstyle": "named"}, **OPTIONS
    )
    with context.begin_transaction():
        context.run_migrations()


def run_online() -> None:
    engine = create_engine(
        get_settings().database_url, poolclass=pool.NullPool, connect_args={"prepare_threshold": None}
    )
    with engine.connect() as connection:
        context.configure(connection=connection, **OPTIONS)
        with context.begin_transaction():
            context.run_migrations()


run_offline() if context.is_offline_mode() else run_online()
