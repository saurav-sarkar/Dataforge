# Oracle Fusion Endpoint Discovery Tool — Implementation Playbook

> **Project:** DataForge AI – DASM Module  
> **Feature:** Pod Endpoint Repository Builder  
> **Version:** 1.0 | February 2026  
> **Usage:** Execute phases sequentially with Claude Code. Each phase is self-contained and testable.

---

## Table of Contents

- [Pre-Implementation Analysis](#pre-implementation-analysis)
- [Phase 1: Database Schema & Alembic Migration](#phase-1-database-schema--alembic-migration)
- [Phase 2: SQLAlchemy Models](#phase-2-sqlalchemy-models)
- [Phase 3: Pydantic Schemas](#phase-3-pydantic-schemas)
- [Phase 4: Classification Engine Service](#phase-4-classification-engine-service)
- [Phase 5: REST Discovery Service](#phase-5-rest-discovery-service)
- [Phase 6: SOAP Discovery Service](#phase-6-soap-discovery-service)
- [Phase 7: Diff Engine Service](#phase-7-diff-engine-service)
- [Phase 8: Discovery Orchestrator Service](#phase-8-discovery-orchestrator-service)
- [Phase 9: Celery Worker Task](#phase-9-celery-worker-task)
- [Phase 10: API Endpoints](#phase-10-api-endpoints)
- [Phase 11: Router Registration & Integration Wiring](#phase-11-router-registration--integration-wiring)
- [Phase 12: Unit Tests](#phase-12-unit-tests)
- [Phase 13: Integration Tests](#phase-13-integration-tests)
- [Phase 14: End-to-End Tests](#phase-14-end-to-end-tests)
- [Phase 15: Frontend Components](#phase-15-frontend-components)
- [Appendix A: Fixture Data for Tests](#appendix-a-fixture-data-for-tests)
- [Appendix B: Docker & Deployment Notes](#appendix-b-docker--deployment-notes)

---

## Pre-Implementation Analysis

### What Already Exists (DO NOT recreate)

Before writing any code, read these existing files to understand the conventions, imports, and patterns used throughout the project. This is your foundation — every new file must follow these exact patterns.

#### Database Layer (platform_db)

| Table | Row Count | Role in Discovery |
|-------|-----------|-------------------|
| `oracle_api_configs` | 0 | **READ** — Connection credentials, pod URL, auth type (BASIC/OAUTH/TOKEN), API version. Discovery reads this to authenticate with Oracle pod. |
| `erp_systems` | 0 (seed: 1) | **READ** — Single Oracle Fusion system record. Discovery links new endpoints here. |
| `erp_modules` | 0 (seed: 7) | **READ/WRITE** — Module hierarchy: Fusion → ERP → FIN/PROC/PPM + SCM + HCM. Discovery may add new modules for unclassified resources. |
| `entity_types` | 0 (seed: 13) | **WRITE** — Entity/sub-entity definitions. Discovery creates new entity_types from discovered resources. |
| `oracle_fusion_endpoints` | 0 (seed: 67) | **WRITE** — REST/SOAP endpoint configurations. Discovery creates/updates these. Unique constraint on `endpoint_code`. |
| `oracle_fusion_schemas` | 0 (seed: 5) | **WRITE** — Extracted endpoint schemas. Discovery populates with /describe data. |
| `oracle_fusion_endpoint_templates` | 0 (seed: 5) | **WRITE** — Suggested field mappings. Discovery generates after schema extraction. |
| `oracle_fusion_endpoint_tests` | 0 | **READ** — Test history for validation. |
| `oracle_fusion_load_executions` | 0 | **NOT TOUCHED** — Separate loading workflow. |
| `oracle_fusion_load_details` | 0 | **NOT TOUCHED** — Separate loading workflow. |
| `oracle_fusion_reference_data` | 0 | **NOT TOUCHED** — Separate reference data workflow. |

#### Existing API Endpoints (DO NOT duplicate)

```
POST   /api/v1/oracle-configs                              → Create Oracle config
GET    /api/v1/oracle-configs                              → List configs
GET    /api/v1/oracle-configs/{config_id}                  → Get config
PUT    /api/v1/oracle-configs/{config_id}                  → Update config
DELETE /api/v1/oracle-configs/{config_id}                  → Delete config
POST   /api/v1/oracle-configs/{config_id}/test-connection  → Test connectivity

POST   /api/v1/oracle-fusion/endpoints                    → Create endpoint
GET    /api/v1/oracle-fusion/endpoints                    → List endpoints (filter by entity_type_id)
GET    /api/v1/oracle-fusion/endpoints/{endpoint_id}      → Get endpoint
GET    /api/v1/oracle-fusion/endpoints/code/{endpoint_code} → Get by code
PUT    /api/v1/oracle-fusion/endpoints/{endpoint_id}      → Update endpoint
DELETE /api/v1/oracle-fusion/endpoints/{endpoint_id}      → Delete endpoint

POST   /api/v1/oracle-fusion/schemas/extract              → Extract schema (async)
GET    /api/v1/oracle-fusion/schemas/{schema_id}          → Get schema
GET    /api/v1/oracle-fusion/schemas                      → List schemas

POST   /api/v1/oracle-fusion/validate/endpoint/{endpoint_id}  → Validate config
POST   /api/v1/oracle-fusion/validate/test/{endpoint_id}      → Test endpoint
```

#### Existing File Structure (follow these conventions)

```
Claude Code: Read these files first to understand patterns
──────────────────────────────────────────────────────────
# Models — observe Base class, column naming, relationship patterns
cat src/models/oracle_fusion_models.py
cat src/models/oracle_config_models.py
cat src/models/entity_type_models.py
cat src/models/erp_models.py

# Schemas — observe Pydantic v2 patterns, Optional fields, validators
cat schemas/oracle_fusion_schemas.py
cat schemas/oracle_config_schemas.py

# Endpoints — observe router setup, tags, dependency injection, error handling
cat api/v1/endpoints/oracle_fusion_endpoints.py
cat api/v1/endpoints/oracle_configs.py

# Services — observe session handling, async patterns, error classes
cat services/oracle_fusion_service.py
cat services/oracle_config_service.py

# Workers — observe Celery task patterns, progress reporting, error handling
cat src/workers/celery_app.py
cat src/workers/data_cleaning_worker.py   # Best reference for async task pattern

# Router — observe how routers are registered with prefixes and tags
cat api/v1/router.py

# Database — observe get_db dependency, engine setup
cat src/core/database.py

# Auth — observe get_current_user dependency
cat api/dependencies/auth.py

# Migrations — observe Alembic conventions
ls migrations/versions/ | head -5
cat migrations/versions/<latest_migration>.py  # Read one for the pattern
```

#### Key Conventions Discovered from Existing Code

```python
# 1. All models use this Base pattern:
from src.core.database import Base
import uuid
from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey, Integer, Text
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func

class MyModel(Base):
    __tablename__ = "my_table"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())

# 2. All schemas use Pydantic v2:
from pydantic import BaseModel, Field
from typing import Optional
from uuid import UUID
from datetime import datetime

# 3. All endpoints use FastAPI dependency injection:
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from src.core.database import get_db

router = APIRouter()

# 4. Celery tasks use this pattern:
from src.workers.celery_app import celery_app
@celery_app.task(bind=True, name="task_name", max_retries=3)
def my_task(self, **kwargs):
    pass

# 5. Services receive db: Session as parameter, not dependency injection

# 6. Docker volumes mount: services/ schemas/ api/ src/ into worker container
```

### What We Are Building (NEW code only)

```
NEW FILES TO CREATE:
────────────────────
migrations/versions/xxxx_add_discovery_tables.py     ← Alembic migration
src/models/discovery_models.py                       ← SQLAlchemy models (2 new tables)
schemas/oracle_discovery_schemas.py                  ← Pydantic request/response schemas
services/oracle_discovery_service.py                 ← Orchestrator
services/oracle_rest_discoverer.py                   ← REST /describe parser
services/oracle_soap_discoverer.py                   ← SOAP ServiceCatalog client
services/oracle_classifier.py                        ← Module/entity classification
services/oracle_diff_engine.py                       ← Differential sync
src/workers/oracle_discovery_worker.py               ← Celery async task
api/v1/endpoints/oracle_discovery.py                 ← FastAPI router (11 endpoints)
migrations/seed_data/discovery_classification_rules.json  ← Default mapping rules
tests/unit/test_oracle_classifier.py                 ← Classification unit tests
tests/unit/test_oracle_diff_engine.py                ← Diff engine unit tests
tests/unit/test_oracle_rest_discoverer.py            ← REST parser unit tests
tests/integration/test_oracle_discovery_api.py       ← API integration tests
tests/e2e/test_discovery_workflow.py                 ← Full E2E workflow test
docs/oracle_discovery_api.md                         ← API documentation

FILES TO MODIFY:
────────────────
api/v1/router.py                                    ← Add discovery router
src/workers/celery_app.py                            ← Register discovery task
```

---

## Phase 1: Database Schema & Alembic Migration

### Learning Goal
Understand Alembic migrations, PostgreSQL DDL, foreign keys, indexes, and how DataForge AI manages schema evolution.

### Pre-read
```bash
# Claude Code: Read existing migration to understand the pattern
ls migrations/versions/
cat migrations/env.py
cat migrations/versions/<pick_any_recent_migration>.py
```

### Step 1.1: Create the Alembic Migration

```bash
# Claude Code command:
cd C:\MyWorkspace\DataForgeAI\dataforgeAI-repos\df-DASM
alembic revision --autogenerate -m "add_discovery_runs_and_results_tables"
```

### Step 1.2: Write the Migration Content

**File:** `migrations/versions/xxxx_add_discovery_tables.py`

The migration must create two new tables and add columns to three existing tables. Here is the complete DDL specification:

#### Table: `discovery_runs`

```sql
CREATE TABLE discovery_runs (
    -- Primary key
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Foreign keys
    oracle_config_id        UUID NOT NULL REFERENCES oracle_api_configs(id),
    project_id              UUID NOT NULL REFERENCES projects(id),
    
    -- Discovery scope & status
    discovery_scope         VARCHAR(20) NOT NULL,       -- 'REST', 'SOAP', 'BOTH'
    status                  VARCHAR(30) NOT NULL DEFAULT 'PENDING',
    -- Status values: PENDING, RUNNING, DISCOVERING_REST, DISCOVERING_SOAP,
    --   EXTRACTING_SCHEMAS, CLASSIFYING, DIFFING, REVIEW_PENDING,
    --   APPROVED, COMMITTED, FAILED, CANCELLED
    
    -- REST discovery metadata
    rest_api_base_paths     JSONB,                      -- ["fscmRestApi","hcmRestApi"]
    rest_version_used       VARCHAR(50),                -- e.g. "11.13.18.05"
    
    -- Counts
    total_rest_resources    INTEGER,
    total_soap_services     INTEGER,
    total_endpoints_generated INTEGER,
    total_new               INTEGER,
    total_modified          INTEGER,
    total_removed           INTEGER,
    total_unchanged         INTEGER,
    
    -- Progress tracking
    progress_pct            NUMERIC(5,2),               -- 0.00 to 100.00
    progress_message        TEXT,
    
    -- Error handling
    error_message           TEXT,
    error_details           JSONB,
    
    -- Celery task tracking
    celery_task_id          VARCHAR(255),
    
    -- Timestamps
    started_at              TIMESTAMP,
    completed_at            TIMESTAMP,
    
    -- Review/commit audit
    reviewed_by             VARCHAR(100),
    reviewed_at             TIMESTAMP,
    committed_by            VARCHAR(100),
    committed_at            TIMESTAMP,
    
    -- Standard audit
    created_by              VARCHAR(100) NOT NULL DEFAULT 'system',
    created_at              TIMESTAMP NOT NULL DEFAULT now(),
    updated_at              TIMESTAMP NOT NULL DEFAULT now()
);

-- Indexes
CREATE INDEX idx_discovery_runs_config ON discovery_runs(oracle_config_id);
CREATE INDEX idx_discovery_runs_project ON discovery_runs(project_id);
CREATE INDEX idx_discovery_runs_status ON discovery_runs(status);
CREATE INDEX idx_discovery_runs_created ON discovery_runs(created_at DESC);
```

#### Table: `discovery_run_results`

```sql
CREATE TABLE discovery_run_results (
    -- Primary key
    id                          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Parent reference
    discovery_run_id            UUID NOT NULL REFERENCES discovery_runs(id) ON DELETE CASCADE,
    
    -- Source
    discovery_source            VARCHAR(10) NOT NULL,   -- 'REST' or 'SOAP'
    
    -- Oracle resource identification
    resource_name               VARCHAR(200) NOT NULL,  -- e.g. "invoices"
    resource_path               VARCHAR(500) NOT NULL,  -- full URL path
    resource_title              VARCHAR(200),           -- from /describe metadata
    resource_title_plural       VARCHAR(200),
    api_base_path               VARCHAR(100),           -- "fscmRestApi" or "hcmRestApi"
    
    -- Hierarchy
    parent_resource_name        VARCHAR(200),           -- NULL for top-level
    resource_level              INTEGER NOT NULL DEFAULT 1, -- 1=top, 2=child, 3=grandchild
    
    -- Capabilities
    http_methods                JSONB NOT NULL DEFAULT '[]'::jsonb,
    
    -- Extracted schema
    discovered_schema_raw       JSONB,                  -- raw /describe or WSDL response
    discovered_fields           JSONB,                  -- parsed fields array
    discovered_required_fields  JSONB,
    discovered_optional_fields  JSONB,
    discovered_nested_structures JSONB,                 -- child resources
    
    -- SOAP-specific
    soap_service_name           VARCHAR(200),
    soap_namespace              VARCHAR(500),
    soap_wsdl_url               VARCHAR(500),
    soap_operations             JSONB,                  -- array of operation names
    
    -- Auto-classification results
    classified_module_code      VARCHAR(50),
    classified_entity_code      VARCHAR(100),
    classified_category         VARCHAR(100),
    classified_domain           VARCHAR(100),
    classification_confidence   NUMERIC(3,2),           -- 0.00 to 1.00
    
    -- Diff against existing repository
    diff_status                 VARCHAR(20) NOT NULL DEFAULT 'ADDED',
    -- Values: ADDED, MODIFIED, REMOVED, UNCHANGED
    diff_details                JSONB,                  -- field-level changes
    
    -- Link to existing records (for MODIFIED/UNCHANGED)
    existing_endpoint_id        UUID REFERENCES oracle_fusion_endpoints(id),
    existing_entity_type_id     UUID REFERENCES entity_types(id),
    
    -- Review workflow
    review_status               VARCHAR(20) NOT NULL DEFAULT 'PENDING',
    -- Values: PENDING, APPROVED, REJECTED, SKIPPED
    review_notes                TEXT,
    reviewed_by                 VARCHAR(100),
    reviewed_at                 TIMESTAMP,
    
    -- Standard audit
    created_at                  TIMESTAMP NOT NULL DEFAULT now()
);

-- Indexes
CREATE INDEX idx_discovery_results_run ON discovery_run_results(discovery_run_id);
CREATE INDEX idx_discovery_results_source ON discovery_run_results(discovery_source);
CREATE INDEX idx_discovery_results_diff ON discovery_run_results(diff_status);
CREATE INDEX idx_discovery_results_review ON discovery_run_results(review_status);
CREATE INDEX idx_discovery_results_module ON discovery_run_results(classified_module_code);
CREATE INDEX idx_discovery_results_resource ON discovery_run_results(resource_name);
```

#### Alter Existing Tables

```sql
-- Add discovery provenance columns to existing tables
ALTER TABLE oracle_fusion_endpoints
    ADD COLUMN discovery_run_id UUID REFERENCES discovery_runs(id),
    ADD COLUMN discovered_at TIMESTAMP,
    ADD COLUMN is_discovered BOOLEAN NOT NULL DEFAULT false;

ALTER TABLE oracle_fusion_schemas
    ADD COLUMN discovery_run_id UUID REFERENCES discovery_runs(id);

ALTER TABLE entity_types
    ADD COLUMN discovery_run_id UUID REFERENCES discovery_runs(id),
    ADD COLUMN is_discovered BOOLEAN NOT NULL DEFAULT false,
    ADD COLUMN oracle_resource_name VARCHAR(200);
```

### Step 1.3: Verify Migration

```bash
# Claude Code commands:
cd C:\MyWorkspace\DataForgeAI\dataforgeAI-repos\df-DASM

# Check migration SQL before applying
alembic upgrade head --sql

# Apply migration
alembic upgrade head

# Verify tables exist
docker exec -it dasm-postgres psql -U dataforge -d dataforge_platform -c "\dt discovery*"
docker exec -it dasm-postgres psql -U dataforge -d dataforge_platform -c "\d discovery_runs"
docker exec -it dasm-postgres psql -U dataforge -d dataforge_platform -c "\d discovery_run_results"

# Verify new columns on existing tables
docker exec -it dasm-postgres psql -U dataforge -d dataforge_platform -c "SELECT column_name FROM information_schema.columns WHERE table_name='oracle_fusion_endpoints' AND column_name LIKE '%discover%';"
```

### Checkpoint ✅
- [ ] Two new tables created: `discovery_runs`, `discovery_run_results`
- [ ] Three existing tables altered with discovery columns
- [ ] All foreign keys reference correct tables
- [ ] All indexes created
- [ ] Migration reversible: `alembic downgrade -1` works cleanly

---

## Phase 2: SQLAlchemy Models

### Learning Goal
Understand SQLAlchemy 2.0 declarative models, relationship definitions, and how DataForge AI structures its model layer.

### Pre-read
```bash
# Claude Code: Study these existing models to match patterns exactly
cat src/models/oracle_fusion_models.py
cat src/models/oracle_config_models.py
cat src/models/entity_type_models.py
```

### Step 2.1: Create Discovery Models

**File:** `src/models/discovery_models.py`

```python
"""
SQLAlchemy models for Oracle Fusion Endpoint Discovery.

Tables:
    - discovery_runs: Tracks each discovery execution
    - discovery_run_results: Individual discovered resources (staging area)
"""
import uuid
from sqlalchemy import (
    Column, String, Boolean, DateTime, Integer, Text,
    ForeignKey, Numeric
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from src.core.database import Base


class DiscoveryRun(Base):
    """Tracks a single endpoint discovery execution against an Oracle pod."""
    __tablename__ = "discovery_runs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # Foreign keys
    oracle_config_id = Column(
        UUID(as_uuid=True),
        ForeignKey("oracle_api_configs.id"),
        nullable=False
    )
    project_id = Column(
        UUID(as_uuid=True),
        ForeignKey("projects.id"),
        nullable=False
    )

    # Discovery scope & status
    discovery_scope = Column(String(20), nullable=False)  # REST, SOAP, BOTH
    status = Column(String(30), nullable=False, default="PENDING")

    # REST discovery metadata
    rest_api_base_paths = Column(JSONB)
    rest_version_used = Column(String(50))

    # Counts
    total_rest_resources = Column(Integer)
    total_soap_services = Column(Integer)
    total_endpoints_generated = Column(Integer)
    total_new = Column(Integer)
    total_modified = Column(Integer)
    total_removed = Column(Integer)
    total_unchanged = Column(Integer)

    # Progress tracking
    progress_pct = Column(Numeric(5, 2))
    progress_message = Column(Text)

    # Error handling
    error_message = Column(Text)
    error_details = Column(JSONB)

    # Celery integration
    celery_task_id = Column(String(255))

    # Timestamps
    started_at = Column(DateTime)
    completed_at = Column(DateTime)

    # Review/commit audit
    reviewed_by = Column(String(100))
    reviewed_at = Column(DateTime)
    committed_by = Column(String(100))
    committed_at = Column(DateTime)

    # Standard audit
    created_by = Column(String(100), nullable=False, default="system")
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())

    # Relationships
    results = relationship(
        "DiscoveryRunResult",
        back_populates="discovery_run",
        cascade="all, delete-orphan",
        lazy="dynamic"
    )

    def __repr__(self):
        return f"<DiscoveryRun(id={self.id}, status={self.status}, scope={self.discovery_scope})>"


class DiscoveryRunResult(Base):
    """A single discovered resource/endpoint from a discovery run."""
    __tablename__ = "discovery_run_results"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # Parent reference
    discovery_run_id = Column(
        UUID(as_uuid=True),
        ForeignKey("discovery_runs.id", ondelete="CASCADE"),
        nullable=False
    )

    # Source
    discovery_source = Column(String(10), nullable=False)  # REST or SOAP

    # Oracle resource identification
    resource_name = Column(String(200), nullable=False)
    resource_path = Column(String(500), nullable=False)
    resource_title = Column(String(200))
    resource_title_plural = Column(String(200))
    api_base_path = Column(String(100))

    # Hierarchy
    parent_resource_name = Column(String(200))
    resource_level = Column(Integer, nullable=False, default=1)

    # Capabilities
    http_methods = Column(JSONB, nullable=False, default=[])

    # Extracted schema
    discovered_schema_raw = Column(JSONB)
    discovered_fields = Column(JSONB)
    discovered_required_fields = Column(JSONB)
    discovered_optional_fields = Column(JSONB)
    discovered_nested_structures = Column(JSONB)

    # SOAP-specific
    soap_service_name = Column(String(200))
    soap_namespace = Column(String(500))
    soap_wsdl_url = Column(String(500))
    soap_operations = Column(JSONB)

    # Auto-classification results
    classified_module_code = Column(String(50))
    classified_entity_code = Column(String(100))
    classified_category = Column(String(100))
    classified_domain = Column(String(100))
    classification_confidence = Column(Numeric(3, 2))

    # Diff against existing repository
    diff_status = Column(String(20), nullable=False, default="ADDED")
    diff_details = Column(JSONB)

    # Link to existing records
    existing_endpoint_id = Column(
        UUID(as_uuid=True),
        ForeignKey("oracle_fusion_endpoints.id"),
        nullable=True
    )
    existing_entity_type_id = Column(
        UUID(as_uuid=True),
        ForeignKey("entity_types.id"),
        nullable=True
    )

    # Review workflow
    review_status = Column(String(20), nullable=False, default="PENDING")
    review_notes = Column(Text)
    reviewed_by = Column(String(100))
    reviewed_at = Column(DateTime)

    # Standard audit
    created_at = Column(DateTime, nullable=False, server_default=func.now())

    # Relationships
    discovery_run = relationship("DiscoveryRun", back_populates="results")

    def __repr__(self):
        return f"<DiscoveryRunResult(resource={self.resource_name}, diff={self.diff_status})>"
```

### Step 2.2: Register Models

```bash
# Claude Code: Check how existing models are imported/registered
cat src/models/__init__.py

# If __init__.py imports all models, add:
# from src.models.discovery_models import DiscoveryRun, DiscoveryRunResult
```

### Checkpoint ✅
- [ ] `discovery_models.py` created in `src/models/`
- [ ] Both models importable: `from src.models.discovery_models import DiscoveryRun, DiscoveryRunResult`
- [ ] Relationships defined correctly (DiscoveryRun ↔ DiscoveryRunResult)
- [ ] Models registered in `__init__.py`

---

## Phase 3: Pydantic Schemas

### Learning Goal
Understand Pydantic v2 models for FastAPI request validation and response serialization.

### Pre-read
```bash
# Claude Code: Study existing schema patterns
cat schemas/oracle_fusion_schemas.py
cat schemas/oracle_config_schemas.py
```

### Step 3.1: Create Discovery Schemas

**File:** `schemas/oracle_discovery_schemas.py`

Create the following Pydantic models. Match the style of the existing schemas exactly:

```
Request schemas:
  StartDiscoveryRequest         → POST /runs body
  DiscoveryPreviewRequest       → POST /preview body
  ReviewResultRequest           → PATCH /results/{id} body
  BulkReviewRequest             → POST /results/bulk-review body
  CommitDiscoveryRequest        → POST /runs/{id}/commit body
  ThrottleConfig                → Nested config object

Response schemas:
  DiscoveryRunResponse          → Full run with counts and progress
  DiscoveryRunListResponse      → Paginated list wrapper
  DiscoveryRunSummaryResponse   → Aggregated counts by diff_status/module
  DiscoveryResultResponse       → Single result item
  DiscoveryResultListResponse   → Paginated results list
  DiscoveryPreviewResponse      → Preview result (resource count, no full discovery)
  DiffDetailResponse            → Field-level diff details
  CommitResponse                → Commit result with created/updated counts
```

Key field definitions for `StartDiscoveryRequest`:

```python
class ThrottleConfig(BaseModel):
    max_concurrent: int = Field(default=5, ge=1, le=20, description="Max parallel requests to Oracle pod")
    delay_ms: int = Field(default=200, ge=0, le=5000, description="Delay between requests in milliseconds")
    timeout_seconds: int = Field(default=60, ge=10, le=300, description="Per-request timeout")

class StartDiscoveryRequest(BaseModel):
    oracle_config_id: UUID
    project_id: UUID
    discovery_scope: str = Field(default="BOTH", pattern="^(REST|SOAP|BOTH)$")
    rest_api_version: Optional[str] = Field(default=None, description="Override API version")
    include_lov_resources: bool = Field(default=False, description="Include LOV/Lookup resources")
    include_child_resources: bool = Field(default=True)
    max_child_depth: int = Field(default=2, ge=1, le=5)
    module_filter: Optional[list[str]] = Field(default=None, description="Only discover these modules")
    throttle_config: Optional[ThrottleConfig] = None
```

Key field definitions for `DiscoveryRunResponse`:

```python
class DiscoveryRunResponse(BaseModel):
    id: UUID
    oracle_config_id: UUID
    project_id: UUID
    discovery_scope: str
    status: str
    rest_api_base_paths: Optional[list[str]] = None
    rest_version_used: Optional[str] = None
    total_rest_resources: Optional[int] = None
    total_soap_services: Optional[int] = None
    total_endpoints_generated: Optional[int] = None
    total_new: Optional[int] = None
    total_modified: Optional[int] = None
    total_removed: Optional[int] = None
    total_unchanged: Optional[int] = None
    progress_pct: Optional[float] = None
    progress_message: Optional[str] = None
    error_message: Optional[str] = None
    celery_task_id: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    reviewed_by: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    committed_by: Optional[str] = None
    committed_at: Optional[datetime] = None
    created_by: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
```

### Checkpoint ✅
- [ ] All request/response schemas created
- [ ] `model_config = ConfigDict(from_attributes=True)` on all response models
- [ ] Validators for enum fields (discovery_scope, diff_status, review_status)
- [ ] Importable: `from schemas.oracle_discovery_schemas import StartDiscoveryRequest, DiscoveryRunResponse`

---

## Phase 4: Classification Engine Service

### Learning Goal
Understand pattern matching, rule-based classification, and how Oracle Fusion organizes its resources by module.

### Step 4.1: Create Classification Rules Seed

**File:** `migrations/seed_data/discovery_classification_rules.json`

```json
{
  "version": "1.0",
  "description": "Rules for classifying Oracle Fusion resources into DataForge modules",
  "api_base_mapping": {
    "fscmRestApi": ["ERP", "SCM", "PROC", "PPM", "FIN", "COMMON"],
    "hcmRestApi": ["HCM"],
    "crmRestApi": ["CRM"]
  },
  "resource_patterns": [
    {"pattern": "^invoice", "module": "FIN", "domain": "Financials", "category": "AP"},
    {"pattern": "^payable", "module": "FIN", "domain": "Financials", "category": "AP"},
    {"pattern": "^supplier", "module": "PROC", "domain": "Procurement", "category": "Supplier"},
    {"pattern": "^vendor", "module": "PROC", "domain": "Procurement", "category": "Supplier"},
    {"pattern": "^purchaseOrder", "module": "PROC", "domain": "Procurement", "category": "Purchasing"},
    {"pattern": "^requisition", "module": "PROC", "domain": "Procurement", "category": "Purchasing"},
    {"pattern": "^receivable", "module": "FIN", "domain": "Financials", "category": "AR"},
    {"pattern": "^customer", "module": "FIN", "domain": "Financials", "category": "AR"},
    {"pattern": "^receipt", "module": "FIN", "domain": "Financials", "category": "AR"},
    {"pattern": "^journal", "module": "FIN", "domain": "Financials", "category": "GL"},
    {"pattern": "^ledger", "module": "FIN", "domain": "Financials", "category": "GL"},
    {"pattern": "^account", "module": "FIN", "domain": "Financials", "category": "GL"},
    {"pattern": "^fixedAsset", "module": "FIN", "domain": "Financials", "category": "FA"},
    {"pattern": "^asset", "module": "FIN", "domain": "Financials", "category": "FA"},
    {"pattern": "^project", "module": "PPM", "domain": "PPM", "category": "Projects"},
    {"pattern": "^task", "module": "PPM", "domain": "PPM", "category": "Projects"},
    {"pattern": "^expenditure", "module": "PPM", "domain": "PPM", "category": "Projects"},
    {"pattern": "^worker", "module": "HCM", "domain": "HCM", "category": "CoreHR"},
    {"pattern": "^person", "module": "HCM", "domain": "HCM", "category": "CoreHR"},
    {"pattern": "^assignment", "module": "HCM", "domain": "HCM", "category": "CoreHR"},
    {"pattern": "^absence", "module": "HCM", "domain": "HCM", "category": "Absence"},
    {"pattern": "^leave", "module": "HCM", "domain": "HCM", "category": "Absence"},
    {"pattern": "^salary", "module": "HCM", "domain": "HCM", "category": "Compensation"},
    {"pattern": "^compensation", "module": "HCM", "domain": "HCM", "category": "Compensation"},
    {"pattern": "^payroll", "module": "HCM", "domain": "HCM", "category": "Payroll"},
    {"pattern": "^benefit", "module": "HCM", "domain": "HCM", "category": "Benefits"},
    {"pattern": "^talent", "module": "HCM", "domain": "HCM", "category": "Talent"},
    {"pattern": "^learning", "module": "HCM", "domain": "HCM", "category": "Learning"},
    {"pattern": "^recruiting", "module": "HCM", "domain": "HCM", "category": "Recruiting"},
    {"pattern": "^inventory", "module": "SCM", "domain": "SCM", "category": "Inventory"},
    {"pattern": "^item", "module": "SCM", "domain": "SCM", "category": "Inventory"},
    {"pattern": "^order", "module": "SCM", "domain": "SCM", "category": "OrderManagement"},
    {"pattern": "^shipment", "module": "SCM", "domain": "SCM", "category": "Shipping"},
    {"pattern": "Lookup", "module": "COMMON", "domain": "Common", "category": "ReferenceData"},
    {"pattern": "LOV$", "module": "COMMON", "domain": "Common", "category": "ReferenceData"},
    {"pattern": "^common", "module": "COMMON", "domain": "Common", "category": "ReferenceData"},
    {"pattern": "^standard", "module": "COMMON", "domain": "Common", "category": "ReferenceData"}
  ],
  "entity_code_transforms": {
    "description": "Rules to convert Oracle camelCase resource names to UPPER_SNAKE entity codes",
    "examples": {
      "invoices": "INVOICE",
      "invoiceLines": "INVOICE_LINE",
      "purchaseOrders": "PURCHASE_ORDER",
      "purchaseOrderLines": "PURCHASE_ORDER_LINE",
      "commonLookups": "COMMON_LOOKUP"
    }
  }
}
```

### Step 4.2: Create Classification Service

**File:** `services/oracle_classifier.py`

```
Claude Code: Create this file with the following structure:

class OracleResourceClassifier:
    """Classifies discovered Oracle Fusion resources into DataForge module/entity hierarchy."""
    
    def __init__(self, rules_path: str = None):
        """Load classification rules from JSON file."""
        # Load rules from discovery_classification_rules.json
        # Fall back to hardcoded defaults if file not found
    
    def classify_resource(
        self,
        resource_name: str,
        api_base_path: str,
        resource_title: str = None,
        resource_title_plural: str = None,
        usage_hint: str = None  # from x-hints.usage in Oracle describe
    ) -> dict:
        """
        Classify a single resource.
        
        Returns:
            {
                "module_code": "FIN",
                "entity_code": "FIN_INVOICE",
                "category": "AP",
                "domain": "Financials",
                "confidence": 0.95
            }
        """
    
    def generate_entity_code(
        self,
        resource_name: str,
        module_code: str,
        parent_resource_name: str = None
    ) -> str:
        """
        Convert Oracle camelCase resource name to DataForge UPPER_SNAKE entity code.
        
        Examples:
            invoices → FIN_INVOICE
            invoiceLines (parent=invoices) → FIN_INVOICE_LINE
            purchaseOrders → PROC_PURCHASE_ORDER
            workers → HCM_WORKER
        """
        # 1. Remove trailing 's' for plural
        # 2. Split camelCase into parts
        # 3. Convert to UPPER_SNAKE
        # 4. Prepend module_code
        # 5. For children, extract parent entity name
    
    def _camel_to_snake(self, name: str) -> str:
        """Convert camelCase to UPPER_SNAKE_CASE."""
        # invoiceLines → INVOICE_LINE
        # purchaseOrders → PURCHASE_ORDER
    
    def _singularize(self, name: str) -> str:
        """Remove trailing 's' but handle edge cases (addresses, statuses)."""
    
    def _match_pattern(self, resource_name: str, api_base: str) -> dict | None:
        """Match resource against classification rules."""
```

### Checkpoint ✅
- [ ] Classification rules JSON created
- [ ] `OracleResourceClassifier` class with all methods implemented
- [ ] `classify_resource()` returns correct module/entity/category for known resources
- [ ] `generate_entity_code()` handles camelCase → UPPER_SNAKE correctly
- [ ] Unknown resources classified as `DISCOVERED_UNCLASSIFIED` with low confidence

---

## Phase 5: REST Discovery Service

### Learning Goal
Understand HTTP client patterns, Oracle REST API /describe mechanism, OpenAPI 3.0 parsing, and async HTTP with rate limiting.

### Pre-read
```bash
# Claude Code: Study how existing Oracle service makes HTTP calls
cat services/oracle_fusion_service.py
cat services/oracle_config_service.py
```

### Step 5.1: Create REST Discoverer

**File:** `services/oracle_rest_discoverer.py`

```
Claude Code: Create this file with the following structure:

import httpx
import asyncio
import logging
from typing import AsyncGenerator

logger = logging.getLogger(__name__)

class OracleRESTDiscoverer:
    """
    Discovers REST endpoints from an Oracle Fusion pod using the /describe mechanism.
    
    Three-pass strategy:
      Pass 1: GET /describe?metadataMode=list  → resource URLs only (fast)
      Pass 2: GET /describe?metadataMode=minimal → resource titles for classification
      Pass 3: GET /{resource}/describe + OpenAPI header → full schema per resource
    """
    
    def __init__(
        self,
        pod_base_url: str,          # e.g. "https://ecif-test.fa.us2.oraclecloud.com"
        api_version: str,            # e.g. "11.13.18.05"
        auth_type: str,              # BASIC, OAUTH, TOKEN
        credentials: dict,           # {username, password} or {token} or {client_id, client_secret, auth_url}
        max_concurrent: int = 5,
        delay_ms: int = 200,
        timeout_seconds: int = 60,
        max_retries: int = 3
    ):
        self.pod_base_url = pod_base_url.rstrip("/")
        self.api_version = api_version
        self.auth_type = auth_type
        self.credentials = credentials
        self.max_concurrent = max_concurrent
        self.delay_ms = delay_ms
        self.timeout = timeout_seconds
        self.max_retries = max_retries
        self._semaphore = asyncio.Semaphore(max_concurrent)
        self._client: httpx.AsyncClient | None = None
    
    # ── API base paths to discover ──
    API_BASES = [
        ("fscmRestApi", "ERP/SCM/Procurement/PPM"),
        ("hcmRestApi", "HCM"),
        # ("crmRestApi", "CX Sales"),  # uncomment if CRM is enabled
    ]
    
    async def _get_auth_headers(self) -> dict:
        """Build authentication headers based on auth_type."""
        # BASIC → base64 encode username:password
        # OAUTH → POST to auth_url to get bearer token, cache it
        # TOKEN → use pre-existing token
    
    async def _make_request(self, url: str, headers: dict = None) -> dict:
        """Make a single HTTP request with retry and rate limiting."""
        # Use self._semaphore to limit concurrency
        # Implement retry with exponential backoff for 429/503
        # Add delay between requests (self.delay_ms)
        # Parse JSON response
        # Raise descriptive error for non-200 responses
    
    async def discover_resource_list(self, api_base: str) -> list[str]:
        """
        Pass 1: Get list of all resource URLs for a given API base.
        
        Calls: GET {pod}/{api_base}/resources/{version}/describe?metadataMode=list
        Returns: List of resource names ["invoices", "suppliers", "workers", ...]
        """
    
    async def discover_resource_metadata(self, api_base: str) -> dict:
        """
        Pass 2: Get minimal metadata for all resources.
        
        Calls: GET {pod}/{api_base}/resources/{version}/describe?metadataMode=minimal
        Returns: Dict of {resource_name: {title, titlePlural, ...}}
        """
    
    async def discover_resource_schema(self, api_base: str, resource_name: str) -> dict:
        """
        Pass 3: Get full schema for a single resource in OpenAPI format.
        
        Calls: GET {pod}/{api_base}/resources/{version}/{resource}/describe
        Headers: Accept: application/vnd.oracle.openapi3+json
        
        Returns: Parsed OpenAPI schema with fields, methods, children
        """
    
    def parse_openapi_schema(self, raw_schema: dict, resource_name: str) -> dict:
        """
        Parse an OpenAPI 3.0 describe response into structured field definitions.
        
        Extracts:
          - fields: [{name, type, maxLength, required, queryable, updatable}]
          - http_methods: [GET, POST, PATCH, DELETE]
          - children: [{name, path, rel}]
          - required_fields: [field_names]
          - optional_fields: [field_names]
        """
        # Parse paths → extract HTTP methods
        # Parse components/schemas → extract field definitions
        # Parse x-links with rel="child" → extract children
        # Separate required vs optional using x-hints and required arrays
    
    async def discover_all(
        self,
        progress_callback=None,  # async callable(pct, message)
        include_lov: bool = False,
        include_children: bool = True,
        max_child_depth: int = 2
    ) -> list[dict]:
        """
        Full discovery across all API bases.
        
        Returns: List of discovered resource dicts ready for DiscoveryRunResult
        """
        # For each API base:
        #   1. discover_resource_list() → get all resource names
        #   2. Filter out LOVs if not include_lov
        #   3. discover_resource_metadata() → get titles
        #   4. For each resource: discover_resource_schema() → get fields
        #   5. For each resource with children: recurse up to max_child_depth
        #   6. Report progress via callback
    
    async def preview(self) -> dict:
        """
        Quick preview: just count resources without full schema extraction.
        Useful for showing estimated discovery time before committing.
        """
        # Only do Pass 1 (list mode) for each API base
        # Return: {api_base: count, total: sum, estimated_time_minutes: ...}
```

### Checkpoint ✅
- [ ] `OracleRESTDiscoverer` class created with all methods
- [ ] Authentication supports BASIC, OAUTH, TOKEN
- [ ] Rate limiting via asyncio.Semaphore
- [ ] Retry with exponential backoff for 429/503
- [ ] OpenAPI 3.0 schema parsing extracts fields, methods, children
- [ ] Progress callback for real-time updates
- [ ] Preview mode for quick resource count

---

## Phase 6: SOAP Discovery Service

### Learning Goal
Understand SOAP/WSDL, XML parsing with `lxml` or `zeep`, and Oracle's ServiceCatalogService.

### Step 6.1: Create SOAP Discoverer

**File:** `services/oracle_soap_discoverer.py`

```
Claude Code: Create this file with the following structure:

class OracleSOAPDiscoverer:
    """
    Discovers SOAP web services from an Oracle Fusion pod using ServiceCatalogService.
    
    Oracle exposes: {pod}/fscmService/ServiceCatalogService?WSDL
    Operation: getAllServiceEndpoints() → returns all SOAP services
    """
    
    def __init__(self, pod_base_url: str, credentials: dict, auth_type: str, timeout: int = 60):
        pass
    
    async def discover_all_services(self, progress_callback=None) -> list[dict]:
        """
        Call getAllServiceEndpoints() and parse the response.
        
        Returns list of dicts:
        [{
            "service_name": "InvoiceService",
            "namespace": "http://xmlns.oracle.com/apps/financials/.../Invoice",
            "endpoint_url": "https://pod/fscmService/InvoiceService",
            "wsdl_url": "https://pod/fscmService/InvoiceService?WSDL",
            "version": "1.0",
            "operations": ["createInvoice", "getInvoice", "updateInvoice"]
        }]
        """
    
    async def fetch_wsdl_operations(self, wsdl_url: str) -> list[str]:
        """
        Fetch a WSDL and extract operation names from portType.
        Returns: ["createInvoice", "getInvoice", ...]
        """
    
    def _build_service_catalog_request(self) -> str:
        """Build the SOAP envelope for getAllServiceEndpoints."""
    
    def _parse_catalog_response(self, xml_response: str) -> list[dict]:
        """Parse XML response into structured service info dicts."""
```

**Note on dependencies:** Add `zeep` or use raw `httpx` + `lxml` for SOAP. Check `requirements.txt` first:
```bash
# Claude Code:
grep -i "zeep\|lxml\|xmltodict" requirements.txt
# If not present, add: zeep>=4.2.1 and lxml>=5.0.0
```

### Checkpoint ✅
- [ ] `OracleSOAPDiscoverer` class created
- [ ] SOAP envelope construction works
- [ ] XML parsing extracts service names, endpoints, WSDLs
- [ ] WSDL parsing extracts operation names
- [ ] Error handling for SOAP faults

---

## Phase 7: Diff Engine Service

### Learning Goal
Understand diffing algorithms, composite key matching, and field-level change detection.

### Step 7.1: Create Diff Engine

**File:** `services/oracle_diff_engine.py`

```
Claude Code: Create this file with the following structure:

class OracleDiffEngine:
    """
    Compares discovered Oracle resources against the existing DataForge repository
    to determine what has been added, modified, removed, or is unchanged.
    """
    
    def __init__(self, db: Session):
        self.db = db
    
    def diff_rest_resources(
        self,
        discovered: list[dict],     # From OracleRESTDiscoverer.discover_all()
        project_id: UUID
    ) -> list[dict]:
        """
        Compare discovered REST resources against existing oracle_fusion_endpoints.
        
        Matching strategy:
          - Primary match: endpoint_code (generated from classification)
          - Fallback match: (protocol=REST, resource_path pattern, rest_method)
          - For entity_types: match by oracle_resource_name
        
        Returns each resource annotated with:
          diff_status: ADDED | MODIFIED | REMOVED | UNCHANGED
          diff_details: {fields_added, fields_removed, fields_modified, ...}
          existing_endpoint_id: UUID or None
          existing_entity_type_id: UUID or None
        """
    
    def diff_soap_services(
        self,
        discovered: list[dict],
        project_id: UUID
    ) -> list[dict]:
        """Compare discovered SOAP services against existing endpoints."""
    
    def _compare_schemas(self, existing_schema: dict, discovered_schema: dict) -> dict:
        """
        Field-level comparison of two schemas.
        
        Returns:
        {
            "fields_added": [{"name": "X", "type": "string"}],
            "fields_removed": [{"name": "Y", "type": "integer"}],
            "fields_modified": [{"name": "Z", "change": "type: number → string", "breaking": true}],
            "children_added": ["childResource"],
            "children_removed": [],
            "methods_changed": {"added": ["DELETE"], "removed": []},
            "has_breaking_changes": true
        }
        """
    
    def _get_existing_endpoints(self, project_id: UUID = None) -> dict:
        """Load existing endpoints indexed by endpoint_code."""
    
    def _get_existing_entity_types(self) -> dict:
        """Load existing entity_types indexed by oracle_resource_name."""
    
    def find_removed_endpoints(
        self,
        discovered_codes: set[str],
        existing_endpoints: dict
    ) -> list[dict]:
        """
        Find endpoints that exist in repo but NOT in discovered set.
        These are flagged as REMOVED (but NOT auto-deleted).
        """
```

### Checkpoint ✅
- [ ] `OracleDiffEngine` class created
- [ ] Composite key matching works for REST and SOAP
- [ ] Field-level diff detects added/removed/modified fields
- [ ] Breaking changes flagged (type changes, required field removal)
- [ ] REMOVED detection does not auto-delete
- [ ] Schema comparison handles nested structures

---

## Phase 8: Discovery Orchestrator Service

### Learning Goal
Understand service orchestration, transaction management, and how multiple services coordinate in a complex workflow.

### Pre-read
```bash
# Claude Code: Study existing service patterns for DB session handling
cat services/oracle_fusion_service.py
```

### Step 8.1: Create Orchestrator Service

**File:** `services/oracle_discovery_service.py`

```
Claude Code: Create this file. This is the central coordinator that:
1. Creates discovery_runs records
2. Delegates to REST/SOAP discoverers
3. Runs classification on discovered resources
4. Runs diff engine against existing repository
5. Saves all results to discovery_run_results
6. Handles commit workflow (upsert into main tables)

class OracleDiscoveryService:
    """
    Orchestrates the full endpoint discovery lifecycle:
    Launch → Discover → Classify → Diff → Review → Commit
    """
    
    def __init__(self, db: Session):
        self.db = db
    
    # ── Launch ──
    async def start_discovery(
        self,
        request: StartDiscoveryRequest,
        created_by: str
    ) -> DiscoveryRun:
        """
        Create a discovery_runs record and return it.
        Does NOT execute discovery — that's the Celery worker's job.
        
        Steps:
        1. Validate oracle_config_id exists and test-connection passes
        2. Check no other RUNNING/PENDING discovery for same config
        3. Create discovery_runs record with status=PENDING
        4. Return the run (Celery task will be dispatched by the endpoint)
        """
    
    # ── Execute (called by Celery worker) ──
    async def execute_discovery(
        self,
        run_id: UUID,
        progress_callback=None
    ) -> DiscoveryRun:
        """
        Full discovery execution. Called by the Celery worker.
        
        Steps:
        1. Load DiscoveryRun, update status to RUNNING
        2. Load oracle_api_config for credentials
        3. If scope includes REST:
           a. Create OracleRESTDiscoverer with config credentials
           b. Update status to DISCOVERING_REST
           c. Call discover_all() → list of resource dicts
        4. If scope includes SOAP:
           a. Create OracleSOAPDiscoverer
           b. Update status to DISCOVERING_SOAP
           c. Call discover_all_services() → list of service dicts
        5. Update status to CLASSIFYING
           a. Create OracleResourceClassifier
           b. Classify each discovered resource
        6. Update status to DIFFING
           a. Create OracleDiffEngine
           b. Diff REST resources
           c. Diff SOAP services
           d. Find removed endpoints
        7. Save all results to discovery_run_results
        8. Update discovery_runs with counts and status=REVIEW_PENDING
        """
    
    # ── Review ──
    def update_result_review(
        self,
        result_id: UUID,
        review_status: str,
        review_notes: str = None,
        reviewed_by: str = "system"
    ) -> DiscoveryRunResult:
        """Update review_status for a single result."""
    
    def bulk_review_results(
        self,
        run_id: UUID,
        result_ids: list[UUID],
        review_status: str,
        reviewed_by: str
    ) -> int:
        """Bulk update review_status. Returns count updated."""
    
    # ── Commit ──
    def commit_discovery(
        self,
        run_id: UUID,
        committed_by: str
    ) -> dict:
        """
        Commit approved results to the main repository tables.
        
        For each APPROVED result:
        - ADDED: Create new entity_types + oracle_fusion_endpoints + schemas
        - MODIFIED: Update existing endpoints + schemas
        - REMOVED: Flag as inactive (do not delete)
        
        Returns: {
            "entities_created": int,
            "endpoints_created": int,
            "endpoints_updated": int,
            "endpoints_deactivated": int,
            "schemas_created": int,
            "templates_created": int
        }
        """
    
    # ── Helpers ──
    def _generate_endpoints_for_resource(self, result: DiscoveryRunResult, ...) -> list[dict]:
        """
        Generate oracle_fusion_endpoints records from a discovered resource.
        
        For REST: creates up to 5 endpoints per resource:
          {ENTITY}_REST_GET_ALL   → GET collection
          {ENTITY}_REST_CREATE    → POST
          {ENTITY}_REST_GET       → GET item
          {ENTITY}_REST_UPDATE    → PATCH item
          {ENTITY}_REST_DELETE    → DELETE item
        Only for methods actually supported (from http_methods).
        
        For SOAP: creates one endpoint per operation:
          {ENTITY}_SOAP_{OPERATION}
        """
    
    def get_run(self, run_id: UUID) -> DiscoveryRun:
        """Get discovery run by ID."""
    
    def list_runs(self, project_id: UUID = None, ...) -> list[DiscoveryRun]:
        """List runs with filters."""
    
    def get_results(self, run_id: UUID, ...) -> list[DiscoveryRunResult]:
        """Get paginated results with filters."""
    
    def get_results_summary(self, run_id: UUID) -> dict:
        """
        Aggregated summary:
        {
            "by_diff_status": {"ADDED": 47, "MODIFIED": 12, ...},
            "by_module": {"FIN": 120, "HCM": 85, ...},
            "by_source": {"REST": 450, "SOAP": 50},
            "total": 500
        }
        """
    
    def cancel_discovery(self, run_id: UUID) -> DiscoveryRun:
        """Cancel a running discovery. Revokes Celery task if still running."""
    
    def get_diff_report(self, run_id: UUID, format: str = "json") -> dict | str:
        """Export diff report as JSON or CSV."""
```

### Checkpoint ✅
- [ ] `OracleDiscoveryService` class with all methods
- [ ] `execute_discovery()` coordinates all sub-services
- [ ] Progress updates at each phase
- [ ] `commit_discovery()` creates proper entity_types + endpoints + schemas
- [ ] Endpoint code generation follows convention: `{ENTITY}_{PROTOCOL}_{METHOD}`
- [ ] Transaction management: commit only on success, rollback on failure

---

## Phase 9: Celery Worker Task

### Learning Goal
Understand Celery async tasks, task binding, progress reporting, error handling, and retry mechanisms.

### Pre-read
```bash
# Claude Code: Study the existing worker pattern carefully — this is your template
cat src/workers/celery_app.py
cat src/workers/data_cleaning_worker.py
```

### Step 9.1: Create Discovery Worker

**File:** `src/workers/oracle_discovery_worker.py`

```python
"""
Celery task for asynchronous Oracle Fusion endpoint discovery.

This task is dispatched when a user clicks "Discover Pod Endpoints"
and runs the full discovery pipeline in the background.
"""
import logging
from uuid import UUID
from src.workers.celery_app import celery_app
from src.core.database import get_db_session  # or however existing workers get DB session

logger = logging.getLogger(__name__)


@celery_app.task(
    bind=True,
    name="oracle_discovery.execute",
    max_retries=1,
    soft_time_limit=1800,   # 30 min soft limit
    time_limit=2400,        # 40 min hard limit
    acks_late=True,
    reject_on_worker_lost=True
)
def execute_discovery_task(self, run_id: str):
    """
    Execute Oracle Fusion endpoint discovery.
    
    Args:
        run_id: UUID of the discovery_runs record
    
    Flow:
        1. Get DB session
        2. Create OracleDiscoveryService
        3. Define progress callback that updates discovery_runs table
        4. Call service.execute_discovery(run_id, progress_callback)
        5. On success: status is already REVIEW_PENDING
        6. On failure: update status to FAILED with error details
    """
    import asyncio
    
    logger.info(f"Starting discovery task for run_id={run_id}")
    
    # Get database session (follow existing worker pattern)
    db = next(get_db_session())
    
    try:
        from services.oracle_discovery_service import OracleDiscoveryService
        service = OracleDiscoveryService(db)
        
        # Update with celery task ID
        run = service.get_run(UUID(run_id))
        run.celery_task_id = self.request.id
        db.commit()
        
        # Define progress callback
        def update_progress(pct: float, message: str):
            """Update discovery run progress in DB."""
            run.progress_pct = pct
            run.progress_message = message
            db.commit()
            # Also update Celery task state for Flower monitoring
            self.update_state(
                state="PROGRESS",
                meta={"progress": pct, "message": message}
            )
        
        # Execute discovery (run the async function synchronously in Celery)
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            loop.run_until_complete(
                service.execute_discovery(UUID(run_id), progress_callback=update_progress)
            )
        finally:
            loop.close()
        
        logger.info(f"Discovery completed for run_id={run_id}")
        return {"run_id": run_id, "status": "REVIEW_PENDING"}
        
    except Exception as e:
        logger.exception(f"Discovery failed for run_id={run_id}: {e}")
        # Update run status to FAILED
        try:
            run = db.query(DiscoveryRun).filter(DiscoveryRun.id == UUID(run_id)).first()
            if run:
                run.status = "FAILED"
                run.error_message = str(e)
                run.error_details = {"exception_type": type(e).__name__, "traceback": str(e)}
                run.completed_at = func.now()
                db.commit()
        except Exception:
            logger.exception("Failed to update run status to FAILED")
        raise
    finally:
        db.close()
```

### Step 9.2: Register Task in Celery App

```bash
# Claude Code: Add task registration
# Read celery_app.py first to see how tasks are registered
cat src/workers/celery_app.py

# Add to the include list or autodiscover:
# include=['src.workers.oracle_discovery_worker']
```

### Checkpoint ✅
- [ ] Worker task created following existing Celery patterns
- [ ] Task registered in celery_app
- [ ] Progress reporting via DB updates AND Celery state updates
- [ ] Error handling catches exceptions, updates run status to FAILED
- [ ] Async-to-sync bridge for asyncio code in Celery
- [ ] Soft/hard time limits configured
- [ ] DB session properly closed in finally block

---

## Phase 10: API Endpoints

### Learning Goal
Understand FastAPI routing, dependency injection, request validation, and async endpoint patterns.

### Pre-read
```bash
# Claude Code: Study these existing endpoints for the exact pattern to follow
cat api/v1/endpoints/oracle_configs.py
cat api/v1/endpoints/oracle_fusion_endpoints.py
```

### Step 10.1: Create Discovery Endpoints

**File:** `api/v1/endpoints/oracle_discovery.py`

Create a FastAPI router with all 11 endpoints:

```python
"""
Oracle Fusion Endpoint Discovery API.

Provides endpoints to trigger, monitor, review, and commit
endpoint discovery from Oracle Fusion pods.
"""
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from uuid import UUID
from typing import Optional

from src.core.database import get_db
from schemas.oracle_discovery_schemas import (
    StartDiscoveryRequest, DiscoveryRunResponse,
    DiscoveryResultResponse, ReviewResultRequest,
    BulkReviewRequest, CommitDiscoveryRequest,
    DiscoveryPreviewRequest, DiscoveryPreviewResponse,
    DiscoveryRunSummaryResponse, CommitResponse
)
from services.oracle_discovery_service import OracleDiscoveryService

router = APIRouter(
    prefix="/oracle-discovery",
    tags=["Oracle Discovery", "Oracle Discovery"]
)


# ── 1. Start Discovery Run ──
@router.post(
    "/runs",
    response_model=DiscoveryRunResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Start endpoint discovery",
    description="Launch an asynchronous endpoint discovery against an Oracle Fusion pod"
)
def start_discovery(
    request: StartDiscoveryRequest,
    db: Session = Depends(get_db)
):
    """
    1. Validate oracle_config exists
    2. Create discovery_runs record
    3. Dispatch Celery task
    4. Return run with status=PENDING and celery_task_id
    """
    service = OracleDiscoveryService(db)
    
    # Create the run record
    import asyncio
    run = asyncio.get_event_loop().run_until_complete(
        service.start_discovery(request, created_by="system")
    )
    
    # Dispatch Celery task
    from src.workers.oracle_discovery_worker import execute_discovery_task
    task = execute_discovery_task.delay(str(run.id))
    
    # Update with celery task ID
    run.celery_task_id = task.id
    db.commit()
    db.refresh(run)
    
    return run


# ── 2. List Discovery Runs ──
@router.get(
    "/runs",
    response_model=list[DiscoveryRunResponse],
    summary="List discovery runs"
)
def list_runs(
    project_id: Optional[UUID] = Query(None),
    oracle_config_id: Optional[UUID] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    service = OracleDiscoveryService(db)
    return service.list_runs(
        project_id=project_id,
        oracle_config_id=oracle_config_id,
        status_filter=status_filter,
        skip=skip,
        limit=limit
    )


# ── 3. Get Discovery Run Detail ──
@router.get(
    "/runs/{run_id}",
    response_model=DiscoveryRunResponse,
    summary="Get discovery run details"
)
def get_run(run_id: UUID, db: Session = Depends(get_db)):
    service = OracleDiscoveryService(db)
    run = service.get_run(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Discovery run not found")
    return run


# ── 4. Cancel Discovery Run ──
@router.post(
    "/runs/{run_id}/cancel",
    response_model=DiscoveryRunResponse,
    summary="Cancel a running discovery"
)
def cancel_run(run_id: UUID, db: Session = Depends(get_db)):
    service = OracleDiscoveryService(db)
    return service.cancel_discovery(run_id)


# ── 5. Get Discovery Results ──
@router.get(
    "/runs/{run_id}/results",
    response_model=list[DiscoveryResultResponse],
    summary="Get discovery results"
)
def get_results(
    run_id: UUID,
    diff_status: Optional[str] = Query(None),
    review_status: Optional[str] = Query(None),
    module: Optional[str] = Query(None),
    source: Optional[str] = Query(None),
    search: Optional[str] = Query(None, description="Search in resource_name"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db)
):
    service = OracleDiscoveryService(db)
    return service.get_results(
        run_id=run_id, diff_status=diff_status,
        review_status=review_status, module=module,
        source=source, search=search,
        skip=skip, limit=limit
    )


# ── 6. Get Results Summary ──
@router.get(
    "/runs/{run_id}/results/summary",
    response_model=DiscoveryRunSummaryResponse,
    summary="Get aggregated results summary"
)
def get_summary(run_id: UUID, db: Session = Depends(get_db)):
    service = OracleDiscoveryService(db)
    return service.get_results_summary(run_id)


# ── 7. Review Single Result ──
@router.patch(
    "/runs/{run_id}/results/{result_id}",
    response_model=DiscoveryResultResponse,
    summary="Review a single discovery result"
)
def review_result(
    run_id: UUID,
    result_id: UUID,
    request: ReviewResultRequest,
    db: Session = Depends(get_db)
):
    service = OracleDiscoveryService(db)
    return service.update_result_review(
        result_id=result_id,
        review_status=request.review_status,
        review_notes=request.review_notes,
        reviewed_by=request.reviewed_by or "system"
    )


# ── 8. Bulk Review Results ──
@router.post(
    "/runs/{run_id}/results/bulk-review",
    summary="Bulk approve/reject/skip results"
)
def bulk_review(
    run_id: UUID,
    request: BulkReviewRequest,
    db: Session = Depends(get_db)
):
    service = OracleDiscoveryService(db)
    count = service.bulk_review_results(
        run_id=run_id,
        result_ids=request.result_ids,
        review_status=request.review_status,
        reviewed_by=request.reviewed_by or "system"
    )
    return {"updated": count}


# ── 9. Commit Discovery ──
@router.post(
    "/runs/{run_id}/commit",
    response_model=CommitResponse,
    summary="Commit approved results to endpoint repository"
)
def commit_discovery(
    run_id: UUID,
    request: CommitDiscoveryRequest = None,
    db: Session = Depends(get_db)
):
    service = OracleDiscoveryService(db)
    committed_by = request.committed_by if request else "system"
    return service.commit_discovery(run_id, committed_by)


# ── 10. Get Diff Report ──
@router.get(
    "/runs/{run_id}/diff-report",
    summary="Download diff report"
)
def get_diff_report(
    run_id: UUID,
    format: str = Query("json", pattern="^(json|csv)$"),
    db: Session = Depends(get_db)
):
    service = OracleDiscoveryService(db)
    return service.get_diff_report(run_id, format=format)


# ── 11. Preview (Dry Run) ──
@router.post(
    "/preview",
    response_model=DiscoveryPreviewResponse,
    summary="Preview discovery scope"
)
async def preview_discovery(
    request: DiscoveryPreviewRequest,
    db: Session = Depends(get_db)
):
    """
    Quick check: test connectivity and count available resources
    without running full discovery.
    """
    service = OracleDiscoveryService(db)
    return await service.preview_discovery(request)
```

### Checkpoint ✅
- [ ] All 11 endpoints implemented
- [ ] Proper HTTP status codes (202 for start, 200 for reads, etc.)
- [ ] Query parameter filters for lists
- [ ] Error handling with HTTPException
- [ ] Celery task dispatched on start

---

## Phase 11: Router Registration & Integration Wiring

### Step 11.1: Register in Main Router

```bash
# Claude Code:
# Read the current router.py to see the pattern
cat api/v1/router.py

# Add the discovery router with the same pattern as existing routers:
# from api.v1.endpoints.oracle_discovery import router as oracle_discovery_router
# api_router.include_router(oracle_discovery_router)
```

### Step 11.2: Verify Integration

```bash
# Claude Code: Rebuild and test
docker-compose build api worker
docker-compose up -d api worker

# Check endpoints are registered
curl http://localhost:8000/docs | grep oracle-discovery

# Check OpenAPI spec
curl http://localhost:8000/openapi.json | python -m json.tool | grep oracle-discovery
```

### Checkpoint ✅
- [ ] Router registered in `api/v1/router.py`
- [ ] Discovery endpoints visible in Swagger UI at `/docs`
- [ ] Worker container can import discovery task
- [ ] No import errors on startup

---

## Phase 12: Unit Tests

### Learning Goal
Understand pytest fixtures, mocking external HTTP calls, and testing service logic in isolation.

### Pre-read
```bash
# Claude Code: Study existing test patterns
ls tests/unit/
cat tests/conftest.py           # shared fixtures
cat tests/unit/test_*.py | head -100  # any existing unit test for patterns
```

### Step 12.1: Test Classification Engine

**File:** `tests/unit/test_oracle_classifier.py`

```python
"""Unit tests for OracleResourceClassifier."""
import pytest
from services.oracle_classifier import OracleResourceClassifier


@pytest.fixture
def classifier():
    return OracleResourceClassifier()


class TestCamelToSnake:
    """Test camelCase → UPPER_SNAKE_CASE conversion."""
    
    @pytest.mark.parametrize("input_name,expected", [
        ("invoices", "INVOICE"),
        ("invoiceLines", "INVOICE_LINE"),
        ("purchaseOrders", "PURCHASE_ORDER"),
        ("purchaseOrderLines", "PURCHASE_ORDER_LINE"),
        ("supplierSites", "SUPPLIER_SITE"),
        ("commonLookups", "COMMON_LOOKUP"),
        ("workers", "WORKER"),
        ("workerAssignments", "WORKER_ASSIGNMENT"),
        ("taxClassificationCodes", "TAX_CLASSIFICATION_CODE"),
        ("glAccountBalances", "GL_ACCOUNT_BALANCE"),
    ])
    def test_camel_to_snake(self, classifier, input_name, expected):
        result = classifier._camel_to_snake(classifier._singularize(input_name))
        assert result == expected


class TestClassifyResource:
    """Test module/entity classification."""
    
    @pytest.mark.parametrize("resource,api_base,expected_module,expected_domain", [
        ("invoices", "fscmRestApi", "FIN", "Financials"),
        ("suppliers", "fscmRestApi", "PROC", "Procurement"),
        ("purchaseOrders", "fscmRestApi", "PROC", "Procurement"),
        ("projects", "fscmRestApi", "PPM", "PPM"),
        ("workers", "hcmRestApi", "HCM", "HCM"),
        ("absences", "hcmRestApi", "HCM", "HCM"),
        ("salaries", "hcmRestApi", "HCM", "HCM"),
        ("inventoryItems", "fscmRestApi", "SCM", "SCM"),
        ("commonLookups", "fscmRestApi", "COMMON", "Common"),
    ])
    def test_classify_known_resources(self, classifier, resource, api_base, expected_module, expected_domain):
        result = classifier.classify_resource(resource, api_base)
        assert result["module_code"] == expected_module
        assert result["domain"] == expected_domain
        assert result["confidence"] > 0.5
    
    def test_classify_unknown_resource(self, classifier):
        result = classifier.classify_resource("xyzUnknownThing", "fscmRestApi")
        assert result["module_code"] == "DISCOVERED_UNCLASSIFIED"
        assert result["confidence"] < 0.5


class TestGenerateEntityCode:
    """Test entity code generation."""
    
    @pytest.mark.parametrize("resource,module,parent,expected", [
        ("invoices", "FIN", None, "FIN_INVOICE"),
        ("invoiceLines", "FIN", "invoices", "FIN_INVOICE_LINE"),
        ("suppliers", "PROC", None, "PROC_SUPPLIER"),
        ("sites", "PROC", "suppliers", "PROC_SUPPLIER_SITE"),
        ("workers", "HCM", None, "HCM_WORKER"),
        ("assignments", "HCM", "workers", "HCM_WORKER_ASSIGNMENT"),
    ])
    def test_generate_entity_code(self, classifier, resource, module, parent, expected):
        result = classifier.generate_entity_code(resource, module, parent)
        assert result == expected
```

### Step 12.2: Test Diff Engine

**File:** `tests/unit/test_oracle_diff_engine.py`

```python
"""Unit tests for OracleDiffEngine."""
import pytest
from unittest.mock import MagicMock, patch
from services.oracle_diff_engine import OracleDiffEngine


@pytest.fixture
def mock_db():
    return MagicMock()


@pytest.fixture
def diff_engine(mock_db):
    return OracleDiffEngine(mock_db)


class TestSchemaComparison:
    """Test field-level schema diffing."""
    
    def test_identical_schemas(self, diff_engine):
        schema = {
            "fields": [
                {"name": "InvoiceId", "type": "integer"},
                {"name": "InvoiceNumber", "type": "string"},
            ],
            "http_methods": ["GET", "POST", "PATCH"],
            "children": ["invoiceLines"]
        }
        result = diff_engine._compare_schemas(schema, schema)
        assert result["fields_added"] == []
        assert result["fields_removed"] == []
        assert result["fields_modified"] == []
        assert result["has_breaking_changes"] is False
    
    def test_field_added(self, diff_engine):
        existing = {"fields": [{"name": "A", "type": "string"}], "http_methods": ["GET"], "children": []}
        discovered = {"fields": [{"name": "A", "type": "string"}, {"name": "B", "type": "integer"}], "http_methods": ["GET"], "children": []}
        result = diff_engine._compare_schemas(existing, discovered)
        assert len(result["fields_added"]) == 1
        assert result["fields_added"][0]["name"] == "B"
        assert result["has_breaking_changes"] is False
    
    def test_field_removed(self, diff_engine):
        existing = {"fields": [{"name": "A", "type": "string"}, {"name": "B", "type": "integer"}], "http_methods": ["GET"], "children": []}
        discovered = {"fields": [{"name": "A", "type": "string"}], "http_methods": ["GET"], "children": []}
        result = diff_engine._compare_schemas(existing, discovered)
        assert len(result["fields_removed"]) == 1
        assert result["fields_removed"][0]["name"] == "B"
    
    def test_field_type_changed_is_breaking(self, diff_engine):
        existing = {"fields": [{"name": "Amount", "type": "number"}], "http_methods": ["GET"], "children": []}
        discovered = {"fields": [{"name": "Amount", "type": "string"}], "http_methods": ["GET"], "children": []}
        result = diff_engine._compare_schemas(existing, discovered)
        assert len(result["fields_modified"]) == 1
        assert result["has_breaking_changes"] is True
    
    def test_method_added(self, diff_engine):
        existing = {"fields": [], "http_methods": ["GET", "POST"], "children": []}
        discovered = {"fields": [], "http_methods": ["GET", "POST", "DELETE"], "children": []}
        result = diff_engine._compare_schemas(existing, discovered)
        assert "DELETE" in result["methods_changed"]["added"]
    
    def test_child_resource_added(self, diff_engine):
        existing = {"fields": [], "http_methods": ["GET"], "children": ["invoiceLines"]}
        discovered = {"fields": [], "http_methods": ["GET"], "children": ["invoiceLines", "invoiceDistributions"]}
        result = diff_engine._compare_schemas(existing, discovered)
        assert "invoiceDistributions" in result["children_added"]
```

### Step 12.3: Test REST Discoverer (OpenAPI parsing)

**File:** `tests/unit/test_oracle_rest_discoverer.py`

```python
"""Unit tests for OracleRESTDiscoverer — specifically the OpenAPI parser."""
import pytest
from services.oracle_rest_discoverer import OracleRESTDiscoverer


# ── Fixture: sample Oracle /describe response in OpenAPI format ──
SAMPLE_OPENAPI_RESPONSE = {
    "openapi": "3.0.0",
    "info": {"title": "Payables Invoices", "version": "11.13.18.05"},
    "paths": {
        "/fscmRestApi/resources/11.13.18.05/invoices": {
            "get": {"summary": "Get all invoices"},
            "post": {"summary": "Create an invoice"}
        },
        "/fscmRestApi/resources/11.13.18.05/invoices/{InvoiceId}": {
            "get": {"summary": "Get invoice"},
            "patch": {"summary": "Update invoice"},
            "delete": {"summary": "Delete invoice"}
        }
    },
    "components": {
        "schemas": {
            "invoices-item": {
                "properties": {
                    "InvoiceId": {
                        "type": "integer", "format": "int64",
                        "readOnly": True, "x-queryable": True,
                        "x-hints": {"updatable": False, "adf-precision": 18}
                    },
                    "InvoiceNumber": {
                        "type": "string", "maxLength": 50,
                        "x-queryable": True, "x-nullable": False,
                        "x-hints": {"updatable": True}
                    },
                    "InvoiceAmount": {
                        "type": "number", "x-queryable": True,
                        "x-hints": {"updatable": True, "adf-precision": 10, "adf-scale": 2}
                    },
                    "SupplierName": {
                        "type": "string", "readOnly": True,
                        "x-queryable": True, "x-hints": {"updatable": False}
                    }
                },
                "required": ["InvoiceNumber"],
                "x-links": [
                    {"rel": "child", "href": ".../invoices/{id}/child/invoiceLines", "title": "Invoice Lines"},
                    {"rel": "child", "href": ".../invoices/{id}/child/invoiceDistributions", "title": "Distributions"}
                ]
            }
        }
    }
}


class TestOpenAPIParser:
    
    @pytest.fixture
    def discoverer(self):
        """Create discoverer without connecting to any pod."""
        return OracleRESTDiscoverer.__new__(OracleRESTDiscoverer)
    
    def test_parse_http_methods(self, discoverer):
        result = discoverer.parse_openapi_schema(SAMPLE_OPENAPI_RESPONSE, "invoices")
        assert set(result["http_methods"]) == {"GET", "POST", "PATCH", "DELETE"}
    
    def test_parse_fields(self, discoverer):
        result = discoverer.parse_openapi_schema(SAMPLE_OPENAPI_RESPONSE, "invoices")
        field_names = [f["name"] for f in result["fields"]]
        assert "InvoiceId" in field_names
        assert "InvoiceNumber" in field_names
        assert "InvoiceAmount" in field_names
    
    def test_parse_required_fields(self, discoverer):
        result = discoverer.parse_openapi_schema(SAMPLE_OPENAPI_RESPONSE, "invoices")
        assert "InvoiceNumber" in result["required_fields"]
    
    def test_parse_children(self, discoverer):
        result = discoverer.parse_openapi_schema(SAMPLE_OPENAPI_RESPONSE, "invoices")
        child_names = [c["title"] for c in result["children"]]
        assert "Invoice Lines" in child_names
        assert "Distributions" in child_names
    
    def test_parse_field_metadata(self, discoverer):
        result = discoverer.parse_openapi_schema(SAMPLE_OPENAPI_RESPONSE, "invoices")
        invoice_id = next(f for f in result["fields"] if f["name"] == "InvoiceId")
        assert invoice_id["type"] == "integer"
        assert invoice_id["read_only"] is True
        assert invoice_id["queryable"] is True
```

### Run Tests

```bash
# Claude Code:
cd C:\MyWorkspace\DataForgeAI\dataforgeAI-repos\df-DASM
pytest tests/unit/test_oracle_classifier.py -v
pytest tests/unit/test_oracle_diff_engine.py -v
pytest tests/unit/test_oracle_rest_discoverer.py -v

# Run all unit tests together
pytest tests/unit/test_oracle_*.py -v --tb=short
```

### Checkpoint ✅
- [ ] All classifier tests pass
- [ ] All diff engine tests pass
- [ ] All OpenAPI parser tests pass
- [ ] No external HTTP calls in unit tests (everything mocked/fixtured)

---

## Phase 13: Integration Tests

### Learning Goal
Understand testing with a real database, FastAPI TestClient, and mocked external services.

### Pre-read
```bash
# Claude Code: Study existing integration test patterns
ls tests/integration/
cat tests/integration/test_*.py | head -100
```

### Step 13.1: Create Integration Tests

**File:** `tests/integration/test_oracle_discovery_api.py`

```python
"""
Integration tests for Oracle Discovery API endpoints.
Tests with real database but mocked Oracle pod responses.
"""
import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, AsyncMock
from uuid import uuid4


class TestDiscoveryAPI:
    """Test the Discovery API endpoints with mocked Oracle responses."""
    
    @pytest.fixture(autouse=True)
    def setup(self, client, db_session):
        """Set up test data: create oracle_api_config and project."""
        # Create a test oracle_api_config
        self.config_id = self._create_test_oracle_config(db_session)
        self.project_id = self._create_test_project(db_session)
        self.client = client
        self.db = db_session
    
    def _create_test_oracle_config(self, db):
        """Insert a test oracle_api_configs record."""
        # Follow existing test patterns for creating test data
        pass
    
    def _create_test_project(self, db):
        """Insert a test projects record."""
        pass
    
    @patch("src.workers.oracle_discovery_worker.execute_discovery_task.delay")
    def test_start_discovery(self, mock_task):
        """Test POST /oracle-discovery/runs creates a run and dispatches task."""
        mock_task.return_value.id = "celery-task-123"
        
        response = self.client.post("/api/v1/oracle-discovery/runs", json={
            "oracle_config_id": str(self.config_id),
            "project_id": str(self.project_id),
            "discovery_scope": "REST"
        })
        
        assert response.status_code == 202
        data = response.json()
        assert data["status"] == "PENDING"
        assert data["discovery_scope"] == "REST"
        assert data["celery_task_id"] is not None
        mock_task.assert_called_once()
    
    def test_list_runs_empty(self):
        response = self.client.get("/api/v1/oracle-discovery/runs")
        assert response.status_code == 200
        assert response.json() == []
    
    def test_get_run_not_found(self):
        response = self.client.get(f"/api/v1/oracle-discovery/runs/{uuid4()}")
        assert response.status_code == 404
    
    @patch("src.workers.oracle_discovery_worker.execute_discovery_task.delay")
    def test_get_run_detail(self, mock_task):
        mock_task.return_value.id = "celery-task-456"
        
        # Start a run
        create_resp = self.client.post("/api/v1/oracle-discovery/runs", json={
            "oracle_config_id": str(self.config_id),
            "project_id": str(self.project_id),
            "discovery_scope": "BOTH"
        })
        run_id = create_resp.json()["id"]
        
        # Get detail
        response = self.client.get(f"/api/v1/oracle-discovery/runs/{run_id}")
        assert response.status_code == 200
        assert response.json()["id"] == run_id
        assert response.json()["discovery_scope"] == "BOTH"
    
    def test_start_discovery_invalid_config(self):
        response = self.client.post("/api/v1/oracle-discovery/runs", json={
            "oracle_config_id": str(uuid4()),
            "project_id": str(self.project_id),
            "discovery_scope": "REST"
        })
        assert response.status_code in [404, 422]
    
    def test_start_discovery_invalid_scope(self):
        response = self.client.post("/api/v1/oracle-discovery/runs", json={
            "oracle_config_id": str(self.config_id),
            "project_id": str(self.project_id),
            "discovery_scope": "INVALID"
        })
        assert response.status_code == 422
    
    def test_review_and_commit_workflow(self):
        """Full workflow: create run → add results → review → commit."""
        # 1. Create a run manually with status=REVIEW_PENDING
        # 2. Insert test discovery_run_results records
        # 3. PATCH to approve individual results
        # 4. POST bulk-review for remaining
        # 5. POST commit
        # 6. Verify entity_types and oracle_fusion_endpoints were created
        pass
```

### Run Integration Tests

```bash
# Claude Code:
pytest tests/integration/test_oracle_discovery_api.py -v --tb=short
```

### Checkpoint ✅
- [ ] API start discovery creates run and dispatches task
- [ ] List/get/filter runs work correctly
- [ ] Review workflow (single + bulk) updates statuses
- [ ] Commit creates records in main tables
- [ ] Error cases handled (404, 422)

---

## Phase 14: End-to-End Tests

### Learning Goal
Understand full workflow testing with mocked external dependencies, verifying the complete pipeline from trigger to committed data.

### Step 14.1: Create E2E Test

**File:** `tests/e2e/test_discovery_workflow.py`

```python
"""
End-to-End test for the complete Oracle Fusion Endpoint Discovery workflow.

This test simulates the entire lifecycle:
  1. Create Oracle API Config
  2. Start discovery run
  3. Worker executes discovery (with mocked Oracle pod responses)
  4. Results appear in discovery_run_results
  5. User reviews results (approve some, reject some)
  6. Commit approved results
  7. Verify entity_types, oracle_fusion_endpoints, oracle_fusion_schemas are populated
  8. Re-run discovery → verify differential sync (UNCHANGED, MODIFIED, ADDED)
"""
import pytest
import json
from unittest.mock import patch, AsyncMock, MagicMock
from uuid import uuid4


# ── Mock Oracle Pod Responses ──

MOCK_REST_LIST_RESPONSE = {
    "Resources": {
        "invoices": {"path": "/fscmRestApi/resources/11.13.18.05/invoices"},
        "suppliers": {"path": "/fscmRestApi/resources/11.13.18.05/suppliers"},
        "purchaseOrders": {"path": "/fscmRestApi/resources/11.13.18.05/purchaseOrders"},
    }
}

MOCK_REST_MINIMAL_RESPONSE = {
    "Resources": {
        "invoices": {"title": "Payables Invoices", "titlePlural": "Payables Invoices"},
        "suppliers": {"title": "Suppliers", "titlePlural": "Suppliers"},
        "purchaseOrders": {"title": "Purchase Orders", "titlePlural": "Purchase Orders"},
    }
}

MOCK_INVOICES_DESCRIBE = {
    "openapi": "3.0.0",
    "info": {"title": "Payables Invoices"},
    "paths": {
        "/fscmRestApi/resources/11.13.18.05/invoices": {
            "get": {}, "post": {}
        },
        "/fscmRestApi/resources/11.13.18.05/invoices/{InvoiceId}": {
            "get": {}, "patch": {}, "delete": {}
        }
    },
    "components": {
        "schemas": {
            "invoices-item": {
                "properties": {
                    "InvoiceId": {"type": "integer", "x-queryable": True},
                    "InvoiceNumber": {"type": "string", "maxLength": 50},
                    "InvoiceAmount": {"type": "number"},
                },
                "required": ["InvoiceNumber"],
                "x-links": [
                    {"rel": "child", "href": ".../invoiceLines", "title": "Invoice Lines"}
                ]
            }
        }
    }
}

MOCK_SOAP_CATALOG_RESPONSE = [
    {
        "service_name": "InvoiceService",
        "namespace": "http://xmlns.oracle.com/apps/financials/Invoice",
        "endpoint_url": "https://pod.example.com/fscmService/InvoiceService",
        "wsdl_url": "https://pod.example.com/fscmService/InvoiceService?WSDL",
        "operations": ["createInvoice", "getInvoice"]
    }
]


class TestDiscoveryE2E:
    """Full end-to-end discovery workflow test."""
    
    @pytest.fixture(autouse=True)
    def setup(self, client, db_session):
        self.client = client
        self.db = db_session
        self._setup_test_data()
    
    def _setup_test_data(self):
        """Create prerequisite records: Oracle config, project, ERP system."""
        # Insert erp_systems record for Oracle Fusion
        # Insert erp_modules hierarchy (at least FIN, PROC)
        # Insert oracle_api_configs with test credentials
        # Insert a project
        pass
    
    @patch("services.oracle_rest_discoverer.OracleRESTDiscoverer")
    @patch("services.oracle_soap_discoverer.OracleSOAPDiscoverer")
    def test_full_discovery_workflow(self, MockSOAP, MockREST):
        """Test the complete happy path: discover → review → commit."""
        
        # ── Step 1: Mock Oracle responses ──
        mock_rest = MockREST.return_value
        mock_rest.discover_all = AsyncMock(return_value=[
            {
                "resource_name": "invoices",
                "resource_path": "/fscmRestApi/resources/11.13.18.05/invoices",
                "resource_title": "Payables Invoices",
                "api_base_path": "fscmRestApi",
                "resource_level": 1,
                "http_methods": ["GET", "POST", "PATCH", "DELETE"],
                "fields": [
                    {"name": "InvoiceId", "type": "integer", "required": False},
                    {"name": "InvoiceNumber", "type": "string", "required": True},
                ],
                "required_fields": ["InvoiceNumber"],
                "children": [{"name": "invoiceLines", "title": "Invoice Lines"}],
                "schema_raw": MOCK_INVOICES_DESCRIBE
            },
            {
                "resource_name": "suppliers",
                "resource_path": "/fscmRestApi/resources/11.13.18.05/suppliers",
                "resource_title": "Suppliers",
                "api_base_path": "fscmRestApi",
                "resource_level": 1,
                "http_methods": ["GET", "POST", "PATCH"],
                "fields": [
                    {"name": "SupplierId", "type": "integer", "required": False},
                    {"name": "SupplierName", "type": "string", "required": True},
                ],
                "required_fields": ["SupplierName"],
                "children": [{"name": "supplierSites", "title": "Sites"}],
                "schema_raw": {}
            }
        ])
        mock_rest.preview = AsyncMock(return_value={
            "fscmRestApi": 2, "hcmRestApi": 0, "total": 2, "estimated_time_minutes": 1
        })
        
        mock_soap = MockSOAP.return_value
        mock_soap.discover_all_services = AsyncMock(return_value=MOCK_SOAP_CATALOG_RESPONSE)
        
        # ── Step 2: Start discovery ──
        with patch("src.workers.oracle_discovery_worker.execute_discovery_task") as mock_task:
            mock_task.delay.return_value.id = "test-celery-id"
            
            start_resp = self.client.post("/api/v1/oracle-discovery/runs", json={
                "oracle_config_id": str(self.oracle_config_id),
                "project_id": str(self.project_id),
                "discovery_scope": "BOTH"
            })
            assert start_resp.status_code == 202
            run_id = start_resp.json()["id"]
        
        # ── Step 3: Simulate worker execution ──
        # Directly call the service instead of going through Celery
        from services.oracle_discovery_service import OracleDiscoveryService
        import asyncio
        
        service = OracleDiscoveryService(self.db)
        loop = asyncio.new_event_loop()
        loop.run_until_complete(service.execute_discovery(run_id))
        loop.close()
        
        # ── Step 4: Verify discovery completed ──
        run_resp = self.client.get(f"/api/v1/oracle-discovery/runs/{run_id}")
        assert run_resp.status_code == 200
        run_data = run_resp.json()
        assert run_data["status"] == "REVIEW_PENDING"
        assert run_data["total_rest_resources"] == 2
        assert run_data["total_new"] > 0
        
        # ── Step 5: Get results and verify ──
        results_resp = self.client.get(f"/api/v1/oracle-discovery/runs/{run_id}/results")
        assert results_resp.status_code == 200
        results = results_resp.json()
        assert len(results) > 0
        
        # All should be ADDED (first run, nothing existed before)
        for r in results:
            assert r["diff_status"] == "ADDED"
            assert r["review_status"] == "PENDING"
            assert r["classified_module_code"] is not None
        
        # ── Step 6: Get summary ──
        summary_resp = self.client.get(f"/api/v1/oracle-discovery/runs/{run_id}/results/summary")
        assert summary_resp.status_code == 200
        summary = summary_resp.json()
        assert summary["by_diff_status"]["ADDED"] > 0
        
        # ── Step 7: Approve all results (bulk) ──
        result_ids = [r["id"] for r in results]
        bulk_resp = self.client.post(
            f"/api/v1/oracle-discovery/runs/{run_id}/results/bulk-review",
            json={
                "result_ids": result_ids,
                "review_status": "APPROVED",
                "reviewed_by": "test_user"
            }
        )
        assert bulk_resp.status_code == 200
        assert bulk_resp.json()["updated"] == len(result_ids)
        
        # ── Step 8: Commit to repository ──
        commit_resp = self.client.post(
            f"/api/v1/oracle-discovery/runs/{run_id}/commit",
            json={"committed_by": "test_user"}
        )
        assert commit_resp.status_code == 200
        commit_data = commit_resp.json()
        assert commit_data["entities_created"] > 0
        assert commit_data["endpoints_created"] > 0
        
        # ── Step 9: Verify data in main tables ──
        # Check entity_types were created
        from src.models.entity_type_models import EntityType
        entities = self.db.query(EntityType).filter(
            EntityType.is_discovered == True
        ).all()
        assert len(entities) > 0
        
        # Check oracle_fusion_endpoints were created
        from src.models.oracle_fusion_models import OracleFusionEndpoint
        endpoints = self.db.query(OracleFusionEndpoint).filter(
            OracleFusionEndpoint.is_discovered == True
        ).all()
        assert len(endpoints) > 0
        
        # Verify endpoint codes follow convention
        endpoint_codes = [e.endpoint_code for e in endpoints]
        assert any("REST_GET_ALL" in code for code in endpoint_codes)
        assert any("REST_CREATE" in code for code in endpoint_codes)
        
        # ── Step 10: Run status should be COMMITTED ──
        final_run = self.client.get(f"/api/v1/oracle-discovery/runs/{run_id}")
        assert final_run.json()["status"] == "COMMITTED"
    
    @patch("services.oracle_rest_discoverer.OracleRESTDiscoverer")
    def test_differential_sync_on_rediscovery(self, MockREST):
        """
        Test that running discovery a second time correctly identifies
        UNCHANGED, MODIFIED, and ADDED resources.
        """
        # 1. First discovery: create initial endpoints
        # 2. Modify mock response (add a new field to invoices, add new resource)
        # 3. Run discovery again
        # 4. Verify: invoices = MODIFIED, suppliers = UNCHANGED, newResource = ADDED
        pass
    
    def test_cancel_running_discovery(self):
        """Test cancelling a discovery run."""
        pass
    
    def test_preview_discovery(self):
        """Test the preview/dry-run endpoint."""
        pass


class TestDiscoveryErrorHandling:
    """Test error scenarios in the discovery workflow."""
    
    def test_discovery_with_invalid_credentials(self):
        """Oracle returns 401 → run status = FAILED."""
        pass
    
    def test_discovery_with_pod_timeout(self):
        """Oracle pod times out → partial results saved, status = FAILED."""
        pass
    
    def test_commit_without_approved_results(self):
        """Commit with no APPROVED results → error."""
        pass
    
    def test_duplicate_discovery_prevention(self):
        """Starting discovery while another is RUNNING → rejected."""
        pass
```

### Run E2E Tests

```bash
# Claude Code:
cd C:\MyWorkspace\DataForgeAI\dataforgeAI-repos\df-DASM

# Run E2E tests
pytest tests/e2e/test_discovery_workflow.py -v --tb=long

# Run ALL discovery tests together
pytest tests/ -k "discovery" -v --tb=short

# Run with coverage
pytest tests/ -k "discovery" --cov=services --cov=api --cov=src/models --cov-report=term-missing
```

### Checkpoint ✅
- [ ] Full happy path E2E passes: start → discover → classify → diff → review → commit
- [ ] Committed data verified in entity_types, endpoints, schemas tables
- [ ] Endpoint codes follow `{ENTITY}_{PROTOCOL}_{METHOD}` convention
- [ ] Differential sync on re-discovery works correctly
- [ ] Error handling tests cover auth failure, timeout, partial failure
- [ ] Cancel discovery works
- [ ] Preview/dry-run works

---

## Phase 15: Frontend Components

### Learning Goal
React TypeScript with TanStack Query for API integration.

### File Structure

```
frontend/src/
├── pages/
│   └── OracleDiscoveryPage.tsx          ← Main page
├── components/discovery/
│   ├── DiscoveryLauncher.tsx            ← Start dialog
│   ├── DiscoveryProgressPanel.tsx       ← Real-time progress
│   ├── DiscoveryResultsTable.tsx        ← Results with filters
│   ├── DiffDetailDrawer.tsx             ← Schema diff viewer
│   ├── BulkReviewToolbar.tsx            ← Bulk actions
│   ├── CommitConfirmDialog.tsx          ← Confirmation
│   └── DiscoveryHistoryPanel.tsx        ← Past runs
├── hooks/
│   └── useDiscoveryRun.ts              ← TanStack Query hooks
├── services/
│   └── discoveryApi.ts                 ← API client
└── types/
    └── discovery.ts                    ← TypeScript interfaces
```

This phase follows the same patterns established in the `DataForgeAI_E2E_Frontend_Build_Plan_v2.docx`. Refer to Phase 3 (OraclePage) in that plan for component patterns.

```bash
# Claude Code: Study existing frontend patterns first
cat frontend/src/pages/FilesPage.tsx        # or whatever page is most recent
cat frontend/src/services/api.ts            # API client pattern
cat frontend/src/hooks/useProjects.ts       # TanStack Query pattern
```

---

## Appendix A: Fixture Data for Tests

### Mock Oracle REST /describe?metadataMode=list Response

```json
{
  "Resources": {
    "invoices": {"path": "/fscmRestApi/resources/11.13.18.05/invoices"},
    "suppliers": {"path": "/fscmRestApi/resources/11.13.18.05/suppliers"},
    "purchaseOrders": {"path": "/fscmRestApi/resources/11.13.18.05/purchaseOrders"},
    "projects": {"path": "/fscmRestApi/resources/11.13.18.05/projects"},
    "commonLookups": {"path": "/fscmRestApi/resources/11.13.18.05/commonLookups"},
    "partnerTypesLOV": {"path": "/fscmRestApi/resources/11.13.18.05/partnerTypesLOV"}
  }
}
```

### Mock ServiceCatalogService Response

```xml
<soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/">
  <soapenv:Body>
    <getAllServiceEndpointsResponse>
      <result>
        <ServiceEndpoint>
          <ServiceName>InvoiceService</ServiceName>
          <ServiceNamespace>http://xmlns.oracle.com/apps/financials/payables/invoices</ServiceNamespace>
          <ServiceEndpointURL>https://pod.example.com/fscmService/InvoiceService</ServiceEndpointURL>
          <WSDLUrl>https://pod.example.com/fscmService/InvoiceService?WSDL</WSDLUrl>
        </ServiceEndpoint>
        <ServiceEndpoint>
          <ServiceName>SupplierService</ServiceName>
          <ServiceNamespace>http://xmlns.oracle.com/apps/prc/suppliers</ServiceNamespace>
          <ServiceEndpointURL>https://pod.example.com/fscmService/SupplierService</ServiceEndpointURL>
          <WSDLUrl>https://pod.example.com/fscmService/SupplierService?WSDL</WSDLUrl>
        </ServiceEndpoint>
      </result>
    </getAllServiceEndpointsResponse>
  </soapenv:Body>
</soapenv:Envelope>
```

Save these as fixture files:
```
tests/fixtures/oracle_rest_list_response.json
tests/fixtures/oracle_rest_minimal_response.json
tests/fixtures/oracle_invoices_describe.json
tests/fixtures/oracle_soap_catalog_response.xml
tests/fixtures/oracle_invoice_wsdl.xml
```

---

## Appendix B: Docker & Deployment Notes

### Requirements

Add these to `requirements.txt` if not already present:

```
httpx>=0.27.0          # Async HTTP client for Oracle REST calls
zeep>=4.2.1            # SOAP client for ServiceCatalogService
lxml>=5.0.0            # XML parsing (WSDL, SOAP responses)
```

### Docker Volumes

The worker container already mounts `services/` as a read-only volume, so the new discovery services will be automatically available. Verify in `docker-compose.yml`:

```yaml
worker:
  volumes:
    - ./services:/app/services:ro    # ← discovery services accessible here
    - ./src:/app/src:ro              # ← discovery models and worker here
    - ./schemas:/app/schemas:ro      # ← discovery schemas here
```

### Environment Variables (optional additions to .env)

```bash
# Discovery-specific settings (all have sensible defaults in code)
DISCOVERY_MAX_CONCURRENT=5
DISCOVERY_DELAY_MS=200
DISCOVERY_TIMEOUT_SECONDS=60
DISCOVERY_MAX_RETRIES=3
DISCOVERY_ABORT_ERROR_PCT=20
```

### Rebuild After Implementation

```bash
# Claude Code: Full rebuild and verification
docker-compose down
docker-compose build api worker
docker-compose up -d

# Verify worker has the discovery task
docker exec -it dasm-worker celery -A src.workers.celery_app inspect registered | grep discovery

# Verify API has discovery endpoints
curl -s http://localhost:8000/openapi.json | python -m json.tool | grep oracle-discovery

# Run full test suite
docker exec -it dasm-api pytest tests/ -k "discovery" -v
```

---

## Summary: Implementation Order

| Phase | Files Created | Tests | Est. Time |
|-------|-------------|-------|-----------|
| 1. Migration | 1 migration file | Manual SQL verify | 30 min |
| 2. Models | `src/models/discovery_models.py` | Import check | 30 min |
| 3. Schemas | `schemas/oracle_discovery_schemas.py` | Import check | 45 min |
| 4. Classifier | `services/oracle_classifier.py` + rules JSON | `test_oracle_classifier.py` | 2 hrs |
| 5. REST Discoverer | `services/oracle_rest_discoverer.py` | `test_oracle_rest_discoverer.py` | 3 hrs |
| 6. SOAP Discoverer | `services/oracle_soap_discoverer.py` | Manual | 2 hrs |
| 7. Diff Engine | `services/oracle_diff_engine.py` | `test_oracle_diff_engine.py` | 2 hrs |
| 8. Orchestrator | `services/oracle_discovery_service.py` | Via integration tests | 3 hrs |
| 9. Worker | `src/workers/oracle_discovery_worker.py` | Via E2E tests | 1 hr |
| 10. API Endpoints | `api/v1/endpoints/oracle_discovery.py` | Via integration tests | 2 hrs |
| 11. Router Wiring | Modify `router.py` + `celery_app.py` | Startup check | 15 min |
| 12. Unit Tests | 3 test files | All pass | 2 hrs |
| 13. Integration Tests | 1 test file | All pass | 2 hrs |
| 14. E2E Tests | 1 test file | All pass | 3 hrs |
| 15. Frontend | ~10 component files | Manual | 4 hrs |
| **TOTAL** | **~20 new files, 2 modified** | **~60+ test cases** | **~28 hrs** |
