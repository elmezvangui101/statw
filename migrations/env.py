"""
Alembic Environment Configuration

This module configures the Alembic environment for database migrations.
It sets up database connections, imports models, and configures migration behavior.
"""

import os
import logging
from logging.config import fileConfig
from pathlib import Path

from sqlalchemy import engine_from_config
from sqlalchemy import pool
from alembic import context

# Import base and models for autogenerate support
# Import all SQLAlchemy models here
try:
    from database.base import Base
    # Import all models to ensure they're registered with Base
    from database.models.user import User
    from database.models.player import Player
    from database.models.player_stats import PlayerStats
    from database.models.team import Team
    from database.models.game import Game
    from database.models.league import League
except ImportError as e:
    # If models don't exist yet, create a fallback Base
    logging.warning(f"Could not import models: {e}")
    from sqlalchemy.ext.declarative import declarative_base
    Base = declarative_base()

# Alembic Config object
config = context.config

# Configure logging
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Get database URL from environment variable, fallback to alembic.ini
database_url = os.getenv('DATABASE_URL', config.get_main_option('sqlalchemy.url'))
if not database_url:
    raise ValueError("No database URL configured. Set DATABASE_URL environment variable or sqlalchemy.url in alembic.ini")

config.set_main_option('sqlalchemy.url', database_url)

# Set up logger
logger = logging.getLogger('alembic.env')

# Metadata for autogenerate support
target_metadata = Base.metadata


def get_url():
    """Get database URL from environment or configuration."""
    return os.getenv('DATABASE_URL', config.get_main_option('sqlalchemy.url'))


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode.

    This configures the context with just a URL
    and not an Engine, though an Engine is acceptable
    here as well.  By skipping the Engine creation
    we don't even need a DBAPI to be available.

    Calls to context.execute() here emit the given string to the
    script output.

    """
    url = get_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        compare_server_default=True,
        render_as_batch=True,  # Enable batch mode for SQLite compatibility
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode.

    In this scenario we need to create an Engine
    and associate a connection with the context.

    """
    # Read DATABASE_URL from environment
    database_url = get_url()
    
    if not database_url:
        raise ValueError("DATABASE_URL environment variable not set")

    configuration = config.get_section(config.config_ini_section)
    configuration["sqlalchemy.url"] = database_url
    
    connectable = engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection, 
            target_metadata=target_metadata,
            compare_type=True,
            compare_server_default=True,
            render_as_batch=True,  # Enable batch mode for SQLite compatibility
            # Use autocommit for DDL operations
            transaction_per_migration=True,
        )

        with context.begin_transaction():
            context.run_migrations()


# Configure the migration context
if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()