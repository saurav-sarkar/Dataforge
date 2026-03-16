"""
DFSecure — Alembic Migration Environment
Connects to Platform DB, targets DFSecure models only.
"""
import os
from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from src.models.base import Base
# Import all models so metadata is populated
from src.models.connection import DFSecureConnection  # noqa: F401
from src.models.fusion_user import DFSecureFusionUser  # noqa: F401
from src.models.role_catalog import DFSecureRoleCatalog  # noqa: F401
from src.models.entity_role_requirement import DFSecureEntityRoleRequirement  # noqa: F401
from src.models.role_assignment import DFSecureRoleAssignment  # noqa: F401
from src.models.data_access_assignment import DFSecureDataAccessAssignment  # noqa: F401
from src.models.security_scan import DFSecureSecurityScan  # noqa: F401
from src.models.security_scan_result import DFSecureSecurityScanResult  # noqa: F401
from src.models.ess_job import DFSecureESSJob  # noqa: F401
from src.models.audit_log import DFSecureAuditLog  # noqa: F401
from src.models.railguard_policy import DFSecureRailguardPolicy  # noqa: F401
from src.models.approval_request import DFSecureApprovalRequest  # noqa: F401
from src.models.approval_comment import DFSecureApprovalComment  # noqa: F401

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata

# Override URL from environment if available
db_url = os.getenv("PLATFORM_DATABASE_URL")
if db_url:
    config.set_main_option("sqlalchemy.url", db_url)


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        version_table="dfsecure_alembic_version",
        version_num_length=255,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            version_table="dfsecure_alembic_version",
            version_num_length=255,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
