"""
Oracle API Config Schemas
Pydantic models for Oracle API configuration validation
"""
from pydantic import BaseModel, Field, HttpUrl, field_validator
from typing import Optional, Literal
from datetime import datetime
from uuid import UUID


# ============================================================================
# Oracle API Config Schemas
# ============================================================================

class OracleAPIConfigBase(BaseModel):
    """Base schema for Oracle API Config"""
    config_name: str = Field(..., max_length=200, description="Configuration name")

    # Project Scope
    project_id: Optional[UUID] = Field(None, description="Project ID (scopes config to a project)")

    # Oracle Versioning
    oracle_cloud_version: str = Field(..., max_length=50, description="Oracle Cloud Version (e.g., 23B, 24A)")
    rest_api_version: Optional[str] = Field(None, max_length=50, description="REST API Version (e.g., 11.13.18.05)")

    # Instance Details
    instance_url: str = Field(..., max_length=500, description="Oracle Cloud instance URL")
    environment: str = Field(..., max_length=50, description="Environment (e.g., DEV, DEV1, SIT, UAT, PROD)")
    pod_name: Optional[str] = Field(None, max_length=100, description="Pod name (US2, EMEA, APAC)")
    
    # Authentication
    auth_type: Literal["OAUTH", "BASIC", "TOKEN"] = Field(..., description="Authentication type")
    auth_url: Optional[str] = Field(None, max_length=500, description="Token endpoint URL")
    client_id: Optional[str] = Field(None, max_length=200)
    client_secret: Optional[str] = Field(None, max_length=500, description="Will be encrypted")
    username: Optional[str] = Field(None, max_length=200)
    password: Optional[str] = Field(None, max_length=500, description="Will be encrypted")
    scope: Optional[str] = Field(None, max_length=200, description="OAuth scope")
    token_expiry_seconds: Optional[int] = Field(3600, ge=60, le=86400, description="Token expiry in seconds")
    
    # Entity & API Configuration
    entity_type: Optional[str] = Field(None, max_length=100, description="SUPPLIER, CUSTOMER, ITEM, INVOICE")
    sub_entity_type: Optional[str] = Field(None, max_length=100, description="SITE, CONTACT, BANK_ACCOUNT")
    api_base_path: Optional[str] = Field("/fscmRestApi/resources", max_length=500)
    api_version_path: Optional[str] = Field(None, max_length=100, description="Defaults to rest_api_version")
    api_entity_path: Optional[str] = Field(None, max_length=200, description="/suppliers, /purchaseOrders")
    
    # API Details
    http_method: Literal["GET", "POST", "PUT", "PATCH", "DELETE"] = Field("POST", description="HTTP method")
    content_type: Optional[str] = Field("application/json", max_length=100)
    accept_header: Optional[str] = Field("application/json", max_length=100)
    
    # Batch & Pagination
    supports_batch: Optional[bool] = Field(False, description="Supports batch operations")
    max_batch_size: Optional[int] = Field(100, ge=1, le=1000)
    supports_pagination: Optional[bool] = Field(True, description="Supports pagination")
    page_size: Optional[int] = Field(50, ge=1, le=1000)
    
    # Oracle-Specific Settings
    supports_merge: Optional[bool] = Field(False, description="Supports MERGE operation")
    supports_delete: Optional[bool] = Field(False, description="Supports DELETE operation")
    requires_finder: Optional[bool] = Field(False, description="Requires finder parameter")
    finder_name: Optional[str] = Field(None, max_length=100)
    
    # Error Handling
    max_retries: Optional[int] = Field(3, ge=0, le=10)
    retry_delay_seconds: Optional[int] = Field(5, ge=1, le=60)
    timeout_seconds: Optional[int] = Field(120, ge=30, le=600)
    
    # Metadata
    api_documentation_url: Optional[str] = Field(None, max_length=500)
    api_release_notes_url: Optional[str] = Field(None, max_length=500)
    
    @field_validator('entity_type')
    @classmethod
    def validate_entity_type(cls, v):
        """Validate entity type if provided."""
        if v is None:
            return v
        valid_types = ['SUPPLIER', 'CUSTOMER', 'ITEM', 'INVOICE', 'PURCHASE_ORDER',
                      'SALES_ORDER', 'PAYMENT', 'RECEIPT', 'JOURNAL']
        if v.upper() not in valid_types:
            raise ValueError(f"Entity type must be one of: {', '.join(valid_types)}")
        return v.upper()


class OracleAPIConfigCreate(OracleAPIConfigBase):
    """Schema for creating Oracle API Config"""
    pass


class OracleAPIConfigUpdate(BaseModel):
    """Schema for updating Oracle API Config"""
    config_name: Optional[str] = Field(None, max_length=200)
    project_id: Optional[UUID] = Field(None, description="Project ID")
    oracle_cloud_version: Optional[str] = Field(None, max_length=50)
    rest_api_version: Optional[str] = Field(None, max_length=50)
    instance_url: Optional[str] = Field(None, max_length=500)
    environment: Optional[str] = Field(None, max_length=50)
    pod_name: Optional[str] = Field(None, max_length=100)
    auth_type: Optional[Literal["OAUTH", "BASIC", "TOKEN"]] = None
    auth_url: Optional[str] = Field(None, max_length=500)
    client_id: Optional[str] = Field(None, max_length=200)
    client_secret: Optional[str] = Field(None, max_length=500)
    username: Optional[str] = Field(None, max_length=200)
    password: Optional[str] = Field(None, max_length=500)
    scope: Optional[str] = Field(None, max_length=200)
    token_expiry_seconds: Optional[int] = Field(None, ge=60, le=86400)
    entity_type: Optional[str] = Field(None, max_length=100)
    sub_entity_type: Optional[str] = Field(None, max_length=100)
    api_base_path: Optional[str] = Field(None, max_length=500)
    api_version_path: Optional[str] = Field(None, max_length=100)
    api_entity_path: Optional[str] = Field(None, max_length=200)
    http_method: Optional[Literal["GET", "POST", "PUT", "PATCH", "DELETE"]] = None
    content_type: Optional[str] = Field(None, max_length=100)
    accept_header: Optional[str] = Field(None, max_length=100)
    supports_batch: Optional[bool] = None
    max_batch_size: Optional[int] = Field(None, ge=1, le=1000)
    supports_pagination: Optional[bool] = None
    page_size: Optional[int] = Field(None, ge=1, le=1000)
    supports_merge: Optional[bool] = None
    supports_delete: Optional[bool] = None
    requires_finder: Optional[bool] = None
    finder_name: Optional[str] = Field(None, max_length=100)
    max_retries: Optional[int] = Field(None, ge=0, le=10)
    retry_delay_seconds: Optional[int] = Field(None, ge=1, le=60)
    timeout_seconds: Optional[int] = Field(None, ge=30, le=600)
    api_documentation_url: Optional[str] = Field(None, max_length=500)
    api_release_notes_url: Optional[str] = Field(None, max_length=500)
    is_active: Optional[bool] = None


class OracleAPIConfigResponse(OracleAPIConfigBase):
    """Schema for Oracle API Config response"""
    id: UUID
    
    # Computed field
    full_api_url: Optional[str] = Field(None, description="Complete API URL")
    
    # Test status
    last_tested_at: Optional[datetime] = None
    last_test_status: Optional[str] = None
    last_test_message: Optional[str] = None
    
    # Audit
    is_active: bool
    created_at: datetime
    created_by: str
    updated_at: datetime
    updated_by: str
    
    class Config:
        from_attributes = True


class OracleAPIConfigList(BaseModel):
    """Schema for list of Oracle API Configs"""
    configs: list[OracleAPIConfigResponse]
    total: int
    skip: int
    limit: int


# ============================================================================
# Test Connection Schemas
# ============================================================================

class TestConnectionRequest(BaseModel):
    """Schema for testing Oracle connection"""
    test_endpoint: Optional[str] = Field(None, description="Optional specific endpoint to test")
    timeout_seconds: Optional[int] = Field(30, ge=5, le=120)


class TestConnectionResponse(BaseModel):
    """Schema for connection test result"""
    success: bool
    message: str
    response_time_ms: Optional[int] = None
    oracle_version: Optional[str] = None
    api_version: Optional[str] = None
    endpoint_tested: Optional[str] = None
    error_details: Optional[dict] = None
    tested_at: datetime


# ============================================================================
# Authentication Schemas
# ============================================================================

class AuthenticateRequest(BaseModel):
    """Schema for authentication request"""
    force_refresh: Optional[bool] = Field(False, description="Force token refresh")


class AuthenticateResponse(BaseModel):
    """Schema for authentication response"""
    success: bool
    auth_type: str
    token_obtained: bool
    token_expires_at: Optional[datetime] = None
    message: str
    error_details: Optional[dict] = None


# ============================================================================
# Metadata Schemas
# ============================================================================

class OracleMetadataResponse(BaseModel):
    """Schema for Oracle metadata response"""
    entity_type: str
    available_endpoints: list[str]
    available_operations: list[str]
    required_fields: list[str]
    optional_fields: list[str]
    api_documentation: Optional[str] = None
    version_info: dict
