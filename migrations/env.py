"""
Alembic migration environment for DataForge AI DASM.

Supports dual database strategy:
- Platform DB: metadata, governance, configuration
- Client Data DB: actual customer data (isolated)

Usage:
  # Migrate platform database only
  alembic -n platform upgrade head
  
  # Migrate client data database only
  alembic -n client_data upgrade head
  
  # Migrate both databases
  alembic -n platform upgrade head && alembic -n client_data upgrade head
"""

import os
import sys
from logging.config import fileConfig

from sqlalchemy import engine_from_config, pool

from alembic import context

# Add parent directory to path to import models
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Import all models to ensure they're registered with SQLAlchemy
from src.models.base import Base
from src.models.platform_models import *  # noqa
from src.models.dataset_models import *  # noqa
from src.models.transform_models import *  # noqa
from src.models.client_data_models import *  # noqa
from src.models.governance_models import *  # noqa

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

# Interpret the config file for Python logging.
# This line sets up loggers basically.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Set target metadata
target_metadata = Base.metadata


def get_url():
    """Get database URL from environment or config."""
    # Get URL from environment variable or config
    # The -n flag in alembic determines which database to use
    db_name = context.get_x_argument(as_dictionary=True).get('db', 'platform')
    
    if db_name == 'client_data':
        # Client Data Database
        url = os.getenv(
            "CLIENT_DATA_DATABASE_URL",
            config.get_main_option("client_data_sqlalchemy.url")
        )
    else:
        # Platform Database (default)
        url = os.getenv(
            "PLATFORM_DATABASE_URL",
            config.get_main_option("sqlalchemy.url")
        )
    
    return url


def include_object(object, name, type_, reflected, compare_to):
    """
    Filter which tables to include in migrations based on target database.
    
    Platform DB tables:
    - projects, waves, batches, files
    - datasets, dataset_versions, version_columns, column_tags
    - transform_sets, transform_operations, transform_templates
    - readiness_checks, issues, decisions, rulesets, rules
    - sign_offs, audit_logs
    
    Client Data DB tables:
    - version_rows
    - cell_overrides
    - row_anomalies
    - column_profiles
    """
    db_name = context.get_x_argument(as_dictionary=True).get('db', 'platform')
    
    # Tables that belong to Client Data DB (managed by migrations/clientdata/)
    client_data_tables = {
        'version_rows',
        'cell_overrides',
        'row_anomalies',
        'column_profiles',
        # Table Registry models (moved to Client Data DB)
        'source_table_definitions',
        'load_table_definitions',
        'reference_table_definitions',
        'source_to_load_mappings',
        'field_mapping_details',
    }
    
    if type_ == "table":
        if db_name == 'client_data':
            # Only include client data tables
            return name in client_data_tables
        else:
            # Exclude client data tables from platform DB
            return name not in client_data_tables
    
    return True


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
        include_object=include_object,
        version_num_length=255,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode.

    In this scenario we need to create an Engine
    and associate a connection with the context.

    """
    # Build configuration dict with database URL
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
            include_object=include_object,
            version_num_length=255,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
