"""
AI Provider Configuration Schemas (Super User Only)

These schemas are ONLY accessible by super users and should NOT be
exposed to regular users through the UI or API documentation.

The AI provider configuration allows super users to configure:
- AI service providers (Claude, OpenAI, Ollama, etc.)
- Use case mappings (which AI handles field mapping, dedup, etc.)
- Usage logging and cost tracking
"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, ConfigDict, SecretStr
from uuid import UUID
from enum import Enum


# =============================================================================
# ENUMS
# =============================================================================

class AIProviderType(str, Enum):
    """Types of AI providers"""
    CLAUDE = "claude"
    OPENAI = "openai"
    OLLAMA = "ollama"
    LM_STUDIO = "lm_studio"
    AZURE_OPENAI = "azure_openai"
    CUSTOM = "custom"


class AIAuthType(str, Enum):
    """Authentication types for AI providers"""
    API_KEY = "api_key"
    BEARER_TOKEN = "bearer_token"
    BASIC_AUTH = "basic_auth"
    OAUTH2 = "oauth2"
    NONE = "none"


class AIResponseFormat(str, Enum):
    """Expected response formats from AI"""
    JSON = "json"
    TEXT = "text"
    STRUCTURED = "structured"
    MARKDOWN = "markdown"


class AIUseCaseCategory(str, Enum):
    """Categories of AI use cases"""
    MAPPING = "mapping"
    PROFILING = "profiling"
    DEDUPLICATION = "deduplication"
    VALIDATION = "validation"
    TRANSFORMATION = "transformation"
    ANALYSIS = "analysis"
    ASSISTANT = "assistant"


class AIUsageStatus(str, Enum):
    """Status of AI usage request"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    TIMEOUT = "timeout"
    RATE_LIMITED = "rate_limited"


# =============================================================================
# AI PROVIDER CONFIGURATION SCHEMAS
# =============================================================================

class AIProviderConfigBase(BaseModel):
    """Base schema for AI provider configuration"""
    model_config = ConfigDict(protected_namespaces=())  # Allow model_ prefixed fields
    
    provider_code: str = Field(..., max_length=50, description="Unique provider code")
    provider_name: str = Field(..., max_length=200, description="Display name")
    provider_type: AIProviderType = Field(..., description="Provider type")
    description: Optional[str] = Field(None, description="Description")
    
    # Connection settings
    api_endpoint: str = Field(..., max_length=500, description="API endpoint URL")
    auth_type: AIAuthType = Field(AIAuthType.API_KEY, description="Authentication type")
    auth_header_name: str = Field("Authorization", max_length=100, description="Auth header name")
    auth_header_prefix: str = Field("Bearer", max_length=50, description="Auth header prefix")
    
    # Model settings
    model_name: str = Field(..., max_length=100, description="Model identifier")
    model_version: Optional[str] = Field(None, max_length=50, description="Model version")
    max_tokens: int = Field(4096, ge=100, le=200000, description="Max tokens per request")
    temperature: float = Field(0.1, ge=0.0, le=2.0, description="Temperature setting")
    top_p: Optional[float] = Field(None, ge=0.0, le=1.0, description="Top-p sampling")
    
    # Rate limiting
    rate_limit_rpm: Optional[int] = Field(None, ge=1, description="Requests per minute limit")
    rate_limit_tpm: Optional[int] = Field(None, ge=1, description="Tokens per minute limit")
    timeout_seconds: int = Field(60, ge=5, le=600, description="Request timeout")
    max_retries: int = Field(3, ge=0, le=10, description="Max retry attempts")


class AIProviderConfigCreate(AIProviderConfigBase):
    """Schema for creating an AI provider configuration"""
    api_key: Optional[SecretStr] = Field(None, description="API key (will be encrypted)")
    api_key_env_var: Optional[str] = Field(None, max_length=100, description="Environment variable for API key")
    
    # Cost tracking
    cost_per_1k_input_tokens: Optional[float] = Field(None, ge=0, description="Cost per 1K input tokens")
    cost_per_1k_output_tokens: Optional[float] = Field(None, ge=0, description="Cost per 1K output tokens")
    
    is_active: bool = Field(True, description="Is provider active")
    is_default: bool = Field(False, description="Is default provider")


class AIProviderConfigUpdate(BaseModel):
    """Schema for updating an AI provider configuration"""
    model_config = ConfigDict(protected_namespaces=())  # Allow model_ prefixed fields
    
    provider_name: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = None
    api_endpoint: Optional[str] = Field(None, max_length=500)
    api_key: Optional[SecretStr] = None
    api_key_env_var: Optional[str] = Field(None, max_length=100)
    model_name: Optional[str] = Field(None, max_length=100)
    model_version: Optional[str] = Field(None, max_length=50)
    max_tokens: Optional[int] = Field(None, ge=100, le=200000)
    temperature: Optional[float] = Field(None, ge=0.0, le=2.0)
    rate_limit_rpm: Optional[int] = Field(None, ge=1)
    timeout_seconds: Optional[int] = Field(None, ge=5, le=600)
    cost_per_1k_input_tokens: Optional[float] = Field(None, ge=0)
    cost_per_1k_output_tokens: Optional[float] = Field(None, ge=0)
    is_active: Optional[bool] = None
    is_default: Optional[bool] = None


class AIProviderConfigResponse(AIProviderConfigBase):
    """Schema for AI provider configuration response"""
    id: UUID
    api_key_configured: bool = Field(..., description="Whether API key is configured (never expose actual key)")
    api_key_env_var: Optional[str] = None
    cost_per_1k_input_tokens: Optional[float] = None
    cost_per_1k_output_tokens: Optional[float] = None
    is_active: bool
    is_default: bool
    last_tested_at: Optional[datetime] = None
    last_test_status: Optional[str] = None
    last_test_error: Optional[str] = None
    created_by: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True, protected_namespaces=())


class AIProviderTestRequest(BaseModel):
    """Schema for testing AI provider connectivity"""
    test_prompt: str = Field(
        "Hello, please respond with 'OK' to confirm connectivity.",
        description="Test prompt to send"
    )
    timeout_override: Optional[int] = Field(None, ge=5, le=120, description="Override timeout for test")


class AIProviderTestResponse(BaseModel):
    """Schema for AI provider test result"""
    success: bool
    response_text: Optional[str] = None
    response_time_ms: int
    tokens_used: Optional[int] = None
    error_message: Optional[str] = None


# =============================================================================
# AI USE CASE CONFIGURATION SCHEMAS
# =============================================================================

class AIUseCaseConfigBase(BaseModel):
    """Base schema for AI use case configuration"""
    model_config = ConfigDict(protected_namespaces=())  # Allow model_ prefixed fields
    
    use_case_code: str = Field(..., max_length=50, description="Unique use case code")
    use_case_name: str = Field(..., max_length=200, description="Display name")
    description: Optional[str] = Field(None, description="Description")
    category: AIUseCaseCategory = Field(..., description="Use case category")
    
    # Response configuration
    response_format: AIResponseFormat = Field(AIResponseFormat.JSON, description="Expected response format")


class AIUseCaseConfigCreate(AIUseCaseConfigBase):
    """Schema for creating an AI use case configuration"""
    provider_id: UUID = Field(..., description="AI provider to use")
    
    # Prompt configuration
    system_prompt: Optional[str] = Field(None, description="System prompt")
    prompt_template: str = Field(..., description="User prompt template with placeholders")
    response_schema: Optional[Dict[str, Any]] = Field(None, description="Expected response JSON schema")
    
    # Model overrides
    model_override: Optional[str] = Field(None, max_length=100, description="Override model")
    temperature_override: Optional[float] = Field(None, ge=0.0, le=2.0, description="Override temperature")
    max_tokens_override: Optional[int] = Field(None, ge=100, le=200000, description="Override max tokens")
    
    # Feature flags
    is_enabled: bool = Field(True, description="Is use case enabled")
    requires_approval: bool = Field(False, description="Requires approval before use")
    
    # Usage limits
    daily_limit: Optional[int] = Field(None, ge=1, description="Daily usage limit")
    monthly_limit: Optional[int] = Field(None, ge=1, description="Monthly usage limit")


class AIUseCaseConfigUpdate(BaseModel):
    """Schema for updating an AI use case configuration"""
    model_config = ConfigDict(protected_namespaces=())  # Allow model_ prefixed fields
    
    use_case_name: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = None
    provider_id: Optional[UUID] = None
    system_prompt: Optional[str] = None
    prompt_template: Optional[str] = None
    response_format: Optional[AIResponseFormat] = None
    response_schema: Optional[Dict[str, Any]] = None
    model_override: Optional[str] = Field(None, max_length=100)
    temperature_override: Optional[float] = Field(None, ge=0.0, le=2.0)
    max_tokens_override: Optional[int] = Field(None, ge=100, le=200000)
    is_enabled: Optional[bool] = None
    requires_approval: Optional[bool] = None
    daily_limit: Optional[int] = Field(None, ge=1)
    monthly_limit: Optional[int] = Field(None, ge=1)


class AIUseCaseConfigResponse(AIUseCaseConfigBase):
    """Schema for AI use case configuration response"""
    id: UUID
    provider_id: UUID
    provider_name: Optional[str] = Field(None, description="Provider display name")
    system_prompt: Optional[str] = None
    prompt_template: str
    response_schema: Optional[Dict[str, Any]] = None
    model_override: Optional[str] = None
    temperature_override: Optional[float] = None
    max_tokens_override: Optional[int] = None
    is_enabled: bool
    requires_approval: bool
    daily_limit: Optional[int] = None
    monthly_limit: Optional[int] = None
    created_by: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True, protected_namespaces=())


# =============================================================================
# AI USAGE LOG SCHEMAS
# =============================================================================

class AIUsageLogResponse(BaseModel):
    """Schema for AI usage log entry"""
    id: UUID
    provider_id: UUID
    provider_name: Optional[str] = None
    use_case_id: Optional[UUID] = None
    use_case_code: Optional[str] = None
    project_id: Optional[UUID] = None
    user_id: Optional[UUID] = None
    user_name: Optional[str] = None
    request_source: Optional[str] = None
    model_used: Optional[str] = None
    input_tokens: Optional[int] = None
    output_tokens: Optional[int] = None
    total_tokens: Optional[int] = None
    request_timestamp: datetime
    response_timestamp: Optional[datetime] = None
    duration_ms: Optional[int] = None
    estimated_cost: Optional[float] = None
    status: AIUsageStatus
    error_message: Optional[str] = None
    error_code: Optional[str] = None

    model_config = ConfigDict(from_attributes=True, protected_namespaces=())


class AIUsageStatistics(BaseModel):
    """Schema for AI usage statistics"""
    period: str = Field(..., description="Statistics period (day, week, month)")
    start_date: datetime
    end_date: datetime
    total_requests: int
    successful_requests: int
    failed_requests: int
    total_tokens: int
    total_input_tokens: int
    total_output_tokens: int
    estimated_total_cost: float
    average_duration_ms: float
    by_provider: Dict[str, Dict[str, Any]] = Field(default_factory=dict)
    by_use_case: Dict[str, Dict[str, Any]] = Field(default_factory=dict)
    by_user: Dict[str, Dict[str, Any]] = Field(default_factory=dict)


class AIUsageFilter(BaseModel):
    """Schema for filtering AI usage logs"""
    provider_id: Optional[UUID] = None
    use_case_code: Optional[str] = None
    project_id: Optional[UUID] = None
    user_id: Optional[UUID] = None
    status: Optional[AIUsageStatus] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    min_tokens: Optional[int] = None
    max_tokens: Optional[int] = None


# =============================================================================
# AI INVOCATION SCHEMAS (Internal Use)
# =============================================================================

class AIInvocationRequest(BaseModel):
    """Internal schema for invoking AI (used by services)"""
    use_case_code: str
    prompt_variables: Dict[str, Any] = Field(default_factory=dict, description="Variables to fill in prompt template")
    context_data: Optional[Dict[str, Any]] = Field(None, description="Additional context")
    project_id: Optional[UUID] = None
    user_id: Optional[UUID] = None
    request_source: Optional[str] = Field(None, description="Source of the request (e.g., 'mapping_service')")


class AIInvocationResponse(BaseModel):
    """Internal schema for AI invocation response"""
    success: bool
    response_data: Optional[Any] = None  # Parsed response (JSON if format is json)
    raw_response: Optional[str] = None
    tokens_used: int = 0
    duration_ms: int = 0
    usage_log_id: Optional[UUID] = None
    error_message: Optional[str] = None


# =============================================================================
# PREDEFINED USE CASES
# =============================================================================

# These are the standard use case codes used by the system
class StandardUseCases:
    """Standard AI use case codes"""
    FIELD_MAPPING_SUGGESTION = "field_mapping_suggestion"
    FIELD_MAPPING_VALIDATION = "field_mapping_validation"
    DATA_PROFILING_ANALYSIS = "data_profiling_analysis"
    DUPLICATE_DETECTION = "duplicate_detection"
    DUPLICATE_REASONING = "duplicate_reasoning"
    DATA_QUALITY_ASSESSMENT = "data_quality_assessment"
    TRANSFORMATION_SUGGESTION = "transformation_suggestion"
    ERROR_EXPLANATION = "error_explanation"
    CONVERSATIONAL_ASSISTANT = "conversational_assistant"


# Default prompt templates for standard use cases
DEFAULT_PROMPT_TEMPLATES = {
    StandardUseCases.FIELD_MAPPING_SUGGESTION: """
You are a data mapping expert. Analyze the source and target field schemas and suggest field mappings.

Source Fields:
{source_fields}

Target Fields (Oracle Fusion API):
{target_fields}

Required Target Fields:
{required_fields}

Please respond with a JSON object containing:
{{
    "mappings": [
        {{
            "source_field": "field_name",
            "target_field": "api_field_name",
            "confidence": 0.95,
            "mapping_type": "direct|transform|constant|lookup",
            "transform_rule": null or {{"type": "...", "config": {{...}}}},
            "reasoning": "explanation"
        }}
    ],
    "unmapped_required": ["list of required target fields without mapping"],
    "suggestions": ["additional suggestions for data quality"]
}}
""",
    
    StandardUseCases.DUPLICATE_DETECTION: """
Analyze these records and identify potential duplicates based on similarity.

Records:
{records}

Match Criteria:
{match_criteria}

Please respond with a JSON object containing:
{{
    "duplicate_groups": [
        {{
            "records": [1, 5, 12],
            "confidence": 0.92,
            "match_reasons": ["same name", "similar address"]
        }}
    ],
    "unique_records": [2, 3, 4, ...],
    "analysis_notes": "summary of findings"
}}
""",
    
    StandardUseCases.DATA_QUALITY_ASSESSMENT: """
Analyze the data quality of this dataset.

Sample Data:
{sample_data}

Column Statistics:
{column_stats}

Please respond with a JSON object containing:
{{
    "overall_score": 0.85,
    "issues": [
        {{
            "column": "field_name",
            "issue_type": "missing|invalid|inconsistent",
            "severity": "high|medium|low",
            "affected_percentage": 15.5,
            "suggested_fix": "description"
        }}
    ],
    "recommendations": ["list of improvement recommendations"]
}}
"""
}
