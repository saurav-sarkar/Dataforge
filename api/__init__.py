"""
API Package
Exposes the v1 API router and common dependencies.

Usage:
    from api import api_router
    from api import get_db, get_current_user
"""

from .v1 import api_router
from .dependencies import (
    get_db,
    get_platform_session,
    get_client_data_session,
    get_current_user,
    get_current_user_required,
    get_pagination,
    PaginationParams,
)

# ✅ Create alias for consistency
get_current_user_id = get_current_user_required

__all__ = [
    # Router
    "api_router",
    
    # Database dependencies
    "get_db",
    "get_platform_session",
    "get_client_data_session",
    
    # Auth dependencies
    "get_current_user",
    "get_current_user_required",
    "get_current_user_id",
    
    # Pagination
    "get_pagination",
    "PaginationParams",
]