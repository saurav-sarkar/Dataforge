"""
Pydantic schemas for the Shoutout / recognition system.
"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


# ============================================================================
# Create / Update
# ============================================================================

class ShoutoutCreate(BaseModel):
    """Create a new shoutout."""
    recipient_id: str
    message: str = Field(..., min_length=1, max_length=500)
    category: str = Field(
        "teamwork",
        pattern=r"^(teamwork|innovation|quality|delivery|mentorship)$")
    project_id: Optional[str] = None
    wave_id: Optional[str] = None
    visibility: str = Field("public", pattern=r"^(public|private|team)$")


# ============================================================================
# Responses
# ============================================================================

class ShoutoutResponse(BaseModel):
    """Single shoutout response."""
    id: str
    sender_id: str
    sender_username: Optional[str] = None
    sender_full_name: Optional[str] = None
    sender_avatar_url: Optional[str] = None
    recipient_id: str
    recipient_username: Optional[str] = None
    recipient_full_name: Optional[str] = None
    recipient_avatar_url: Optional[str] = None
    message: str
    message_mentions: Optional[dict] = None
    category: str
    project_id: Optional[str] = None
    wave_id: Optional[str] = None
    visibility: str
    source: str
    reaction_count: int
    is_pinned: bool
    created_at: datetime
    # Whether the current user has reacted
    user_has_reacted: bool = False

    model_config = ConfigDict(from_attributes=True)


class ShoutoutListResponse(BaseModel):
    """Paginated list of shoutouts."""
    items: list[ShoutoutResponse]
    total: int
    skip: int
    limit: int


# ============================================================================
# Reactions
# ============================================================================

class ShoutoutReactionCreate(BaseModel):
    """Toggle a reaction on a shoutout."""
    reaction_type: str = Field("like", max_length=20)


class ShoutoutReactionResponse(BaseModel):
    """Reaction toggle result."""
    action: str  # "added" or "removed"
    reaction_count: int


# ============================================================================
# Leaderboard
# ============================================================================

class ShoutoutLeaderboardEntry(BaseModel):
    """A single leaderboard entry."""
    user_id: str
    username: str
    full_name: str
    avatar_url: Optional[str] = None
    shoutout_count: int
    reaction_count: int


class ShoutoutLeaderboardResponse(BaseModel):
    """Leaderboard response."""
    period: str  # "week", "month", "all_time"
    entries: list[ShoutoutLeaderboardEntry]


# ============================================================================
# Teams Webhook (incoming shoutout from Teams bot)
# ============================================================================

class TeamsWebhookShoutoutRequest(BaseModel):
    """Incoming shoutout from Teams bot command."""
    teams_user_id: str
    recipient_teams_user_id: str
    message: str = Field(..., min_length=1, max_length=500)
    category: str = Field("teamwork")
    teams_message_id: Optional[str] = None
