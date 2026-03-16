# DataForge AI — Marketing Document

**Version 1.0 | March 2026**

---

## From Chaos to Clarity: AI-Powered ERP Data Migration

---

## Executive Summary

**DataForge AI** is an intelligent data conversion and governance workbench purpose-built for enterprise ERP migrations. It manages the complete data conversion lifecycle — from raw source data acquisition through profiled, cleansed, mapped, loaded, reconciled, and signed-off datasets ready for production Oracle Fusion Cloud.

DataForge AI combines deterministic business rules, AI-powered automation, and enterprise governance to eliminate 80% of manual data conversion effort. Organizations migrating to Oracle Fusion Cloud can reduce project timelines from 12+ months to 3–6 months while maintaining zero-data-loss guarantees and full audit compliance.

---

## The Problem

Enterprise ERP migrations are notoriously expensive, high-risk, and time-consuming:

- **$2–10M+ data conversion costs** per Oracle Fusion implementation (consulting labor)
- **60–70% of project delays** stem from data quality and conversion issues
- **40+ manual steps** from source data extraction to production load
- **Zero reusability** — each migration starts from scratch with spreadsheets and scripts
- **Compliance risk** — no audit trail for who changed what data, when, and why
- **Tool fragmentation** — teams juggle 5–8 disconnected tools (ETL, profiling, mapping, loading, testing)

Most organizations rely on Big 4 consulting firms charging $200–500/hour to execute data conversion manually using Excel, custom scripts, and tribal knowledge. When the engagement ends, the knowledge walks out the door.

---

## The Solution

DataForge AI replaces the entire fragmented toolchain with a single, integrated platform:

```
┌─────────────────────────────────────────────────────────────────────────┐
│                        DataForge AI Platform                            │
│                                                                         │
│  Acquire → Profile → Cleanse → Enrich → Map → Load → Reconcile → Sign  │
│                                                                         │
│  ┌─────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌───────────┐ │
│  │  DASM   │  │ DFMiner  │  │ AI Engine│  │Governance│  │Monitoring │ │
│  │ Core    │  │ Oracle   │  │ Vanna AI │  │ Approval │  │ Prometheus│ │
│  │ Module  │  │ Viewer   │  │ RAG + LLM│  │ Workflow │  │ + Grafana │ │
│  └─────────┘  └──────────┘  └──────────┘  └──────────┘  └───────────┘ │
└─────────────────────────────────────────────────────────────────────────┘
```

### 10-Stage Integrated Pipeline

| Stage | Capability | Automation Level |
|:-----:|------------|:----------------:|
| 1 | **Acquire** — Multi-format file ingestion (CSV, Excel, JSON) with auto-schema detection | Fully automated |
| 2 | **Profile** — Column-level statistics, anomaly detection, type inference | Fully automated |
| 3 | **Qualify** — 7-dimension scoring model with 309 pre-built business rules across 15 ERP modules | Automated with review |
| 4 | **Cleanse** — 8 transformation types (split, merge, regex, case, trim, null-fill, dedup, shift) | AI-assisted |
| 5 | **Map** — Visual source-to-load field mapping with AI suggestions + thesaurus matching | AI-assisted |
| 6 | **Load** — Oracle Fusion REST API integration with FBDI format, batching, retry logic | Automated with monitoring |
| 7 | **Verify** — GET enrichment to confirm Oracle stored data correctly | Fully automated |
| 8 | **Reconcile** — Source vs. loaded vs. verified count matching | Automated with review |
| 9 | **Govern** — Versioning, multi-level approvals, deployment tracking | Workflow-driven |
| 10 | **Sign-off** — Data steward sign-off before production cutover | Controlled |

---

## Core Modules

### DASM — Data Acquisition & Structuring Module

The foundation of every migration. DASM handles everything from file ingestion through data quality assessment to cleansed, governed datasets.

**File Ingestion & Schema Detection**
- Multi-source import: CSV, Excel (.xlsx), JSON
- Automatic schema detection with column inference and type detection
- Encoding detection (UTF-8, Latin-1, CP1252) with fallback handling
- Graceful handling of malformed rows, delimiter breaks, encoding errors

**Data Profiling (Exploratory Data Analysis)**
- Column-level statistics: null %, distinct count, min/max, data types
- Anomaly detection: missing values, duplicates, outliers, structural issues
- Row-level anomaly tracking with remediation suggestions
- Cell-level overrides with full audit trail

**Data Qualification — 7-Dimension Scoring**

Every uploaded file is assessed across 7 quality dimensions producing a readiness score (0–100):

| Dimension | Measures | Weight |
|-----------|----------|--------|
| D1 — Structural Integrity | Malformed rows, encoding issues, special characters | 15% |
| D2 — Completeness | Null rates, missing mandatory values | 20% |
| D3 — Uniqueness | Duplicate records, hierarchical dedup | 15% |
| D4 — Timeliness | Data currency and freshness | 10% |
| D5 — Type Alignment | Inferred types vs. Oracle target schema | 15% |
| D6 — Consistency | Cross-field logical relationships | 10% |
| D7 — Conformance | Entity-specific business rules | 15% |

**Decision matrix output:**
- **READY_FOR_LOAD** — Data meets all quality thresholds
- **READY_WITH_FIXES** — Minor issues that can be auto-remediated
- **BLOCKED** — Critical issues requiring manual intervention

**309 Pre-Built Business Rules Across 15 ERP Modules**

| Module | Rule Count | Example Rules |
|--------|:----------:|---------------|
| Address (ADDR) | 19 | US/UK/CA/IN/AU postal validation, address format |
| Supplier Master (SUPP) | 19 | Bank details, communication, tax registration |
| Customer Master (CUST) | 16 | Tax IDs, communication preferences, account validation |
| Item Master (ITEM) | 16 | Category validation, UOM constraints, catalog |
| Employees (EMP) | 16 | Assignment, org structure, contact, dates |
| GL / Chart of Accounts | 73 | Ledger hierarchy, account mapping, segments |
| AP Invoices | 18 | Date validation, line item matching, distributions |
| AR Invoices | 14 | Revenue recognition, receipt methods |
| Purchase Orders | 18 | Address, distribution, status, approval |
| Sales Orders | 16 | Pricing, address, fulfillment, status |
| Assets | 18 | Depreciation, location, link validation |
| Inventory | 21 | Cost, location, lot tracking, UOM |
| Cash / Bank | 15 | Reconciliation, opening balances, bank format |
| Projects | 14 | Financial, structure, cross-OU, task hierarchy |
| Opportunities | 16 | Stage, financial, linking, pipeline |

**Data Cleansing & Transformation**
- 8 operation types: split, merge, swap, shift, regex, case, trim, null substitution
- Row-level precision — fix individual issues without full dataset materialization
- Reusable templates — save approved transformations, apply across projects
- Async materialization — Celery-based processing for 10K+ row datasets
- Smart deduplication — AI-weighted hierarchical matching with configurable thresholds

**Rule Execution Engine**
- Group-level checkpointing — completed rule groups committed immediately
- Retry logic — resume from first incomplete group on failure
- Concurrency control — configurable max parallel executions
- HTML reports — downloadable qualification reports per file

---

### DFMiner — Oracle Data Viewer & AI SQL Assistant

A web-based tool for directly querying Oracle Fusion Cloud data, integrated within the migration pipeline.

**Secure SQL Access to Oracle Fusion Cloud**
- Dual execution: BIP SOAP (arbitrary SQL via DBMS_XMLGEN) + REST API fallback
- Connection types: Basic Auth, OAuth2 Client Credentials, MFA (TOTP)
- Per-connection proxy support with global fallback
- DML guard — write operations blocked at backend level

**Schema Browser**
- 300+ curated Oracle Fusion tables (not 35,000 raw objects)
- Data source filtering: FSCM, HCM, CRM module selection
- Multi-layer caching: In-memory, Redis, PostgreSQL catalog
- Daily auto-refresh via Celery Beat scheduled synchronization
- Column introspection with sample data

**AI-Powered SQL Generation (Vanna AI RAG)**
- Natural language to Oracle SQL — "Show all suppliers starting with MECHNICL TEST"
- Retrieval-Augmented Generation: 121 DDL schemas + 17 module docs + approved query pairs
- Schema-aware embeddings: 1536-dimensional vectors with IVFFlat indexing
- Auto-training: Triggers after successful connection test, daily refresh via Celery Beat
- Self-improving: User feedback (1–5 star ratings) creates new training pairs
- Fallback: Graceful degradation to direct LLM if RAG fails

**Query Execution**
- Row limits: 10 / 100 / 1,000 / 10,000 / all (max 100,000)
- Background async execution with cancellation support
- Bind variables with type hints (string, number, date)
- Rate limiting: configurable per-user quotas (default 120/hour)
- Full query history with performance metrics

**Monaco-Based SQL Editor**
- Syntax highlighting for Oracle SQL dialect
- Schema-aware IntelliSense autocomplete
- Multi-tab editing, SQL formatter, minimap, find & replace
- Snippet manager with folders, SQL file import/export
- Select-and-execute: highlight SQL + Ctrl+Enter

**Results Grid (AG Grid-Powered)**
- Virtualized scrolling for 100,000+ rows
- Column operations: sort, filter, hide/show, search
- Row transpose (double-click for record detail drawer)
- Fullscreen mode, CSV quick export
- Column visibility manager with search

**Data Export & Governance**
- Export formats: Excel, CSV, JSON, HTML, HDL (.dat), PGP-encrypted
- Reference table creation: Save results to Client Data DB (`ref_dfm_` prefix)
- Table access control: Allow/block lists with SQL LIKE patterns
- Column-level data masking: Redact, Hash, Partial, Null per column
- 30+ audit action types with IP tracking

**Admin Dashboard**
- Connection health monitoring: uptime, response times, error rates
- Query analytics: trends, success rates, top users
- Rate limit status and user management

**Git Integration**
- Version control for queries: GitHub, GitLab, Bitbucket
- PAT authentication with commit/pull/browse from sidebar

---

### Source-to-Load Mapping Engine

**Automatic Oracle Schema Extraction**
- REST API 3-pass discovery: version probe, root fields, child endpoints
- Endpoint dependency mapping and field catalog extraction
- POST schema extraction with required/optional field identification
- Load table DDL generation with standard tracking columns

**AI-Assisted Auto-Mapping**

Two-tier approach combining deterministic accuracy with AI intelligence:

| Tier | Method | Confidence | Example |
|------|--------|:----------:|---------|
| 1 | **Thesaurus matching** — abbreviation expansion, synonym resolution, Levenshtein distance | 0.80–1.00 | VENDOR_NAME → SUPPLIER_NAME (synonym) |
| 2 | **AI Gateway** — Claude with schema context for unmatched fields | 0.00–1.00 | LEGACY_CODE → ATTRIBUTE1 (context-aware) |

**Built-in Thesaurus**
- Abbreviation expansion: ADDR→ADDRESS, OU→OPERATING_UNIT, BU→BUSINESS_UNIT
- Oracle Fusion conventions: FLEX_VALUE, ATTRIBUTE1–30, SEGMENT1–30, _ID/_CODE/_NAME suffixes
- Configurable Levenshtein threshold (default 0.85)

**Mapping Quality Scoring**
- 6 dimensions: completeness, accuracy, coverage, consistency, business logic, reference resolution
- Governance gates: approval required before deployment

---

### Load Execution & Orchestration

**Oracle Fusion REST API Integration**
- POST endpoint submission with configurable batch sizes
- 3-step retry with exponential backoff
- Header + child record payload structure (addresses, sites, contacts)
- Full Oracle response capture and storage

**Response Capture & Verification**
- Immediate capture of Oracle-generated IDs
- GET enrichment: fetch full record details (expand=sites,addresses)
- Reference data extraction from GET responses
- Source vs. loaded vs. verified count reconciliation

**Execution Dashboard**
- Payload preview (JSON) before load
- Real-time record-by-record status tracking
- Error drill-down with retry for individual records
- Reconciliation summary reports

---

### Governance & Sign-Off

**Mapping Governance**
- Version history with schema tracking
- Multi-level approval workflows (Data Steward → Manager → Domain Expert)
- Environment deployments: DEV → TEST → STAGING → PRODUCTION
- Rollback to previous mapping versions
- Labels, tagging, and classification

**Audit Trail**
- 100+ action types: file upload, rule execution, mapping approval, load start, export
- Immutable records with IP address, timestamp, user, before/after state
- Compliance-ready: SOC2, ISO 27001 aligned

---

## AI & ML Capabilities

### AI Gateway Architecture
DataForge AI routes all AI operations through a centralized AI Gateway with cost tracking, rate limiting, and provider failover:

```
┌──────────────────────────────────────────┐
│           DataForge AI Gateway           │
│  ┌────────┐  ┌────────┐  ┌────────┐     │
│  │Claude  │  │GPT-4o  │  │Gemini  │     │
│  │Sonnet 4│  │(fallbk)│  │(optl.) │     │
│  └────────┘  └────────┘  └────────┘     │
│  Virtual Keys · Token Budget · Routing   │
└──────────────────────────────────────────┘
```

### AI Use Cases

| Use Case | Technology | Benefit |
|----------|-----------|---------|
| SQL Generation | Vanna AI RAG + LLM | Natural language → Oracle SQL with schema awareness |
| Field Mapping | Thesaurus + Claude | Ranked mapping candidates with confidence scores |
| SQL Error Fix | LLM analysis | Automatic diagnosis and correction |
| SQL Explanation | LLM + parser | Business-meaning + structural analysis |
| Query Suggestions | RAG + rules | Context-aware follow-up queries |
| Deduplication | Weighted matching | AI-scored record similarity |

### Self-Improving Training Pipeline

```
Schema Metadata → DDL Embeddings (121 tables) ─┐
                                                 ├→ Vector Store (PGVector)
Module Documentation → Doc Embeddings (17 docs) ─┤     ↓
                                                 │  RAG Retrieval
Approved Query Pairs → Q-SQL Embeddings ──────────┘     ↓
                                                   LLM Generation
User Feedback (ratings) → New Training Pairs ────→ Weekly Re-embedding
```

- **Auto-training**: Triggers after successful Oracle connection test
- **Daily refresh**: Celery Beat at 04:00 UTC
- **Weekly re-embedding**: Full corpus refresh on Sundays
- **Feedback loop**: High-rated queries become training pairs

---

## Architecture

### Technology Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| Backend | FastAPI + Python 3.12 + SQLAlchemy 2.0 | High-performance async API |
| Databases | PostgreSQL 17 (dual-database) | Platform DB + isolated Client Data DB |
| Task Queue | Celery 5.3 + Redis 7.2 | Async processing for heavy operations |
| Storage | MinIO (S3-compatible) | File objects and exports |
| Frontend | React 18 + TypeScript + Vite | Modern responsive UI |
| AI/ML | Claude API + PGVector + Vanna AI | RAG-based SQL generation |
| Auth | JWT (HS256) + Auth0 integration | Enterprise SSO |
| Monitoring | Prometheus + Grafana + ELK Stack | Full observability |
| Container | Docker Compose (Kubernetes-ready) | Portable deployment |

### Dual-Database Architecture

```
┌─────────────────────┐     ┌─────────────────────────┐
│   Platform DB        │     │   Client Data DB         │
│   (configs, users)   │     │   (customer datasets)    │
│                      │     │                           │
│  users               │     │  source_tables            │
│  projects            │     │  load_tables              │
│  waves               │     │  reference_tables         │
│  rules               │     │  field_mapping_details    │
│  ai_embeddings       │     │  source_to_load_mappings  │
│  audit_logs          │     │  version_rows             │
│  governance          │     │  cell_overrides           │
└─────────────────────┘     └─────────────────────────┘
```

**Why dual-database?**
- Client data is physically isolated from platform configuration
- Row-level security per project
- Separate backup and retention policies
- Zero risk of cross-tenant data exposure

### Deployment Options

| Environment | Method | Requirements |
|-------------|--------|-------------|
| Development | Docker Compose | 8GB RAM, Docker Desktop |
| Staging | Docker Compose + Monitoring | 16GB RAM, persistent volumes |
| Production | Kubernetes + managed DB | Auto-scaling workers, CDN, HA |

### Security Posture

- **Self-hosted only** — no data leaves client infrastructure
- **Zero multi-tenancy risk** — single-tenant by design
- **Air-gapped ready** — deployable in restricted environments
- **Encrypted credentials** — Fernet + PBKDF2 for connection passwords
- **PGP key management** — per-user encryption for data exports
- **DML guard** — write operations blocked at backend
- **Session management** — configurable TTL + idle timeout
- **Auth0 SSO** — enterprise identity provider integration

---

## Monitoring & Observability

Built-in enterprise monitoring — not bolted on after deployment:

**Prometheus + Grafana Dashboards**
- API performance: request rate, latency, error rates
- Worker performance: queue depth, task duration, throughput
- System resources: CPU, memory, disk, connections
- Business metrics: rule executions, loads completed, data quality trends

**ELK Stack (Elasticsearch, Logstash, Kibana)**
- Structured JSON logs with real-time streaming
- Advanced search across all services
- Log correlation for debugging

**Celery Flower**
- Worker task monitoring and queue health
- Real-time visibility into async job processing

---

## Collaboration Features

- **RBAC**: Admin, Power User, Data Steward, Analyst, Viewer
- **@Mentions**: Tag team members with deep links to artifacts
- **Comments**: Discussion on mappings, rules, and issues
- **Approval workflows**: Route for review without code changes
- **Shared queries**: Team access to saved DFMiner queries
- **MS Teams integration**: Alerts and notifications to team channels
- **Email notifications**: Async task completion alerts

---

## Customer Benefits

| Metric | Before DataForge AI | With DataForge AI |
|--------|:-------------------:|:-----------------:|
| Migration timeline | 12–18 months | 3–6 months |
| Data conversion cost | $2–10M (consulting) | 70–80% reduction |
| Manual data mapping | 100% manual | 60–80% automated |
| Audit trail coverage | Partial / none | 100% immutable |
| Data quality visibility | Post-load discovery | Pre-load prevention |
| Tool count | 5–8 disconnected | 1 integrated platform |
| Knowledge retention | Walks out with consultants | Encoded in platform |
| Reusability | Zero (start fresh each time) | Templates + rules carry forward |

---

## Target Market

### Primary Audience
- **ERP Implementation Partners** — boutique Oracle Fusion consulting firms seeking reusable migration accelerators
- **Global Systems Integrators** — Big 4 and tier-2 consulting firms seeking to productize data conversion work
- **In-house Migration Teams** — Fortune 500 companies with dedicated migration teams

### Use Cases
1. **Big Bang Migration** — Move entire GL, AP, AR, PO, Inventory in one cutover
2. **Phased Migration** — Roll out module-by-module (GL → AP → AR → PO)
3. **Master Data Consolidation** — Merge multiple legacy supplier/customer systems
4. **Data Refresh** — Update production Oracle with latest master data
5. **Cloud Upgrade** — Migrate from on-premise Oracle to Fusion Cloud
6. **Cross-ERP Migration** — SAP/Dynamics to Oracle Fusion

### Oracle Fusion Modules Supported
- Financial: GL, AP, AR, Cash Management
- Procurement: PO, Supplier Master
- HR: Employees, Assets, Projects
- Supply Chain: Inventory, Item Master
- Sales: Sales Orders, Customer Master
- CRM: Opportunities

---

## Product Roadmap

### Delivered (Current)
- Complete DASM core (10-stage pipeline)
- DFMiner with AI SQL generation (Vanna AI RAG)
- 309 business rules across 15 ERP modules
- AI-assisted field mapping (thesaurus + LLM)
- Mapping governance (versioning, approvals, deployments)
- Load execution with Oracle REST API
- Response capture and verification
- Full audit trail and monitoring stack

### In Progress
- Multi-source connectors (PostgreSQL, MSSQL, Dynamics 365, SAP)
- Transformation execution engine (actual data modification)
- Advanced reconciliation (row-level matching)
- Enhanced deduplication with ML-scored grouping

### Roadmap
- Kubernetes auto-scaling and HA deployment
- Master Data Management (MDM) features
- Snowflake / Databricks connectors
- ML-driven anomaly detection
- Generative UI dashboards

---

## Why DataForge AI

### 1. Complete Lifecycle — Not Another Point Solution
10 integrated stages from acquisition to sign-off. No context-switching between tools.

### 2. Oracle Fusion-First Design
309 pre-built rules for 15 ERP modules. Native FBDI format. Direct BIP querying. Live schema validation.

### 3. AI That Improves Over Time
Vanna AI RAG trained on your Oracle Fusion schema. Dual-tier mapping (deterministic + AI). Self-improving from user feedback.

### 4. Zero Data Leakage
Self-hosted only. Dual-database isolation. Air-gapped ready. PGP encryption for exports.

### 5. Governance by Design
Immutable audit trail. Multi-level approvals. Version tracking. Deployment gates. Compliance-ready.

### 6. Enterprise-Grade from Day One
Prometheus + Grafana monitoring. ELK Stack logging. Celery workers for horizontal scaling. Auth0 SSO.

---

## Tagline

> **"From Chaos to Clarity — AI-Powered ERP Data Migration"**

---

## Elevator Pitch

*DataForge AI eliminates 80% of manual data conversion work for Oracle Fusion migrations. Using AI-assisted field mapping, 309 pre-built business rules, and complete governance workflows, teams can migrate millions of records in weeks instead of months — with zero data loss and full audit compliance.*

---

*DataForge AI — Intelligent Data Conversion & Governance for Enterprise ERP Migrations*

*Copyright 2026 DataForge AI. All rights reserved.*
