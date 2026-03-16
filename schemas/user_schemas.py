"""
User, Role, and UserRole Pydantic Schemas
Validation and serialization for RBAC system
"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from uuid import UUID
from pydantic import BaseModel, Field, EmailStr, ConfigDict, field_validator
from enum import Enum


# ============================================================================
# Enums
# ============================================================================

class SignOffScope(str, Enum):
    """Sign-off authorization scopes"""
    GLOBAL = "global"
    PROJECT_GOVERNANCE = "project_governance"
    DCV_CYCLES = "dcv_cycles"
    DOMAIN = "domain"
    TECHNICAL = "technical"
    ENVIRONMENT = "environment"
    TEST_READINESS = "test_readiness"
    VOLUME_ACCEPTANCE = "volume_acceptance"
    CUTOVER = "cutover"
    FINANCIAL = "financial"
    HYPERCARE_EXIT = "hypercare_exit"


class RACIType(str, Enum):
    """RACI responsibility types"""
    RESPONSIBLE = "R"
    ACCOUNTABLE = "A"
    CONSULTED = "C"
    INFORMED = "I"
    SIGN_OFF = "S"


# ============================================================================
# User Schemas
# ============================================================================

class UserBase(BaseModel):
    """Base schema for User"""
    username: str = Field(..., min_length=3, max_length=100)
    email: EmailStr
    full_name: str = Field(..., min_length=1, max_length=200)
    department: Optional[str] = Field(None, max_length=100)
    phone: Optional[str] = Field(None, max_length=50)
    location: Optional[str] = Field(None, max_length=100)
    timezone: str = Field(default="UTC", max_length=50)


class UserCreate(UserBase):
    """Schema for creating a user"""
    password: str = Field(..., min_length=8, max_length=100)
    is_active: bool = Field(default=True)
    is_superuser: bool = Field(default=False)
    
    @field_validator('password')
    @classmethod
    def validate_password(cls, v: str) -> str:
        """Validate password strength"""
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters')
        if not any(c.isupper() for c in v):
            raise ValueError('Password must contain at least one uppercase letter')
        if not any(c.islower() for c in v):
            raise ValueError('Password must contain at least one lowercase letter')
        if not any(c.isdigit() for c in v):
            raise ValueError('Password must contain at least one digit')
        return v


class UserUpdate(BaseModel):
    """Schema for updating a user"""
    email: Optional[EmailStr] = None
    full_name: Optional[str] = Field(None, min_length=1, max_length=200)
    department: Optional[str] = Field(None, max_length=100)
    phone: Optional[str] = Field(None, max_length=50)
    location: Optional[str] = Field(None, max_length=100)
    timezone: Optional[str] = Field(None, max_length=50)
    avatar_url: Optional[str] = Field(None, max_length=500)
    is_active: Optional[bool] = None
    preferences: Optional[Dict[str, Any]] = None


class UserPasswordChange(BaseModel):
    """Schema for changing user password"""
    current_password: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=8, max_length=100)
    
    @field_validator('new_password')
    @classmethod
    def validate_password(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters')
        if not any(c.isupper() for c in v):
            raise ValueError('Password must contain at least one uppercase letter')
        if not any(c.islower() for c in v):
            raise ValueError('Password must contain at least one lowercase letter')
        if not any(c.isdigit() for c in v):
            raise ValueError('Password must contain at least one digit')
        return v


class UserResponse(UserBase):
    """Schema for User response"""
    id: UUID
    is_active: bool
    is_superuser: bool
    created_at: datetime
    created_by: Optional[str] = None
    updated_at: datetime
    updated_by: Optional[str] = None
    last_login_at: Optional[datetime] = None
    avatar_url: Optional[str] = None
    preferences: Optional[Dict[str, Any]] = None
    
    # Extended info
    roles: List['RoleResponse'] = Field(default_factory=list)
    role_count: int = Field(default=0)
    
    model_config = ConfigDict(from_attributes=True)


class UserListResponse(BaseModel):
    """Schema for paginated list of users"""
    items: List[UserResponse]
    total: int
    page: int
    page_size: int
    pages: int


# ============================================================================
# Role Schemas
# ============================================================================

class RoleBase(BaseModel):
    """Base schema for Role"""
    role_code: str = Field(..., min_length=2, max_length=50)
    role_name: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None
    permissions: Dict[str, List[str]] = Field(default_factory=dict)
    can_sign_off: bool = Field(default=False)
    sign_off_scope: Optional[SignOffScope] = None
    raci_responsibilities: Optional[Dict[str, str]] = Field(default_factory=dict)


class RoleCreate(RoleBase):
    """Schema for creating a role"""
    parent_role_id: Optional[UUID] = None
    is_active: bool = Field(default=True)
    is_system_role: bool = Field(default=False)


class RoleUpdate(BaseModel):
    """Schema for updating a role"""
    role_name: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = None
    permissions: Optional[Dict[str, List[str]]] = None
    can_sign_off: Optional[bool] = None
    sign_off_scope: Optional[SignOffScope] = None
    raci_responsibilities: Optional[Dict[str, str]] = None
    parent_role_id: Optional[UUID] = None
    is_active: Optional[bool] = None


class RoleResponse(RoleBase):
    """Schema for Role response"""
    id: UUID
    parent_role_id: Optional[UUID] = None
    is_active: bool
    is_system_role: bool
    created_at: datetime
    created_by: Optional[str] = None
    updated_at: datetime
    
    # Extended info
    user_count: int = Field(default=0)
    parent_role_name: Optional[str] = None
    
    model_config = ConfigDict(from_attributes=True)


class RoleListResponse(BaseModel):
    """Schema for paginated list of roles"""
    items: List[RoleResponse]
    total: int
    page: int
    page_size: int
    pages: int


# ============================================================================
# UserRole Schemas
# ============================================================================

class UserRoleBase(BaseModel):
    """Base schema for UserRole"""
    user_id: UUID
    role_id: UUID
    project_id: Optional[UUID] = None
    wave_id: Optional[UUID] = None
    notes: Optional[str] = None
    is_primary: bool = Field(default=False)


class UserRoleCreate(UserRoleBase):
    """Schema for creating a user-role assignment"""
    valid_from: Optional[datetime] = None
    valid_until: Optional[datetime] = None


class UserRoleUpdate(BaseModel):
    """Schema for updating a user-role assignment"""
    valid_from: Optional[datetime] = None
    valid_until: Optional[datetime] = None
    notes: Optional[str] = None
    is_primary: Optional[bool] = None


class UserRoleResponse(UserRoleBase):
    """Schema for UserRole response"""
    id: UUID
    valid_from: datetime
    valid_until: Optional[datetime] = None
    assigned_by: Optional[UUID] = None
    assigned_at: datetime
    
    # Extended info
    user_username: Optional[str] = None
    user_full_name: Optional[str] = None
    role_code: Optional[str] = None
    role_name: Optional[str] = None
    project_name: Optional[str] = None
    wave_name: Optional[str] = None
    is_currently_valid: bool = Field(default=True)
    
    model_config = ConfigDict(from_attributes=True)


class UserRoleListResponse(BaseModel):
    """Schema for paginated list of user-role assignments"""
    items: List[UserRoleResponse]
    total: int
    page: int
    page_size: int
    pages: int


# ============================================================================
# User with Roles Combined
# ============================================================================

class UserWithRoles(UserResponse):
    """User response with detailed role information"""
    active_roles: List[UserRoleResponse] = Field(default_factory=list)
    all_permissions: Dict[str, List[str]] = Field(default_factory=dict)
    sign_off_scopes: List[str] = Field(default_factory=list)


# ============================================================================
# Authentication Schemas
# ============================================================================

class Token(BaseModel):
    """JWT Token response"""
    access_token: str
    token_type: str = "bearer"
    expires_in: int = 3600


class RefreshTokenResponse(BaseModel):
    """Response from POST /users/refresh — new access token"""
    access_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds


class SessionConfigResponse(BaseModel):
    """Session timeout configuration returned by GET /auth/session-config"""
    token_ttl_minutes: int
    idle_timeout_minutes: int
    warning_buffer_minutes: int


class TokenData(BaseModel):
    """Token payload data"""
    username: Optional[str] = None
    user_id: Optional[UUID] = None
    scopes: List[str] = Field(default_factory=list)


class LoginRequest(BaseModel):
    """Login request"""
    username: str = Field(..., min_length=1)
    password: str = Field(..., min_length=1)


class LoginResponse(BaseModel):
    """Login response with user info and token"""
    user: UserResponse
    token: Token


class SSOCallbackRequest(BaseModel):
    """SSO callback request — exchanges Auth0 token for DASM JWT"""
    auth0_token: str = Field(..., min_length=10)


# ============================================================================
# Bulk Operations
# ============================================================================

class BulkUserRoleAssign(BaseModel):
    """Bulk assign roles to users"""
    user_ids: List[UUID] = Field(..., min_items=1)
    role_id: UUID
    project_id: Optional[UUID] = None
    wave_id: Optional[UUID] = None
    valid_from: Optional[datetime] = None
    valid_until: Optional[datetime] = None


class BulkUserRoleRevoke(BaseModel):
    """Bulk revoke roles from users"""
    user_ids: List[UUID] = Field(..., min_items=1)
    role_id: UUID
    project_id: Optional[UUID] = None
    wave_id: Optional[UUID] = None


# ============================================================================
# Permission Check Schemas
# ============================================================================

class PermissionCheck(BaseModel):
    """Check if user has specific permission"""
    user_id: UUID
    resource: str  # e.g., "projects", "oracle_loads"
    action: str    # e.g., "read", "create", "approve"
    project_id: Optional[UUID] = None
    wave_id: Optional[UUID] = None


class PermissionCheckResponse(BaseModel):
    """Permission check result"""
    has_permission: bool
    granted_by_roles: List[str] = Field(default_factory=list)
    reason: Optional[str] = None


# ============================================================================
# RACI Activity Assignment
# ============================================================================

class RACIAssignment(BaseModel):
    """RACI assignment for an activity"""
    activity_id: str  # e.g., "DCV-01"
    role_id: UUID
    raci_type: RACIType  # R, A, C, I, S


class ActivityRACIMatrix(BaseModel):
    """Complete RACI matrix for an activity"""
    activity_id: str
    activity_name: str
    responsible: List[RoleResponse] = Field(default_factory=list)
    accountable: List[RoleResponse] = Field(default_factory=list)
    consulted: List[RoleResponse] = Field(default_factory=list)
    informed: List[RoleResponse] = Field(default_factory=list)
    sign_off: List[RoleResponse] = Field(default_factory=list)


# ============================================================================
# User Profile & Preferences
# ============================================================================

class UserPreferences(BaseModel):
    """User preferences"""
    theme: str = Field(default="light", pattern="^(light|dark)$")
    language: str = Field(default="en", max_length=10)
    notifications_enabled: bool = Field(default=True)
    email_notifications: bool = Field(default=True)
    dashboard_layout: Optional[Dict[str, Any]] = None
    favorite_projects: List[UUID] = Field(default_factory=list)


class UserProfile(BaseModel):
    """Complete user profile"""
    user: UserResponse
    active_roles: List[UserRoleResponse]
    permissions: Dict[str, List[str]]
    sign_off_authority: List[str]
    recent_activity: Optional[List[Dict[str, Any]]] = Field(default_factory=list)


# ============================================================================
# Statistics
# ============================================================================

class UserStatistics(BaseModel):
    """User statistics"""
    total_users: int
    active_users: int
    inactive_users: int
    superusers: int
    users_by_department: Dict[str, int] = Field(default_factory=dict)
    users_by_role: Dict[str, int] = Field(default_factory=dict)


class RoleStatistics(BaseModel):
    """Role statistics"""
    total_roles: int
    active_roles: int
    system_roles: int
    roles_with_sign_off: int
    most_assigned_roles: List[Dict[str, Any]] = Field(default_factory=list)
