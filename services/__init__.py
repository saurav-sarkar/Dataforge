"""
DataForge AI DASM Services Package Initialization.

Location: services/__init__.py

Exports all service classes for the DASM module.
Services implement business logic and database operations.

Services are organized by domain:
- Platform Services: Projects, Waves, Batches
- Organization Services: OpCos, ERP Systems, Modules, Entity Types
- Dataset Services: Files, Datasets, Versions
- Rules Engine Services: Rules, Categories, Scopes, Execution, Simulator
- Governance Services: Issues, Decisions (Enhanced)
- Configuration Services: Load Methods
- Oracle Integration Services: Configs, Templates, Payloads, Auth, HTTP Client, Encryption, Field Mapping
- Table Registry Services: DDL Generator, Load Table Generation, Reference Data Extraction, Source Table Generation (Phase 2)
- Mapping Governance Services: Versions, Approvals, Deployments, Environments, Tags (Phase 3 Part 2)
- AI Services: AI Gateway Client, Field Mapping, Profiling, Deduplication (Phase 4)
- Mapping Execution Services: Execution, Field Transform, Reference Lookup (Phase 5)
- Notification Services: In-App Notifications (Project Cancellation Governance)
- Wave Assignment Services: OpCo and Entity assignments to Waves (Entity Hierarchy Refactoring)
"""

# ============================================================================
# Platform Services (Project hierarchy)
# ============================================================================
from .project_service import ProjectService
from .wave_service import WaveService
from .batch_service import BatchService

# ============================================================================
# Wave Assignment Services (Entity Hierarchy Refactoring)
# ============================================================================
from .wave_opco_assignment_service import WaveOpCoAssignmentService
from .wave_entity_assignment_service import WaveEntityAssignmentService

# ============================================================================
# System Settings Services
# ============================================================================
from .system_settings_service import (
    seed_settings, 
    get_categories, 
    get_settings_by_category,
    get_all_settings, 
    update_setting, 
    bulk_update_category,
)

# ============================================================================
# Organization Services (OpCos, ERP Systems, Entity Types)
# ============================================================================
from .operating_company_service import OperatingCompanyService
from .erp_system_service import ERPSystemService
from .erp_module_service import ERPModuleService
from .entity_type_service import EntityTypeService
from .oracle_fusion_service import OracleFusionService

# ============================================================================
# Table Registry Services (Schema Mapping System - Phase 1)
# ============================================================================
from .ddl_generator_service import DDLGeneratorService, ddl_generator_service
from .load_table_generation_service import LoadTableGenerationService
from .reference_data_extraction_service import ReferenceDataExtractionService

# ============================================================================
# Table Registry Services (Schema Mapping System - Phase 2)
# ============================================================================
from .source_schema_extractor import SourceSchemaExtractor
from .source_table_generation_service import SourceTableGenerationService

# ============================================================================
# Dataset Services (Files, Datasets, Versions)
# ============================================================================
from .file_service import FileService
from .dataset_service import DatasetService
from .dataset_version_service import DatasetVersionService
from .minio_service import MinIOService, minio_service

# ============================================================================
# Configuration Services
# ============================================================================
from .load_method_service import LoadMethodService

# ============================================================================
# Rules Engine Services
# ============================================================================
from .rule_category_service import RuleCategoryService
from .rule_scope_service import RuleScopeService
from .rule_service import RuleService
from .rule_execution_service import RuleExecutionService
from .project_rule_service import ProjectRuleService
from .rule_simulator_service import RuleSimulatorService

# ============================================================================
# Data Cleaning Services
# ============================================================================
from .rule_engine_service import RuleEngineService
from .osm_geocoder_service import OSMGeocoderService
from .data_cleaning_orchestrator import DataCleaningOrchestrator
from .transformation_service import TransformationService
from .osm_validation_service import OSMValidationService
from .column_detection_service import ColumnDetectionEngine

# ============================================================================
# Enhanced Governance Services (Issues, Decisions, Comments, History)
# ============================================================================
from .issue_service import IssueService
from .decision_service import DecisionService

# ============================================================================
# Oracle Integration Services (Oracle Fusion Cloud Integration)
# ============================================================================
from .oracle_config_service import OracleConfigService
from .oracle_template_service import OracleTemplateService
from .oracle_payload_generator import OraclePayloadGenerator
from .oracle_auth_handler import OracleAuthHandler
from .oracle_http_client import OracleHTTPClient
from .oracle_field_mapper import OracleFieldMapper
from .oracle_load_service import OracleLoadService
from .oracle_load_results_service import OracleLoadResultsService
from .oracle_encryption_utils import (
    OracleEncryptionUtils,
    encrypt_value,
    decrypt_value,
    encrypt_dict,
    decrypt_dict
)

# ============================================================================
# Oracle Reconciliation Services (Oracle Fusion Cloud Integration)
# ============================================================================
from .reconciliation_service import ReconciliationService
from .file_catalog_service import FileCatalogService

# ============================================================================
# Reporting & Analytics Services
# ============================================================================
from .analytics_service import AnalyticsService
from .sign_off_service import SignOffService
from .reporting_service import ReportingService
from .file_service import FileService
from .file_catalog_service import FileCatalogService
from .dataset_service import DatasetService
from .dataset_version_service import DatasetVersionService
from .minio_service import MinIOService, minio_service

# ============================================================================
# Phase 3 Part 2: Mapping Governance Services (NEW)
# ============================================================================
from .mapping_version_service import MappingVersionService
from .mapping_approval_service import MappingApprovalService
from .mapping_deployment_service import MappingDeploymentService
from .deployment_environment_service import DeploymentEnvironmentService
from .mapping_tag_service import MappingTagService

# ============================================================================
# Phase 4: AI Services (AI Gateway Integration)
# ============================================================================
from .ai_gateway_client import (
    AIGatewayClient,
    get_ai_gateway_client,
    check_ai_gateway_available,
    compute_request_hash,
    AIProvider,
    AIUseCase,
    ChatMessage,
    ChatCompletionResponse,
    TokenUsage,
    AIGatewayHealthResponse,
    AIGatewayError,
    AIGatewayConnectionError,
    AIGatewayRateLimitError,
    AIGatewayBudgetExceededError,
    AIGatewayProviderError,
)

from .ai_field_mapping_service import (
    AIFieldMappingService,
    FieldMappingSuggestion,
    MappingSuggestionsResponse,
    MappingContext,
    get_ai_mapping_suggestions,
)

from .ai_profiling_service import (
    AIProfilingService,
    ColumnProfile,
    DataQualityIssue,
    ColumnInsight,
    DataProfileResponse,
    quick_profile_analysis,
)

from .ai_dedup_service import (
    AIDedupService,
    RecordPair,
    MatchResult,
    MatchingConfig,
    quick_match_check,
)

# ============================================================================
# Global Search Service
# ============================================================================
from .global_search_service import global_search

# ============================================================================
# Mapping Execution Services (Transform & Load Engine)
# ============================================================================
from .mapping_execution_service import MappingExecutionService
from .field_transform_service import (
    FieldTransformService,
    TransformError,
)
from .reference_lookup_service import (
    ReferenceLookupService,
    LookupError,
    LookupCache,
)

# ============================================================================
# Notification Services (In-App Notifications - Project Cancellation Governance)
# ============================================================================
from .notification_service import NotificationService
from .notification_helpers import (
    resolve_username,
    notify_project_created,
    notify_project_updated,
    notify_batch_created,
    notify_batch_status_changed,
    notify_batch_deleted,
    notify_file_uploaded,
    notify_file_processing_complete,
    notify_file_processing_failed,
    notify_task_completed,
    notify_task_failed,
    notify_approval_requested,
    notify_approval_completed,
    notify_decision_submitted,
    notify_decision_implemented,
)


__all__ = [
    # ========================================================================
    # Platform Services
    # ========================================================================
    "ProjectService",
    "WaveService",
    "BatchService",
    
    # ========================================================================
    # Wave Assignment Services (Entity Hierarchy Refactoring)
    # ========================================================================
    "WaveOpCoAssignmentService",
    "WaveEntityAssignmentService",
    
    # ========================================================================
    # System Settings Services
    # ========================================================================    
    "seed_settings",
    "get_categories",
    "get_settings_by_category",
    "get_all_settings",
    "update_setting",
    "bulk_update_category",
    
    # ========================================================================
    # Organization Services
    # ========================================================================
    "OperatingCompanyService",
    "ERPSystemService",
    "ERPModuleService",
    "EntityTypeService",
    
    # ========================================================================
    # Dataset Services
    # ========================================================================
    "DatasetService",
    "DatasetVersionService",
    "MinIOService",
    "minio_service",
    "FileService",
    "FileCatalogService",
    
    # ========================================================================
    # Configuration Services
    # ========================================================================
    "LoadMethodService",
    
    # ========================================================================
    # Rules Engine Services
    # ========================================================================
    "RuleCategoryService",
    "RuleScopeService",
    "RuleService",
    "RuleExecutionService",
    "ProjectRuleService",
    "RuleSimulatorService",
    
    # ========================================================================
    # Enhanced Governance Services
    # ========================================================================
    "IssueService",
    "DecisionService",
    
    # ========================================================================
    # Oracle Integration Services
    # ========================================================================
    "OracleConfigService",
    "OracleTemplateService",
    "OraclePayloadGenerator",
    "OracleAuthHandler",
    "OracleHTTPClient",
    "OracleEncryptionUtils",
    "OracleFieldMapper",
    "OracleLoadService",
    "OracleLoadResultsService",
    "OracleFusionService",
    "encrypt_value",
    "decrypt_value",
    "encrypt_dict",
    "decrypt_dict",
    
    # ========================================================================
    # Reconciliation Services
    # ========================================================================
    "ReconciliationService",
    
    # ========================================================================
    # Reporting & Analytics Services
    # ========================================================================
    "AnalyticsService",
    "SignOffService",
    "ReportingService",

    # ========================================================================
    # Data Cleaning Services
    # ========================================================================
    "RuleEngineService",
    "OSMGeocoderService",
    "DataCleaningOrchestrator",
    "TransformationService",
    "OSMValidationService",
    "ColumnDetectionEngine",
    
    # ========================================================================
    # Table Registry Services (Phase 1)
    # ========================================================================
    "DDLGeneratorService",
    "ddl_generator_service",
    "LoadTableGenerationService",
    "ReferenceDataExtractionService",
    
    # ========================================================================
    # Table Registry Services (Phase 2 - Source Table Generation)
    # ========================================================================
    "SourceSchemaExtractor",
    "SourceTableGenerationService",
    
    # ========================================================================
    # Phase 3 Part 2: Mapping Governance Services (NEW)
    # ========================================================================
    "MappingVersionService",
    "MappingApprovalService",
    "MappingDeploymentService",
    "DeploymentEnvironmentService",
    "MappingTagService",
    
    # ========================================================================
    # Phase 4: AI Services (AI Gateway Integration)
    # ========================================================================
    # AI Gateway Client
    "AIGatewayClient",
    "get_ai_gateway_client",
    "check_ai_gateway_available",
    "compute_request_hash",
    "AIProvider",
    "AIUseCase",
    "ChatMessage",
    "ChatCompletionResponse",
    "TokenUsage",
    "AIGatewayHealthResponse",
    "AIGatewayError",
    "AIGatewayConnectionError",
    "AIGatewayRateLimitError",
    "AIGatewayBudgetExceededError",
    "AIGatewayProviderError",
    # AI Field Mapping Service
    "AIFieldMappingService",
    "FieldMappingSuggestion",
    "MappingSuggestionsResponse",
    "MappingContext",
    "get_ai_mapping_suggestions",
    # AI Profiling Service
    "AIProfilingService",
    "ColumnProfile",
    "DataQualityIssue",
    "ColumnInsight",
    "DataProfileResponse",
    "quick_profile_analysis",
    # AI Dedup Service
    "AIDedupService",
    "RecordPair",
    "MatchResult",
    "MatchingConfig",
    "quick_match_check",
    
    # ========================================================================
    # Global Search Service
    # ========================================================================
    "global_search",
    
    # ========================================================================
    # Mapping Execution Services (Transform & Load Engine)
    # ========================================================================
    "MappingExecutionService",
    "FieldTransformService",
    "TransformError",
    "ReferenceLookupService",
    "LookupError",
    "LookupCache",
    
    # ========================================================================
    # Notification Services (In-App Notifications)
    # ========================================================================
    "NotificationService",
    # Notification Helpers (fire-and-forget triggers)
    "resolve_username",
    "notify_project_created",
    "notify_project_updated",
    "notify_batch_created",
    "notify_batch_status_changed",
    "notify_batch_deleted",
    "notify_file_uploaded",
    "notify_file_processing_complete",
    "notify_file_processing_failed",
    "notify_task_completed",
    "notify_task_failed",
    "notify_approval_requested",
    "notify_approval_completed",
    "notify_decision_submitted",
    "notify_decision_implemented",
]
