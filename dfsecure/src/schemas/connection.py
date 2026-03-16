"""
DFSecure — Connection Schemas
Pydantic models for connection CRUD operations.
"""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ConnectionCreate(BaseModel):
    name: str = Field(..., max_length=200)
    pod_url: str = Field(..., max_length=500, description="Oracle Fusion pod URL (e.g. https://xxxx-fa-ext.oraclecloud.com)")
    environment: str | None = Field(None, max_length=50, description="DEV / TEST / PROD")
    username: str | None = Field(None, max_length=200)
    password: str | None = Field(None, max_length=500, description="Plaintext — encrypted on save")
    auth_type: str = Field("BASIC", max_length=50, description="BASIC or OAUTH2")
    oauth_client_id: str | None = Field(None, max_length=500)
    oauth_client_secret: str | None = Field(None, max_length=500)
    oauth_token_url: str | None = Field(None, max_length=500)
    proxy_url: str | None = Field(None, max_length=500)
    project_id: str | None = Field(None, description="DASM project UUID to scope this connection")


class ConnectionUpdate(BaseModel):
    name: str | None = Field(None, max_length=200)
    pod_url: str | None = Field(None, max_length=500)
    environment: str | None = Field(None, max_length=50)
    username: str | None = Field(None, max_length=200)
    password: str | None = Field(None, max_length=500)
    auth_type: str | None = Field(None, max_length=50)
    oauth_client_id: str | None = Field(None, max_length=500)
    oauth_client_secret: str | None = Field(None, max_length=500)
    oauth_token_url: str | None = Field(None, max_length=500)
    proxy_url: str | None = Field(None, max_length=500)
    project_id: str | None = None
    is_active: bool | None = None
    monitoring_enabled: bool | None = None
    monitoring_interval_minutes: int | None = None
    leaver_revocation_mode: str | None = None
    leaver_grace_period_days: int | None = None


class ConnectionFromDFMiner(BaseModel):
    dfminer_connection_id: str = Field(..., description="DFMiner connection UUID (same Platform DB)")
    name: str | None = Field(None, max_length=200, description="Override name; defaults to DFMiner connection name")
    environment: str | None = Field(None, max_length=50)
    project_id: str | None = None


class ConnectionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    dfminer_connection_id: str | None = None
    pod_url: str | None = None
    environment: str | None = None
    username: str | None = None
    auth_type: str
    has_password: bool = False
    has_oauth: bool = False
    proxy_url: str | None = None
    project_id: str | None = None
    is_active: bool
    monitoring_enabled: bool = False
    monitoring_interval_minutes: int = 30
    leaver_revocation_mode: str = "MANUAL_REVIEW"
    leaver_grace_period_days: int = 0
    last_monitored_at: datetime | None = None
    last_tested_at: datetime | None = None
    last_test_status: str | None = None
    created_at: datetime
    updated_at: datetime
    created_by: str | None = None


class ConnectionTestResponse(BaseModel):
    success: bool
    message: str
    duration_ms: int | None = None
    server_info: str | None = None


class ConnectionListResponse(BaseModel):
    items: list[ConnectionResponse]
    total: int
