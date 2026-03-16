"""
Alembic migration environment for DataForge AI — Client Data DB.

This env.py targets ClientDataBase.metadata, which contains only models
that belong in the Client Data database (table registry, mapping tables,
version rows, cell overrides, etc.).
"""

import os
import sys
from logging.config import fileConfig

from sqlalchemy import engine_from_config, pool

from alembic import context

# Add project root to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

# Import ClientDataBase and all client data models so they register
from src.models.base import ClientDataBase
from src.models.client_data_models import *  # noqa — VersionRow, CellOverride, etc.
from src.models.table_registry_clientdata_models import *  # noqa — SourceTableDefinition, etc.
from src.models.ref_fusion_models import *  # noqa — FusionInstance, RefSnapshot, RefSnapshotObject
from src.models.ref_fusion_objects import *  # noqa — 31 ref_fusion_* tables

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Target the Client Data metadata
target_metadata = ClientDataBase.metadata


def get_url():
    """Get Client Data database URL from environment or config."""
    return os.getenv(
        "CLIENT_DATA_DATABASE_URL",
        config.get_main_option("sqlalchemy.url"),
    )


def run_migrations_offline() -> None:
    url = get_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        version_num_length=255,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    configuration = config.get_section(config.config_ini_section, {})
    configuration["sqlalchemy.url"] = get_url()

    connectable = engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            version_num_length=255,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
