"""
API v1 Router
Aggregates all v1 endpoint routers.

Organized by domain:
- Platform: Projects, Waves, Batches
- Organization: OpCos, ERP Systems, Modules, Entity Types
- Dataset: Datasets, Files, Versions
- Configuration: Load Methods
- Rules Engine: Categories, Scopes, Rules, Execution, Project-Rules, Simulator
- Governance: Issues, Decisions
- Mapping Governance: Versions, Approvals, Deployments, Environments, Tags (Phase 3 Part 2)
- AI Services: Field Mapping, Profiling, Deduplication (Phase 4)
- Mapping Execution: Transform & Load Engine (Phase 5)
- Notifications: In-App Notification System (Project Cancellation Governance)
- Wave Assignments: OpCo and Entity assignments to Waves (Entity Hierarchy Refactoring)
"""

from fastapi import APIRouter

from api.v1.endpoints import search as search_endpoints
from api.v1.endpoints import system_settings as system_settings_endpoints
from api.v1.endpoints import auth_config as auth_config_endpoints

from api.v1.endpoints import (
    # Platform
    projects, waves, batches,
    
    # Organization
    operating_companies, erp_systems, erp_modules, entity_types,
    
    # Dataset
    datasets, files, dataset_versions,
    
    # AI Services
    ai_admin,
    ai_services,
    
    # Configuration
    load_methods,
    
    # Rules Engine
    rule_categories, rule_scopes, rules,
    rule_executions,
    project_rules,
    rule_simulator,
    
    # Governance
    issues,
    decisions,
    tasks,
    governance_links,
    governance_labels,
    sla_configs,
    
    # Data Cleansing
    data_cleaning,
    
    # Oracle Integration
    oracle_configs,
    oracle_templates,
    oracle_payloads,
    oracle_loads,
    reconciliations,

    # Table Registry
    table_registry,

    # Oracle Fusion New Implementation
    oracle_fusion_endpoints,

    # Oracle Fusion Discovery
    oracle_discovery,

    # Reporting & Sign-off
    reports,
    sign_offs,
    
    # Users & Roles
    users, 
    roles,
    
    # Transformations & OSM Address Validations
    transformations,
    osm_validations,
    
    # =========================================================================
    # Phase 3 Part 2: Mapping Governance (NEW)
    # =========================================================================
    mapping_versions,
    mapping_approvals,
    mapping_deployments,
    deployment_environments,
    mapping_tags,
    
    # =========================================================================
    # Phase 5B: AI Mapping Suggestions
    # =========================================================================
    ai_mapping,

    # =========================================================================
    # Phase 5: Mapping Execution (Transform & Load Engine)
    # =========================================================================
    mapping_execution,

    # =========================================================================
    # Phase 5B: Load Execution (Oracle POST + Response Capture)
    # =========================================================================
    load_execution,
    
    # =========================================================================
    # Notifications: In-App Notification System
    # =========================================================================
    notifications,
    
    # =========================================================================
    # Wave Assignments: Entity Hierarchy Refactoring
    # =========================================================================
    wave_opco_assignments,
    wave_entity_assignments,

    # =========================================================================
    # Governance Dashboard
    # =========================================================================
    governance_dashboard,

    # =========================================================================
    # Governance Saved Filters
    # =========================================================================
    governance_filters,

    # =========================================================================
    # Teams Integration + Mentions + Shoutouts
    # =========================================================================
    teams_endpoints,
    mention_endpoints,
    shoutout_endpoints,

    # =========================================================================
    # Qualification & Profiling (Data Readiness Scoring)
    # =========================================================================
    qualification,

    # =========================================================================
    # Column Aliases (Column Name Equivalence Groups)
    # =========================================================================
    column_aliases,

    # =========================================================================
    # File Promotions & Source Table Management
    # =========================================================================
    file_promotions,
    source_table_management,

    # =========================================================================
    # Source Table Rule Execution
    # =========================================================================
    source_table_rules,

    # =========================================================================
    # Week 23: Cross-System Integration + Unified AI Dashboard
    # =========================================================================
    cross_system,
    unified_dashboard,

    # =========================================================================
    # Week 25: AI Chat Streaming + Load Orchestration
    # =========================================================================
    ai_chat,
    load_orchestration,

    # =========================================================================
    # Global Reference Data (Platform DB — cross-project)
    # =========================================================================
    global_references,

    # =========================================================================
    # Fusion Instance & Snapshot Infrastructure (Client Data DB)
    # =========================================================================
    fusion_references,

    # =========================================================================
    # Crosswalk Mapping (Platform DB — Phase 4)
    # =========================================================================
    crosswalks,

    # =========================================================================
    # Fusion Extraction Templates (Platform DB — Phase 6)
    # =========================================================================
    fusion_extraction_templates,

    # =========================================================================
    # Rule Field Selections (User-Driven Field Mapping)
    # =========================================================================
    rule_field_selections,
)

# Create main API router
api_router = APIRouter()


# ============================================================================
# Platform Endpoints
# ============================================================================

api_router.include_router(
    search_endpoints.router
)

api_router.include_router(
    system_settings_endpoints.router
)

api_router.include_router(
    auth_config_endpoints.router,
    tags=["Authentication Config"]
)

api_router.include_router(
    projects.router,
    prefix="/projects",
    tags=["Projects"]
)

api_router.include_router(
    waves.router,
    prefix="/waves",
    tags=["Waves"]
)

api_router.include_router(
    batches.router,
    prefix="/batches",
    tags=["Batches"]
)

# ============================================================================
# Wave Assignment Endpoints (Entity Hierarchy Refactoring)
# NOTE: These are nested under /waves prefix. Endpoints are:
#   - /waves/{wave_id}/opcos/*
#   - /waves/{wave_id}/entities/*
#   - /waves/{wave_id}/scope-summary
# ============================================================================

api_router.include_router(
    wave_opco_assignments.router,
    prefix="/waves",
    tags=["Wave-OpCo Assignments"]
)

api_router.include_router(
    wave_entity_assignments.router,
    prefix="/waves",
    tags=["Wave-Entity Assignments"]
)

# ============================================================================
# AI Services Endpoints
# ============================================================================
api_router.include_router(
    ai_services.router
)

api_router.include_router(
    ai_admin.router
)

# ============================================================================
# Organization Endpoints
# ============================================================================

api_router.include_router(
    operating_companies.router,
    prefix="/operating-companies",
    tags=["Operating Companies"]
)

api_router.include_router(
    erp_systems.router, 
    prefix="/erp-systems", 
    tags=["ERP Systems"]
)

api_router.include_router(
    erp_modules.router, 
    prefix="/erp-modules", 
    tags=["ERP Modules"]
)

api_router.include_router(
    entity_types.router, 
    prefix="/entity-types", 
    tags=["Entity Types"]
)


# ============================================================================
# Dataset Endpoints
# ============================================================================

api_router.include_router(
    datasets.router,
    prefix="/datasets",
    tags=["Datasets"]
)

# FILE MANAGEMENT
api_router.include_router(
    files.router,
)

api_router.include_router(
    dataset_versions.router, 
    prefix="/dataset-versions", 
    tags=["Dataset Versions"]
)


# ============================================================================
# Configuration Endpoints
# ============================================================================

api_router.include_router(
    load_methods.router,
    tags=["Load Methods"]
)


# ============================================================================
# Rules Engine Endpoints
# ============================================================================

api_router.include_router(
    rule_categories.router,
    prefix="/rule-categories",
    tags=["Rules Engine - Categories"]
)

api_router.include_router(
    rule_scopes.router,
    prefix="/rule-scopes",
    tags=["Rules Engine - Scopes"]
)

api_router.include_router(
    rules.router,
    prefix="/rules",
    tags=["Rules Engine - Rules"]
)

api_router.include_router(
    rule_executions.router,
    prefix="/rule-executions",
    tags=["Rules Engine - Execution"]
)

api_router.include_router(
    project_rules.router,
    prefix="/project-rules",
    tags=["Rules Engine - Project Rules"]
)

api_router.include_router(
    rule_simulator.router,
    prefix="/rule-simulator",
    tags=["Rules Engine - Simulator"]
)

# ============================================================================
# Transformations & OSM Address Validation Endpoints
# ============================================================================
api_router.include_router(
    transformations.router,
    prefix="/transformations",
    tags=["transformations"]
)

api_router.include_router(
    osm_validations.router,
    tags=["osm-validation"]
)

# ============================================================================
# Enhanced Governance Endpoints
# ============================================================================

api_router.include_router(
    issues.router,
    prefix="/issues",
    tags=["Governance - Issues"]
)

api_router.include_router(
    decisions.router,
    prefix="/decisions",
    tags=["Governance - Decisions"]
)

api_router.include_router(
    tasks.router,
    prefix="/tasks",
    tags=["Governance - Tasks"]
)

api_router.include_router(
    governance_links.router,
    tags=["Governance - Links"]
)

api_router.include_router(
    governance_labels.router,
    tags=["Governance - Labels"]
)

api_router.include_router(
    sla_configs.router,
    tags=["Governance - SLA"]
)

# ============================================================================
# Oracle Integration Endpoints
# ============================================================================

api_router.include_router(
    oracle_configs.router,
    tags=["Oracle Configs"]
)

api_router.include_router(
    oracle_templates.router,
    tags=["Oracle Templates"]
)

api_router.include_router(
    oracle_payloads.router,
    tags=["Oracle Payloads"]
)

api_router.include_router(
    oracle_loads.router,
    tags=["Oracle Loads"]
)

# ============================================================================
# Table Registry & Field Mapping API routes
# ============================================================================
api_router.include_router(
    table_registry.router,
    prefix="/oracle-fusion/table-registry",
    tags=["Table Registry"]
)

# ============================================================================
# Reconciliation Endpoints
# ============================================================================

api_router.include_router(
    reconciliations.router,
    tags=["Reconciliation"]
)

# ============================================================================
# Reporting & Analytics Endpoints
# ============================================================================

api_router.include_router(
    reports.router,
    tags=["Reports & Analytics"]
)

# ============================================================================
# Sign-off Workflow Endpoints
# ============================================================================

api_router.include_router(
    sign_offs.router,
    tags=["Sign-offs & Approvals"]
)

# ============================================================================
# Users & Roles Endpoints
# ============================================================================
api_router.include_router(
    users.router, 
    tags=["Users"]
)

api_router.include_router(
    roles.router, 
    tags=["Roles"]
)

# ============================================================================
# Oracle Fusion Loader API routes
# ============================================================================
api_router.include_router(
    oracle_fusion_endpoints.router,
    tags=["Oracle Fusion Loader"]
)

# ============================================================================
# Oracle Fusion Discovery API routes
# ============================================================================
api_router.include_router(
    oracle_discovery.router,
    tags=["Oracle Discovery"]
)

# ============================================================================
# Data Cleaning API routes
# ============================================================================
api_router.include_router(
    data_cleaning.router,
    prefix="/data-cleaning",
    tags=["Data Cleaning"]
)

# ============================================================================
# Phase 3 Part 2: Mapping Governance Endpoints (NEW)
# ============================================================================

api_router.include_router(
    mapping_versions.router,
    prefix="/mapping-versions",
    tags=["Mapping Governance - Versions"]
)

api_router.include_router(
    mapping_approvals.router,
    prefix="/mapping-approvals",
    tags=["Mapping Governance - Approvals"]
)

api_router.include_router(
    mapping_deployments.router,
    prefix="/mapping-deployments",
    tags=["Mapping Governance - Deployments"]
)

api_router.include_router(
    deployment_environments.router,
    prefix="/deployment-environments",
    tags=["Mapping Governance - Environments"]
)

api_router.include_router(
    mapping_tags.router,
    prefix="/mapping-tags",
    tags=["Mapping Governance - Tags"]
)

# ============================================================================
# Phase 5B: AI Mapping Suggestions
# ============================================================================

api_router.include_router(
    ai_mapping.router,
    tags=["AI Mapping"]
)

# ============================================================================
# Phase 5: Mapping Execution Endpoints (Transform & Load Engine)
# ============================================================================

api_router.include_router(
    mapping_execution.router,
    tags=["Mapping Execution"]
)

# ============================================================================
# Phase 5B: Load Execution (Oracle POST + Response Capture)
# ============================================================================

api_router.include_router(
    load_execution.router,
    tags=["Load Execution"]
)

# ============================================================================
# Notifications: In-App Notification System (Project Cancellation Governance)
# ============================================================================

api_router.include_router(
    notifications.router,
    tags=["Notifications"]
)

# ============================================================================
# Governance Dashboard (Combined stats, aging, workload, search)
# ============================================================================

api_router.include_router(
    governance_dashboard.router,
    tags=["Governance - Dashboard"]
)

# ============================================================================
# Governance Saved Filters
# ============================================================================

api_router.include_router(
    governance_filters.router,
    tags=["Governance - Saved Filters"]
)

# ============================================================================
# Teams Integration + Mentions + Shoutouts
# ============================================================================

api_router.include_router(
    teams_endpoints.router,
    tags=["Teams Integration"]
)

api_router.include_router(
    mention_endpoints.router,
    tags=["Mentions"]
)

api_router.include_router(
    shoutout_endpoints.router,
    tags=["Shoutouts"]
)

# ============================================================================
# Qualification & Profiling (Data Readiness Scoring)
# ============================================================================

api_router.include_router(
    qualification.router,
    prefix="/qualification",
    tags=["Qualification & Profiling"]
)

# ============================================================================
# Column Aliases (Column Name Equivalence Groups)
# ============================================================================

api_router.include_router(
    column_aliases.router,
    prefix="/column-aliases",
    tags=["Column Aliases"]
)

# ============================================================================
# File Promotions & Source Table Management
# ============================================================================

api_router.include_router(
    file_promotions.router,
    prefix="/file-promotions",
    tags=["File Promotions"]
)

api_router.include_router(
    source_table_management.router,
    prefix="/source-tables",
    tags=["Source Table Management"]
)

# ============================================================================
# Source Table Rule Execution
# ============================================================================

api_router.include_router(
    source_table_rules.router,
    prefix="/source-table-rules",
    tags=["Source Table Rule Execution"]
)

# ============================================================================
# Week 23: Cross-System Integration
# ============================================================================

api_router.include_router(
    cross_system.router,
    tags=["Cross-System Integration"]
)

# ============================================================================
# Week 23: Unified AI Dashboard
# ============================================================================

api_router.include_router(
    unified_dashboard.router,
    tags=["Unified AI Dashboard"]
)

# ============================================================================
# Week 25: AI Chat Streaming
# ============================================================================

api_router.include_router(
    ai_chat.router,
    tags=["AI Chat"]
)

# ============================================================================
# Week 25: Load Orchestration
# ============================================================================

api_router.include_router(
    load_orchestration.router,
    tags=["Load Orchestration"]
)

# ============================================================================
# Global Reference Data (Platform DB — cross-project)
# ============================================================================

api_router.include_router(
    global_references.router,
    tags=["Global References"]
)

# ============================================================================
# Fusion Instance & Snapshot Infrastructure (Client Data DB)
# ============================================================================

api_router.include_router(
    fusion_references.router,
    tags=["Fusion References"]
)

# ============================================================================
# Crosswalk Mapping (Platform DB — Phase 4)
# ============================================================================

api_router.include_router(
    crosswalks.router,
    tags=["Crosswalk Mapping"]
)

# ============================================================================
# Fusion Extraction Templates (Platform DB — Phase 6)
# ============================================================================

api_router.include_router(
    fusion_extraction_templates.router,
    tags=["Fusion Extraction Templates"]
)

# ============================================================================
# Rule Field Selections (User-Driven Field Mapping)
# ============================================================================

api_router.include_router(
    rule_field_selections.router,
    tags=["Rule Field Selections"]
)
