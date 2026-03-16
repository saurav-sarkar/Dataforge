"""
Pydantic schemas for Microsoft Teams integration endpoints.
"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


# ============================================================================
# Teams Config
# ============================================================================

class TeamsConfigCreate(BaseModel):
    """Payload to create/update Teams configuration."""
    tenant_id: str = Field(..., max_length=36)
    client_id: str = Field(..., max_length=100)
    client_secret: Optional[str] = Field(None,
                                         description="Plain-text; encrypted at rest. "
                                         "Leave blank/null to keep current secret on update.")
    bot_id: Optional[str] = Field(None, max_length=100)
    bot_secret: Optional[str] = None
    sync_scope: str = Field("all", pattern=r"^(all|security_groups|attribute_filter)$")
    sync_filter: Optional[str] = None
    auto_provision: bool = True
    deactivation_policy: str = Field(
        "flag_for_review",
        pattern=r"^(auto_deactivate|flag_for_review)$")
    default_role_code: str = Field("VIEWER", max_length=50)
    mention_handle_strategy: str = Field(
        "upn_prefix",
        pattern=r"^(upn_prefix|display_name|custom_field)$")
    sync_schedule: str = Field("*/15 * * * *", max_length=50)


class TeamsConfigResponse(BaseModel):
    """Teams configuration response (secrets masked)."""
    id: str
    tenant_id: str
    client_id: str
    bot_id: Optional[str] = None
    sync_scope: str
    sync_filter: Optional[str] = None
    auto_provision: bool
    deactivation_policy: str
    default_role_code: str
    mention_handle_strategy: str
    sync_schedule: str
    is_active: bool
    is_configured: bool = True
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class TeamsConfigTestResponse(BaseModel):
    """Result of a Teams connection test."""
    success: bool
    message: str
    tenant_name: Optional[str] = None
    user_count: Optional[int] = None


# ============================================================================
# Sync Status
# ============================================================================

class TeamsSyncStatusResponse(BaseModel):
    """Current state of Teams user sync."""
    last_full_sync_at: Optional[datetime] = None
    last_delta_sync_at: Optional[datetime] = None
    last_sync_status: Optional[str] = None
    last_sync_error: Optional[str] = None
    last_sync_user_count: Optional[int] = None
    sync_enabled: bool = False

    model_config = ConfigDict(from_attributes=True)


# ============================================================================
# Role Mappings
# ============================================================================

class TeamsRoleMappingCreate(BaseModel):
    """Create a new Entra group → DataForge role mapping."""
    entra_group_id: str = Field(..., max_length=36)
    entra_group_name: str = Field(..., max_length=200)
    dataforge_role_id: str
    project_scope: Optional[str] = None
    wave_scope: Optional[str] = None
    priority: int = Field(0, ge=0)
    auto_revoke: bool = True


class TeamsRoleMappingUpdate(BaseModel):
    """Update an existing role mapping."""
    entra_group_name: Optional[str] = Field(None, max_length=200)
    dataforge_role_id: Optional[str] = None
    project_scope: Optional[str] = None
    wave_scope: Optional[str] = None
    priority: Optional[int] = Field(None, ge=0)
    is_active: Optional[bool] = None
    auto_revoke: Optional[bool] = None


class TeamsRoleMappingResponse(BaseModel):
    """Single role mapping response."""
    id: str
    entra_group_id: str
    entra_group_name: str
    dataforge_role_id: str
    project_scope: Optional[str] = None
    wave_scope: Optional[str] = None
    priority: int
    is_active: bool
    auto_revoke: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TeamsRoleMappingListResponse(BaseModel):
    """Paginated list of role mappings."""
    items: list[TeamsRoleMappingResponse]
    total: int


# ============================================================================
# Channel Mappings
# ============================================================================

class TeamsChannelMappingCreate(BaseModel):
    """Link a project to a Teams channel."""
    project_id: str
    channel_type: str = Field("project", pattern=r"^(project|alert)$")
    teams_team_id: str = Field(..., max_length=255)
    teams_channel_id: str = Field(..., max_length=255)
    teams_channel_name: Optional[str] = Field(None, max_length=200)


class TeamsChannelMappingResponse(BaseModel):
    """Channel mapping response."""
    id: str
    project_id: str
    channel_type: str
    teams_team_id: str
    teams_channel_id: str
    teams_channel_name: Optional[str] = None
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ============================================================================
# Microsoft Auth Callback
# ============================================================================

class MicrosoftAuthCallback(BaseModel):
    """OAuth authorization code from Microsoft redirect."""
    code: str
    state: Optional[str] = None
