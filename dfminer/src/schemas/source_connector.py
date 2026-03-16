"""
DFMiner -- Source Connector Pydantic schemas.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


# ─── Request ────────────────────────────────────────────────────────────────

class SourceConnectorCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=2000)
    connector_type: str = Field(..., max_length=50, description="ORACLE_FUSION, ORACLE_DB, MSSQL, etc.")
    adapter_type: str = Field(..., max_length=50, description="BIP_SOAP, JDBC, REST_API, etc.")
    hostname: str = Field(..., min_length=1, max_length=500)
    port: Optional[int] = Field(None, ge=1, le=65535)
    database_name: Optional[str] = Field(None, max_length=200)
    schema_name: Optional[str] = Field(None, max_length=200)
    auth_type: str = Field("BASIC", max_length=50)
    username: Optional[str] = Field(None, max_length=200)
    password: Optional[str] = Field(None, max_length=500, description="Plaintext — encrypted at rest")
    oauth_client_id: Optional[str] = None
    oauth_client_secret: Optional[str] = None
    oauth_token_url: Optional[str] = Field(None, max_length=500)
    oauth_scope: Optional[str] = Field(None, max_length=200)
    api_key: Optional[str] = None
    api_key_header: Optional[str] = Field("X-API-Key", max_length=100)
    connection_string: Optional[str] = Field(None, max_length=1000, description="Full connection string override")
    adapter_config: Optional[dict[str, Any]] = Field(None, description="Adapter-specific settings")
    proxy_url: Optional[str] = Field(None, max_length=500)
    proxy_username: Optional[str] = None
    proxy_password: Optional[str] = None
    proxy_no_verify_ssl: bool = False
    query_timeout_seconds: int = Field(300, ge=10, le=3600)
    max_rows: int = Field(100000, ge=1, le=1000000)
    batch_size: int = Field(5000, ge=100, le=50000)
    project_id: Optional[str] = Field(None, description="DASM project UUID")
    erp_system_id: Optional[str] = Field(None, description="ERP system UUID")
    environment: str = Field("DEV", max_length=50)
    mfa_enabled: bool = False
    mfa_secret: Optional[str] = None


class SourceConnectorUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=2000)
    connector_type: Optional[str] = Field(None, max_length=50)
    adapter_type: Optional[str] = Field(None, max_length=50)
    hostname: Optional[str] = Field(None, min_length=1, max_length=500)
    port: Optional[int] = Field(None, ge=1, le=65535)
    database_name: Optional[str] = None
    schema_name: Optional[str] = None
    auth_type: Optional[str] = None
    username: Optional[str] = None
    password: Optional[str] = None
    oauth_client_id: Optional[str] = None
    oauth_client_secret: Optional[str] = None
    oauth_token_url: Optional[str] = None
    oauth_scope: Optional[str] = None
    api_key: Optional[str] = None
    api_key_header: Optional[str] = None
    connection_string: Optional[str] = None
    adapter_config: Optional[dict[str, Any]] = None
    proxy_url: Optional[str] = None
    proxy_username: Optional[str] = None
    proxy_password: Optional[str] = None
    proxy_no_verify_ssl: Optional[bool] = None
    query_timeout_seconds: Optional[int] = Field(None, ge=10, le=3600)
    max_rows: Optional[int] = Field(None, ge=1, le=1000000)
    batch_size: Optional[int] = Field(None, ge=100, le=50000)
    project_id: Optional[str] = None
    erp_system_id: Optional[str] = None
    environment: Optional[str] = None
    is_active: Optional[bool] = None
    mfa_enabled: Optional[bool] = None
    mfa_secret: Optional[str] = None


# ─── Response ───────────────────────────────────────────────────────────────

class SourceConnectorResponse(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    connector_type: str
    adapter_type: str
    hostname: str
    port: Optional[int] = None
    database_name: Optional[str] = None
    schema_name: Optional[str] = None
    auth_type: str
    username: Optional[str] = None
    # Encrypted fields are NEVER returned
    adapter_config: Optional[dict[str, Any]] = None
    proxy_url: Optional[str] = None
    proxy_no_verify_ssl: bool = False
    query_timeout_seconds: int
    max_rows: int
    batch_size: int
    project_id: Optional[str] = None
    erp_system_id: Optional[str] = None
    environment: str
    is_active: bool
    last_tested_at: Optional[datetime] = None
    last_test_status: Optional[str] = None
    last_test_message: Optional[str] = None
    mfa_enabled: bool = False
    created_by: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class SourceConnectorListResponse(BaseModel):
    items: list[SourceConnectorResponse]
    total: int
    skip: int
    limit: int


class ConnectionTestResponse(BaseModel):
    success: bool
    message: str
    server_version: Optional[str] = None
    latency_ms: Optional[int] = None
    details: Optional[dict[str, Any]] = None


class ConnectorTypeInfo(BaseModel):
    connector_type: str
    adapter_type: str
    adapter_class: str
    connector_types: list[str]


class SchemaTablesResponse(BaseModel):
    tables: list[dict[str, Any]]
    total_count: int


class SchemaColumnsResponse(BaseModel):
    table_name: str
    columns: list[dict[str, Any]]
