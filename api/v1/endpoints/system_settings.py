"""
DataForge AI — System Settings API Endpoints
GET/PUT settings by category, bulk update.
Seeding happens at app startup (FastAPI lifespan), NOT per-request.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from src.core.database import get_platform_db
from api.dependencies.auth import get_current_user
from schemas.system_settings_schemas import (
    SettingsCategoryListResponse,
    SettingsCategorySummary,
    CategorySettingsResponse,
    SystemSettingResponse,
    BulkSettingUpdate,
    BulkUpdateResponse,
    SettingUpdate,
)
from services.system_settings_service import (
    seed_settings,
    get_categories,
    get_settings_by_category,
    get_all_settings,
    update_setting,
    bulk_update_category,
)

router = APIRouter(prefix="/system-settings", tags=["System Settings"])


# ─── List Categories ─────────────────────────────────────

@router.get("/categories", response_model=SettingsCategoryListResponse)
def list_categories(
    db: Session = Depends(get_platform_db),
    current_user=Depends(get_current_user),
):
    """List all setting categories with counts."""
    cats = get_categories(db)
    return SettingsCategoryListResponse(
        categories=[SettingsCategorySummary(**c) for c in cats]
    )


# ─── Get All Settings (grouped) ─────────────────────────

@router.get("/all")
def get_all(
    db: Session = Depends(get_platform_db),
    current_user=Depends(get_current_user),
):
    """Get all settings grouped by category. Secrets are masked."""
    return get_all_settings(db, mask_secrets=True)


# ─── Get Settings by Category ────────────────────────────

@router.get("/category/{category}", response_model=CategorySettingsResponse)
def get_category(
    category: str,
    db: Session = Depends(get_platform_db),
    current_user=Depends(get_current_user),
):
    """Get all settings for a specific category."""
    result = get_settings_by_category(db, category, mask_secrets=True)
    if not result:
        raise HTTPException(status_code=404, detail=f"Category '{category}' not found")
    return CategorySettingsResponse(**result)


# ─── Bulk Update Category ────────────────────────────────

@router.put("/category/{category}", response_model=BulkUpdateResponse)
def update_category(
    category: str,
    body: BulkSettingUpdate,
    db: Session = Depends(get_platform_db),
    current_user=Depends(get_current_user),
):
    """Bulk update settings for a category. Send { "settings": { "KEY": "value", ... } }"""
    username = getattr(current_user, "username", None) or getattr(current_user, "full_name", "system")
    try:
        updated = bulk_update_category(db, category, body.settings, updated_by=username)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # Return refreshed category data
    refreshed = get_settings_by_category(db, category, mask_secrets=True)
    return BulkUpdateResponse(
        category=category,
        updated_count=len(updated),
        settings=[SystemSettingResponse(**s) for s in refreshed["settings"]],
    )


# ─── Update Single Setting ───────────────────────────────

@router.put("/{setting_id}")
def update_single(
    setting_id: str,
    body: SettingUpdate,
    db: Session = Depends(get_platform_db),
    current_user=Depends(get_current_user),
):
    """Update a single setting by ID."""
    username = getattr(current_user, "username", None) or getattr(current_user, "full_name", "system")
    try:
        setting = update_setting(db, setting_id, body.setting_value, updated_by=username)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    if not setting:
        raise HTTPException(status_code=404, detail="Setting not found")

    return {"status": "updated", "setting_key": setting.setting_key}


# ─── Manual Seed (admin utility) ─────────────────────────

@router.post("/seed")
def trigger_seed(
    db: Session = Depends(get_platform_db),
    current_user=Depends(get_current_user),
):
    """Manually trigger seeding (only inserts if table is empty)."""
    count = seed_settings(db)
    return {"status": "ok", "seeded": count}
