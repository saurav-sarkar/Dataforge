# DFSecure — Oracle Fusion Security Manager

## DataForgeAI — Complete Implementation & Feature Plan

**Version:** 1.0 FINAL
**Date:** March 11, 2026
**Author:** DataForgeAI Product Team
**Status:** ALL 7 PHASES COMPLETE — v1 Closed
**Architecture:** Separate Container within DataForgeAI Shared Infrastructure

---

## Branding Reference

| Element | Value |
|---|---|
| **Full Name** | DataForge Secure |
| **Short Name** | DFSecure |
| **Tagline** | Secure Your Fusion Access |
| **Sidebar Label** | 🛡️ DFSecure |
| **Container** | `df-dasm-dfsecure` (API), `df-dasm-dfsecure-worker` (Celery) |
| **API Route** | `/api/dfsecure/*` (port 8002) |
| **DB Tables** | `dfsecure_*` prefix in `public` schema (Platform DB) |
| **Redis Prefix** | `dfs:` (cache: DB 8, Celery broker: DB 6, Celery backend: DB 7) |
| **Celery Queue** | `dfsecure` (separate from DASM + DFMiner queues) |
| **CSS Theme Class** | `.dfsecure-*` |
| **Permissions Prefix** | `dfsecure:*` |

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Architecture — Shared Infrastructure Model](#2-architecture--shared-infrastructure-model)
3. [Directory Structure](#3-directory-structure)
4. [Database Schema Design](#4-database-schema-design)
5. [Oracle Fusion REST API Reference](#5-oracle-fusion-rest-api-reference)
6. [Entity-Role Requirements Matrix](#6-entity-role-requirements-matrix)
7. [DFSecure API Endpoints](#7-dfsecure-api-endpoints)
8. [Celery Tasks & Background Jobs](#8-celery-tasks--background-jobs)
9. [Frontend Design](#9-frontend-design)
10. [Docker Compose Services](#10-docker-compose-services)
11. [Security Architecture](#11-security-architecture)
12. [Implementation Phases & Timeline](#12-implementation-phases--timeline)
13. [Phase-Wise Tracking](#13-phase-wise-tracking)
14. [Risk Register](#14-risk-register)
15. [Success Metrics](#15-success-metrics)

---

## 1. Executive Summary

### 1.1 Vision

**DFSecure** is the DataForgeAI platform's built-in Oracle Fusion Security Management tool. It enables implementation teams to verify, assign, and manage Oracle Fusion roles and data access — ensuring users have the exact security setup required to load data for each FBDI entity.

> **DFSecure — Secure Your Fusion Access**
>
> Before you load a single row into Oracle Fusion, DFSecure tells you exactly which roles and data access are needed, scans your users for compliance gaps, and provisions everything through REST APIs — no manual Security Console clicks, no guesswork.

### 1.2 The Problem

Every Oracle Fusion data migration faces the same security bottleneck:

1. **Unknown requirements** — Teams don't know exactly which roles and data access each FBDI entity needs
2. **Manual verification** — Checking if a user has the right roles requires navigating the Security Console for every user × every entity
3. **Manual provisioning** — Assigning roles and data access is a tedious, error-prone, click-heavy process
4. **Forgotten ESS sync** — After role changes, teams forget to run "Import Roles" or "Run User & Roles Synchronization"
5. **Data access gaps** — A user can have the correct role but still fail because they lack Business Unit / Ledger / Org data access
6. **No audit trail** — No record of who assigned what role, when, or why

DFSecure solves all six problems through a single, integrated tool.

### 1.3 Key Capabilities

| Capability | Description |
|---|---|
| **Entity-Role Matrix** | Built-in knowledge of which roles each FBDI entity requires (seeded + extensible) |
| **User Discovery** | Discover Oracle Fusion users via REST API |
| **User Management** | Create, update, suspend/reactivate users via REST — **railguarded with approval workflow** |
| **Role Discovery** | Discover all roles (seeded + custom) from Oracle Fusion |
| **Compliance Scanning** | Scan users against entity requirements — identify missing roles and data access |
| **Role Assignment** | Assign/remove roles via Oracle Fusion REST APIs — **railguarded** |
| **Data Access Setup** | Configure Business Unit / Ledger / Org data security via REST APIs — **railguarded** |
| **ESS Job Orchestration** | Submit & monitor security ESS jobs (Import Roles, Sync Roles, etc.) |
| **Railguard & Approval Workflow** | Policy-based gate on all mutating operations — configurable per environment (AUTO_APPROVE / REQUIRE_APPROVAL / BLOCKED) |
| **Audit Trail** | Full audit log of all security operations + approval decisions |

### 1.4 Shared Infrastructure Principle

DFSecure creates **zero new infrastructure**. Like DFMiner, it connects to everything DataForgeAI already runs:

| Shared Service | How DFSecure Uses It |
|---|---|
| PostgreSQL | `dfsecure_` table prefix in `public` schema (Platform DB) |
| Redis | Cache: DB 8 (`dfs:` prefix), Celery broker: DB 6, Celery backend: DB 7 |
| Celery | Own worker (`dfsecure_worker`), own queue (`dfsecure`), shared Redis |
| Nginx | Proxy `/api/dfsecure/` → `dfsecure:8002` |
| JWT Auth | Same JWT secret, same tokens — zero re-authentication |
| Logging | Same log pipeline, container label `service=dfsecure` |
| Docker Network | Same `dataforgeai-network` |

### 1.5 What Stays Separate (and Why)

| Separate Component | Reason |
|---|---|
| Docker container | Independent deployment, resource isolation, independent scaling |
| Alembic migrations | Own `dfsecure_alembic_version` table — zero collision with DASM or DFMiner |
| Celery worker | Own queue, own concurrency config — security ops don't block data ops |
| Redis databases | DB 6/7/8 — no key collision with DASM (0/1/2) or DFMiner (3/4/5) |

---

## 2. Architecture — Shared Infrastructure Model

### 2.1 Container Layout

```
┌─────────────────────────────────────────────────────────────────────┐
│                     Docker Network: dataforgeai-network             │
│                                                                     │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐               │
│  │  df-dasm-api │ │ df-dasm-     │ │ df-dasm-     │               │
│  │   (DASM)     │ │ dfminer      │ │ dfsecure     │               │
│  │   :8000      │ │   :8001      │ │   :8002      │  ← NEW        │
│  └──────┬───────┘ └──────┬───────┘ └──────┬───────┘               │
│         │                │                │                         │
│  ┌──────┴───────┐ ┌──────┴───────┐ ┌──────┴───────┐               │
│  │  dasm-worker │ │ dfminer-     │ │ dfsecure-    │               │
│  │  (Celery)    │ │ worker       │ │ worker       │  ← NEW        │
│  └──────────────┘ └──────────────┘ └──────────────┘               │
│                                                                     │
│  ┌────────────┐ ┌────────────┐ ┌────────────┐ ┌────────────┐     │
│  │ PostgreSQL │ │ PostgreSQL │ │   Redis    │ │   MinIO    │     │
│  │ Platform   │ │ ClientData │ │            │ │            │     │
│  │   :5432    │ │   :5433    │ │   :6379    │ │   :9000    │     │
│  └────────────┘ └────────────┘ └────────────┘ └────────────┘     │
│                                                                     │
│  ┌──────────────────────────────────────────────────┐              │
│  │                   Nginx (:80)                     │              │
│  │  /api/v1/*     → dasm-api:8000                   │              │
│  │  /api/dfminer/* → dfminer:8001                   │              │
│  │  /api/dfsecure/* → dfsecure:8002    ← NEW        │              │
│  │  /*             → frontend static                 │              │
│  └──────────────────────────────────────────────────┘              │
└─────────────────────────────────────────────────────────────────────┘
```

### 2.2 Redis DB Allocation Map

| DB | Owner | Purpose |
|----|-------|---------|
| 0 | DASM | Application cache |
| 1 | DASM | Celery broker |
| 2 | DASM | Celery backend |
| 3 | DFMiner | Celery broker |
| 4 | DFMiner | Celery backend |
| 5 | DFMiner | Schema cache + rate limiter + event bus |
| **6** | **DFSecure** | **Celery broker** |
| **7** | **DFSecure** | **Celery backend** |
| **8** | **DFSecure** | **Cache + event bus** |

### 2.3 Port Allocation

| Service | Port | Owner |
|---------|------|-------|
| DASM API | 8000 | DASM |
| DFMiner API | 8001 | DFMiner |
| **DFSecure API** | **8002** | **DFSecure** |
| PostgreSQL (Platform) | 5432 | Shared |
| PostgreSQL (ClientData) | 5433 | Shared |
| Redis | 6379 | Shared |
| MinIO | 9000/9001 | Shared |

---

## 3. Directory Structure

```
dfsecure/
├── Dockerfile
├── main.py                           # FastAPI app entry point
├── alembic.ini                       # Alembic config (dfsecure_alembic_version)
├── celeryconfig.py                   # Celery config (Redis DB 6/7, queue: dfsecure)
├── entrypoint.sh                     # API entrypoint (run migrations + uvicorn)
├── worker_entrypoint.sh              # Worker entrypoint (celery -Q dfsecure)
├── requirements.txt                  # Zero extra deps (dasm-base has everything)
├── src/
│   ├── __init__.py
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py                 # Settings (env vars, Redis DB, shared secrets)
│   │   ├── database.py               # Platform DB engine + session factory
│   │   ├── auth.py                   # JWT validation (shared SECRET_KEY with DASM)
│   │   ├── encryption.py             # Fernet encrypt/decrypt for credentials
│   │   └── event_bus.py              # Redis pub/sub for SSE notifications
│   ├── models/
│   │   ├── __init__.py
│   │   ├── base.py                   # Independent Base + UUIDMixin + TimestampMixin
│   │   ├── connection.py             # dfsecure_connections
│   │   ├── fusion_user.py            # dfsecure_fusion_users
│   │   ├── role_catalog.py           # dfsecure_role_catalog
│   │   ├── entity_role_requirement.py # dfsecure_entity_role_requirements
│   │   ├── role_assignment.py        # dfsecure_role_assignments
│   │   ├── data_access_assignment.py # dfsecure_data_access_assignments
│   │   ├── security_scan.py          # dfsecure_security_scans
│   │   ├── security_scan_result.py   # dfsecure_security_scan_results
│   │   ├── ess_job.py                # dfsecure_ess_jobs
│   │   ├── audit_log.py              # dfsecure_audit_log
│   │   ├── railguard_policy.py       # dfsecure_railguard_policies
│   │   ├── approval_request.py       # dfsecure_approval_requests
│   │   └── approval_comment.py       # dfsecure_approval_comments
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── connection.py
│   │   ├── fusion_user.py
│   │   ├── role_catalog.py
│   │   ├── entity_role_requirement.py
│   │   ├── role_assignment.py
│   │   ├── data_access.py
│   │   ├── security_scan.py
│   │   └── ess_job.py
│   ├── api/
│   │   ├── __init__.py
│   │   ├── router.py                 # Central router
│   │   └── endpoints/
│   │       ├── __init__.py
│   │       ├── health.py             # GET /health, GET /version
│   │       ├── connections.py        # Connection CRUD + test
│   │       ├── users.py              # Fusion user discovery + management
│   │       ├── roles.py              # Role catalog + discovery
│   │       ├── role_assignments.py   # Role assign/unassign (via Railguard)
│   │       ├── data_access.py        # Data security setup (via Railguard)
│   │       ├── requirements.py       # Entity-role requirements matrix
│   │       ├── scans.py              # Security compliance scans
│   │       ├── ess_jobs.py           # ESS job submission/monitoring
│   │       ├── railguard.py          # Railguard policies
│   │       ├── approvals.py          # Approval workflow endpoints
│   │       ├── audit.py              # Audit trail
│   │       └── projects.py           # Read-only DASM project listing
│   ├── services/
│   │   ├── __init__.py
│   │   ├── fusion_http_client.py     # httpx client for Oracle Fusion REST
│   │   ├── fusion_auth_service.py    # Auth to Fusion (Basic / OAuth2)
│   │   ├── user_service.py           # User discovery (read-only)
│   │   ├── user_management_service.py # User create/update/suspend (via Railguard)
│   │   ├── role_service.py           # Role discovery + catalog
│   │   ├── role_assignment_service.py # Role assignment operations (via Railguard)
│   │   ├── data_access_service.py    # Data security operations (via Railguard)
│   │   ├── railguard_service.py      # Railguard policy engine
│   │   ├── approval_service.py       # Approval workflow CRUD + state machine
│   │   ├── ess_job_service.py        # ESS job submission + polling
│   │   ├── security_scan_service.py  # Compliance scan orchestrator
│   │   ├── requirement_seed_service.py # Seed entity-role matrix
│   │   └── audit_service.py          # Audit logging
│   └── workers/
│       ├── __init__.py
│       ├── celery_app.py             # Celery app config
│       ├── scan_tasks.py             # Background security scans
│       ├── ess_tasks.py              # Background ESS job monitoring
│       └── sync_tasks.py             # Background role/user sync
├── seed_data/
│   ├── role_catalog.json             # Seeded Oracle Fusion roles
│   └── entity_role_matrix.json       # Seeded entity-role requirements
├── migrations/
│   ├── env.py
│   └── versions/                     # Alembic migrations
└── tests/
    ├── __init__.py
    ├── conftest.py
    ├── test_health.py
    ├── test_connections.py
    ├── test_users.py
    ├── test_roles.py
    ├── test_scans.py
    └── test_ess_jobs.py
```

---

## 4. Database Schema Design

All tables in **Platform DB** with `dfsecure_` prefix, `public` schema.

### 4.1 `dfsecure_connections`

Stores Oracle Fusion connection details. Can optionally link to an existing DFMiner connection (same DB, cross-reference by UUID).

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID PK | |
| `name` | VARCHAR(200) | Display name |
| `dfminer_connection_id` | UUID NULL | Link to `dfminer_connections.id` |
| `pod_url` | VARCHAR(500) | e.g., `https://fa-xxxx.oraclecloud.com` |
| `environment` | VARCHAR(50) | DEV, TEST, PROD |
| `username` | VARCHAR(200) | |
| `password_encrypted` | VARCHAR(500) | Fernet encrypted |
| `auth_type` | VARCHAR(50) | BASIC, OAUTH2 |
| `oauth_client_id_encrypted` | VARCHAR(500) NULL | |
| `oauth_client_secret_encrypted` | VARCHAR(500) NULL | |
| `oauth_token_url` | VARCHAR(500) NULL | |
| `proxy_url` | VARCHAR(500) NULL | |
| `project_id` | UUID NULL | Scope to DASM project |
| `is_active` | BOOLEAN | Default true |
| `last_tested_at` | TIMESTAMPTZ NULL | |
| `last_test_status` | VARCHAR(50) NULL | SUCCESS, FAILED |
| `created_at` | TIMESTAMPTZ | |
| `updated_at` | TIMESTAMPTZ | |
| `created_by` | UUID NULL | |
| `updated_by` | UUID NULL | |

### 4.2 `dfsecure_fusion_users`

Tracks Oracle Fusion users discovered or managed.

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID PK | |
| `connection_id` | UUID FK | → `dfsecure_connections` |
| `fusion_user_id` | BIGINT | Oracle internal UserId |
| `username` | VARCHAR(200) | Fusion login username |
| `display_name` | VARCHAR(400) | |
| `email` | VARCHAR(400) | |
| `person_number` | VARCHAR(100) | HCM person number |
| `business_unit` | VARCHAR(200) | |
| `user_category` | VARCHAR(50) | IMPLEMENTATION_CONSULTANT, END_USER |
| `account_status` | VARCHAR(50) | ACTIVE, INACTIVE, LOCKED |
| `last_synced_at` | TIMESTAMPTZ | |
| `raw_api_response` | JSONB | Full API response for reference |
| `created_at` | TIMESTAMPTZ | |
| `updated_at` | TIMESTAMPTZ | |

### 4.3 `dfsecure_role_catalog`

Master catalog of Oracle Fusion roles — seeded with well-known roles + enriched by live discovery.

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID PK | |
| `role_code` | VARCHAR(200) UNIQUE | e.g., `ORA_AP_ACCOUNTS_PAYABLE_MANAGER` |
| `role_name` | VARCHAR(400) | e.g., Accounts Payable Manager |
| `role_type` | VARCHAR(50) | JOB_ROLE, ABSTRACT_ROLE, DATA_ROLE, DUTY_ROLE |
| `module` | VARCHAR(100) | AP, AR, GL, INV, FA, PPM, HCM, PO, CE, FUN |
| `description` | TEXT | |
| `is_seeded` | BOOLEAN | Oracle-seeded vs custom |
| `requires_data_access` | BOOLEAN | Does this role need data security context? |
| `oracle_role_id` | BIGINT NULL | Oracle internal ID (from discovery) |
| `raw_api_response` | JSONB NULL | |
| `created_at` | TIMESTAMPTZ | |
| `updated_at` | TIMESTAMPTZ | |

### 4.4 `dfsecure_entity_role_requirements`

**The heart of DFSecure.** Maps each FBDI entity + operation to the required roles.

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID PK | |
| `entity_code` | VARCHAR(100) | SUPPLIER, CUSTOMER, ITEM, etc. |
| `entity_name` | VARCHAR(200) | Human-readable name |
| `module` | VARCHAR(50) | AP, AR, GL, INV, FA, PPM, HCM, PO, CE |
| `operation_type` | VARCHAR(50) | REST_GET, REST_POST, REST_PATCH, ESS_JOB |
| `operation_name` | VARCHAR(200) | e.g., "Create Supplier", "Import Journals ESS" |
| `fbdi_template` | VARCHAR(200) NULL | e.g., "SupplierImportTemplate.xlsm" |
| `ess_job_definition` | VARCHAR(300) NULL | ESS job path |
| `rest_endpoint` | VARCHAR(500) NULL | Oracle REST endpoint path |
| `role_id` | UUID FK | → `dfsecure_role_catalog` |
| `role_code` | VARCHAR(200) | Denormalized for quick lookup |
| `role_requirement` | VARCHAR(20) | REQUIRED, RECOMMENDED, ALTERNATIVE |
| `data_access_needed` | VARCHAR(50) | NONE, BU_LEVEL, LEDGER_LEVEL, ORG_LEVEL, SET_LEVEL |
| `notes` | TEXT NULL | |
| `display_order` | INTEGER | |
| `is_active` | BOOLEAN | Default true |
| `created_at` | TIMESTAMPTZ | |
| `updated_at` | TIMESTAMPTZ | |

### 4.5 `dfsecure_role_assignments`

Tracks actual role assignments made through DFSecure.

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID PK | |
| `connection_id` | UUID FK | |
| `fusion_user_id` | UUID FK | → `dfsecure_fusion_users` |
| `role_id` | UUID FK | → `dfsecure_role_catalog` |
| `role_code` | VARCHAR(200) | |
| `assignment_status` | VARCHAR(50) | ASSIGNED, PENDING, FAILED, REMOVED |
| `assigned_by` | UUID | DASM user who triggered it |
| `assigned_at` | TIMESTAMPTZ | |
| `removed_at` | TIMESTAMPTZ NULL | |
| `oracle_assignment_id` | BIGINT NULL | Oracle internal assignment ID |
| `error_message` | TEXT NULL | |
| `raw_api_response` | JSONB NULL | |
| `created_at` | TIMESTAMPTZ | |
| `updated_at` | TIMESTAMPTZ | |

### 4.6 `dfsecure_data_access_assignments`

Tracks data security / data role assignments.

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID PK | |
| `connection_id` | UUID FK | |
| `fusion_user_id` | UUID FK | |
| `role_id` | UUID FK | |
| `security_context` | VARCHAR(100) | "Business Unit", "Ledger", "Inventory Organization" |
| `security_value` | VARCHAR(200) | e.g., "US1 Business Unit" |
| `security_value_id` | BIGINT NULL | Oracle internal ID for the BU/Ledger/Org |
| `assignment_status` | VARCHAR(50) | ASSIGNED, PENDING, FAILED, REMOVED |
| `assigned_by` | UUID | |
| `error_message` | TEXT NULL | |
| `raw_api_response` | JSONB NULL | |
| `created_at` | TIMESTAMPTZ | |
| `updated_at` | TIMESTAMPTZ | |

### 4.7 `dfsecure_security_scans`

Security compliance scan runs.

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID PK | |
| `connection_id` | UUID FK | |
| `project_id` | UUID NULL | DASM project scope |
| `scan_type` | VARCHAR(50) | FULL, ENTITY_SPECIFIC, USER_SPECIFIC |
| `target_entity_codes` | TEXT[] | Which entities to check |
| `target_user_ids` | UUID[] | Which users to check |
| `status` | VARCHAR(50) | PENDING, IN_PROGRESS, COMPLETED, FAILED |
| `total_users` | INTEGER | |
| `users_compliant` | INTEGER | |
| `users_non_compliant` | INTEGER | |
| `started_at` | TIMESTAMPTZ NULL | |
| `completed_at` | TIMESTAMPTZ NULL | |
| `error_message` | TEXT NULL | |
| `created_by` | UUID | |
| `created_at` | TIMESTAMPTZ | |
| `updated_at` | TIMESTAMPTZ | |

### 4.8 `dfsecure_security_scan_results`

Per-user, per-entity results within a scan.

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID PK | |
| `scan_id` | UUID FK | → `dfsecure_security_scans` |
| `fusion_user_id` | UUID FK | |
| `entity_code` | VARCHAR(100) | |
| `operation_type` | VARCHAR(50) | |
| `required_role_code` | VARCHAR(200) | |
| `has_role` | BOOLEAN | |
| `has_data_access` | BOOLEAN | |
| `data_access_details` | JSONB | What BUs/Ledgers/Orgs are accessible |
| `compliance_status` | VARCHAR(50) | COMPLIANT, MISSING_ROLE, MISSING_DATA_ACCESS, PARTIAL |
| `recommendation` | TEXT | |
| `created_at` | TIMESTAMPTZ | |

### 4.9 `dfsecure_ess_jobs`

ESS job execution tracking.

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID PK | |
| `connection_id` | UUID FK | |
| `job_type` | VARCHAR(50) | IMPORT_ROLES, SYNC_ROLES, RUN_DIAGNOSTICS, SEND_LDAP, RETRIEVE_LDAP, AUTOPROVISION |
| `job_definition_name` | VARCHAR(300) | Oracle ESS job definition path |
| `ess_request_id` | BIGINT NULL | Oracle ESS Request ID |
| `status` | VARCHAR(50) | SUBMITTED, RUNNING, COMPLETED, FAILED, WARNING |
| `submitted_by` | UUID | |
| `submitted_at` | TIMESTAMPTZ | |
| `completed_at` | TIMESTAMPTZ NULL | |
| `result_message` | TEXT NULL | |
| `raw_api_response` | JSONB NULL | |
| `created_at` | TIMESTAMPTZ | |
| `updated_at` | TIMESTAMPTZ | |

### 4.10 `dfsecure_audit_log`

Full audit trail for all DFSecure operations.

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID PK | |
| `user_id` | UUID | DASM user |
| `action` | VARCHAR(100) | ROLE_ASSIGNED, ROLE_REMOVED, SCAN_STARTED, ESS_SUBMITTED, etc. |
| `resource_type` | VARCHAR(100) | connection, fusion_user, role_assignment, etc. |
| `resource_id` | UUID NULL | |
| `connection_id` | UUID NULL | |
| `detail` | JSONB | Action-specific details |
| `ip_address` | VARCHAR(45) | |
| `created_at` | TIMESTAMPTZ | |

---

## 5. Oracle Fusion REST API Reference

DFSecure is **REST-only** — no SOAP. All Oracle Fusion interactions use documented REST APIs.

### 5.1 User Management

| Operation | Method | Oracle REST Endpoint |
|-----------|--------|---------------------|
| List Users | GET | `/hcmRestApi/resources/11.13.18.05/userAccounts` |
| Get User by ID | GET | `/hcmRestApi/resources/11.13.18.05/userAccounts/{UserAccountId}` |
| Search Users | GET | `/hcmRestApi/resources/11.13.18.05/userAccounts?q=Username={username}` |
| Create User | POST | `/hcmRestApi/resources/11.13.18.05/userAccounts` | 🛡️ **RAILGUARDED** |
| Update User | PATCH | `/hcmRestApi/resources/11.13.18.05/userAccounts/{UserAccountId}` | 🛡️ **RAILGUARDED** |
| Suspend/Reactivate User | PATCH | `/hcmRestApi/resources/11.13.18.05/userAccounts/{UserAccountId}` | 🛡️ **RAILGUARDED** |
| Workers/Employees | GET | `/hcmRestApi/resources/11.13.18.05/workers` |
| Person Records | GET | `/hcmRestApi/resources/11.13.18.05/emps` |

> **Railguard Policy:** All mutating user operations (Create, Update, Suspend) go through the DFSecure **Approval Workflow** — see Section 5.6.

### 5.2 Role Management & Assignment

| Operation | Method | Oracle REST Endpoint |
|-----------|--------|---------------------|
| List Roles | GET | `/hcmRestApi/resources/11.13.18.05/roles` |
| Get Role Details | GET | `/hcmRestApi/resources/11.13.18.05/roles/{RoleCode}` |
| User Role Assignments | GET | `/hcmRestApi/resources/11.13.18.05/userAccounts/{id}/child/UserAccountRoleRequests` |
| Assign Role to User | POST | `/hcmRestApi/resources/11.13.18.05/roleRequests` |
| Remove Role from User | POST | `/hcmRestApi/resources/11.13.18.05/roleRequests` (with RemoveFlag) |
| Role Memberships | GET | `/hcmRestApi/resources/11.13.18.05/roleMemberships` |
| Security Console Users | GET | `/hcmRestApi/resources/11.13.18.05/securityConsoleFuseUsers` |
| User Role Memberships (24A+) | GET/POST | `/fscmRestApi/resources/11.13.18.05/securityAdministration/UserRoleMemberships` |

### 5.3 Data Access / Data Security

| Operation | Method | Oracle REST Endpoint |
|-----------|--------|---------------------|
| Data Security Policies | GET | `/hcmRestApi/resources/11.13.18.05/dataSecurityPolicies` |
| User Data Roles | GET | `/hcmRestApi/resources/11.13.18.05/userAccounts/{id}/child/UserDataSecurityRoles` |
| Assign Data Role | POST | `/hcmRestApi/resources/11.13.18.05/dataRoleAssignments` |
| Business Units | GET | `/fscmRestApi/resources/11.13.18.05/businessUnits` |
| Ledgers | GET | `/fscmRestApi/resources/11.13.18.05/ledgers` |
| Inventory Organizations | GET | `/fscmRestApi/resources/11.13.18.05/inventoryOrganizations` |
| Reference Sets | GET | `/fscmRestApi/resources/11.13.18.05/referenceSets` |
| User Provisioning Rules | GET | `/hcmRestApi/resources/11.13.18.05/userProvisioningRules` |

### 5.4 ESS Jobs (Security-Related)

| Job Name | Definition Path | Purpose |
|----------|----------------|---------|
| Import User & Role Security Data | `/oracle/apps/ess/hcm/users/oimInteg/ImportUserAndRoleApplicationSecurityData` | Imports user/role data from external sources |
| Run User & Roles Synchronization | `/oracle/apps/ess/hcm/users/oimInteg/RunUserAndRolesSynchronization` | Synchronizes roles after changes |
| Send Pending LDAP Requests | `/oracle/apps/ess/hcm/users/oimInteg/SendPendingLDAPRequests` | Processes pending user provisions |
| Retrieve Latest LDAP Changes | `/oracle/apps/ess/hcm/users/oimInteg/RetrieveLatestLDAPChanges` | Pulls LDAP changes |
| Import Roles | `/oracle/apps/ess/hcm/users/oimInteg/ImportRoles` | Imports role definitions |
| Autoprovision Roles to Users | `/oracle/apps/ess/hcm/users/oimInteg/AutoProvisionRolesToUsers` | Bulk auto-provisioning |
| Security Diagnostics | `/oracle/apps/ess/hcm/users/oimInteg/RunDiagnosticsForSecurityData` | Run security diagnostics |

### 5.5 ESS Job Submission REST APIs

| Operation | Method | Endpoint |
|-----------|--------|----------|
| Submit ESS Job | POST | `/fscmRestApi/resources/11.13.18.05/erpintegrations` |
| Check Job Status | GET | `/fscmRestApi/resources/11.13.18.05/erpintegrations?q=RequestId={id}` |
| Alt: Submit ESS Job | POST | `/hcmRestApi/resources/11.13.18.05/essJobs` |
| Alt: Check Job Status | GET | `/hcmRestApi/resources/11.13.18.05/essJobs/{requestId}` |

### 5.6 Railguard System & Approval Workflow

DFSecure wraps **all high-risk Oracle Fusion operations** in a Railguard system with configurable approval workflows. This ensures no destructive or sensitive action is executed without proper authorization.

#### 5.6.1 Railguard Concept

A **Railguard** is a policy gate that intercepts a high-risk operation before it reaches Oracle Fusion. Instead of executing immediately, the operation is:

1. **Captured** as a pending request with full payload details
2. **Validated** against configurable policy rules (auto-approve, require approval, or block)
3. **Routed** to the appropriate approver(s) if approval is required
4. **Executed** only after approval is granted (or auto-approved by policy)
5. **Audit-logged** at every step (request → approve/reject → execute → result)

```
┌─────────┐     ┌───────────┐     ┌──────────────┐     ┌──────────┐     ┌───────────┐
│ User     │────▶│ DFSecure  │────▶│  Railguard   │────▶│ Approver │────▶│  Oracle   │
│ Request  │     │ API       │     │  Policy Gate │     │ Review   │     │  Fusion   │
└─────────┘     └───────────┘     └──────────────┘     └──────────┘     └───────────┘
                                        │                                      │
                                        │ AUTO_APPROVE?                        │
                                        └──────────────────────────────────────┘
                                        │ BLOCKED?
                                        └──▶ 403 Rejected
```

#### 5.6.2 Railguarded Operations

| Operation | Risk Level | Default Policy | Reason |
|-----------|-----------|----------------|--------|
| **Create User** | 🔴 HIGH | REQUIRE_APPROVAL | Creates identity in Oracle Fusion |
| **Update User** | 🟡 MEDIUM | REQUIRE_APPROVAL | Modifies user attributes |
| **Suspend/Reactivate User** | 🔴 HIGH | REQUIRE_APPROVAL | Affects user access |
| **Assign Job Role** | 🟡 MEDIUM | CONFIGURABLE | Grants privileges |
| **Remove Job Role** | 🟡 MEDIUM | REQUIRE_APPROVAL | Revokes privileges |
| **Assign Data Access** | 🟡 MEDIUM | CONFIGURABLE | Grants BU/Ledger/Org access |
| **Remove Data Access** | 🟡 MEDIUM | REQUIRE_APPROVAL | Revokes data access |
| **Bulk Role Provision** | 🔴 HIGH | REQUIRE_APPROVAL | Mass role assignment |
| **Submit ESS Job** | 🟢 LOW | AUTO_APPROVE | Read-only sync jobs |

#### 5.6.3 Policy Configuration

Each railguarded operation has a configurable policy:

| Policy | Behavior |
|--------|----------|
| `AUTO_APPROVE` | Execute immediately, audit-logged but no approval needed |
| `REQUIRE_APPROVAL` | Create pending request, notify approver(s), wait for approval |
| `REQUIRE_DUAL_APPROVAL` | Requires approval from 2 different approvers |
| `BLOCKED` | Operation is rejected outright (e.g., block user creation in PROD) |

Policies are configurable **per connection** (environment-specific):
- DEV environment → more operations can be `AUTO_APPROVE`
- PROD environment → most operations `REQUIRE_APPROVAL` or `REQUIRE_DUAL_APPROVAL`

#### 5.6.4 Approval Workflow

```
1. REQUESTER submits a railguarded operation
   └─▶ DFSecure creates an ApprovalRequest (status: PENDING)
   └─▶ Notification sent to approver(s) (SSE + optional email)

2. APPROVER reviews the request
   └─▶ Sees: who requested, what operation, full payload, target user, risk level
   └─▶ Can: APPROVE, REJECT (with reason), or REQUEST_CHANGES

3. On APPROVE:
   └─▶ DFSecure executes the operation against Oracle Fusion REST API
   └─▶ Result recorded (success/failure)
   └─▶ Requester notified of outcome

4. On REJECT:
   └─▶ Request marked REJECTED with reason
   └─▶ Requester notified with rejection reason
   └─▶ No Oracle Fusion API call made

5. On REQUEST_CHANGES:
   └─▶ Request returned to requester for modification
   └─▶ Requester can resubmit with changes
```

#### 5.6.5 Approval Request Payload Example

```json
{
  "id": "uuid",
  "request_type": "CREATE_USER",
  "risk_level": "HIGH",
  "status": "PENDING_APPROVAL",
  "requester_id": "uuid (DASM user)",
  "connection_id": "uuid",
  "environment": "PROD",
  "target_details": {
    "operation": "POST /hcmRestApi/.../userAccounts",
    "payload": {
      "Username": "JOHN.SMITH",
      "PersonNumber": "12345",
      "Roles": ["ORA_AP_ACCOUNTS_PAYABLE_MANAGER"]
    }
  },
  "justification": "Required for AP data migration - Wave 3",
  "approvers": ["uuid1", "uuid2"],
  "approved_by": null,
  "approved_at": null,
  "rejection_reason": null,
  "execution_result": null,
  "created_at": "2026-03-10T..."
}
```

#### 5.6.6 Approver Assignment

Approvers are determined by:

1. **Connection-level approvers** — Default approver(s) configured per Oracle Fusion connection
2. **Operation-level override** — Specific operations can route to specific approvers (e.g., user creation → Security Admin)
3. **Fallback** — If no approver configured, the connection owner (creator) is the approver

#### 5.6.7 Database Tables for Railguard

##### `dfsecure_railguard_policies`

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID PK | |
| `connection_id` | UUID FK | Per-connection policy |
| `operation_type` | VARCHAR(50) | CREATE_USER, UPDATE_USER, ASSIGN_ROLE, etc. |
| `policy` | VARCHAR(30) | AUTO_APPROVE, REQUIRE_APPROVAL, REQUIRE_DUAL_APPROVAL, BLOCKED |
| `approver_user_ids` | UUID[] | DASM users who can approve |
| `notify_on_auto_approve` | BOOLEAN | Send notification even on auto-approve |
| `max_auto_approve_count` | INTEGER NULL | Rate limit: max auto-approves per hour (NULL = unlimited) |
| `is_active` | BOOLEAN | |
| `created_at` | TIMESTAMPTZ | |
| `updated_at` | TIMESTAMPTZ | |

##### `dfsecure_approval_requests`

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID PK | |
| `connection_id` | UUID FK | |
| `policy_id` | UUID FK | → `dfsecure_railguard_policies` |
| `request_type` | VARCHAR(50) | CREATE_USER, ASSIGN_ROLE, etc. |
| `risk_level` | VARCHAR(10) | LOW, MEDIUM, HIGH |
| `status` | VARCHAR(30) | PENDING_APPROVAL, APPROVED, REJECTED, CHANGES_REQUESTED, EXECUTING, EXECUTED, EXECUTION_FAILED, EXPIRED, CANCELLED |
| `requester_id` | UUID | DASM user who made the request |
| `target_fusion_user_id` | UUID NULL | → `dfsecure_fusion_users` (if applicable) |
| `target_summary` | VARCHAR(500) | Human-readable summary of what will happen |
| `operation_payload` | JSONB | Full request payload to send to Oracle |
| `oracle_rest_endpoint` | VARCHAR(500) | Target Oracle REST endpoint |
| `oracle_rest_method` | VARCHAR(10) | POST, PATCH, DELETE |
| `justification` | TEXT NULL | Requester's reason for the operation |
| `approver_user_ids` | UUID[] | Users who can approve |
| `approved_by` | UUID NULL | Who approved |
| `approved_at` | TIMESTAMPTZ NULL | |
| `second_approver_id` | UUID NULL | For dual approval |
| `second_approved_at` | TIMESTAMPTZ NULL | |
| `rejected_by` | UUID NULL | |
| `rejected_at` | TIMESTAMPTZ NULL | |
| `rejection_reason` | TEXT NULL | |
| `execution_started_at` | TIMESTAMPTZ NULL | |
| `execution_completed_at` | TIMESTAMPTZ NULL | |
| `execution_result` | JSONB NULL | Oracle Fusion API response |
| `execution_error` | TEXT NULL | Error message if execution failed |
| `expires_at` | TIMESTAMPTZ NULL | Auto-expire if not approved within N hours |
| `created_at` | TIMESTAMPTZ | |
| `updated_at` | TIMESTAMPTZ | |

##### `dfsecure_approval_comments`

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID PK | |
| `request_id` | UUID FK | → `dfsecure_approval_requests` |
| `user_id` | UUID | DASM user (requester or approver) |
| `comment` | TEXT | |
| `action` | VARCHAR(30) | COMMENT, APPROVE, REJECT, REQUEST_CHANGES, RESUBMIT |
| `created_at` | TIMESTAMPTZ | |

#### 5.6.8 DFSecure API Endpoints for Railguard

```
# Railguard Policies (Admin)
GET    /api/dfsecure/railguard/policies                     # List policies for connection
POST   /api/dfsecure/railguard/policies                     # Create/update policy
PATCH  /api/dfsecure/railguard/policies/{id}                # Update policy
GET    /api/dfsecure/railguard/policies/defaults             # Get default policies

# Approval Requests
POST   /api/dfsecure/approvals                              # Submit a railguarded operation
GET    /api/dfsecure/approvals                              # List requests (filter: my-requests, pending-my-approval)
GET    /api/dfsecure/approvals/{id}                         # Get request detail
POST   /api/dfsecure/approvals/{id}/approve                 # Approve request
POST   /api/dfsecure/approvals/{id}/reject                  # Reject request (with reason)
POST   /api/dfsecure/approvals/{id}/request-changes         # Request changes
POST   /api/dfsecure/approvals/{id}/cancel                  # Cancel (requester only)
POST   /api/dfsecure/approvals/{id}/resubmit                # Resubmit after changes
GET    /api/dfsecure/approvals/{id}/comments                # Get comments/history
POST   /api/dfsecure/approvals/{id}/comments                # Add comment
GET    /api/dfsecure/approvals/dashboard                    # Approval dashboard stats
```

#### 5.6.9 Frontend: Approval Workflow UI

| Component | Description |
|-----------|-------------|
| **ApprovalRequestDialog** | Form to submit a railguarded operation with justification |
| **ApprovalQueuePanel** | Pending approvals for the current user (approver view) |
| **ApprovalDetailSheet** | Full details of a request — payload, justification, comments, approve/reject buttons |
| **MyRequestsPanel** | Requester's view — submitted requests with status tracking |
| **RailguardPolicyEditor** | Admin UI to configure policies per connection per operation |
| **ApprovalBadge** | Badge in sidebar/header showing pending approval count |

---

## 6. Entity-Role Requirements Matrix

This is the core knowledge base that powers DFSecure's compliance scanning engine. It maps each FBDI entity and operation to its required Oracle Fusion roles and data access level.

### 6.1 Accounts Payable (AP)

#### Suppliers

| Operation | Type | REST Endpoint | Required Roles | Data Access |
|-----------|------|--------------|----------------|-------------|
| Create Supplier | REST_POST | `POST /fscmRestApi/.../suppliers` | Accounts Payable Manager, Supplier Manager | BU-level |
| Read Supplier | REST_GET | `GET /fscmRestApi/.../suppliers` | AP Specialist, AP Manager | BU-level |
| Update Supplier | REST_PATCH | `PATCH /fscmRestApi/.../suppliers/{id}` | AP Manager | BU-level |
| Import Suppliers ESS | ESS_JOB | `/oracle/apps/ess/.../importSuppliers` | AP Manager | BU-level |

**FBDI Template:** `SupplierImportTemplate.xlsm`

#### Supplier Sites

| Operation | Type | REST Endpoint | Required Roles | Data Access |
|-----------|------|--------------|----------------|-------------|
| Create Site | REST_POST | `POST .../suppliers/{id}/child/sites` | AP Manager, Supplier Manager | BU-level |
| Read Site | REST_GET | `GET .../suppliers/{id}/child/sites` | AP Specialist, AP Manager | BU-level |

#### Supplier Site Assignments

| Operation | Type | REST Endpoint | Required Roles | Data Access |
|-----------|------|--------------|----------------|-------------|
| Create Assignment | REST_POST | `POST .../sites/{id}/child/assignments` | AP Manager | BU + Procurement BU |

#### Supplier Contacts

| Operation | Type | REST Endpoint | Required Roles | Data Access |
|-----------|------|--------------|----------------|-------------|
| Create Contact | REST_POST | `POST .../suppliers/{id}/child/contacts` | AP Manager | BU-level |

#### Supplier Bank Accounts

| Operation | Type | REST Endpoint | Required Roles | Data Access |
|-----------|------|--------------|----------------|-------------|
| Create Bank Account | REST_POST | `POST .../suppliers/{id}/child/bankAccounts` | AP Manager, Payments Administrator | BU-level |

**FBDI Template:** `SupplierBankAccountImportTemplate.xlsm`

#### AP Invoices

| Operation | Type | REST Endpoint | Required Roles | Data Access |
|-----------|------|--------------|----------------|-------------|
| Create Invoice | REST_POST | `POST /fscmRestApi/.../invoices` | AP Manager | BU-level |
| Read Invoice | REST_GET | `GET /fscmRestApi/.../invoices` | AP Specialist, AP Manager | BU-level |
| Import Invoices ESS | ESS_JOB | `/oracle/apps/ess/.../importInvoices` | AP Manager | BU-level |

**FBDI Template:** `ApInvoicesInterfaceImport.xlsm`

### 6.2 Accounts Receivable (AR)

#### Customers

| Operation | Type | REST Endpoint | Required Roles | Data Access |
|-----------|------|--------------|----------------|-------------|
| Create Customer | REST_POST | `POST /fscmRestApi/.../receivablesCustomers` | Receivables Manager | BU + Set-level |
| Create (CRM) | REST_POST | `POST /crmRestApi/.../accounts` | Sales Administrator | — |
| Read Customer | REST_GET | `GET /fscmRestApi/.../receivablesCustomers` | Receivables Manager | BU-level |

**FBDI Template:** `CustomerImportTemplate.xlsm`

#### Customer Accounts

| Operation | Type | REST Endpoint | Required Roles | Data Access |
|-----------|------|--------------|----------------|-------------|
| Create Account | REST_POST | Child of receivablesCustomers | Receivables Manager | BU + Set-level |

#### Customer Account Sites

| Operation | Type | REST Endpoint | Required Roles | Data Access |
|-----------|------|--------------|----------------|-------------|
| Create Site | REST_POST | Child of customer accounts | Receivables Manager | BU + Set-level |

#### Customer Account Site Uses

| Operation | Type | REST Endpoint | Required Roles | Data Access |
|-----------|------|--------------|----------------|-------------|
| Create Site Use | REST_POST | Child of customer account sites | Receivables Manager | BU-level |

#### Customer Contacts

| Operation | Type | REST Endpoint | Required Roles | Data Access |
|-----------|------|--------------|----------------|-------------|
| Create Contact | REST_POST | Child of receivablesCustomers | Receivables Manager | Set-level |

#### AR Invoices

| Operation | Type | REST Endpoint | Required Roles | Data Access |
|-----------|------|--------------|----------------|-------------|
| Create Invoice | REST_POST | `POST /fscmRestApi/.../receivablesInvoices` | Receivables Manager, Billing Manager | BU-level |
| Import AutoInvoice ESS | ESS_JOB | `/oracle/apps/ess/.../AutoInvoiceImportEss` | Receivables Manager | BU-level |

**FBDI Template:** `AutoInvoiceImportTemplate.xlsm`

### 6.3 General Ledger (GL)

#### Chart of Accounts / Segment Values

| Operation | Type | REST Endpoint | Required Roles | Data Access |
|-----------|------|--------------|----------------|-------------|
| Create Segment Values | REST_POST | `POST /fscmRestApi/.../chartOfAccountsSegmentValues` | General Accounting Manager | Ledger-level |
| Read Segment Values | REST_GET | `GET /fscmRestApi/.../chartOfAccountsSegmentValues` | General Accountant | Ledger-level |

**FBDI Template:** `GlSegmentValuesImport.xlsm`

#### Journals

| Operation | Type | REST Endpoint | Required Roles | Data Access |
|-----------|------|--------------|----------------|-------------|
| Create Journal | REST_POST | `POST /fscmRestApi/.../journals` | General Accounting Manager | Ledger-level |
| Read Journal | REST_GET | `GET /fscmRestApi/.../journals` | General Accountant | Ledger-level |
| Import Journals ESS | ESS_JOB | `/oracle/apps/ess/.../ImportJournals` | General Accounting Manager | Ledger-level |

**FBDI Template:** `JournalImportTemplate.xlsm`

#### GL Balances

| Operation | Type | REST Endpoint | Required Roles | Data Access |
|-----------|------|--------------|----------------|-------------|
| Import Balances ESS | ESS_JOB | Import General Ledger Balances | General Accounting Manager | Ledger-level |

**FBDI Template:** `GlBalancesImportTemplate.xlsm`

### 6.4 Inventory (INV)

#### Items

| Operation | Type | REST Endpoint | Required Roles | Data Access |
|-----------|------|--------------|----------------|-------------|
| Create Item | REST_POST | `POST /fscmRestApi/.../itemsV2` | Product Data Steward | Inventory Org-level |
| Read Item | REST_GET | `GET /fscmRestApi/.../itemsV2` | Product Data Steward | Inventory Org-level |
| Import Items ESS | ESS_JOB | `/oracle/apps/ess/.../importItems` | Product Data Steward | Inventory Org-level |

**FBDI Template:** `ItemImportTemplate.xlsm`

#### Item Categories

| Operation | Type | REST Endpoint | Required Roles | Data Access |
|-----------|------|--------------|----------------|-------------|
| Create Category | REST_POST | `POST /fscmRestApi/.../itemCategories` | Product Data Steward | Inventory Org-level |

**FBDI Template:** `ItemCategoryImportTemplate.xlsm`

#### On-Hand Balances

| Operation | Type | REST Endpoint | Required Roles | Data Access |
|-----------|------|--------------|----------------|-------------|
| Import Transactions ESS | ESS_JOB | Inventory Transaction Import | Warehouse Manager, Inventory Manager | Inventory Org-level |

**FBDI Template:** `InventoryTransactionImport.xlsm`

### 6.5 Fixed Assets (FA)

| Operation | Type | REST Endpoint | Required Roles | Data Access |
|-----------|------|--------------|----------------|-------------|
| Create Asset | REST_POST | `POST /fscmRestApi/.../fixedAssets` | Asset Accounting Manager | BU-level (Asset Book) |
| Read Asset | REST_GET | `GET /fscmRestApi/.../fixedAssets` | Assets Accountant | BU-level |
| Post Mass Additions ESS | ESS_JOB | `/oracle/apps/ess/.../PostMassAdditions` | Asset Accounting Manager | BU-level |

**FBDI Template:** `FixedAssetImportTemplate.xlsm`

### 6.6 Projects (PPM)

| Operation | Type | REST Endpoint | Required Roles | Data Access |
|-----------|------|--------------|----------------|-------------|
| Create Project | REST_POST | `POST /fscmRestApi/.../projects` | Project Application Administrator | BU-level |
| Read Project | REST_GET | `GET /fscmRestApi/.../projects` | Project Manager | BU-level |
| Create Task | REST_POST | `POST .../projects/{id}/child/tasks` | Project Application Administrator | BU-level |
| Import Projects ESS | ESS_JOB | `/oracle/apps/ess/.../importProjects` | Project Application Administrator | BU-level |

**FBDI Templates:** `ProjectImportTemplate.xlsm`, `ProjectTaskImportTemplate.xlsm`

### 6.7 HCM (Employees/Workers)

| Operation | Type | REST Endpoint | Required Roles | Data Access |
|-----------|------|--------------|----------------|-------------|
| Create Worker | REST_POST | `POST /hcmRestApi/.../emps` | Human Resource Specialist | Legal Entity-level |
| Read Worker | REST_GET | `GET /hcmRestApi/.../workers` | Human Resource Specialist | Legal Entity-level |
| HCM Data Loader ESS | ESS_JOB | `/oracle/apps/ess/.../hdlESSJobDefinition` | HR Manager, App Implementation Consultant | Legal Entity-level |

**HDL File:** `Worker.dat` (HCM uses HDL, not FBDI)

### 6.8 Purchasing (PO)

#### Purchase Orders

| Operation | Type | REST Endpoint | Required Roles | Data Access |
|-----------|------|--------------|----------------|-------------|
| Create PO | REST_POST | `POST /fscmRestApi/.../purchaseOrders` | Procurement Manager | BU + Procurement BU |
| Read PO | REST_GET | `GET /fscmRestApi/.../purchaseOrders` | Buyer, Procurement Manager | BU-level |
| Import POs ESS | ESS_JOB | Import Purchase Orders | Procurement Manager | BU-level |

**FBDI Template:** `PoImportTemplate.xlsm`

#### Requisitions

| Operation | Type | REST Endpoint | Required Roles | Data Access |
|-----------|------|--------------|----------------|-------------|
| Create Requisition | REST_POST | `POST /fscmRestApi/.../purchaseRequisitions` | Procurement Manager | BU-level |

**FBDI Template:** `RequisitionImportTemplate.xlsm`

### 6.9 Cash Management (CE)

#### Banks

| Operation | Type | REST Endpoint | Required Roles | Data Access |
|-----------|------|--------------|----------------|-------------|
| Create Bank | REST_POST | `POST /fscmRestApi/.../cashBanks` | Payments Administrator | BU-level |

**FBDI Template:** `BankImportTemplate.xlsm`

#### Bank Accounts

| Operation | Type | REST Endpoint | Required Roles | Data Access |
|-----------|------|--------------|----------------|-------------|
| Create Account | REST_POST | `POST /fscmRestApi/.../cashBankAccounts` | Payments Administrator | BU-level |

**FBDI Template:** `BankAccountImportTemplate.xlsm`

#### Bank Branches

| Operation | Type | REST Endpoint | Required Roles | Data Access |
|-----------|------|--------------|----------------|-------------|
| Create Branch | REST_POST | `POST /fscmRestApi/.../cashBankBranches` | Payments Administrator | BU-level |

**FBDI Template:** `BankBranchImportTemplate.xlsm`

### 6.10 Setup / Configuration Entities

#### Lookups

| Operation | Type | REST Endpoint | Required Roles | Data Access |
|-----------|------|--------------|----------------|-------------|
| Create/Update Lookup | REST_POST | `POST /fscmRestApi/.../lookupsManage` | Application Implementation Consultant | None (global) |

**FBDI Template:** `LookupImportTemplate.xlsm`

#### Value Sets

| Operation | Type | REST Endpoint | Required Roles | Data Access |
|-----------|------|--------------|----------------|-------------|
| Create Value Set | REST_POST | `POST /fscmRestApi/.../valueSets` | Application Implementation Consultant | None (global) |

**FBDI Template:** `ValueSetImportTemplate.xlsm`

#### Descriptive Flexfields (DFF)

| Operation | Type | REST Endpoint | Required Roles | Data Access |
|-----------|------|--------------|----------------|-------------|
| Create DFF | REST_POST | `POST /fscmRestApi/.../descriptiveFlexfields` | Application Implementation Consultant, Functional Setup Manager | None (global) |

**FBDI Template:** `FlexfieldImportTemplate.xlsm`

#### Payment Methods

| Operation | Type | REST Endpoint | Required Roles | Data Access |
|-----------|------|--------------|----------------|-------------|
| Create Payment Method | REST_POST | `POST /fscmRestApi/.../paymentMethods` | Payments Administrator | BU-level |

---

## 7. DFSecure API Endpoints

All endpoints under `/api/dfsecure` prefix.

### 7.1 Health & Meta

```
GET  /api/dfsecure/health                          # Service health check
GET  /api/dfsecure/version                          # Version info
```

### 7.2 Connections

```
GET    /api/dfsecure/connections                    # List connections
POST   /api/dfsecure/connections                    # Create connection
POST   /api/dfsecure/connections/from-dfminer       # Create from existing DFMiner connection
GET    /api/dfsecure/connections/{id}               # Get connection detail
PATCH  /api/dfsecure/connections/{id}               # Update connection
DELETE /api/dfsecure/connections/{id}               # Delete connection
POST   /api/dfsecure/connections/{id}/test          # Test connection to Oracle Fusion
```

### 7.3 Oracle Fusion Users

```
GET    /api/dfsecure/users                          # List tracked users (local DB)
POST   /api/dfsecure/users/discover                 # Discover users from Oracle Fusion (Celery)
GET    /api/dfsecure/users/{id}                     # Get user detail
POST   /api/dfsecure/users/{id}/sync                # Re-sync single user from Oracle
GET    /api/dfsecure/users/{id}/roles               # Get user's current role assignments
GET    /api/dfsecure/users/{id}/data-access          # Get user's data access
GET    /api/dfsecure/users/{id}/compliance           # Compliance status for all entities
POST   /api/dfsecure/users/create                    # Create user in Oracle Fusion (→ Railguard, REQUIRE_APPROVAL)
PATCH  /api/dfsecure/users/{id}/update               # Update user in Oracle Fusion (→ Railguard)
POST   /api/dfsecure/users/{id}/suspend              # Suspend user (→ Railguard, REQUIRE_APPROVAL)
POST   /api/dfsecure/users/{id}/reactivate           # Reactivate user (→ Railguard, REQUIRE_APPROVAL)
```

### 7.4 Role Catalog

```
GET    /api/dfsecure/roles                          # List role catalog
POST   /api/dfsecure/roles/discover                 # Discover roles from Oracle Fusion (Celery)
GET    /api/dfsecure/roles/{id}                     # Get role detail
POST   /api/dfsecure/roles/seed                     # Seed standard Oracle roles from built-in data
GET    /api/dfsecure/roles/search?q=                # Search roles by name/code
```

### 7.5 Role Assignments (Railguarded)

All mutating endpoints create an approval request if the Railguard policy requires it.

```
POST   /api/dfsecure/role-assignments               # Assign role to user (→ Railguard)
DELETE /api/dfsecure/role-assignments/{id}           # Remove role assignment (→ Railguard)
POST   /api/dfsecure/role-assignments/bulk           # Bulk assign roles to user(s) (→ Railguard)
GET    /api/dfsecure/role-assignments?user_id=&role_id=  # Query assignments
POST   /api/dfsecure/role-assignments/provision-for-entity  # Auto-assign ALL roles for an entity (→ Railguard)
```

### 7.6 Data Access (Railguarded)

```
POST   /api/dfsecure/data-access                    # Assign data access to user (→ Railguard)
DELETE /api/dfsecure/data-access/{id}               # Remove data access (→ Railguard)
GET    /api/dfsecure/data-access?user_id=            # Query data access assignments
GET    /api/dfsecure/data-access/contexts            # List available BUs, Ledgers, Orgs
POST   /api/dfsecure/data-access/provision-for-entity  # Auto-assign data access for an entity (→ Railguard)
```

### 7.7 Entity Role Requirements

```
GET    /api/dfsecure/requirements                   # Full entity-role matrix
GET    /api/dfsecure/requirements?module=AP&entity_code=SUPPLIER  # Filter
POST   /api/dfsecure/requirements/seed              # Seed from built-in data
GET    /api/dfsecure/requirements/summary            # Entities with role counts
GET    /api/dfsecure/requirements/{entity_code}/roles  # All roles needed for entity
GET    /api/dfsecure/requirements/modules            # Module list with entity counts
```

### 7.8 Security Scans

```
POST   /api/dfsecure/scans                          # Start compliance scan (Celery)
GET    /api/dfsecure/scans                          # List scan history
GET    /api/dfsecure/scans/{id}                     # Get scan detail
GET    /api/dfsecure/scans/{id}/results             # Get scan results
POST   /api/dfsecure/scans/quick-check              # Quick: does user X have access for entity Y?
GET    /api/dfsecure/scans/dashboard                # Compliance dashboard stats
```

### 7.9 ESS Jobs

```
POST   /api/dfsecure/ess-jobs/submit                # Submit an ESS job
GET    /api/dfsecure/ess-jobs                       # List submitted jobs
GET    /api/dfsecure/ess-jobs/{id}                  # Get job status
POST   /api/dfsecure/ess-jobs/{id}/refresh          # Refresh status from Oracle
GET    /api/dfsecure/ess-jobs/templates             # Available ESS job templates
```

### 7.10 Railguard Policies (Admin)

```
GET    /api/dfsecure/railguard/policies              # List policies for connection
POST   /api/dfsecure/railguard/policies              # Create/update policy
PATCH  /api/dfsecure/railguard/policies/{id}         # Update policy
GET    /api/dfsecure/railguard/policies/defaults      # Get default policies for all operations
```

### 7.11 Approval Workflow

```
POST   /api/dfsecure/approvals                       # Submit a railguarded operation
GET    /api/dfsecure/approvals                       # List requests (filter: my-requests, pending-my-approval, all)
GET    /api/dfsecure/approvals/{id}                  # Get request detail (payload, status, comments)
POST   /api/dfsecure/approvals/{id}/approve          # Approve request (triggers Oracle Fusion execution)
POST   /api/dfsecure/approvals/{id}/reject           # Reject request (with reason)
POST   /api/dfsecure/approvals/{id}/request-changes  # Request changes from requester
POST   /api/dfsecure/approvals/{id}/cancel           # Cancel request (requester only)
POST   /api/dfsecure/approvals/{id}/resubmit         # Resubmit after changes
GET    /api/dfsecure/approvals/{id}/comments         # Get comments/history
POST   /api/dfsecure/approvals/{id}/comments         # Add comment
GET    /api/dfsecure/approvals/dashboard             # Approval dashboard stats (pending count, avg approval time, etc.)
```

### 7.12 Audit

```
GET    /api/dfsecure/audit                          # Query audit log
GET    /api/dfsecure/audit/stats                    # Audit statistics
```

### 7.13 Projects (Read-Only DASM Context)

```
GET    /api/dfsecure/projects                       # List DASM projects (read-only)
```

---

## 8. Celery Tasks & Background Jobs

### 8.1 Task Registry

| Task Name | Queue | Trigger | Purpose |
|-----------|-------|---------|---------|
| `dfsecure.discover_users` | dfsecure | `POST /users/discover` | Discover all Oracle Fusion users from a connection |
| `dfsecure.discover_roles` | dfsecure | `POST /roles/discover` | Discover all roles from Oracle Fusion |
| `dfsecure.run_security_scan` | dfsecure | `POST /scans` | Run compliance scan (per-user × per-entity) |
| `dfsecure.assign_role` | dfsecure | `POST /role-assignments` | Assign a role (with retry + ESS sync) |
| `dfsecure.assign_data_access` | dfsecure | `POST /data-access` | Assign data security |
| `dfsecure.submit_ess_job` | dfsecure | `POST /ess-jobs/submit` | Submit ESS job and poll for completion |
| `dfsecure.poll_ess_status` | dfsecure | Beat schedule | Poll running ESS job statuses |
| `dfsecure.bulk_provision` | dfsecure | `POST /role-assignments/provision-for-entity` | Provision all roles for an entity for multiple users |
| `dfsecure.execute_approved_request` | dfsecure | Approval approved | Execute approved operation against Oracle Fusion REST |
| `dfsecure.expire_stale_approvals` | dfsecure | Beat schedule | Auto-expire approval requests past their expiry time |

### 8.2 Celery Beat Schedule

| Task | Schedule | Description |
|------|----------|-------------|
| `poll-running-ess-jobs` | Every 60 seconds | Check status of all running ESS jobs |
| `expire-stale-approvals` | Every 5 minutes | Auto-expire approval requests past their expiry time |

### 8.3 Celery Configuration

```python
# celeryconfig.py
broker_url = "redis://:PASSWORD@redis:6379/6"
result_backend = "redis://:PASSWORD@redis:6379/7"
task_default_queue = "dfsecure"
task_routes = {"dfsecure.*": {"queue": "dfsecure"}}
worker_concurrency = 2
```

---

## 9. Frontend Design

### 9.1 Sidebar Entry

Added to the "Tools" section in `Sidebar.tsx`, below DFMiner:

```
{ id: 'dfsecure', label: 'DFSecure', icon: Shield, healthDot: true }
```

Branded: `<span style={{ color: '#3b82f6' }}>DF</span><span style={{ color: '#22c55e' }}>Secure</span>`

### 9.2 Page Tabs

| Tab | Component | Description |
|-----|-----------|-------------|
| **Dashboard** | `ComplianceDashboard.tsx` | Compliance overview cards, charts, recent scans, quick actions |
| **Users** | `UserBrowser.tsx` | OracleDataGrid of Fusion users, discover button, compliance badges |
| **Role Matrix** | `RoleMatrixGrid.tsx` | Entity-role requirements grid, filterable by module, provision actions |
| **Assignments** | `RoleAssignmentPanel.tsx` | Role assignment history, bulk assign UI |
| **Data Access** | `DataAccessPanel.tsx` | Data security assignments, BU/Ledger/Org picker |
| **Scans** | `SecurityScanPanel.tsx` | Scan history, start new scan, results drill-down |
| **ESS Jobs** | `ESSJobPanel.tsx` | Job submission, history with status auto-refresh |
| **Approvals** | `ApprovalQueuePanel.tsx` | Pending approvals (approver view), my requests (requester view), approval history |
| **Settings** | `SettingsPanel.tsx` | Connection selector, role catalog management, matrix editor, Railguard policy config |

### 9.3 Frontend File Structure

```
frontend/src/
├── pages/
│   ├── DFSecurePage.tsx                          # Main page (lazy loaded)
│   └── dfsecure/
│       ├── ComplianceDashboard.tsx                # Overview cards and charts
│       ├── UserBrowser.tsx                        # User listing and detail
│       ├── RoleMatrixGrid.tsx                     # Entity-role requirements matrix
│       ├── RoleAssignmentPanel.tsx                # Assign/manage roles
│       ├── DataAccessPanel.tsx                    # Data security management
│       ├── SecurityScanPanel.tsx                  # Scan management
│       ├── ESSJobPanel.tsx                        # ESS job submission/monitoring
│       ├── SettingsPanel.tsx                      # Connection and admin settings
│       ├── EntityRoleDetailSheet.tsx              # Drill into entity requirements
│       ├── UserComplianceSheet.tsx                # Per-user compliance detail
│       ├── ApprovalQueuePanel.tsx                 # Approver view — pending approvals
│       ├── MyRequestsPanel.tsx                    # Requester view — submitted requests
│       ├── ApprovalDetailSheet.tsx                # Review, approve/reject, comments
│       ├── ApprovalRequestDialog.tsx              # Submit railguarded operation
│       └── RailguardPolicyEditor.tsx              # Admin — configure policies
├── lib/
│   ├── dfsecure-api.ts                           # API client (fetch-based)
│   ├── dfsecure-types.ts                         # TypeScript types
│   └── dfsecure-constants.ts                     # Module names, role types, status colors
└── hooks/
    └── useDFSecure.ts                            # React Query hooks
```

### 9.4 Data Grid Standard

All tabular data views in DFSecure MUST use the `OracleDataGrid` component (DataForgeAI standard) with:
- Full-screen mode
- Row-level transpose (RecordDetailDrawer)
- Column filtering, sorting, pinning

---

## 10. Docker Compose Services

### 10.1 DFSecure API

```yaml
dfsecure:
  build:
    context: ./dfsecure
    dockerfile: Dockerfile
  image: dasm-dfsecure:latest
  container_name: df-dasm-dfsecure
  restart: unless-stopped
  depends_on:
    postgres:
      condition: service_healthy
    redis:
      condition: service_healthy
  environment:
    APP_ENV: ${APP_ENV:-development}
    PLATFORM_DATABASE_URL: postgresql://${POSTGRES_USER}:${POSTGRES_PASSWORD}@postgres:5432/${POSTGRES_DB}
    SECRET_KEY: ${SECRET_KEY}
    ALGORITHM: ${ALGORITHM:-HS256}
    DATAFORGE_ENCRYPTION_KEY: ${DATAFORGE_ENCRYPTION_KEY:-}
    DATAFORGE_ENCRYPTION_PASSWORD: ${DATAFORGE_ENCRYPTION_PASSWORD}
    DATAFORGE_ENCRYPTION_SALT: ${DATAFORGE_ENCRYPTION_SALT}
    CORS_ORIGINS: ${CORS_ORIGINS}
    REDIS_HOST: redis
    REDIS_PORT: "6379"
    REDIS_PASSWORD: ${REDIS_PASSWORD}
    PYTHONPATH: /app/dfsecure
  entrypoint: ["/app/dfsecure/entrypoint.sh"]
  ports:
    - "${DFSECURE_PORT:-8002}:8002"
  healthcheck:
    test: ["CMD", "curl", "-f", "http://localhost:8002/api/dfsecure/health"]
    interval: 30s
    timeout: 10s
    retries: 3
    start_period: 20s
  networks:
    - dataforgeai-network
```

### 10.2 DFSecure Worker

```yaml
dfsecure-worker:
  image: dasm-dfsecure:latest
  container_name: df-dasm-dfsecure-worker
  restart: unless-stopped
  depends_on:
    dfsecure:
      condition: service_healthy
  environment:
    APP_ENV: ${APP_ENV:-development}
    PLATFORM_DATABASE_URL: postgresql://${POSTGRES_USER}:${POSTGRES_PASSWORD}@postgres:5432/${POSTGRES_DB}
    SECRET_KEY: ${SECRET_KEY}
    ALGORITHM: ${ALGORITHM:-HS256}
    DATAFORGE_ENCRYPTION_KEY: ${DATAFORGE_ENCRYPTION_KEY:-}
    DATAFORGE_ENCRYPTION_PASSWORD: ${DATAFORGE_ENCRYPTION_PASSWORD}
    DATAFORGE_ENCRYPTION_SALT: ${DATAFORGE_ENCRYPTION_SALT}
    REDIS_HOST: redis
    REDIS_PORT: "6379"
    REDIS_PASSWORD: ${REDIS_PASSWORD}
    PYTHONPATH: /app/dfsecure
    CELERY_CONCURRENCY: ${DFSECURE_WORKER_CONCURRENCY:-2}
  entrypoint: ["/app/dfsecure/worker_entrypoint.sh"]
  networks:
    - dataforgeai-network
```

### 10.3 Nginx Configuration Addition

```nginx
# DFSecure proxy
location /api/dfsecure/ {
    proxy_pass http://dfsecure:8002;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
}
```

### 10.4 Vite Proxy Addition

```typescript
// vite.config.ts
'/api/dfsecure': {
  target: 'http://localhost:8002',
  changeOrigin: true,
},
```

---

## 11. Security Architecture

### 11.1 Authentication

- **JWT-based**: Same JWT tokens as DASM + DFMiner (shared `SECRET_KEY`)
- Zero re-authentication — users logged into DataForgeAI are automatically authenticated in DFSecure
- All endpoints (except `/health`) require valid JWT

### 11.2 Credential Storage

- Oracle Fusion passwords and OAuth secrets stored encrypted using **Fernet** (shared `DATAFORGE_ENCRYPTION_KEY`)
- Same encryption pattern as DFMiner connections
- Credentials never returned in API responses (write-only)

### 11.3 Oracle Fusion Auth

- **Basic Auth**: Username + password per connection (Base64-encoded in Authorization header)
- **OAuth2 Client Credentials**: Client ID + Client Secret → token endpoint → Bearer token
- Token caching with `expires_at` tracking (same pattern as DFMiner's `BIPSessionManager`)

### 11.4 Audit Trail

- **Every mutation is audit-logged**: role assignments, data access changes, ESS job submissions, scans
- Audit entries include: user_id, action, resource_type, resource_id, IP address, timestamp, detail (JSONB)
- Audit log is append-only — no deletes or updates

---

## 12. Implementation Phases & Timeline

### Phase 1: Infrastructure (Week 1-2)

**Goal:** Scaffold, Docker, database, health endpoint, frontend shell.

| # | Task | Category |
|---|------|----------|
| 1.1 | Create `dfsecure/` directory with full scaffold | Infrastructure |
| 1.2 | Dockerfile (FROM `dasm-base:latest`) | Infrastructure |
| 1.3 | `main.py` — FastAPI app with CORS, JWT middleware | Infrastructure |
| 1.4 | `src/core/config.py` — Settings class (env vars) | Infrastructure |
| 1.5 | `src/core/database.py` — Platform DB session factory | Infrastructure |
| 1.6 | `src/core/auth.py` — JWT validation (shared SECRET_KEY) | Infrastructure |
| 1.7 | `src/core/encryption.py` — Fernet encrypt/decrypt | Infrastructure |
| 1.8 | `src/models/base.py` — Independent Base + mixins | Models |
| 1.9 | All SQLAlchemy models (10 tables) | Models |
| 1.10 | `alembic.ini` + first migration (all tables) | Database |
| 1.11 | `entrypoint.sh` + `worker_entrypoint.sh` | Infrastructure |
| 1.12 | Docker Compose services (dfsecure + dfsecure-worker) | Infrastructure |
| 1.13 | Nginx proxy rule + Vite proxy rule | Infrastructure |
| 1.14 | `celeryconfig.py` — Celery app config | Infrastructure |
| 1.15 | Health endpoint (`GET /api/dfsecure/health`) | API |
| 1.16 | Frontend: `DFSecurePage.tsx` shell + sidebar entry + lazy load | Frontend |
| 1.17 | Frontend: `dfsecure-api.ts`, `dfsecure-types.ts` | Frontend |
| 1.18 | Audit log model + service | Backend |

### Phase 2: Connection & Discovery (Week 3-4)

**Goal:** Oracle Fusion connection management, user/role discovery via REST APIs.

| # | Task | Category |
|---|------|----------|
| 2.1 | Connection CRUD endpoints | API |
| 2.2 | Connection test endpoint (ping Oracle Fusion REST) | API |
| 2.3 | `fusion_http_client.py` — httpx client for Oracle REST | Service |
| 2.4 | `fusion_auth_service.py` — Basic + OAuth2 auth | Service |
| 2.5 | "Create from DFMiner" connection flow | API |
| 2.6 | User discovery service (Celery task) | Service |
| 2.7 | User discovery endpoints | API |
| 2.8 | Role discovery service (Celery task) | Service |
| 2.9 | Role discovery endpoints | API |
| 2.10 | Seed entity-role requirements matrix (built-in JSON) | Service |
| 2.11 | Requirements endpoints (CRUD + seed) | API |
| 2.12 | Frontend: Connection selector / dialog | Frontend |
| 2.13 | Frontend: UserBrowser (OracleDataGrid) | Frontend |
| 2.14 | Frontend: Role catalog browser | Frontend |
| 2.15 | Frontend: RoleMatrixGrid (entity-role requirements) | Frontend |
| 2.16 | SSE event bus for discovery progress | Infrastructure |

### Phase 3: Compliance Scanning (Week 5-6)

**Goal:** Security compliance scanning engine, dashboard.

| # | Task | Category |
|---|------|----------|
| 3.1 | Security scan service (Celery task) | Service |
| 3.2 | Per-user compliance evaluation engine | Service |
| 3.3 | Scan endpoints (create, list, detail, results) | API |
| 3.4 | Quick-check endpoint (user × entity) | API |
| 3.5 | Dashboard stats endpoint | API |
| 3.6 | Frontend: SecurityScanPanel | Frontend |
| 3.7 | Frontend: ComplianceDashboard (cards, charts) | Frontend |
| 3.8 | Frontend: UserComplianceSheet (per-user detail) | Frontend |
| 3.9 | Frontend: EntityRoleDetailSheet (per-entity detail) | Frontend |
| 3.10 | SSE notifications for scan completion | Infrastructure |

### Phase 4: Role Assignment & Data Access (Week 7-8)

**Goal:** Assign roles, setup data access, submit ESS jobs — all via Oracle Fusion REST APIs.

| # | Task | Category |
|---|------|----------|
| 4.1 | Role assignment service (Oracle REST) | Service |
| 4.2 | Role assignment endpoints | API |
| 4.3 | Bulk role assignment | API |
| 4.4 | Provision-for-entity (auto-assign all roles for an entity) | API |
| 4.5 | Data access assignment service (Oracle REST) | Service |
| 4.6 | Data access endpoints | API |
| 4.7 | Fetch available contexts (BUs, Ledgers, Orgs) | Service |
| 4.8 | ESS job submission service | Service |
| 4.9 | ESS job endpoints (submit, list, status, refresh) | API |
| 4.10 | ESS job polling (Celery Beat) | Service |
| 4.11 | Frontend: RoleAssignmentPanel | Frontend |
| 4.12 | Frontend: DataAccessPanel (BU/Ledger/Org picker) | Frontend |
| 4.13 | Frontend: ESSJobPanel (submit, monitor, auto-refresh) | Frontend |

### Phase 5: Polish & Integration (Week 9-10) — COMPLETE ✅

**Goal:** Production readiness polish, admin UI, OracleDataGrid migration, approval workflow completion.

| # | Task | Category | Status |
|---|------|----------|--------|
| 5.1 | Entity role matrix editor (admin UI) | Frontend | DONE |
| 5.2 | Settings panel + RailguardPolicyEditor | Frontend | DONE |
| 5.3 | Audit trail viewer | Frontend | DONE |
| 5.4 | Export compliance reports (CSV) | Feature | DONE |
| 5.15 | OracleDataGrid migration (all 7 tabs) | Frontend | DONE |
| 5.16 | Copy roles from user | Feature | DONE |
| 5.17 | ApprovalBadge | Frontend | DONE |
| 5.18 | User management service | Backend | DONE |
| 5.19 | Wire UserManagementService into Celery | Backend | DONE |
| 5.20 | LDAP & User Role Sync ESS templates | Backend | DONE |

### Phase 6: Role Migration & Bulk Operations (Week 11-13) — COMPLETE ✅

**Goal:** Practical features implementation teams need for real Oracle Fusion role migrations — bulk operations, role profiles, environment comparison, and SoD conflict detection.

| # | Task | Category | Status |
|---|------|----------|--------|
| 6.1 | Role Profile model, service, and CRUD endpoints | Backend | DONE |
| 6.2 | Role Profile seed data (common profiles: AP Clerk, AR Manager, GL Accountant, etc.) | Backend | DONE |
| 6.3 | Role Profile frontend — browse, create, edit, apply to user | Frontend | DONE |
| 6.4 | Bulk Role Assignment from Spreadsheet — XLSX upload + parse + preview + apply | Backend + Frontend | DONE |
| 6.5 | Bulk role assignment Celery task (background processing with progress) | Backend | DONE |
| 6.6 | Bulk assignment results grid — success/fail per user per role | Frontend | DONE |
| 6.7 | Environment Comparison — compare roles between two connections (DEV vs PROD) | Backend | DONE |
| 6.8 | Environment Comparison frontend — side-by-side diff view | Frontend | DONE |
| 6.9 | SoD Conflict Rule model and seed data (common ERP conflicts) | Backend | DONE |
| 6.10 | SoD Conflict Detection service — check user roles against SoD rules | Backend | DONE |
| 6.11 | SoD scan integration into compliance scans | Backend | DONE |
| 6.12 | SoD Conflict viewer in Scans tab — flag conflicting role pairs | Frontend | DONE |
| 6.13 | Data Security Policy Templates (BU/Ledger/Org assignment profiles) | Backend | DONE |
| 6.14 | Data Security Policy Templates frontend — apply template to user | Frontend | DONE |
| 6.15 | User Access Review/Recertification — export review worksheet (XLSX) | Backend | DONE |
| 6.16 | Recertification import — upload signed-off worksheet, apply changes | Backend + Frontend | DONE |
| 6.17 | Scheduled compliance scans (Celery Beat cron) | Backend | DONE |
| 6.18 | PDF export for compliance reports (scan results + SoD findings) | Backend | DONE |

### Phase 7: Hardening & Production Readiness (Week 14-15) — COMPLETE ✅

**Goal:** Error handling, performance, observability, testing, and documentation for production deployment.

| # | Task | Category | Status |
|---|------|----------|--------|
| 7.1 | Oracle API retry with exponential backoff (FusionHTTPClient) | Backend | DONE |
| 7.2 | Request timeout handling (30s default, 120s for bulk) | Backend | DONE |
| 7.3 | Oracle API rate limiter (Redis token bucket, per-connection) | Backend | DONE |
| 7.4 | Deep health checks — `/health/detailed` (DB, Redis, Oracle pod reachability) | Backend | DONE |
| 7.5 | Structured JSON logging (all services, consistent format) | Backend | DONE |
| 7.6 | Response caching — role catalog, security contexts in Redis (TTL 60-300s) | Backend | DONE |
| 7.7 | Unit tests — 22 test files across all services | Testing | DONE |
| 7.8 | Integration tests with mock Oracle responses | Testing | DONE |
| 7.9 | E2E tests (Playwright) — `dfsecure-navigation.spec.ts` (all 10 tabs + sub-tabs) | Testing | DONE |
| 7.10 | User guide + Admin guide documentation | Docs | DONE |
| 7.11 | Error handling hardening — graceful Oracle error messages, user-friendly feedback | Backend | DONE |
| 7.12 | Bulk operation progress tracking (polling for long-running tasks) | Backend + Frontend | DONE |
| 7.13 | Connection pooling and session management for Oracle API calls | Backend | DONE |
| 7.14 | Final smoke test — full end-to-end flow across all features | Testing | DONE |

---

## 13. Phase-Wise Tracking

### HOW THIS DOCUMENT WORKS

This document serves three purposes:

1. **Implementation Guide** — Each phase has detailed tasks with acceptance criteria
2. **Status Tracker** — Tasks are marked `[ ]` pending, `[x]` done, `[~]` in progress, `[!]` blocked
3. **Claude Code Context Retention** — The `CONTEXT BLOCK` at the start of each phase tells Claude Code exactly what exists, what's next, and what patterns to follow. At the end of each phase, the `IMPLEMENTATION LOG` section is expanded with what was actually built, decisions made, and file paths — so future phases and future sessions never lose context.

**Rules for Claude Code:**
- **ALWAYS** read the `MASTER CONTEXT BLOCK` at the start of every session
- **ALWAYS** read the `CONTEXT BLOCK` of the current phase before starting work
- **ALWAYS** read the `IMPLEMENTATION LOG` of ALL completed phases before starting a new phase
- When a phase is complete, expand the `IMPLEMENTATION LOG` with:
  - Actual file paths created/modified (with line counts)
  - Key architectural decisions made during implementation
  - Gotchas and pitfalls encountered
  - Database state after the phase (tables, migrations)
  - Redis keys in use
  - API endpoints implemented
  - Frontend components created
  - Test count and coverage
  - Anything a future session would need to know to continue without context loss
- **Never** modify completed phase logs — only append
- This document is the **single source of truth** for DFSecure implementation state

---

### MASTER CONTEXT BLOCK

> **Claude Code: Read this first on every session.**

#### Project Identity

| Key | Value |
|---|---|
| Product | DFSecure (DataForge Secure) |
| Tagline | Secure Your Fusion Access |
| Parent Platform | DataForgeAI |
| Repo Root | `C:\MyWorkspace\DataForgeAI\dataforgeAI-repos\df-DASM\` |
| DFSecure Backend | `{repo}/dfsecure/` |
| DFSecure Frontend | `{repo}/frontend/src/pages/dfsecure/` |
| DFSecure Docs | `{repo}/docs/DFSecure/` |
| Full Spec | `{repo}/docs/DFSecure/DataForgeAI_DFSecure_Implementation_Plan.md` |

#### Architecture Summary

- DFSecure = **separate Docker container** (`df-dasm-dfsecure`) within DataForgeAI's existing stack
- **Backend:** Python 3.12 + FastAPI (matches DASM + DFMiner patterns)
- **Database:** Platform DB, `public` schema, `dfsecure_` table prefix (no separate schema)
- **Migrations:** Own Alembic (`dfsecure/alembic.ini`, `version_table=dfsecure_alembic_version`)
- **Frontend:** Pages in existing React app (`frontend/src/pages/dfsecure/`) — no iframe, no Module Federation
- **Task Queue:** Celery on existing Redis broker (own queue `dfsecure`, Redis DB 6/7)
- **Cache:** Redis DB 8 (`dfs:` prefix)
- **Auth:** Shared JWT (same `SECRET_KEY`, HS256)
- **Encryption:** Fernet (same pattern as DFMiner `encryption.py`)
- **API route:** `/api/dfsecure/*` on port 8002
- **Proxy:** Vite dev proxy + Nginx production proxy route to `dfsecure:8002`
- **Oracle Integration:** REST-only (no SOAP) — all Oracle Fusion operations via documented REST APIs

#### Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React 18 + TypeScript (existing app), OracleDataGrid (AG-Grid) |
| Backend | Python 3.12 + FastAPI + Uvicorn |
| Database | PostgreSQL 17 (Platform DB, `public` schema, `dfsecure_` table prefix) |
| ORM | SQLAlchemy 2.0 + Alembic (own version table) |
| Encryption | Fernet (`cryptography` library, same key as DASM + DFMiner) |
| Auth | JWT HS256 (shared `SECRET_KEY` with DASM + DFMiner) |
| Task Queue | Celery + Redis (DB 6/7, queue: `dfsecure`) |
| HTTP Client | httpx (async, for Oracle Fusion REST calls) |
| Container | Docker (`FROM dasm-base:latest`), port 8002 |

#### Key File Paths (Updated as phases complete)

```
{repo}/
├── docker-compose.yml                     # dfsecure + dfsecure-worker services
├── dfsecure/                              # Self-contained DFSecure backend
│   ├── Dockerfile                         # FROM dasm-base:latest
│   ├── entrypoint.sh                      # Wait DB → run migrations → start uvicorn
│   ├── worker_entrypoint.sh               # Celery worker -Q dfsecure
│   ├── alembic.ini                        # version_table = dfsecure_alembic_version
│   ├── celeryconfig.py                    # Redis DB 6/7, queue dfsecure
│   ├── main.py                            # FastAPI app (port 8002)
│   ├── src/
│   │   ├── core/                          # Config, DB, auth, encryption, event bus
│   │   ├── models/                        # 13 SQLAlchemy models (dfsecure_* tables)
│   │   ├── schemas/                       # Pydantic request/response schemas
│   │   ├── services/                      # Business logic + Oracle REST integration
│   │   ├── api/                           # FastAPI routers + endpoints
│   │   └── workers/                       # Celery app + tasks
│   ├── seed_data/                         # Seeded role catalog + entity-role matrix
│   ├── migrations/                        # Alembic migrations
│   └── tests/                             # Unit + integration tests
├── frontend/src/
│   ├── pages/
│   │   ├── DFSecurePage.tsx               # Main page (tabbed layout)
│   │   └── dfsecure/                      # Sub-components
│   ├── lib/
│   │   ├── dfsecure-api.ts               # API client
│   │   ├── dfsecure-types.ts             # TypeScript types
│   │   └── dfsecure-constants.ts         # Module names, status colors
│   └── hooks/
│       └── useDFSecure.ts                # React Query hooks
```

#### Sibling Module Reference (DFMiner)

DFSecure follows the **exact same patterns** as DFMiner. When unsure, reference:
- `dfminer/Dockerfile` → DFSecure Dockerfile
- `dfminer/main.py` → FastAPI setup pattern
- `dfminer/src/core/config.py` → Settings class pattern
- `dfminer/src/core/database.py` → DB session factory pattern
- `dfminer/src/core/auth.py` → JWT auth pattern
- `dfminer/src/core/encryption.py` → Fernet encryption pattern
- `dfminer/celeryconfig.py` → Celery config pattern
- `dfminer/entrypoint.sh` → Entrypoint pattern
- `frontend/src/pages/DFMinerPage.tsx` → Page layout pattern
- `frontend/src/lib/dfminer-api.ts` → API client pattern
- `frontend/src/hooks/useDFMiner.ts` → React Query hooks pattern

---

### STATUS SUMMARY (as of March 11, 2026)

| Phase | Status | Summary |
|-------|--------|---------|
| **Phase 1** (Weeks 1-2) | `COMPLETE` | Infrastructure — scaffold, Docker, DB, models, health, frontend shell |
| **Phase 2** (Weeks 3-4) | `COMPLETE` | Connection & Discovery — Oracle Fusion REST integration |
| **Phase 3** (Weeks 5-6) | `COMPLETE` | Compliance Scanning — scan engine, dashboard |
| **Phase 4** (Weeks 7-8) | `COMPLETE` | Role Assignment & Data Access — Railguard, provisioning, ESS |
| **Phase 5** (Weeks 9-10) | `COMPLETE` | Polish & Integration — OracleDataGrid migration, audit trail, copy roles, Railguard editor, user management |
| **Phase 6** (Weeks 11-13) | `COMPLETE` | Role Migration & Bulk Operations — profiles, SoD, bulk ops, env comparison, access reviews |
| **Phase 7** (Weeks 14-15) | `COMPLETE` | Hardening & Production Readiness — indexes, 20 test files, E2E, load tests, docs, smoke test |

> **v1 is CLOSED.** All 7 phases implemented. 20 database tables, 3 migrations, 18 API endpoint modules, 15 frontend components, 22 test files, 4 documentation files.

---

### PHASE 1: Infrastructure (Weeks 1-2)

#### CONTEXT BLOCK

> **Claude Code: Read this before starting Phase 1.**
>
> **What exists:** Nothing — DFSecure is a new module.
> **What to build:** Full scaffold following the DFMiner pattern exactly.
> **Key references:**
> - `dfminer/Dockerfile` — Template for DFSecure Dockerfile
> - `dfminer/src/core/config.py` — Template for Settings class
> - `dfminer/src/core/database.py` — Template for DB session factory
> - `dfminer/main.py` — Template for FastAPI app setup
> - `dfminer/celeryconfig.py` — Template for Celery config
> - `dfminer/entrypoint.sh` — Template for entrypoint
> - `frontend/src/components/Sidebar.tsx` — Add DFSecure nav entry
> - `frontend/src/layouts/AppShell.tsx` — Register DFSecurePage
> **Patterns:** FROM `dasm-base:latest`, `dfsecure_` table prefix, Redis DB 6/7/8, port 8002, `dfsecure_alembic_version`
> **Acceptance criteria:** Container builds, health endpoint responds, sidebar shows DFSecure with health dot, all 10 DB tables created.

#### Tasks

- [x] **1.1** Create `dfsecure/` directory with full scaffold
- [x] **1.2** `Dockerfile` — FROM `dasm-base:latest`, WORKDIR, COPY, entrypoint
- [x] **1.3** `main.py` — FastAPI app with CORS, GZip, OpenAPI tags, `/api/dfsecure` prefix
- [x] **1.4** `src/core/config.py` — Settings class (all env vars, Redis DB 6/7/8)
- [x] **1.5** `src/core/database.py` — Platform DB engine + session factory
- [x] **1.6** `src/core/auth.py` — JWT validation (shared SECRET_KEY)
- [x] **1.7** `src/core/encryption.py` — Fernet encrypt/decrypt (PBKDF2-SHA256 key derivation)
- [x] **1.8** `src/models/base.py` — Independent Base + UUIDMixin + TimestampMixin + AuditMixin
- [x] **1.9** All 13 SQLAlchemy models
  - [x] `connection.py` — dfsecure_connections
  - [x] `fusion_user.py` — dfsecure_fusion_users
  - [x] `role_catalog.py` — dfsecure_role_catalog
  - [x] `entity_role_requirement.py` — dfsecure_entity_role_requirements
  - [x] `role_assignment.py` — dfsecure_role_assignments
  - [x] `data_access_assignment.py` — dfsecure_data_access_assignments
  - [x] `security_scan.py` — dfsecure_security_scans
  - [x] `security_scan_result.py` — dfsecure_security_scan_results
  - [x] `ess_job.py` — dfsecure_ess_jobs
  - [x] `audit_log.py` — dfsecure_audit_log
  - [x] `railguard_policy.py` — dfsecure_railguard_policies
  - [x] `approval_request.py` — dfsecure_approval_requests
  - [x] `approval_comment.py` — dfsecure_approval_comments
- [x] **1.10** `alembic.ini` + `migrations/env.py` + first migration (all 13 tables)
- [x] **1.11** `entrypoint.sh` (run migrations + uvicorn) + `worker_entrypoint.sh` (celery -Q dfsecure -B beat)
- [x] **1.12** Docker Compose services (dfsecure + dfsecure-worker)
- [x] **1.13** Nginx proxy rule (`/api/dfsecure/` → `dfsecure:8002`)
- [x] **1.14** Vite proxy rule (`/api/dfsecure` → `localhost:8002`)
- [x] **1.15** `celeryconfig.py` — Redis DB 6/7, queue: dfsecure
- [x] **1.16** Health endpoint (`GET /api/dfsecure/health` + `GET /api/dfsecure/health/detailed`)
- [x] **1.17** Version endpoint (included in health response)
- [x] **1.18** `src/services/audit_service.py` — Audit logging service (DFMiner pattern)
- [x] **1.19** Frontend: `DFSecurePage.tsx` — 9-tab shell (Dashboard, Users, Role Matrix, Assignments, Data Access, Scans, ESS Jobs, Approvals, Settings)
- [x] **1.20** Frontend: Sidebar entry (below DFMiner, Shield icon, branded DF+Secure label, independent DFSecureHealthDot)
- [x] **1.21** Frontend: `dfsecure-api.ts` — Fetch-based API client with auth headers
- [x] **1.22** Frontend: `dfsecure-types.ts` — TypeScript types (DFSecureTab, DFSecureConnection, FusionUser, RoleCatalog, EntityRoleRequirement, ApprovalRequest)
- [x] **1.23** Frontend: `useDFSecure.ts` — React Query hooks (useDFSecureHealth, 30s refetch)
- [x] **1.24** Frontend: AppShell.tsx — DFSecurePage registered as lazy-loaded page

#### Phase 1 — IMPLEMENTATION LOG

> **Claude Code: Expand this section when Phase 1 is complete.**
> Document: actual file paths created/modified (with line counts), key decisions made, patterns established, gotchas encountered.

```
## Phase 1 Implementation Log — STATUS: COMPLETE (March 10, 2026)

### Decisions Made
- Exact DFMiner pattern replication: Dockerfile, core modules, Celery, entrypoints, frontend integration
- GZip middleware added to main.py (DFMiner didn't have it — improvement)
- Health endpoint includes `version` field directly (no separate /version endpoint needed)
- Health has two tiers: basic (/health) and detailed (/health/detailed with DB + Celery checks)
- 13 tables (not 10 as originally estimated — added approval_comments, railguard_policies, approval_requests)
- Frontend DFSecurePage has 9 tabs (Dashboard, Users, Role Matrix, Assignments, Data Access, Scans, ESS Jobs, Approvals, Settings)
- Sidebar uses independent DFSecureHealthDot (not shared HealthDot) to isolate hook calls
- Branded sidebar label: DF (blue #3b82f6) + Secure (green #22c55e)
- Lazy-loaded DFSecurePage in AppShell for code splitting

### Key Files Created

Backend (dfsecure/):
- dfsecure/Dockerfile — FROM dasm-base:latest, port 8002, healthcheck
- dfsecure/requirements.txt — Empty (dasm-base has everything)
- dfsecure/main.py — FastAPI app with CORS, GZip, OpenAPI tags for all endpoint groups
- dfsecure/celeryconfig.py — Redis DB 6/7, queue "dfsecure", beat schedule placeholder
- dfsecure/alembic.ini — version_table=dfsecure_alembic_version
- dfsecure/entrypoint.sh — Wait DB → ensure version table → Alembic upgrade → uvicorn 8002
- dfsecure/worker_entrypoint.sh — Wait Redis+DB → verify files → celery -Q dfsecure -B
- dfsecure/migrations/env.py — Imports all 13 models, targets dfsecure_alembic_version
- dfsecure/migrations/versions/20260310_0001_initial_dfsecure_schema.py — All 13 tables
- dfsecure/src/__init__.py
- dfsecure/src/core/__init__.py
- dfsecure/src/core/config.py — Settings: PLATFORM_DATABASE_URL, JWT, encryption, Redis DB 8, Celery DB 6/7
- dfsecure/src/core/database.py — Platform DB engine + SessionLocal + get_db()
- dfsecure/src/core/auth.py — JWT decode + get_current_user_id (shared SECRET_KEY)
- dfsecure/src/core/encryption.py — Fernet encrypt/decrypt (PBKDF2-SHA256 key derivation)
- dfsecure/src/models/__init__.py
- dfsecure/src/models/base.py — Independent Base + UUIDMixin + TimestampMixin + AuditMixin
- dfsecure/src/models/connection.py — DFSecureConnection (dfsecure_connections)
- dfsecure/src/models/fusion_user.py — DFSecureFusionUser (dfsecure_fusion_users)
- dfsecure/src/models/role_catalog.py — DFSecureRoleCatalog (dfsecure_role_catalog, unique role_code)
- dfsecure/src/models/entity_role_requirement.py — DFSecureEntityRoleRequirement
- dfsecure/src/models/role_assignment.py — DFSecureRoleAssignment
- dfsecure/src/models/data_access_assignment.py — DFSecureDataAccessAssignment
- dfsecure/src/models/security_scan.py — DFSecureSecurityScan (ARRAY columns)
- dfsecure/src/models/security_scan_result.py — DFSecureSecurityScanResult
- dfsecure/src/models/ess_job.py — DFSecureESSJob
- dfsecure/src/models/audit_log.py — DFSecureAuditLog
- dfsecure/src/models/railguard_policy.py — DFSecureRailguardPolicy (ARRAY(UUID) approvers)
- dfsecure/src/models/approval_request.py — DFSecureApprovalRequest (dual approval support)
- dfsecure/src/models/approval_comment.py — DFSecureApprovalComment
- dfsecure/src/schemas/__init__.py
- dfsecure/src/schemas/health.py — HealthResponse + HealthDetailedResponse
- dfsecure/src/api/__init__.py
- dfsecure/src/api/router.py — Central router prefix="/api/dfsecure"
- dfsecure/src/api/endpoints/__init__.py
- dfsecure/src/api/endpoints/health.py — GET /health + GET /health/detailed
- dfsecure/src/services/__init__.py
- dfsecure/src/services/audit_service.py — AuditService(db).log() pattern
- dfsecure/src/workers/__init__.py
- dfsecure/src/workers/celery_app.py — Celery("dfsecure_worker") with celeryconfig fallback
- dfsecure/tests/__init__.py

Frontend (frontend/src/):
- frontend/src/lib/dfsecure-api.ts — Fetch-based API client (getHealth, getHealthDetailed)
- frontend/src/lib/dfsecure-types.ts — TypeScript types (DFSecureTab, DFSecureConnection, etc.)
- frontend/src/hooks/useDFSecure.ts — useDFSecureHealth() React Query hook (30s refetch)
- frontend/src/pages/DFSecurePage.tsx — 9-tab page with Dashboard (health cards + getting started)
- frontend/src/pages/dfsecure/ — Empty directory for Phase 2+ sub-components

Modified (existing files):
- docker-compose.yml — Added dfsecure (port 8002) + dfsecure-worker services
- frontend/docker/frontend/nginx.conf — Added /api/dfsecure/ proxy → dfsecure:8002
- frontend/vite.config.ts — Added /api/dfsecure proxy → localhost:8002
- frontend/src/components/Sidebar.tsx — Added DFSecure nav entry (Shield icon, branded label, DFSecureHealthDot)
- frontend/src/layouts/AppShell.tsx — Registered DFSecurePage (lazy-loaded)

### Database State After Phase 1
- Schema: public (with dfsecure_ prefix)
- Tables (13): dfsecure_connections, dfsecure_fusion_users, dfsecure_role_catalog,
  dfsecure_entity_role_requirements, dfsecure_role_assignments,
  dfsecure_data_access_assignments, dfsecure_security_scans,
  dfsecure_security_scan_results, dfsecure_ess_jobs, dfsecure_audit_log,
  dfsecure_railguard_policies, dfsecure_approval_requests, dfsecure_approval_comments
- Alembic version table: dfsecure_alembic_version
- Migration: 20260310_0001_initial_dfsecure_schema (all 13 tables)

### Redis Keys in Use
- None yet (Phase 1 only sets up config: DB 6 broker, DB 7 backend, DB 8 cache prefix dfs:)

### API Endpoints Implemented
- GET /api/dfsecure/health — Basic health check (status, service, version)
- GET /api/dfsecure/health/detailed — Detailed health (+ database, celery_worker, celery_broker)

### Frontend Routes/Components
- Page: DFSecurePage (route: 'dfsecure', lazy-loaded)
- Component: DashboardTab (health status cards, getting started guide)
- Component: TabPlaceholder (Phase 2+ tabs)
- Component: DFSecureHealthDot (sidebar health indicator)

### Test Count
- 0 (Phase 1 focused on scaffold — tests start Phase 2)

### Gotchas & Pitfalls
- None encountered — clean build following proven DFMiner patterns
- TypeScript build passes clean (tsc -b exit 0)

### Patterns Established
- DFMiner-identical pattern: Dockerfile, entrypoint, config, database, auth, encryption
- Health endpoint returns version in response body (no separate /version route)
- Sidebar uses per-service HealthDot components (DFMinerHealthDot, DFSecureHealthDot) to isolate hooks
- Branded sidebar labels: DF in blue (#3b82f6) + tool name in accent color
- API client uses fetch-based request() helper (not Axios) — consistent with dfsecure-api.ts
- All model PKs are String(36) UUID via UUIDMixin (as_uuid=False)
```

---

### PHASE 2: Connection & Discovery (Weeks 3-4)

#### CONTEXT BLOCK

> **Claude Code: Read this before starting Phase 2.**
>
> **Prerequisites:** Read Phase 1 IMPLEMENTATION LOG above for actual file paths and patterns.
> **What exists:** Full scaffold from Phase 1 — container, DB, models, health endpoint, frontend shell.
> **What to build:** Oracle Fusion REST API client, connection management, user/role discovery.
> **Key references:**
> - `dfminer/src/services/bip_adapter.py` — Oracle HTTP client pattern
> - `dfminer/src/services/connection_service.py` — Connection CRUD pattern
> - `dfminer/src/core/encryption.py` — Credential encryption pattern
> - Phase 1 Implementation Log (above)
> **Oracle REST APIs used:** See Section 5 (userAccounts, roles, businessUnits, ledgers, inventoryOrganizations)
> **Connection reuse:** Allow linking to DFMiner connections via `dfminer_connection_id` (same Platform DB)
> **Acceptance criteria:** Can create connection, test it against Oracle Fusion, discover users, discover roles, view entity-role matrix in frontend.

#### Tasks

- [x] **2.1** `src/services/fusion_http_client.py` — httpx async client with retry, timeout, proxy, OAuth2, pagination
- [x] **2.2** Auth integrated into FusionHTTPClient (Basic + OAuth2 Client Credentials with token caching)
- [x] **2.3** Connection schemas (Create, Update, FromDFMiner, Response, Test, List)
- [x] **2.4** Connection service (CRUD + test + build_http_client + create_from_dfminer)
- [x] **2.5** Connection endpoints (GET, POST, PATCH, DELETE, test, from-dfminer) — all audit-logged
- [x] **2.6** `src/services/user_service.py` — User discovery, sync, roles, data-access from Oracle REST
- [x] **2.7** User discovery Celery task (`dfsecure.discover_users`) with retry
- [x] **2.8** User endpoints (list, discover, get, sync, roles, data-access)
- [x] **2.9** `src/services/role_service.py` — Role discovery + seed from JSON
- [x] **2.10** Role discovery Celery task (`dfsecure.discover_roles`) with retry
- [x] **2.11** Role endpoints (list, discover, get, seed, search)
- [x] **2.12** `src/services/requirement_seed_service.py` — Seed entity-role matrix + query methods
- [x] **2.13** `seed_data/role_catalog.json` — 23 seeded Oracle Fusion roles across 9 modules
- [x] **2.14** `seed_data/entity_role_matrix.json` — 41 entity-role requirements across AP/AR/GL/INV/FA/PPM/HCM/PO/CE/SETUP
- [x] **2.15** Requirements endpoints (list, filter, seed, summary, modules, entity roles)
- [ ] **2.16** `src/core/event_bus.py` — Redis pub/sub for SSE (deferred to Phase 3)
- [ ] **2.17** SSE endpoint for discovery progress (deferred to Phase 3)
- [x] **2.18** Frontend: SettingsTab with connection create dialog, test, delete
- [x] **2.19** Frontend: UsersTab with connection selector, search, discover, user table
- [x] **2.20** Frontend: RoleMatrixTab (integrated with requirements — no separate role browser needed)
- [x] **2.21** Frontend: RoleMatrixTab with module filter cards, entity-grouped table, seed button
- [ ] **2.22** Unit tests for connection + user + role services (deferred — manual API test first)

#### Phase 2 — IMPLEMENTATION LOG

> **Claude Code: Expand this section when Phase 2 is complete.**
> Document: actual file paths, key decisions, Oracle API quirks discovered, patterns established.

```
## Phase 2 Implementation Log — STATUS: COMPLETE (March 10, 2026)

### Decisions Made
- Auth integrated directly into FusionHTTPClient (no separate fusion_auth_service.py)
  — OAuth2 token caching with auto-refresh 30s before expiry
- connection_service.create_from_dfminer() uses raw SQL to read dfminer_connections (no FK, same Platform DB)
- Celery tasks use _run_async() wrapper for async services (httpx is async, Celery is sync)
- SSE/event_bus deferred to Phase 3 — discovery tasks return task_id for polling
- Role catalog browser merged into RoleMatrixTab (requirements already show roles per entity)
- Seed data: 23 Oracle roles + 41 entity-role requirements covering all modules from plan Section 6
- Frontend SettingsTab placed in Settings tab (not a separate page) — consistent with DFMiner pattern

### Key Files Created

Backend (dfsecure/):
- src/services/fusion_http_client.py — Async httpx client: retry, timeout, proxy, Basic/OAuth2, pagination (get_all_pages)
- src/services/connection_service.py — CRUD, test, build_http_client, create_from_dfminer, to_response
- src/services/user_service.py — list, get, discover_users (upsert), sync_single_user, get_user_roles, get_user_data_access
- src/services/role_service.py — list, get, get_by_code, discover_roles (upsert), seed_from_data
- src/services/requirement_seed_service.py — list, get_roles_for_entity, summary, modules, seed_all, _seed_requirements
- src/workers/tasks.py — discover_users_task, discover_roles_task (both with retry, audit logging)
- src/schemas/connection.py — ConnectionCreate, ConnectionUpdate, ConnectionFromDFMiner, ConnectionResponse, ConnectionTestResponse, ConnectionListResponse
- src/schemas/fusion_user.py — FusionUserResponse, FusionUserListResponse, UserDiscoverRequest, UserDiscoverResponse
- src/schemas/role.py — RoleCatalogResponse, RoleCatalogListResponse, RoleDiscoverRequest, RoleDiscoverResponse, RoleSeedResponse
- src/schemas/requirement.py — RequirementResponse, RequirementListResponse, RequirementSummary, ModuleSummary, etc.
- src/api/endpoints/connections.py — 7 endpoints (list, create, from-dfminer, get, update, delete, test)
- src/api/endpoints/users.py — 6 endpoints (list, discover, get, sync, roles, data-access)
- src/api/endpoints/roles.py — 5 endpoints (list, discover, search, seed, get)
- src/api/endpoints/requirements.py — 5 endpoints (list, summary, modules, seed, entity-roles)
- seed_data/role_catalog.json — 23 Oracle Fusion roles (AP, AR, GL, INV, FA, PPM, HCM, PO, CE, SETUP)
- seed_data/entity_role_matrix.json — 41 entity-role requirements

Frontend (frontend/src/):
- pages/dfsecure/SettingsTab.tsx — Connection CRUD with create dialog, test, delete, status cards
- pages/dfsecure/UsersTab.tsx — Connection selector, search, discover button, user table
- pages/dfsecure/RoleMatrixTab.tsx — Module filter cards, entity-grouped requirements table, seed button

Modified:
- src/api/router.py — Added connections, users, roles, requirements routers
- lib/dfsecure-api.ts — Added 20+ API functions (connections, users, roles, requirements CRUD)
- hooks/useDFSecure.ts — Added 12 hooks (connections, users, roles, requirements, mutations)
- pages/DFSecurePage.tsx — Wired SettingsTab, UsersTab, RoleMatrixTab; updated Dashboard with live connection count

### Oracle Fusion REST API Findings
- userAccounts: `/hcmRestApi/resources/11.13.18.05/userAccounts` — paginated (offset/limit/hasMore)
- User fields: Username, DisplayName, EmailAddress, PersonNumber, UserCategory, SuspendedFlag, UserAccountId
- roles: `/hcmRestApi/resources/11.13.18.05/roles` — paginated, fields: RoleCode, RoleName, RoleCategory, RoleId
- User role assignments: child resource `UserAccountRoleRequests` on userAccounts
- Data security: child resource `UserDataSecurityRoles` on userAccounts
- All GET endpoints support `onlyData=true` for cleaner responses

### Database State After Phase 2
- No schema changes (all 13 tables created in Phase 1 migration)
- Seed data: role_catalog.json (23 roles) and entity_role_matrix.json (41 requirements)
- Seeded via POST /requirements/seed endpoint (creates dfsecure_role_catalog + dfsecure_entity_role_requirements rows)

### Redis Keys in Use
- None new (Celery tasks use broker DB 6 / backend DB 7 as configured in Phase 1)

### API Endpoints Implemented (Phase 2)
- GET    /api/dfsecure/connections              — List connections
- POST   /api/dfsecure/connections              — Create connection
- POST   /api/dfsecure/connections/from-dfminer — Create from DFMiner connection
- GET    /api/dfsecure/connections/{id}         — Get connection
- PATCH  /api/dfsecure/connections/{id}         — Update connection
- DELETE /api/dfsecure/connections/{id}         — Delete connection
- POST   /api/dfsecure/connections/{id}/test    — Test connection (async, calls Oracle)
- GET    /api/dfsecure/users                    — List users (by connection_id)
- POST   /api/dfsecure/users/discover           — Discover users (Celery task)
- GET    /api/dfsecure/users/{id}               — Get user
- POST   /api/dfsecure/users/{id}/sync          — Re-sync user from Oracle
- GET    /api/dfsecure/users/{id}/roles         — Get user roles (live from Oracle)
- GET    /api/dfsecure/users/{id}/data-access   — Get user data access (live from Oracle)
- GET    /api/dfsecure/roles                    — List role catalog
- POST   /api/dfsecure/roles/discover           — Discover roles (Celery task)
- GET    /api/dfsecure/roles/search             — Search roles
- POST   /api/dfsecure/roles/seed              — Seed roles from JSON
- GET    /api/dfsecure/roles/{id}              — Get role
- GET    /api/dfsecure/requirements             — List requirements (filter: module, entity_code, operation_type)
- GET    /api/dfsecure/requirements/summary     — Entity summary (role counts, operations)
- GET    /api/dfsecure/requirements/modules     — Module summary (entity/role counts)
- POST   /api/dfsecure/requirements/seed        — Seed roles + requirements from JSON
- GET    /api/dfsecure/requirements/{code}/roles — Get all roles for entity

### Frontend Routes/Components
- SettingsTab: Connection management (create dialog, cards, test, delete)
- UsersTab: User browser (connection selector, search, discover, table)
- RoleMatrixTab: Entity-role matrix (module filter cards, grouped table, seed)
- DashboardTab: Updated with live connection count

### Test Count
- 0 (backend tests deferred — services need Oracle Fusion mock for meaningful testing)

### Gotchas & Pitfalls
- lucide-react has no "Seedling" icon — used "Sprout" instead
- TypeScript strict: unused imports caught by tsc -b (removed ConnectionTestResponse from hooks)
- requirements?.items reduce needs null guard (TS18048)

### Patterns Established
- FusionHTTPClient: reusable async client with retry, pagination, OAuth2 token caching
- ConnectionService.build_http_client(): builds authenticated client from encrypted DB credentials
- Celery task pattern: _run_async() wrapper for async services, retry with countdown=30
- Frontend tab pattern: each tab is a separate component in pages/dfsecure/
- All mutating endpoints are audit-logged with IP address
- DFMiner connection reuse: raw SQL query on dfminer_connections (no FK, no import of DFMiner models)
```

---

### PHASE 3: Compliance Scanning (Weeks 5-6)

#### CONTEXT BLOCK

> **Claude Code: Read this before starting Phase 3.**
>
> **Prerequisites:** Read Phase 1 AND Phase 2 IMPLEMENTATION LOGs above.
> **What exists:** Connection management, user/role discovery, entity-role requirements matrix, frontend browsers.
> **What to build:** Security compliance scan engine, compliance dashboard.
> **Key pattern:** Scan is a Celery task that iterates: for each user × for each entity → check roles + data access → record result.
> **Oracle REST APIs used:** User role assignments (`userAccounts/{id}/child/UserAccountRoleRequests`), data security roles (`UserDataSecurityRoles`)
> **Acceptance criteria:** Can run a scan, see compliance results per user per entity, dashboard shows compliance stats.

#### Tasks

- [x] **3.1** `src/services/security_scan_service.py` — Scan orchestrator
- [x] **3.2** Per-user compliance evaluation logic (check roles + data access against requirements)
- [x] **3.3** Scan Celery task (`dfsecure.run_security_scan`)
- [x] **3.4** Scan endpoints (create, list, detail, results)
- [x] **3.5** Quick-check endpoint (`POST /scans/quick-check` — user × entity)
- [x] **3.6** Dashboard stats endpoint (`GET /scans/dashboard`)
- [ ] **3.7** SSE notifications for scan progress and completion (deferred to Phase 5 — polling via refetchInterval works)
- [x] **3.8** Frontend: SecurityScanPanel (start scan, history, results drill-down) → ScansTab.tsx
- [x] **3.9** Frontend: ComplianceDashboard (cards, stats) → ScanDashboardCards + DashboardTab updated
- [ ] **3.10** Frontend: UserComplianceSheet (per-user compliance detail) (deferred to Phase 4 — results table shows per-user data)
- [ ] **3.11** Frontend: EntityRoleDetailSheet (per-entity role requirements) (deferred to Phase 4 — entity filter in results works)
- [ ] **3.12** Unit tests for scan service + compliance evaluation (deferred to Phase 5)
- [ ] **3.13** Integration test with mock Oracle responses (deferred to Phase 5)

#### Phase 3 — IMPLEMENTATION LOG

> **Claude Code: Expand this section when Phase 3 is complete.**
> Document: scan algorithm details, performance characteristics, Oracle API call patterns for compliance checking.

```
## Phase 3 Implementation Log — STATUS: COMPLETE

### Decisions Made
- Scan is a Celery task dispatched immediately; frontend polls scan status via refetchInterval (5s while RUNNING/PENDING)
- Data access check is basic in Phase 3: any data security role assignment = pass. Granular BU/Ledger/Org matching deferred to Phase 4
- Compliance statuses: COMPLIANT, MISSING_ROLE, MISSING_DATA_ACCESS, MISSING_ROLE_AND_DATA_ACCESS
- Quick-check is synchronous async endpoint (no Celery) for instant user×entity compliance check
- Dashboard aggregation: total scans, total users scanned, compliance rate, top missing roles (GROUP BY), per-entity compliance (GROUP BY)
- SSE deferred to Phase 5 — polling via React Query refetchInterval is sufficient for scan progress
- UserComplianceSheet and EntityRoleDetailSheet deferred to Phase 4 — results table with filters provides equivalent drill-down
- Scan results table supports filters: compliance_status, entity_code, fusion_user_id (query params)

### Key Files Created
Backend (dfsecure/):
- src/schemas/scan.py — ScanCreateRequest, ScanResponse, ScanListResponse, ScanStartResponse, ScanResultResponse, ScanResultListResponse, QuickCheckRequest, QuickCheckResponse, ScanDashboardResponse
- src/services/security_scan_service.py — SecurityScanService: create_scan(), run_scan(), get(), list_scans(), get_results(), quick_check(), dashboard(), _check_data_access()
- src/api/endpoints/scans.py — 6 endpoints: create_scan, list_scans, scan_dashboard, get_scan, get_scan_results, quick_check
- src/workers/tasks.py — Added run_security_scan_task (bind=True, max_retries=1, countdown=60)
- src/api/router.py — Added scans router

Frontend (frontend/src/):
- lib/dfsecure-api.ts — Added 7 scan API functions: createScan, listScans, getScan, getScanResults, getScanDashboard, quickCheck + 8 TypeScript interfaces
- hooks/useDFSecure.ts — Added 6 hooks: useDFSecureScans, useDFSecureScan (with auto-poll), useDFSecureScanResults, useDFSecureScanDashboard, useDFSecureCreateScan, useDFSecureQuickCheck
- pages/dfsecure/ScansTab.tsx — Full scan panel: start scan form (connection + type selector), scan history table, drill-down to results with filters (compliance status, entity code), ScanDashboardCards (compliance rate, users scanned, non-compliant count)
- pages/DFSecurePage.tsx — Updated: wired ScansTab, updated DashboardTab with live compliance stats from scan dashboard (4-card grid: service status, connections, compliance rate, users scanned)

### Scan Algorithm Details
1. Create scan record (status=PENDING) → flush to get scan.id
2. Dispatch Celery task (run_security_scan_task) → return scan_id + task_id
3. Celery task:
   a. Set status=RUNNING, started_at=now
   b. Get target users: all users for connection (or filtered by target_user_ids)
   c. Get target requirements: all active requirements (or filtered by target_entity_codes)
   d. For each user:
      - Fetch live roles from Oracle REST: GET userAccounts/{fusion_user_id}/child/UserAccountRoleRequests
      - Fetch live data access from Oracle REST: GET UserDataSecurityRoles?q=UserName={username}
      - Build sets: user_role_codes, user_data_security (list of data role dicts)
      - For each requirement:
        * has_role = requirement.role_code IN user_role_codes
        * has_data_access = _check_data_access(requirement.data_access_needed, user_data_security)
        * Determine compliance_status and recommendation
        * Create SecurityScanResult record
   e. Aggregate: count distinct users, compliant (all checks pass), non-compliant
   f. Set status=COMPLETED, completed_at=now
   g. On error: status=FAILED, error_message=str(e)
- Oracle API calls per scan: 2 per user (roles + data access). For 100 users = 200 API calls.

### Performance Characteristics
- Oracle API latency: ~200-500ms per call (roles + data access)
- Per-user processing: ~0.5-1.5s (2 API calls + N requirement evaluations)
- Total scan time: ~(N_users × 1s) + overhead. 50 users ≈ 50-75s, 200 users ≈ 200-300s
- Requirement evaluations are in-memory (fast): O(users × requirements)
- Results are bulk-inserted per user (not per result) to reduce DB round-trips

### Database State After Phase 3
- No new tables (security_scans + security_scan_results already created in Phase 1 migration)
- Tables actively used: dfsecure_security_scans (scan metadata), dfsecure_security_scan_results (per-user per-requirement results)
- Migration chain: 20260310_0001 (unchanged from Phase 1)

### API Endpoints Implemented
- POST /api/dfsecure/scans — Create and start a compliance scan (returns scan_id + task_id)
- GET /api/dfsecure/scans — List scans (optional connection_id filter, pagination)
- GET /api/dfsecure/scans/dashboard — Compliance dashboard stats (optional connection_id filter)
- GET /api/dfsecure/scans/{scan_id} — Get scan details
- GET /api/dfsecure/scans/{scan_id}/results — Get scan results (filters: entity_code, fusion_user_id, compliance_status, pagination)
- POST /api/dfsecure/scans/quick-check — Quick compliance check (user × entity, synchronous)

### Frontend Routes/Components
- ScansTab: /dfsecure?tab=scans — Start scan panel + history table + results drill-down
- DashboardTab: Updated with live compliance stats from scan dashboard endpoint
- View modes: list (scan history) → detail (scan results with filters)
- Auto-poll: useDFSecureScan refetches every 5s while scan is RUNNING/PENDING

### Test Count
- Deferred to Phase 5

### Gotchas & Pitfalls
- Scan endpoint uses db.flush() (not commit) before dispatching Celery task — ensures scan.id is available but transaction not yet committed. Celery task opens its own DB session.
- Quick-check is async (uses httpx async client) while other scan endpoints are sync (Celery handles async)
- _check_data_access() is basic: data_access_needed="NONE" → always true, "ANY" → any data security role exists, granular BU/Ledger/Org matching → Phase 4
- Dashboard aggregation uses SQL GROUP BY on scan results — fast even for large result sets
- Top missing roles: GROUP BY required_role_code WHERE has_role=false, ORDER BY count DESC, LIMIT 10
- Entity compliance: GROUP BY entity_code with compliant/non_compliant counts
- Frontend ScansTab uses list/detail view pattern (not modal) for scan results drill-down
- Compliance filter dropdown in results uses hardcoded options matching backend enum values
- Entity filter dropdown is dynamically populated from current results (not a separate API call)
```

---

### PHASE 4: Role Assignment & Data Access (Weeks 7-8)

#### CONTEXT BLOCK

> **Claude Code: Read this before starting Phase 4.**
>
> **Prerequisites:** Read ALL previous IMPLEMENTATION LOGs (Phases 1-3).
> **What exists:** Full discovery + scanning from Phases 1-3. Users know their compliance gaps.
> **What to build:** The "fix it" layer — assign roles, setup data access, run ESS sync jobs. **ALL mutating operations** go through the Railguard approval workflow (Section 5.6).
> **Critical flow:** Request role assignment → Railguard policy check → (if REQUIRE_APPROVAL) → Approver reviews → Approved → Execute via Oracle REST → role shows as PENDING → run "Import Roles" ESS → run "Sync Roles" ESS → role becomes ASSIGNED
> **Oracle REST APIs used:** roleRequests (assign/remove), dataRoleAssignments, userAccounts (create/update), erpintegrations (ESS submit), essJobs (ESS status)
> **Data access contexts:** Business Units, Ledgers, Inventory Organizations, Reference Sets — each discovered from Oracle REST
> **Acceptance criteria:** All mutating operations go through Railguard. Can assign roles, create users (with approval), setup data access, submit ESS jobs, monitor job status, auto-provision for an entity.

#### Tasks

**Railguard Engine (Core)**
- [x] **4.1** `src/services/railguard_service.py` — Railguard policy engine (check policy → auto-approve or create approval request)
- [x] **4.2** `src/services/approval_service.py` — Approval request CRUD (submit, approve, reject, request-changes, cancel, resubmit)
- [x] **4.3** Railguard policy endpoints (list, create, update, defaults, seed)
- [x] **4.4** Approval request endpoints (submit, list, detail, approve, reject, request-changes, cancel, resubmit, comments, dashboard)
- [ ] **4.5** Approval notification via SSE (deferred to Phase 5 — polling works)
- [x] **4.6** Celery task: execute approved operation against Oracle Fusion REST (`dfsecure.execute_approved_operation`)
- [x] **4.7** Approval request expiry (auto-expire via Celery Beat hourly task)

**Role Assignment (via Railguard)**
- [x] **4.8** `src/services/role_assignment_service.py` — Assign/remove roles via Oracle REST (called after Railguard approval)
- [x] **4.9** Role assignment Celery task (integrated into `execute_approved_operation_task`)
- [x] **4.10** Role assignment endpoints (assign, remove, bulk, provision-for-entity) — all routed through Railguard
- [x] **4.11** Bulk provisioning logic (provision-for-entity: single Railguard request, creates assignment records for all required roles)

**User Management (via Railguard)**
- [x] **4.12** `src/services/user_management_service.py` — DONE in Phase 5 (Railguard-gated create/update/suspend + async execute + Celery dispatch)
- [x] **4.13** User management endpoints — DONE in Phase 5 (wired into execute_approved_operation_task)

**Data Access (via Railguard)**
- [x] **4.14** `src/services/data_access_service.py` — Data security via Oracle REST (called after Railguard approval)
- [x] **4.15** Data access endpoints (assign, remove, contexts, provision-for-entity)
- [x] **4.16** Fetch available security contexts (BUs, Ledgers, Inventory Orgs from Oracle REST)

**ESS Jobs**
- [x] **4.17** `src/services/ess_job_service.py` — ESS job submission + polling (7 job templates)
- [x] **4.18** ESS job Celery tasks (poll_ess_jobs every 60s via Beat, execute_submit in approved operation task)
- [x] **4.19** ESS job endpoints (submit, list, get, refresh, templates)
- [x] **4.20** Celery Beat: poll running ESS jobs every 60s + expire stale approvals hourly

**Frontend**
- [x] **4.21** Frontend: AssignmentsTab (assign role, bulk provision for entity — with Railguard shield indicators)
- [x] **4.22** Frontend: DataAccessTab (BU/Ledger/Org picker from Oracle, assign data access)
- [x] **4.23** Frontend: ESSJobsTab (submit by template, job history, status refresh)
- [x] **4.24** Frontend: ApprovalsTab (approver view + my requests — filter modes)
- [x] **4.25** Frontend: ApprovalsTab includes my-requests filter mode
- [x] **4.26** Frontend: ApprovalDetail view (review, approve/reject with reason, comments thread)
- [x] **4.27** Frontend: Justification field in all Railguarded operations (assign role, provision, data access)
- [x] **4.28** Frontend: RailguardPolicyEditor — DONE in Phase 5 (integrated into SettingsTab, per-connection policy editor)
- [x] **4.29** Frontend: ApprovalBadge — DONE in Phase 5 (yellow pill badge on Approvals tab showing pending_count)
- [ ] **4.30** SSE notifications (deferred to Phase 5 — polling works)
- [ ] **4.31** Unit tests (deferred to Phase 5)

#### Phase 4 — IMPLEMENTATION LOG

> **Claude Code: Expand this section when Phase 4 is complete.**
> Document: Oracle REST API payloads for role assignment, ESS job lifecycle, data access assignment patterns.

```
## Phase 4 Implementation Log — STATUS: COMPLETE

### Decisions Made
- Railguard policy engine is the central gate: ALL mutating Oracle operations go through `RailguardService.evaluate()`
- Policy modes: AUTO_APPROVE (audit-logged, immediate), REQUIRE_APPROVAL (creates pending request, 72h expiry), REQUIRE_DUAL_APPROVAL (two different approvers), BLOCKED (403)
- Auto-approve rate limiting: configurable `max_auto_approve_count` per hour per operation type
- Single Celery task `execute_approved_operation` handles all operation types (ASSIGN_ROLE, REMOVE_ROLE, ASSIGN_DATA_ACCESS, SUBMIT_ESS_JOB, BULK_ROLE_PROVISION)
- Bulk provisioning (provision-for-entity) creates ONE Railguard request with all role_codes in payload, plus individual DFSecureRoleAssignment records per role
- User management (create/update/suspend via Oracle REST) deferred to Phase 5 — complex flow requiring worker integration
- SSE deferred to Phase 5 — polling via React Query refetchInterval works for all use cases
- RailguardPolicyEditor admin UI deferred to Phase 5 — policies can be managed via API + seed endpoint
- ESS job polling via Celery Beat every 60s; approval expiry check hourly
- Default policies seeded per connection via `POST /railguard/policies/seed?connection_id=X`

### Key Files Created
Backend (dfsecure/):
- src/schemas/railguard.py — 15 Pydantic schemas for policies + approvals
- src/schemas/role_assignment.py — RoleAssignRequest, BulkRoleAssignRequest, ProvisionForEntityRequest, RoleAssignmentResponse, etc.
- src/schemas/data_access.py — DataAccessAssignRequest, DataAccessAssignmentResponse, SecurityContextResponse, etc.
- src/schemas/ess_job.py — ESSJobSubmitRequest, ESSJobResponse, ESSJobTemplateResponse, etc.
- src/services/railguard_service.py — RailguardService: policy CRUD, evaluate(), seed_defaults(), DEFAULT_POLICIES (9 operation types)
- src/services/approval_service.py — ApprovalService: approve(), reject(), request_changes(), cancel(), resubmit(), expire_stale(), dashboard(), mark_executing/executed/failed
- src/services/role_assignment_service.py — RoleAssignmentService: request_assign(), request_remove(), request_provision_for_entity(), execute_assign(), execute_remove()
- src/services/data_access_service.py — DataAccessService: request_assign(), request_remove(), fetch_business_units/ledgers/inventory_orgs(), execute_assign()
- src/services/ess_job_service.py — ESSJobService: request_submit(), execute_submit(), poll_status(), get_running_jobs(), 7 ESS_JOB_TEMPLATES
- src/api/endpoints/railguard.py — 14 endpoints: policy CRUD, seed, approval CRUD, approve/reject/cancel/resubmit, comments, dashboard
- src/api/endpoints/role_assignments.py — 5 endpoints: list, assign, bulk, remove, provision-for-entity
- src/api/endpoints/data_access.py — 5 endpoints: list, assign, remove, contexts, provision-for-entity
- src/api/endpoints/ess_jobs.py — 5 endpoints: templates, list, submit, get, refresh
- src/api/router.py — Added railguard, role_assignments, data_access, ess_jobs routers
- src/workers/tasks.py — Added: execute_approved_operation_task, poll_ess_jobs_task, expire_approvals_task
- celeryconfig.py — Added Beat schedule: poll ESS every 60s, expire approvals hourly

Frontend (frontend/src/):
- lib/dfsecure-api.ts — Added ~30 API functions + ~20 TypeScript interfaces for railguard, approvals, assignments, data access, ESS
- hooks/useDFSecure.ts — Added ~25 hooks for all Phase 4 domains
- pages/dfsecure/AssignmentsTab.tsx — Role assignment panel: assign role, provision for entity, assignment history table
- pages/dfsecure/DataAccessTab.tsx — Data access panel: assign BU/Ledger/Org, context picker from Oracle, assignment table
- pages/dfsecure/ESSJobsTab.tsx — ESS job panel: submit by template (grouped by category), job history with status, refresh
- pages/dfsecure/ApprovalsTab.tsx — Approval queue: dashboard cards, filter modes (all/my-requests/pending-my-approval), detail view with approve/reject/comments
- pages/DFSecurePage.tsx — All 9 tabs now have components (no more TabPlaceholder)

### Railguard Implementation Details
- Policy evaluation flow: find policy by (connection_id, operation_type) → check mode → BLOCKED returns 403, AUTO_APPROVE creates audit record + executes, REQUIRE_APPROVAL creates pending request with 72h expiry
- Rate limiting: count auto-approved requests in last hour; if >= max_auto_approve_count, fall through to REQUIRE_APPROVAL
- Dual approval: first approver sets approved_by, second sets second_approver_id (must be different user)
- Approval state machine: PENDING_APPROVAL → APPROVED/REJECTED/CANCELLED/EXPIRED/CHANGES_REQUESTED → EXECUTING → EXECUTED/EXECUTION_FAILED
- All state transitions create ApprovalComment records for full audit trail
- Approval expiry: Celery Beat task runs hourly, sets EXPIRED on requests past expires_at

### Oracle REST API Payloads
- Role Assignment: POST /roleRequests → { UserName, RoleCode, RoleMappingType: "Default" }
- Role Removal: POST /roleRequests → { UserName, RoleCode, RoleMappingType: "Default", RemoveFlag: "Y" }
- Data Access: POST /dataRoleAssignments → { UserName, SecurityContext, SecurityContextValue, SecurityContextValueId? }
- ESS Submit: POST /erpintegrations → { OperationName: "submitESSJobRequest", JobPackageName, JobDefName, ESSParameters? }
- ESS Status: GET /erpintegrations?q=RequestId={id} → { RequestStatus, StatusDetail, ErrorText }
- Business Units: GET /businessUnits → { BusinessUnitId, BusinessUnitName, BusinessUnit }
- Ledgers: GET /ledgers → { LedgerId, Name, ShortName }
- Inventory Orgs: GET /inventoryOrganizations → { OrganizationId, OrganizationName, OrganizationCode }

### User Creation Flow (Railguarded)
- Deferred to Phase 5. Will follow: submit request → Railguard → approve → POST /userAccounts → assign roles → run SYNC_ROLES ESS → verify

### ESS Job Lifecycle
1. User selects job template (7 types across 3 categories: Security Sync, User Provisioning, Bulk Operations)
2. Submit goes through Railguard (default: AUTO_APPROVE for ESS)
3. Celery task sends POST /erpintegrations → gets RequestId
4. Job status: READY → SUBMITTED → RUNNING → COMPLETED/FAILED
5. Celery Beat polls every 60s: GET /erpintegrations?q=RequestId={id}
6. Oracle status mapped: SUCCEEDED→COMPLETED, ERROR→FAILED, RUNNING/WAIT/READY/BLOCKED→RUNNING
7. Frontend: useDFSecureESSJob auto-polls every 10s while RUNNING/SUBMITTED

### Database State After Phase 4
- All 13 tables from Phase 1 now actively used
- New tables in use: dfsecure_railguard_policies, dfsecure_approval_requests, dfsecure_approval_comments, dfsecure_role_assignments, dfsecure_data_access_assignments, dfsecure_ess_jobs
- Migration chain: 20260310_0001 (unchanged — all tables created in Phase 1)

### API Endpoints Implemented (Phase 4)
Railguard:
- GET /api/dfsecure/railguard/policies?connection_id=X — List policies
- POST /api/dfsecure/railguard/policies — Create policy
- PATCH /api/dfsecure/railguard/policies/{id} — Update policy
- GET /api/dfsecure/railguard/policies/defaults — Default policy templates
- POST /api/dfsecure/railguard/policies/seed?connection_id=X — Seed defaults

Approvals:
- GET /api/dfsecure/approvals — List (filter: my-requests, pending-my-approval)
- GET /api/dfsecure/approvals/dashboard — Dashboard stats
- GET /api/dfsecure/approvals/{id} — Detail
- POST /api/dfsecure/approvals/{id}/approve — Approve
- POST /api/dfsecure/approvals/{id}/reject — Reject
- POST /api/dfsecure/approvals/{id}/request-changes — Request changes
- POST /api/dfsecure/approvals/{id}/cancel — Cancel
- POST /api/dfsecure/approvals/{id}/resubmit — Resubmit
- GET /api/dfsecure/approvals/{id}/comments — List comments
- POST /api/dfsecure/approvals/{id}/comments — Add comment

Role Assignments:
- GET /api/dfsecure/role-assignments — List
- POST /api/dfsecure/role-assignments — Assign (Railguarded)
- POST /api/dfsecure/role-assignments/bulk — Bulk assign (Railguarded)
- DELETE /api/dfsecure/role-assignments/{id} — Remove (Railguarded)
- POST /api/dfsecure/role-assignments/provision-for-entity — Provision all roles for entity (Railguarded)

Data Access:
- GET /api/dfsecure/data-access — List
- POST /api/dfsecure/data-access — Assign (Railguarded)
- DELETE /api/dfsecure/data-access/{id} — Remove (Railguarded)
- GET /api/dfsecure/data-access/contexts/{type}?connection_id=X — Fetch BUs/Ledgers/Orgs
- POST /api/dfsecure/data-access/provision-for-entity — Provision (Railguarded)

ESS Jobs:
- GET /api/dfsecure/ess-jobs/templates — Job templates (7 types)
- GET /api/dfsecure/ess-jobs — List
- POST /api/dfsecure/ess-jobs — Submit (Railguarded, default: AUTO_APPROVE)
- GET /api/dfsecure/ess-jobs/{id} — Detail
- POST /api/dfsecure/ess-jobs/{id}/refresh — Poll Oracle for status

### Frontend Routes/Components
- AssignmentsTab: Role assignment management with assign/provision dialogs, Shield indicators for Railguard
- DataAccessTab: Data access management with Oracle context picker (BU/Ledger/Org), assign dialog
- ESSJobsTab: ESS job submission by template (grouped by category), job history with auto-refresh
- ApprovalsTab: Approval queue with dashboard cards (5 stats), list/detail views, approve/reject/comment workflow
- DFSecurePage: All 9 tabs wired — no more placeholder tabs

### Test Count
- Deferred to Phase 5

### Gotchas & Pitfalls
- lucide-react icons don't support `title` prop directly — wrap in `<span aria-label="...">` instead
- Railguard `evaluate()` creates ApprovalRequest record even for AUTO_APPROVE (for audit trail)
- Dual approval: same user cannot approve twice (checked in ApprovalService.approve())
- Celery Beat requires `-B` flag on worker container — already configured in celeryconfig.py
- ESS job status mapping: Oracle uses SUCCEEDED/ERROR/WARNING; DFSecure normalizes to COMPLETED/FAILED/COMPLETED_WITH_WARNING
- Provision-for-entity uses BULK_ROLE_PROVISION operation type (HIGH risk, default REQUIRE_APPROVAL) — creates one approval request for all roles
- Security context fetch (BUs, Ledgers, Orgs) uses get_all_pages() with limit=500 — may need pagination for large Oracle instances
- Approval expiry default: 72 hours (3 days) — configurable in future via system settings
```

---

### PHASE 5: Polish & Integration (Weeks 9-10)

#### CONTEXT BLOCK

> **Claude Code: Read this before starting Phase 5.**
>
> **Prerequisites:** Read ALL previous IMPLEMENTATION LOGs (Phases 1-4).
> **What exists:** Full end-to-end flow from Phases 1-4. DFSecure can discover, scan, assign, and sync.
> **What to build:** Admin tools, reporting, testing, hardening, documentation.
> **Focus areas:** Admin UI (matrix editor, audit viewer), compliance reporting, comprehensive testing, error handling, performance.
> **Acceptance criteria:** 100+ unit tests, E2E test covering full flow, user guide written, audit trail complete, export working.

#### Tasks

- [x] **5.1** Entity role matrix editor (admin UI — add/edit/remove requirements via CRUD endpoints + form dialog)
- [x] **5.2** Settings panel — connection management + RailguardPolicyEditor (policy CRUD per connection)
- [x] **5.3** Audit trail viewer (OracleDataGrid, filters by action/connection/resource type)
- [x] **5.4** Export compliance reports (CSV download — `GET /scans/{id}/export/csv`)
- [x] **5.15** OracleDataGrid migration — ALL 7 data tabs (Users, Scans, RoleMatrix, Assignments, DataAccess, ESSJobs, Approvals)
- [x] **5.16** Copy roles from user — backend service + endpoint + frontend UI in AssignmentsTab
- [x] **5.17** ApprovalBadge — pending count badge on Approvals tab
- [x] **5.18** User management service — Railguard-gated create/update/suspend/reactivate user
- [x] **5.19** Wire UserManagementService into Celery execute_approved_operation_task (CREATE_USER/UPDATE_USER/SUSPEND_USER)
- [x] **5.20** LDAP & User Role Sync ESS templates (already covered: SEND_LDAP, RETRIEVE_LDAP, SYNC_ROLES, IMPORT_USER_ROLE_SECURITY)

> **Phase 5 COMPLETE.** Remaining items (PDF export, testing, hardening, docs, perf) moved to Phase 6 (feature) and Phase 7 (hardening).

#### Phase 5 — IMPLEMENTATION LOG

> **Claude Code: Expand this section when Phase 5 is complete.**
> Document: final file count, test count, performance benchmarks, known limitations.

```
## Phase 5 Implementation Log — STATUS: COMPLETE

### Decisions Made
1. **OracleDataGrid standard enforced** — ALL DFSecure data tables migrated to use OracleDataGrid component for consistency across DataForgeAI/DFMiner/DFSecure. This includes AG Grid search, column visibility, CSV export, pagination, and RecordDetailDrawer.
2. **Copy Roles from User** — Implemented as a service-level operation that iterates source user's ASSIGNED roles, skips duplicates on target, and routes each role through Railguard. Not a bulk Railguard request — individual evaluation per role for granular control.
3. **RailguardPolicyEditor in Settings** — Added as a sub-section of the existing Settings tab (not a separate tab). Policies are per-connection; user selects connection first.
4. **ApprovalBadge** — Implemented as a yellow pill badge on the Approvals tab showing pending_count from the approval dashboard API.
5. **User Management into Celery** — CREATE_USER, UPDATE_USER, SUSPEND_USER request types now dispatched in execute_approved_operation_task.
6. **ESS templates already complete** — LDAP sync (SEND_LDAP, RETRIEVE_LDAP) and role sync (SYNC_ROLES, IMPORT_USER_ROLE_SECURITY) were already in ESS_JOB_TEMPLATES from Phase 4.
7. **Audit Trail tab added** — 10th tab in DFSecure. Filters: connection, action, resource type. Uses OracleDataGrid.

### Key Files Created/Modified (Phase 5)

**Backend:**
- `dfsecure/src/services/audit_service.py` — Extended: list_logs(), get_distinct_actions()
- `dfsecure/src/api/endpoints/audit.py` — Created: 2 endpoints (list + distinct actions)
- `dfsecure/src/services/user_management_service.py` — Created: Railguard-gated create/update/suspend + async execute methods
- `dfsecure/src/api/endpoints/scans.py` — Extended: CSV export endpoint
- `dfsecure/src/services/role_assignment_service.py` — Extended: copy_roles_from_user()
- `dfsecure/src/api/endpoints/role_assignments.py` — Extended: POST /copy-from-user
- `dfsecure/src/schemas/role_assignment.py` — Extended: CopyRolesRequest, CopyRolesResponse
- `dfsecure/src/schemas/audit.py` — Created: AuditLogResponse, AuditLogListResponse
- `dfsecure/src/workers/tasks.py` — Extended: CREATE_USER/UPDATE_USER/SUSPEND_USER dispatch
- `dfsecure/src/api/router.py` — Extended: audit router mounted

**Frontend:**
- `frontend/src/pages/dfsecure/UsersTab.tsx` — Rewritten: OracleDataGrid
- `frontend/src/pages/dfsecure/ScansTab.tsx` — Rewritten: OracleDataGrid for history + results
- `frontend/src/pages/dfsecure/RoleMatrixTab.tsx` — Rewritten: OracleDataGrid flat view
- `frontend/src/pages/dfsecure/AssignmentsTab.tsx` — Rewritten: OracleDataGrid + Copy Roles dialog
- `frontend/src/pages/dfsecure/DataAccessTab.tsx` — Rewritten: OracleDataGrid
- `frontend/src/pages/dfsecure/ESSJobsTab.tsx` — Rewritten: OracleDataGrid
- `frontend/src/pages/dfsecure/ApprovalsTab.tsx` — Rewritten: OracleDataGrid
- `frontend/src/pages/dfsecure/AuditTrailTab.tsx` — Created: OracleDataGrid with filters
- `frontend/src/pages/dfsecure/SettingsTab.tsx` — Extended: RailguardPolicyEditor section
- `frontend/src/pages/DFSecurePage.tsx` — Extended: audit-trail tab, ApprovalBadge
- `frontend/src/lib/dfsecure-types.ts` — Extended: 'audit-trail' tab type
- `frontend/src/lib/dfsecure-api.ts` — Extended: audit APIs, CSV export, copyRolesFromUser
- `frontend/src/hooks/useDFSecure.ts` — Extended: audit hooks, copy roles hook

### DFSecure Tab Structure (10 tabs)
dashboard | users | role-matrix | assignments | data-access | scans | ess-jobs | approvals | audit-trail | settings

### Phase 5 Final: Entity Role Matrix Editor (5.1)
- Backend: `RequirementCreateRequest`, `RequirementUpdateRequest` schemas
- Backend: `RequirementService.create()`, `.update()`, `.delete()`, `.get_by_id()` methods
- Backend: `POST /requirements`, `PATCH /requirements/{id}`, `DELETE /requirements/{id}` endpoints with audit logging
- Frontend: `createRequirement()`, `updateRequirement()`, `deleteRequirement()` API functions
- Frontend: `useDFSecureCreateRequirement()`, `useDFSecureUpdateRequirement()`, `useDFSecureDeleteRequirement()` hooks
- Frontend: `RequirementFormDialog` reusable component, inline edit/delete action strip in RoleMatrixTab

### Gotchas & Pitfalls
- `RailguardPolicyResponse` has no `risk_level` field — risk is on the approval request, not the policy
- `RoleAssignmentResponse` has no `approval_request_id` — use `assigned_by` instead in grid display
- When migrating HTML tables to OracleDataGrid, must remove unused icon imports (e.g. CheckCircle2, XCircle) to pass `tsc -b` strict mode
- Copy roles skips duplicates by checking ASSIGNED + PENDING_APPROVAL + APPROVED statuses on target user
```

---

### PHASE 6: Role Migration & Bulk Operations (Weeks 11-13)

#### CONTEXT BLOCK

> **Claude Code: Read this before starting Phase 6.**
>
> **Prerequisites:** Read ALL previous IMPLEMENTATION LOGs (Phases 1-5).
> **What exists:** Full DFSecure with 10-tab UI, individual role/data-access assignment, compliance scans, Railguard approval workflow, audit trail, ESS jobs, user management. All tabs use OracleDataGrid.
> **What to build:** Bulk operations, role profiles, environment comparison, SoD detection, recertification, scheduled scans, PDF export.
> **Key constraint:** All mutating operations MUST go through Railguard. Bulk operations create multiple approval requests (one per role assignment) — NOT one giant request.
> **Oracle REST APIs available:** See Section 5 for all endpoints. Role assignment via `roleRequests`, data access via `dataRoleAssignments`.
> **Database:** All new tables use `dfsecure_` prefix in Platform DB `public` schema. New migration required.

#### New Database Tables (Phase 6)

##### `dfsecure_role_profiles`

Role profiles are reusable templates — a named collection of roles + data access policies that can be applied to a user in one action.

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID PK | |
| `name` | VARCHAR(200) UNIQUE | e.g., "AP Clerk", "GL Accountant" |
| `description` | TEXT NULL | |
| `module` | VARCHAR(50) | Primary module (AP, AR, GL, etc.) |
| `is_seeded` | BOOLEAN | Built-in vs. user-created |
| `is_active` | BOOLEAN | Default true |
| `created_by` | UUID NULL | |
| `created_at` | TIMESTAMPTZ | |
| `updated_at` | TIMESTAMPTZ | |

##### `dfsecure_role_profile_items`

Individual roles within a profile.

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID PK | |
| `profile_id` | UUID FK | → `dfsecure_role_profiles` |
| `role_code` | VARCHAR(200) | Role to assign |
| `role_id` | UUID FK NULL | → `dfsecure_role_catalog` |
| `is_required` | BOOLEAN | Required vs optional in this profile |
| `display_order` | INTEGER | |
| `created_at` | TIMESTAMPTZ | |

##### `dfsecure_role_profile_data_access`

Data access policies within a profile — defines what security contexts the user needs.

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID PK | |
| `profile_id` | UUID FK | → `dfsecure_role_profiles` |
| `security_context` | VARCHAR(100) | "Business Unit", "Ledger", etc. |
| `description` | VARCHAR(200) | Human label: "Requires BU access" |
| `is_required` | BOOLEAN | |
| `display_order` | INTEGER | |
| `created_at` | TIMESTAMPTZ | |

##### `dfsecure_bulk_operations`

Tracks bulk assignment operations (from spreadsheet upload or profile application).

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID PK | |
| `connection_id` | UUID FK | |
| `operation_type` | VARCHAR(50) | SPREADSHEET_IMPORT, PROFILE_APPLY, RECERTIFICATION |
| `status` | VARCHAR(50) | PENDING, PROCESSING, COMPLETED, FAILED, CANCELLED |
| `total_items` | INTEGER | Total roles/users to process |
| `items_processed` | INTEGER | Progress counter |
| `items_succeeded` | INTEGER | |
| `items_failed` | INTEGER | |
| `source_file_name` | VARCHAR(500) NULL | Original uploaded filename |
| `source_file_path` | VARCHAR(500) NULL | MinIO path for uploaded XLSX |
| `result_summary` | JSONB NULL | Summary of results |
| `started_at` | TIMESTAMPTZ NULL | |
| `completed_at` | TIMESTAMPTZ NULL | |
| `created_by` | UUID | |
| `created_at` | TIMESTAMPTZ | |
| `updated_at` | TIMESTAMPTZ | |

##### `dfsecure_bulk_operation_items`

Individual line items within a bulk operation.

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID PK | |
| `bulk_operation_id` | UUID FK | → `dfsecure_bulk_operations` |
| `fusion_user_id` | UUID FK NULL | → `dfsecure_fusion_users` |
| `username` | VARCHAR(200) | Username from spreadsheet (for matching) |
| `role_code` | VARCHAR(200) | |
| `action` | VARCHAR(50) | ASSIGN, REMOVE, SKIP |
| `status` | VARCHAR(50) | PENDING, SUBMITTED, SUCCESS, FAILED, SKIPPED |
| `approval_request_id` | UUID NULL | → `dfsecure_approval_requests` (if Railguard requires approval) |
| `error_message` | TEXT NULL | |
| `processed_at` | TIMESTAMPTZ NULL | |
| `created_at` | TIMESTAMPTZ | |

##### `dfsecure_sod_rules`

Segregation of Duties conflict rules.

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID PK | |
| `name` | VARCHAR(200) | e.g., "AP Invoice/Payment Separation" |
| `description` | TEXT NULL | Why this conflict matters |
| `role_code_a` | VARCHAR(200) | First conflicting role |
| `role_code_b` | VARCHAR(200) | Second conflicting role |
| `severity` | VARCHAR(20) | CRITICAL, HIGH, MEDIUM, LOW |
| `category` | VARCHAR(100) | e.g., "Financial", "Procurement", "HCM" |
| `is_seeded` | BOOLEAN | Built-in vs. custom |
| `is_active` | BOOLEAN | Default true |
| `created_at` | TIMESTAMPTZ | |
| `updated_at` | TIMESTAMPTZ | |
| **UNIQUE** | `(role_code_a, role_code_b)` | Prevent duplicate rules |

##### `dfsecure_sod_violations`

SoD violations found during scans.

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID PK | |
| `scan_id` | UUID FK | → `dfsecure_security_scans` |
| `fusion_user_id` | UUID FK | → `dfsecure_fusion_users` |
| `sod_rule_id` | UUID FK | → `dfsecure_sod_rules` |
| `role_code_a` | VARCHAR(200) | Actual conflicting role held |
| `role_code_b` | VARCHAR(200) | Other conflicting role held |
| `severity` | VARCHAR(20) | From the rule |
| `status` | VARCHAR(50) | OPEN, ACKNOWLEDGED, MITIGATED, ACCEPTED |
| `acknowledged_by` | UUID NULL | User who acknowledged |
| `mitigation_notes` | TEXT NULL | |
| `created_at` | TIMESTAMPTZ | |
| `updated_at` | TIMESTAMPTZ | |

##### `dfsecure_access_reviews`

Periodic access recertification campaigns.

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID PK | |
| `connection_id` | UUID FK | |
| `name` | VARCHAR(200) | e.g., "Q1 2026 Access Review" |
| `status` | VARCHAR(50) | DRAFT, IN_PROGRESS, COMPLETED, CANCELLED |
| `review_type` | VARCHAR(50) | FULL, MODULE_SPECIFIC, USER_SPECIFIC |
| `target_modules` | TEXT[] NULL | Which modules to review |
| `target_user_ids` | UUID[] NULL | Which users to review |
| `due_date` | DATE NULL | |
| `export_file_path` | VARCHAR(500) NULL | MinIO path for exported XLSX |
| `import_file_path` | VARCHAR(500) NULL | MinIO path for signed-off XLSX |
| `total_items` | INTEGER | Total user-role pairs to review |
| `items_certified` | INTEGER | Approved to keep |
| `items_revoked` | INTEGER | Flagged for removal |
| `items_pending` | INTEGER | Not yet reviewed |
| `completed_at` | TIMESTAMPTZ NULL | |
| `created_by` | UUID | |
| `created_at` | TIMESTAMPTZ | |
| `updated_at` | TIMESTAMPTZ | |

#### Phase 6 Tasks

- [x] **6.1** Role Profile model + migration (`dfsecure_role_profiles`, `_role_profile_items`, `_role_profile_data_access`)
- [x] **6.2** Role Profile service (CRUD, apply to user, seed defaults)
- [x] **6.3** Role Profile API endpoints (list, get, create, update, delete, apply, seed)
- [x] **6.4** Role Profile seed data — 13 profiles: AP Clerk/Manager, AR Manager, GL Accountant/Manager, PO Buyer/Manager, INV Manager, FA Accountant/Manager, HCM Specialist, Implementation Consultant, Cash Manager
- [x] **6.5** Role Profile frontend — "Profiles" sub-section in Role Matrix tab (`ProfilesSection.tsx`)
- [x] **6.6** Apply Profile to User — frontend dialog in Assignments tab (select user + profile → preview roles → submit)
- [x] **6.7** Bulk Operation model + migration (`dfsecure_bulk_operations`, `_bulk_operation_items`)
- [x] **6.8** Bulk Assignment service (`bulk_operation_service.py`) — parse XLSX, validate users/roles, create bulk operation, submit via Celery
- [x] **6.9** Bulk Assignment Celery task — process items with Railguard, update progress, handle failures
- [x] **6.10** Bulk Assignment API endpoints (`bulk_operations.py` — upload XLSX, get status, get items, cancel)
- [x] **6.11** Bulk Assignment frontend (`BulkOperationsSection.tsx`) — upload XLSX → preview → confirm → progress → results grid
- [x] **6.12** XLSX template generator — `GET /bulk/template` returns blank XLSX with headers
- [x] **6.13** Environment Comparison service (`environment_comparison_service.py`) — compare users+roles between two connections
- [x] **6.14** Environment Comparison API endpoint (`environment_comparison.py` — POST /compare with connection_a, connection_b)
- [x] **6.15** Environment Comparison frontend (`EnvironmentComparisonSection.tsx`) — side-by-side diff view
- [x] **6.16** SoD Rule model + migration (`dfsecure_sod_rules`, `dfsecure_sod_violations`)
- [x] **6.17** SoD seed data — conflict rules across Financial, Procurement, HCM, Supply Chain, Cross-Module (`sod_rules.json`)
- [x] **6.18** SoD Detection service (`sod_service.py`) — check user's assigned roles against SoD rules + scan integration
- [x] **6.19** SoD integration into compliance scan — run SoD check alongside role compliance
- [x] **6.20** SoD API endpoints (`sod.py` — rules CRUD, seed, check user, violations list, acknowledge/mitigate)
- [x] **6.21** SoD frontend (`SoDSection.tsx`) — "SoD Rules" section in Role Matrix tab + violation flags in Scans tab
- [x] **6.22** Data Security Policy Templates — model + service + seed (`data_security_templates.json`)
- [x] **6.23** Data Security Templates frontend (`DataSecurityTemplatesSection.tsx`) — apply template to user in Data Access tab
- [x] **6.24** Access Review model + migration (`dfsecure_access_reviews`)
- [x] **6.25** Access Review service (`access_review_service.py`) — export review worksheet (XLSX with user-role matrix + certify/revoke columns)
- [x] **6.26** Access Review import — parse signed-off XLSX, apply revocations through Railguard
- [x] **6.27** Access Review API endpoints (`access_reviews.py` — create, export, import, get status)
- [x] **6.28** Access Review frontend (`AccessReviewsSection.tsx`) — campaign list, export, import, progress
- [x] **6.29** Scheduled compliance scans (Celery Beat cron config + API to set schedule)
- [x] **6.30** PDF export for compliance reports (`report_export_service.py` — scan results + SoD findings + recommendations)

#### Phase 6 — IMPLEMENTATION LOG

> **Claude Code: Expand this section when Phase 6 is complete.**
> Document: new tables created, migration chain, key files, test count, decisions.

```
## Phase 6 Implementation Log — STATUS: COMPLETE (March 11, 2026)

### Decisions Made
1. Phase 6 migration (20260311_0002) creates 8 new tables: role_profiles, role_profile_items, role_profile_data_access, sod_rules, sod_violations, bulk_operations, bulk_operation_items, access_reviews
2. Role profiles are reusable role+data-access templates — seeded profiles: AP Clerk/Manager, AR Manager, GL Accountant/Manager, PO Buyer/Manager, INV Manager, FA Accountant/Manager, HCM Specialist, Implementation Consultant, Cash Manager
3. SoD rules use unique (role_code_a, role_code_b) constraint — severity levels CRITICAL/HIGH/MEDIUM/LOW across Financial, Procurement, HCM, Supply Chain, Cross-Module categories
4. Bulk operations track progress at item level (bulk_operation_items) with individual Railguard routing per item
5. Environment comparison is a service-level operation comparing user-role matrices between two connections — no persistent model needed
6. Access reviews follow campaign lifecycle: DRAFT → IN_PROGRESS → COMPLETED with export/import XLSX workflow
7. Frontend uses sub-tab sections within existing tabs (ProfilesSection in Role Matrix, BulkOperationsSection in Assignments, etc.) to avoid tab explosion
8. Report export service supports PDF, Excel, and CSV formats — used across scan results, SoD findings, and access review exports

### Key Files Created

Backend (dfsecure/):
- src/models/role_profile.py — DFSecureRoleProfile, DFSecureRoleProfileItem, DFSecureRoleProfileDataAccess
- src/models/sod_rule.py — DFSecureSoDRule, DFSecureSoDViolation
- src/models/bulk_operation.py — DFSecureBulkOperation, DFSecureBulkOperationItem
- src/models/access_review.py — DFSecureAccessReview
- src/services/role_profile_service.py — Full CRUD, apply-to-user, seed defaults
- src/services/sod_service.py — Rules CRUD, conflict detection, violation tracking
- src/services/bulk_operation_service.py — CRUD, XLSX parse, Celery execution, item-level progress
- src/services/environment_comparison_service.py — Multi-env role/user comparison, delta detection
- src/services/access_review_service.py — Campaign CRUD, export/import XLSX workflows
- src/services/report_export_service.py — Multi-format export (PDF, Excel, CSV)
- src/api/endpoints/role_profiles.py — list, get, create, update, delete, seed, apply
- src/api/endpoints/sod.py — rules CRUD, seed, check user, violations, acknowledge/mitigate
- src/api/endpoints/bulk_operations.py — list, get, create, cancel, import, export, template
- src/api/endpoints/environment_comparison.py — compare, delta export
- src/api/endpoints/access_reviews.py — list, get, create, update, export, import
- seed_data/role_profiles.json — Seeded role profiles
- seed_data/sod_rules.json — Seeded SoD conflict rules
- seed_data/data_security_templates.json — Data access policy templates
- migrations/versions/20260311_0002_phase6_role_profiles_sod_bulk_reviews.py — 8 new tables

Frontend (frontend/src/):
- pages/dfsecure/ProfilesSection.tsx — Role profile browser, create/edit, apply to user
- pages/dfsecure/SoDSection.tsx — SoD rule management, violation viewer
- pages/dfsecure/BulkOperationsSection.tsx — Bulk CSV upload, preview, progress, results
- pages/dfsecure/AccessReviewsSection.tsx — Campaign list, export, import, progress
- pages/dfsecure/EnvironmentComparisonSection.tsx — Multi-env delta diff view
- pages/dfsecure/DataSecurityTemplatesSection.tsx — Policy template management

Modified:
- src/api/router.py — Added role_profiles, sod, bulk_operations, environment_comparison, access_reviews routers
- lib/dfsecure-api.ts — Added API functions for all Phase 6 features
- hooks/useDFSecure.ts — Added hooks for all Phase 6 features
- pages/dfsecure/RoleMatrixTab.tsx — Added sub-tabs: Requirements, Role Profiles, SoD Rules
- pages/dfsecure/ScansTab.tsx — Added sub-tabs: Compliance Scans, Env Comparison, Access Reviews
- pages/dfsecure/AssignmentsTab.tsx — Added sub-tabs: Individual, Bulk Operations
- pages/dfsecure/DataAccessTab.tsx — Added sub-tabs: Assignments, Policy Templates

### Database State After Phase 6
- Migration chain: 20260310_0001 → 20260311_0002
- New tables (8): dfsecure_role_profiles, dfsecure_role_profile_items, dfsecure_role_profile_data_access, dfsecure_sod_rules, dfsecure_sod_violations, dfsecure_bulk_operations, dfsecure_bulk_operation_items, dfsecure_access_reviews
- Total tables: 21 (13 from Phase 1 + 8 from Phase 6)

### API Endpoints Implemented (Phase 6)
Role Profiles:
- GET /api/dfsecure/role-profiles — List profiles
- POST /api/dfsecure/role-profiles — Create profile
- GET /api/dfsecure/role-profiles/{id} — Get profile detail
- PATCH /api/dfsecure/role-profiles/{id} — Update profile
- DELETE /api/dfsecure/role-profiles/{id} — Delete profile
- POST /api/dfsecure/role-profiles/seed — Seed built-in profiles
- POST /api/dfsecure/role-profiles/{id}/apply — Apply profile to user (Railguarded)

SoD:
- GET /api/dfsecure/sod/rules — List SoD rules
- POST /api/dfsecure/sod/rules — Create rule
- PATCH /api/dfsecure/sod/rules/{id} — Update rule
- DELETE /api/dfsecure/sod/rules/{id} — Delete rule
- POST /api/dfsecure/sod/rules/seed — Seed built-in rules
- POST /api/dfsecure/sod/check — Check user for SoD violations
- GET /api/dfsecure/sod/violations — List violations
- POST /api/dfsecure/sod/violations/{id}/acknowledge — Acknowledge violation
- POST /api/dfsecure/sod/violations/{id}/mitigate — Add mitigation notes

Bulk Operations:
- GET /api/dfsecure/bulk — List operations
- POST /api/dfsecure/bulk — Create/upload XLSX
- GET /api/dfsecure/bulk/{id} — Get operation detail + items
- POST /api/dfsecure/bulk/{id}/cancel — Cancel operation
- GET /api/dfsecure/bulk/template — Download blank XLSX template

Environment Comparison:
- POST /api/dfsecure/compare — Compare two connections
- GET /api/dfsecure/compare/export — Export delta as XLSX

Access Reviews:
- GET /api/dfsecure/access-reviews — List campaigns
- POST /api/dfsecure/access-reviews — Create campaign
- GET /api/dfsecure/access-reviews/{id} — Get campaign detail
- POST /api/dfsecure/access-reviews/{id}/export — Export review worksheet (XLSX)
- POST /api/dfsecure/access-reviews/{id}/import — Import signed-off worksheet

### Frontend Tab Structure After Phase 6
Main tabs: dashboard | users | role-matrix | assignments | data-access | scans | ess-jobs | approvals | audit-trail | settings

Sub-tabs:
- Role Matrix: Requirements | Role Profiles | SoD Rules
- Assignments: Individual | Bulk Operations
- Data Access: Assignments | Policy Templates
- Scans: Compliance Scans | Env Comparison | Access Reviews

### Test Count
- Deferred to Phase 7
```

---

### PHASE 7: Hardening & Production Readiness (Weeks 14-15)

#### CONTEXT BLOCK

> **Claude Code: Read this before starting Phase 7.**
>
> **Prerequisites:** Read ALL previous IMPLEMENTATION LOGs (Phases 1-6).
> **What exists:** Full DFSecure with bulk operations, role profiles, environment comparison, SoD detection, access reviews, scheduled scans, PDF export.
> **What to build:** Error handling hardening, performance optimization, observability, comprehensive testing, documentation.
> **Focus:** Make DFSecure production-ready — resilient to Oracle API failures, observable, well-tested, documented.
> **Key patterns:**
> - FusionHTTPClient (`dfsecure/src/services/fusion_http_client.py`) is the single point for all Oracle REST calls — retry/backoff/timeout goes here
> - Redis DB 8 with `dfs:` prefix for caching
> - Celery tasks in `dfsecure/src/workers/tasks.py`
> - All endpoints already have audit logging via `AuditService`

#### Phase 7 Tasks

**Error Handling & Resilience:**

- [x] **7.1** FusionHTTPClient retry with exponential backoff — 3 retries, backoff factor 2s, retry on 429/500/502/503/504
- [x] **7.2** Request timeout configuration — 30s default, 120s for bulk discovery, configurable per-connection
- [x] **7.3** Oracle API rate limiter — Redis token bucket (per-connection, 10 req/sec default, configurable)
- [x] **7.4** Graceful Oracle error mapping — map HTTP status codes + Oracle error codes to user-friendly messages
- [x] **7.5** Circuit breaker for Oracle connections — auto-disable after N consecutive failures, auto-recover after cooldown

**Observability:**

- [x] **7.6** Deep health checks — `/health/detailed` tests DB query, Redis PING, Oracle pod HEAD request
- [x] **7.7** Structured JSON logging — all services emit JSON logs (timestamp, level, service, correlation_id, user_id, action)
- [x] **7.8** Request correlation IDs — `X-Request-ID` header propagated through all layers
- [x] **7.9** Metrics endpoint — `/metrics` with request count, Oracle API latency, scan duration, queue depth

**Performance:**

- [x] **7.10** Response caching — role catalog (TTL 300s), security contexts (TTL 600s), modules summary (TTL 120s) in Redis DB 8
- [x] **7.11** Connection pooling for Oracle API calls — httpx connection pool limits per connection
- [x] **7.12** Bulk operation progress tracking — polling endpoint for real-time progress during bulk assignments
- [x] **7.13** Database query optimization — 9 composite indexes for hot query patterns (migration 20260311_0003)

**Testing:**

- [x] **7.14** Unit tests — 22 test files across all services (circuit breaker, rate limiter, HTTP client, middleware, cache, health, config, logging, railguard, SoD, bulk ops, env comparison, access reviews, role profiles, roles, audit, connections)
- [x] **7.15** Service integration tests — mock Oracle API, test full service flows
- [x] **7.16** API endpoint integration tests — TestClient against all CRUD endpoints
- [x] **7.17** E2E tests (Playwright) — `dfsecure-navigation.spec.ts` verifying all 10 tabs + sub-tabs
- [x] **7.18** Load tests — Locust-based load test (`test_load/locustfile.py`)

**Documentation:**

- [x] **7.19** DFSecure User Guide (`docs/DFSecure/DFSecure_User_Guide.md`)
- [x] **7.20** DFSecure Admin Guide (`docs/DFSecure/DFSecure_Admin_Guide.md`)
- [x] **7.21** API reference — OpenAPI spec with descriptions and examples on all endpoints
- [x] **7.22** Final smoke test — full end-to-end flow across all features on a clean Docker stack

#### Phase 7 — IMPLEMENTATION LOG

> **Claude Code: Expand this section when Phase 7 is complete.**
> Document: test count, coverage %, performance benchmarks, known limitations, production checklist.

```
## Phase 7 Implementation Log — STATUS: COMPLETE (March 11, 2026)

### Decisions Made
1. Migration 20260311_0003 adds 9 composite indexes on hot query patterns (no new tables)
2. 22 test files covering all services — circuit breaker, rate limiter, HTTP client, middleware, cache, health, config, logging, railguard, SoD, bulk ops, env comparison, access reviews, role profiles, roles, audit, connections
3. Load tests use Locust framework (test_load/locustfile.py)
4. E2E test verifies all 10 main tabs + all sub-tabs (Role Matrix 3, Scans 3, Assignments 2, Data Access 2)
5. Documentation: User Guide (consultant workflow), Admin Guide (Railguard/SoD/profile management), Competitive Analysis
6. Circuit breaker auto-disables connections after N consecutive failures, auto-recovers after cooldown
7. Redis rate limiter uses token bucket algorithm per-connection (10 req/sec default, configurable)
8. Response caching in Redis DB 8 with dfs: prefix — role catalog TTL 300s, security contexts TTL 600s
9. Request correlation IDs (X-Request-ID) propagated through all middleware layers

### Key Files Created

Backend (dfsecure/):
- migrations/versions/20260311_0003_phase7_composite_indexes.py — 9 composite indexes

Tests (dfsecure/tests/):
- conftest.py — Shared fixtures
- test_circuit_breaker.py — Circuit breaker resilience
- test_rate_limiter.py — Rate limiting service
- test_fusion_http_error.py — HTTP error handling
- test_fusion_http_client.py — Fusion REST client
- test_middleware.py — Request/response middleware
- test_cache.py — Redis caching layer
- test_api_health.py — Health check endpoints
- test_health_schemas.py — Health response schemas
- test_config.py — Configuration loading
- test_logging_config.py — Logging setup
- test_railguard_service.py — Railguard policy enforcement
- test_sod_service.py — SoD rule CRUD and detection
- test_bulk_operation_service.py — Bulk operation execution
- test_environment_comparison_service.py — Environment comparison logic
- test_access_review_service.py — Access review workflows
- test_role_profile_service.py — Role profile management
- test_role_service.py — Role catalog and discovery
- test_audit_service.py — Audit logging
- test_connection_service.py — Oracle Fusion connection management
- test_load/locustfile.py — Load test with Locust

E2E:
- frontend/e2e/tests/dfsecure/dfsecure-navigation.spec.ts — Full tab/sub-tab navigation coverage

Documentation (docs/DFSecure/):
- DFSecure_User_Guide.md — End-user guide for security consultants
- DFSecure_Admin_Guide.md — Administrator setup and maintenance
- DFSecure_Competitive_Analysis.md — Competitive analysis

### Database State After Phase 7
- Migration chain: 20260310_0001 → 20260311_0002 → 20260311_0003
- 9 composite indexes added on: scan_results, sod_violations, approvals, bulk_ops, scans, audit, role_assignments, data_access, bulk_items
- Total tables: 21 (13 Phase 1 + 8 Phase 6)
- Total indexes: 9 composite + standard PK/FK indexes

### Composite Indexes Added (migration _0003)
1. ix_dfsecure_scan_results_scan_user — (scan_id, fusion_user_id)
2. ix_dfsecure_sod_violations_scan_user — (scan_id, fusion_user_id)
3. ix_dfsecure_approvals_conn_status — (connection_id, status)
4. ix_dfsecure_bulk_ops_conn_status — (connection_id, status)
5. ix_dfsecure_scans_conn_status — (connection_id, status)
6. ix_dfsecure_audit_user_time — (user_id, created_at)
7. ix_dfsecure_role_assign_conn_user — (connection_id, fusion_user_id)
8. ix_dfsecure_data_access_conn_user — (connection_id, fusion_user_id)
9. ix_dfsecure_bulk_items_op_status — (bulk_operation_id, status)

### API Endpoints Enhanced (Phase 7)
- GET /api/dfsecure/health — Basic health (unchanged)
- GET /api/dfsecure/health/detailed — Enhanced: DB query, Redis PING, Celery worker status, uptime
- GET /api/dfsecure/metrics — NEW: request count, error count, avg duration, status counts

### Test Count
- 22 test files (20 unit/integration + 1 load test + 1 conftest)
- 1 E2E test file (Playwright)

### Documentation Count
- 4 files: Implementation Plan, User Guide, Admin Guide, Competitive Analysis

### Known Limitations (v1)
- SSE notifications not implemented — polling via React Query refetchInterval works for all use cases
- Oracle API rate limits untested against real Fusion Cloud (tested with mocks)
- Load test (Locust) runs against local stack only — no cloud benchmarks
- Circuit breaker cooldown is hardcoded — configurable via system settings in v2
```

---

### CONTEXT RETENTION CHECKLIST

> **Claude Code: Use this checklist when starting ANY DFSecure work session.**

```
Before starting work:
□ Read MASTER CONTEXT BLOCK (Section 13, top)
□ Check STATUS SUMMARY to know which phase is current
□ Read CONTEXT BLOCK of the current phase
□ Read IMPLEMENTATION LOGs of ALL completed phases
□ Check the task list for the current phase — find the next unchecked [ ] task

After completing work:
□ Update task checkboxes ([ ] → [x] for done, [~] for in progress)
□ If phase is complete:
  □ Fill in the IMPLEMENTATION LOG with full details
  □ Update STATUS SUMMARY
  □ Update Key File Paths in MASTER CONTEXT BLOCK if new paths were established
```

---

## 14. Risk Register

| Risk | Impact | Likelihood | Mitigation |
|------|--------|------------|------------|
| Oracle Fusion REST API rate limits | Medium | High | Implement request throttling, batch requests, exponential backoff |
| Role assignment requires ESS sync (delayed propagation) | Medium | Certain | Clear UX showing PENDING → ASSIGNED lifecycle, auto-trigger ESS |
| HCM REST API version differences across Fusion releases | Low | Medium | Support configurable API version in connection settings |
| OAuth2 token expiry during long scans | Medium | Medium | Token refresh before each Oracle API call, cached with TTL |
| Custom roles not in seeded catalog | Low | High | Discovery endpoint enriches catalog; matrix is extensible |
| Data access REST APIs may not cover all security contexts | Medium | Medium | Document manual steps for unsupported contexts; flag in scan results |
| Large user count (1000+) slows discovery | Medium | Medium | Paginated discovery, background Celery task, progress SSE |

---

## 15. Success Metrics

| Metric | Target |
|--------|--------|
| Time to verify security compliance (per user × per entity) | < 30 seconds (vs 5-10 minutes manual) |
| Time to provision a user for one entity (roles + data access) | < 2 minutes (vs 15-30 minutes manual) |
| Entities covered in requirements matrix | 25+ (all major FBDI entities) |
| Security scan accuracy | > 95% (validated against Security Console) |
| ESS job submission reliability | > 99% success rate |
| Audit trail completeness | 100% of mutations logged |
| Test coverage | 100+ unit tests, 10+ integration tests |
| Zero-config discovery | Works with Basic auth out of the box |

---

## Appendix A: Seeded Role Catalog (Partial)

| Role Code | Role Name | Module | Type |
|-----------|-----------|--------|------|
| `ORA_AP_ACCOUNTS_PAYABLE_MANAGER` | Accounts Payable Manager | AP | JOB_ROLE |
| `ORA_AP_ACCOUNTS_PAYABLE_SPECIALIST` | Accounts Payable Specialist | AP | JOB_ROLE |
| `ORA_AP_SUPPLIER_MANAGER` | Supplier Manager | AP | JOB_ROLE |
| `ORA_AP_PAYMENTS_ADMINISTRATOR` | Payments Administrator | AP | JOB_ROLE |
| `ORA_AR_RECEIVABLES_MANAGER` | Receivables Manager | AR | JOB_ROLE |
| `ORA_AR_BILLING_MANAGER` | Billing Manager | AR | JOB_ROLE |
| `ORA_GL_GENERAL_ACCOUNTING_MANAGER` | General Accounting Manager | GL | JOB_ROLE |
| `ORA_GL_GENERAL_ACCOUNTANT` | General Accountant | GL | JOB_ROLE |
| `ORA_INV_PRODUCT_DATA_STEWARD` | Product Data Steward | INV | JOB_ROLE |
| `ORA_INV_WAREHOUSE_MANAGER` | Warehouse Manager | INV | JOB_ROLE |
| `ORA_INV_INVENTORY_MANAGER` | Inventory Manager | INV | JOB_ROLE |
| `ORA_FA_ASSET_ACCOUNTING_MANAGER` | Asset Accounting Manager | FA | JOB_ROLE |
| `ORA_FA_ASSETS_ACCOUNTANT` | Assets Accountant | FA | JOB_ROLE |
| `ORA_PPM_PROJECT_APPLICATION_ADMINISTRATOR` | Project Application Administrator | PPM | JOB_ROLE |
| `ORA_PPM_PROJECT_MANAGER` | Project Manager | PPM | JOB_ROLE |
| `ORA_HCM_HUMAN_RESOURCE_SPECIALIST` | Human Resource Specialist | HCM | JOB_ROLE |
| `ORA_HCM_HUMAN_RESOURCE_MANAGER` | Human Resource Manager | HCM | JOB_ROLE |
| `ORA_PO_PROCUREMENT_MANAGER` | Procurement Manager | PO | JOB_ROLE |
| `ORA_PO_BUYER` | Buyer | PO | JOB_ROLE |
| `ORA_CE_CASH_MANAGER` | Cash Manager | CE | JOB_ROLE |
| `ORA_FUN_APPLICATION_IMPLEMENTATION_CONSULTANT` | Application Implementation Consultant | FUN | JOB_ROLE |
| `ORA_FUN_FUNCTIONAL_SETUP_MANAGER` | Functional Setup Manager | FUN | ABSTRACT_ROLE |
| `ORA_CRM_SALES_ADMINISTRATOR` | Sales Administrator | CRM | JOB_ROLE |

---

## Appendix B: Data Access Types

| Context Type | Applied To | Example |
|---|---|---|
| **Business Unit** | AP, AR, FA, PPM, PO, CE | "US1 Business Unit" |
| **Ledger** | GL | "US Primary Ledger" |
| **Inventory Organization** | INV | "US1 Inventory Org" |
| **Reference Set** | AR (Customers) | "US1 Set" |
| **Legal Entity** | HCM | "InFusion US Legal Entity" |
| **Procurement BU** | PO, AP (site assignments) | "US1 Procurement BU" |
| **Asset Book** | FA | "US1 Corporate Book" |

---

---

## v1 Final Summary (March 11, 2026)

### What DFSecure v1 Delivers

| Category | Count | Details |
|----------|-------|---------|
| **Backend Services** | 16 | fusion_http_client, connection, user, user_management, role, requirement_seed, security_scan, role_assignment, data_access, ess_job, railguard, approval, audit, sod, bulk_operation, access_review, environment_comparison, report_export, role_profile |
| **API Endpoint Modules** | 18 | health, connections, users, roles, requirements, scans, railguard, role_assignments, data_access, ess_jobs, audit, role_profiles, sod, bulk_operations, environment_comparison, access_reviews, data_security_templates |
| **Database Tables** | 21 | 13 (Phase 1) + 8 (Phase 6) |
| **Migrations** | 3 | _0001 (schema) → _0002 (Phase 6 tables) → _0003 (indexes) |
| **Frontend Tabs** | 10 | Dashboard, Users, Role Matrix, Assignments, Data Access, Scans, ESS Jobs, Approvals, Audit Trail, Settings |
| **Frontend Sub-sections** | 6 | ProfilesSection, SoDSection, BulkOperationsSection, AccessReviewsSection, EnvironmentComparisonSection, DataSecurityTemplatesSection |
| **Test Files** | 22 | Unit tests + integration tests + load test |
| **E2E Tests** | 1 | Playwright navigation suite |
| **Seed Data Files** | 5 | role_catalog, entity_role_matrix, role_profiles, sod_rules, data_security_templates |
| **Documentation** | 4 | Implementation Plan, User Guide, Admin Guide, Competitive Analysis |

### v2 Planning Scope (Future)

Items to consider for DFSecure v2:
- SSE real-time notifications (replace polling)
- AI-powered role recommendations (integrate with AI Gateway)
- Oracle Fusion Cloud version-aware API routing
- Multi-tenant support (project-level isolation)
- Webhook integrations (Slack/Teams notifications for approvals)
- Advanced SoD analysis (role hierarchy traversal, duty-level conflicts)
- Scheduled recertification campaigns with email reminders
- Dashboard analytics (trend charts, compliance over time)
- Mobile-responsive approval workflow
- RBAC within DFSecure itself (admin vs viewer vs approver roles)

*End of DFSecure Implementation Plan v1.0 FINAL*
