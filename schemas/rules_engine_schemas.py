"""
Rules Engine Pydantic Schemas
Request and response models for all Rules Engine APIs
"""
from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any
from datetime import datetime, date
from uuid import UUID


# ============================================================================
# Rule Category Schemas
# ============================================================================

class RuleCategoryBase(BaseModel):
    category_code: str = Field(..., min_length=1, max_length=50)
    category_name: str = Field(..., min_length=1, max_length=255)
    module: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = None
    display_order: int = Field(default=0, ge=0)
    is_active: bool = True

class RuleCategoryCreate(RuleCategoryBase):
    pass

class RuleCategoryUpdate(BaseModel):
    category_name: Optional[str] = Field(None, min_length=1, max_length=255)
    module: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = None
    display_order: Optional[int] = Field(None, ge=0)
    is_active: Optional[bool] = None

class RuleCategoryResponse(RuleCategoryBase):
    id: UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[str] = None
    updated_by: Optional[str] = None
    rule_count: Optional[int] = None

    class Config:
        from_attributes = True


# ============================================================================
# Rule Scope Schemas
# ============================================================================

class RuleScopeBase(BaseModel):
    scope_code: str = Field(..., min_length=1, max_length=50)
    scope_name: str = Field(..., min_length=1, max_length=255)
    scope_type: str = Field(..., pattern="^(GLOBAL|COUNTRY|REGION|OPCO)$")
    country_code: Optional[str] = Field(None, min_length=2, max_length=2)
    description: Optional[str] = None
    is_active: bool = True

class RuleScopeCreate(RuleScopeBase):
    pass

class RuleScopeUpdate(BaseModel):
    scope_name: Optional[str] = Field(None, min_length=1, max_length=255)
    scope_type: Optional[str] = Field(None, pattern="^(GLOBAL|COUNTRY|REGION|OPCO)$")
    country_code: Optional[str] = Field(None, min_length=2, max_length=2)
    description: Optional[str] = None
    is_active: Optional[bool] = None

class RuleScopeResponse(RuleScopeBase):
    id: UUID
    created_at: datetime
    updated_at: datetime
    rule_count: Optional[int] = None

    class Config:
        from_attributes = True


# ============================================================================
# Rule Schemas
# ============================================================================

class RuleBase(BaseModel):
    rule_code: str = Field(..., min_length=1, max_length=100)
    rule_name: str = Field(..., min_length=1, max_length=255)
    description: str = Field(..., min_length=1)
    example_before: Optional[str] = None
    example_after: Optional[str] = None
    reason: Optional[str] = None
    rule_type: str = Field(..., pattern="^(REGEX|FUNCTION|VALIDATION|TRANSFORMATION|LOOKUP|API|SQL|PYTHON|COMPOSITE|ENRICHMENT)$")
    rule_definition: Dict[str, Any] = Field(...)
    pipeline_stage: str = Field(default="CLEANSING", pattern="^(CLEANSING|TRANSFORMATION)$")
    priority: int = Field(default=100, ge=1, le=1000)
    execution_order: int = Field(default=0, ge=0)
    is_blocking: bool = False
    status: str = Field(default="DRAFT", pattern="^(DRAFT|ACTIVE|PAUSED|INACTIVE|REVIEW|DEPRECATED)$")
    version: str = Field(default="1.0", max_length=50)
    effective_from: Optional[date] = None
    effective_to: Optional[date] = None
    applicable_erp_systems: Optional[List[str]] = None
    applicable_entity_types: Optional[List[str]] = None
    tags: Optional[List[str]] = None
    business_owner: Optional[str] = Field(None, max_length=255)
    technical_owner: Optional[str] = Field(None, max_length=255)

class RuleCreate(RuleBase):
    category_id: UUID
    scope_id: UUID

class RuleUpdate(BaseModel):
    rule_name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = Field(None, min_length=1)
    example_before: Optional[str] = None
    example_after: Optional[str] = None
    reason: Optional[str] = None
    rule_type: Optional[str] = Field(None, pattern="^(REGEX|FUNCTION|VALIDATION|TRANSFORMATION|LOOKUP|API|SQL|PYTHON|COMPOSITE|ENRICHMENT)$")
    rule_definition: Optional[Dict[str, Any]] = None
    pipeline_stage: Optional[str] = Field(None, pattern="^(CLEANSING|TRANSFORMATION)$")
    priority: Optional[int] = Field(None, ge=1, le=1000)
    execution_order: Optional[int] = Field(None, ge=0)
    is_blocking: Optional[bool] = None
    status: Optional[str] = Field(None, pattern="^(DRAFT|ACTIVE|PAUSED|INACTIVE|REVIEW|DEPRECATED)$")
    version: Optional[str] = Field(None, max_length=50)
    effective_from: Optional[date] = None
    effective_to: Optional[date] = None
    applicable_erp_systems: Optional[List[str]] = None
    applicable_entity_types: Optional[List[str]] = None
    tags: Optional[List[str]] = None
    business_owner: Optional[str] = Field(None, max_length=255)
    technical_owner: Optional[str] = Field(None, max_length=255)

class RuleResponse(RuleBase):
    id: UUID
    category_id: UUID
    scope_id: UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[str] = None
    updated_by: Optional[str] = None
    category: Optional[RuleCategoryResponse] = None
    scope: Optional[RuleScopeResponse] = None
    execution_count: Optional[int] = None
    success_rate: Optional[float] = None

    class Config:
        from_attributes = True


# ============================================================================
# Project Rule Schemas
# ============================================================================

class ProjectRuleCreate(BaseModel):
    rule_id: UUID
    is_enabled: bool = True
    override_priority: Optional[int] = Field(None, ge=1, le=1000)
    override_config: Optional[Dict[str, Any]] = None
    excluded_datasets: Optional[List[UUID]] = None
    excluded_batches: Optional[List[UUID]] = None

class ProjectRuleUpdate(BaseModel):
    is_enabled: Optional[bool] = None
    override_priority: Optional[int] = Field(None, ge=1, le=1000)
    override_config: Optional[Dict[str, Any]] = None
    excluded_datasets: Optional[List[UUID]] = None
    excluded_batches: Optional[List[UUID]] = None

class ProjectRuleResponse(BaseModel):
    id: UUID
    project_id: UUID
    rule_id: UUID
    is_enabled: bool
    override_priority: Optional[int] = None
    override_config: Optional[Dict[str, Any]] = None
    excluded_datasets: Optional[List[UUID]] = None
    excluded_batches: Optional[List[UUID]] = None
    approved_by: Optional[str] = None
    approved_at: Optional[datetime] = None
    approval_notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    rule: Optional[RuleResponse] = None

    class Config:
        from_attributes = True


# ============================================================================
# Rule Execution Schemas
# ============================================================================

class ExecuteRuleRequest(BaseModel):
    dataset_version_id: Optional[UUID] = None
    batch_id: Optional[UUID] = None
    data: Dict[str, Any] = Field(...)
    execution_mode: str = Field(default="VALIDATION", pattern="^(BATCH|REALTIME|VALIDATION)$")

class ExecuteRulesRequest(BaseModel):
    dataset_version_id: UUID
    rule_codes: Optional[List[str]] = None  # If None, execute all applicable rules
    batch_id: Optional[UUID] = None
    execution_mode: str = Field(default="BATCH", pattern="^(BATCH|REALTIME|VALIDATION)$")

class RuleExecutionResponse(BaseModel):
    id: UUID
    rule_id: UUID
    dataset_version_id: Optional[UUID] = None
    source_table_id: Optional[UUID] = None
    batch_id: Optional[UUID] = None
    execution_timestamp: datetime
    execution_duration_ms: Optional[int] = None
    records_processed: int
    records_passed: int
    records_failed: int
    records_modified: int
    execution_status: str
    error_message: Optional[str] = None
    error_details: Optional[Dict[str, Any]] = None
    executed_by: Optional[str] = None
    execution_mode: Optional[str] = None

    class Config:
        from_attributes = True


# ============================================================================
# Rule Validation Schemas
# ============================================================================

class ValidateRuleRequest(BaseModel):
    rule_code: str
    rule_name: str
    rule_type: str
    rule_definition: Dict[str, Any]
    category_id: UUID
    scope_id: UUID

class ValidationResult(BaseModel):
    is_valid: bool
    errors: List[str] = []
    warnings: List[str] = []


# ============================================================================
# Bulk Import Schemas
# ============================================================================

class BulkImportRule(BaseModel):
    rule_code: str
    rule_name: str
    category_code: str
    scope_code: str
    description: str
    example_before: Optional[str] = None
    example_after: Optional[str] = None
    reason: Optional[str] = None
    rule_type: str
    rule_definition: Dict[str, Any]
    priority: int = 100
    status: str = "DRAFT"

class BulkImportRequest(BaseModel):
    rules: List[BulkImportRule]
    overwrite_existing: bool = False

class BulkImportResult(BaseModel):
    total: int
    created: int
    updated: int
    failed: int
    errors: List[Dict[str, Any]] = []


# ============================================================================
# Rule Template Schemas
# ============================================================================

class RuleTemplateBase(BaseModel):
    template_code: str = Field(..., min_length=1, max_length=100)
    template_name: str = Field(..., min_length=1, max_length=255)
    category: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = None
    rule_type: str = Field(..., pattern="^(REGEX|FUNCTION|VALIDATION|TRANSFORMATION|LOOKUP|API|SQL|PYTHON|COMPOSITE|ENRICHMENT)$")
    template_definition: Dict[str, Any] = Field(...)
    parameters_schema: Optional[Dict[str, Any]] = None
    example_usage: Optional[str] = None
    example_parameters: Optional[Dict[str, Any]] = None
    is_active: bool = True

class RuleTemplateCreate(RuleTemplateBase):
    pass

class RuleTemplateResponse(RuleTemplateBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ============================================================================
# List Response Schemas
# ============================================================================

class PaginatedRulesResponse(BaseModel):
    items: List[RuleResponse]
    total: int
    page: int
    size: int
    pages: int


class PaginatedCategoriesResponse(BaseModel):
    items: List[RuleCategoryResponse]
    total: int
    page: int
    size: int
    pages: int
