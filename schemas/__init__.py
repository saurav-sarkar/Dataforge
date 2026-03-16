"""
Schemas Package
Exports all Pydantic schemas for API requests and responses

UPDATED: Added comprehensive file_schemas.py for file catalog enhancement
while preserving all existing schema imports.

UPDATED: Added Phase 2 Source Table Generation schemas
UPDATED: Added Phase 4 AI Service schemas (AI Gateway Integration)
UPDATED: Added Phase 5 Mapping Execution schemas (Transform & Load Engine)
UPDATED: Added Notification schemas (Project Cancellation Governance)
"""

# ============================================================================
# Rules Engine Schemas
# ============================================================================
from schemas.rules_engine_schemas import (
    # Rule Category Schemas
    RuleCategoryBase,
    RuleCategoryCreate,
    RuleCategoryUpdate,
    RuleCategoryResponse,
    
    # Rule Scope Schemas
    RuleScopeBase,
    RuleScopeCreate,
    RuleScopeUpdate,
    RuleScopeResponse,
    
    # Rule Schemas
    RuleBase,
    RuleCreate,
    RuleUpdate,
    RuleResponse,
    
    # Rule Execution Schemas
    ExecuteRuleRequest,
    ExecuteRulesRequest,
    RuleExecutionResponse,
    
    # Project Rule Schemas
    ProjectRuleCreate,
    ProjectRuleUpdate,
    ProjectRuleResponse,
    
    # Validation Schemas
    ValidateRuleRequest,
    ValidationResult,
    
    # Bulk Import Schemas
    BulkImportRule,
    BulkImportRequest,
    BulkImportResult,
    
    # Rule Template Schemas
    RuleTemplateBase,
    RuleTemplateCreate,
    RuleTemplateResponse,
    
    # List Response Schemas
    PaginatedRulesResponse,
    PaginatedCategoriesResponse
)


# ============================================================================
# System Settings Schemas
# ============================================================================
from schemas.system_settings_schemas import (
    SystemSettingResponse, 
    SettingsCategoryListResponse,
    SettingsCategorySummary, 
    CategorySettingsResponse,
    SettingUpdate, 
    BulkSettingUpdate, 
    BulkUpdateResponse,
)

# ============================================================================
# Table Registry Schemas (Schema Mapping System)
# ============================================================================
from schemas.table_registry_schemas import (
    # Column Definition
    ColumnDefinition,
    ColumnDataType,
    
    # Source Table Schemas
    SourceTableDefinitionBase,
    SourceTableDefinitionCreate,
    SourceTableDefinitionUpdate,
    SourceTableDefinitionResponse,
    
    # Load Table Schemas
    LoadTableDefinitionBase,
    LoadTableDefinitionCreate,
    LoadTableDefinitionUpdate,
    LoadTableDefinitionResponse,
    GenerateLoadTableRequest,
    GenerateLoadTableResponse,
    
    # Reference Table Schemas
    ReferenceTableDefinitionBase,
    ReferenceTableDefinitionCreate,
    ReferenceTableDefinitionUpdate,
    ReferenceTableDefinitionResponse,
    ExtractReferenceDataRequest,
    ExtractReferenceDataResponse,
    
    # Mapping Schemas
    SourceToLoadMappingBase,
    SourceToLoadMappingCreate,
    SourceToLoadMappingUpdate,
    SourceToLoadMappingResponse,
    MappingSubmitForReview,
    MappingApproval,
    MappingValidationResult,
    
    # Field Mapping Schemas
    FieldMappingDetailBase,
    FieldMappingDetailCreate,
    FieldMappingDetailUpdate,
    FieldMappingDetailResponse,
    
    # Enums
    TableGenerationStatus,
    ExtractionStatus,
    MappingStatus,
    MappingType,
    RelationshipType,
    
    # =========================================================================
    # Phase 2: Source Table Generation Schemas
    # =========================================================================
    ExtractedColumnDefinition,
    InferredDataType,
    GenerateSourceTableRequest,
    GenerateSourceTableResponse,
    PreviewSourceTableRequest,
    PreviewSourceTableResponse,
    ExtractSchemaRequest,
    ExtractSchemaResponse,
    ReloadSourceTableResponse,
    DropSourceTableResponse,
    QuerySourceTableRequest,
    QuerySourceTableResponse,
)

# ============================================================================
# Wave Assignment Schemas (Entity Hierarchy Refactoring)
# ============================================================================
from schemas.wave_opco_assignment import (
    # Create Schemas
    WaveOpCoAssignmentCreate,
    WaveOpCoAssignmentBulkCreate,
    
    # Update Schema
    WaveOpCoAssignmentUpdate,
    
    # Response Schemas
    WaveOpCoAssignmentResponse,
    WaveOpCoAssignmentListResponse,
    AvailableOpCoResponse,
)

from schemas.wave_entity_assignment import (
    # Create Schemas
    WaveEntityAssignmentCreate,
    WaveEntityAssignmentBulkCreate,
    
    # Update Schema
    WaveEntityAssignmentUpdate,
    
    # Response Schemas
    WaveEntityAssignmentResponse,
    WaveEntityAssignmentListResponse,
    AvailableEntityTypeResponse,
    WaveEntityTreeNode,
    WaveScopeSummary,
)

# ============================================================================
# AI Provider Schemas (Super User Only)
# ============================================================================
from schemas.ai_provider_schemas import (
    # Provider Schemas
    AIProviderConfigBase,
    AIProviderConfigCreate,
    AIProviderConfigUpdate,
    AIProviderConfigResponse,
    AIProviderTestRequest,
    AIProviderTestResponse,
    
    # Use Case Schemas  
    AIUseCaseConfigBase,
    AIUseCaseConfigCreate,
    AIUseCaseConfigUpdate,
    AIUseCaseConfigResponse,
    
    # Usage Schemas
    AIUsageLogResponse,
    AIUsageStatistics,
    AIUsageFilter,
    
    # Enums
    AIProviderType,
    AIAuthType,
    AIResponseFormat,
    AIUseCaseCategory,
    AIUsageStatus,
)

# ============================================================================
# Phase 4: AI Service Schemas (AI Gateway Integration)
# ============================================================================
from schemas.ai_schemas import (
    # Enums
    AIUseCaseCode,
    MappingType as AIMappingType,  # Alias to avoid conflict with table_registry MappingType
    MatchType,
    IssueSeverity as AIIssueSeverity,  # Alias to avoid conflict with governance IssueSeverity
    
    # Field Mapping Request/Response
    FieldMappingRequest,
    FieldMappingResponse,
    FieldMappingSuggestionResponse,
    
    # Data Profiling Request/Response
    ColumnProfileInput,
    DataProfilingRequest,
    DataProfilingResponse,
    DataQualityIssueResponse,
    ColumnInsightResponse,
    
    # Deduplication Request/Response
    RecordPairInput,
    DedupMatchRequest,
    DedupMatchResponse,
    MatchResultResponse,
    GoldenRecordRequest,
    GoldenRecordResponse,
    
    # Admin Schemas
    AIGatewayHealthResponse,
    AIProviderStatusResponse,
    AIUsageSummaryResponse,
    TestProviderRequest,
    TestProviderResponse,
    
    # Error Response
    AIServiceError,
)

# ============================================================================
# Phase 5: Mapping Execution Schemas (Transform & Load Engine)
# ============================================================================
from schemas.mapping_execution_schemas import (
    # Enums
    MappingExecutionStatusEnum,
    RecordExecutionStatusEnum,
    ExecutionModeEnum,
    ErrorSeverityEnum,
    ErrorCategoryEnum,
    
    # Request Schemas
    ExecuteMappingRequest,
    PreviewMappingRequest,
    ValidateMappingRequest,
    RetryFailedRecordsRequest as MappingRetryFailedRecordsRequest,  # Alias to avoid conflict
    CancelExecutionRequest,
    ResolveErrorRequest,
    BulkResolveErrorsRequest,
    
    # Response Schemas - Execution
    StartExecutionResponse,
    ExecutionProgressResponse,
    ExecutionSummaryResponse,
    MappingExecutionResponse,
    ExecutionListResponse,
    
    # Response Schemas - Records
    MappingExecutionRecordResponse,
    ExecutionRecordListResponse,
    
    # Response Schemas - Errors
    MappingExecutionErrorResponse,
    ExecutionErrorListResponse,
    ExecutionErrorSummary,
    
    # Response Schemas - Preview & Validation
    PreviewMappingResponse,
    PreviewTransformResult,
    ValidateMappingResponse,
    ValidationResult as MappingValidationResultSchema,  # Alias to avoid conflict
)

# ============================================================================
# Global Search Schemas
# ============================================================================
from schemas.search_schemas import (
    GlobalSearchQuery,
    SearchResultItem,
    GlobalSearchResponse,
)

# ============================================================================
# Rule Simulator Schemas
# ============================================================================
from schemas.rule_simulator_schemas import (
    # Single Rule Simulation
    SimulationRequest,
    TransformationStep,
    SimulationResult,
    
    # Ruleset Simulation
    RulesetSimulationRequest,
    RuleApplicationResult,
    RulesetSimulationResult,
    
    # Rule Validation
    RuleValidationRequest,
    ValidationIssue,
    RuleValidationResult,
    
    # Conflict Detection
    ConflictDetectionRequest,
    RuleConflict,
    ConflictDetectionResult,
    
    # Sample Scenarios
    SampleScenario,
    SampleScenariosResponse
)

# ============================================================================
# Reporting & Sign-off Schemas
# ============================================================================
from schemas.reporting_schemas import (
    # Analytics
    LoadStatisticsResponse,
    QualityMetricsResponse,
    PerformanceAnalyticsResponse,
    TrendDataPoint,
    TrendsResponse,
    ExecutiveDashboardResponse,
    LoadHistoryItem,
    LoadHistoryResponse,
    
    # Sign-offs
    SignOffCreate,
    ApproveSignOffRequest,
    RejectSignOffRequest,
    SignOffResponse,
    SignOffList,
    StageGateCheckResponse,
    StageProgressResponse,
    AllStagesProgressResponse,
    
    # Exports
    ExportLoadDataRequest,
    ExportQualityReportRequest,
    ExportDiscrepanciesRequest,
    ExportSignOffsRequest,
    GenerateReportRequest,
    ReportResponse,
    
    # Filters
    AnalyticsFilters,
    TrendRequest,
    
    # Batch
    BatchCreateSignOffsRequest,
    BatchCreateSignOffsResponse,
    
    # Scheduled
    ScheduleReportRequest,
    ScheduledReportResponse
)

# ============================================================================
# Enhanced Governance Schemas (Issues, Decisions, Comments, History)
# ============================================================================
from schemas.governance_schemas import (
    # Issue Enums
    IssueSeverity,
    IssueStatus,
    IssueType,
    IssueSource,
    
    # Issue CRUD Schemas
    IssueBase,
    IssueCreate,
    IssueUpdate,
    IssueResponse,
    IssueListResponse,
    IssueStatistics,
    
    # Fine-Grained Tracking Schemas
    AffectedData,
    AffectedRow,
    AffectedCell,
    
    # Comment Schemas
    CommentType,
    CommentCreate,
    CommentUpdate,
    CommentResponse,
    CommentListResponse,
    
    # History Schemas
    HistoryResponse,
    HistoryListResponse,
    
    # Bulk Operation Schemas
    BulkStatusUpdate,
    BulkAssignment,
    AutoIssueGeneration,
    
    # Decision Enums
    DecisionStatus,
    DecisionType,
    DecisionImpact,
    
    # Decision CRUD Schemas
    DecisionBase,
    DecisionCreate,
    DecisionUpdate,
    DecisionResponse,
    DecisionListResponse,
    DecisionStatistics,
    
    # Decision Workflow Schemas
    DecisionApproval,
    
    # Linking Schemas
    IssueDecisionLink,

    # Task Enums
    TaskStatus,
    TaskType,
    GovernanceItemType,
    DependencyType as GovernanceDependencyType,  # Alias to avoid conflict with file schema DependencyType

    # Task CRUD Schemas
    TaskBase,
    TaskCreate,
    TaskUpdate,
    TaskResponse,
    TaskListResponse,
    TaskStatistics,

    # Task Dependency Schemas
    TaskDependencyCreate,
    TaskDependencyResponse,

    # Task Bulk Schemas
    TaskBulkStatusUpdate,
    TaskBulkAssignment,

    # Cross-Linking Schemas
    LinkType,
    GovernanceLinkCreate,
    GovernanceLinkResponse,
    GovernanceLinkListResponse,

    # Label Schemas
    LabelCategory,
    GovernanceLabelCreate,
    GovernanceLabelUpdate,
    GovernanceLabelResponse,
    GovernanceLabelListResponse,
    ItemLabelAssign,

    # SLA Schemas
    SLAConfigCreate,
    SLAConfigUpdate,
    SLAConfigResponse,
    SLAConfigListResponse,
    AgingItem,
    AgingReport,
    SavedFilterCreate,
    SavedFilterUpdate,
    SavedFilterResponse,
    SavedFilterListResponse,
)

# ============================================================================
# Oracle Integration Schemas (Oracle Fusion Cloud Integration) Old Method - Rest ONLY
# ============================================================================

# Oracle Configuration Schemas
from schemas.oracle_config_schemas import (
    OracleAPIConfigCreate,
    OracleAPIConfigUpdate,
    OracleAPIConfigResponse,
    OracleAPIConfigList,
    TestConnectionRequest,
    TestConnectionResponse,
    AuthenticateRequest,
    AuthenticateResponse,
    OracleMetadataResponse,
)

# Oracle Template Schemas
from schemas.oracle_template_schemas import (
    OraclePayloadTemplateCreate,
    OraclePayloadTemplateUpdate,
    OraclePayloadTemplateResponse,
    OraclePayloadTemplateList,
    ValidateTemplateRequest,
    ValidateTemplateResponse,
    PreviewTemplateRequest,
    PreviewTemplateResponse,
)

# Oracle Payload Schemas
from schemas.oracle_payload_schemas import (
    GeneratePayloadRequest,
    GeneratePayloadResponse,
    BatchGeneratePayloadRequest,
    BatchGeneratePayloadResponse,
    ValidatePayloadRequest,
    ValidatePayloadResponse,
    PreviewPayloadRequest,
    PreviewPayloadResponse,
    DownloadPayloadRequest,
    DownloadPayloadResponse,
)

# Oracle Load Schemas
from schemas.oracle_load_schemas import (
    SubmitLoadJobRequest,
    SubmitLoadJobResponse,
    OracleLoadJobCreate,
    OracleLoadJobUpdate,
    OracleLoadJobResponse,
    OracleLoadJobList,
    LoadJobStatusResponse,
    LoadJobResultsResponse,
    LoadJobErrorsResponse,
    RetryFailedRecordsRequest,
    RetryFailedRecordsResponse,
    CancelLoadJobRequest,
    CancelLoadJobResponse,
    BatchSubmitJobsRequest,
    BatchSubmitJobsResponse,
    OracleJobStatusResponse,
    DownloadLoadResultsRequest,
    DownloadLoadResultsResponse,
    TriggerReconciliationRequest as OracleTriggerReconciliationRequest,  # Alias to avoid conflict
    TriggerReconciliationResponse as OracleTriggerReconciliationResponse,  # Alias to avoid conflict
)

# ============================================================================
# Oracle Reconciliation Schemas
# ============================================================================
from schemas.reconciliation_schemas import (
    # Trigger Schemas
    TriggerReconciliationRequest,
    TriggerReconciliationResponse,
    
    # Base & Response Schemas
    ReconciliationResponse,
    ReconciliationList,
    ReconciliationStatusResponse,
    
    # Approval Schemas
    ApproveReconciliationRequest,
    ApproveReconciliationResponse,
    RejectReconciliationRequest,
    RejectReconciliationResponse,
    
    # Discrepancy Schemas
    ReconciliationDiscrepancyResponse,
    DiscrepancyList,
    ResolveDiscrepancyRequest,
    ResolveDiscrepancyResponse,
    
    # Report & Stats Schemas
    ReconciliationReportResponse,
    ReconciliationStatsResponse,
    
    # Batch & Summary Schemas
    BatchReconciliationRequest,
    BatchReconciliationResponse,
    ReconciliationSummary,
)

# ============================================================================
# Oracle Fusion Loader Schemas - New Implementation (REST & SOAP)
# ============================================================================
from schemas.oracle_fusion_schemas import (
    # Endpoint Schemas
    OracleFusionEndpointBase,
    OracleFusionEndpointCreate,
    OracleFusionEndpointUpdate,
    OracleFusionEndpointResponse,
    
    # Schema Schemas
    OracleFusionSchemaBase,
    OracleFusionSchemaCreate,
    OracleFusionSchemaResponse,
    
    # Load Execution Schemas
    OracleFusionLoadExecutionBase,
    OracleFusionLoadExecutionCreate,
    OracleFusionLoadExecutionResponse,
    
    # Validation Issue Schemas
    OracleFusionValidationIssueBase,
    OracleFusionValidationIssueCreate,
    OracleFusionValidationIssueResponse,
    
    # Endpoint Test Schemas
    OracleFusionEndpointTestBase,
    OracleFusionEndpointTestCreate,
    OracleFusionEndpointTestResponse,
    
    # Reference Data Schemas
    OracleFusionReferenceDataBase,
    OracleFusionReferenceDataCreate,
    OracleFusionReferenceDataResponse,
    
    # Bulk & Template Schemas
    BulkLoadRequest,
    BulkLoadResponse,
    SchemaExtractionRequest,
    SchemaExtractionResponse,
    TemplateGenerationRequest,
    TemplateGenerationResponse,
)

# ============================================================================
# Data Cleaning Schemas (Rules Engine Integration)
# ============================================================================
from schemas.data_cleaning_schemas import (
    CleaningRequest,
    CleaningProgress,
    TransformationSummary,
    RuleExecutionSummary,
    CleaningStatistics,
    CleaningResult,
    RuleExecutionDetailResponse,
    ExecutionHistoryResponse,
    QualityReport,
    ErrorResponse as CleaningErrorResponse,  # Alias to avoid conflict
)

# ============================================================================
# LEGACY File Management Schemas (PRESERVED for backward compatibility)
# ============================================================================
from schemas.file import (
    # Legacy Input Schemas
    FileAttributesInput,
    
    # Legacy Response Schemas  
    FileUploadResponse as LegacyFileUploadResponse,
    FileDetailResponse as LegacyFileDetailResponse,
    FileListResponse as LegacyFileListResponse,
    FileSummary as LegacyFileSummary,
    
    # Legacy Info Schemas (keep original names - used by existing endpoints)
    ProjectInfo,
    WaveInfo,
    OperatingCompanyInfo,
    BatchInfo,
    ERPSystemInfo,
    ERPModuleInfo,
    EntityTypeInfo,
    OracleEndpointInfo,
    OracleAPIConfigInfo,
    DatasetInfo,
    UserInfo,
    
    # Legacy Other Schemas
    FileAttributesResponse,
    NextActionsResponse,
    PaginationInfo,
    FileListSummary,
    ErrorDetail,
    ErrorResponse,
    
    # Legacy Enums/Constants
    LoadMethod,
    TargetEnvironment,
    BusinessPriority,
    DependencyType,
    FileStatus,
)

# ============================================================================
# NEW: Comprehensive File Catalog Schemas
# ============================================================================
from schemas.file_schemas import (
    # Upload Schemas (New - comprehensive)
    FileUploadRequest,
    FileUploadResponse,
    
    # Retrieval Schemas (New - comprehensive)
    FileDetailResponse,
    FileListItemResponse,
    
    # Search & Filter (New)
    FileSearchRequest,
    FileSearchResponse,
    
    # Update Schemas (New)
    FileUpdateRequest,
    FileUpdateResponse,
    
    # Statistics (New)
    FileStatisticsResponse,
    
    # Validation (New)
    FileValidationRequest,
    FileValidationResponse,
    
    # Download (New)
    FileDownloadRequest,
    FileDownloadResponse,
    
    # Versioning (New)
    FileVersionCreateRequest,
    FileVersionResponse,
    FileVersionHistoryResponse,
)


# ============================================================================
# Notification Schemas (In-App Notification System)
# ============================================================================
from schemas.notification import (
    # Enums
    NotificationTypeEnum,
    NotificationSeverityEnum,
    NotificationPriority,
    NotificationEventType,

    # Create / Update Schemas
    NotificationCreate,
    NotificationUpdate,

    # Response Schemas
    NotificationResponse,
    NotificationListResponse,
    UnreadCountResponse,
    MarkReadResponse,

    # Request / Filter Schemas
    MarkReadRequest,
    MarkAllReadRequest,
    NotificationFilter,

    # Preferences Schemas
    NotificationPreferencesResponse,
    NotificationPreferencesUpdate,
)

# ============================================================================
# Project Cancellation Governance Schemas
# ============================================================================
from schemas.project import (
    ProjectCancelRequest,
    ProjectCancelResponse,
    ProjectDeleteCheckResponse,
)


__all__ = [
    # ========================================================================
    # Rules Engine - Categories & Scopes
    # ========================================================================
    "RuleCategoryBase",
    "RuleCategoryCreate",
    "RuleCategoryUpdate",
    "RuleCategoryResponse",
    "RuleScopeBase",
    "RuleScopeCreate",
    "RuleScopeUpdate",
    "RuleScopeResponse",

    # ========================================================================
    # System Settings Schemas
    # ========================================================================
    "SystemSettingResponse",
    "SettingsCategoryListResponse",
    "SettingsCategorySummary",
    "CategorySettingsResponse",
    "SettingUpdate",
    "BulkSettingUpdate",
    "BulkUpdateResponse",    
    
    
    # ========================================================================
    # Rules Engine - Rules
    # ========================================================================
    "RuleBase",
    "RuleCreate",
    "RuleUpdate",
    "RuleResponse",
    "ExecuteRuleRequest",
    "ExecuteRulesRequest",
    "RuleExecutionResponse",
    
    # ========================================================================
    # Rules Engine - Project Rules
    # ========================================================================
    "ProjectRuleCreate",
    "ProjectRuleUpdate",
    "ProjectRuleResponse",
    
    # ========================================================================
    # Rules Engine - Validation & Templates
    # ========================================================================
    "ValidateRuleRequest",
    "ValidationResult",
    "BulkImportRule",
    "BulkImportRequest",
    "BulkImportResult",
    "RuleTemplateBase",
    "RuleTemplateCreate",
    "RuleTemplateResponse",
    "PaginatedRulesResponse",
    "PaginatedCategoriesResponse",
    
    # ========================================================================
    # Rule Simulator - Single Rule
    # ========================================================================
    "SimulationRequest",
    "TransformationStep",
    "SimulationResult",
    
    # ========================================================================
    # Rule Simulator - Ruleset
    # ========================================================================
    "RulesetSimulationRequest",
    "RuleApplicationResult",
    "RulesetSimulationResult",
    
    # ========================================================================
    # Rule Simulator - Validation
    # ========================================================================
    "RuleValidationRequest",
    "ValidationIssue",
    "RuleValidationResult",
    
    # ========================================================================
    # Rule Simulator - Conflict Detection
    # ========================================================================
    "ConflictDetectionRequest",
    "RuleConflict",
    "ConflictDetectionResult",
    
    # ========================================================================
    # Rule Simulator - Samples
    # ========================================================================
    "SampleScenario",
    "SampleScenariosResponse",
    
    # ========================================================================
    # Reporting - Analytics
    # ========================================================================
    "LoadStatisticsResponse",
    "QualityMetricsResponse",
    "PerformanceAnalyticsResponse",
    "TrendDataPoint",
    "TrendsResponse",
    "ExecutiveDashboardResponse",
    "LoadHistoryItem",
    "LoadHistoryResponse",
    
    # ========================================================================
    # Reporting - Sign-offs
    # ========================================================================
    "SignOffCreate",
    "ApproveSignOffRequest",
    "RejectSignOffRequest",
    "SignOffResponse",
    "SignOffList",
    "StageGateCheckResponse",
    "StageProgressResponse",
    "AllStagesProgressResponse",
    
    # ========================================================================
    # Reporting - Exports
    # ========================================================================
    "ExportLoadDataRequest",
    "ExportQualityReportRequest",
    "ExportDiscrepanciesRequest",
    "ExportSignOffsRequest",
    "GenerateReportRequest",
    "ReportResponse",
    
    # ========================================================================
    # Reporting - Filters & Batch
    # ========================================================================
    "AnalyticsFilters",
    "TrendRequest",
    "BatchCreateSignOffsRequest",
    "BatchCreateSignOffsResponse",
    "ScheduleReportRequest",
    "ScheduledReportResponse",
    
    # ========================================================================
    # Governance - Issues
    # ========================================================================
    "IssueSeverity",
    "IssueStatus",
    "IssueType",
    "IssueSource",
    "IssueBase",
    "IssueCreate",
    "IssueUpdate",
    "IssueResponse",
    "IssueListResponse",
    "IssueStatistics",
    "AffectedData",
    "AffectedRow",
    "AffectedCell",
    
    # ========================================================================
    # Governance - Comments & History
    # ========================================================================
    "CommentType",
    "CommentCreate",
    "CommentUpdate",
    "CommentResponse",
    "CommentListResponse",
    "HistoryResponse",
    "HistoryListResponse",
    
    # ========================================================================
    # Governance - Bulk Operations
    # ========================================================================
    "BulkStatusUpdate",
    "BulkAssignment",
    "AutoIssueGeneration",
    
    # ========================================================================
    # Governance - Tasks
    # ========================================================================
    "TaskStatus",
    "TaskType",
    "GovernanceItemType",
    "GovernanceDependencyType",
    "TaskBase",
    "TaskCreate",
    "TaskUpdate",
    "TaskResponse",
    "TaskListResponse",
    "TaskStatistics",
    "TaskDependencyCreate",
    "TaskDependencyResponse",
    "TaskBulkStatusUpdate",
    "TaskBulkAssignment",

    # Cross-Linking
    "LinkType",
    "GovernanceLinkCreate",
    "GovernanceLinkResponse",
    "GovernanceLinkListResponse",

    # Labels
    "LabelCategory",
    "GovernanceLabelCreate",
    "GovernanceLabelUpdate",
    "GovernanceLabelResponse",
    "GovernanceLabelListResponse",
    "ItemLabelAssign",

    # SLA
    "SLAConfigCreate",
    "SLAConfigUpdate",
    "SLAConfigResponse",
    "SLAConfigListResponse",
    "AgingItem",
    "AgingReport",

    # Saved Filters
    "SavedFilterCreate",
    "SavedFilterUpdate",
    "SavedFilterResponse",
    "SavedFilterListResponse",

    # ========================================================================
    # Governance - Decisions
    # ========================================================================
    "DecisionStatus",
    "DecisionType",
    "DecisionImpact",
    "DecisionBase",
    "DecisionCreate",
    "DecisionUpdate",
    "DecisionResponse",
    "DecisionListResponse",
    "DecisionStatistics",
    "DecisionApproval",
    "IssueDecisionLink",
    
    # ========================================================================
    # Oracle Integration - Configuration
    # ========================================================================
    "OracleAPIConfigCreate",
    "OracleAPIConfigUpdate",
    "OracleAPIConfigResponse",
    "OracleAPIConfigList",
    "TestConnectionRequest",
    "TestConnectionResponse",
    "AuthenticateRequest",
    "AuthenticateResponse",
    "OracleMetadataResponse",
    
    # ========================================================================
    # Wave Assignment Schemas (Entity Hierarchy Refactoring)
    # ========================================================================
    # Wave-OpCo Assignment
    "WaveOpCoAssignmentCreate",
    "WaveOpCoAssignmentBulkCreate",
    "WaveOpCoAssignmentUpdate",
    "WaveOpCoAssignmentResponse",
    "WaveOpCoAssignmentListResponse",
    "AvailableOpCoResponse",
    
    # Wave-Entity Assignment
    "WaveEntityAssignmentCreate",
    "WaveEntityAssignmentBulkCreate",
    "WaveEntityAssignmentUpdate",
    "WaveEntityAssignmentResponse",
    "WaveEntityAssignmentListResponse",
    "AvailableEntityTypeResponse",
    "WaveEntityTreeNode",
    "WaveScopeSummary",
    
    # ========================================================================
    # Oracle Integration - Templates
    # ========================================================================
    "OraclePayloadTemplateCreate",
    "OraclePayloadTemplateUpdate",
    "OraclePayloadTemplateResponse",
    "OraclePayloadTemplateList",
    "ValidateTemplateRequest",
    "ValidateTemplateResponse",
    "PreviewTemplateRequest",
    "PreviewTemplateResponse",
    
    # ========================================================================
    # Table Registry Schemas (Phase 1)
    # ========================================================================
    "ColumnDefinition",
    "ColumnDataType",
    "SourceTableDefinitionBase",
    "SourceTableDefinitionCreate",
    "SourceTableDefinitionUpdate",
    "SourceTableDefinitionResponse",
    "LoadTableDefinitionBase",
    "LoadTableDefinitionCreate",
    "LoadTableDefinitionUpdate",
    "LoadTableDefinitionResponse",
    "GenerateLoadTableRequest",
    "GenerateLoadTableResponse",
    "ReferenceTableDefinitionBase",
    "ReferenceTableDefinitionCreate",
    "ReferenceTableDefinitionUpdate",
    "ReferenceTableDefinitionResponse",
    "ExtractReferenceDataRequest",
    "ExtractReferenceDataResponse",
    "SourceToLoadMappingBase",
    "SourceToLoadMappingCreate",
    "SourceToLoadMappingUpdate",
    "SourceToLoadMappingResponse",
    "MappingSubmitForReview",
    "MappingApproval",
    "MappingValidationResult",
    "FieldMappingDetailBase",
    "FieldMappingDetailCreate",
    "FieldMappingDetailUpdate",
    "FieldMappingDetailResponse",
    "TableGenerationStatus",
    "ExtractionStatus",
    "MappingStatus",
    "MappingType",
    "RelationshipType",
    
    # ========================================================================
    # Table Registry Schemas (Phase 2 - Source Table Generation)
    # ========================================================================
    "ExtractedColumnDefinition",
    "InferredDataType",
    "GenerateSourceTableRequest",
    "GenerateSourceTableResponse",
    "PreviewSourceTableRequest",
    "PreviewSourceTableResponse",
    "ExtractSchemaRequest",
    "ExtractSchemaResponse",
    "ReloadSourceTableResponse",
    "DropSourceTableResponse",
    "QuerySourceTableRequest",
    "QuerySourceTableResponse",
    
    # ========================================================================
    # AI Provider Schemas (Super User Only)
    # ========================================================================
    "AIProviderConfigBase",
    "AIProviderConfigCreate",
    "AIProviderConfigUpdate",
    "AIProviderConfigResponse",
    "AIProviderTestRequest",
    "AIProviderTestResponse",
    "AIUseCaseConfigBase",
    "AIUseCaseConfigCreate",
    "AIUseCaseConfigUpdate",
    "AIUseCaseConfigResponse",
    "AIUsageLogResponse",
    "AIUsageStatistics",
    "AIUsageFilter",
    "AIProviderType",
    "AIAuthType",
    "AIResponseFormat",
    "AIUseCaseCategory",
    "AIUsageStatus",
    
    # ========================================================================
    # Phase 4: AI Service Schemas (AI Gateway Integration)
    # ========================================================================
    # Enums
    "AIUseCaseCode",
    "AIMappingType",
    "MatchType",
    "AIIssueSeverity",
    # Field Mapping
    "FieldMappingRequest",
    "FieldMappingResponse",
    "FieldMappingSuggestionResponse",
    # Data Profiling
    "ColumnProfileInput",
    "DataProfilingRequest",
    "DataProfilingResponse",
    "DataQualityIssueResponse",
    "ColumnInsightResponse",
    # Deduplication
    "RecordPairInput",
    "DedupMatchRequest",
    "DedupMatchResponse",
    "MatchResultResponse",
    "GoldenRecordRequest",
    "GoldenRecordResponse",
    # Admin
    "AIGatewayHealthResponse",
    "AIProviderStatusResponse",
    "AIUsageSummaryResponse",
    "TestProviderRequest",
    "TestProviderResponse",
    # Error
    "AIServiceError",
    
    # ========================================================================
    # Phase 5: Mapping Execution Schemas (Transform & Load Engine)
    # ========================================================================
    # Enums
    "MappingExecutionStatusEnum",
    "RecordExecutionStatusEnum",
    "ExecutionModeEnum",
    "ErrorSeverityEnum",
    "ErrorCategoryEnum",
    # Request Schemas
    "ExecuteMappingRequest",
    "PreviewMappingRequest",
    "ValidateMappingRequest",
    "MappingRetryFailedRecordsRequest",
    "CancelExecutionRequest",
    "ResolveErrorRequest",
    "BulkResolveErrorsRequest",
    # Response Schemas - Execution
    "StartExecutionResponse",
    "ExecutionProgressResponse",
    "ExecutionSummaryResponse",
    "MappingExecutionResponse",
    "ExecutionListResponse",
    # Response Schemas - Records
    "MappingExecutionRecordResponse",
    "ExecutionRecordListResponse",
    # Response Schemas - Errors
    "MappingExecutionErrorResponse",
    "ExecutionErrorListResponse",
    "ExecutionErrorSummary",
    # Response Schemas - Preview & Validation
    "PreviewMappingResponse",
    "PreviewTransformResult",
    "ValidateMappingResponse",
    "MappingValidationResultSchema",
        
    # ========================================================================
    # Oracle Integration - Payload Generation
    # ========================================================================
    "GeneratePayloadRequest",
    "GeneratePayloadResponse",
    "BatchGeneratePayloadRequest",
    "BatchGeneratePayloadResponse",
    "ValidatePayloadRequest",
    "ValidatePayloadResponse",
    "PreviewPayloadRequest",
    "PreviewPayloadResponse",
    "DownloadPayloadRequest",
    "DownloadPayloadResponse",
    
    # ========================================================================
    # Oracle Integration - Load Jobs & Results
    # ========================================================================
    "SubmitLoadJobRequest",
    "SubmitLoadJobResponse",
    "OracleLoadJobCreate",
    "OracleLoadJobUpdate",
    "OracleLoadJobResponse",
    "OracleLoadJobList",
    "LoadJobStatusResponse",
    "LoadJobResultsResponse",
    "LoadJobErrorsResponse",
    "RetryFailedRecordsRequest",
    "RetryFailedRecordsResponse",
    "CancelLoadJobRequest",
    "CancelLoadJobResponse",
    "BatchSubmitJobsRequest",
    "BatchSubmitJobsResponse",
    "OracleJobStatusResponse",
    "DownloadLoadResultsRequest",
    "DownloadLoadResultsResponse",
    "OracleTriggerReconciliationRequest",
    "OracleTriggerReconciliationResponse",
    
    # ========================================================================
    # Oracle Reconciliation Schemas
    # ========================================================================
    "TriggerReconciliationRequest",
    "TriggerReconciliationResponse",
    "ReconciliationResponse",
    "ReconciliationList",
    "ReconciliationStatusResponse",
    "ApproveReconciliationRequest",
    "ApproveReconciliationResponse",
    "RejectReconciliationRequest",
    "RejectReconciliationResponse",
    "ReconciliationDiscrepancyResponse",
    "DiscrepancyList",
    "ResolveDiscrepancyRequest",
    "ResolveDiscrepancyResponse",
    "ReconciliationReportResponse",
    "ReconciliationStatsResponse",
    "BatchReconciliationRequest",
    "BatchReconciliationResponse",
    "ReconciliationSummary",        
    
    # ========================================================================
    # Oracle Fusion Loader Schemas - New Implementation
    # ========================================================================    
    "OracleFusionEndpointBase",
    "OracleFusionEndpointCreate",
    "OracleFusionEndpointUpdate",
    "OracleFusionEndpointResponse",
    "OracleFusionSchemaBase",
    "OracleFusionSchemaCreate",
    "OracleFusionSchemaResponse",
    "OracleFusionLoadExecutionBase",
    "OracleFusionLoadExecutionCreate",
    "OracleFusionLoadExecutionResponse",
    "OracleFusionValidationIssueBase",
    "OracleFusionValidationIssueCreate",
    "OracleFusionValidationIssueResponse",
    "OracleFusionEndpointTestBase",
    "OracleFusionEndpointTestCreate",
    "OracleFusionEndpointTestResponse",
    "OracleFusionReferenceDataBase",
    "OracleFusionReferenceDataCreate",
    "OracleFusionReferenceDataResponse",
    "BulkLoadRequest",
    "BulkLoadResponse",
    "SchemaExtractionRequest",
    "SchemaExtractionResponse",
    "TemplateGenerationRequest",
    "TemplateGenerationResponse",
    
    # ========================================================================
    # Global Search Schemas
    # ========================================================================
    "GlobalSearchQuery",
    "SearchResultItem",
    "GlobalSearchResponse",

    # ========================================================================
    # LEGACY File Management Schemas (backward compatibility)
    # ========================================================================
    "FileAttributesInput",
    "LegacyFileUploadResponse",  # Renamed to avoid conflict
    "LegacyFileDetailResponse",  # Renamed to avoid conflict
    "LegacyFileListResponse",   # Renamed to avoid conflict
    "LegacyFileSummary",        # Renamed to avoid conflict
    "LoadMethod",
    "TargetEnvironment",
    "BusinessPriority",
    "DependencyType",
    "FileStatus",
    "ProjectInfo",
    "WaveInfo",
    "OperatingCompanyInfo",
    "BatchInfo",
    "ERPSystemInfo",
    "ERPModuleInfo",
    "EntityTypeInfo",
    "OracleEndpointInfo",
    "OracleAPIConfigInfo",
    "DatasetInfo",
    "UserInfo",
    "FileAttributesResponse",
    "NextActionsResponse",
    "PaginationInfo",
    "FileListSummary",
    "ErrorDetail",
    "ErrorResponse",
    
    # ========================================================================
    # Comprehensive File Catalog Schemas
    # ========================================================================
    "FileUploadRequest",
    "FileUploadResponse",
    "FileDetailResponse",
    "FileListItemResponse",
    "FileSearchRequest",
    "FileSearchResponse",
    "FileUpdateRequest",
    "FileUpdateResponse",
    "FileStatisticsResponse",
    "FileValidationRequest",
    "FileValidationResponse",
    "FileDownloadRequest",
    "FileDownloadResponse",
    "FileVersionCreateRequest",
    "FileVersionResponse",
    "FileVersionHistoryResponse",

    # ========================================================================
    # Data Cleaning Schemas
    # ========================================================================
    "CleaningRequest",
    "CleaningProgress",
    "TransformationSummary",
    "RuleExecutionSummary",
    "CleaningStatistics",
    "CleaningResult",
    "RuleExecutionDetailResponse",
    "ExecutionHistoryResponse",
    "QualityReport",
    "CleaningErrorResponse",

    # ========================================================================
    # Notification Schemas (In-App Notification System)
    # ========================================================================
    "NotificationTypeEnum",
    "NotificationSeverityEnum",
    "NotificationPriority",
    "NotificationEventType",
    "NotificationCreate",
    "NotificationUpdate",
    "NotificationResponse",
    "NotificationListResponse",
    "UnreadCountResponse",
    "MarkReadResponse",
    "MarkReadRequest",
    "MarkAllReadRequest",
    "NotificationFilter",
    "NotificationPreferencesResponse",
    "NotificationPreferencesUpdate",
    
    # ========================================================================
    # Project Cancellation Governance Schemas
    # ========================================================================
    "ProjectCancelRequest",
    "ProjectCancelResponse",
    "ProjectDeleteCheckResponse",

]
