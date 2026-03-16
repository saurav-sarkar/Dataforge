"""
User Management API Endpoints
Handles user authentication, CRUD operations, and profile management
"""
from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from datetime import timedelta

from services.user_service import UserService, ACCESS_TOKEN_EXPIRE_MINUTES, get_token_ttl
from src.core.database import get_platform_db as get_db
from schemas.user_schemas import (
    UserCreate, UserUpdate, UserResponse, UserListResponse,
    UserPasswordChange, UserWithRoles, UserStatistics,
    LoginRequest, LoginResponse, Token, SSOCallbackRequest,
    RefreshTokenResponse,
    PermissionCheck, PermissionCheckResponse
)
from api.dependencies.auth import (
    get_current_user, get_current_superuser,
    require_permission
)
from src.models.user_models import User


router = APIRouter(prefix="/users", tags=["Users"])


# ============================================================================
# Authentication Endpoints
# ============================================================================

@router.post("/login", response_model=LoginResponse, status_code=status.HTTP_200_OK)
def login(
    login_data: LoginRequest,
    db: Session = Depends(get_db)
):
    """
    Authenticate user and return JWT token
    """
    service = UserService(db)
    
    # Authenticate user
    user = service.authenticate_user(login_data.username, login_data.password)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Create access token (dynamic TTL from system_settings)
    ttl_minutes = get_token_ttl(db)
    access_token_expires = timedelta(minutes=ttl_minutes)
    access_token = service.create_access_token(
        data={"sub": user.username, "user_id": str(user.id)},
        expires_delta=access_token_expires
    )

    return LoginResponse(
        user=UserResponse.model_validate(user),
        token=Token(
            access_token=access_token,
            token_type="bearer",
            expires_in=ttl_minutes * 60
        )
    )


@router.post("/sso/callback", response_model=LoginResponse, status_code=status.HTTP_200_OK)
def sso_callback(
    request: SSOCallbackRequest,
    db: Session = Depends(get_db),
):
    """
    Exchange an Auth0 access token for a DASM JWT.
    1. Validate Auth0 token via JWKS
    2. Extract email from claims
    3. Find or JIT-provision user
    4. Issue DASM HS256 JWT
    """
    import logging
    from services.auth0_service import Auth0Service
    from services.system_settings_service import get_setting_value

    logger = logging.getLogger(__name__)

    # Read Auth0 config from system settings
    auth0_enabled = get_setting_value(db, "authentication", "AUTH0_ENABLED", "false").lower() == "true"
    if not auth0_enabled:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="SSO login is not enabled",
        )

    domain = get_setting_value(db, "authentication", "AUTH0_DOMAIN", "")
    api_identifier = get_setting_value(db, "authentication", "AUTH0_API_IDENTIFIER", "")
    issuer = get_setting_value(db, "authentication", "AUTH0_ISSUER", "")
    algorithms = get_setting_value(db, "authentication", "AUTH0_ALGORITHMS", "RS256")

    if not domain or not api_identifier:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Auth0 is not fully configured",
        )

    # Auto-derive issuer if not set
    if not issuer:
        issuer = f"https://{domain}/"

    # Validate Auth0 token
    try:
        auth0_service = Auth0Service(domain, api_identifier, issuer, algorithms)
        payload = auth0_service.validate_token(request.auth0_token)
        user_info = auth0_service.extract_user_info(payload)
    except Exception as e:
        logger.warning(f"Auth0 token validation failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid SSO token",
        )

    if not user_info.email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="SSO token does not contain an email claim",
        )

    # Find or create user
    jit_enabled = get_setting_value(db, "authentication", "SSO_JIT_PROVISIONING", "false").lower() == "true"
    default_role = get_setting_value(db, "authentication", "SSO_DEFAULT_ROLE_CODE", "TEAM_MEMBER")

    service = UserService(db)
    user, was_created = service.find_or_create_sso_user(
        email=user_info.email,
        full_name=user_info.name,
        auth_provider=user_info.auth_provider,
        auth0_sub=user_info.sub,
        default_role_code=default_role,
        jit_enabled=jit_enabled,
    )

    if was_created:
        logger.info(f"JIT-provisioned SSO user: {user.username} ({user.email})")

    # Issue DASM JWT (identical to local login — dynamic TTL)
    ttl_minutes = get_token_ttl(db)
    access_token_expires = timedelta(minutes=ttl_minutes)
    access_token = service.create_access_token(
        data={"sub": user.username, "user_id": str(user.id)},
        expires_delta=access_token_expires,
    )

    return LoginResponse(
        user=UserResponse.model_validate(user),
        token=Token(
            access_token=access_token,
            token_type="bearer",
            expires_in=ttl_minutes * 60,
        ),
    )


@router.post("/logout", status_code=status.HTTP_200_OK)
def logout(current_user: User = Depends(get_current_user)):
    """
    Logout current user (client should discard token)
    """
    return {"message": "Successfully logged out"}


@router.post("/refresh", response_model=RefreshTokenResponse)
def refresh_token(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Issue a new access token if the current one is still valid.
    Called by the frontend when the session warning dialog appears.
    """
    ttl_minutes = get_token_ttl(db)
    new_token = UserService.create_access_token(
        data={"sub": current_user.username, "user_id": str(current_user.id)},
        expires_delta=timedelta(minutes=ttl_minutes),
    )
    return RefreshTokenResponse(
        access_token=new_token,
        token_type="bearer",
        expires_in=ttl_minutes * 60,
    )


@router.get("/me", response_model=UserWithRoles)
def get_current_user_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get current user's profile with roles and permissions
    """
    service = UserService(db)
    user_with_roles = service.get_user_with_roles(current_user.id)
    
    if not user_with_roles:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User profile not found"
        )
    
    return user_with_roles


# ============================================================================
# User CRUD Endpoints
# ============================================================================

@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(
    user_data: UserCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_superuser)
):
    """
    Create a new user (admin only)
    """
    service = UserService(db)
    user = service.create_user(user_data, created_by=current_user.username)
    
    return UserResponse.model_validate(user)


@router.get("", response_model=UserListResponse)
def get_users(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    is_active: Optional[bool] = None,
    department: Optional[str] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get list of users with pagination and filters
    """
    service = UserService(db)
    users, total = service.get_users(
        skip=skip,
        limit=limit,
        is_active=is_active,
        department=department,
        search=search
    )
    
    pages = (total + limit - 1) // limit if limit > 0 else 0
    page = (skip // limit) + 1 if limit > 0 else 1
    
    return UserListResponse(
        items=[UserResponse.model_validate(u) for u in users],
        total=total,
        page=page,
        page_size=limit,
        pages=pages
    )


@router.get("/{user_id}", response_model=UserResponse)
def get_user(
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = require_permission("users", "read")
):
    """
    Get user by ID
    """
    service = UserService(db)
    user = service.get_user(user_id)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User {user_id} not found"
        )
    
    return UserResponse.model_validate(user)


@router.get("/{user_id}/profile", response_model=UserWithRoles)
def get_user_profile(
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = require_permission("users", "read")
):
    """
    Get user profile with roles and permissions
    """
    service = UserService(db)
    user_with_roles = service.get_user_with_roles(user_id)
    
    if not user_with_roles:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User {user_id} not found"
        )
    
    return user_with_roles


@router.put("/{user_id}", response_model=UserResponse)
def update_user(
    user_id: UUID,
    user_data: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = require_permission("users", "update")
):
    """
    Update user
    """
    service = UserService(db)
    user = service.update_user(user_id, user_data, updated_by=current_user.username)
    
    return UserResponse.model_validate(user)


@router.delete("/{user_id}", status_code=status.HTTP_200_OK)
def delete_user(
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_superuser)
):
    """
    Delete user (soft delete - deactivate) (admin only)
    """
    service = UserService(db)
    service.delete_user(user_id)
    
    return {"message": f"User {user_id} deactivated successfully"}


# ============================================================================
# Password Management
# ============================================================================

@router.post("/{user_id}/change-password", status_code=status.HTTP_200_OK)
def change_password(
    user_id: UUID,
    password_data: UserPasswordChange,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Change user password (users can only change their own password)
    """
    # Users can only change their own password unless they're superuser
    if user_id != current_user.id and not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only change your own password"
        )
    
    service = UserService(db)
    service.change_password(user_id, password_data)
    
    return {"message": "Password changed successfully"}


# ============================================================================
# User Activation/Deactivation
# ============================================================================

@router.post("/{user_id}/activate", status_code=status.HTTP_200_OK)
def activate_user(
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_superuser)
):
    """
    Activate user (admin only)
    """
    service = UserService(db)
    user = service.get_user(user_id)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User {user_id} not found"
        )
    
    user.is_active = True
    db.commit()
    
    return {"message": f"User {user_id} activated successfully"}


@router.post("/{user_id}/deactivate", status_code=status.HTTP_200_OK)
def deactivate_user(
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_superuser)
):
    """
    Deactivate user (admin only)
    """
    service = UserService(db)
    service.delete_user(user_id)
    
    return {"message": f"User {user_id} deactivated successfully"}


# ============================================================================
# Permission Checking
# ============================================================================

@router.post("/check-permission", response_model=PermissionCheckResponse)
def check_permission(
    permission_check: PermissionCheck,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Check if a user has specific permission
    """
    service = UserService(db)
    result = service.check_permission(permission_check)
    
    return result


# ============================================================================
# Statistics
# ============================================================================

@router.get("/statistics/overview", response_model=UserStatistics)
def get_user_statistics(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get user statistics
    """
    service = UserService(db)
    stats = service.get_user_statistics()
    
    return stats


# ============================================================================
# Bulk Operations
# ============================================================================

@router.post("/bulk/activate", status_code=status.HTTP_200_OK)
def bulk_activate_users(
    user_ids: List[UUID],
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_superuser)
):
    """
    Activate multiple users (admin only)
    """
    service = UserService(db)
    count = service.activate_users(user_ids)
    
    return {"message": f"Activated {count} users"}


@router.post("/bulk/deactivate", status_code=status.HTTP_200_OK)
def bulk_deactivate_users(
    user_ids: List[UUID],
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_superuser)
):
    """
    Deactivate multiple users (admin only)
    """
    service = UserService(db)
    count = service.deactivate_users(user_ids)
    
    return {"message": f"Deactivated {count} users"}
