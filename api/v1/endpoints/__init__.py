"""
API v1 Endpoints Package Initialization

Location: api/v1/endpoints/__init__.py

Exports all endpoint modules for router registration.
Organized by domain:
- Platform: Projects, Waves, Batches
- Organization: OpCos, ERP Systems, Modules, Entity Types
- Dataset: Datasets, Files, Versions
- Configuration: Load Methods
- Rules Engine: Categories, Scopes, Rules, Execution, Project-Rules, Simulator
- Governance: Issues, Decisions (Enhanced)
- Oracle Integration: Configs, Templates, Payloads (NEW)
- Mapping Governance: Versions, Approvals, Deployments, Environments, Tags (Phase 3 Part 2)
- AI Services: User-facing AI endpoints, Admin AI endpoints (Phase 4)
- Mapping Execution: Transform & Load execution engine (Phase 5)
- Notifications: In-app notification system (Project Cancellation Governance)
- Wave Assignments: OpCo and Entity assignments to Waves (Entity Hierarchy Refactoring)
"""

# Import all endpoint modules for router registration

# ============================================================================
# Global Search Endpoints
# ============================================================================
from . import search

# ============================================================================
# System Settings Endpoints
# ============================================================================
from . import system_settings

# ============================================================================
# Oracle Fusion Endpoints (Oracle Fusion Cloud) Rest/SOAP
# ============================================================================
from . import oracle_fusion_endpoints

# ============================================================================
# Data Cleaning Endpoints (Rules Engine Integration)
# ============================================================================
from . import data_cleaning

# ============================================================================
# Platform Endpoints
# ============================================================================
from api.v1.endpoints import (
    projects,
    waves,
    batches,
)

# ============================================================================
# Wave Assignment Endpoints (Entity Hierarchy Refactoring)
# ============================================================================
from api.v1.endpoints import (
    wave_opco_assignments,
    wave_entity_assignments,
)

# ============================================================================
# Table Registry Endpoints (Schema Mapping System)
# ============================================================================
from api.v1.endpoints import table_registry

# ============================================================================
# Organization Endpoints
# ============================================================================
from api.v1.endpoints import (
    operating_companies,
    erp_systems,
    erp_modules,
    entity_types,
)

# ============================================================================
# Dataset Endpoints
# ============================================================================
from api.v1.endpoints import (
    datasets,
    files,
    dataset_versions,
)

# ============================================================================
# Data Cleansing Endpoints
# ============================================================================
from api.v1.endpoints import (
    data_cleaning,
)

# ============================================================================
# Configuration Endpoints
# ============================================================================
from api.v1.endpoints import (
    load_methods,
)

# ============================================================================
# Rules Engine Endpoints
# ============================================================================
from api.v1.endpoints import (
    rule_categories,
    rule_scopes,
    rules,
    rule_executions,
    project_rules,
    rule_simulator,
)

# ============================================================================
# Transformations & OSM Address Validation Endpoints
# ============================================================================
from api.v1.endpoints import (
    transformations,
    osm_validations,
)

# ============================================================================
# Enhanced Governance Endpoints
# ============================================================================
from api.v1.endpoints import (
    projects,
    waves,
    batches,
    datasets,
    issues,
    decisions,
)

# ============================================================================
# Oracle Integration Endpoints Only REST
# ============================================================================
from api.v1.endpoints import (
    oracle_configs,
    oracle_templates,
    oracle_payloads,
    oracle_loads,
    reconciliations,
)

# ============================================================================
# Reports & Sign_offs Endpoints
# ============================================================================
from api.v1.endpoints import (
    reports,
    sign_offs,
)

# ============================================================================
# Users & Roles Endpoints
# ============================================================================
from api.v1.endpoints import (
    users,
    roles,
)

# ============================================================================
# Phase 3 Part 2: Mapping Governance Endpoints (NEW)
# ============================================================================
from api.v1.endpoints import (
    mapping_versions,
    mapping_approvals,
    mapping_deployments,
    deployment_environments,
    mapping_tags,
)

# ============================================================================
# Phase 4: AI Services Endpoints (AI Gateway Integration)
# ============================================================================
from api.v1.endpoints import (
    ai_services,
    ai_admin,
)

# ============================================================================
# Phase 5: Mapping Execution Endpoints (Transform & Load Engine)
# ============================================================================
from api.v1.endpoints import mapping_execution

# ============================================================================
# Phase 5B: AI Mapping Suggestions
# ============================================================================
from api.v1.endpoints import ai_mapping

# ============================================================================
# Notifications: In-App Notification System (Project Cancellation Governance)
# ============================================================================
from api.v1.endpoints import notifications

# ============================================================================
# Week 23: Cross-System Integration + Unified AI Dashboard
# ============================================================================
from api.v1.endpoints import cross_system
from api.v1.endpoints import unified_dashboard


__all__ = [
    # ========================================================================
    # Global Search Endpoints
    # ========================================================================
    "search",
    
    # ========================================================================
    # System Settings Endpoints
    # ========================================================================    
    "system_settings",
    
    # ========================================================================
    # Platform Endpoints
    # ========================================================================
    "projects",
    "waves",
    "batches",

    # ========================================================================
    # Wave Assignment Endpoints (Entity Hierarchy Refactoring)
    # ========================================================================
    "wave_opco_assignments",
    "wave_entity_assignments",

    # ========================================================================
    # Table Registry Endpoints (Phase 1)
    # ========================================================================
    "table_registry",
    
    # ========================================================================
    # Organization Endpoints
    # ========================================================================
    "operating_companies",
    "erp_systems",
    "erp_modules",
    "entity_types",
    
    # ========================================================================
    # Dataset Endpoints
    # ========================================================================
    "datasets",
    "files",
    "dataset_versions",
    
    # ========================================================================
    # Configuration Endpoints
    # ========================================================================
    "load_methods",
    
    # ========================================================================
    # Rules Engine Endpoints
    # ========================================================================
    "rule_categories",
    "rule_scopes",
    "rules",
    "rule_executions",
    "project_rules",
    "rule_simulator",
    
    # ========================================================================
    # Transformations & OSM Address Validation Endpoints
    # ========================================================================
    "transformations",
    "osm_validations",
    
    # ========================================================================
    # Data Cleansing Endpoints
    # ========================================================================
    "data_cleaning",
    
    # ========================================================================
    # Enhanced Governance Endpoints
    # ========================================================================
    "issues",
    "decisions",
    
    # ========================================================================
    # Oracle Integration Endpoints
    # ========================================================================
    "oracle_configs",
    "oracle_templates",
    "oracle_payloads",
    "oracle_loads",
    "reconciliations",
    "oracle_fusion_endpoints",
    
    # ========================================================================
    # Reports & Sign_offs Endpoints
    # ========================================================================
    "reports",
    "sign_offs",
    
    # ========================================================================
    # Users & Roles Endpoints
    # ========================================================================
    "users",
    "roles",
    
    # ========================================================================
    # Phase 3 Part 2: Mapping Governance Endpoints (NEW)
    # ========================================================================
    "mapping_versions",
    "mapping_approvals",
    "mapping_deployments",
    "deployment_environments",
    "mapping_tags",
    
    # ========================================================================
    # Phase 4: AI Services Endpoints (AI Gateway Integration)
    # ========================================================================
    "ai_services",
    "ai_admin",
    
    # ========================================================================
    # Phase 5: Mapping Execution Endpoints (Transform & Load Engine)
    # ========================================================================
    "mapping_execution",

    # ========================================================================
    # Phase 5B: AI Mapping Suggestions
    # ========================================================================
    "ai_mapping",

    # ========================================================================
    # Notifications: In-App Notification System
    # ========================================================================
    "notifications",

    # ========================================================================
    # Week 23: Cross-System Integration + Unified AI Dashboard
    # ========================================================================
    "cross_system",
    "unified_dashboard",
]
