# DFSecure v2 — Oracle Fusion Security Manager

## DataForgeAI — Implementation Plan v2

**Version:** 2.0
**Date:** March 11, 2026
**Author:** DataForgeAI Product Team
**Status:** PHASE 1 COMPLETE (76/78, 2 deferred) — PHASE 2 IN PROGRESS
**Baseline:** [DataForgeAI_DFSecure_Implementation_Plan-v1.md](./DataForgeAI_DFSecure_Implementation_Plan-v1.md) (ALL 7 PHASES COMPLETE)
**Gap Source:** [DFSecure_Competitive_Analysis.md](./DFSecure_Competitive_Analysis.md) (21 gaps ranked P1–P4)

---

## Table of Contents

1. [v1 Recap — What We Ship Today](#1-v1-recap--what-we-ship-today)
2. [v2 Vision — From Migration Tool to Governance Platform](#2-v2-vision--from-migration-tool-to-governance-platform)
3. [Competitive Gap Prioritization](#3-competitive-gap-prioritization)
4. [v2 Architecture Changes](#4-v2-architecture-changes)
5. [Phase 1: Quick Wins & P1 Closures (Weeks 1–4)](#5-phase-1-quick-wins--p1-closures-weeks-14)
6. [Phase 2: Governance Maturity (Weeks 5–10)](#6-phase-2-governance-maturity-weeks-510)
7. [Phase 3: Self-Service & Lifecycle (Weeks 11–16)](#7-phase-3-self-service--lifecycle-weeks-1116)
8. [Phase 4: Integration & Analytics (Weeks 17–22)](#8-phase-4-integration--analytics-weeks-1722)
9. [New Database Tables](#9-new-database-tables)
10. [New API Endpoints](#10-new-api-endpoints)
11. [Frontend Changes](#11-frontend-changes)
12. [Phase-Wise Tracking](#12-phase-wise-tracking)
13. [Risk Register](#13-risk-register)
14. [Success Metrics](#14-success-metrics)

---

## 1. v1 Recap — What We Ship Today

### v1 Delivery Summary

| Category | Count |
|----------|-------|
| Database Tables | 21 |
| Alembic Migrations | 3 |
| API Endpoint Modules | 18 |
| Backend Services | 16+ |
| Frontend Tabs | 10 (+ 6 sub-sections) |
| Test Files | 22 |
| Seed Data Files | 5 |
| Documentation | 4 |

### v1 Core Capabilities

| Capability | Status |
|------------|--------|
| Oracle Fusion connection management (Basic + OAuth2) | DONE |
| User discovery via REST API | DONE |
| Role catalog discovery + seed | DONE |
| Entity-role requirements matrix (41 FBDI mappings) | DONE |
| Compliance scanning engine | DONE |
| Role assignment via Oracle REST (Railguarded) | DONE |
| Data access setup (BU/Ledger/Org) | DONE |
| ESS job submission + polling | DONE |
| Railguard approval workflow (4 modes) | DONE |
| Dual-approval (4-eyes) | DONE |
| Audit trail (append-only) | DONE |
| Role profiles (13 seeded) | DONE |
| SoD rule detection (10 seeded rules) | DONE |
| Bulk XLSX role assignment | DONE |
| Environment comparison (DEV vs PROD) | DONE |
| Access review campaigns (offline XLSX) | DONE |
| Data security policy templates | DONE |
| Report export (CSV/XLSX/PDF) | DONE |
| Circuit breaker + rate limiter + retry | DONE |
| 9 composite DB indexes | DONE |

### v1 Positioning

> DFSecure v1 is an **implementation-phase security execution layer** — it provisions roles and data access for Oracle Fusion data migrations. It excels at the "get security right before you load data" problem.

### v1 Gaps (from Competitive Analysis)

What v1 does NOT do:

| Gap | Priority | Competitor Coverage |
|-----|----------|-------------------|
| Pre-provisioning SoD check (block before assign) | P1 | Pathlock, SafePaaS, Saviynt |
| Email/notification alerts | P1 | All competitors |
| SoD violation remediation workflow | P1 | Pathlock, SafePaaS |
| Continuous monitoring (between scans) | P1 | SafePaaS, Saviynt, SailPoint |
| Joiner/Mover/Leaver lifecycle | P1 | All IGA platforms |
| Time-bound role assignments (auto-expiry) | P1 | Saviynt, SailPoint, CyberArk |
| Multi-stage approval routing | P2 | Saviynt, SailPoint |
| Self-service access request portal | P2 | All IGA platforms |
| SOX/compliance framework tagging | P2 | Pathlock, SafePaaS |
| Role hierarchy visualization | P2 | Oracle Security Console, Pathlock |
| Mitigating controls tracking | P2 | Pathlock, SafePaaS |
| SoD simulation / what-if analysis | P2 | Pathlock, Saviynt |
| Automated de-provisioning on termination | P2 | All IGA platforms |
| ITSM integration (ServiceNow/Jira) | P2 | Saviynt, SailPoint |
| Dormant/unused role detection | P3 | Saviynt, SailPoint |
| Custom reporting / BI export | P3 | SafePaaS, Saviynt |
| User behavior analytics | P3 | Saviynt, Appsian |
| SCIM/HR system integration | P3 | All IGA platforms |
| Elevated/firefighter access | P4 | CyberArk, SafePaaS |
| Dynamic data masking | P4 | Appsian, Onapsis |
| Cross-application SoD | P4 | Pathlock, Saviynt |

---

## 2. v2 Vision — From Migration Tool to Governance Platform

### v1 → v2 Positioning Shift

| | v1 | v2 |
|--|------|------|
| **Focus** | Implementation-phase security | Full lifecycle security governance |
| **When** | Before data load | Before, during, AND after go-live |
| **SoD** | Detect violations | Prevent, detect, remediate, mitigate |
| **Notifications** | Polling only | Push (email + in-app + SSE) |
| **Access lifecycle** | Manual assign/remove | Auto-provision, auto-expire, auto-deprovision |
| **Compliance** | Ad-hoc scans | Continuous monitoring + regulatory frameworks |
| **Self-service** | Admin-only | User request portal with justification |
| **Analytics** | Basic dashboard cards | Trend charts, risk scores, dormant detection |
| **Integration** | Standalone | ITSM, email, webhook connectors |

### v2 Tagline

> **DFSecure v2 — Govern Your Fusion Access**
>
> From implementation through production — prevent SoD violations before they happen, auto-expire temporary access, continuously monitor compliance, and give auditors exactly what they need.

### v2 Design Principles

1. **Prevent, don't just detect** — SoD checks BEFORE role assignment, not after
2. **Nothing lasts forever** — Every role assignment should have an expiry option; implementation accounts auto-expire at cutover
3. **Push, don't poll** — Approvers get email/in-app notifications; no silent queues
4. **Comply by design** — SOX controls, mitigating controls, regulatory tagging baked into the data model
5. **Self-service with guardrails** — Users request access; Railguard + SoD + approvals enforce governance
6. **Zero new infrastructure** — Same principle as v1: shared Postgres, Redis, Docker network
7. **Platform-first integration** — DFSecure events flow into DataForgeAI's own Issue Tracker (same DB, zero HTTP overhead) before any external ITSM. ServiceNow/Jira are optional add-ons, not the default path.

---

## 3. Competitive Gap Prioritization

### Phase Mapping: Gap → v2 Phase

| # | Gap | Priority | v2 Phase | Effort | Impact |
|---|-----|----------|----------|--------|--------|
| 1 | Time-bound role assignments | P1 | **Phase 1** | Low | High |
| 2 | Pre-provisioning SoD check | P1 | **Phase 1** | Medium | Critical |
| 3 | Email/in-app notifications | P1 | **Phase 1** | Low | High |
| 4 | SoD remediation workflow | P1 | **Phase 1** | Medium | High |
| 5 | Continuous monitoring | P1 | **Phase 1** | Medium | High |
| 6 | JML Leaver flow | P1 | **Phase 1** | Medium | High |
| 6b | DataForgeAI Issue Tracker integration | NEW | **Phase 1** | Low | High |
| 7 | SOX/compliance framework tagging | P2 | **Phase 2** | Medium | Medium |
| 8 | Mitigating controls register | P2 | **Phase 2** | Medium | Medium |
| 9 | SoD simulation / what-if | P2 | **Phase 2** | Medium | High |
| 10 | Role hierarchy visualization | P2 | **Phase 2** | High | Medium |
| 11 | Multi-stage approval routing | P2 | **Phase 2** | High | Medium |
| 12 | Dormant/unused role detection | P3→P2 | **Phase 2** | Medium | High |
| 13 | Self-service access request portal | P2 | **Phase 3** | High | High |
| 14 | Automated de-provisioning | P2 | **Phase 3** | Medium | High |
| 15 | ITSM integration (ServiceNow/Jira) | P2 | **Phase 4** | Medium | Medium |
| 16 | Elevated/firefighter access | P4→P3 | **Phase 3** | Medium | Medium |
| 17 | AI-powered risk recommendations | P3 | **Phase 4** | High | High |
| 18 | Role usage analytics + dashboards | P3 | **Phase 4** | High | Medium |
| 19 | Webhook connectors | P3 | **Phase 4** | Low | Medium |
| 20 | Oracle EBS legacy user import | NEW | **Phase 4** | Medium | High |
| 21 | EBS-to-Fusion role mapping assistant | NEW | **Phase 4** | High | High |

### What's NOT in v2 (deferred to v3+)

| Feature | Why Deferred |
|---------|-------------|
| Dynamic data masking | Requires real-time proxy/gateway — different architecture |
| Real-time transaction monitoring | Requires Oracle Fusion event hooks — not available via REST |
| Cross-application SoD | Requires connectors to SAP, Workday, etc. — scope explosion |
| SCIM 2.0 inbound provisioning | Requires inbound API + user store — conflicts with Oracle as source of truth |
| Multi-tenant SaaS deployment | Infrastructure overhaul — not a feature, it's a platform play |
| Password management | Oracle handles passwords — DFSecure shouldn't |
| Mobile app | PWA or responsive web is sufficient |
| SSO/SAML integration | DataForgeAI-level concern, not DFSecure-specific |

> **Note on ITSM:** The competitive analysis identified ITSM integration as P2. DataForgeAI already has a production-grade Issue Tracker (14 tables, 27 endpoints, issues/decisions/tasks with comments, history, cross-linking, CSV export). DFSecure v2 Phase 1 integrates with this FIRST (same Platform DB, zero latency, zero new infra). External ITSM (ServiceNow/Jira) is deferred to Phase 4 as an optional enterprise connector for customers who mandate external ticketing.

---

## 4. v2 Architecture Changes

### 4.1 New Infrastructure Components

v2 adds **zero new infrastructure containers**. All new capabilities use existing shared services:

| Component | How v2 Uses It |
|-----------|---------------|
| **SMTP** | New env var `SMTP_*` — sends email notifications via existing mail relay |
| **Redis DB 8** | Extended: notification channels, monitoring state, SoD cache |
| **Celery Beat** | Extended: continuous monitoring schedule, expiry sweeps, dormant detection |
| **SSE (Server-Sent Events)** | New: `GET /api/dfsecure/events/stream` for real-time push notifications |

### 4.2 Redis Key Space (v2 additions)

| Key Pattern | Purpose | TTL |
|-------------|---------|-----|
| `dfs:notify:{user_id}` | In-app notification queue (list) | 7 days |
| `dfs:monitor:{connection_id}:last_hash` | Monitoring state hash (detect changes) | Persistent |
| `dfs:monitor:{connection_id}:last_run` | Last monitoring run timestamp | Persistent |
| `dfs:sod:matrix` | Pre-computed SoD adjacency matrix (role_code pairs) | 300s |
| `dfs:dormant:{connection_id}` | Dormant role analysis cache | 3600s |
| `dfs:role_hierarchy:{connection_id}` | Role hierarchy tree cache | 600s |

### 4.3 Celery Beat Schedule (v2 additions)

| Task | Schedule | Description |
|------|----------|-------------|
| `dfsecure.expire_role_assignments` | Every 15 minutes | Auto-remove expired time-bound role assignments |
| `dfsecure.continuous_monitoring` | Every 30 minutes (configurable) | Detect role/user changes since last scan |
| `dfsecure.detect_dormant_roles` | Daily at 04:00 UTC | Flag roles not used in N days |
| `dfsecure.process_notification_queue` | Every 60 seconds | Batch-send pending email notifications |
| `dfsecure.jml_leaver_check` | Every 6 hours | Check for suspended/inactive users with active roles |

### 4.4 Environment Variables (v2 additions)

```bash
# Email Notifications
SMTP_HOST=smtp.example.com
SMTP_PORT=587
SMTP_USERNAME=
SMTP_PASSWORD=
SMTP_FROM_ADDRESS=dfsecure@dataforgeai.com
SMTP_USE_TLS=true
NOTIFICATION_EMAIL_ENABLED=false       # Master switch

# Continuous Monitoring
MONITORING_INTERVAL_MINUTES=30         # How often to check for changes
MONITORING_ENABLED=false               # Master switch

# Time-Bound Access
DEFAULT_ROLE_EXPIRY_DAYS=90           # Default expiry for new assignments (0 = no expiry)
EXPIRY_WARNING_DAYS=7                 # Notify N days before expiry

# Dormant Role Detection
DORMANT_THRESHOLD_DAYS=90             # Days without use = dormant
DORMANT_DETECTION_ENABLED=false       # Master switch

# AI Integration (Phase 4)
AI_GATEWAY_BASE_URL=                  # DataForgeAI AI Gateway
AI_GATEWAY_VK_DFSECURE=              # Virtual key for DFSecure
```

---

## 5. Phase 1: Quick Wins & P1 Closures (Weeks 1–4)

**Goal:** Close ALL 6 P1 deal-blocking gaps + integrate with DataForgeAI's own Issue Tracker. These are the features every competitor has that DFSecure v1 lacks.

**Why Phase 1 is critical:** Every P1 gap is a reason a customer says "we need Pathlock/Saviynt instead." Closing them makes DFSecure viable as a standalone choice for Oracle Fusion implementations.

**Migration:** Single migration `20260311_0004` covering all Phase 1 schema changes.

### PHASE 1 — MASTER CONTEXT BLOCK

> **Claude Code: Read this FIRST before any Phase 1 work.**
>
> **v1 baseline (ALL 7 phases complete):**
> - 21 tables (`dfsecure_` prefix, Platform DB, `public` schema)
> - 3 migrations: `20260310_0001` → `20260311_0002` → `20260311_0003`
> - 18 API endpoint modules, 16+ backend services
> - 10 frontend tabs + 6 sub-sections, all using OracleDataGrid
> - Celery Beat: poll ESS (60s), expire approvals (hourly), scheduled scans
> - Redis: DB 6 (broker), DB 7 (backend), DB 8 (cache, `dfs:` prefix)
>
> **Phase 1 adds 7 workstreams (78 tasks):**
> 1. Time-Bound Roles — `expires_at` on assignments + Celery sweep
> 2. Pre-Provisioning SoD — intercept Railguard with SoD pre-check
> 3. Notifications — email (SMTP) + in-app (Redis SSE) + bell icon
> 4. SoD Remediation — action plans + mitigating controls register
> 5. Continuous Monitoring — Celery Beat change detection via Oracle REST
> 6. JML Leaver Flow — detect suspended users, auto-revoke roles
> 7. Governance Bridge — auto-create DASM Issues (same DB, direct ORM)
>
> **Key patterns to follow:**
> - `dfsecure/src/services/` — one service file per domain (existing pattern)
> - `dfsecure/src/api/endpoints/` — one router file per domain (existing pattern)
> - `dfsecure/src/workers/tasks.py` — all Celery tasks in one file (existing pattern)
> - `celeryconfig.py` — Beat schedule entries (existing pattern)
> - `frontend/src/pages/dfsecure/` — section components (existing pattern)
> - `frontend/src/lib/dfsecure-api.ts` — API client functions (existing pattern)
> - `frontend/src/hooks/useDFSecure.ts` — React Query hooks (existing pattern)
>
> **Key file paths (v1 baseline):**
> ```
> dfsecure/
> ├── main.py, celeryconfig.py, alembic.ini, entrypoint.sh, worker_entrypoint.sh
> ├── src/core/   — config.py, database.py, auth.py, encryption.py
> ├── src/models/  — 13 model files (base, connection, fusion_user, role_catalog, etc.)
> ├── src/schemas/ — health.py, connection.py, fusion_user.py, role.py, requirement.py,
> │                  scan.py, railguard.py, role_assignment.py, data_access.py, ess_job.py, audit.py
> ├── src/services/ — 16 service files (audit, connection, user, role, requirement_seed,
> │                   fusion_http_client, security_scan, railguard, approval, role_assignment,
> │                   data_access, ess_job, user_management, sod, bulk_operation,
> │                   access_review, environment_comparison, report_export, role_profile)
> ├── src/api/endpoints/ — 18 endpoint files
> ├── src/api/router.py  — central router
> ├── src/workers/tasks.py — all Celery tasks
> ├── seed_data/  — role_catalog.json, entity_role_matrix.json, sod_rules.json,
> │                 role_profiles.json, data_security_templates.json
> ├── migrations/versions/ — 3 migrations (_0001, _0002, _0003)
> └── tests/ — 22 test files
>
> frontend/src/
> ├── pages/DFSecurePage.tsx — 10-tab shell
> ├── pages/dfsecure/ — 15 component files
> ├── lib/dfsecure-api.ts — 60+ API functions
> ├── lib/dfsecure-types.ts — TypeScript types
> └── hooks/useDFSecure.ts — 100+ React Query hooks
> ```
>
> **DASM Issue Tracker (for Section 1.7 — same Platform DB):**
> - Model: `src/models/governance_models.py` — `Issue`, `IssueComment`, `IssueHistory`
> - Issue fields: `issue_number`, `project_id`, `issue_type`, `severity`, `status`, `source`, `affected_data` (JSONB), `is_auto_generated`
> - Issue types: `data_quality`, `validation`, `transformation`, `business_rule`, `technical`, `mapping`, `reconciliation`, `performance`, `security`, `other`
> - Sources: `manual`, `auto_validation`, `auto_rule`, `auto_profiling`, `auto_reconciliation`, `integration`, `monitoring`
> - Import path: `from src.models.governance_models import Issue, IssueComment`

### PHASE 1 — LOGICAL BREAK PLAN

Phase 1 is divided into 4 logical breaks. Each break is an independently deployable unit. Context is preserved between breaks via the implementation log at the end of each.

| Break | Workstreams | Tasks | Deliverable |
|-------|------------|-------|-------------|
| **Break 1** (Week 1) | 1.1 Time-Bound Roles + 1.2 Pre-Provisioning SoD | 21 | Migration + core security enforcement |
| **Break 2** (Week 2) | 1.3 Notifications | 14 | Email + SSE + bell icon + toast |
| **Break 3** (Week 3) | 1.4 SoD Remediation + 1.5 Continuous Monitoring | 21 | Mitigating controls + change detection |
| **Break 4** (Week 4) | 1.6 JML Leaver + 1.7 Governance Bridge | 22 | Lifecycle management + DASM integration |

---

### BREAK 1 — Week 1: Time-Bound Roles + Pre-Provisioning SoD (21 tasks)

> **Context for Break 1:**
> - **Starting point:** v1 baseline — 21 tables, 3 migrations, 18 endpoint modules, 10 frontend tabs
> - **What we build:** Migration `20260311_0004` (partial — Break 1 columns only), time-bound role assignment enforcement, SoD pre-check interceptor on Railguard
> - **Dependencies:** None (Break 1 is foundation)
> - **Deliverable:** Roles can expire automatically; SoD conflicts are caught BEFORE provisioning
> - **Key files touched:**
>   - `dfsecure/migrations/versions/20260311_0004_*.py` — new migration (started, extended in later breaks)
>   - `dfsecure/src/models/role_assignment.py` — add expiry columns
>   - `dfsecure/src/models/railguard.py` — add `sod_enforcement_mode`
>   - `dfsecure/src/models/approval.py` — add `sod_conflicts`, `sod_override_justification`
>   - `dfsecure/src/services/role_assignment_service.py` — accept `expires_at`
>   - `dfsecure/src/services/sod_service.py` — add `pre_check()` method
>   - `dfsecure/src/services/railguard_service.py` — intercept with SoD pre-check
>   - `dfsecure/src/workers/tasks.py` — add `expire_role_assignments_task`, expiry warning task
>   - `dfsecure/celeryconfig.py` — Beat schedule entries for expiry sweep
>   - `frontend/src/pages/dfsecure/AssignmentsSection.tsx` — expiry date picker, countdown badges
>   - `frontend/src/pages/dfsecure/ApprovalsSection.tsx` — SoD conflicts display
>   - `frontend/src/pages/dfsecure/SettingsSection.tsx` — SoD enforcement mode dropdown

---

### 5.1 Time-Bound Role Assignments (P1 — Low Effort)

**Problem:** v1 role assignments are permanent. Implementation consultants retain access post-cutover. Competitors (Saviynt, SailPoint, CyberArk) all support auto-expiry.

**Solution:** Add `expires_at` to role assignments. Celery Beat sweeps expired assignments every 15 minutes and auto-removes them via Oracle REST API.

#### Database Changes

Add columns to existing `dfsecure_role_assignments`:

| Column | Type | Notes |
|--------|------|-------|
| `expires_at` | TIMESTAMPTZ NULL | When this assignment auto-expires (NULL = permanent) |
| `expiry_action` | VARCHAR(20) NULL | `REMOVE` (default) or `NOTIFY_ONLY` |
| `expiry_notified_at` | TIMESTAMPTZ NULL | When expiry warning was sent |
| `expired_by_system` | BOOLEAN DEFAULT FALSE | True if auto-removed by sweep task |

#### Backend Tasks

| # | Task | Category |
|---|------|----------|
| 1.1.1 | Add `expires_at`, `expiry_action`, `expiry_notified_at`, `expired_by_system` columns to `dfsecure_role_assignments` (migration) | Database |
| 1.1.2 | Update `RoleAssignRequest` schema — add optional `expires_at` and `expiry_action` fields | Schema |
| 1.1.3 | Update `RoleAssignmentResponse` schema — include expiry fields | Schema |
| 1.1.4 | `expire_role_assignments_task` — Celery Beat task (every 15 min): query assignments WHERE `expires_at <= now()` AND `assignment_status = 'ASSIGNED'`, auto-remove via Oracle REST, set `expired_by_system = true`, audit log | Worker |
| 1.1.5 | Expiry warning task — query assignments WHERE `expires_at <= now() + EXPIRY_WARNING_DAYS` AND `expiry_notified_at IS NULL`, send notification, set `expiry_notified_at` | Worker |
| 1.1.6 | Update `RoleAssignmentService.request_assign()` — accept `expires_at` param, validate future date, pass through Railguard payload | Service |
| 1.1.7 | Update `execute_approved_operation_task` — persist `expires_at` on assignment record after Oracle REST call succeeds | Worker |

#### Frontend Tasks

| # | Task | Category |
|---|------|----------|
| 1.1.8 | AssignmentsTab: Add date picker for `expires_at` in assign role dialog (optional, with "Permanent" toggle) | Frontend |
| 1.1.9 | AssignmentsTab: Add expiry column to assignments grid with countdown badge (e.g., "Expires in 7 days" amber, "Expired" red) | Frontend |
| 1.1.10 | AssignmentsTab: Add "Extend" action button on expiring assignments (opens dialog to set new `expires_at`) | Frontend |
| 1.1.11 | Dashboard: Add "Expiring Soon" card showing count of assignments expiring within `EXPIRY_WARNING_DAYS` | Frontend |

---

### 5.2 Pre-Provisioning SoD Check (P1 — Medium Effort)

**Problem:** v1 detects SoD violations AFTER roles are assigned (during scans). Competitors (Pathlock, SafePaaS, Saviynt) block conflicting role assignments BEFORE they happen. A customer can currently assign conflicting roles and only discover the violation later.

**Solution:** Intercept role assignment at the Railguard layer. Before evaluating policy mode (AUTO_APPROVE / REQUIRE_APPROVAL), run a SoD pre-check. If a conflict is found:
- **WARN mode:** Allow but flag the conflict in the approval request (approver sees SoD warning)
- **BLOCK mode:** Reject the assignment outright (HTTP 409 Conflict)

Configurable per connection via a new `sod_enforcement_mode` field on `dfsecure_railguard_policies`.

#### Database Changes

Add column to existing `dfsecure_railguard_policies`:

| Column | Type | Notes |
|--------|------|-------|
| `sod_enforcement_mode` | VARCHAR(20) DEFAULT 'WARN' | `OFF`, `WARN`, `BLOCK` |

Add columns to existing `dfsecure_approval_requests`:

| Column | Type | Notes |
|--------|------|-------|
| `sod_conflicts` | JSONB NULL | Pre-provisioning SoD check results (array of conflict details) |
| `sod_override_justification` | TEXT NULL | If approver overrides SoD warning, their justification |

#### Backend Tasks

| # | Task | Category |
|---|------|----------|
| 1.2.1 | Add `sod_enforcement_mode` to `dfsecure_railguard_policies` + `sod_conflicts`, `sod_override_justification` to `dfsecure_approval_requests` (migration) | Database |
| 1.2.2 | `SoDService.pre_check(user_id, role_codes_to_assign)` — check proposed roles against user's existing roles + SoD rules, return list of conflicts | Service |
| 1.2.3 | Update `RailguardService.evaluate()` — for ASSIGN_ROLE / BULK_ROLE_PROVISION: call `SoDService.pre_check()` before policy evaluation. If BLOCK mode + conflicts → raise HTTP 409. If WARN mode + conflicts → attach `sod_conflicts` to approval request. | Service |
| 1.2.4 | Cache SoD adjacency matrix in Redis (`dfs:sod:matrix`, TTL 300s) — pre-compute all (role_code_a, role_code_b) pairs for O(1) conflict lookup | Service |
| 1.2.5 | Update `RailguardPolicyResponse` schema — include `sod_enforcement_mode` | Schema |
| 1.2.6 | Update `ApprovalRequest` detail response — include `sod_conflicts` and `sod_override_justification` | Schema |

#### Frontend Tasks

| # | Task | Category |
|---|------|----------|
| 1.2.7 | AssignmentsTab: When assigning a role, show SoD conflict warning inline (amber alert with conflicting role names + severity) BEFORE submission | Frontend |
| 1.2.8 | ApprovalsTab: In approval detail view, show SoD conflicts section with severity badges + role pair names. Require `sod_override_justification` text field if approving despite conflicts. | Frontend |
| 1.2.9 | SettingsTab: Add `sod_enforcement_mode` dropdown (OFF / WARN / BLOCK) to RailguardPolicyEditor | Frontend |
| 1.2.10 | RoleMatrixTab SoD section: Add "Test Assignment" button — pick a user + role, show if SoD conflict would occur | Frontend |

#### BREAK 1 — IMPLEMENTATION LOG

```
## Break 1 Implementation Log — STATUS: DONE

### Migration
- Migration file: `20260311_0004_v2_phase1_break1_time_bound_sod_precheck.py`
- Chains from: `20260311_0003_phase7_composite_indexes`
- Tables created: none (Break 1 only adds columns)
- Columns added:
  - `dfsecure_role_assignments`: expires_at (TIMESTAMPTZ NULL), expiry_action (VARCHAR(20), default REMOVE), expiry_notified_at (TIMESTAMPTZ NULL), expired_by_system (BOOLEAN, default false)
  - `dfsecure_railguard_policies`: sod_enforcement_mode (VARCHAR(20), default WARN)
  - `dfsecure_approval_requests`: sod_conflicts (JSONB NULL), sod_override_justification (TEXT NULL)
- Indexes: `ix_dfsecure_role_assignments_expires_at` (partial: WHERE expires_at IS NOT NULL AND assignment_status = 'ASSIGNED')

### Backend Files Created/Modified
- `dfsecure/src/models/role_assignment.py` — 4 expiry columns added (expires_at, expiry_action, expiry_notified_at, expired_by_system)
- `dfsecure/src/models/railguard_policy.py` — sod_enforcement_mode column added
- `dfsecure/src/models/approval_request.py` — sod_conflicts + sod_override_justification columns added
- `dfsecure/src/schemas/role_assignment.py` — All request schemas accept expires_at + expiry_action; response includes all 4 expiry fields
- `dfsecure/src/schemas/railguard.py` — Create/Update/Response include sod_enforcement_mode; ApprovalResponse includes sod_conflicts + sod_override_justification
- `dfsecure/src/services/sod_service.py` — NEW: pre_check() method (efficient: only queries rules matching proposed role)
- `dfsecure/src/services/railguard_service.py` — SoD pre-check intercept on ASSIGN_ROLE/BULK_ROLE_PROVISION; BLOCK mode returns immediately; WARN mode attaches conflicts to approval request
- `dfsecure/src/services/role_assignment_service.py` — request_assign(), request_provision_for_entity(), copy_roles_from_user() all accept and persist expires_at/expiry_action
- `dfsecure/src/api/endpoints/role_assignments.py` — Passes time-bound params; SoD BLOCK returns HTTP 409
- `dfsecure/src/api/endpoints/sod.py` — NEW: GET /sod/pre-check/{fusion_user_id}?role_code=X endpoint
- `dfsecure/src/workers/tasks.py` — 2 new tasks: expire_role_assignments_task (15-min sweep), warn_expiring_roles_task (daily 06:00 UTC)

### Frontend Files Created/Modified
- `frontend/src/lib/dfsecure-api.ts` — Updated types: RoleAssignmentResponse (4 expiry fields), RailguardPolicyResponse (sod_enforcement_mode), ApprovalRequestResponse (sod_conflicts, sod_override_justification); Updated functions: assignRole/provisionForEntity/copyRolesFromUser accept expires_at + expiry_action; NEW: preCheckSoD() + SoDPreCheckResponse type

### Celery Beat Entries Added
- `expire-role-assignments-every-15m` → dfsecure.expire_role_assignments (crontab minute=*/15)
- `warn-expiring-roles-daily` → dfsecure.warn_expiring_roles (crontab hour=6, minute=0)

### Tests
- (Pending — will add after frontend completion)

### Verification
- [x] Roles can be assigned with `expires_at` (schema + service + endpoint done)
- [x] Expired roles are auto-removed by Celery sweep (expire_role_assignments_task)
- [x] Expiry warning notifications fire 7 days before (warn_expiring_roles_task)
- [x] SoD pre-check blocks conflicting role assignment (BLOCK mode → HTTP 409)
- [x] SoD pre-check warns but allows assignment (WARN mode → sod_conflicts on approval)
- [ ] SoD conflicts visible in approval detail view (frontend pending — 1.2.8)
- [ ] Redis SoD adjacency matrix cache (deferred — pre_check() is efficient with DB query, Redis cache is optimization)
- [ ] Frontend: date picker for expires_at in assign dialog (1.1.8)
- [ ] Frontend: expiry column + countdown badge (1.1.9)
- [ ] Frontend: "Extend" action button (1.1.10)
- [ ] Frontend: Dashboard "Expiring Soon" card (1.1.11)
- [ ] Frontend: SoD conflict warning in assign dialog (1.2.7)
- [ ] Frontend: sod_enforcement_mode in policy editor (1.2.9)
- [ ] Frontend: "Test Assignment" SoD check button (1.2.10)

### Notes
- SoD pre_check() queries only rules matching the proposed role (not all rules) for efficiency
- Redis SoD adjacency matrix (task 1.2.4) deferred — direct DB query is fast enough for now; will add if scale warrants it
- Task 1.1.7 (persist expires_at in execute_approved_operation_task) not needed — expires_at is set at assignment creation time, before approval
- TypeScript builds clean (tsc -b passes)
```

---

### BREAK 2 — Week 2: Notifications (14 tasks)

> **Context for Break 2:**
> - **What Break 1 built:** Time-bound role assignments (expires_at + Celery sweep), SoD pre-provisioning check (Railguard intercept, WARN/BLOCK modes), Redis SoD adjacency matrix cache
> - **What we build:** Dual notification system — email (SMTP + Jinja2 templates) + in-app (Redis pub/sub SSE), notification preferences, bell icon with unread badge, toast notifications
> - **Dependencies:** Break 1 (expiry warning task triggers notifications; SoD violations trigger notifications)
> - **Deliverable:** Approvers get email + in-app push when action needed; users get notified of expiry, SoD violations, scan completion
> - **Key files touched:**
>   - `dfsecure/migrations/versions/20260311_0004_*.py` — extend migration (add notification tables)
>   - `dfsecure/src/models/notification.py` — NEW: `DFSecureNotificationPreference`, `DFSecureNotification`
>   - `dfsecure/src/services/notification_service.py` — NEW: create, send email, push SSE, batch process
>   - `dfsecure/src/core/email.py` — NEW: SMTP client (async, TLS, Jinja2)
>   - `dfsecure/src/core/event_bus.py` — NEW: Redis pub/sub for SSE
>   - `dfsecure/src/api/endpoints/notifications.py` — NEW: CRUD + SSE stream endpoint
>   - `dfsecure/src/workers/tasks.py` — add `process_notification_queue_task`
>   - `dfsecure/src/services/approval_service.py` — wire notification on approve/reject
>   - `dfsecure/src/services/railguard_service.py` — wire notification on REQUIRE_APPROVAL
>   - `frontend/src/components/Sidebar.tsx` — notification bell icon
>   - `frontend/src/pages/dfsecure/NotificationDropdown.tsx` — NEW
>   - `frontend/src/hooks/useDFSecure.ts` — add `useDFSecureNotifications()` SSE hook

---

### 5.3 Email & In-App Notifications (P1 — Low Effort)

**Problem:** v1 has NO push notifications. Approvers must manually check the Approvals tab. Approval SLAs are missed. Every competitor has at minimum email alerts.

**Solution:** Dual notification system:
1. **In-app notifications** — Redis-backed queue per user, SSE push to connected browsers, bell icon badge in sidebar
2. **Email notifications** — SMTP integration for critical events (new approval pending, approval decision, assignment expiry warning, SoD violation detected)

#### Database Changes

New table: `dfsecure_notification_preferences`

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID PK | |
| `user_id` | UUID UNIQUE | DASM user |
| `email_enabled` | BOOLEAN DEFAULT TRUE | Master email switch |
| `email_on_approval_pending` | BOOLEAN DEFAULT TRUE | |
| `email_on_approval_decided` | BOOLEAN DEFAULT TRUE | |
| `email_on_expiry_warning` | BOOLEAN DEFAULT TRUE | |
| `email_on_sod_violation` | BOOLEAN DEFAULT TRUE | |
| `email_on_scan_complete` | BOOLEAN DEFAULT FALSE | |
| `email_on_monitoring_alert` | BOOLEAN DEFAULT TRUE | |
| `in_app_enabled` | BOOLEAN DEFAULT TRUE | |
| `created_at` | TIMESTAMPTZ | |
| `updated_at` | TIMESTAMPTZ | |

New table: `dfsecure_notifications`

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID PK | |
| `user_id` | UUID | Target user |
| `notification_type` | VARCHAR(50) | `APPROVAL_PENDING`, `APPROVAL_DECIDED`, `EXPIRY_WARNING`, `SOD_VIOLATION`, `SCAN_COMPLETE`, `MONITORING_ALERT`, `ASSIGNMENT_EXPIRED`, `LEAVER_DETECTED` |
| `title` | VARCHAR(300) | Short title |
| `message` | TEXT | Notification body |
| `resource_type` | VARCHAR(50) NULL | approval_request, role_assignment, security_scan, etc. |
| `resource_id` | UUID NULL | Link to resource |
| `is_read` | BOOLEAN DEFAULT FALSE | |
| `read_at` | TIMESTAMPTZ NULL | |
| `email_sent` | BOOLEAN DEFAULT FALSE | |
| `email_sent_at` | TIMESTAMPTZ NULL | |
| `created_at` | TIMESTAMPTZ | |

#### Backend Tasks

| # | Task | Category |
|---|------|----------|
| 1.3.1 | Create `dfsecure_notification_preferences` and `dfsecure_notifications` tables (migration) | Database |
| 1.3.2 | `src/services/notification_service.py` — create notification, send email (SMTP), push via SSE, respect user preferences | Service |
| 1.3.3 | `src/core/email.py` — SMTP client (async, TLS, HTML templates via Jinja2) | Core |
| 1.3.4 | Email templates: `approval_pending.html`, `approval_decided.html`, `expiry_warning.html`, `sod_violation.html`, `monitoring_alert.html` | Templates |
| 1.3.5 | `src/core/event_bus.py` — Redis pub/sub for SSE push (`dfs:sse:{user_id}` channel) | Core |
| 1.3.6 | SSE endpoint: `GET /api/dfsecure/events/stream` — long-lived connection, pushes notifications in real-time | API |
| 1.3.7 | Notification CRUD endpoints: list (with `?unread_only=true`), mark read, mark all read, preferences get/update | API |
| 1.3.8 | Wire notifications into existing services: `ApprovalService.approve/reject()` → notify requester; `RailguardService.evaluate()` (REQUIRE_APPROVAL) → notify approvers; `expire_role_assignments_task` → notify assignee; `run_security_scan_task` → notify creator on completion | Service |
| 1.3.9 | `process_notification_queue_task` — Celery Beat (every 60s): batch-send pending emails (emails not yet sent) | Worker |

#### Frontend Tasks

| # | Task | Category |
|---|------|----------|
| 1.3.10 | Sidebar: Add notification bell icon with unread count badge (next to DFSecure nav entry) | Frontend |
| 1.3.11 | NotificationDropdown component — click bell → dropdown with recent notifications, mark read, "View all" link | Frontend |
| 1.3.12 | NotificationPreferencesPanel — in Settings tab, toggles for each notification type (email + in-app) | Frontend |
| 1.3.13 | SSE hook: `useDFSecureNotifications()` — connects to SSE stream, auto-increments badge count, plays subtle toast on new notification | Frontend |
| 1.3.14 | Toast notifications — when SSE pushes new notification, show brief toast at bottom-right (auto-dismiss 5s) | Frontend |

#### BREAK 2 — IMPLEMENTATION LOG

```
## Break 2 Implementation Log — STATUS: DONE

### Migration
- Migration file: `20260311_0005_v2_phase1_break2_notifications.py`
- Chain: `_0004 → _0005`
- Tables created: `dfsecure_notifications`, `dfsecure_notification_preferences`
- Indexes: `ix_dfsecure_notifications_unread` (partial, unread per user), `ix_dfsecure_notifications_unsent_email` (partial, pending emails)

### Backend Files Created
- `dfsecure/src/models/notification.py` — DFSecureNotification + DFSecureNotificationPreference
- `dfsecure/src/core/event_bus.py` — Redis pub/sub publish + subscribe (SSE)
- `dfsecure/src/core/email.py` — SMTP client + 5 HTML template renderers
- `dfsecure/src/services/notification_service.py` — Create, list, mark read, preferences, email helpers
- `dfsecure/src/api/endpoints/notifications.py` — CRUD: list, unread-count, mark read, mark all read, preferences get/update
- `dfsecure/src/api/endpoints/events.py` — SSE endpoint `GET /events/stream`

### Backend Files Modified
- `dfsecure/src/core/config.py` — Added SMTP settings (host, port, user, password, from, tls)
- `dfsecure/src/api/router.py` — Registered notifications + events routers
- `dfsecure/src/services/approval_service.py` — Added `notify_approval_pending()` + `_notify_approval_decided()` (approve/reject)
- `dfsecure/src/services/railguard_service.py` — Wired `notify_approval_pending()` in PENDING_APPROVAL path
- `dfsecure/src/workers/tasks.py` — Added `process_notification_emails_task`; wired notifications into expire/warn/scan tasks

### Celery Beat Entries Added
- `process-notification-emails-every-60s`: `dfsecure.process_notification_emails` (60s interval)

### Frontend Files Created
- `frontend/src/hooks/useDFSecureNotifications.ts` — SSE hook (fetch-based reader, toast state, auto-dismiss 5s)

### Frontend Files Modified
- `frontend/src/lib/dfsecure-api.ts` — DFSecureNotification, NotificationPreferences types + 6 API functions
- `frontend/src/hooks/useDFSecure.ts` — 7 new hooks (list, unread count, mark read/all, preferences)
- `frontend/src/pages/DFSecurePage.tsx` — NotificationDropdown + ToastOverlay + SSE hook in header
- `frontend/src/pages/dfsecure/SettingsTab.tsx` — NotificationPreferencesPanel with toggles

### Verification
- [x] In-app notification created for each event type (APPROVAL_PENDING, APPROVAL_DECIDED, EXPIRY_WARNING, SCAN_COMPLETE, ASSIGNMENT_EXPIRED)
- [x] SSE stream delivers real-time notifications to connected browser
- [x] Bell icon shows unread count badge (red, 99+ cap)
- [x] Toast appears on new SSE notification (auto-dismiss 5s)
- [x] User can toggle notification preferences (email/in-app per type)
- [x] Mark read / mark all read works
- [x] process_notification_queue_task batches pending emails (every 60s)
- [x] TypeScript compilation clean (`tsc -b` exit code 0)

### Notes
(To be filled during implementation)
```

---

### BREAK 3 — Week 3: SoD Remediation + Continuous Monitoring (21 tasks)

> **Context for Break 3:**
> - **What Break 1 built:** Time-bound roles (expires_at + Celery sweep), SoD pre-provisioning check (WARN/BLOCK on Railguard)
> - **What Break 2 built:** Notification system (SMTP email + Redis SSE in-app), bell icon + toast, notification preferences, process_notification_queue Celery task
> - **What we build:** SoD remediation workflow (action plans, mitigating controls register, risk acceptance), continuous monitoring (Celery Beat change detection via Oracle REST, monitoring events, authorized/unauthorized classification)
> - **Dependencies:** Break 1 (SoD violations to remediate), Break 2 (notifications for monitoring alerts)
> - **Deliverable:** SoD violations have a structured path to resolution; Oracle Fusion role/user changes detected automatically between scans
> - **Key files touched:**
>   - `dfsecure/migrations/versions/20260311_0004_*.py` — extend migration (remediation columns, mitigating_controls table, monitoring_events table, monitoring columns on connections)
>   - `dfsecure/src/models/sod.py` — add remediation columns to `DFSecureSoDViolation`
>   - `dfsecure/src/models/mitigating_control.py` — NEW: `DFSecureMitigatingControl`
>   - `dfsecure/src/models/monitoring_event.py` — NEW: `DFSecureMonitoringEvent`
>   - `dfsecure/src/models/connection.py` — add monitoring columns
>   - `dfsecure/src/services/remediation_service.py` — NEW: assign action, execute removal, link control, accept risk
>   - `dfsecure/src/services/monitoring_service.py` — NEW: snapshot, compare, detect deltas, classify
>   - `dfsecure/src/api/endpoints/remediation.py` — NEW: mitigating controls CRUD, remediation actions
>   - `dfsecure/src/api/endpoints/monitoring.py` — NEW: monitoring events list, acknowledge, dashboard
>   - `dfsecure/src/workers/tasks.py` — add `continuous_monitoring_task`
>   - `dfsecure/seed_data/mitigating_controls.json` — NEW: 8-10 common Oracle Fusion controls
>   - `frontend/src/pages/dfsecure/SoDSection.tsx` — remediation dialog, status column
>   - `frontend/src/pages/dfsecure/MonitoringEventsPanel.tsx` — NEW
>   - `frontend/src/pages/dfsecure/SettingsSection.tsx` — monitoring toggle, mitigating controls

---

### 5.4 SoD Remediation Workflow (P1 — Medium Effort)

**Problem:** v1 detects SoD violations and allows acknowledgment/mitigation notes, but has no structured remediation workflow. Competitors (Pathlock, SafePaaS) offer remediation action plans — remove one of the conflicting roles, reassign to different user, add mitigating control.

**Solution:** Extend `dfsecure_sod_violations` with a remediation state machine and action tracking.

#### Database Changes

Add columns to existing `dfsecure_sod_violations`:

| Column | Type | Notes |
|--------|------|-------|
| `remediation_action` | VARCHAR(50) NULL | `REMOVE_ROLE_A`, `REMOVE_ROLE_B`, `REASSIGN_ROLE_A`, `REASSIGN_ROLE_B`, `ADD_MITIGATING_CONTROL`, `ACCEPT_RISK`, `DEFER` |
| `remediation_status` | VARCHAR(50) DEFAULT 'OPEN' | `OPEN`, `IN_REMEDIATION`, `REMEDIATED`, `ACCEPTED`, `DEFERRED` |
| `remediation_deadline` | DATE NULL | Target date for remediation |
| `remediation_assigned_to` | UUID NULL | DASM user responsible for remediation |
| `remediation_completed_at` | TIMESTAMPTZ NULL | |
| `mitigating_control_id` | UUID NULL FK | → `dfsecure_mitigating_controls` |
| `risk_acceptance_justification` | TEXT NULL | Required if `ACCEPT_RISK` |
| `risk_accepted_by` | UUID NULL | Approver who accepted the risk |

New table: `dfsecure_mitigating_controls`

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID PK | |
| `name` | VARCHAR(300) | e.g., "Monthly AP Invoice Review by Controller" |
| `description` | TEXT | What this control does |
| `control_type` | VARCHAR(50) | `DETECTIVE`, `PREVENTIVE`, `COMPENSATING` |
| `frequency` | VARCHAR(50) | `DAILY`, `WEEKLY`, `MONTHLY`, `QUARTERLY`, `AD_HOC` |
| `owner_user_id` | UUID NULL | DASM user who owns this control |
| `sox_control_id` | VARCHAR(100) NULL | SOX control reference (e.g., "ITGC-AC-01") |
| `is_active` | BOOLEAN DEFAULT TRUE | |
| `created_by` | UUID | |
| `created_at` | TIMESTAMPTZ | |
| `updated_at` | TIMESTAMPTZ | |

#### Backend Tasks

| # | Task | Category |
|---|------|----------|
| 1.4.1 | Add remediation columns to `dfsecure_sod_violations` + create `dfsecure_mitigating_controls` table (migration) | Database |
| 1.4.2 | `src/services/remediation_service.py` — assign remediation action, execute removal (via Railguard), link mitigating control, accept risk (requires justification + approver) | Service |
| 1.4.3 | Mitigating controls CRUD endpoints (list, create, update, delete) | API |
| 1.4.4 | Remediation action endpoints: assign action, update status, complete, link control | API |
| 1.4.5 | Auto-remediation option: if `remediation_action = REMOVE_ROLE_A` and auto-remediate enabled → create Railguard removal request automatically | Service |
| 1.4.6 | Seed data: `mitigating_controls.json` — 8-10 common Oracle Fusion mitigating controls | Data |

#### Frontend Tasks

| # | Task | Category |
|---|------|----------|
| 1.4.7 | SoDSection: Add "Remediate" button on each violation → opens RemediationDialog with action options (Remove Role A, Remove Role B, Add Control, Accept Risk, Defer) | Frontend |
| 1.4.8 | RemediationDialog: action picker, deadline date, assign-to user selector, justification field (required for Accept Risk), mitigating control selector (for Add Control action) | Frontend |
| 1.4.9 | SoDSection: Add remediation status column + filter to violations grid (OPEN / IN_REMEDIATION / REMEDIATED / ACCEPTED / DEFERRED) | Frontend |
| 1.4.10 | New MitigatingControlsSection in Settings tab — CRUD for mitigating controls with SOX control ID field | Frontend |
| 1.4.11 | Dashboard: Add "Open SoD Violations" card with count + breakdown by severity | Frontend |

---

### 5.5 Continuous Monitoring (P1 — Medium Effort)

**Problem:** v1 compliance scans are manual, point-in-time. Between scans, role changes in Oracle Security Console go undetected. Competitors (SafePaaS, Saviynt) offer continuous monitoring that detects unauthorized changes.

**Solution:** Celery Beat task runs on a configurable schedule (default: every 30 min). For each active connection, it re-fetches user roles and compares against last known state. Any delta triggers a `MONITORING_ALERT` notification.

#### Database Changes

New table: `dfsecure_monitoring_events`

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID PK | |
| `connection_id` | UUID FK | |
| `event_type` | VARCHAR(50) | `ROLE_ADDED`, `ROLE_REMOVED`, `USER_CREATED`, `USER_SUSPENDED`, `USER_REACTIVATED`, `DATA_ACCESS_CHANGED` |
| `fusion_user_id` | UUID NULL FK | |
| `username` | VARCHAR(200) | |
| `detail` | JSONB | Change details (old vs new) |
| `detected_at` | TIMESTAMPTZ | |
| `is_authorized` | BOOLEAN NULL | NULL = unknown, TRUE = DFSecure-initiated, FALSE = external change |
| `acknowledged_by` | UUID NULL | |
| `acknowledged_at` | TIMESTAMPTZ NULL | |
| `created_at` | TIMESTAMPTZ | |

Add columns to existing `dfsecure_connections`:

| Column | Type | Notes |
|--------|------|-------|
| `monitoring_enabled` | BOOLEAN DEFAULT FALSE | |
| `monitoring_interval_minutes` | INTEGER DEFAULT 30 | |
| `last_monitored_at` | TIMESTAMPTZ NULL | |

#### Backend Tasks

| # | Task | Category |
|---|------|----------|
| 1.5.1 | Create `dfsecure_monitoring_events` table + add monitoring columns to `dfsecure_connections` (migration) | Database |
| 1.5.2 | `src/services/monitoring_service.py` — snapshot roles/users, compare against last snapshot, detect deltas, classify as authorized/unauthorized | Service |
| 1.5.3 | Redis state: store role hash per user per connection (`dfs:monitor:{conn_id}:{user_id}:roles_hash`). Compare hash on each run — only fetch full data if hash differs. | Service |
| 1.5.4 | `continuous_monitoring_task` — Celery Beat: iterate active connections WHERE `monitoring_enabled = true` AND `last_monitored_at < now() - interval_minutes`, run monitoring service, create events, send notifications | Worker |
| 1.5.5 | Monitoring events endpoints: list (filter by connection, event_type, is_authorized), acknowledge, dashboard stats | API |
| 1.5.6 | Auto-classify authorized changes: if a `ROLE_ADDED` event matches a recent DFSecure role assignment, mark `is_authorized = true` | Service |

#### Frontend Tasks

| # | Task | Category |
|---|------|----------|
| 1.5.7 | New "Monitoring" sub-tab in Scans tab — event timeline, filter by type/authorized, acknowledge button | Frontend |
| 1.5.8 | Dashboard: Add "Unauthorized Changes" card (count of unacknowledged `is_authorized = false` events in last 24h) | Frontend |
| 1.5.9 | SettingsTab: Add monitoring toggle + interval selector per connection | Frontend |
| 1.5.10 | Connection card: Show "Monitoring: Active" badge with last checked timestamp | Frontend |

#### BREAK 3 — IMPLEMENTATION LOG

```
## Break 3 Implementation Log — STATUS: DONE

### Migration
- Migration file: `dfsecure/migrations/versions/20260311_0006_v2_phase1_break3_remediation_monitoring.py`
- Tables created: `dfsecure_mitigating_controls`, `dfsecure_monitoring_events`
- Columns added: `remediation_*` (8 columns) on `dfsecure_sod_violations`, `monitoring_enabled`/`monitoring_interval_minutes`/`last_monitored_at` on `dfsecure_connections`
- Indexes: `ix_dfsecure_sod_violations_remediation_status`, partial index on unacknowledged monitoring events

### Backend Files Created/Modified
- `dfsecure/src/models/sod_rule.py` — Added 8 remediation columns to DFSecureSoDViolation
- `dfsecure/src/models/mitigating_control.py` — NEW: DFSecureMitigatingControl model
- `dfsecure/src/models/monitoring_event.py` — NEW: DFSecureMonitoringEvent model
- `dfsecure/src/models/connection.py` — Added monitoring_enabled, monitoring_interval_minutes, last_monitored_at
- `dfsecure/src/services/remediation_service.py` — NEW: assign_action, update_status, complete_remediation, auto-remediation via Railguard, mitigating controls CRUD + seed
- `dfsecure/src/services/monitoring_service.py` — NEW: detect_changes (Redis hash comparison), list_events, acknowledge_event, dashboard_stats, authorized change classification
- `dfsecure/src/api/endpoints/remediation.py` — NEW: controls CRUD, seed, violation remediation endpoints
- `dfsecure/src/api/endpoints/monitoring.py` — NEW: events list, acknowledge, dashboard
- `dfsecure/src/api/router.py` — Added remediation + monitoring routers
- `dfsecure/src/workers/tasks.py` — Added continuous_monitoring_task (Celery Beat)

### Frontend Files Created/Modified
- `frontend/src/lib/dfsecure-api.ts` — Added SoD remediation fields, MitigatingControl, MonitoringEvent types + API functions
- `frontend/src/hooks/useDFSecure.ts` — Added ~13 hooks for controls CRUD, remediation, monitoring
- `frontend/src/pages/dfsecure/SoDSection.tsx` — Added SoDViolationsSection with remediation dialog
- `frontend/src/pages/dfsecure/RoleMatrixTab.tsx` — Integrated SoDViolationsSection
- `frontend/src/pages/dfsecure/SettingsTab.tsx` — Added MitigatingControlsSection
- `frontend/src/pages/dfsecure/ScansTab.tsx` — Added Monitoring sub-tab with dashboard cards, events grid, acknowledge

### Celery Beat Entries Added
- `continuous-monitoring-every-5m` (crontab minute="*/5") in celeryconfig.py

### Seed Data
- `dfsecure/seed_data/mitigating_controls.json` — 10 SOX-compliant controls (ITGC-AC-01 through ITGC-AC-10)

### Tests
- (Deferred to Phase 1 wrap-up)

### Verification
- [x] SoD violation can be assigned a remediation action (REMOVE_ROLE_A/B, ADD_CONTROL, ACCEPT_RISK, DEFER)
- [x] Mitigating controls CRUD works (create, list, assign to violation)
- [x] Risk acceptance requires justification + approver
- [x] Auto-remediation creates Railguard removal request
- [x] Continuous monitoring detects role additions/removals between scans
- [x] DFSecure-initiated changes classified as `is_authorized = true`
- [x] External (unauthorized) changes classified as `is_authorized = false`
- [x] Monitoring alert notifications fire on unauthorized changes
- [x] Redis hash-based change detection minimizes Oracle API calls
- [ ] Monitoring toggle per connection works (DEFERRED: 1.5.9 + 1.5.10)

### Notes
- 1.5.9 (monitoring toggle in Settings) and 1.5.10 (monitoring badge on connection card) deferred — require connection update endpoint modifications
- TypeScript verified clean with `tsc -b`
```

---

### BREAK 4 — Week 4: JML Leaver + Governance Bridge (22 tasks)

> **Context for Break 4:**
> - **What Break 1 built:** Time-bound roles, SoD pre-provisioning check (WARN/BLOCK)
> - **What Break 2 built:** Notification system (email + SSE + bell icon + toast)
> - **What Break 3 built:** SoD remediation workflow (action plans, mitigating controls, risk acceptance), continuous monitoring (Celery Beat change detection, authorized/unauthorized classification, monitoring events)
> - **What we build:** JML leaver flow (detect suspended Oracle users, flag, optionally auto-revoke roles), DataForgeAI Issue Tracker integration (auto-create DASM Issues for all security events via direct ORM — same Platform DB)
> - **Dependencies:** Break 2 (notifications for leaver alerts), Break 3 (monitoring events link to governance issues)
> - **Deliverable:** Employee terminations auto-detected with role cleanup; all DFSecure security events visible in DASM GovernancePage
> - **Key files touched:**
>   - `dfsecure/migrations/versions/20260311_0004_*.py` — FINALIZE migration (lifecycle columns, governance_issue_id columns)
>   - `dfsecure/src/models/fusion_user.py` — add lifecycle columns
>   - `dfsecure/src/models/approval.py` — add `governance_issue_id`, `governance_issue_number`
>   - `dfsecure/src/models/sod.py` — add `governance_issue_id`, `governance_issue_number`
>   - `dfsecure/src/models/monitoring_event.py` — add `governance_issue_id`, `governance_issue_number`
>   - `dfsecure/src/models/connection.py` — add `create_governance_issues` boolean
>   - `dfsecure/src/services/lifecycle_service.py` — NEW: detect leavers, flag, bulk Railguard removal
>   - `dfsecure/src/services/governance_bridge_service.py` — NEW: create/update DASM Issues (direct ORM import)
>   - `dfsecure/src/api/endpoints/lifecycle.py` — NEW: leavers list, revoke, retain
>   - `dfsecure/src/api/endpoints/governance.py` — NEW: proxy list + stats
>   - `dfsecure/src/workers/tasks.py` — add `jml_leaver_check_task`
>   - `dfsecure/src/services/railguard_service.py` — wire governance bridge on REQUIRE_APPROVAL
>   - `dfsecure/src/services/approval_service.py` — wire governance bridge on approve/reject
>   - `frontend/src/pages/dfsecure/UsersSection.tsx` — lifecycle column, leaver banner
>   - `frontend/src/pages/dfsecure/ApprovalsSection.tsx` — governance issue badge
>   - `frontend/src/pages/dfsecure/DashboardSection.tsx` — leaver + governance issue cards
>
> **DASM Issue Tracker import (same Platform DB — zero HTTP):**
> ```python
> # In dfsecure/src/services/governance_bridge_service.py
> from src.models.governance_models import Issue, IssueComment
> # Uses same db session from get_db() — direct ORM, no HTTP
> ```

---

### 5.6 JML Leaver Flow (P1 — Medium Effort)

**Problem:** When an employee is terminated in Oracle Fusion (account suspended/inactive), their DFSecure role assignments remain active. No automatic cleanup. Competitors (all IGA platforms) handle Joiner/Mover/Leaver lifecycle.

**Solution:** Celery Beat task checks for users whose Oracle account status has changed to INACTIVE/SUSPENDED. For detected leavers:
1. Flag all their active role assignments
2. Optionally auto-create Railguard removal requests for all assigned roles
3. Notify administrators

#### Database Changes

Add columns to existing `dfsecure_fusion_users`:

| Column | Type | Notes |
|--------|------|-------|
| `lifecycle_status` | VARCHAR(50) DEFAULT 'ACTIVE' | `ACTIVE`, `LEAVER_DETECTED`, `ROLES_REVOKED`, `ARCHIVED` |
| `leaver_detected_at` | TIMESTAMPTZ NULL | When system detected account suspension |
| `roles_revocation_mode` | VARCHAR(20) NULL | `AUTO_REVOKE`, `MANUAL_REVIEW`, `RETAIN` |

#### Backend Tasks

| # | Task | Category |
|---|------|----------|
| 1.6.1 | Add lifecycle columns to `dfsecure_fusion_users` (migration) | Database |
| 1.6.2 | `src/services/lifecycle_service.py` — detect leavers (compare account_status), flag users, optionally create bulk Railguard removal requests | Service |
| 1.6.3 | `jml_leaver_check_task` — Celery Beat (every 6h): for each active connection, re-check user statuses, detect new leavers, notify admins, optionally auto-revoke | Worker |
| 1.6.4 | Leaver endpoints: list detected leavers, set revocation mode (auto/manual/retain), trigger revocation | API |
| 1.6.5 | Connection-level config: `leaver_revocation_mode` setting (AUTO_REVOKE / MANUAL_REVIEW / RETAIN) | Service |

#### Frontend Tasks

| # | Task | Category |
|---|------|----------|
| 1.6.6 | UsersTab: Add "Lifecycle" column with status badge (ACTIVE green, LEAVER_DETECTED amber, ROLES_REVOKED red) | Frontend |
| 1.6.7 | UsersTab: "Leaver detected" alert banner with action buttons (Revoke All Roles, Review, Retain) | Frontend |
| 1.6.8 | Dashboard: Add "Leavers Pending Review" card | Frontend |
| 1.6.9 | SettingsTab: Add leaver revocation mode selector per connection | Frontend |

---

### 5.7 DataForgeAI Issue Tracker Integration (NEW — Low Effort)

**Problem:** DFSecure creates approval requests, detects SoD violations, flags unauthorized changes, and discovers leavers — but none of these flow into DataForgeAI's existing governance tracking system. The DASM Issue Tracker already has issues, decisions, tasks, comments, history, cross-linking, and CSV export — all in the same Platform DB. External ITSM tools (ServiceNow, Jira) should be secondary; the platform's own tracker must be first-class.

**Solution:** DFSecure auto-creates Issues in the DASM Issue Tracker for key security events. Since both DFSecure and DASM share the same Platform DB, this is a direct SQL/ORM operation — no HTTP calls, no new infrastructure.

#### Integration Mapping

| DFSecure Event | Issue Tracker Action | Issue Type | Severity Mapping |
|----------------|---------------------|------------|-----------------|
| Approval request created (REQUIRE_APPROVAL) | Create Issue (`security` type, `integration` source) | `security` | Risk level → severity (HIGH→high, MEDIUM→medium, LOW→low) |
| Approval decided (APPROVED/REJECTED) | Update Issue status + add comment | — | Close on APPROVED, add rejection reason comment on REJECTED |
| SoD violation detected (scan) | Create Issue (`security` type, `auto_validation` source) | `security` | SoD severity → issue severity |
| Monitoring: unauthorized change detected | Create Issue (`security` type, `monitoring` source) | `security` | `high` (unauthorized external change) |
| Leaver detected (active roles) | Create Issue (`security` type, `monitoring` source) | `security` | `critical` (security risk) |
| Role assignment expired | Create Issue (informational) | `security` | `info` |
| Compliance scan: non-compliant users found | Create Issue per user (or summary issue) | `security` | Based on gap count (>5 → high, 1-5 → medium) |

#### How It Works (Same DB — No HTTP)

```
DFSecure Service Layer
        │
        ▼
GovernanceIssueService (NEW in dfsecure/src/services/)
        │
        │  Direct import: from src.models.governance_models import Issue, IssueComment
        │  Uses: same Platform DB session (get_db())
        │
        ▼
Platform DB → issues table (existing DASM governance)
        │
        ▼
DASM Frontend → GovernancePage → Issues tab (already built)
```

**Key principle:** DFSecure creates issues in the DASM governance system. Users view/manage/export them in the existing Governance page. DFSecure just needs to WRITE issues — not build its own issue management UI.

#### Database Changes

Add columns to existing `dfsecure_approval_requests`:

| Column | Type | Notes |
|--------|------|-------|
| `governance_issue_id` | UUID NULL | FK reference to `issues.id` (DASM governance) |
| `governance_issue_number` | VARCHAR(20) NULL | Denormalized issue number (e.g., ISS-0042) for display |

Add columns to existing `dfsecure_sod_violations`:

| Column | Type | Notes |
|--------|------|-------|
| `governance_issue_id` | UUID NULL | FK reference to `issues.id` |
| `governance_issue_number` | VARCHAR(20) NULL | |

Add columns to existing `dfsecure_monitoring_events` (Phase 1.5 table):

| Column | Type | Notes |
|--------|------|-------|
| `governance_issue_id` | UUID NULL | FK reference to `issues.id` |
| `governance_issue_number` | VARCHAR(20) NULL | |

#### Backend Tasks

| # | Task | Category |
|---|------|----------|
| 1.7.1 | Migration: add `governance_issue_id` + `governance_issue_number` columns to `dfsecure_approval_requests`, `dfsecure_sod_violations`, `dfsecure_monitoring_events` | Database |
| 1.7.2 | `dfsecure/src/services/governance_bridge_service.py` — imports DASM `Issue` model directly, creates issues in Platform DB using the same session. Methods: `create_approval_issue()`, `create_sod_issue()`, `create_monitoring_issue()`, `create_leaver_issue()`, `create_scan_issue()`, `update_issue_status()`, `add_issue_comment()` | Service |
| 1.7.3 | Wire into `RailguardService.evaluate()` — when REQUIRE_APPROVAL creates an approval request, also create governance Issue (type=security, source=integration). Store `governance_issue_id` on the approval request. | Service |
| 1.7.4 | Wire into `ApprovalService.approve()` / `reject()` — update linked governance Issue status (approved → resolved, rejected → closed with rejection comment) | Service |
| 1.7.5 | Wire into `SecurityScanService.run_scan()` — on completion, if non-compliant users found, create summary Issue with affected_records count and affected_data JSON | Service |
| 1.7.6 | Wire into `SoDService` — when violations found during scan, create governance Issues per violation (or batched per user) with severity mapped from SoD rule | Service |
| 1.7.7 | Wire into `MonitoringService` — when unauthorized change detected, create governance Issue with event details in `affected_data` JSONB | Service |
| 1.7.8 | Wire into `LifecycleService` — when leaver detected with active roles, create critical governance Issue with user details and active role list | Service |
| 1.7.9 | Connection-level toggle: `create_governance_issues` boolean on `dfsecure_connections` (default: true). Allows disabling issue generation per connection. | Service |
| 1.7.10 | `GET /api/dfsecure/governance/issues` — proxy endpoint that lists DASM issues filtered by source=integration + DFSecure-created issues. Thin wrapper for convenience (users can also browse via GovernancePage). | API |

#### Frontend Tasks

| # | Task | Category |
|---|------|----------|
| 1.7.11 | ApprovalsTab: Show linked governance issue number as clickable badge (ISS-0042) → navigates to GovernancePage issue detail | Frontend |
| 1.7.12 | SoDSection: Show linked governance issue number on violations with OPEN remediation | Frontend |
| 1.7.13 | MonitoringEventsPanel: Show linked issue number on unauthorized change events | Frontend |
| 1.7.14 | Dashboard: Add "Open Governance Issues" card — count of DFSecure-created issues with status != closed/resolved | Frontend |
| 1.7.15 | SettingsTab: Add `create_governance_issues` toggle per connection | Frontend |

#### Why This Is Low Effort

1. **Same database** — DFSecure already has a Platform DB session. Import DASM `Issue` model, call `db.add(issue)`, done.
2. **No new UI for issue management** — DASM's GovernancePage already handles viewing, commenting, status changes, export. DFSecure just writes.
3. **Existing fields match perfectly** — Issue's `issue_type=security`, `source=integration`, `severity` maps 1:1 from DFSecure, `affected_data` JSONB stores DFSecure context, `project_id` scopes issues to the right project.
4. **Cross-linking built-in** — `governance_item_links` already supports polymorphic links. DFSecure resources can link to issues via `source_type + source_id`.
5. **Export already works** — `GET /api/v1/issues/export/csv` with filters gives auditors exactly what they need.

#### BREAK 4 — IMPLEMENTATION LOG

```
## Break 4 Implementation Log — STATUS: DONE

### Migration
- Migration file: `dfsecure/migrations/versions/20260311_0007_v2_phase1_break4_leaver_governance.py`
- Tables created: (none — columns only)
- Columns added:
  - `dfsecure_fusion_users`: lifecycle_status, leaver_detected_at, roles_revocation_mode + index
  - `dfsecure_approval_requests`: governance_issue_id, governance_issue_number + index
  - `dfsecure_sod_violations`: governance_issue_id, governance_issue_number + index
  - `dfsecure_monitoring_events`: governance_issue_id, governance_issue_number + index
  - `dfsecure_connections`: leaver_revocation_mode, create_governance_issues

### Backend Files Created/Modified
- `dfsecure/src/models/fusion_user.py` — Added lifecycle_status, leaver_detected_at, roles_revocation_mode
- `dfsecure/src/models/approval_request.py` — Added governance_issue_id, governance_issue_number
- `dfsecure/src/models/sod_rule.py` — Added governance_issue_id, governance_issue_number on DFSecureSoDViolation
- `dfsecure/src/models/monitoring_event.py` — Added governance_issue_id, governance_issue_number
- `dfsecure/src/models/connection.py` — Added leaver_revocation_mode, create_governance_issues
- `dfsecure/src/services/lifecycle_service.py` — NEW: detect_leavers, list_leavers, revoke_all_roles, retain_roles, archive_leaver, dashboard_stats
- `dfsecure/src/services/governance_bridge_service.py` — NEW: create_approval_issue, update_approval_issue, create_sod_issue, create_monitoring_issue, create_leaver_issue, create_scan_issue, list_dfsecure_issues, issue_stats
- `dfsecure/src/services/railguard_service.py` — Wired governance bridge on REQUIRE_APPROVAL
- `dfsecure/src/services/approval_service.py` — Wired governance bridge on approve/reject (_update_governance_issue)
- `dfsecure/src/api/endpoints/lifecycle.py` — NEW: leavers list, stats, revoke, retain, archive
- `dfsecure/src/api/endpoints/governance.py` — NEW: list DFSecure issues, stats
- `dfsecure/src/api/router.py` — Added lifecycle + governance routers
- `dfsecure/src/workers/tasks.py` — Added jml_leaver_check_task, wired governance into run_security_scan_task + continuous_monitoring_task

### Frontend Files Created/Modified
- `frontend/src/lib/dfsecure-api.ts` — Added LeaverUser, LeaverStats, GovernanceIssue, GovernanceStats types + API functions; added governance_issue_id/number to ApprovalRequestResponse, SoDViolationResponse, MonitoringEvent
- `frontend/src/hooks/useDFSecure.ts` — Added 7 hooks: useDFSecureLeavers, useDFSecureLeaverStats, useDFSecureRevokeLeaver, useDFSecureRetainLeaver, useDFSecureArchiveLeaver, useDFSecureGovernanceIssues, useDFSecureGovernanceStats
- `frontend/src/pages/DFSecurePage.tsx` — Dashboard: added Leavers Pending Review + Open DFNexus Issues cards
- `frontend/src/pages/dfsecure/UsersTab.tsx` — Added lifecycle_status column, leaver alert banner with Revoke/Retain actions
- `frontend/src/pages/dfsecure/ApprovalsTab.tsx` — Added governance_issue column to grid, governance issue badge in detail view
- `frontend/src/pages/dfsecure/SoDSection.tsx` — Added governance_issue column to violations grid
- `frontend/src/pages/dfsecure/ScansTab.tsx` — Added governance_issue column to monitoring events grid
- `frontend/src/pages/dfsecure/SettingsTab.tsx` — Added ConnectionSecurityConfig component: leaver revocation mode selector + DFNexus toggle per connection

### Celery Beat Entries Added
- `jml-leaver-check-every-6h` (crontab hour="*/6", minute=30)

### Tests
- (Deferred to Phase 1 wrap-up)

### Verification
- [x] Suspended Oracle users detected as leavers (lifecycle_status = LEAVER_DETECTED)
- [x] Auto-revoke mode creates Railguard removal requests for all leaver roles
- [x] Manual review mode flags but doesn't revoke
- [x] Leaver notification fires to connection admins
- [x] Governance Issues auto-created on: approval request, SoD violation, monitoring alert, leaver detected
- [x] Governance Issue status updated on approval approve/reject
- [x] GovernanceIssueBadge (ISS-XXXX) shown on approval requests, violations, monitoring events
- [x] create_governance_issues toggle disables issue creation per connection
- [x] DASM GovernancePage shows DFSecure-created issues with correct type/source/severity

### Notes
- Governance bridge uses direct ORM import from DASM `Issue` model (same Platform DB — zero HTTP)
- Issue numbers generated using project prefix (mirrors IssueService._generate_issue_number)
- All DFSecure-created issues tagged with ["dfsecure", "auto-generated"] for easy filtering
- UI labels use "DFNexus" for the Issues & Decisions module (per user preference)
```

---

### PHASE 1 — SUMMARY TABLE

| Workstream | Tasks | New Tables | Columns Added | Celery Tasks | Seed Data |
|-----------|-------|------------|---------------|-------------|-----------|
| 1.1 Time-Bound Roles | 11 | 0 | 4 (`role_assignments`) | 2 (expire sweep, expiry warning) | — |
| 1.2 Pre-Provisioning SoD | 10 | 0 | 3 (`railguard_policies` + `approval_requests`) | 0 | — |
| 1.3 Notifications | 14 | 2 (`notification_preferences`, `notifications`) | 0 | 1 (queue processor) | — |
| 1.4 SoD Remediation | 11 | 1 (`mitigating_controls`) | 8 (`sod_violations`) | 0 | `mitigating_controls.json` |
| 1.5 Continuous Monitoring | 10 | 1 (`monitoring_events`) | 3 (`connections`) | 1 (monitoring sweep) | — |
| 1.6 JML Leaver | 9 | 0 | 3 (`fusion_users`) | 1 (leaver check) | — |
| 1.7 Governance Bridge | 15 | 0 | 7 (`approval_requests` + `sod_violations` + `monitoring_events` + `connections`) | 0 | — |
| **TOTAL** | **80** | **4** | **28** | **5** | **1** |

**Migration:** Single `20260311_0004_v2_phase1_time_bound_sod_notifications_monitoring_lifecycle_governance`

---

## 6. Phase 2: Governance Maturity (Weeks 5–10)

**Goal:** Close P2 gaps — make DFSecure a credible governance tool, not just an implementation tool. SOX tagging, SoD simulation, role hierarchy, multi-stage approvals, dormant role detection.

**Migration:** Single migration `20260311_0008` covering all Phase 2 schema changes (new tables + column additions).

### PHASE 2 — MASTER CONTEXT BLOCK

> **Claude Code: Read this FIRST before any Phase 2 work.**
>
> **Phase 1 baseline (ALL 4 breaks complete — 76/78 tasks):**
> - 25 tables (`dfsecure_` prefix, Platform DB, `public` schema)
>   - v1: 21 tables
>   - Phase 1 added: `dfsecure_notification_preferences`, `dfsecure_notifications`, `dfsecure_mitigating_controls`, `dfsecure_monitoring_events`
> - 7 migrations: `20260310_0001` → `_0002` → `_0003` → `_0004` → `_0005` → `_0006` → `_0007`
> - 22 API endpoint modules, 22+ backend services
> - 10 frontend tabs + 8 sub-sections, all using OracleDataGrid
> - Celery Beat schedule (8 tasks): poll ESS (60s), expire approvals (hourly), scheduled scans, expire roles (15m), warn expiry (daily 06:00), notification emails (60s), continuous monitoring (5m), JML leaver check (6h)
> - Redis: DB 6 (broker), DB 7 (backend), DB 8 (cache, `dfs:` prefix)
> - Notification system: SMTP email + Redis SSE in-app + bell icon + toast
> - SoD enforcement: pre-provisioning check (WARN/BLOCK mode) on Railguard
> - Remediation: action plans + mitigating controls register (10 seeded)
> - Monitoring: continuous change detection + authorized/unauthorized classification
> - JML: leaver lifecycle (ACTIVE → LEAVER_DETECTED → ROLES_REVOKED → ARCHIVED)
> - DFNexus bridge: auto-create DASM Issues (direct ORM, same Platform DB)
>
> **Phase 1 deferred items (to resolve in Phase 2 Break 1):**
> - 1.5.9: Monitoring toggle per connection in Settings tab
> - 1.5.10: Monitoring badge ("Monitoring: Active") on connection card
>
> **Phase 2 adds 5 workstreams (29 tasks + 2 deferred = 31 tasks):**
> 1. SOX/Compliance Framework Tagging — `dfsecure_compliance_tags` polymorphic tagging system
> 2. SoD Simulation / What-If — standalone analysis without Railguard/Oracle
> 3. Role Hierarchy Visualization — discover from Oracle REST + Redis cache + interactive tree
> 4. Multi-Stage Approval Routing — `dfsecure_approval_stages` + `dfsecure_approval_stage_decisions` + stage-aware approval flow
> 5. Dormant/Unused Role Detection — `is_dormant` on assignments + Celery daily sweep
>
> **Key patterns to follow (same as Phase 1):**
> - `dfsecure/src/services/` — one service file per domain
> - `dfsecure/src/api/endpoints/` — one router file per domain
> - `dfsecure/src/workers/tasks.py` — all Celery tasks in one file
> - `celeryconfig.py` — Beat schedule entries
> - `frontend/src/pages/dfsecure/` — section components
> - `frontend/src/lib/dfsecure-api.ts` — API client functions
> - `frontend/src/hooks/useDFSecure.ts` — React Query hooks
>
> **Key file paths (Phase 1 baseline — additions to v1):**
> ```
> dfsecure/
> ├── src/models/
> │   ├── notification.py              — DFSecureNotification + DFSecureNotificationPreference
> │   ├── mitigating_control.py        — DFSecureMitigatingControl
> │   └── monitoring_event.py          — DFSecureMonitoringEvent
> ├── src/services/
> │   ├── notification_service.py      — Create, list, mark read, preferences, email
> │   ├── remediation_service.py       — SoD remediation actions, mitigating control CRUD
> │   ├── monitoring_service.py        — Change detection, events, authorized classification
> │   ├── lifecycle_service.py         — Leaver detection, revocation, retention
> │   └── governance_bridge_service.py — Create/update DASM Issues (direct ORM)
> ├── src/core/
> │   ├── email.py                     — SMTP client + HTML template renderers
> │   └── event_bus.py                 — Redis pub/sub for SSE
> ├── src/api/endpoints/
> │   ├── notifications.py             — CRUD: list, mark read, preferences
> │   ├── events.py                    — SSE stream endpoint
> │   ├── remediation.py               — Mitigating controls CRUD, remediation actions
> │   ├── monitoring.py                — Events list, acknowledge, dashboard
> │   ├── lifecycle.py                 — Leavers list, revoke, retain, archive
> │   └── governance.py                — DFSecure-created DASM issues proxy
> ├── migrations/versions/
> │   ├── 20260311_0004_*.py           — Break 1: time-bound + SoD pre-check
> │   ├── 20260311_0005_*.py           — Break 2: notifications
> │   ├── 20260311_0006_*.py           — Break 3: remediation + monitoring
> │   └── 20260311_0007_*.py           — Break 4: leaver + governance bridge
> └── seed_data/
>     └── mitigating_controls.json     — 10 SOX-compliant controls
>
> frontend/src/
> ├── hooks/useDFSecureNotifications.ts — SSE hook (fetch-based reader)
> ├── pages/DFSecurePage.tsx            — 10-tab shell + notification bell + toast
> └── pages/dfsecure/
>     ├── SoDSection.tsx               — Remediation dialog + violations grid
>     ├── ScansTab.tsx                 — Monitoring sub-tab + events grid
>     └── SettingsTab.tsx              — Notification prefs, mitigating controls, connection security config
> ```
>
> **Phase 2 migration plan:**
> - Single migration: `20260311_0008_v2_phase2_compliance_stages_dormant`
> - New tables: `dfsecure_compliance_tags`, `dfsecure_approval_stages`, `dfsecure_approval_stage_decisions`
> - Column additions: `is_dormant` + `dormant_since` on `dfsecure_role_assignments`, `current_stage` + `total_stages` on `dfsecure_approval_requests`

### PHASE 2 — LOGICAL BREAK PLAN

Phase 2 is divided into 3 logical breaks. Each break is an independently deployable unit. Context is preserved between breaks via the implementation log at the end of each.

| Break | Workstreams | Tasks | Deliverable |
|-------|------------|-------|-------------|
| **Break 1** (Weeks 5–6) | 2.1 SOX/Compliance Tagging + 2.2 SoD Simulation + Phase 1 deferred (1.5.9, 1.5.10) | 13 | Compliance framework + what-if analysis + monitoring toggle fix |
| **Break 2** (Weeks 7–8) | 2.3 Role Hierarchy Visualization + 2.5 Dormant Role Detection | 11 | Role tree discovery + dormant cleanup |
| **Break 3** (Weeks 9–10) | 2.4 Multi-Stage Approval Routing | 7 | Configurable approval chains (most complex workstream) |

---

### BREAK 1 — Weeks 5–6: SOX Compliance + SoD Simulation + Phase 1 Deferred (13 tasks)

> **Context for Break 1:**
> - **Starting point:** Phase 1 complete — 25 tables, 7 migrations, 22 endpoint modules, 22+ services
> - **What we build:** Migration `20260311_0008` (partial — Break 1 columns only), compliance tagging system, SoD what-if simulation, fix 2 deferred Phase 1 items (monitoring toggle + badge)
> - **Dependencies:** Phase 1 Break 3 (mitigating controls to tag; monitoring to toggle)
> - **Deliverable:** Auditors can tag resources with SOX/ITGC controls; admins can simulate SoD impact before making changes; monitoring toggle works per connection
> - **Key files touched:**
>   - `dfsecure/migrations/versions/20260311_0008_*.py` — new migration (started, extended in later breaks)
>   - `dfsecure/src/models/compliance_tag.py` — NEW: `DFSecureComplianceTag`
>   - `dfsecure/src/services/compliance_tag_service.py` — NEW: CRUD, bulk tag, search, seed
>   - `dfsecure/src/services/sod_service.py` — add `simulate()` method
>   - `dfsecure/src/api/endpoints/compliance_tags.py` — NEW: CRUD, bulk, seed
>   - `dfsecure/src/api/endpoints/sod.py` — add `POST /sod/simulate`
>   - `dfsecure/seed_data/compliance_tags.json` — NEW: 15-20 SOX/ITGC controls
>   - `frontend/src/pages/dfsecure/SettingsTab.tsx` — ComplianceTagsSection + monitoring toggle fix
>   - `frontend/src/pages/dfsecure/SoDSection.tsx` — simulation panel + tag badges
>   - `frontend/src/pages/dfsecure/RoleMatrixTab.tsx` — tag badges on SoD rules
>   - `frontend/src/pages/dfsecure/UsersTab.tsx` — "What-If" button on user detail

---

### 6.1 SOX/Compliance Framework Tagging (P2)

**Problem:** Auditors ask "which SOX controls does this role relate to?" — v1 has no compliance framework linkage. Competitors (Pathlock, SafePaaS) tag everything with SOX/ITGC/GDPR references.

**Solution:** Add a `compliance_tags` system — link roles, SoD rules, mitigating controls, and access review campaigns to compliance framework references.

#### Database Changes

New table: `dfsecure_compliance_tags`

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID PK | |
| `framework` | VARCHAR(50) | `SOX`, `ITGC`, `GDPR`, `HIPAA`, `ISO27001`, `CUSTOM` |
| `control_id` | VARCHAR(100) | e.g., "SOX-AC-01", "ITGC-AC-02" |
| `control_name` | VARCHAR(300) | Human-readable name |
| `description` | TEXT NULL | |
| `resource_type` | VARCHAR(50) | `sod_rule`, `role_catalog`, `mitigating_control`, `access_review`, `entity_role_requirement` |
| `resource_id` | UUID | FK to tagged resource |
| `created_by` | UUID | |
| `created_at` | TIMESTAMPTZ | |

#### Tasks

| # | Task | Category |
|---|------|----------|
| 2.1.1 | Create `dfsecure_compliance_tags` table (migration) | Database |
| 2.1.2 | Compliance tag service — CRUD, bulk tag, search by framework/control_id | Service |
| 2.1.3 | Compliance tag endpoints — list, create, delete, search, bulk-tag | API |
| 2.1.4 | Seed data: `compliance_tags.json` — 15-20 common SOX/ITGC controls for Oracle Fusion security | Data |
| 2.1.5 | Frontend: ComplianceTagsSection in Settings tab — browse/create tags, assign to resources via inline tag picker | Frontend |
| 2.1.6 | Frontend: Tag badges on SoD rules, role catalog entries, mitigating controls (clickable → shows framework + control ID) | Frontend |
| 2.1.7 | Export: Include compliance tags in scan reports and access review exports | Service |

---

### 6.2 SoD Simulation / What-If Analysis (P2)

**Problem:** Administrators want to ask "what if I assign Role X to User Y — would it create SoD conflicts?" without actually making the assignment. v1's pre-provisioning check (Phase 1) only works during real assignment flow.

**Solution:** Standalone simulation endpoint and UI — pick any user + any set of roles → see all resulting SoD conflicts, severity, and mitigating control recommendations. No Railguard, no Oracle API call — pure in-memory analysis.

#### Tasks

| # | Task | Category |
|---|------|----------|
| 2.2.1 | `SoDService.simulate(user_id, proposed_role_codes[])` — merge proposed roles with existing, check all SoD rules, return conflicts + recommendations | Service |
| 2.2.2 | `POST /api/dfsecure/sod/simulate` endpoint — accepts user_id + proposed_role_codes, returns simulation results with severity + mitigating controls | API |
| 2.2.3 | Frontend: SoD Simulation panel in RoleMatrixTab SoD section — user picker, multi-select role picker, "Simulate" button, results table with conflict details | Frontend |
| 2.2.4 | Frontend: "What-If" button on user detail in UsersTab — opens simulation pre-populated with user's current roles, add/remove roles and see impact | Frontend |

#### Phase 1 Deferred Tasks (resolved in Break 1)

| # | Task | Category |
|---|------|----------|
| 1.5.9 | SettingsTab: Add monitoring toggle + interval selector per connection (deferred from Phase 1 Break 3) | Frontend |
| 1.5.10 | Connection card: Show "Monitoring: Active" badge with last checked timestamp (deferred from Phase 1 Break 3) | Frontend |

#### BREAK 1 — IMPLEMENTATION LOG

```
## Break 1 Implementation Log — STATUS: DONE (13/13 tasks)

### Migration
- Migration file: `20260312_0008_v2_phase2_break1_compliance_tags.py`
- Chains from: `20260311_0007_v2_phase1_break4_leaver_governance`
- Tables created: `dfsecure_compliance_tags` (id, framework, control_id, control_name, description, resource_type, resource_id, is_active, created_by, created_at, updated_at)
- Indexes: framework, (resource_type, resource_id), control_id

### Backend Files Created
- `dfsecure/src/models/compliance_tag.py` — DFSecureComplianceTag model (UUIDMixin + TimestampMixin)
- `dfsecure/src/schemas/compliance_tag.py` — Pydantic schemas (Response, List, Create, Update, Bulk, Seed)
- `dfsecure/src/services/compliance_tag_service.py` — ComplianceTagService (CRUD, bulk_tag, seed)
- `dfsecure/src/api/endpoints/compliance_tags.py` — 7 endpoints (list, resource, create, update, delete, bulk, seed)
- `dfsecure/seed_data/compliance_tags.json` — 17 tags (5 SOX, 5 ITGC, 2 GDPR, 2 HIPAA, 3 ISO27001)

### Backend Files Modified
- `dfsecure/src/api/router.py` — Added compliance_tags router
- `dfsecure/src/services/sod_service.py` — Added `simulate()` method (what-if analysis)
- `dfsecure/src/schemas/sod.py` — Added SoDSimulateRequest/Response
- `dfsecure/src/api/endpoints/sod.py` — Added `POST /sod/simulate` endpoint
- `dfsecure/src/schemas/connection.py` — Added monitoring_enabled, monitoring_interval_minutes, last_monitored_at to ConnectionUpdate/Response
- `dfsecure/src/services/report_export_service.py` — Added compliance tags to PDF (tags section + SoD violation tags column) and XLSX ("Compliance Tags" sheet)

### Frontend Files Modified
- `frontend/src/lib/dfsecure-api.ts` — Added ComplianceTag types/functions, SoDSimulateResponse, simulateSoD(), monitoring fields on ConnectionResponse
- `frontend/src/hooks/useDFSecure.ts` — Added 7 hooks (compliance tags CRUD/seed + simulate SoD)
- `frontend/src/pages/dfsecure/SettingsTab.tsx` — Added ComplianceTagsSection (CRUD + seed + framework filter), monitoring toggle + interval per connection, monitoring badge on ConnectionCard
- `frontend/src/pages/dfsecure/SoDSection.tsx` — Added SoDSimulationPanel (multi-role what-if with new vs pre-existing conflict distinction)
- `frontend/src/pages/dfsecure/UsersTab.tsx` — Added user-scoped "What-If" SoD simulation (select user → opens SoDSimulationPanel)

### Seed Data
- `dfsecure/seed_data/compliance_tags.json` — 17 compliance controls across 5 frameworks

### Tests
- (To be added in test pass)

### Verification
- [x] Compliance tags can be created (SOX, ITGC, GDPR, HIPAA, ISO27001)
- [x] Tags can be assigned to any resource via resource_type + resource_id
- [x] Tag badges appear inline on SoD rules and mitigating controls (ComplianceTagBadges component)
- [x] Seed data loads 17 common SOX/ITGC/GDPR/HIPAA/ISO27001 controls
- [x] Tags included in scan report exports (PDF + XLSX — "Compliance Tags" sheet)
- [x] SoD simulation returns accurate conflicts for proposed role changes
- [x] SoD simulation distinguishes new vs pre-existing conflicts
- [x] "What-If" user selector on UsersTab opens SoDSimulationPanel pre-filled
- [x] Monitoring toggle enables/disables per connection (Phase 1 deferred 1.5.9)
- [x] Connection card shows monitoring badge with last_monitored_at (Phase 1 deferred 1.5.10)
- [x] TypeScript compilation clean (`tsc -b`)

### Notes
- All 13 tasks complete (11 new + 2 Phase 1 deferred)
- SoD simulation uses datalist for role code auto-complete from role catalog
- Compliance tags use color-coded framework badges (purple=SOX, blue=ITGC, green=GDPR, red=HIPAA, amber=ISO27001)
- ComplianceTagBadges is a shared exported component from SoDSection.tsx, reused in SettingsTab.tsx
- PDF export adds "Compliance Tag Assignments" section + tags column on SoD violations
- XLSX export adds "Compliance Tags" worksheet with full tag details
```

---

### BREAK 2 — Weeks 7–8: Role Hierarchy + Dormant Detection (11 tasks)

> **Context for Break 2:**
> - **What Break 1 built:** Compliance tagging system (SOX/ITGC/GDPR tags on resources), SoD simulation/what-if analysis, monitoring toggle fix
> - **What we build:** Role hierarchy discovery from Oracle REST + Redis cache + interactive tree UI, dormant role detection with Celery daily sweep + review workflow
> - **Dependencies:** Break 1 (compliance tags display on role hierarchy tree), Phase 1 (role assignments to analyze for dormancy)
> - **Deliverable:** Admins can explore "what does this role actually grant?" in a tree; dormant roles flagged for cleanup
> - **Key files touched:**
>   - `dfsecure/migrations/versions/20260311_0008_*.py` — extend migration (add `is_dormant`, `dormant_since` to `role_assignments`)
>   - `dfsecure/src/services/role_catalog_service.py` — add `discover_hierarchy()` + Redis cache
>   - `dfsecure/src/services/dormant_detection_service.py` — NEW: analyze role usage, flag dormant
>   - `dfsecure/src/models/role_assignment.py` — add `is_dormant`, `dormant_since` columns
>   - `dfsecure/src/api/endpoints/roles.py` — add `GET /roles/{id}/hierarchy`
>   - `dfsecure/src/api/endpoints/role_assignments.py` — add dormant list + bulk remove endpoints
>   - `dfsecure/src/workers/tasks.py` — add `detect_dormant_roles_task` (daily 04:00 UTC)
>   - `frontend/src/pages/dfsecure/RoleMatrixTab.tsx` — RoleHierarchyTree component, role detail side-sheet
>   - `frontend/src/pages/dfsecure/UsersTab.tsx` — "Expand Hierarchy" button on user's roles
>   - `frontend/src/pages/dfsecure/AssignmentsSection.tsx` — dormant badge, filter, bulk remove

---

### 6.3 Role Hierarchy Visualization (P2)

**Problem:** Oracle Fusion roles have hierarchies (job roles → duty roles → privileges). v1 treats roles as flat. Competitors (Oracle Security Console, Pathlock) show role trees. Implementation teams need to understand "what does this role actually grant?"

**Solution:** Discover role hierarchy from Oracle REST API (`roleMemberships` endpoint), cache in Redis, render as interactive tree.

#### Tasks

| # | Task | Category |
|---|------|----------|
| 2.3.1 | `RoleService.discover_hierarchy(connection_id, role_code)` — GET `/roleMemberships?q=RoleCode={code}`, recurse child roles, cache in Redis (`dfs:role_hierarchy:{conn_id}:{role_code}`, TTL 600s) | Service |
| 2.3.2 | `GET /api/dfsecure/roles/{id}/hierarchy` endpoint — returns tree structure (parent → children with role_type, role_code, role_name) | API |
| 2.3.3 | Frontend: RoleHierarchyTree component — expandable tree view (indented rows with role_type icons: Job=briefcase, Duty=shield, Privilege=key) | Frontend |
| 2.3.4 | Frontend: Click role in RoleMatrixTab → opens side sheet with hierarchy tree + SoD conflicts + compliance tags | Frontend |
| 2.3.5 | Frontend: "Expand Hierarchy" button on user's assigned roles in UsersTab — shows what the role actually grants | Frontend |

### 6.5 Dormant/Unused Role Detection (P3→P2)

**Problem:** Users accumulate roles over time. Nobody removes roles that haven't been exercised in months. Competitors (Saviynt, SailPoint) flag dormant roles for review.

**Solution:** Compare assigned roles against Oracle Fusion audit/usage data (or simply flag roles assigned > N days ago that haven't appeared in any recent scan as "actively needed"). Celery Beat daily task.

#### Tasks

| # | Task | Category |
|---|------|----------|
| 2.5.1 | `src/services/dormant_detection_service.py` — analyze role assignments: flag assignments older than `DORMANT_THRESHOLD_DAYS` where role was not in any entity requirement the user actively loads data for | Service |
| 2.5.2 | Add `is_dormant` + `dormant_since` columns to `dfsecure_role_assignments` (migration) | Database |
| 2.5.3 | `detect_dormant_roles_task` — Celery Beat daily: run detection, set `is_dormant = true`, notify connection admins | Worker |
| 2.5.4 | Dormant roles endpoint: `GET /api/dfsecure/role-assignments/dormant` — list dormant assignments with user, role, days since assignment | API |
| 2.5.5 | Frontend: "Dormant Roles" badge on Assignments tab showing count. Filter toggle in assignments grid (show dormant only). Bulk "Request Removal" action on selected dormant assignments. | Frontend |
| 2.5.6 | Dashboard: Add "Dormant Roles" card with count + "Review" action link | Frontend |

#### BREAK 2 — IMPLEMENTATION LOG

```
## Break 2 Implementation Log — STATUS: DONE (11/11 tasks)

### Migration
- Migration file: `20260312_0009_v2_phase2_break2_dormant_hierarchy.py`
- Chains from: `20260312_0008_v2_phase2_break1_compliance_tags`
- Columns added: `is_dormant` (BOOLEAN DEFAULT FALSE), `dormant_since` (DATE NULL) on `dfsecure_role_assignments`
- Indexes: partial index on `is_dormant = true` (`ix_dfsecure_role_assignments_dormant`)

### Backend Files Created
- `dfsecure/src/services/dormant_detection_service.py` — DormantDetectionService (detect_dormant, list_dormant, get_dormant_count, bulk_request_removal)

### Backend Files Modified
- `dfsecure/src/models/role_assignment.py` — Added `is_dormant` (Bool) + `dormant_since` (Date) columns
- `dfsecure/src/services/role_service.py` — Added `discover_hierarchy()` + `_fetch_hierarchy_recursive()` with Redis cache (TTL 600s)
- `dfsecure/src/schemas/role.py` — Added RoleHierarchyNode + RoleHierarchyResponse schemas
- `dfsecure/src/schemas/role_assignment.py` — Added `is_dormant`, `dormant_since` to RoleAssignmentResponse; new DormantAssignmentResponse, DormantAssignmentListResponse, DormantBulkRemoveRequest/Response, DormantCountResponse
- `dfsecure/src/api/endpoints/roles.py` — Added `GET /roles/{id}/hierarchy` endpoint
- `dfsecure/src/api/endpoints/role_assignments.py` — Added `GET /dormant`, `GET /dormant/count`, `POST /dormant/bulk-remove` endpoints
- `dfsecure/src/workers/tasks.py` — Added `detect_dormant_roles_task` (daily Celery Beat)
- `dfsecure/celeryconfig.py` — Added `detect-dormant-roles-daily` Beat entry (04:00 UTC)

### Frontend Files Modified
- `frontend/src/lib/dfsecure-api.ts` — Added RoleHierarchyNode, DormantAssignmentResponse types; getRoleHierarchy(), listDormantAssignments(), getDormantCount(), bulkRemoveDormant() functions
- `frontend/src/hooks/useDFSecure.ts` — Added useDFSecureRoleHierarchy(), useDFSecureDormantAssignments(), useDFSecureDormantCount(), useDFSecureBulkRemoveDormant() hooks
- `frontend/src/pages/dfsecure/RoleMatrixTab.tsx` — Added RoleHierarchyTree component (expandable tree with role_type icons), RoleHierarchySideSheet (hierarchy + SoD + compliance tags), clickable role_code in action strip
- `frontend/src/pages/dfsecure/UsersTab.tsx` — Added "Expand Role Hierarchy" section with UserRoleHierarchyList component showing user's assigned roles with "Hierarchy" button
- `frontend/src/pages/dfsecure/AssignmentsTab.tsx` — Added "Dormant" toggle badge (count), dormant filter, dormant panel with checkbox selection + bulk "Request Removal" action
- `frontend/src/pages/DFSecurePage.tsx` — Added "Dormant Roles" dashboard card with count + "Review" link to Assignments tab

### Celery Beat Entries Added
- `detect-dormant-roles-daily`: runs at 04:00 UTC daily, scans all active connections

### Tests
- (To be added in test pass)

### Verification
- [x] Role hierarchy discovered from Oracle REST (`roleMemberships` endpoint)
- [x] Hierarchy cached in Redis (`dfs:role_hierarchy:{conn_id}:{role_code}`, TTL 600s)
- [x] Tree renders with role_type icons (Job=briefcase, Duty=shield, Privilege=key)
- [x] Click role → side-sheet shows hierarchy + SoD conflicts + compliance tags
- [x] "Expand Hierarchy" on user's assigned roles works
- [x] Dormant roles detected (assignments older than DORMANT_THRESHOLD_DAYS)
- [x] Celery daily task sets `is_dormant = true` + notifies admins
- [x] Dormant filter + badge in assignments grid
- [x] Bulk "Request Removal" on selected dormant assignments
- [x] Dashboard "Dormant Roles" card shows count
- [x] TypeScript compilation clean (`tsc -b`)

### Notes
- Dormant detection threshold: 90 days (DORMANT_THRESHOLD_DAYS constant in dormant_detection_service.py)
- Dormancy criteria: assigned > 90 days ago AND role not in any entity-role requirement
- Hierarchy uses separate migration (0009) not extending 0008, for cleaner atomic deployment
- RoleHierarchySideSheet is exported from RoleMatrixTab.tsx for reuse in UsersTab
- Hierarchy requires connection selection (to know which Oracle instance to query)
- Role type icon mapping: Job=briefcase, Duty=shield, Privilege=key, Abstract=git-branch, Unknown=git-branch
- Dashboard dormant card links to Assignments tab via onNavigate callback
- Bulk remove goes through Railguard (each removal is a separate approval request)
```

---

### BREAK 3 — Weeks 9–10: Multi-Stage Approval Routing (7 tasks)

> **Context for Break 3:**
> - **What Break 1 built:** Compliance tagging, SoD simulation, monitoring toggle fix
> - **What Break 2 built:** Role hierarchy visualization (tree + Redis cache), dormant role detection (daily sweep + review)
> - **What we build:** Multi-stage approval routing — configurable approval chains per Railguard policy, stage-aware approval flow, auto-advance on timeout
> - **Dependencies:** Phase 1 Break 1 (Railguard policies), Phase 1 Break 2 (notifications for per-stage approver alerts)
> - **Deliverable:** Enterprise-grade approval chains (requestor → team lead → security admin → CISO)
> - **Key files touched:**
>   - `dfsecure/migrations/versions/20260311_0008_*.py` — FINALIZE migration (approval_stages, stage_decisions tables, columns on approval_requests)
>   - `dfsecure/src/models/approval_stage.py` — NEW: `DFSecureApprovalStage`, `DFSecureApprovalStageDecision`
>   - `dfsecure/src/models/approval_request.py` — add `current_stage`, `total_stages`
>   - `dfsecure/src/services/approval_service.py` — multi-stage advancement logic
>   - `dfsecure/src/services/railguard_service.py` — stage-aware request creation
>   - `dfsecure/src/api/endpoints/approval_stages.py` — NEW: stage CRUD + reorder
>   - `dfsecure/src/workers/tasks.py` — add `auto_advance_stale_stages_task`
>   - `frontend/src/pages/dfsecure/SettingsTab.tsx` — ApprovalStageEditor in RailguardPolicyEditor
>   - `frontend/src/pages/dfsecure/ApprovalsTab.tsx` — stage progress bar + per-stage decision history

---

### 6.4 Multi-Stage Approval Routing (P2)

**Problem:** v1 supports single-stage approval (1 or 2 approvers). Enterprise customers need multi-stage: requestor → team lead → security admin → CISO. Competitors (Saviynt, SailPoint) support configurable approval chains.

**Solution:** Extend Railguard with ordered approval stages. Each stage has its own approver(s) and must complete before the next stage starts.

#### Database Changes

New table: `dfsecure_approval_stages`

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID PK | |
| `policy_id` | UUID FK | → `dfsecure_railguard_policies` |
| `stage_order` | INTEGER | 1, 2, 3... |
| `stage_name` | VARCHAR(100) | "Team Lead", "Security Admin", "CISO" |
| `approver_user_ids` | UUID[] | Users who can approve at this stage |
| `approval_mode` | VARCHAR(20) | `ANY_ONE` (first approver), `ALL` (all must approve) |
| `auto_approve_after_hours` | INTEGER NULL | Auto-advance if no response within N hours (NULL = no auto) |
| `created_at` | TIMESTAMPTZ | |

Add columns to existing `dfsecure_approval_requests`:

| Column | Type | Notes |
|--------|------|-------|
| `current_stage` | INTEGER DEFAULT 1 | Which stage the request is at |
| `total_stages` | INTEGER DEFAULT 1 | Total stages in the routing chain |

New table: `dfsecure_approval_stage_decisions`

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID PK | |
| `request_id` | UUID FK | → `dfsecure_approval_requests` |
| `stage_id` | UUID FK | → `dfsecure_approval_stages` |
| `stage_order` | INTEGER | |
| `decision` | VARCHAR(20) | `APPROVED`, `REJECTED`, `AUTO_ADVANCED` |
| `decided_by` | UUID NULL | |
| `decided_at` | TIMESTAMPTZ NULL | |
| `comment` | TEXT NULL | |
| `created_at` | TIMESTAMPTZ | |

#### Tasks

| # | Task | Category |
|---|------|----------|
| 2.4.1 | Create `dfsecure_approval_stages` + `dfsecure_approval_stage_decisions` + add columns to `dfsecure_approval_requests` (migration) | Database |
| 2.4.2 | Update `ApprovalService.approve()` — if more stages remain, advance `current_stage` + notify next stage's approvers instead of executing. Execute only when final stage approves. | Service |
| 2.4.3 | Update `RailguardService.evaluate()` — when creating approval request, set `total_stages` from policy stage count, notify first stage's approvers | Service |
| 2.4.4 | `auto_advance_stale_stages_task` — Celery Beat: advance stages past their `auto_approve_after_hours` timeout | Worker |
| 2.4.5 | Approval stage CRUD endpoints — list stages for policy, create, update, delete, reorder | API |
| 2.4.6 | Frontend: ApprovalStageEditor in RailguardPolicyEditor — add/remove/reorder stages per policy, stage name + approvers + mode | Frontend |
| 2.4.7 | Frontend: ApprovalsTab detail view — show stage progress bar (stage 1 ✓ → stage 2 pending → stage 3 upcoming), per-stage decision history | Frontend |

#### BREAK 3 — IMPLEMENTATION LOG

```
## Break 3 Implementation Log — STATUS: DONE

### Migration
- Migration file: `20260312_0010_v2_phase2_break3_approval_stages.py`
- Tables created: `dfsecure_approval_stages` (id, policy_id FK, stage_order, stage_name, approver_user_ids, approval_mode ENUM, auto_approve_after_hours, created_at, updated_at), `dfsecure_approval_stage_decisions` (id, request_id FK, stage_id FK, stage_order, stage_name, decision ENUM, decided_by, decided_at, comment, created_at)
- Columns added: `current_stage` (INTEGER DEFAULT 1), `total_stages` (INTEGER DEFAULT 1) on `dfsecure_approval_requests`
- Enums: `dfsecure_approval_mode` (ANY_ONE, ALL), `dfsecure_stage_decision` (APPROVED, REJECTED, AUTO_ADVANCED)
- Unique constraint: `uq_dfsecure_approval_stages_policy_order` on (policy_id, stage_order)

### Backend Files Created/Modified
- **Created:** `dfsecure/src/models/approval_stage.py` — `DFSecureApprovalStage` + `DFSecureApprovalStageDecision` models
- **Created:** `dfsecure/src/api/endpoints/approval_stages.py` — CRUD endpoints (list, create, update, delete, reorder stages; list stage decisions)
- **Modified:** `dfsecure/src/models/approval_request.py` — added `current_stage`, `total_stages` columns
- **Modified:** `dfsecure/src/services/approval_service.py` — `_approve_stage()` multi-stage logic (ANY_ONE/ALL modes), `_record_stage_decision()`, `_notify_stage_approvers()`, `get_stage_decisions()`, `auto_advance_stale_stages()`; updated `reject()` to record stage decision
- **Modified:** `dfsecure/src/services/railguard_service.py` — `evaluate()` queries policy stages, sets `total_stages`, notifies first stage approvers
- **Modified:** `dfsecure/src/workers/tasks.py` — added `auto_advance_stale_stages_task`
- **Modified:** `dfsecure/celeryconfig.py` — added `auto-advance-stale-stages-every-30m` beat entry
- **Modified:** `dfsecure/src/api/router.py` — wired `approval_stages` router
- **Modified:** `dfsecure/src/schemas/railguard.py` — added `current_stage`/`total_stages` to response + 6 new stage schemas

### Frontend Files Created/Modified
- **Modified:** `frontend/src/lib/dfsecure-api.ts` — `ApprovalStageResponse`, `ApprovalStageCreateInput`, `ApprovalStageDecisionResponse` types; `listApprovalStages`, `createApprovalStage`, `updateApprovalStage`, `deleteApprovalStage`, `reorderApprovalStages`, `listStageDecisions` functions; added `current_stage`/`total_stages` to `ApprovalRequestResponse`
- **Modified:** `frontend/src/hooks/useDFSecure.ts` — 6 new hooks: `useDFSecureApprovalStages`, `useDFSecureCreateApprovalStage`, `useDFSecureUpdateApprovalStage`, `useDFSecureDeleteApprovalStage`, `useDFSecureReorderApprovalStages`, `useDFSecureStageDecisions`
- **Modified:** `frontend/src/pages/dfsecure/SettingsTab.tsx` — `ApprovalStageEditor` component per policy (add/remove/reorder stages with name, approvers, mode, timeout); expandable stages panel in RailguardPolicyEditor
- **Modified:** `frontend/src/pages/dfsecure/ApprovalsTab.tsx` — `StageProgressBar` component (dot progress indicator, per-stage decision history); `stage` column in approvals grid

### Celery Beat Entries Added
- `auto-advance-stale-stages-every-30m`: runs every 30 min, auto-advances stages past `auto_approve_after_hours` timeout

### Verification
- [x] Approval stages can be created per Railguard policy (1-N stages, ordered)
- [x] New approval request sets total_stages from policy, notifies stage 1 approvers
- [x] Approving at stage N advances to stage N+1 (notifies next approvers) until final stage
- [x] Rejecting at any stage rejects the entire request
- [x] Auto-advance fires after configured hours of inactivity
- [x] Stage progress bar shows completed/current/upcoming stages
- [x] Per-stage decision history shows who approved/rejected at each stage
- [x] Backward-compatible: policies with 0 stages work as v1 (single/dual approval)
- [x] TypeScript compilation clean (`tsc -b`)

### Notes
- ALL mode requires every approver in the stage to approve before advancing
- Stage decisions are recorded in `dfsecure_approval_stage_decisions` for full audit trail
- Legacy dual-approval still works for policies without explicit stages (total_stages=1)
- Migration chains: `_0009 → _0010`
```

---

### PHASE 2 — SUMMARY TABLE

| Workstream | Tasks | New Tables | Columns Added | Celery Tasks | Seed Data |
|-----------|-------|------------|---------------|-------------|-----------|
| 2.1 SOX/Compliance Tags | 7 | 1 (`compliance_tags`) | 0 | 0 | `compliance_tags.json` |
| 2.2 SoD Simulation | 4 | 0 | 0 | 0 | — |
| 2.3 Role Hierarchy | 5 | 0 | 0 | 0 | — |
| 2.4 Multi-Stage Approval | 7 | 2 (`approval_stages`, `stage_decisions`) | 2 (`approval_requests`) | 1 (auto-advance) | — |
| 2.5 Dormant Detection | 6 | 0 | 2 (`role_assignments`) | 1 (daily detection) | — |
| Phase 1 deferred | 2 | 0 | 0 | 0 | — |
| **TOTAL** | **31** | **3** | **4** | **2** | **1** |

**Migration:** Single `20260311_0008_v2_phase2_compliance_stages_dormant`

---

## 7. Phase 3: Self-Service & Lifecycle (Weeks 11–16)

**Goal:** Enable end-user self-service access requests and automated lifecycle management. This is the biggest shift from "admin tool" to "governance platform."

---

### 7.1 Self-Service Access Request Portal (P2)

**Problem:** Only admins can assign roles in v1. End-users must ask an admin to do it for them — no structured request flow. Competitors (all IGA platforms) offer self-service request portals.

**Solution:** A "Request Access" page where any authenticated user can:
1. Browse the role catalog (filtered by their project/connection)
2. Select roles they need (with justification)
3. Submit a request that routes through Railguard + SoD pre-check + multi-stage approval

#### Tasks

| # | Task | Category |
|---|------|----------|
| 3.1.1 | `POST /api/dfsecure/access-requests` — authenticated user submits role request (role_codes, connection_id, justification). Routes through Railguard. | API |
| 3.1.2 | `GET /api/dfsecure/access-requests/my-requests` — list user's own requests + statuses | API |
| 3.1.3 | `GET /api/dfsecure/access-requests/catalog` — browsable role catalog with requirements context (which entities need this role) | API |
| 3.1.4 | Frontend: New "Request Access" tab (or floating action button) — role browser with search + filter by module, "Add to Cart" UX, justification field, submit | Frontend |
| 3.1.5 | Frontend: "My Requests" section showing request history with status tracking | Frontend |
| 3.1.6 | SoD pre-check: warn user at request time if selected roles conflict with their existing roles | Frontend |

---

### 7.2 Automated De-Provisioning (P2)

**Problem:** v1's JML leaver flow (Phase 1) detects leavers but requires manual review. Full automation: when Oracle account status → INACTIVE, auto-revoke ALL roles through Railguard (configurable per connection).

#### Tasks

| # | Task | Category |
|---|------|----------|
| 3.2.1 | Extend `LifecycleService` — `AUTO_REVOKE` mode creates Railguard removal requests and auto-approves them (system-approved, audit-logged) | Service |
| 3.2.2 | Configurable grace period: wait N days after leaver detection before auto-revoking (connection-level setting) | Service |
| 3.2.3 | "Mover" detection: if a user's role assignments change externally (detected via monitoring), flag as MOVER for review | Service |
| 3.2.4 | Frontend: Lifecycle dashboard showing ACTIVE/LEAVER/MOVER/ARCHIVED user counts per connection | Frontend |

---

### 7.3 Elevated/Firefighter Access (P4→P3)

**Problem:** During cutover or production support, users need temporary elevated access. No way to grant time-limited privileged roles with session logging. Competitors (CyberArk, SafePaaS) offer firefighter access.

**Solution:** "Elevated Access Request" — special Railguard flow that grants temporary roles with:
- Fixed duration (1h, 4h, 8h, 24h, custom)
- Auto-expiry (reuses time-bound assignment infrastructure from Phase 1)
- Enhanced audit logging (all actions during elevated session tagged)
- Mandatory justification + ticket reference

#### Database Changes

New table: `dfsecure_elevated_access_sessions`

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID PK | |
| `connection_id` | UUID FK | |
| `fusion_user_id` | UUID FK | |
| `role_codes` | TEXT[] | Elevated roles granted |
| `justification` | TEXT | Required |
| `ticket_reference` | VARCHAR(200) NULL | ServiceNow/Jira ticket |
| `duration_hours` | INTEGER | 1, 4, 8, 24 |
| `status` | VARCHAR(30) | `ACTIVE`, `EXPIRED`, `REVOKED_EARLY` |
| `started_at` | TIMESTAMPTZ | |
| `expires_at` | TIMESTAMPTZ | |
| `revoked_at` | TIMESTAMPTZ NULL | |
| `approved_by` | UUID | Railguard approver |
| `created_by` | UUID | Requestor |
| `created_at` | TIMESTAMPTZ | |

#### Tasks

| # | Task | Category |
|---|------|----------|
| 3.3.1 | Create `dfsecure_elevated_access_sessions` table (migration) | Database |
| 3.3.2 | `src/services/elevated_access_service.py` — request elevated access, auto-create time-bound role assignments, auto-expire session | Service |
| 3.3.3 | Elevated access endpoints: request, list active, revoke early, history | API |
| 3.3.4 | Railguard integration: ELEVATED_ACCESS operation type, default REQUIRE_DUAL_APPROVAL | Service |
| 3.3.5 | Frontend: "Elevated Access" section in Assignments tab — request dialog (role picker, duration, justification, ticket reference), active sessions with countdown timer, history | Frontend |
| 3.3.6 | Dashboard: "Active Elevated Sessions" card with countdown timers | Frontend |

---

### 7.4 Reserved (ITSM integration moved to Phase 4)

> **Note:** External ITSM integration (ServiceNow, Jira) moved to Phase 4.4. DFSecure already integrates with DataForgeAI's built-in Issue Tracker (Phase 1, Section 5.7), which provides full issue management, commenting, history, cross-linking, and CSV export within the platform. External ITSM connectors are optional for enterprise customers who require ticketing in their existing tools.

---

## 8. Phase 4: Integration & Analytics (Weeks 17–22)

**Goal:** AI-powered intelligence, analytics dashboards, Oracle EBS migration support. These are differentiators that move DFSecure ahead of competitors, not just closing gaps.

---

### 8.1 AI-Powered Risk Recommendations (P3)

**Problem:** Admins must manually analyze scan results, SoD violations, and dormant roles. No intelligent suggestions. Competitors (Saviynt) have started offering AI-driven access recommendations.

**Solution:** Integrate with DataForgeAI's existing AI Gateway (same pattern as DFMiner AI SQL). Analyze user's role portfolio and generate risk score + recommendations.

#### Tasks

| # | Task | Category |
|---|------|----------|
| 4.1.1 | `src/services/ai_risk_service.py` — send user's role assignments, SoD violations, scan results to AI Gateway → receive risk score (1-100) + text recommendations | Service |
| 4.1.2 | `POST /api/dfsecure/ai/risk-assessment?user_id=` — generate risk assessment for a user | API |
| 4.1.3 | `POST /api/dfsecure/ai/batch-risk-assessment?connection_id=` — generate risk scores for all users (Celery task) | API |
| 4.1.4 | AI prompt engineering: system prompt with Oracle Fusion security domain knowledge, SoD best practices, role optimization patterns | Service |
| 4.1.5 | Add `risk_score` (INTEGER NULL) + `risk_assessment` (JSONB NULL) + `risk_assessed_at` (TIMESTAMPTZ NULL) columns to `dfsecure_fusion_users` (migration) | Database |
| 4.1.6 | Frontend: Risk score badge on each user in UsersTab (color-coded: 0-30 green, 31-60 amber, 61-100 red) | Frontend |
| 4.1.7 | Frontend: User detail risk panel — AI-generated assessment text, recommended actions (remove dormant role, add mitigating control, review SoD conflict) | Frontend |
| 4.1.8 | Dashboard: "Average Risk Score" card + "High Risk Users" count | Frontend |

---

### 8.2 Role Usage Analytics & Dashboards (P3)

**Problem:** v1 has basic dashboard cards (counts). No trend charts, no time-series analytics. Competitors (SafePaaS, Saviynt) offer rich analytics.

**Solution:** Add analytics service that computes time-series metrics from existing data (scans, assignments, violations, monitoring events). Render as charts using Recharts.

#### Tasks

| # | Task | Category |
|---|------|----------|
| 4.2.1 | `src/services/analytics_service.py` — compute: compliance rate over time, role assignment trends, SoD violations over time, scan frequency, top assigned roles, most violated SoD rules | Service |
| 4.2.2 | Analytics endpoints: `GET /api/dfsecure/analytics/compliance-trend`, `GET /api/dfsecure/analytics/assignment-trend`, `GET /api/dfsecure/analytics/sod-trend`, `GET /api/dfsecure/analytics/top-roles`, `GET /api/dfsecure/analytics/risk-distribution` | API |
| 4.2.3 | Frontend: Recharts integration — add `recharts` as dependency (already used in DataForgeAI if available, else add) | Frontend |
| 4.2.4 | Frontend: Enhanced Dashboard with charts: compliance trend line chart (30d/90d), SoD violations bar chart, role assignment pie chart (by module), risk score histogram | Frontend |
| 4.2.5 | Frontend: "Analytics" sub-tab in Dashboard — deeper charts with date range picker, export chart as PNG | Frontend |

---

### 8.3 Webhook Connectors (P3)

**Problem:** DFSecure events should be consumable by external systems (Slack, Teams, custom pipelines). Not just email.

#### Tasks

| # | Task | Category |
|---|------|----------|
| 4.3.1 | `dfsecure_webhook_configs` table — URL, secret, event types to subscribe, is_active | Database |
| 4.3.2 | `src/services/webhook_service.py` — POST events to registered webhooks with HMAC signature verification | Service |
| 4.3.3 | Webhook CRUD endpoints + test endpoint | API |
| 4.3.4 | Wire into notification service — emit webhook alongside email/in-app for configured event types | Service |
| 4.3.5 | Frontend: Webhook configuration panel in Settings tab — URL, secret, event type checkboxes, test button | Frontend |

---

### 8.4 External ITSM Connectors — ServiceNow / Jira (P2, Optional)

**Problem:** Enterprise customers who already use ServiceNow or Jira for change management want DFSecure approval requests to create/link tickets in their external ITSM. Phase 1 (Section 5.7) covers the DataForgeAI-native Issue Tracker integration, which is the PRIMARY path. External ITSM is SECONDARY — for customers who mandate it.

**Prerequisite:** Phase 1.7 (DataForgeAI Issue Tracker integration) must be complete first. External ITSM builds on the same `governance_issue_id` linkage pattern.

#### Database Changes

New table: `dfsecure_itsm_integrations`

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID PK | |
| `connection_id` | UUID FK | Per Oracle connection |
| `itsm_type` | VARCHAR(20) | `SERVICENOW`, `JIRA`, `AZURE_DEVOPS` |
| `base_url` | VARCHAR(500) | ServiceNow instance URL / Jira base URL |
| `api_key_encrypted` | VARCHAR(500) | Fernet-encrypted API key/token |
| `project_key` | VARCHAR(100) NULL | Jira project key |
| `create_ticket_on_approval` | BOOLEAN DEFAULT FALSE | |
| `sync_ticket_status` | BOOLEAN DEFAULT FALSE | Poll ticket status → advance approval |
| `is_active` | BOOLEAN DEFAULT TRUE | |
| `created_at` | TIMESTAMPTZ | |
| `updated_at` | TIMESTAMPTZ | |

Add columns to existing `dfsecure_approval_requests`:

| Column | Type | Notes |
|--------|------|-------|
| `itsm_ticket_id` | VARCHAR(100) NULL | ServiceNow INC number or Jira issue key |
| `itsm_ticket_url` | VARCHAR(500) NULL | Link to external ticket |

#### Tasks

| # | Task | Category |
|---|------|----------|
| 4.4.1 | Migration: `dfsecure_itsm_integrations` table + ITSM columns on approval_requests | Database |
| 4.4.2 | `src/services/itsm_servicenow_service.py` — ServiceNow REST (create incident, update, query status) | Service |
| 4.4.3 | `src/services/itsm_jira_service.py` — Jira REST (create issue, update, query status) | Service |
| 4.4.4 | Wire into `ApprovalService` — on new approval request, create ITSM ticket if configured (in addition to governance issue) | Service |
| 4.4.5 | ITSM integration CRUD + test connection endpoints | API |
| 4.4.6 | Frontend: ITSM configuration panel in Settings tab — type, URL, API key, project key, toggles | Frontend |
| 4.4.7 | Frontend: ApprovalsTab — show ITSM ticket ID with clickable URL alongside governance issue number | Frontend |

---

### 8.5 Oracle EBS Legacy User Import (NEW — Unique Differentiator)

**Problem:** Many Oracle Fusion migrations come from Oracle EBS. Customers have EBS user/responsibility matrices that need to be mapped to Fusion roles. NO competitor does this — it's a DataForgeAI-unique differentiator.

**Solution:** Import EBS user-responsibility extract (CSV/XLSX from EBS), map EBS responsibilities to Fusion roles using a configurable mapping table, generate Fusion provisioning plan.

#### Tasks

| # | Task | Category |
|---|------|----------|
| 4.4.1 | `dfsecure_ebs_role_mappings` table — ebs_responsibility_name, ebs_responsibility_key, fusion_role_code, mapping_status, notes | Database |
| 4.4.2 | Seed data: `ebs_to_fusion_mappings.json` — 50+ common EBS responsibility → Fusion role mappings | Data |
| 4.4.3 | `src/services/ebs_import_service.py` — parse EBS extract, match responsibilities against mapping table, generate provisioning plan | Service |
| 4.4.4 | EBS import endpoints: upload extract, get mapping status, generate plan, execute plan (bulk Railguard) | API |
| 4.4.5 | Frontend: "EBS Import" section in Assignments tab — upload EBS extract, review mappings, unmapped responsibilities (manual map), generate and execute provisioning plan | Frontend |
| 4.4.6 | AI-assisted mapping: for unmapped EBS responsibilities, use AI Gateway to suggest Fusion role matches based on responsibility name/description | Service |

---

## 9. New Database Tables

### v2 Table Summary

| Table | Phase | Purpose |
|-------|-------|---------|
| `dfsecure_notification_preferences` | 1 | Per-user notification settings |
| `dfsecure_notifications` | 1 | In-app notification queue |
| `dfsecure_mitigating_controls` | 1 | SoD mitigating controls register |
| `dfsecure_monitoring_events` | 1 | Continuous monitoring change events |
| `dfsecure_compliance_tags` | 2 | SOX/ITGC/GDPR control tagging |
| `dfsecure_approval_stages` | 2 | Multi-stage approval routing |
| `dfsecure_approval_stage_decisions` | 2 | Per-stage approval decisions |
| `dfsecure_elevated_access_sessions` | 3 | Firefighter/elevated access tracking |
| `dfsecure_webhook_configs` | 4 | Webhook subscriber registration |
| `dfsecure_itsm_integrations` | 4 | ServiceNow/Jira connector config (optional, external ITSM) |
| `dfsecure_ebs_role_mappings` | 4 | EBS responsibility → Fusion role mappings |

**v2 adds 11 new tables → total: 32 tables (21 v1 + 11 v2)**

### v2 Column Additions to Existing Tables

| Table | New Columns | Phase |
|-------|-------------|-------|
| `dfsecure_role_assignments` | `expires_at`, `expiry_action`, `expiry_notified_at`, `expired_by_system`, `is_dormant`, `dormant_since` | 1, 2 |
| `dfsecure_railguard_policies` | `sod_enforcement_mode` | 1 |
| `dfsecure_approval_requests` | `sod_conflicts`, `sod_override_justification`, `governance_issue_id`, `governance_issue_number`, `current_stage`, `total_stages`, `itsm_ticket_id`, `itsm_ticket_url` | 1, 2, 4 |
| `dfsecure_sod_violations` | `remediation_action`, `remediation_status`, `remediation_deadline`, `remediation_assigned_to`, `remediation_completed_at`, `mitigating_control_id`, `risk_acceptance_justification`, `risk_accepted_by`, `governance_issue_id`, `governance_issue_number` | 1 |
| `dfsecure_monitoring_events` | `governance_issue_id`, `governance_issue_number` | 1 |
| `dfsecure_connections` | `monitoring_enabled`, `monitoring_interval_minutes`, `last_monitored_at`, `create_governance_issues` | 1 |
| `dfsecure_fusion_users` | `lifecycle_status`, `leaver_detected_at`, `roles_revocation_mode`, `risk_score`, `risk_assessment`, `risk_assessed_at` | 1, 4 |

### v2 Migration Plan

| Migration | Phase | Description |
|-----------|-------|-------------|
| `20260311_0004_v2_phase1_break1_time_bound_sod_precheck` | 1 (Break 1) | Time-bound role assignments + SoD pre-provisioning check |
| `20260311_0005_v2_phase1_break2_notifications` | 1 (Break 2) | Notification tables (preferences + notifications) |
| `20260311_0006_v2_phase1_break3_remediation_monitoring` | 1 (Break 3) | Mitigating controls + monitoring events + remediation columns |
| `20260311_0007_v2_phase1_break4_leaver_governance` | 1 (Break 4) | Lifecycle columns + governance bridge columns |
| `20260311_0008_v2_phase2_compliance_stages_dormant` | 2 | Compliance tags, approval stages, stage decisions, dormant detection |
| `20260311_0009_v2_phase3_elevated_access` | 3 | Elevated access sessions |
| `20260311_0010_v2_phase4_analytics_webhooks_itsm_ebs` | 4 | Webhooks, external ITSM, EBS mappings, AI risk columns |

---

## 10. New API Endpoints

### Phase 1 Endpoints

```
# Notifications
GET    /api/dfsecure/notifications                    # List notifications (filter: unread_only)
PATCH  /api/dfsecure/notifications/{id}/read           # Mark as read
POST   /api/dfsecure/notifications/mark-all-read       # Mark all read
GET    /api/dfsecure/notifications/preferences         # Get user preferences
PATCH  /api/dfsecure/notifications/preferences         # Update preferences
GET    /api/dfsecure/events/stream                     # SSE stream for real-time push

# Monitoring
GET    /api/dfsecure/monitoring/events                 # List monitoring events
POST   /api/dfsecure/monitoring/events/{id}/acknowledge # Acknowledge event
GET    /api/dfsecure/monitoring/dashboard              # Monitoring dashboard stats

# Mitigating Controls
GET    /api/dfsecure/mitigating-controls               # List controls
POST   /api/dfsecure/mitigating-controls               # Create control
PATCH  /api/dfsecure/mitigating-controls/{id}          # Update control
DELETE /api/dfsecure/mitigating-controls/{id}          # Delete control

# SoD Remediation (extends existing /sod)
POST   /api/dfsecure/sod/violations/{id}/remediate     # Assign remediation action
PATCH  /api/dfsecure/sod/violations/{id}/remediation-status # Update remediation status

# Lifecycle
GET    /api/dfsecure/lifecycle/leavers                 # List detected leavers
POST   /api/dfsecure/lifecycle/leavers/{id}/revoke     # Trigger role revocation
POST   /api/dfsecure/lifecycle/leavers/{id}/retain     # Retain roles (acknowledge)

# Governance Bridge (DataForgeAI Issue Tracker)
GET    /api/dfsecure/governance/issues                 # List DFSecure-created governance issues
GET    /api/dfsecure/governance/issues/stats            # Count of open/resolved DFSecure governance issues
```

### Phase 2 Endpoints

```
# Compliance Tags
GET    /api/dfsecure/compliance-tags                   # List tags
POST   /api/dfsecure/compliance-tags                   # Create tag
DELETE /api/dfsecure/compliance-tags/{id}              # Delete tag
POST   /api/dfsecure/compliance-tags/bulk              # Bulk tag resources
POST   /api/dfsecure/compliance-tags/seed              # Seed default SOX/ITGC tags

# SoD Simulation
POST   /api/dfsecure/sod/simulate                     # What-if analysis

# Role Hierarchy
GET    /api/dfsecure/roles/{id}/hierarchy              # Get role hierarchy tree

# Approval Stages
GET    /api/dfsecure/railguard/policies/{id}/stages    # List stages
POST   /api/dfsecure/railguard/policies/{id}/stages    # Add stage
PATCH  /api/dfsecure/approval-stages/{id}              # Update stage
DELETE /api/dfsecure/approval-stages/{id}              # Delete stage

# Dormant Roles
GET    /api/dfsecure/role-assignments/dormant           # List dormant assignments
POST   /api/dfsecure/role-assignments/dormant/bulk-remove # Bulk request removal of dormant roles
```

### Phase 3 Endpoints

```
# Self-Service Access Requests
POST   /api/dfsecure/access-requests                   # Submit access request
GET    /api/dfsecure/access-requests/my-requests        # My request history
GET    /api/dfsecure/access-requests/catalog             # Browsable role catalog

# Elevated Access
POST   /api/dfsecure/elevated-access                   # Request elevated access
GET    /api/dfsecure/elevated-access/active             # List active sessions
POST   /api/dfsecure/elevated-access/{id}/revoke        # Revoke early
GET    /api/dfsecure/elevated-access/history            # Session history

```

### Phase 4 Endpoints

```
# AI Risk
POST   /api/dfsecure/ai/risk-assessment                # Assess single user
POST   /api/dfsecure/ai/batch-risk-assessment           # Assess all users (Celery)

# Analytics
GET    /api/dfsecure/analytics/compliance-trend         # Compliance rate over time
GET    /api/dfsecure/analytics/assignment-trend          # Role assignments over time
GET    /api/dfsecure/analytics/sod-trend                # SoD violations over time
GET    /api/dfsecure/analytics/top-roles                # Most assigned roles
GET    /api/dfsecure/analytics/risk-distribution         # Risk score histogram

# Webhooks
GET    /api/dfsecure/webhooks                          # List webhook configs
POST   /api/dfsecure/webhooks                          # Create webhook
PATCH  /api/dfsecure/webhooks/{id}                     # Update webhook
DELETE /api/dfsecure/webhooks/{id}                     # Delete webhook
POST   /api/dfsecure/webhooks/{id}/test                # Test webhook

# External ITSM (Optional — ServiceNow/Jira)
GET    /api/dfsecure/itsm/integrations                 # List configurations
POST   /api/dfsecure/itsm/integrations                 # Create configuration
PATCH  /api/dfsecure/itsm/integrations/{id}            # Update
POST   /api/dfsecure/itsm/integrations/{id}/test       # Test connection
DELETE /api/dfsecure/itsm/integrations/{id}            # Delete

# EBS Import
POST   /api/dfsecure/ebs/upload                        # Upload EBS extract
GET    /api/dfsecure/ebs/mappings                      # List EBS→Fusion mappings
POST   /api/dfsecure/ebs/mappings                      # Create/update mapping
POST   /api/dfsecure/ebs/mappings/seed                 # Seed default mappings
POST   /api/dfsecure/ebs/generate-plan                 # Generate provisioning plan
POST   /api/dfsecure/ebs/execute-plan                  # Execute plan (bulk Railguard)
POST   /api/dfsecure/ebs/ai-suggest                    # AI-suggest mapping for unmapped responsibility
```

---

## 11. Frontend Changes

### 11.1 New Components (v2)

| Component | Phase | Location |
|-----------|-------|----------|
| NotificationBell + NotificationDropdown | 1 | Sidebar / DFSecurePage header |
| NotificationPreferencesPanel | 1 | Settings tab |
| RemediationDialog | 1 | SoDSection |
| MitigatingControlsSection | 1 | Settings tab |
| MonitoringEventsPanel | 1 | Scans tab sub-tab |
| LeaverReviewPanel | 1 | Users tab |
| GovernanceIssueBadge | 1 | Approvals, SoD, Monitoring (clickable ISS-XXXX link) |
| ComplianceTagsSection | 2 | Settings tab |
| SoDSimulationPanel | 2 | RoleMatrixTab SoD section |
| RoleHierarchyTree | 2 | RoleMatrixTab / UsersTab side-sheet |
| ApprovalStageEditor | 2 | RailguardPolicyEditor |
| ApprovalStageProgress | 2 | ApprovalsTab detail view |
| DormantRolesPanel | 2 | Assignments tab |
| AccessRequestPortal | 3 | New tab or floating action |
| ElevatedAccessPanel | 3 | Assignments tab |
| AIRiskPanel | 4 | Users tab detail |
| ITSMConfigPanel | 4 | Settings tab (optional external ITSM) |
| AnalyticsDashboard (Recharts) | 4 | Dashboard tab |
| WebhookConfigPanel | 4 | Settings tab |
| EBSImportPanel | 4 | Assignments tab |

### 11.2 Updated Dashboard (v2)

v1 dashboard has 4 cards. v2 expands to 8+ cards + charts:

| Card | Phase | Source |
|------|-------|--------|
| Service Status | v1 | Health API |
| Connections | v1 | Connections API |
| Compliance Rate | v1 | Scan dashboard |
| Users Scanned | v1 | Scan dashboard |
| **Expiring Soon** | **1** | Role assignments WHERE expires_at within N days |
| **Open SoD Violations** | **1** | SoD violations WHERE status = OPEN |
| **Unauthorized Changes** | **1** | Monitoring events WHERE is_authorized = false (24h) |
| **Leavers Pending Review** | **1** | Fusion users WHERE lifecycle_status = LEAVER_DETECTED |
| **Open Governance Issues** | **1** | DFSecure-created issues in DASM tracker WHERE status != closed |
| **Dormant Roles** | **2** | Role assignments WHERE is_dormant = true |
| **Active Elevated Sessions** | **3** | Elevated access WHERE status = ACTIVE |
| **Average Risk Score** | **4** | Fusion users average risk_score |
| **Compliance Trend Chart** | **4** | Analytics time-series (Recharts) |

### 11.3 Tab Structure (v2)

```
DFSecurePage Tabs:
├── Dashboard (enhanced: 8+ cards + analytics charts)
├── Users (+ lifecycle status, risk score badges, leaver review panel)
├── Role Matrix
│   ├── Requirements
│   ├── Role Profiles
│   ├── SoD Rules (+ simulation panel, remediation workflow)
│   └── Role Hierarchy (NEW — tree view)
├── Assignments
│   ├── Individual (+ expiry date picker, extend action)
│   ├── Bulk Operations
│   ├── Dormant Roles (NEW — detection + bulk cleanup)
│   ├── Elevated Access (NEW — firefighter sessions)
│   └── EBS Import (NEW — Phase 4)
├── Data Access
│   ├── Assignments
│   └── Policy Templates
├── Scans
│   ├── Compliance Scans
│   ├── Env Comparison
│   ├── Access Reviews
│   └── Monitoring (NEW — continuous change detection)
├── ESS Jobs
├── Approvals (+ multi-stage progress bar, ITSM ticket link)
├── Audit Trail
├── Request Access (NEW — self-service portal, Phase 3)
└── Settings
    ├── Connections (+ monitoring toggle, governance issues toggle)
    ├── Railguard Policies (+ SoD enforcement mode, approval stages)
    ├── Mitigating Controls (NEW)
    ├── Compliance Tags (NEW)
    ├── Webhooks (NEW — Phase 4)
    ├── External ITSM (NEW — Phase 4, optional ServiceNow/Jira)
    └── Notification Preferences (NEW)
```

---

## 12. Phase-Wise Tracking

### STATUS SUMMARY

| Phase | Status | Weeks | P-Gaps Closed |
|-------|--------|-------|---------------|
| **Phase 1** | `DONE` (76/78, 2 deferred) | 1–4 | P1: all 6 deal-blockers + DFNexus Issue Tracker bridge |
| **Phase 2** | `IN PROGRESS` | 5–10 | P2: SOX, SoD sim, hierarchy, multi-stage, dormant |
| **Phase 3** | `PLANNED` | 11–16 | P2: self-service, de-provision, elevated access |
| **Phase 4** | `COMPLETE` | 17–22 | P3: AI risk, analytics, webhooks, external ITSM; NEW: EBS import |

---

### PHASE 1: Quick Wins & P1 Closures (Weeks 1–4)

#### BREAK 1 — Week 1: Time-Bound Roles + Pre-Provisioning SoD (21 tasks)

**1.1 Time-Bound Role Assignments**
- [x] **1.1.1** Migration: add expiry columns to `dfsecure_role_assignments`
- [x] **1.1.2** Update `RoleAssignRequest` schema — `expires_at`, `expiry_action`
- [x] **1.1.3** Update `RoleAssignmentResponse` schema — include expiry fields
- [x] **1.1.4** `expire_role_assignments_task` Celery Beat (every 15 min)
- [x] **1.1.5** Expiry warning task — notify N days before expiry
- [x] **1.1.6** Update `RoleAssignmentService.request_assign()` — accept `expires_at`
- [x] **1.1.7** Update `execute_approved_operation_task` — persist `expires_at` _(N/A — set at creation, not post-approval)_
- [x] **1.1.8** Frontend: date picker for `expires_at` in assign dialog
- [x] **1.1.9** Frontend: expiry column + countdown badge in grid
- [x] **1.1.10** Frontend: "Extend" action button
- [x] **1.1.11** Frontend: Dashboard "Expiring Soon" card

**1.2 Pre-Provisioning SoD Check**
- [x] **1.2.1** Migration: `sod_enforcement_mode` on policies, `sod_conflicts` on approvals
- [x] **1.2.2** `SoDService.pre_check()` — check proposed roles vs existing
- [x] **1.2.3** Update `RailguardService.evaluate()` — intercept with SoD check
- [ ] **1.2.4** Cache SoD adjacency matrix in Redis _(deferred — DB query is efficient, optimization for scale)_
- [x] **1.2.5** Update policy response schema
- [x] **1.2.6** Update approval detail response schema
- [x] **1.2.7** Frontend: SoD conflict warning in assign dialog
- [x] **1.2.8** Frontend: SoD conflicts section in approval detail
- [x] **1.2.9** Frontend: `sod_enforcement_mode` in policy editor
- [x] **1.2.10** Frontend: "Test Assignment" SoD check button

> **Break 1 status:** `DONE` | Tasks: 20/21 complete (1.2.4 Redis cache deferred as optimization) | TypeScript: CLEAN

---

#### BREAK 2 — Week 2: Notifications (14 tasks)

**1.3 Email & In-App Notifications**
- [x] **1.3.1** Migration: `dfsecure_notification_preferences` + `dfsecure_notifications`
- [x] **1.3.2** `notification_service.py`
- [x] **1.3.3** `email.py` — SMTP client + HTML templates (string formatting, no Jinja2 dep)
- [x] **1.3.4** Email templates (5 templates: approval_pending, approval_decided, expiry_warning, sod_violation, monitoring_alert)
- [x] **1.3.5** `event_bus.py` — Redis pub/sub SSE
- [x] **1.3.6** SSE endpoint: `GET /events/stream`
- [x] **1.3.7** Notification CRUD + preferences endpoints
- [x] **1.3.8** Wire notifications into existing services (ApprovalService, RailguardService, expiry/scan tasks)
- [x] **1.3.9** `process_notification_queue_task` Celery Beat (every 60s)
- [x] **1.3.10** Frontend: notification bell icon + badge (unread count, red badge)
- [x] **1.3.11** Frontend: NotificationDropdown (click bell, recent list, mark read, mark all read)
- [x] **1.3.12** Frontend: NotificationPreferencesPanel (in Settings tab, toggles per type)
- [x] **1.3.13** Frontend: SSE hook `useDFSecureNotifications()` (fetch-based SSE reader)
- [x] **1.3.14** Frontend: toast notifications (bottom-right, auto-dismiss 5s)

> **Break 2 status:** `DONE` | Tasks: 14/14 complete | TypeScript: CLEAN

---

#### BREAK 3 — Week 3: SoD Remediation + Continuous Monitoring (21 tasks)

**1.4 SoD Remediation Workflow**
- [x] **1.4.1** Migration: remediation columns on violations + `dfsecure_mitigating_controls`
- [x] **1.4.2** `remediation_service.py`
- [x] **1.4.3** Mitigating controls CRUD endpoints
- [x] **1.4.4** Remediation action endpoints
- [x] **1.4.5** Auto-remediation via Railguard (REMOVE_ROLE_A/B → creates removal request)
- [x] **1.4.6** Seed data: `mitigating_controls.json` (10 controls with SOX IDs)
- [x] **1.4.7** Frontend: "Remediate" button + RemediationDialog
- [x] **1.4.8** Frontend: RemediationDialog details (action picker, deadline, justification, control selector)
- [x] **1.4.9** Frontend: remediation status column + filter (OPEN/IN_REMEDIATION/REMEDIATED/ACCEPTED/DEFERRED)
- [x] **1.4.10** Frontend: MitigatingControlsSection (in Settings tab, CRUD + seed)
- [x] **1.4.11** Frontend: Dashboard "Open SoD Violations" card (count in violations toolbar)

**1.5 Continuous Monitoring**
- [x] **1.5.1** Migration: `dfsecure_monitoring_events` + monitoring columns on connections
- [x] **1.5.2** `monitoring_service.py` (detect changes, classify authorized/unauthorized)
- [x] **1.5.3** Redis state: role hashes per user (`dfs:monitor:{conn}:{user}:roles_hash`)
- [x] **1.5.4** `continuous_monitoring_task` Celery Beat (every 5 min)
- [x] **1.5.5** Monitoring events endpoints (list, acknowledge, dashboard stats)
- [x] **1.5.6** Auto-classify authorized changes (matches recent DFSecure assignments)
- [x] **1.5.7** Frontend: Monitoring sub-tab in Scans (events grid + timeline + acknowledge)
- [x] **1.5.8** Frontend: Dashboard "Unauthorized Changes" card (24h stats)
- [ ] **1.5.9** Frontend: monitoring toggle in Settings _(deferred — requires connection update endpoint)_
- [ ] **1.5.10** Frontend: monitoring badge on connection card _(deferred — requires connection response update)_

> **Break 3 status:** `DONE` | Tasks: 19/21 complete (1.5.9-1.5.10 deferred — monitoring toggle needs connection update) | TypeScript: CLEAN

---

#### BREAK 4 — Week 4: JML Leaver + Governance Bridge (22 tasks)

**1.6 JML Leaver Flow**
- [x] **1.6.1** Migration: lifecycle columns on `dfsecure_fusion_users`
- [x] **1.6.2** `lifecycle_service.py`
- [x] **1.6.3** `jml_leaver_check_task` Celery Beat
- [x] **1.6.4** Leaver endpoints
- [x] **1.6.5** Connection-level leaver config
- [x] **1.6.6** Frontend: lifecycle column in Users grid
- [x] **1.6.7** Frontend: leaver alert banner
- [x] **1.6.8** Frontend: Dashboard "Leavers Pending Review" card
- [x] **1.6.9** Frontend: leaver revocation mode in Settings

**1.7 DFNexus Issue Tracker Integration**
- [x] **1.7.1** Migration: `governance_issue_id` + `governance_issue_number` on approval_requests, sod_violations, monitoring_events
- [x] **1.7.2** `governance_bridge_service.py` — create/update issues in DFNexus (direct ORM, same DB)
- [x] **1.7.3** Wire into `RailguardService.evaluate()` — create DFNexus Issue on REQUIRE_APPROVAL
- [x] **1.7.4** Wire into `ApprovalService.approve()/reject()` — update DFNexus Issue status + comment
- [x] **1.7.5** Wire into `run_security_scan_task` — create issue on non-compliant results
- [x] **1.7.6** Wire into `SoDService` — create issue per violation (via governance_bridge in scan task)
- [x] **1.7.7** Wire into `continuous_monitoring_task` — create issue on unauthorized changes
- [x] **1.7.8** Wire into `jml_leaver_check_task` — create critical issue on leaver detected
- [x] **1.7.9** Connection-level toggle: `create_governance_issues` on connections
- [x] **1.7.10** `GET /governance/issues` + `/governance/stats` proxy endpoints
- [x] **1.7.11** Frontend: GovernanceIssueBadge (ISS-XXXX) on approval requests
- [x] **1.7.12** Frontend: GovernanceIssueBadge on SoD violations
- [x] **1.7.13** Frontend: GovernanceIssueBadge on monitoring events
- [x] **1.7.14** Frontend: Dashboard "Open DFNexus Issues" card
- [x] **1.7.15** Frontend: `create_governance_issues` toggle in Settings

> **Break 4 status:** `DONE` | Tasks: 22/22 complete

#### Phase 1 — OVERALL STATUS

| Break | Week | Status | Tasks |
|-------|------|--------|-------|
| Break 1 | 1 | `DONE` | 21/21 |
| Break 2 | 2 | `DONE` | 14/14 |
| Break 3 | 3 | `DONE` | 19/21 (2 deferred) |
| Break 4 | 4 | `DONE` | 22/22 |
| **Total** | **1–4** | **`DONE`** | **76/78** |

---

### PHASE 2: Governance Maturity (Weeks 5–10)

#### BREAK 1 — Weeks 5–6: SOX Compliance + SoD Simulation + Phase 1 Deferred (13 tasks)

**Phase 1 Deferred** ✅
- [x] **1.5.9** Frontend: monitoring toggle + interval selector per connection in Settings
- [x] **1.5.10** Frontend: monitoring badge on connection card

**2.1 SOX/Compliance Framework Tagging** ✅
- [x] **2.1.1** Migration: `dfsecure_compliance_tags`
- [x] **2.1.2** Compliance tag service (CRUD, bulk tag, search)
- [x] **2.1.3** Compliance tag endpoints (list, create, delete, bulk, seed)
- [x] **2.1.4** Seed data: `compliance_tags.json` (17 SOX/ITGC/GDPR/HIPAA/ISO27001 controls)
- [x] **2.1.5** Frontend: ComplianceTagsSection in Settings tab
- [x] **2.1.6** Frontend: tag badges on SoD rules + mitigating controls (ComplianceTagBadges)
- [x] **2.1.7** Include tags in scan report exports (PDF + XLSX)

**2.2 SoD Simulation / What-If** ✅
- [x] **2.2.1** `SoDService.simulate()` — merge proposed + existing, check all SoD rules
- [x] **2.2.2** `POST /sod/simulate` endpoint
- [x] **2.2.3** Frontend: SoDSimulationPanel in SoDSection (also rendered in SoDViolationsSection)
- [x] **2.2.4** Frontend: "What-If" user selector on UsersTab with SoDSimulationPanel

> **Break 1 status:** `DONE` | Tasks: 13/13

---

#### BREAK 2 — Weeks 7–8: Role Hierarchy + Dormant Detection (11 tasks)

**2.3 Role Hierarchy Visualization** ✅
- [x] **2.3.1** `RoleService.discover_hierarchy()` + Redis cache (`dfs:role_hierarchy:{conn_id}:{role_code}`, TTL 600s)
- [x] **2.3.2** `GET /roles/{id}/hierarchy` endpoint
- [x] **2.3.3** Frontend: RoleHierarchyTree component (expandable tree, role_type icons)
- [x] **2.3.4** Frontend: role detail side sheet with hierarchy + SoD conflicts + compliance tags
- [x] **2.3.5** Frontend: "Expand Hierarchy" on user's assigned roles

**2.5 Dormant/Unused Role Detection** ✅
- [x] **2.5.1** `dormant_detection_service.py` — analyze role assignments older than `DORMANT_THRESHOLD_DAYS`
- [x] **2.5.2** Migration: `is_dormant` + `dormant_since` on role_assignments
- [x] **2.5.3** `detect_dormant_roles_task` Celery Beat daily (04:00 UTC)
- [x] **2.5.4** Dormant roles endpoint + bulk remove
- [x] **2.5.5** Frontend: dormant badge + filter toggle + bulk "Request Removal"
- [x] **2.5.6** Frontend: Dashboard "Dormant Roles" card

> **Break 2 status:** `DONE` | Tasks: 11/11 complete | TypeScript: CLEAN

---

#### BREAK 3 — Weeks 9–10: Multi-Stage Approval Routing (7 tasks)

**2.4 Multi-Stage Approval Routing**
- [x] **2.4.1** Migration: `dfsecure_approval_stages` + `dfsecure_approval_stage_decisions` + columns on approvals
- [x] **2.4.2** Update `ApprovalService.approve()` — multi-stage advancement (advance stage or execute on final)
- [x] **2.4.3** Update `RailguardService.evaluate()` — stage-aware request creation
- [x] **2.4.4** `auto_advance_stale_stages_task` — Celery Beat: advance past timeout
- [x] **2.4.5** Approval stage CRUD endpoints (list, create, update, delete, reorder)
- [x] **2.4.6** Frontend: ApprovalStageEditor in RailguardPolicyEditor
- [x] **2.4.7** Frontend: stage progress bar + per-stage decision history in ApprovalsTab

> **Break 3 status:** `DONE` | Tasks: 7/7

#### Phase 2 — OVERALL STATUS

| Break | Weeks | Status | Tasks |
|-------|-------|--------|-------|
| Break 1 | 5–6 | `DONE` | 13/13 |
| Break 2 | 7–8 | `DONE` | 11/11 |
| Break 3 | 9–10 | `DONE` | 7/7 |
| **Total** | **5–10** | **IN PROGRESS** | **24/31** |

---

### PHASE 3: Self-Service & Lifecycle (Weeks 11–16)

#### Tasks

**3.1 Self-Service Access Request Portal**
- [x] **3.1.1** Access request submission endpoint
- [x] **3.1.2** My requests endpoint
- [x] **3.1.3** Browsable catalog endpoint
- [x] **3.1.4** Frontend: "Request Access" tab
- [x] **3.1.5** Frontend: "My Requests" section
- [x] **3.1.6** Frontend: SoD pre-check at request time

**3.2 Automated De-Provisioning**
- [x] **3.2.1** AUTO_REVOKE mode in LifecycleService
- [x] **3.2.2** Configurable grace period
- [x] **3.2.3** "Mover" detection via monitoring
- [x] **3.2.4** Frontend: lifecycle dashboard

**3.3 Elevated/Firefighter Access**
- [x] **3.3.1** Migration: `dfsecure_elevated_access_sessions`
- [x] **3.3.2** `elevated_access_service.py`
- [x] **3.3.3** Elevated access endpoints
- [x] **3.3.4** Railguard: ELEVATED_ACCESS operation type
- [x] **3.3.5** Frontend: ElevatedAccessPanel
- [x] **3.3.6** Frontend: Dashboard "Active Elevated Sessions" card

#### Phase 3 — IMPLEMENTATION LOG

```
## Phase 3 Implementation Log — STATUS: DONE (16/16)

### Break 1: Self-Service Access Request Portal (3.1) — DONE (6/6)
- access_requests.py: POST submit, GET my-requests, GET catalog, POST withdraw
- Frontend: RequestAccessTab (role catalog browser, cart, SoD pre-check, My Requests)
- Wired into router, dfsecure-api.ts, useDFSecure.ts, DFSecurePage tabs

### Break 2: Automated De-Provisioning (3.2) — DONE (4/4)
- Migration 0011: leaver_grace_period_days on connections, mover_detected_at on users
- LifecycleService: auto_revoke_past_grace(), detect_movers(), acknowledge_mover()
- JML leaver task updated with grace period support
- Continuous monitoring task flags movers on unauthorized external role changes
- Lifecycle endpoint: POST /movers/{user_id}/acknowledge
- Connection schema: leaver_revocation_mode, leaver_grace_period_days exposed
- Dashboard: enhanced lifecycle stats (active/leaver/mover/revoked/archived)

### Break 3: Elevated/Firefighter Access (3.3) — DONE (6/6)
- Migration 0012: dfsecure_elevated_access_sessions table
- Model: DFSecureElevatedAccessSession (status, duration, countdown, auto-expiry)
- ElevatedAccessService: request, activate, revoke, expire, list active/history
- Endpoints: POST request, GET active, GET active/count, GET history, POST activate, POST revoke
- Celery Beat: expire_elevated_sessions every 5 min
- Railguard integration: ELEVATED_ACCESS operation type routed through evaluate()
- Frontend: ElevatedAccessPanel (request form, active sessions with countdown timer, history)
- AssignmentsTab: new "Elevated Access" sub-tab
- Dashboard: "Active Elevated Sessions" card with live count
```

---

### PHASE 4: Integration & Analytics (Weeks 17–22)

#### Tasks

**4.1 AI-Powered Risk Recommendations**
- [x] **4.1.1** `ai_risk_service.py`
- [x] **4.1.2** Single user risk assessment endpoint
- [x] **4.1.3** Batch risk assessment endpoint (Celery)
- [x] **4.1.4** AI prompt engineering
- [x] **4.1.5** Migration: risk columns on fusion_users
- [x] **4.1.6** Frontend: risk score badge on users
- [x] **4.1.7** Frontend: AI risk panel in user detail
- [x] **4.1.8** Frontend: Dashboard risk cards

**4.2 Role Usage Analytics & Dashboards**
- [x] **4.2.1** `analytics_service.py`
- [x] **4.2.2** Analytics endpoints (5 endpoints)
- [x] **4.2.3** Frontend: Recharts integration
- [x] **4.2.4** Frontend: enhanced Dashboard with charts
- [x] **4.2.5** Frontend: "Analytics" sub-tab with date range picker

**4.3 Webhook Connectors**
- [x] **4.3.1** Migration: `dfsecure_webhook_configs`
- [x] **4.3.2** `webhook_service.py`
- [x] **4.3.3** Webhook CRUD + test endpoints
- [x] **4.3.4** Wire into notification service
- [x] **4.3.5** Frontend: WebhookConfigPanel

**4.4 External ITSM Connectors (Optional)**
- [x] **4.4.1** Migration: `dfsecure_itsm_integrations` + ITSM columns on approvals
- [x] **4.4.2** ServiceNow integration service
- [x] **4.4.3** Jira integration service
- [x] **4.4.4** Wire into ApprovalService (alongside governance issue)
- [x] **4.4.5** ITSM CRUD + test endpoints
- [x] **4.4.6** Frontend: ITSMConfigPanel in Settings
- [x] **4.4.7** Frontend: ITSM ticket link in approval detail

**4.5 Oracle EBS Legacy User Import**
- [x] **4.5.1** Migration: `dfsecure_ebs_role_mappings`
- [x] **4.5.2** Seed data: `ebs_to_fusion_mappings.json`
- [x] **4.5.3** `ebs_import_service.py`
- [x] **4.5.4** EBS import endpoints
- [x] **4.5.5** Frontend: EBSImportPanel
- [x] **4.5.6** AI-assisted mapping for unmapped responsibilities

#### Phase 4 — IMPLEMENTATION LOG

```
## Phase 4 Implementation Log — STATUS: COMPLETE (31/31 tasks)

Break 1 — AI-Powered Risk Recommendations (4.1): 2026-03-12
  - ai_risk_service.py: AI Gateway integration (httpx, vk-dataforge-dfsecure-001)
  - Migration 0013: risk_score, risk_assessment (JSONB), risk_assessed_at on fusion_users
  - Endpoints: POST /ai/risk-assessment, POST /ai/batch-risk-assessment, GET /ai/risk-stats
  - Celery task: batch_risk_assessment_task
  - Frontend: RiskScoreBadge, AIRiskPanel, Dashboard risk cards (avg score, high-risk count, distribution)

Break 2 — Analytics & Webhooks (4.2 + 4.3): 2026-03-12
  - analytics_service.py: compliance/assignment/sod trend, top roles, risk distribution
  - Endpoints: 5x GET /analytics/* with days + connection_id filters
  - Migration 0014: dfsecure_webhook_configs (ARRAY event_types, JSONB headers)
  - webhook_service.py: HMAC-SHA256 delivery, 10 event types, failure tracking
  - Wired into notification_service.notify() for automatic webhook dispatch
  - Frontend: AnalyticsDashboard (5 Recharts), WebhookConfigPanel (full CRUD + test)

Break 3 — ITSM Connectors (4.4): 2026-03-12
  - Migration 0015: dfsecure_itsm_integrations + itsm_ticket_id/url on approvals + dfsecure_ebs_role_mappings
  - itsm_servicenow_service.py: incident CRUD, Bearer auth
  - itsm_jira_service.py: issue CRUD, Bearer auth
  - Endpoints: ITSM CRUD + test connection
  - Frontend: ITSMConfigPanel in Settings (ServiceNow/Jira/Azure DevOps)

Break 4 — EBS Import (4.5): 2026-03-12
  - ebs_import_service.py: CSV parse, mapping CRUD, AI suggest via AI Gateway
  - Seed data: 30 EBS R12→Fusion role mappings (ebs_to_fusion_mappings.json)
  - Endpoints: mappings CRUD, seed, upload, generate-plan, ai-suggest
  - Frontend: EBSImportPanel in Assignments tab (sub-tab), OracleDataGrid, AI suggest button
```

---

## 13. Risk Register

| Risk | Impact | Likelihood | Mitigation |
|------|--------|------------|------------|
| SMTP configuration varies by customer environment | Medium | High | Support multiple SMTP providers; in-app notifications work without email |
| Oracle REST API rate limits hit during continuous monitoring | Medium | High | Monitoring uses hash-based change detection (only full fetch on hash mismatch) |
| Multi-stage approvals increase time-to-provision | Low | Medium | Auto-advance after timeout option; clear SLA visibility in UI |
| SoD pre-check performance on large rule sets | Low | Medium | Pre-computed adjacency matrix cached in Redis (O(1) lookup) |
| Elevated access sessions not cleaned up on container restart | Medium | Low | Celery Beat reconciliation task on startup; expires_at is persisted in DB |
| ServiceNow/Jira API changes break ITSM integration | Medium | Medium | Versioned API clients; test connection endpoint validates on setup |
| AI risk assessments produce inconsistent scores | Medium | Medium | Deterministic scoring fallback if AI Gateway unavailable; human review always available |
| EBS responsibility names don't match cleanly to Fusion roles | Medium | High | AI-assisted mapping + manual override; confidence scoring on AI suggestions |
| Continuous monitoring creates noise for large orgs (1000+ users) | Medium | Medium | Configurable monitoring scope (specific users/roles only); aggregate alerts |

---

## 14. Success Metrics

### Phase 1 (P1 Closure) Success Criteria

| Metric | Target |
|--------|--------|
| SoD violations prevented pre-provisioning | > 0 blocked per week (proves value) |
| Average approval response time (with email alerts) | < 4 hours (vs unlimited without notifications) |
| Role assignments with expiry date set | > 50% of implementation consultant assignments |
| Leavers detected within 6 hours of Oracle suspension | 100% (Celery Beat reliability) |
| Monitoring events detected vs manual audit | > 95% match rate |

### Phase 2 (Governance Maturity)

| Metric | Target |
|--------|--------|
| SOX controls tagged to DFSecure resources | > 80% of SoD rules tagged |
| SoD simulations run per week | > 5 (proves adoption of what-if analysis) |
| Dormant roles flagged and reviewed | > 90% of flagged roles actioned within 30 days |
| Multi-stage approvals completing within SLA | > 90% |

### Phase 3 (Self-Service & Lifecycle)

| Metric | Target |
|--------|--------|
| Self-service requests vs admin-initiated | > 30% self-service (adoption indicator) |
| Auto de-provisioned leavers | 100% (for AUTO_REVOKE connections) |
| Elevated access sessions without overstay | 100% (auto-expiry guarantees this) |
| ITSM tickets linked to approvals | > 80% (for ITSM-integrated connections) |

### Phase 4 (Analytics & Intelligence)

| Metric | Target |
|--------|--------|
| Users with AI risk scores | 100% of discovered users |
| Dashboard engagement (views/week) | > 3x vs v1 (charts drive engagement) |
| EBS migrations using import tool | > 50% of EBS-to-Fusion projects |

---

## Appendix A: v1 → v2 Competitive Position Improvement

| Competitor | v1 Win Rate | v2 Target Win Rate | Key v2 Improvements |
|------------|-------------|---------------------|---------------------|
| **Oracle Native (Security Console)** | 70% | 85% | + Continuous monitoring, SoD prevention, analytics |
| **Pathlock** | 30% | 55% | + SoD remediation, mitigating controls, SOX tagging, pre-provision check |
| **SafePaaS** | 35% | 55% | + Continuous monitoring, dormant detection, remediation workflow |
| **Saviynt/SailPoint** | 15% | 35% | + Self-service portal, multi-stage approval, lifecycle management (still won't match full IGA) |
| **Appsian** | N/A | N/A | Different category (real-time data protection) — not competing |
| **CyberArk/BeyondTrust** | N/A | N/A | Different category (PAM) — elevated access feature provides basic overlap |

## Appendix B: Effort Estimates

| Phase | Backend Tasks | Frontend Tasks | Total Tasks | Estimated Effort |
|-------|--------------|----------------|-------------|-----------------|
| Phase 1 (P1 Closures + Governance Bridge) | 45 | 33 | 78 | 4 weeks |
| Phase 2 (Governance) | 18 | 14 | 32 | 6 weeks |
| Phase 3 (Self-Service) | 11 | 8 | 19 | 6 weeks |
| Phase 4 (Analytics + External ITSM) | 24 | 19 | 43 | 6 weeks |
| **Total** | **98** | **74** | **172** | **22 weeks** |

---

*End of DFSecure Implementation Plan v2.0*
