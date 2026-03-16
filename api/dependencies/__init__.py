"""
API Dependencies Package
Common dependencies for FastAPI endpoints
"""
from typing import Generator
from fastapi import Query
from sqlalchemy.orm import Session
from pydantic import BaseModel

# Import database session makers
from src.core.database import get_platform_db, db_config

# Import auth dependencies
from .auth import (
    get_current_user,
    get_current_user_id,
    get_current_user_required,
    get_current_active_user,
    get_current_superuser,
    PermissionChecker,
    RoleChecker,
    SignOffAuthorityChecker,
    require_role,
    require_permission,
    require_sign_off_authority
)


# ============================================================================
# Database Dependencies
# ============================================================================

def get_db() -> Generator[Session, None, None]:
    """Database session dependency"""
    yield from get_platform_db()


def get_platform_session() -> Generator[Session, None, None]:
    """Get platform database session"""
    yield from db_config.get_platform_session()


def get_client_data_session() -> Generator[Session, None, None]:
    """Get client data database session"""
    yield from db_config.get_client_data_session()


# ============================================================================
# User Dependencies
# ============================================================================




# ============================================================================
# Pagination Dependencies
# ============================================================================

class PaginationParams(BaseModel):
    """Pagination parameters"""
    skip: int = 0
    limit: int = 100


def get_pagination(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000)
) -> PaginationParams:
    """Pagination dependency"""
    return PaginationParams(skip=skip, limit=limit)



# ============================================================================
# Exports
# ============================================================================

__all__ = [
    # Database
    "get_db",
    "get_platform_session",
    "get_client_data_session",
    
    # Auth
    "get_current_user",
    "get_current_user_required",
    "get_current_user_id",
    "get_current_active_user",
    "get_current_superuser",
    "PermissionChecker",
    "RoleChecker",
    "SignOffAuthorityChecker",
    "require_role",
    "require_permission",
    "require_sign_off_authority",
    
    # Pagination
    "PaginationParams",
    "get_pagination",
]