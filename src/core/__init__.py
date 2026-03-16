"""
Core Package
Exposes database configuration and session factories.

Usage:
    from src.core import get_platform_db, get_client_data_db
    from src.core import db_config
"""

from .database import (
    DatabaseConfig,
    db_config,
    get_platform_db,
    get_client_data_db
)

from .logging import (
    get_logger, 
    set_request_context, 
    clear_request_context
)

__all__ = [
    "DatabaseConfig",
    "db_config",
    "get_platform_db",
    "get_client_data_db",
    "get_logger", 
    "set_request_context", 
    "clear_request_context"
]
