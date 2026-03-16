"""
DataForge AI DASM Models Package.

Exports all SQLAlchemy models for the DASM module.
Models are organized into separate files by domain:
- platform_models: Projects, Waves, Batches
- dataset_models: Files, Datasets, Versions, Columns
- file_model: Comprehensive File catalog (NEW)
- transform_models: TransformSets, Operations, Templates
- client_data_models: VersionRows, CellOverrides, RowAnomalies (Client Data DB)
- governance_models: Issues, Decisions, Comments, History
- organization_models: OpCos, ERP Systems/Modules, Entity Types
- rules_engine_models: Rules, Categories, Scopes, Executions
- oracle_models: Oracle API Configs, Templates, Load Jobs, Results
- mapping_execution_models: Mapping Execution, Records, Errors (Phase 5)
- wave_opco_assignment_models: Wave-OpCo assignments (Entity Hierarchy Refactoring)
- wave_entity_assignment_models: Wave-Entity assignments (Entity Hierarchy Refactoring)
"""

# Base classes and mixins
from .base import Base, ClientDataBase, TimestampMixin, UUIDMixin, AuditMixin, SoftDeleteMixin

# Transformation & Address Validation
from .transformation_models import TransformationResults
from .osm_validation_models import OSMValidationResults

from src.models.system_setting_models import SystemSetting

# Platform models (Project hierarchy)
from .platform_models import (
    # Enums
    ProjectStatus,
    WaveStatus,
    BatchStatus,
    FileStatus,
    FileType,
    VersionStatus,
    DataType,
    TransformOperationType,
    ScopeType,
    TransformStatus,
    ReadinessCheckStatus,
    
    # Models
    Project,
    ProjectERPSystem,
    Wave,
    Batch,
)

# ============================================================================
# Wave Assignment Models (Entity Hierarchy Refactoring)
# ============================================================================
from .wave_opco_assignment import WaveOpCoAssignment
from .wave_entity_assignment import WaveEntityAssignment

# ============================================================================
# Table Registry Models — Client Data DB (Schema Mapping System)
# ============================================================================
from .table_registry_clientdata_models import (
    SourceTableDefinition,
    LoadTableDefinition,
    ReferenceTableDefinition,
    SourceToLoadMapping,
    FieldMappingDetail,
)
from .transformation_table_model import TransformationTableDefinition

# ============================================================================
# AI Provider Config Models — Platform DB (Super User Only)
# ============================================================================
from .table_registry_models import (
    AIProviderConfig,
    AIUseCaseConfig,
    AIUsageLog,
)

# Rules Engine models
from .rule_category_model import RuleCategory
from .rule_scope_model import RuleScope
from .rule_model import Rule as RulesEngineRule  # Alias to avoid conflict
from .rules_engine_models import (
    RuleDependency,
    ProjectRule,
    RuleExecution,
)

# Organization models (OpCos, ERP, Entity Types)
from .organization_models import (
    OperatingCompany,
    ERPSystem,
    ERPModule,
    EntityType,
    EntityRelationship,
)

# Dataset models (LEGACY - will be migrated to file_model)
from .dataset_models import (
    File as LegacyFile,  # ← RENAMED to avoid conflict with new File model
    Dataset,
    DatasetVersion,
    ColumnTag,
    VersionColumn,
    VersionColumnTag,
)

# ============================================================================
# Comprehensive File Catalog Model
# ============================================================================
from .file_model import FileCatalog  # ← NEW comprehensive file catalog model (100+ attributes)

# Transform models
from .transform_models import (
    TransformSet,
    TransformOperation,
    TransformTemplate,
    ReadinessCheck,
)

# Client data models (stored in Client Data DB)
from .client_data_models import (
    VersionRow,
    CellOverride,
    RowAnomaly,
    ColumnProfile,
)

# ============================================================================
# Sign-off & Reporting Models
# ============================================================================
from .sign_off_models import (
    WorkflowSignOff,
    SignOffStage,
    SignOffRole,
    SignOffStatus,
    ReportSchedule,
)

# ============================================================================
# Notification Models (In-App Notifications + User Preferences)
# ============================================================================
from .notification import (
    # Enums
    NotificationTypeEnum,
    NotificationSeverityEnum,
    NotificationPriorityEnum,
    NotificationStatusEnum,
    # Models
    Notification,
    NotificationPreferences,
)

# ============================================================================
# Enhanced Governance models (Issues, Decisions, Comments, History)
# ============================================================================
from .governance_models import (
    # Issue Enums
    IssueSeverity,
    IssueStatus,
    IssueType,
    IssueSource,

    # Decision Enums
    DecisionStatus,
    DecisionType,
    DecisionImpact,

    # Comment Enum
    CommentType,

    # Task Enums
    TaskStatus,
    TaskType,
    GovernanceItemType,
    DependencyType,

    # Issue Models
    Issue,
    IssueComment,
    IssueHistory,

    # Decision Models
    Decision,
    DecisionComment,
    DecisionHistory,

    # Task Models
    Task,
    TaskComment,
    TaskHistory,
    TaskDependency,

    # Cross-Linking
    LinkType,
    GovernanceItemLink,

    # Labels
    LabelCategory,
    GovernanceLabel,
    GovernanceItemLabel,

    # SLA
    SLAConfiguration,

    # Legacy/Other Governance Models
    Ruleset,
    RulesetRule,
    AuditLog,
)

# ============================================================================
# Oracle Integration Models (Oracle Fusion Cloud Integration)
# ============================================================================
from .oracle_models import (
    OracleAPIConfig,
    OraclePayloadTemplate,
    OracleLoadJob,
    OracleLoadResult,
)

# ============================================================================
# Reconciliation Models
# ============================================================================
from .reconciliation_models import (
    Reconciliation,
    ReconciliationDiscrepancy,
    ReconciliationStatus,
    ReconciliationType,
    DiscrepancyStatus
)

# ============================================================================
# Oracle Fusion Discovery Models
# ============================================================================
from .discovery_models import (
    DiscoveryStatus,
    DiscoveryType,
    ResultAction,
    ReviewStatus,
    DiscoveryRun,
    DiscoveryRunResult,
)

# ============================================================================
# Oracle Fusion New Implementation Models
# ============================================================================
from .oracle_fusion_models import (
    OracleFusionEndpoint,
    OracleFusionSchema,
    OracleFusionEndpointTemplate,
    OracleFusionValidationIssue,
    OracleFusionEndpointTest,
    OracleFusionLoadExecution,
    OracleFusionLoadDetail,
    OracleFusionReferenceData,
)

# ============================================================================
# Mapping & Governance Models (Enhanced for Schema Mapping System)
# ============================================================================
from .mapping_governance_models import (
    DeploymentEnvironment,
    MappingVersion,
    MappingApprovalRule,
    MappingApproval,
    MappingTag,
    MappingEnvironmentDeployment,
    MappingChangelog,
)

# ============================================================================
# Teams Integration Models (Microsoft Teams / Entra ID)
# ============================================================================
from .teams_models import (
    TeamsConfig,
    TeamsRoleMapping,
    TeamsChannelMapping,
)

# ============================================================================
# Mention Models (Platform-wide @mention system)
# ============================================================================
from .mention_models import Mention

# ============================================================================
# Shoutout Models (Team Recognition)
# ============================================================================
from .shoutout_models import (
    Shoutout,
    ShoutoutReaction,
)

# ============================================================================
# Mapping Execution Models (Transform & Load Engine)
# ============================================================================
from .mapping_execution_models import (
    # Enums
    MappingExecutionStatus,
    RecordExecutionStatus,
    ErrorSeverity,
    ErrorCategory,
    ExecutionMode,
    
    # Models
    MappingExecution,
    MappingExecutionRecord,
    MappingExecutionError,
)

# ============================================================================
# Mapping AI Suggestion Models (Phase 5B — AI-assisted mapping)
# ============================================================================
from .mapping_ai_suggestion import MappingAISuggestion

# ============================================================================
# Qualification Models (Data Profiling & Scoring)
# ============================================================================
from .qualification_models import (
    QualificationRule,
    QualificationProfile,
    QualificationScore,
)

# ============================================================================
# Column Alias Models (Column Name Equivalence Groups)
# ============================================================================
from .column_alias_models import (
    ColumnAliasGroup,
    ColumnAliasEntry,
)

# ============================================================================
# File Promotion Models (Source Table Promotion Pipeline)
# ============================================================================
from .file_promotion_model import FilePromotion

# ============================================================================
# Fusion Extraction Template Models (BIP SQL Templates — Phase 6)
# ============================================================================
from .fusion_extraction_template import FusionExtractionTemplate

# ============================================================================
# Global Reference Models (Platform DB — Phase 1)
# ============================================================================
from .ref_global_models import (
    RefGlobalCountry,
    RefGlobalCurrency,
    RefGlobalLanguage,
    RefGlobalSubdivision,
    RefGlobalPhoneFormat,
    RefGlobalPostalFormat,
    RefGlobalTaxIdFormat,
    RefGlobalUom,
    RefGlobalIndustryCode,
)

# ============================================================================
# Crosswalk Mapping Models (Platform DB — Phase 4)
# ============================================================================
from .ref_crosswalk_models import (
    CrosswalkSet,
    CrosswalkRule,
)

# ============================================================================
# Fusion Instance & Snapshot Models (Client Data DB — Phase 2)
# ============================================================================
from .ref_fusion_models import (
    FusionInstance,
    RefSnapshot,
    RefSnapshotObject,
)

# ============================================================================
# Fusion Reference Object Models (Client Data DB — Phase 3, 31 tables)
# ============================================================================
from .ref_fusion_objects import (
    RefFusionLedger,
    RefFusionLegalEntity,
    RefFusionBusinessUnit,
    RefFusionBuLeMap,
    RefFusionLedgerLeMap,
    RefFusionCodeSet,
    RefFusionCodeValue,
    RefFusionCodeValueAlias,
    RefFusionCodeValueAttr,
    RefFusionHierarchy,
    RefFusionHierarchyNode,
    RefFusionHierarchyEdge,
    RefFusionCoa,
    RefFusionCoaSegment,
    RefFusionSegmentValue,
    RefFusionLocation,
    RefFusionItemOrg,
    RefFusionUom,
    RefFusionUomConversion,
    RefFusionCategorySet,
    RefFusionCategory,
    RefFusionDepartment,
    RefFusionJob,
    RefFusionGrade,
    RefFusionPosition,
    RefFusionPaymentTerm,
    RefFusionTaxCode,
    RefFusionBank,
    RefFusionBankBranch,
    RefFusionFlexfield,
    RefFusionFlexfieldSegment,
)

# All models list for reference
__all__ = [
    # ========================================================================
    # Base Classes
    # ========================================================================
    "Base",
    "ClientDataBase",
    "TimestampMixin",
    "UUIDMixin",
    "AuditMixin",
    "SoftDeleteMixin",
    
    # ========================================================================
    # System Setting Models
    # ========================================================================
    "SystemSetting",
    
    # ========================================================================
    # Platform Enums
    # ========================================================================
    "ProjectStatus",
    "WaveStatus",
    "BatchStatus",
    "FileStatus",
    "FileType",
    "VersionStatus",
    "DataType",
    "TransformOperationType",
    "ScopeType",
    "TransformStatus",
    "ReadinessCheckStatus",

    # ========================================================================
    # Wave Assignment Models (Entity Hierarchy Refactoring)
    # ========================================================================
    "WaveOpCoAssignment",
    "WaveEntityAssignment",

    # ========================================================================
    # Table Registry Models
    # ========================================================================
    "SourceTableDefinition",
    "LoadTableDefinition",
    "ReferenceTableDefinition",
    "SourceToLoadMapping",
    "FieldMappingDetail",
    "TransformationTableDefinition",
    "AIProviderConfig",
    "AIUseCaseConfig",
    "AIUsageLog",

    # ========================================================================
    # Mapping & Governance Models
    # ========================================================================
    "DeploymentEnvironment",
    "MappingVersion",
    "MappingApprovalRule",
    "MappingApproval",
    "MappingTag",
    "MappingEnvironmentDeployment",
    "MappingChangelog",
    
    # ========================================================================
    # Governance Enums (Enhanced)
    # ========================================================================
    "IssueSeverity",
    "IssueStatus",
    "IssueType",
    "IssueSource",
    "DecisionStatus",
    "DecisionType",
    "DecisionImpact",
    "CommentType",
    "TaskStatus",
    "TaskType",
    "GovernanceItemType",
    "DependencyType",
    
    # ========================================================================
    # Platform Models
    # ========================================================================
    "Project",
    "ProjectERPSystem",
    "Wave",
    "Batch",
    
    # ========================================================================
    # Organization Models
    # ========================================================================
    "OperatingCompany",
    "ERPSystem",
    "ERPModule",
    "EntityType",
    "EntityRelationship",
    
    # ========================================================================
    # Dataset Models (LEGACY)
    # ========================================================================
    "LegacyFile",  # ← RENAMED from "File" 
    "Dataset",
    "DatasetVersion",
    "ColumnTag",
    "VersionColumn",
    "VersionColumnTag",
    
    # ========================================================================
    # NEW: Comprehensive File Catalog
    # ========================================================================
    "FileCatalog",  # ← NEW comprehensive file catalog model (100+ attributes)
    
    # ========================================================================
    # Transform Models
    # ========================================================================
    "TransformSet",
    "TransformOperation",
    "TransformTemplate",
    "ReadinessCheck",
    "TransformationResults",
    "OSMValidationResults",
    
    # ========================================================================
    # Client Data Models
    # ========================================================================
    "VersionRow",
    "CellOverride",
    "RowAnomaly",
    "ColumnProfile",
    
    # ========================================================================
    # Enhanced Governance Models
    # ========================================================================
    # Issues
    "Issue",
    "IssueComment",
    "IssueHistory",
    
    # Decisions
    "Decision",
    "DecisionComment",
    "DecisionHistory",
    
    # Tasks
    "Task",
    "TaskComment",
    "TaskHistory",
    "TaskDependency",

    # Cross-Linking
    "LinkType",
    "GovernanceItemLink",

    # Labels
    "LabelCategory",
    "GovernanceLabel",
    "GovernanceItemLabel",

    # SLA
    "SLAConfiguration",

    # Other Governance
    "Ruleset",
    "RulesetRule",
    "AuditLog",
    
    # ========================================================================
    # Rules Engine Models
    # ========================================================================
    "RuleCategory",
    "RuleScope",
    "RulesEngineRule",
    "RuleDependency",
    "ProjectRule",
    "RuleExecution",
    
    # ========================================================================
    # Oracle Integration Models
    # ========================================================================
    "OracleAPIConfig",
    "OraclePayloadTemplate",
    "OracleLoadJob",
    "OracleLoadResult",

    # ========================================================================
    # Reconciliation Models
    # ========================================================================
    "Reconciliation",
    "ReconciliationDiscrepancy",
    "ReconciliationStatus",
    "ReconciliationType",
    "DiscrepancyStatus",
    
    # ========================================================================
    # Sign-off & Reporting Models
    # ========================================================================
    "WorkflowSignOff",
    "SignOffStage",
    "SignOffRole",
    "SignOffStatus",
    "ReportSchedule",

    # ========================================================================
    # Notification Models
    # ========================================================================
    "NotificationTypeEnum",
    "NotificationSeverityEnum",
    "NotificationPriorityEnum",
    "NotificationStatusEnum",
    "Notification",
    "NotificationPreferences",

    # ========================================================================
    # Oracle Fusion Discovery Models
    # ========================================================================
    "DiscoveryStatus",
    "DiscoveryType",
    "ResultAction",
    "ReviewStatus",
    "DiscoveryRun",
    "DiscoveryRunResult",

    # ========================================================================
    # Oracle Fusion New Implementation Models
    # ========================================================================
    "OracleFusionEndpoint",
    "OracleFusionSchema",
    "OracleFusionEndpointTemplate",
    "OracleFusionValidationIssue",
    "OracleFusionEndpointTest",
    "OracleFusionLoadExecution",
    "OracleFusionLoadDetail",
    "OracleFusionReferenceData",

    # ========================================================================
    # Teams Integration Models
    # ========================================================================
    "TeamsConfig",
    "TeamsRoleMapping",
    "TeamsChannelMapping",

    # ========================================================================
    # Mention Models
    # ========================================================================
    "Mention",

    # ========================================================================
    # Shoutout Models
    # ========================================================================
    "Shoutout",
    "ShoutoutReaction",

    # ========================================================================
    # Mapping Execution Models (Transform & Load Engine)
    # ========================================================================
    # Enums
    "MappingExecutionStatus",
    "RecordExecutionStatus",
    "ErrorSeverity",
    "ErrorCategory",
    "ExecutionMode",
    # Models
    "MappingExecution",
    "MappingExecutionRecord",
    "MappingExecutionError",

    # ========================================================================
    # Qualification Models (Data Profiling & Scoring)
    # ========================================================================
    "QualificationRule",
    "QualificationProfile",
    "QualificationScore",

    # ========================================================================
    # Column Alias Models (Column Name Equivalence Groups)
    # ========================================================================
    "ColumnAliasGroup",
    "ColumnAliasEntry",

    # ========================================================================
    # File Promotion Models
    # ========================================================================
    "FilePromotion",

    # ========================================================================
    # Fusion Extraction Template Models (Phase 6)
    # ========================================================================
    "FusionExtractionTemplate",

    # ========================================================================
    # Global Reference Models (Phase 1)
    # ========================================================================
    "RefGlobalCountry",
    "RefGlobalCurrency",
    "RefGlobalLanguage",
    "RefGlobalSubdivision",
    "RefGlobalPhoneFormat",
    "RefGlobalPostalFormat",
    "RefGlobalTaxIdFormat",
    "RefGlobalUom",
    "RefGlobalIndustryCode",

    # ========================================================================
    # Crosswalk Mapping Models (Phase 4)
    # ========================================================================
    "CrosswalkSet",
    "CrosswalkRule",

    # ========================================================================
    # Fusion Instance & Snapshot Models (Phase 2)
    # ========================================================================
    "FusionInstance",
    "RefSnapshot",
    "RefSnapshotObject",

    # ========================================================================
    # Fusion Reference Object Models (Phase 3 — 31 tables)
    # ========================================================================
    "RefFusionLedger",
    "RefFusionLegalEntity",
    "RefFusionBusinessUnit",
    "RefFusionBuLeMap",
    "RefFusionLedgerLeMap",
    "RefFusionCodeSet",
    "RefFusionCodeValue",
    "RefFusionCodeValueAlias",
    "RefFusionCodeValueAttr",
    "RefFusionHierarchy",
    "RefFusionHierarchyNode",
    "RefFusionHierarchyEdge",
    "RefFusionCoa",
    "RefFusionCoaSegment",
    "RefFusionSegmentValue",
    "RefFusionLocation",
    "RefFusionItemOrg",
    "RefFusionUom",
    "RefFusionUomConversion",
    "RefFusionCategorySet",
    "RefFusionCategory",
    "RefFusionDepartment",
    "RefFusionJob",
    "RefFusionGrade",
    "RefFusionPosition",
    "RefFusionPaymentTerm",
    "RefFusionTaxCode",
    "RefFusionBank",
    "RefFusionBankBranch",
    "RefFusionFlexfield",
    "RefFusionFlexfieldSegment",
]
