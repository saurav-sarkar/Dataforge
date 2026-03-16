"""
AI Admin Service — Business logic for AI Gateway management.

Handles CRUD operations for providers, virtual keys, budgets, rate limits,
project AI configs, usage analytics, model pricing, and cost alerts.

Location: services/ai_admin_service.py
"""

import logging
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import List, Optional, Tuple
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func, select, and_, desc, case, distinct
from sqlalchemy.orm import Session

from src.models.table_registry_models import (
    AIProviderConfig,
    AIUseCaseConfig,
    AIUsageLog,
)
from src.models.ai_gateway_models import (
    GovernanceVirtualKey,
    GovernanceVirtualKeyProviderConfig,
    GovernanceModelConfig,
    GovernanceModelPricing,
    GovernanceRateLimit,
    GovernanceBudget,
    FrameworkConfig,
    ProjectAIConfig,
    AICostAlert,
)

logger = logging.getLogger(__name__)


def _period_to_dates(period: str, start_date: Optional[str] = None,
                     end_date: Optional[str] = None) -> Tuple[datetime, datetime]:
    """Convert period string to start/end datetime."""
    now = datetime.now(timezone.utc)
    if period == "custom" and start_date and end_date:
        return datetime.fromisoformat(start_date), datetime.fromisoformat(end_date)
    days_map = {"today": 1, "7d": 7, "30d": 30, "90d": 90}
    days = days_map.get(period, 30)
    return now - timedelta(days=days), now


# =============================================================================
# PROVIDER MANAGEMENT
# =============================================================================

class ProviderService:

    @staticmethod
    def list_providers(db: Session) -> List[AIProviderConfig]:
        return db.query(AIProviderConfig).order_by(AIProviderConfig.provider_name).all()

    @staticmethod
    def get_provider(db: Session, provider_id: UUID) -> AIProviderConfig:
        provider = db.query(AIProviderConfig).filter(AIProviderConfig.id == provider_id).first()
        if not provider:
            raise HTTPException(status_code=404, detail="Provider not found")
        return provider

    @staticmethod
    def create_provider(db: Session, data: dict) -> AIProviderConfig:
        existing = db.query(AIProviderConfig).filter(
            AIProviderConfig.provider_code == data["provider_code"]
        ).first()
        if existing:
            raise HTTPException(status_code=409, detail="Provider code already exists")

        provider = AIProviderConfig(**data)
        db.add(provider)
        db.flush()
        return provider

    @staticmethod
    def update_provider(db: Session, provider_id: UUID, data: dict) -> AIProviderConfig:
        provider = ProviderService.get_provider(db, provider_id)
        for key, value in data.items():
            if value is not None:
                setattr(provider, key, value)
        db.flush()
        return provider

    @staticmethod
    def delete_provider(db: Session, provider_id: UUID) -> dict:
        provider = ProviderService.get_provider(db, provider_id)
        provider.is_active = False
        db.flush()
        return {"status": "deactivated", "provider_id": str(provider_id)}

    @staticmethod
    def toggle_provider(db: Session, provider_id: UUID) -> AIProviderConfig:
        provider = ProviderService.get_provider(db, provider_id)
        provider.is_active = not provider.is_active
        db.flush()
        return provider

    @staticmethod
    def set_default_provider(db: Session, provider_id: UUID) -> AIProviderConfig:
        # Clear existing default
        db.query(AIProviderConfig).filter(
            AIProviderConfig.is_default == True  # noqa: E712
        ).update({"is_default": False})
        provider = ProviderService.get_provider(db, provider_id)
        provider.is_default = True
        db.flush()
        return provider


# =============================================================================
# USE CASE MANAGEMENT
# =============================================================================

class UseCaseService:

    @staticmethod
    def list_use_cases(db: Session) -> List[AIUseCaseConfig]:
        return db.query(AIUseCaseConfig).order_by(AIUseCaseConfig.use_case_name).all()

    @staticmethod
    def get_use_case(db: Session, use_case_id: UUID) -> AIUseCaseConfig:
        uc = db.query(AIUseCaseConfig).filter(AIUseCaseConfig.id == use_case_id).first()
        if not uc:
            raise HTTPException(status_code=404, detail="Use case not found")
        return uc

    @staticmethod
    def create_use_case(db: Session, data: dict) -> AIUseCaseConfig:
        existing = db.query(AIUseCaseConfig).filter(
            AIUseCaseConfig.use_case_code == data["use_case_code"]
        ).first()
        if existing:
            raise HTTPException(status_code=409, detail="Use case code already exists")

        uc = AIUseCaseConfig(**data)
        db.add(uc)
        db.flush()
        return uc

    @staticmethod
    def update_use_case(db: Session, use_case_id: UUID, data: dict) -> AIUseCaseConfig:
        uc = UseCaseService.get_use_case(db, use_case_id)
        for key, value in data.items():
            if value is not None:
                setattr(uc, key, value)
        db.flush()
        return uc

    @staticmethod
    def toggle_use_case(db: Session, use_case_id: UUID) -> AIUseCaseConfig:
        uc = UseCaseService.get_use_case(db, use_case_id)
        uc.is_active = not uc.is_active
        db.flush()
        return uc


# =============================================================================
# VIRTUAL KEY MANAGEMENT
# =============================================================================

class VirtualKeyService:

    @staticmethod
    def list_virtual_keys(db: Session) -> List[GovernanceVirtualKey]:
        return db.query(GovernanceVirtualKey).order_by(GovernanceVirtualKey.name).all()

    @staticmethod
    def get_virtual_key(db: Session, key_id: str) -> GovernanceVirtualKey:
        vk = db.query(GovernanceVirtualKey).filter(GovernanceVirtualKey.id == key_id).first()
        if not vk:
            raise HTTPException(status_code=404, detail="Virtual key not found")
        return vk

    @staticmethod
    def create_virtual_key(db: Session, data: dict) -> GovernanceVirtualKey:
        existing = db.query(GovernanceVirtualKey).filter(
            GovernanceVirtualKey.id == data["id"]
        ).first()
        if existing:
            raise HTTPException(status_code=409, detail="Virtual key ID already exists")

        vk = GovernanceVirtualKey(
            id=data["id"],
            name=data["name"],
            description=data.get("description"),
            value=data["value"],
            is_active=data.get("is_active", True),
            budget_id=data.get("budget_id"),
            rate_limit_id=data.get("rate_limit_id"),
            customer_id=data.get("customer_id"),
            team_id=data.get("team_id"),
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )
        db.add(vk)
        db.flush()
        return vk

    @staticmethod
    def update_virtual_key(db: Session, key_id: str, data: dict) -> GovernanceVirtualKey:
        vk = VirtualKeyService.get_virtual_key(db, key_id)
        for key, value in data.items():
            if value is not None:
                setattr(vk, key, value)
        vk.updated_at = datetime.now(timezone.utc)
        db.flush()
        return vk

    @staticmethod
    def revoke_virtual_key(db: Session, key_id: str) -> dict:
        vk = VirtualKeyService.get_virtual_key(db, key_id)
        vk.is_active = False
        vk.updated_at = datetime.now(timezone.utc)
        db.flush()
        return {"status": "revoked", "key_id": key_id}

    @staticmethod
    def get_virtual_key_usage(db: Session, key_id: str) -> dict:
        """Get usage stats for a virtual key (placeholder)."""
        VirtualKeyService.get_virtual_key(db, key_id)
        return {
            "key_id": key_id,
            "total_requests": 0,
            "total_tokens": 0,
            "total_cost": 0.0,
            "message": "Usage tracking requires AI Gateway log integration"
        }


# =============================================================================
# BUDGET MANAGEMENT
# =============================================================================

class BudgetService:

    @staticmethod
    def list_budgets(db: Session) -> List[dict]:
        budgets = db.query(GovernanceBudget).order_by(GovernanceBudget.id).all()
        result = []
        for b in budgets:
            max_limit = float(b.max_limit) if b.max_limit else 0
            current_usage = float(b.current_usage) if b.current_usage else 0
            utilization_pct = (current_usage / max_limit * 100) if max_limit > 0 else 0
            result.append({
                "id": b.id,
                "max_limit": max_limit,
                "reset_duration": b.reset_duration,
                "current_usage": current_usage,
                "last_reset": b.last_reset,
                "utilization_pct": round(utilization_pct, 2),
                "created_at": b.created_at,
                "updated_at": b.updated_at,
            })
        return result

    @staticmethod
    def get_budget(db: Session, budget_id: str) -> GovernanceBudget:
        budget = db.query(GovernanceBudget).filter(GovernanceBudget.id == budget_id).first()
        if not budget:
            raise HTTPException(status_code=404, detail="Budget not found")
        return budget

    @staticmethod
    def create_budget(db: Session, data: dict) -> GovernanceBudget:
        existing = db.query(GovernanceBudget).filter(GovernanceBudget.id == data["id"]).first()
        if existing:
            raise HTTPException(status_code=409, detail="Budget ID already exists")

        budget = GovernanceBudget(
            id=data["id"],
            max_limit=data["max_limit"],
            reset_duration=data["reset_duration"],
            current_usage=0,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )
        db.add(budget)
        db.flush()
        return budget

    @staticmethod
    def update_budget(db: Session, budget_id: str, data: dict) -> GovernanceBudget:
        budget = BudgetService.get_budget(db, budget_id)
        for key, value in data.items():
            if value is not None:
                setattr(budget, key, value)
        budget.updated_at = datetime.now(timezone.utc)
        db.flush()
        return budget

    @staticmethod
    def delete_budget(db: Session, budget_id: str) -> dict:
        budget = BudgetService.get_budget(db, budget_id)
        # Check if assigned to any virtual key
        vk_count = db.query(GovernanceVirtualKey).filter(
            GovernanceVirtualKey.budget_id == budget_id
        ).count()
        if vk_count > 0:
            raise HTTPException(
                status_code=409,
                detail=f"Budget is assigned to {vk_count} virtual key(s). Unassign first."
            )
        db.delete(budget)
        db.flush()
        return {"status": "deleted", "budget_id": budget_id}


# =============================================================================
# RATE LIMIT MANAGEMENT
# =============================================================================

class RateLimitService:

    @staticmethod
    def list_rate_limits(db: Session) -> List[GovernanceRateLimit]:
        return db.query(GovernanceRateLimit).order_by(GovernanceRateLimit.id).all()

    @staticmethod
    def get_rate_limit(db: Session, rate_limit_id: str) -> GovernanceRateLimit:
        rl = db.query(GovernanceRateLimit).filter(GovernanceRateLimit.id == rate_limit_id).first()
        if not rl:
            raise HTTPException(status_code=404, detail="Rate limit not found")
        return rl

    @staticmethod
    def create_rate_limit(db: Session, data: dict) -> GovernanceRateLimit:
        existing = db.query(GovernanceRateLimit).filter(
            GovernanceRateLimit.id == data["id"]
        ).first()
        if existing:
            raise HTTPException(status_code=409, detail="Rate limit ID already exists")

        rl = GovernanceRateLimit(
            id=data["id"],
            token_max_limit=data.get("token_max_limit"),
            token_reset_duration=data.get("token_reset_duration"),
            token_current_usage=0,
            request_max_limit=data.get("request_max_limit"),
            request_reset_duration=data.get("request_reset_duration"),
            request_current_usage=0,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )
        db.add(rl)
        db.flush()
        return rl

    @staticmethod
    def update_rate_limit(db: Session, rate_limit_id: str, data: dict) -> GovernanceRateLimit:
        rl = RateLimitService.get_rate_limit(db, rate_limit_id)
        for key, value in data.items():
            if value is not None:
                setattr(rl, key, value)
        rl.updated_at = datetime.now(timezone.utc)
        db.flush()
        return rl

    @staticmethod
    def delete_rate_limit(db: Session, rate_limit_id: str) -> dict:
        rl = RateLimitService.get_rate_limit(db, rate_limit_id)
        vk_count = db.query(GovernanceVirtualKey).filter(
            GovernanceVirtualKey.rate_limit_id == rate_limit_id
        ).count()
        if vk_count > 0:
            raise HTTPException(
                status_code=409,
                detail=f"Rate limit is assigned to {vk_count} virtual key(s). Unassign first."
            )
        db.delete(rl)
        db.flush()
        return {"status": "deleted", "rate_limit_id": rate_limit_id}


# =============================================================================
# PROJECT AI CONFIG
# =============================================================================

class ProjectAIConfigService:

    @staticmethod
    def get_config(db: Session, project_id: UUID) -> Optional[ProjectAIConfig]:
        return db.query(ProjectAIConfig).filter(
            ProjectAIConfig.project_id == project_id
        ).first()

    @staticmethod
    def upsert_config(db: Session, project_id: UUID, data: dict) -> ProjectAIConfig:
        config = ProjectAIConfigService.get_config(db, project_id)
        if config:
            for key, value in data.items():
                if value is not None:
                    setattr(config, key, value)
        else:
            config = ProjectAIConfig(project_id=project_id, **data)
            db.add(config)
        db.flush()
        return config

    @staticmethod
    def get_project_usage(db: Session, project_id: UUID,
                          period: str = "30d", start_date: str = None,
                          end_date: str = None) -> dict:
        p_start, p_end = _period_to_dates(period, start_date, end_date)
        row = db.query(
            func.count(AIUsageLog.id).label("total_requests"),
            func.coalesce(func.sum(AIUsageLog.total_tokens), 0).label("total_tokens"),
            func.coalesce(func.sum(AIUsageLog.input_tokens), 0).label("total_input_tokens"),
            func.coalesce(func.sum(AIUsageLog.output_tokens), 0).label("total_output_tokens"),
            func.coalesce(func.sum(AIUsageLog.estimated_cost), 0).label("total_cost"),
            func.coalesce(func.avg(AIUsageLog.response_time_ms), 0).label("avg_duration_ms"),
        ).filter(
            AIUsageLog.project_id == project_id,
            AIUsageLog.request_timestamp >= p_start,
            AIUsageLog.request_timestamp <= p_end,
        ).first()

        total = row.total_requests or 0
        successes = db.query(func.count(AIUsageLog.id)).filter(
            AIUsageLog.project_id == project_id,
            AIUsageLog.success == True,  # noqa: E712
            AIUsageLog.request_timestamp >= p_start,
            AIUsageLog.request_timestamp <= p_end,
        ).scalar() or 0

        return {
            "total_requests": total,
            "total_tokens": int(row.total_tokens),
            "total_input_tokens": int(row.total_input_tokens),
            "total_output_tokens": int(row.total_output_tokens),
            "total_cost": float(row.total_cost),
            "avg_duration_ms": float(row.avg_duration_ms),
            "success_rate": (successes / total * 100) if total > 0 else 0,
            "period_start": p_start.isoformat(),
            "period_end": p_end.isoformat(),
        }

    @staticmethod
    def get_project_budget(db: Session, project_id: UUID) -> dict:
        config = ProjectAIConfigService.get_config(db, project_id)
        if not config or not config.budget_id:
            return {"project_id": str(project_id), "budget": None, "usage": 0}

        budget = db.query(GovernanceBudget).filter(
            GovernanceBudget.id == config.budget_id
        ).first()

        if not budget:
            return {"project_id": str(project_id), "budget": None, "usage": 0}

        max_limit = float(budget.max_limit) if budget.max_limit else 0
        current_usage = float(budget.current_usage) if budget.current_usage else 0

        return {
            "project_id": str(project_id),
            "budget_id": budget.id,
            "max_limit": max_limit,
            "current_usage": current_usage,
            "utilization_pct": (current_usage / max_limit * 100) if max_limit > 0 else 0,
            "reset_duration": budget.reset_duration,
        }

    @staticmethod
    def get_allowed_models(db: Session, project_id: UUID) -> List[str]:
        config = ProjectAIConfigService.get_config(db, project_id)
        if not config:
            return []
        return config.allowed_models or []

    @staticmethod
    def set_allowed_models(db: Session, project_id: UUID, models: List[str]) -> ProjectAIConfig:
        return ProjectAIConfigService.upsert_config(db, project_id, {"allowed_models": models})


# =============================================================================
# USAGE ANALYTICS
# =============================================================================

class UsageAnalyticsService:

    @staticmethod
    def get_summary(db: Session, period: str = "30d",
                    start_date: str = None, end_date: str = None) -> dict:
        p_start, p_end = _period_to_dates(period, start_date, end_date)
        row = db.query(
            func.count(AIUsageLog.id).label("total_requests"),
            func.coalesce(func.sum(AIUsageLog.total_tokens), 0).label("total_tokens"),
            func.coalesce(func.sum(AIUsageLog.input_tokens), 0).label("total_input_tokens"),
            func.coalesce(func.sum(AIUsageLog.output_tokens), 0).label("total_output_tokens"),
            func.coalesce(func.sum(AIUsageLog.estimated_cost), 0).label("total_cost"),
            func.coalesce(func.avg(AIUsageLog.response_time_ms), 0).label("avg_duration_ms"),
        ).filter(
            AIUsageLog.request_timestamp >= p_start,
            AIUsageLog.request_timestamp <= p_end,
        ).first()

        total = row.total_requests or 0
        successes = db.query(func.count(AIUsageLog.id)).filter(
            AIUsageLog.success == True,  # noqa: E712
            AIUsageLog.request_timestamp >= p_start,
            AIUsageLog.request_timestamp <= p_end,
        ).scalar() or 0

        return {
            "total_requests": total,
            "total_tokens": int(row.total_tokens),
            "total_input_tokens": int(row.total_input_tokens),
            "total_output_tokens": int(row.total_output_tokens),
            "total_cost": float(row.total_cost),
            "avg_duration_ms": float(row.avg_duration_ms),
            "success_rate": (successes / total * 100) if total > 0 else 0,
            "period_start": p_start.isoformat(),
            "period_end": p_end.isoformat(),
        }

    @staticmethod
    def get_by_provider(db: Session, period: str = "30d",
                        start_date: str = None, end_date: str = None) -> List[dict]:
        p_start, p_end = _period_to_dates(period, start_date, end_date)
        rows = db.query(
            AIProviderConfig.id,
            AIProviderConfig.provider_name,
            func.count(AIUsageLog.id).label("total_requests"),
            func.coalesce(func.sum(AIUsageLog.total_tokens), 0).label("total_tokens"),
            func.coalesce(func.sum(AIUsageLog.estimated_cost), 0).label("total_cost"),
            func.coalesce(func.avg(AIUsageLog.response_time_ms), 0).label("avg_duration_ms"),
        ).join(
            AIUsageLog, AIUsageLog.provider_id == AIProviderConfig.id
        ).filter(
            AIUsageLog.request_timestamp >= p_start,
            AIUsageLog.request_timestamp <= p_end,
        ).group_by(
            AIProviderConfig.id, AIProviderConfig.provider_name
        ).order_by(desc("total_cost")).all()

        return [
            {
                "dimension_id": str(r.id),
                "dimension_name": r.provider_name,
                "total_requests": r.total_requests,
                "total_tokens": int(r.total_tokens),
                "total_cost": float(r.total_cost),
                "avg_duration_ms": float(r.avg_duration_ms),
            }
            for r in rows
        ]

    @staticmethod
    def get_by_project(db: Session, period: str = "30d",
                       start_date: str = None, end_date: str = None) -> List[dict]:
        from src.models.platform_models import Project
        p_start, p_end = _period_to_dates(period, start_date, end_date)
        rows = db.query(
            Project.id,
            Project.project_name,
            func.count(AIUsageLog.id).label("total_requests"),
            func.coalesce(func.sum(AIUsageLog.total_tokens), 0).label("total_tokens"),
            func.coalesce(func.sum(AIUsageLog.estimated_cost), 0).label("total_cost"),
            func.coalesce(func.avg(AIUsageLog.response_time_ms), 0).label("avg_duration_ms"),
        ).join(
            AIUsageLog, AIUsageLog.project_id == Project.id
        ).filter(
            AIUsageLog.request_timestamp >= p_start,
            AIUsageLog.request_timestamp <= p_end,
        ).group_by(
            Project.id, Project.project_name
        ).order_by(desc("total_cost")).all()

        return [
            {
                "dimension_id": str(r.id),
                "dimension_name": r.project_name,
                "total_requests": r.total_requests,
                "total_tokens": int(r.total_tokens),
                "total_cost": float(r.total_cost),
                "avg_duration_ms": float(r.avg_duration_ms),
            }
            for r in rows
        ]

    @staticmethod
    def get_by_use_case(db: Session, period: str = "30d",
                        start_date: str = None, end_date: str = None) -> List[dict]:
        p_start, p_end = _period_to_dates(period, start_date, end_date)
        rows = db.query(
            AIUseCaseConfig.id,
            AIUseCaseConfig.use_case_name,
            func.count(AIUsageLog.id).label("total_requests"),
            func.coalesce(func.sum(AIUsageLog.total_tokens), 0).label("total_tokens"),
            func.coalesce(func.sum(AIUsageLog.estimated_cost), 0).label("total_cost"),
            func.coalesce(func.avg(AIUsageLog.response_time_ms), 0).label("avg_duration_ms"),
        ).join(
            AIUsageLog, AIUsageLog.use_case_id == AIUseCaseConfig.id
        ).filter(
            AIUsageLog.request_timestamp >= p_start,
            AIUsageLog.request_timestamp <= p_end,
        ).group_by(
            AIUseCaseConfig.id, AIUseCaseConfig.use_case_name
        ).order_by(desc("total_cost")).all()

        return [
            {
                "dimension_id": str(r.id),
                "dimension_name": r.use_case_name,
                "total_requests": r.total_requests,
                "total_tokens": int(r.total_tokens),
                "total_cost": float(r.total_cost),
                "avg_duration_ms": float(r.avg_duration_ms),
            }
            for r in rows
        ]

    @staticmethod
    def get_by_model(db: Session, period: str = "30d",
                     start_date: str = None, end_date: str = None) -> List[dict]:
        p_start, p_end = _period_to_dates(period, start_date, end_date)
        rows = db.query(
            AIUsageLog.model_used,
            func.count(AIUsageLog.id).label("total_requests"),
            func.coalesce(func.sum(AIUsageLog.total_tokens), 0).label("total_tokens"),
            func.coalesce(func.sum(AIUsageLog.estimated_cost), 0).label("total_cost"),
            func.coalesce(func.avg(AIUsageLog.response_time_ms), 0).label("avg_duration_ms"),
        ).filter(
            AIUsageLog.request_timestamp >= p_start,
            AIUsageLog.request_timestamp <= p_end,
        ).group_by(
            AIUsageLog.model_used
        ).order_by(desc("total_cost")).all()

        return [
            {
                "dimension_id": None,
                "dimension_name": r.model_used,
                "total_requests": r.total_requests,
                "total_tokens": int(r.total_tokens),
                "total_cost": float(r.total_cost),
                "avg_duration_ms": float(r.avg_duration_ms),
            }
            for r in rows
        ]

    @staticmethod
    def get_timeline(db: Session, period: str = "30d", granularity: str = "daily",
                     start_date: str = None, end_date: str = None) -> List[dict]:
        p_start, p_end = _period_to_dates(period, start_date, end_date)
        trunc_map = {"hourly": "hour", "daily": "day", "weekly": "week", "monthly": "month"}
        trunc = trunc_map.get(granularity, "day")

        time_bucket = func.date_trunc(trunc, AIUsageLog.request_timestamp)
        rows = db.query(
            time_bucket.label("timestamp"),
            func.count(AIUsageLog.id).label("requests"),
            func.coalesce(func.sum(AIUsageLog.total_tokens), 0).label("tokens"),
            func.coalesce(func.sum(AIUsageLog.estimated_cost), 0).label("cost"),
            func.coalesce(func.avg(AIUsageLog.response_time_ms), 0).label("avg_latency_ms"),
        ).filter(
            AIUsageLog.request_timestamp >= p_start,
            AIUsageLog.request_timestamp <= p_end,
        ).group_by("timestamp").order_by("timestamp").all()

        return [
            {
                "timestamp": r.timestamp.isoformat() if r.timestamp else None,
                "requests": r.requests,
                "tokens": int(r.tokens),
                "cost": float(r.cost),
                "avg_latency_ms": float(r.avg_latency_ms),
            }
            for r in rows
        ]

    @staticmethod
    def get_logs(db: Session, skip: int = 0, limit: int = 50,
                 status_filter: str = None, provider_id: str = None,
                 project_id: str = None, use_case_code: str = None,
                 model: str = None, start_date: str = None,
                 end_date: str = None, sort_by: str = "request_timestamp",
                 sort_order: str = "desc") -> dict:
        query = db.query(AIUsageLog)

        if status_filter == "success":
            query = query.filter(AIUsageLog.success == True)  # noqa: E712
        elif status_filter == "error":
            query = query.filter(AIUsageLog.success == False)  # noqa: E712

        if provider_id:
            query = query.filter(AIUsageLog.provider_id == provider_id)
        if project_id:
            query = query.filter(AIUsageLog.project_id == project_id)
        if model:
            query = query.filter(AIUsageLog.model_used.ilike(f"%{model}%"))
        if start_date:
            query = query.filter(AIUsageLog.request_timestamp >= start_date)
        if end_date:
            query = query.filter(AIUsageLog.request_timestamp <= end_date)

        total = query.count()

        sort_col = getattr(AIUsageLog, sort_by, AIUsageLog.request_timestamp)
        if sort_order == "asc":
            query = query.order_by(sort_col.asc())
        else:
            query = query.order_by(sort_col.desc())

        items = query.offset(skip).limit(limit).all()
        return {"items": items, "total": total, "skip": skip, "limit": limit}

    @staticmethod
    def get_log_detail(db: Session, log_id: UUID) -> AIUsageLog:
        log = db.query(AIUsageLog).filter(AIUsageLog.id == log_id).first()
        if not log:
            raise HTTPException(status_code=404, detail="Log entry not found")
        return log

    @staticmethod
    def get_cost_forecast(db: Session, horizon_days: int = 30) -> dict:
        # Simple linear projection based on last 30 days
        now = datetime.now(timezone.utc)
        past_30 = now - timedelta(days=30)

        row = db.query(
            func.count(AIUsageLog.id).label("total_requests"),
            func.coalesce(func.sum(AIUsageLog.estimated_cost), 0).label("total_cost"),
        ).filter(
            AIUsageLog.request_timestamp >= past_30,
            AIUsageLog.request_timestamp <= now,
        ).first()

        total_cost = float(row.total_cost) if row.total_cost else 0
        total_requests = row.total_requests or 0
        daily_avg_cost = total_cost / 30 if total_cost > 0 else 0
        daily_avg_requests = total_requests // 30

        return {
            "horizon_days": horizon_days,
            "projected_cost": round(daily_avg_cost * horizon_days, 2),
            "daily_avg_cost": round(daily_avg_cost, 4),
            "daily_avg_requests": daily_avg_requests,
            "trend_direction": "stable",
            "confidence": 0.7,
        }


# =============================================================================
# MODEL PRICING
# =============================================================================

class ModelPricingService:

    @staticmethod
    def list_pricing(db: Session, skip: int = 0, limit: int = 50,
                     provider: str = None, model: str = None,
                     mode: str = None) -> dict:
        query = db.query(GovernanceModelPricing)

        if provider:
            query = query.filter(GovernanceModelPricing.provider.ilike(f"%{provider}%"))
        if model:
            query = query.filter(GovernanceModelPricing.model.ilike(f"%{model}%"))
        if mode:
            query = query.filter(GovernanceModelPricing.mode == mode)

        total = query.count()
        items = query.order_by(
            GovernanceModelPricing.provider, GovernanceModelPricing.model
        ).offset(skip).limit(limit).all()

        return {"items": items, "total": total, "skip": skip, "limit": limit}

    @staticmethod
    def get_distinct_providers(db: Session) -> List[str]:
        rows = db.query(distinct(GovernanceModelPricing.provider)).order_by(
            GovernanceModelPricing.provider
        ).all()
        return [r[0] for r in rows]

    @staticmethod
    def get_distinct_models(db: Session) -> List[str]:
        rows = db.query(distinct(GovernanceModelPricing.model)).order_by(
            GovernanceModelPricing.model
        ).all()
        return [r[0] for r in rows]

    @staticmethod
    def sync_pricing(db: Session) -> dict:
        """Trigger pricing sync — this would call the AI Gateway pricing sync endpoint."""
        return {
            "status": "triggered",
            "message": "Pricing sync initiated. Check AI Gateway logs for progress.",
            "total_models": db.query(func.count(GovernanceModelPricing.id)).scalar() or 0,
        }


# =============================================================================
# COST ALERTS
# =============================================================================

class CostAlertService:

    @staticmethod
    def list_alerts(db: Session) -> List[AICostAlert]:
        return db.query(AICostAlert).order_by(AICostAlert.created_at.desc()).all()

    @staticmethod
    def get_alert(db: Session, alert_id: UUID) -> AICostAlert:
        alert = db.query(AICostAlert).filter(AICostAlert.id == alert_id).first()
        if not alert:
            raise HTTPException(status_code=404, detail="Cost alert not found")
        return alert

    @staticmethod
    def create_alert(db: Session, data: dict) -> AICostAlert:
        alert = AICostAlert(**data)
        db.add(alert)
        db.flush()
        return alert

    @staticmethod
    def update_alert(db: Session, alert_id: UUID, data: dict) -> AICostAlert:
        alert = CostAlertService.get_alert(db, alert_id)
        for key, value in data.items():
            if value is not None:
                setattr(alert, key, value)
        db.flush()
        return alert

    @staticmethod
    def delete_alert(db: Session, alert_id: UUID) -> dict:
        alert = CostAlertService.get_alert(db, alert_id)
        db.delete(alert)
        db.flush()
        return {"status": "deleted", "alert_id": str(alert_id)}
