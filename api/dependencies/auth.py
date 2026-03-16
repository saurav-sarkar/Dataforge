"""
Authentication and Authorization Middleware
Provides dependencies for FastAPI endpoints to enforce RBAC
"""
from typing import Optional, List
from uuid import UUID
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from src.core.database import get_platform_db as get_db

import jwt
from jwt.exceptions import InvalidTokenError

from src.models.user_models import User
from services.user_service import UserService
from schemas.user_schemas import TokenData, PermissionCheck, UserWithRoles


# Security scheme
security = HTTPBearer()

# JWT settings — centralized via env vars (matches user_service.py)
import os
SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key-change-in-production")
ALGORITHM = os.getenv("ALGORITHM", "HS256")


# ============================================================================
# Token Validation
# ============================================================================

def decode_token(token: str) -> TokenData:
    """Decode and validate JWT token"""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        user_id: str = payload.get("user_id")
        
        if username is None or user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not validate credentials",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        token_data = TokenData(
            username=username,
            user_id=UUID(user_id),
            scopes=payload.get("scopes", [])
        )
        return token_data
        
    except InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )


# ============================================================================
# Current User Dependencies
# ============================================================================

async def get_current_user_id(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> str:
    """
    Get current authenticated user ID from JWT token (returns string)
    Usage: user_id = Depends(get_current_user_id)
    """
    token = credentials.credentials
    token_data = decode_token(token)
    return str(token_data.user_id)

async def get_current_user_required(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> str:
    """
    Get current authenticated user ID from JWT token (returns string)
    Alias for get_current_user_id for backward compatibility.
    Usage: user_id = Depends(get_current_user_required)
    """
    token = credentials.credentials
    token_data = decode_token(token)
    return str(token_data.user_id)

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> User:
    """
    Get current authenticated user object from JWT token
    Usage: user = Depends(get_current_user)
    """
    token = credentials.credentials
    token_data = decode_token(token)
    
    user_service = UserService(db)
    user = user_service.get_user(token_data.user_id)
    
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Inactive user"
        )
    
    return user


async def get_current_active_user(
    current_user: User = Depends(get_current_user)
) -> User:
    """Get current active user"""
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Inactive user"
        )
    return current_user


async def get_current_superuser(
    current_user: User = Depends(get_current_user)
) -> User:
    """Get current superuser (admin only)"""
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough privileges"
        )
    return current_user
# Alias for alternate naming convention
get_current_super_user = get_current_superuser

# ============================================================================
# Permission Check Dependencies
# ============================================================================

class PermissionChecker:
    """
    Dependency class for checking permissions
    Usage: Depends(PermissionChecker("projects", "create"))
    """
    
    def __init__(self, resource: str, action: str):
        self.resource = resource
        self.action = action
    
    def __call__(
        self,
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db)
    ) -> User:
        """Check if user has required permission"""
        # Superusers bypass all permission checks
        if current_user.is_superuser:
            return current_user
        
        # Check permission
        user_service = UserService(db)
        permission_check = PermissionCheck(
            user_id=current_user.id,
            resource=self.resource,
            action=self.action
        )
        
        result = user_service.check_permission(permission_check)
        
        if not result.has_permission:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission denied: {result.reason}"
            )
        
        return current_user


# ============================================================================
# Role Check Dependencies
# ============================================================================

class RoleChecker:
    """
    Dependency class for checking if user has specific role
    Usage: Depends(RoleChecker(["PM", "DC_LEAD"]))
    """
    
    def __init__(self, required_roles: List[str]):
        self.required_roles = required_roles
    
    def __call__(
        self,
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db)
    ) -> User:
        """Check if user has any of the required roles"""
        # Superusers bypass all role checks
        if current_user.is_superuser:
            return current_user
        
        # Get user roles
        user_service = UserService(db)
        user_with_roles = user_service.get_user_with_roles(current_user.id)
        
        if not user_with_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User roles not found"
            )
        
        # Check if user has any of the required roles
        user_role_codes = [
            ur.role.role_code for ur in user_with_roles.active_roles
            if ur.role.is_active
        ]
        
        if not any(role in user_role_codes for role in self.required_roles):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Required role: {', '.join(self.required_roles)}"
            )
        
        return current_user


# ============================================================================
# Sign-off Authority Check
# ============================================================================

class SignOffAuthorityChecker:
    """
    Dependency class for checking sign-off authority
    Usage: Depends(SignOffAuthorityChecker("financial"))
    """
    
    def __init__(self, required_scope: str):
        self.required_scope = required_scope
    
    def __call__(
        self,
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db)
    ) -> User:
        """Check if user has sign-off authority for scope"""
        # Superusers have all sign-off authority
        if current_user.is_superuser:
            return current_user
        
        # Get user with roles
        user_service = UserService(db)
        user_with_roles = user_service.get_user_with_roles(current_user.id)
        
        if not user_with_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User roles not found"
            )
        
        # Check if user has sign-off authority for this scope
        if self.required_scope not in user_with_roles.sign_off_scopes:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Sign-off authority required for scope: {self.required_scope}"
            )
        
        return current_user


# ============================================================================
# Context-based Permission Check
# ============================================================================

class ContextPermissionChecker:
    """
    Dependency for checking permissions with project/wave context
    Usage: Depends(ContextPermissionChecker("datasets", "create"))
    """
    
    def __init__(self, resource: str, action: str):
        self.resource = resource
        self.action = action
    
    def __call__(
        self,
        project_id: Optional[UUID] = None,
        wave_id: Optional[UUID] = None,
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db)
    ) -> User:
        """Check permission in specific project/wave context"""
        # Superusers bypass
        if current_user.is_superuser:
            return current_user
        
        # Check permission with context
        user_service = UserService(db)
        permission_check = PermissionCheck(
            user_id=current_user.id,
            resource=self.resource,
            action=self.action,
            project_id=project_id,
            wave_id=wave_id
        )
        
        result = user_service.check_permission(permission_check)
        
        if not result.has_permission:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission denied in this context: {result.reason}"
            )
        
        return current_user


# ============================================================================
# Optional Authentication (for public + authenticated endpoints)
# ============================================================================

async def get_current_user_optional(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: Session = Depends(get_db)
) -> Optional[User]:
    """
    Get current user if authenticated, otherwise return None
    Usage for endpoints that work for both authenticated and anonymous users
    """
    if not credentials:
        return None
    
    try:
        token = credentials.credentials
        token_data = decode_token(token)
        
        user_service = UserService(db)
        user = user_service.get_user(token_data.user_id)
        
        if user and user.is_active:
            return user
    except HTTPException:
        pass
    
    return None


# ============================================================================
# Helper Functions
# ============================================================================

def require_role(*role_codes: str):
    """
    Decorator-style helper for role checking
    Usage: @require_role("PM", "DC_LEAD")
    """
    return Depends(RoleChecker(list(role_codes)))


def require_permission(resource: str, action: str):
    """
    Decorator-style helper for permission checking
    Usage: @require_permission("projects", "create")
    """
    return Depends(PermissionChecker(resource, action))


def require_sign_off_authority(scope: str):
    """
    Decorator-style helper for sign-off authority checking
    Usage: @require_sign_off_authority("financial")
    """
    return Depends(SignOffAuthorityChecker(scope))
