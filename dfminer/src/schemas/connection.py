"""
DFMiner — Connection schemas (Pydantic v2).
Universal connection model supporting all source system types.
"""
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class ProxyConfigInput(BaseModel):
    """Proxy configuration for connection create/update."""
    proxy_url: Optional[str] = Field(None, max_length=500)
    proxy_username: Optional[str] = Field(None, max_length=200)
    proxy_password: Optional[str] = None
    proxy_no_verify_ssl: bool = False


class OAuthConfigInput(BaseModel):
    """OAuth2 Client Credentials for connection create/update."""
    oauth_client_id: Optional[str] = Field(None, max_length=200)
    oauth_client_secret: Optional[str] = None
    oauth_token_url: Optional[str] = Field(None, max_length=500)
    oauth_scope: Optional[str] = Field(None, max_length=200)


class MFASetupResponse(BaseModel):
    """Response from MFA setup — includes provisioning URI for QR code."""
    mfa_enabled: bool
    provisioning_uri: Optional[str] = None
    message: str


class MFAVerifyRequest(BaseModel):
    """TOTP code verification request."""
    code: str = Field(..., min_length=6, max_length=6, pattern=r"^\d{6}$")


class ConnectionCreate(BaseModel):
    name: str = Field(..., max_length=200)
    description: Optional[str] = None
    # Universal fields
    connector_type: str = Field("ORACLE_FUSION", max_length=50)
    adapter_type: str = Field("BIP_SOAP", max_length=50)
    # Oracle Fusion uses pod_url; others use hostname/port/database
    pod_url: Optional[str] = Field(None, max_length=500)
    hostname: Optional[str] = Field(None, max_length=500)
    port: Optional[int] = Field(None, ge=1, le=65535)
    database_name: Optional[str] = Field(None, max_length=200)
    schema_name: Optional[str] = Field(None, max_length=200)
    connection_string: Optional[str] = Field(None, max_length=1000)
    api_key: Optional[str] = None
    api_key_header: str = Field("X-API-Key", max_length=100)
    adapter_config: Optional[dict[str, Any]] = None
    batch_size: int = Field(5000, ge=100, le=100000)
    erp_system_id: Optional[str] = None
    environment: str = Field("DEV", pattern=r"^(DEV|TEST|UAT|PROD)$")
    username: str = Field(..., max_length=200)
    password: str = Field(..., min_length=1)
    query_timeout_seconds: int = Field(300, ge=10, le=3600)
    max_rows: int = Field(100000, ge=1, le=1000000)
    project_id: Optional[str] = None
    # Optional proxy config
    proxy: Optional[ProxyConfigInput] = None
    # Optional OAuth2 config (for auth_type=OAUTH)
    oauth: Optional[OAuthConfigInput] = None


class ConnectionUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = None
    connector_type: Optional[str] = Field(None, max_length=50)
    adapter_type: Optional[str] = Field(None, max_length=50)
    pod_url: Optional[str] = Field(None, max_length=500)
    hostname: Optional[str] = Field(None, max_length=500)
    port: Optional[int] = Field(None, ge=1, le=65535)
    database_name: Optional[str] = Field(None, max_length=200)
    schema_name: Optional[str] = Field(None, max_length=200)
    connection_string: Optional[str] = Field(None, max_length=1000)
    api_key: Optional[str] = None
    api_key_header: Optional[str] = Field(None, max_length=100)
    adapter_config: Optional[dict[str, Any]] = None
    batch_size: Optional[int] = Field(None, ge=100, le=100000)
    erp_system_id: Optional[str] = None
    environment: Optional[str] = Field(None, pattern=r"^(DEV|TEST|UAT|PROD)$")
    username: Optional[str] = Field(None, max_length=200)
    password: Optional[str] = None
    query_timeout_seconds: Optional[int] = Field(None, ge=10, le=3600)
    max_rows: Optional[int] = Field(None, ge=1, le=1000000)
    project_id: Optional[str] = None
    is_active: Optional[bool] = None
    # Optional proxy config
    proxy: Optional[ProxyConfigInput] = None
    # Optional OAuth2 config
    oauth: Optional[OAuthConfigInput] = None
    # MFA toggle
    mfa_enabled: Optional[bool] = None


class ConnectionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    description: Optional[str]
    # Universal fields
    connector_type: str = "ORACLE_FUSION"
    adapter_type: str = "BIP_SOAP"
    hostname: Optional[str] = None
    port: Optional[int] = None
    database_name: Optional[str] = None
    schema_name: Optional[str] = None
    api_key_header: str = "X-API-Key"
    adapter_config: Optional[dict[str, Any]] = None
    batch_size: int = 5000
    erp_system_id: Optional[str] = None
    has_connection_string: bool = False
    has_api_key: bool = False
    # Oracle Fusion specific
    pod_url: str
    environment: str
    username: str
    auth_type: str
    api_base_path: Optional[str]
    rest_api_version: Optional[str]
    oracle_config_id: Optional[str]
    query_timeout_seconds: int
    max_rows: int
    project_id: Optional[str]
    is_active: bool
    last_tested_at: Optional[datetime]
    last_test_status: Optional[str]
    last_test_message: Optional[str]
    # BIP setup status
    bip_setup_status: Optional[str] = None
    bip_report_path: Optional[str] = None
    bip_data_source: Optional[str] = None
    bip_last_setup_at: Optional[datetime] = None
    bip_last_setup_message: Optional[str] = None
    # Proxy (URL only — no credentials exposed)
    proxy_url: Optional[str] = None
    proxy_no_verify_ssl: bool = False
    has_proxy_auth: bool = False  # True if proxy credentials configured
    # OAuth (status only — no secrets exposed)
    oauth_token_url: Optional[str] = None
    oauth_scope: Optional[str] = None
    has_oauth_credentials: bool = False  # True if client_id/secret configured
    # MFA
    mfa_enabled: bool = False
    created_at: datetime
    updated_at: datetime
    created_by: Optional[str]


class ConnectionFromConfig(BaseModel):
    """Create a DFMiner connection from an existing oracle_api_configs entry."""
    oracle_config_id: str
    name: Optional[str] = None
    query_timeout_seconds: int = Field(300, ge=10, le=3600)
    max_rows: int = Field(100000, ge=1, le=1000000)


class OracleConfigSummary(BaseModel):
    """Summary of an oracle_api_configs row (no secrets exposed)."""
    id: str
    config_name: str
    instance_url: str
    environment: str
    auth_type: str
    username: Optional[str]
    api_base_path: Optional[str]
    rest_api_version: Optional[str]
    project_id: Optional[str]
    is_active: bool
    last_test_status: Optional[str]


class ConnectionTestResponse(BaseModel):
    success: bool
    message: str
    duration_ms: Optional[int] = None
    server_version: Optional[str] = None
    vanna_training_task_id: Optional[str] = None


# ─── Schema Browse Schemas ─────────────────────────────────────────────────

class SchemaTableItem(BaseModel):
    """A table/view in the source system schema."""
    name: str
    type: str = "TABLE"
    schema_name: Optional[str] = None
    row_estimate: Optional[int] = None
    comment: Optional[str] = None


class SchemaBrowseTablesResponse(BaseModel):
    """Response from schema browse endpoint."""
    tables: list[SchemaTableItem]
    total_count: int


class SchemaColumnItem(BaseModel):
    """A column in a source system table."""
    name: str
    data_type: str
    nullable: bool = True
    max_length: Optional[int] = None
    comment: Optional[str] = None


class SchemaBrowseColumnsResponse(BaseModel):
    """Response from column browse endpoint."""
    table_name: str
    columns: list[SchemaColumnItem]
