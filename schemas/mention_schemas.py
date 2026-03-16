"""
Pydantic schemas for the platform-wide @mention system.
"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


# ============================================================================
# Autocomplete
# ============================================================================

class MentionAutocompleteQuery(BaseModel):
    """Query params for @mention autocomplete (parsed from request)."""
    q: str = Field(..., min_length=2, max_length=100)
    project_id: Optional[str] = None
    limit: int = Field(10, ge=1, le=50)


class MentionAutocompleteResult(BaseModel):
    """A single autocomplete suggestion."""
    user_id: str
    username: str
    full_name: str
    mention_handle: Optional[str] = None
    avatar_url: Optional[str] = None
    department: Optional[str] = None
    ms_presence_status: Optional[str] = None
    is_project_member: bool = False

    model_config = ConfigDict(from_attributes=True)


class MentionAutocompleteResponse(BaseModel):
    """List of autocomplete suggestions."""
    items: list[MentionAutocompleteResult]
    total: int


# ============================================================================
# Parse
# ============================================================================

class MentionParseRequest(BaseModel):
    """Text input for the mention parser to extract @tokens."""
    text: str = Field(..., min_length=1)
    source_module: str = Field(..., max_length=50)
    source_entity_type: str = Field(..., max_length=50)
    source_entity_id: Optional[str] = None
    source_field: Optional[str] = Field(None, max_length=100)
    project_id: Optional[str] = None


class MentionParsedToken(BaseModel):
    """A single parsed @mention token."""
    raw_token: str
    user_id: Optional[str] = None
    username: Optional[str] = None
    full_name: Optional[str] = None
    resolved: bool = False
    is_group: bool = False
    expanded_user_ids: Optional[list[str]] = None


class MentionParseResponse(BaseModel):
    """Result of parsing a text blob for @mentions."""
    tokens: list[MentionParsedToken]
    resolved_count: int
    unresolved_count: int


# ============================================================================
# Mention Records (CRUD)
# ============================================================================

class MentionResponse(BaseModel):
    """A single mention record."""
    id: str
    mentioner_id: str
    mentioner_username: Optional[str] = None
    mentioner_full_name: Optional[str] = None
    mentioner_avatar_url: Optional[str] = None
    mentioned_user_id: str
    source_module: str
    source_entity_type: str
    source_entity_id: Optional[str] = None
    source_field: Optional[str] = None
    text_excerpt: Optional[str] = None
    deep_link_url: Optional[str] = None
    is_read: bool
    read_at: Optional[datetime] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class MentionListResponse(BaseModel):
    """Paginated list of mentions."""
    items: list[MentionResponse]
    total: int
    skip: int
    limit: int


# ============================================================================
# Read Tracking
# ============================================================================

class MentionReadRequest(BaseModel):
    """Mark one or more mentions as read."""
    mention_ids: list[str] = Field(default_factory=list)


class MentionMarkAllReadResponse(BaseModel):
    """Response after marking mentions as read."""
    updated_count: int


# ============================================================================
# Stats
# ============================================================================

class MentionUnreadCountResponse(BaseModel):
    """Unread mention count for a user."""
    unread_count: int


class MentionStatsResponse(BaseModel):
    """Aggregate mention statistics."""
    total_received: int
    total_sent: int
    unread_count: int
    top_mentioners: list[dict] = Field(default_factory=list)
