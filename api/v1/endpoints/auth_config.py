"""
Auth Configuration Endpoint
Public (no auth required) — returns Auth0 config and session timeout settings.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src.core.database import get_platform_db as get_db
from services.system_settings_service import get_setting_value
from schemas.user_schemas import SessionConfigResponse

router = APIRouter(prefix="/auth", tags=["Authentication Config"])


@router.get("/config")
def get_auth_config(db: Session = Depends(get_db)):
    """
    Public endpoint — no auth required.
    Returns the Auth0 configuration needed by the frontend to initialize
    the Auth0 SPA SDK and render the correct login UI.
    """
    auth0_enabled = get_setting_value(db, "authentication", "AUTH0_ENABLED", "false").lower() == "true"
    local_login_enabled = get_setting_value(db, "authentication", "LOCAL_LOGIN_ENABLED", "true").lower() == "true"

    return {
        "auth0_enabled": auth0_enabled,
        "auth0_domain": get_setting_value(db, "authentication", "AUTH0_DOMAIN", ""),
        "auth0_client_id": get_setting_value(db, "authentication", "AUTH0_CLIENT_ID", ""),
        "auth0_audience": get_setting_value(db, "authentication", "AUTH0_API_IDENTIFIER", ""),
        "local_login_enabled": local_login_enabled,
    }


@router.get("/session-config", response_model=SessionConfigResponse)
def get_session_config(db: Session = Depends(get_db)):
    """
    Public endpoint — returns session timeout configuration.
    Called by frontend on app init to configure idle detection.
    """
    token_ttl = int(get_setting_value(db, "authentication", "SESSION_TOKEN_TTL_MINUTES", "60"))
    idle_timeout = int(get_setting_value(db, "authentication", "SESSION_IDLE_TIMEOUT_MINUTES", "30"))
    warning_buffer = int(get_setting_value(db, "authentication", "SESSION_WARNING_BUFFER_MINUTES", "2"))

    return SessionConfigResponse(
        token_ttl_minutes=token_ttl,
        idle_timeout_minutes=idle_timeout,
        warning_buffer_minutes=warning_buffer,
    )
