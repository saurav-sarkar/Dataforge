"""
AI Gateway Governance Models

SQLAlchemy models matching the AI Gateway governance tables
plus DataForge-specific tables (project_ai_configs, ai_cost_alerts).

Tables managed by AI Gateway (already exist in DB):
- governance_rate_limits, governance_budgets, governance_virtual_keys
- governance_virtual_key_provider_configs
- governance_model_configs, governance_model_pricing
- framework_configs

Tables managed by DataForge (created via Alembic migration):
- project_ai_configs, ai_cost_alerts

Location: src/models/ai_gateway_models.py
"""

from datetime import datetime
from typing import Optional, List

from sqlalchemy import (
    BigInteger, Boolean, DateTime, ForeignKey, Index, Integer,
    Numeric, String, Text, text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base


# =============================================================================
# GOVERNANCE RATE LIMITS (AI Gateway-managed)
# =============================================================================

class GovernanceRateLimit(Base):
    """Rate limit definitions for virtual keys and models."""
    __tablename__ = "governance_rate_limits"

    id: Mapped[str] = mapped_column(String(255), primary_key=True)

    token_max_limit: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    token_reset_duration: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    token_current_usage: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True, server_default="0")
    token_last_reset: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    request_max_limit: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    request_reset_duration: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    request_current_usage: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True, server_default="0")
    request_last_reset: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    config_hash: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    def __repr__(self) -> str:
        return f"<GovernanceRateLimit(id='{self.id}')>"


# =============================================================================
# GOVERNANCE BUDGETS (AI Gateway-managed)
# =============================================================================

class GovernanceBudget(Base):
    """Budget definitions with max limit, reset duration, and usage tracking."""
    __tablename__ = "governance_budgets"

    id: Mapped[str] = mapped_column(String(255), primary_key=True)

    max_limit: Mapped[float] = mapped_column(Numeric, nullable=False)
    reset_duration: Mapped[str] = mapped_column(String(50), nullable=False)
    current_usage: Mapped[Optional[float]] = mapped_column(Numeric, nullable=True, server_default="0")
    last_reset: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    config_hash: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    def __repr__(self) -> str:
        return f"<GovernanceBudget(id='{self.id}', max={self.max_limit})>"


# =============================================================================
# GOVERNANCE VIRTUAL KEYS (AI Gateway-managed)
# =============================================================================

class GovernanceVirtualKey(Base):
    """Virtual API keys with budget and rate-limit associations."""
    __tablename__ = "governance_virtual_keys"

    id: Mapped[str] = mapped_column(String(255), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    value: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True, server_default="true")

    team_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    customer_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    budget_id: Mapped[Optional[str]] = mapped_column(
        String(255), ForeignKey("governance_budgets.id"), nullable=True
    )
    rate_limit_id: Mapped[Optional[str]] = mapped_column(
        String(255), ForeignKey("governance_rate_limits.id"), nullable=True
    )

    config_hash: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    # Relationships
    rate_limit: Mapped[Optional["GovernanceRateLimit"]] = relationship(
        "GovernanceRateLimit", foreign_keys=[rate_limit_id], lazy="joined"
    )
    budget: Mapped[Optional["GovernanceBudget"]] = relationship(
        "GovernanceBudget", foreign_keys=[budget_id], lazy="joined"
    )
    provider_configs: Mapped[List["GovernanceVirtualKeyProviderConfig"]] = relationship(
        "GovernanceVirtualKeyProviderConfig", back_populates="virtual_key", lazy="joined"
    )

    def __repr__(self) -> str:
        return f"<GovernanceVirtualKey(id='{self.id}', name='{self.name}')>"


# =============================================================================
# GOVERNANCE VIRTUAL KEY PROVIDER CONFIGS (AI Gateway-managed)
# =============================================================================

class GovernanceVirtualKeyProviderConfig(Base):
    """Per-key provider routing with budget/rate-limit FKs."""
    __tablename__ = "governance_virtual_key_provider_configs"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)

    virtual_key_id: Mapped[str] = mapped_column(
        String(255), ForeignKey("governance_virtual_keys.id", ondelete="CASCADE"),
        nullable=False
    )
    provider: Mapped[str] = mapped_column(String(50), nullable=False)
    weight: Mapped[Optional[float]] = mapped_column(Numeric, nullable=True)
    allowed_models: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    budget_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    rate_limit_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    # Relationships
    virtual_key: Mapped["GovernanceVirtualKey"] = relationship(
        "GovernanceVirtualKey", back_populates="provider_configs"
    )

    def __repr__(self) -> str:
        return f"<VKProviderConfig(vk='{self.virtual_key_id}', provider='{self.provider}')>"


# =============================================================================
# GOVERNANCE MODEL CONFIGS (AI Gateway-managed)
# =============================================================================

class GovernanceModelConfig(Base):
    """Model-level config (rate limits, budgets per model+provider)."""
    __tablename__ = "governance_model_configs"

    id: Mapped[str] = mapped_column(String(255), primary_key=True)

    model_name: Mapped[str] = mapped_column(String(255), nullable=False)
    provider: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    budget_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    rate_limit_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    config_hash: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    def __repr__(self) -> str:
        return f"<GovernanceModelConfig(model='{self.model_name}', provider='{self.provider}')>"


# =============================================================================
# GOVERNANCE MODEL PRICING (AI Gateway-managed)
# =============================================================================

class GovernanceModelPricing(Base):
    """Pricing per model/provider/mode with comprehensive cost columns."""
    __tablename__ = "governance_model_pricing"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)

    model: Mapped[str] = mapped_column(String(255), nullable=False)
    provider: Mapped[str] = mapped_column(String(50), nullable=False)
    mode: Mapped[str] = mapped_column(String(50), nullable=False)

    input_cost_per_token: Mapped[float] = mapped_column(Numeric, nullable=False)
    output_cost_per_token: Mapped[float] = mapped_column(Numeric, nullable=False)

    # Cache costs
    cache_read_input_token_cost: Mapped[Optional[float]] = mapped_column(Numeric, nullable=True)
    cache_creation_input_token_cost: Mapped[Optional[float]] = mapped_column(Numeric, nullable=True)
    cache_read_input_image_token_cost: Mapped[Optional[float]] = mapped_column(Numeric, nullable=True)

    # Image costs
    input_cost_per_image_token: Mapped[Optional[float]] = mapped_column(Numeric, nullable=True)
    output_cost_per_image_token: Mapped[Optional[float]] = mapped_column(Numeric, nullable=True)
    input_cost_per_image: Mapped[Optional[float]] = mapped_column(Numeric, nullable=True)
    output_cost_per_image: Mapped[Optional[float]] = mapped_column(Numeric, nullable=True)

    # Video/audio costs
    input_cost_per_video_per_second: Mapped[Optional[float]] = mapped_column(Numeric, nullable=True)
    input_cost_per_audio_per_second: Mapped[Optional[float]] = mapped_column(Numeric, nullable=True)

    # Character costs
    input_cost_per_character: Mapped[Optional[float]] = mapped_column(Numeric, nullable=True)
    output_cost_per_character: Mapped[Optional[float]] = mapped_column(Numeric, nullable=True)

    # Above 128k token costs
    input_cost_per_token_above128k_tokens: Mapped[Optional[float]] = mapped_column(Numeric, nullable=True)
    output_cost_per_token_above128k_tokens: Mapped[Optional[float]] = mapped_column(Numeric, nullable=True)
    input_cost_per_character_above128k_tokens: Mapped[Optional[float]] = mapped_column(Numeric, nullable=True)
    output_cost_per_character_above128k_tokens: Mapped[Optional[float]] = mapped_column(Numeric, nullable=True)
    input_cost_per_image_above128k_tokens: Mapped[Optional[float]] = mapped_column(Numeric, nullable=True)
    input_cost_per_video_per_second_above128k_tokens: Mapped[Optional[float]] = mapped_column(Numeric, nullable=True)
    input_cost_per_audio_per_second_above128k_tokens: Mapped[Optional[float]] = mapped_column(Numeric, nullable=True)

    # Above 200k token costs
    input_cost_per_token_above_200k_tokens: Mapped[Optional[float]] = mapped_column(Numeric, nullable=True)
    output_cost_per_token_above_200k_tokens: Mapped[Optional[float]] = mapped_column(Numeric, nullable=True)
    cache_creation_input_token_cost_above_200k_tokens: Mapped[Optional[float]] = mapped_column(Numeric, nullable=True)
    cache_read_input_token_cost_above_200k_tokens: Mapped[Optional[float]] = mapped_column(Numeric, nullable=True)

    # Batch costs
    input_cost_per_token_batches: Mapped[Optional[float]] = mapped_column(Numeric, nullable=True)
    output_cost_per_token_batches: Mapped[Optional[float]] = mapped_column(Numeric, nullable=True)

    def __repr__(self) -> str:
        return f"<GovernanceModelPricing(model='{self.model}', provider='{self.provider}')>"


# =============================================================================
# FRAMEWORK CONFIGS (AI Gateway-managed)
# =============================================================================

class FrameworkConfig(Base):
    """Framework-level settings (pricing sync URL, interval)."""
    __tablename__ = "framework_configs"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)

    pricing_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    pricing_sync_interval: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)

    def __repr__(self) -> str:
        return f"<FrameworkConfig(id={self.id})>"


# =============================================================================
# PROJECT AI CONFIGS (DataForge-managed — created via Alembic)
# =============================================================================

class ProjectAIConfig(Base):
    """Per-project AI guardrails and configuration."""
    __tablename__ = "project_ai_configs"

    id: Mapped[str] = mapped_column(
        PGUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )

    project_id: Mapped[str] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False, unique=True
    )

    is_ai_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")

    virtual_key_id: Mapped[Optional[str]] = mapped_column(
        String(255), ForeignKey("governance_virtual_keys.id"), nullable=True
    )
    budget_id: Mapped[Optional[str]] = mapped_column(
        String(255), ForeignKey("governance_budgets.id"), nullable=True
    )
    rate_limit_id: Mapped[Optional[str]] = mapped_column(
        String(255), ForeignKey("governance_rate_limits.id"), nullable=True
    )

    allowed_providers: Mapped[dict] = mapped_column(JSONB, nullable=False, server_default="'[]'")
    allowed_models: Mapped[dict] = mapped_column(JSONB, nullable=False, server_default="'[]'")
    blocked_use_cases: Mapped[dict] = mapped_column(JSONB, nullable=False, server_default="'[]'")

    max_tokens_per_request: Mapped[int] = mapped_column(Integer, nullable=False, server_default="4096")
    max_requests_per_hour: Mapped[int] = mapped_column(Integer, nullable=False, server_default="100")
    require_approval_above_cost: Mapped[Optional[float]] = mapped_column(Numeric(10, 4), nullable=True)
    cooling_off_period_hours: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")

    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_by: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    updated_by: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("NOW()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("NOW()"),
        onupdate=text("NOW()")
    )

    def __repr__(self) -> str:
        return f"<ProjectAIConfig(project_id='{self.project_id}')>"


# =============================================================================
# AI COST ALERTS (DataForge-managed — created via Alembic)
# =============================================================================

class AICostAlert(Base):
    """Cost threshold alerting for platform, project, or virtual key scope."""
    __tablename__ = "ai_cost_alerts"

    id: Mapped[str] = mapped_column(
        PGUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )

    scope: Mapped[str] = mapped_column(String(20), nullable=False)
    scope_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    threshold_amount: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    threshold_type: Mapped[str] = mapped_column(String(20), nullable=False)
    notification_channels: Mapped[dict] = mapped_column(JSONB, nullable=False, server_default="'[\"in_app\"]'")

    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")
    last_triggered_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    created_by: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("NOW()")
    )

    __table_args__ = (
        Index('ix_ai_cost_alerts_scope', 'scope', 'scope_id'),
    )

    def __repr__(self) -> str:
        return f"<AICostAlert(scope='{self.scope}', threshold={self.threshold_amount})>"
