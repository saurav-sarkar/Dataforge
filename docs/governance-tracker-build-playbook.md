# DataForge AI — Governance Tracker Build Playbook
# Using Claude Code: Learn by Doing

## Overview
This playbook gives you exact prompts to type into Claude Code, session by session.
Each session teaches a Claude Code skill while building the full Governance Tracker — adding Task management, cross-linking, labels, SLA/aging, dashboards, and auto-generation on top of the existing Issue (18 endpoints) and Decision (9 endpoints) system.

---

## What Exists Today

Before you begin, here's a snapshot of the governance system you're building on.

### Current Database Tables (Platform DB)

| Table | Purpose | Key Columns |
|-------|---------|-------------|
| `issues` | Issue tracking (30+ cols) | id, issue_number (ISS-NNNN), project_id(FK), wave_id(FK), dataset_id(FK), rule_id(FK), batch_id, parent_issue_id(self-ref), title, description, issue_type, severity, priority(1-5), status, source, is_auto_generated, raised_by/at, assigned_to/at, resolved_by/at, resolution_notes, affected_records/fields/data(JSONB), validation_context(JSONB), evidence(JSONB), attachments(JSONB), tags(JSONB), watchers(JSONB), due_date, estimated_hours, actual_hours, soft-delete, audit |
| `issue_comments` | Threaded comments on issues | id, issue_id(FK CASCADE), parent_comment_id(self-ref), comment_type, comment_text, mentions(JSONB), old/new_status, attachments(JSONB), audit |
| `issue_history` | Audit trail for issues | id, issue_id(FK CASCADE), field_name, old/new_value, old/new_value_json(JSONB), change_type, change_description, changed_by/at, ip_address, user_agent, meta_data(JSONB) |
| `decisions` | Decision tracking (35+ cols) | id, decision_number (DEC-NNNN), project_id(FK), wave_id(FK), dataset_id(FK), issue_id(FK), superseded_by_id/supersedes_id(self-ref), title, description, decision_type, impact, status, rationale, alternatives_considered(JSONB), 3-tier approval fields (business/technical/client), implementation fields, affected_entities(JSONB), attachments(JSONB), tags(JSONB), soft-delete, audit |
| `decision_comments` | Threaded comments on decisions | Same structure as issue_comments, FK → decisions.id |
| `decision_history` | Audit trail for decisions | Same structure as issue_history, FK → decisions.id |
| `rulesets` | Rule set definitions | id, project_id(FK), ruleset_code, ruleset_name, version, rule_type, is_locked, is_active |
| `ruleset_rules` | Individual rules within sets | id, ruleset_id(FK), rule_code, rule_name, priority, rule_expression, on_failure |

### Current API Endpoints

**Issues** (`/api/v1/issues/issues/*`) — 18 endpoints:
- CRUD: create, list (17 filter params), get by ID, get by number, update, soft delete
- Status: change status, assign, resolve, reopen
- Comments: add, list, update, delete
- History: list
- Bulk: status update, assign
- Statistics: summary

**Decisions** (`/api/v1/decisions/decisions/*`) — 9 endpoints:
- CRUD: create, list (9 filters), get by ID, update, soft delete
- Workflow: submit for approval, approve/reject, mark implemented
- Statistics: summary

### Current Frontend

| File | Purpose | Size |
|------|---------|------|
| `frontend/src/pages/GovernancePage.tsx` | 2 tabs (Issues/Decisions), issue detail panel, create/bulk/delete dialogs | ~1,255 lines |
| `frontend/src/lib/governance-types.ts` | All TS types, enums, display configs | ~475 lines |
| `frontend/src/lib/governance-api.ts` | issuesApi (18 fns) + decisionsApi (9 fns) via fetch `request()` | ~253 lines |
| `frontend/src/hooks/useGovernance.ts` | 18+ React Query hooks with govKeys factory | ~383 lines |

### Current Services

| File | Class | Line Count | Key Methods |
|------|-------|------------|-------------|
| `services/issue_service.py` | `IssueService(db)` | 713 | CRUD, change_status, resolve, reopen, assign, comments, history, statistics, _generate_issue_number |
| `services/decision_service.py` | `DecisionService(db)` | 781 | CRUD, submit_for_approval, approve_decision (3-tier), implement_decision (24hr cooling-off), supersede, comments, history, statistics |

### Current Migration Chain
```
_0028 → _0029 → _0030 → _0031 (latest)
```
Next migration will be `20260209_0032_...`

---

## What We're Building

### Gap Summary

| Gap | What's Missing | Impact |
|-----|---------------|--------|
| GAP 1 | No Task management (no table, no service, no endpoints, no UI tab) | Can't track work items |
| GAP 2 | No metadata dimensions on Issues/Decisions (operating_company_id, erp_system_id, erp_module_id, entity_type_id, sub_entity_type_id) | Can't filter by OpCo, ERP, entity |
| GAP 3 | No cross-linking between Issues ↔ Decisions ↔ Tasks | No traceability |
| GAP 4 | No transferability (convert Issue → Task, etc.) | No workflow flexibility |
| GAP 5 | No structured labels (only JSONB tags array) | No colored/categorized labels |
| GAP 6 | No aging & SLA tracking | No overdue detection |
| GAP 7 | No dashboard view (statistics endpoints exist but no UI) | No at-a-glance view |
| GAP 8 | No auto-generation engine (schemas exist but no triggers) | No automated item creation |
| GAP 9 | Frontend project_id hardcoded to `''` | GovernancePage not project-scoped |

### Data Model Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                        Platform DB                                  │
│                                                                     │
│  ┌──────────┐    ┌──────────────┐    ┌──────────┐                  │
│  │  issues   │◄──►│ governance_  │◄──►│decisions │                  │
│  │  (30+col) │    │ item_links   │    │ (35+col) │                  │
│  └────┬──┬──┘    └──────┬───────┘    └────┬──┬──┘                  │
│       │  │              │                  │  │                      │
│       │  │         ┌────▼────┐             │  │                      │
│       │  │         │  tasks   │             │  │                      │
│       │  │         │ (NEW)   │             │  │                      │
│       │  │         └────┬────┘             │  │                      │
│       │  │              │                  │  │                      │
│       │  └──────────────┼──────────────────┘  │                      │
│       │                 │                     │                      │
│  ┌────▼─────────────────▼─────────────────────▼────┐                │
│  │         governance_item_labels (junction)        │                │
│  │  item_type (issue/decision/task) + item_id       │                │
│  └──────────────────────┬──────────────────────────┘                │
│                         │                                           │
│                   ┌─────▼──────────┐                                │
│                   │governance_labels│                                │
│                   │ (project-scoped)│                                │
│                   └────────────────┘                                │
│                                                                     │
│  ┌──────────────────┐  ┌──────────────────┐                        │
│  │ sla_configurations│  │governance_saved_ │                        │
│  │ (per project)     │  │filters           │                        │
│  └──────────────────┘  └──────────────────┘                        │
│                                                                     │
│  Metadata FKs on issues, decisions, tasks:                          │
│  operating_company_id → operating_companies.id                      │
│  erp_system_id        → erp_systems.id                              │
│  erp_module_id        → erp_modules.id                              │
│  entity_type_id       → entity_types.id                             │
│  sub_entity_type_id   → entity_types.id                             │
└─────────────────────────────────────────────────────────────────────┘
```

---

## SESSION 1: Task Management Core — Model, Service, Endpoints
**Claude Code Skills You'll Learn:** Multi-table migration, service scaffolding from existing patterns, endpoint creation

### Step 1: Start Claude Code in your project
```powershell
cd C:\MyWorkspace\DataForgeAI\dataforgeAI-repos\df-DASM
claude
```

### Step 2: Create the task management database migration
```
Read these files for context:
- src/models/governance_models.py (existing Issue and Decision models)
- migrations/versions/ (list the files to find the latest revision)
- CLAUDE.md (project patterns)

Create an Alembic migration file: migrations/versions/20260209_0032_governance_tracker_v2.py

This migration should create these tables:

1. tasks — Full task tracking table modeled on issues:
   - id (UUID PK, gen_random_uuid)
   - task_number (String 50, unique, indexed) — format: TSK-0001
   - project_id (UUID, FK → projects.id CASCADE, NOT NULL, indexed)
   - wave_id (UUID, FK → waves.id SET NULL, nullable, indexed)
   - parent_task_id (UUID, FK → tasks.id SET NULL, nullable) — self-ref for sub-tasks
   - title (String 500, NOT NULL)
   - description (Text, NOT NULL)
   - task_type (new enum 'tasktype': data_mapping, data_validation, data_cleansing, configuration, testing, documentation, review, approval, deployment, other)
   - status (new enum 'taskstatus': todo, in_progress, on_hold, blocked, in_review, done, cancelled)
   - priority (Integer, NOT NULL, default=3) — 1=highest, 5=lowest
   - source_type (new enum 'governanceitemtype': issue, decision, task) — nullable, what spawned this task
   - source_id (UUID, nullable) — polymorphic ref to source item
   - assigned_to (String 100, nullable, indexed)
   - assigned_at (DateTime, nullable)
   - due_date (DateTime, nullable)
   - estimated_hours (Integer, nullable)
   - actual_hours (Integer, nullable)
   - completion_pct (Integer, default=0) — 0 to 100
   - tags (JSONB, nullable)
   - watchers (JSONB, nullable)
   - attachments (JSONB, nullable)
   - created_at, updated_at (DateTime, NOT NULL, utcnow defaults)
   - created_by, updated_by (String 100, NOT NULL)
   - is_deleted (Boolean, default=False)
   - deleted_at (DateTime, nullable)
   - deleted_by (String 100, nullable)
   Indexes: task_number, (project_id, status), (assigned_to, status), created_at

2. task_comments — Same pattern as issue_comments:
   - id (UUID PK), task_id (FK → tasks.id CASCADE), parent_comment_id (self-ref FK)
   - comment_type (reuse existing 'commenttype' enum), comment_text, mentions(JSONB)
   - old_status, new_status (String 50, nullable)
   - attachments(JSONB), created_by, created_at, updated_at, is_deleted
   Indexes: (task_id, created_at)

3. task_history — Same pattern as issue_history:
   - id (UUID PK), task_id (FK → tasks.id CASCADE)
   - field_name, old_value, new_value, old_value_json(JSONB), new_value_json(JSONB)
   - change_type, change_description, changed_by, changed_at
   - ip_address, user_agent, meta_data(JSONB)
   Indexes: (task_id, changed_at), field_name, changed_by

4. task_dependencies — Task blocking/dependency relationships:
   - id (UUID PK)
   - task_id (UUID, FK → tasks.id CASCADE, NOT NULL)
   - depends_on_task_id (UUID, FK → tasks.id CASCADE, NOT NULL)
   - dependency_type (new enum 'dependencytype': finish_to_start, start_to_start, finish_to_finish)
   - notes (Text, nullable)
   - created_by (String 100, NOT NULL)
   - created_at (DateTime, NOT NULL)
   Unique constraint: (task_id, depends_on_task_id)

Use values_callable=lambda x: [e.value for e in x] for ALL new enums so
Postgres stores lowercase values. Create enums via sa.Enum with create_type=True.

Down revision: the revision ID of migration _0031.
Show me the migration file but do NOT run it yet.
```

> **What you're learning:** Claude Code will read the existing governance models to match
> exact patterns — UUID PKs, JSONB fields, soft-delete columns, index naming conventions.
> The `values_callable` instruction prevents the common enum name/value mismatch bug.

### Step 3: Review and run the migration
After reviewing the generated migration file:
```
Run the migration:
docker exec -it df-dasm-api alembic upgrade head

Then verify the tables were created:
docker exec -it df-dasm-postgres psql -U dataforge -d dataforge_platform -c "\dt tasks*"
docker exec -it df-dasm-postgres psql -U dataforge -d dataforge_platform -c "\d tasks"
```

> **What you're learning:** Always verify migrations by checking the actual DB.
> If the migration fails, Claude sees the error traceback and can fix the
> revision dependency or enum creation order.

### Step 4: Create the SQLAlchemy Task models
```
Read src/models/governance_models.py for reference patterns.

Add the Task, TaskComment, TaskHistory, and TaskDependency models to the
SAME file (governance_models.py) since they're part of the governance domain.

New enums to add at the top of the file:
- TaskStatus (str enum): todo, in_progress, on_hold, blocked, in_review, done, cancelled
- TaskType (str enum): data_mapping, data_validation, data_cleansing, configuration, testing, documentation, review, approval, deployment, other
- GovernanceItemType (str enum): issue, decision, task
- DependencyType (str enum): finish_to_start, start_to_start, finish_to_finish

Model patterns to follow from Issue/IssueComment/IssueHistory:
- Use SQLEnum with values_callable for DB storage
- Same JSONB field patterns for tags, watchers, attachments
- Self-referential FK for parent_task_id (sub-tasks)
- Cascade delete on comments and history
- Back_populates relationships

Also add the import to src/models/__init__.py.
Show me before applying.
```

### Step 5: Create task Pydantic schemas
```
Read schemas/governance_schemas.py for existing Issue/Decision schema patterns.

Add the Task schemas to the SAME file (governance_schemas.py):

- TaskStatus, TaskType, GovernanceItemType, DependencyType (str enums matching model enums)
- TaskBase(BaseModel): project_id(UUID), wave_id(opt UUID), parent_task_id(opt UUID), title(str 1-200), description(str), task_type(TaskType), priority(int 1-5, default=3), assigned_to(opt str), due_date(opt datetime), estimated_hours(opt int), tags(list[str]), attachments(list), metadata(dict)
- TaskCreate(TaskBase): created_by(str), status(TaskStatus, default=todo), source_type(opt GovernanceItemType), source_id(opt UUID)
- TaskUpdate(BaseModel): all fields optional (same pattern as IssueUpdate)
- TaskResponse(TaskBase): id, task_number, status, source_type, source_id, assigned_at, actual_hours, completion_pct, watchers, created_at/by, updated_at/by, project_name(opt), wave_name(opt), comment_count(int=0), sub_task_count(int=0). ConfigDict(from_attributes=True)
- TaskListResponse: items(list[TaskResponse]), total, page, page_size, pages
- TaskStatistics: total_tasks, by_status(dict), by_type(dict), by_priority(dict), open_tasks, blocked_tasks, overdue_tasks, average_completion_days(opt float)
- TaskDependencyCreate: depends_on_task_id(UUID), dependency_type(DependencyType), notes(opt str)
- TaskDependencyResponse: id, task_id, depends_on_task_id, dependency_type, task_number(opt str), depends_on_task_number(opt str), notes, created_by, created_at
```

### Step 6: Create TaskService
```
Read services/issue_service.py for the service pattern.

Create services/task_service.py with class TaskService:

Constructor: __init__(self, db: Session)

Methods (follow exact IssueService patterns):
- create_task(project_id, title, description, task_type, created_by, **kwargs) → Task
  - Auto-generate task_number (TSK-0001 format, same pattern as _generate_issue_number)
  - Create initial history entry
- get_task(task_id) → Task
- get_task_by_number(task_number) → Task
- list_tasks(skip, limit, project_id, wave_id, parent_task_id, task_type, status, priority, assigned_to, source_type, source_id, tags, overdue) → list[Task]
- count_tasks(same filters) → int
- update_task(task_id, updated_by, **kwargs) → Task (with history tracking)
- delete_task(task_id, deleted_by) → soft delete
- change_status(task_id, new_status, changed_by, comment) → Task
- assign_task(task_id, assigned_to, assigned_by, comment) → Task
- update_completion(task_id, completion_pct, updated_by) → Task
  - Auto-set status to 'done' if completion_pct == 100
- add_dependency(task_id, depends_on_task_id, dependency_type, created_by) → TaskDependency
- remove_dependency(dependency_id) → void
- list_dependencies(task_id) → list[TaskDependency]
- create_comment, update_comment, delete_comment, list_comments, count_comments
- list_history, count_history, _create_history_entry
- get_task_statistics(project_id, wave_id, days) → TaskStatistics

Use the same patterns as IssueService — db queries, soft-delete filters,
JSONB handling, pagination, history tracking on every update.
```

### Step 7: Create task API endpoints
```
Read api/v1/endpoints/issues.py for the endpoint pattern.

Create api/v1/endpoints/tasks.py with:
router = APIRouter(prefix="/tasks", tags=["Tasks"])

Endpoints (follow issues.py patterns exactly):
POST   /tasks                          — Create task (201)
GET    /tasks                          — List tasks (17 filter params like issues)
GET    /tasks/{task_id}                — Get by ID
GET    /tasks/number/{task_number}     — Get by number
PUT    /tasks/{task_id}                — Update
DELETE /tasks/{task_id}                — Soft delete (204)
POST   /tasks/{task_id}/status         — Change status
POST   /tasks/{task_id}/assign         — Assign
POST   /tasks/{task_id}/completion     — Update completion percentage
POST   /tasks/{task_id}/dependencies   — Add dependency (201)
GET    /tasks/{task_id}/dependencies   — List dependencies
DELETE /tasks/{task_id}/dependencies/{dep_id} — Remove dependency (204)
POST   /tasks/{task_id}/comments       — Add comment (201)
GET    /tasks/{task_id}/comments       — List comments
PUT    /tasks/{task_id}/comments/{cid} — Update comment
DELETE /tasks/{task_id}/comments/{cid} — Delete comment (204)
GET    /tasks/{task_id}/history        — List history
POST   /tasks/bulk/status              — Bulk status update
POST   /tasks/bulk/assign              — Bulk assign
GET    /tasks/statistics/summary       — Statistics

Then wire into api/v1/router.py:
api_router.include_router(tasks.router, prefix="/tasks", tags=["Governance - Tasks"])

Note: This will produce paths like /api/v1/tasks/tasks/* (double prefix pattern,
matching existing issues/decisions behavior).
```

> **What you're learning:** The "double prefix" pattern (`/tasks/tasks/*`) exists
> because both the endpoint router AND `router.py` define prefixes. This matches
> the existing Issues and Decisions behavior. The frontend API layer accounts for it.

### Step 8: Verify the build
```
Rebuild and verify:
docker compose up -d --build api
sleep 10
docker compose logs --tail=50 api
curl -s http://localhost:8000/health
curl -s http://localhost:8000/docs | Select-String "tasks"
```

### Step 9: Clear
```
/clear
```

---

## SESSION 2: Metadata Dimensions — Enrich Issues, Decisions, and Tasks
**Claude Code Skills You'll Learn:** ALTER TABLE migrations, modifying existing services/schemas

### Step 1: Create the metadata columns migration
```
Read src/models/governance_models.py and the migration _0032 file.

Create migration: migrations/versions/20260209_0033_add_governance_metadata_dimensions.py
Down revision: the revision ID of _0032.

ALTER TABLE issues — add 5 nullable FK columns:
- operating_company_id (UUID, FK → operating_companies.id SET NULL)
- erp_system_id (UUID, FK → erp_systems.id SET NULL)
- erp_module_id (UUID, FK → erp_modules.id SET NULL)
- entity_type_id (UUID, FK → entity_types.id SET NULL)
- sub_entity_type_id (UUID, FK → entity_types.id SET NULL)
Indexes: (project_id, entity_type_id), (project_id, operating_company_id)

ALTER TABLE decisions — add same 5 FK columns + due_date:
- operating_company_id, erp_system_id, erp_module_id, entity_type_id, sub_entity_type_id
- due_date (DateTime, nullable) — parity with issues
Indexes: (project_id, entity_type_id), (project_id, operating_company_id)

ALTER TABLE tasks — add same 5 FK columns (if not already included in _0032):
- operating_company_id, erp_system_id, erp_module_id, entity_type_id, sub_entity_type_id
Indexes: (project_id, entity_type_id), (project_id, operating_company_id)

Show me the migration file before running.
```

> **What you're learning:** ALTER TABLE migrations are common when extending existing
> tables. All 5 columns are nullable so existing data isn't affected. The dual-index
> pattern (project + entity, project + opco) optimizes the most common filter combinations.

### Step 2: Update SQLAlchemy models
```
Read src/models/governance_models.py.
Read src/models/organization_models.py for the FK target table names.

Add the 5 metadata FK columns to:
1. The Issue model (after the existing batch_id column)
2. The Decision model (after the existing issue_id column, also add due_date)
3. The Task model (should already have them if included in _0032; verify)

Each column pattern:
  operating_company_id = Column(UUID(as_uuid=True), ForeignKey("operating_companies.id", ondelete="SET NULL"), nullable=True)
  erp_system_id = Column(UUID(as_uuid=True), ForeignKey("erp_systems.id", ondelete="SET NULL"), nullable=True)
  erp_module_id = Column(UUID(as_uuid=True), ForeignKey("erp_modules.id", ondelete="SET NULL"), nullable=True)
  entity_type_id = Column(UUID(as_uuid=True), ForeignKey("entity_types.id", ondelete="SET NULL"), nullable=True)
  sub_entity_type_id = Column(UUID(as_uuid=True), ForeignKey("entity_types.id", ondelete="SET NULL"), nullable=True)

Show me the diff before applying.
```

### Step 3: Update Pydantic schemas
```
Read schemas/governance_schemas.py.

Add these optional fields to IssueBase, DecisionBase, and TaskBase:
- operating_company_id: Optional[UUID] = None
- erp_system_id: Optional[UUID] = None
- erp_module_id: Optional[UUID] = None
- entity_type_id: Optional[UUID] = None
- sub_entity_type_id: Optional[UUID] = None

Add to IssueResponse, DecisionResponse, and TaskResponse:
- operating_company_name: Optional[str] = None
- erp_system_name: Optional[str] = None
- erp_module_name: Optional[str] = None
- entity_type_name: Optional[str] = None
- sub_entity_type_name: Optional[str] = None

Add due_date to DecisionBase.

Show me the diff.
```

### Step 4: Update services with new filter params
```
Read services/issue_service.py — specifically the list_issues and count_issues methods.

Add these query parameters to list_issues and count_issues:
- operating_company_id, erp_system_id, erp_module_id, entity_type_id, sub_entity_type_id
- overdue (bool) — filter issues where due_date < now and status not in (resolved, closed)

Apply the same filter additions to:
- services/decision_service.py (list_decisions, count_decisions)
- services/task_service.py (list_tasks, count_tasks)

Also update the create/update methods to accept and store the 5 new FK fields.
Show me the diff for each file.
```

### Step 5: Update API endpoints
```
Add the 5 new query parameters to:
- api/v1/endpoints/issues.py — list_issues endpoint
- api/v1/endpoints/decisions.py — list_decisions endpoint
- api/v1/endpoints/tasks.py — list_tasks endpoint

Each gets: operating_company_id, erp_system_id, erp_module_id, entity_type_id,
sub_entity_type_id as Optional[UUID] query params.

Also add overdue: Optional[bool] = None to each list endpoint.
```

### Step 6: Run migration and verify
```
docker exec -it df-dasm-api alembic upgrade head
docker exec -it df-dasm-postgres psql -U dataforge -d dataforge_platform -c "\d issues" | Select-String "entity_type_id|operating_company_id|erp_"
docker compose up -d --build api
sleep 10
curl -s http://localhost:8000/health
```

### Step 7: Clear
```
/clear
```

---

## SESSION 3: Cross-Linking & Transferability
**Claude Code Skills You'll Learn:** Polymorphic relationships, multi-table operations, complex service logic

### Step 1: Create the cross-linking migration
```
Read src/models/governance_models.py for context.

Create migration: migrations/versions/20260209_0034_governance_cross_linking.py
Down revision: revision ID of _0033.

CREATE TABLE governance_item_links:
- id (UUID PK, gen_random_uuid)
- source_type (new enum 'governanceitemtype' if not already created: issue, decision, task) — NOT NULL
- source_id (UUID, NOT NULL) — polymorphic, no FK constraint
- target_type (same enum) — NOT NULL
- target_id (UUID, NOT NULL) — polymorphic, no FK constraint
- link_type (new enum 'linktype': related, blocks, caused_by, implements, derived_from, duplicate, transferred) — NOT NULL
- notes (Text, nullable)
- created_by (String 100, NOT NULL)
- created_at (DateTime, NOT NULL, utcnow default)
Unique constraint: (source_type, source_id, target_type, target_id, link_type)
Indexes: (source_type, source_id), (target_type, target_id), link_type

Use values_callable for all new enums.
Show me before running.
```

> **What you're learning:** Polymorphic references (source_type + source_id without
> a formal FK) are common for cross-entity linking tables. The tradeoff is no DB-level
> referential integrity, but maximum flexibility. The unique constraint prevents
> duplicate links.

### Step 2: Add the link model
```
Add to src/models/governance_models.py:

New enum: LinkType (str enum): related, blocks, caused_by, implements, derived_from, duplicate, transferred

Model: GovernanceItemLink
- Table name: governance_item_links
- Columns: id, source_type(SQLEnum GovernanceItemType), source_id, target_type, target_id, link_type(SQLEnum LinkType), notes, created_by, created_at
- No relationships (polymorphic — resolved at service layer)

Show me the diff.
```

### Step 3: Create link schemas
```
Add to schemas/governance_schemas.py:

New enums: LinkType (str enum matching model)

- LinkCreate(BaseModel): source_type(GovernanceItemType), source_id(UUID), target_type(GovernanceItemType), target_id(UUID), link_type(LinkType), notes(opt str)
- LinkResponse(BaseModel): id, source_type, source_id, target_type, target_id, link_type, notes, source_title(opt str), source_number(opt str), target_title(opt str), target_number(opt str), created_by, created_at. ConfigDict(from_attributes=True)
- TransferRequest(BaseModel): source_type(GovernanceItemType), source_id(UUID), target_type(GovernanceItemType), title(opt str — override), assigned_to(opt str), notes(opt str)
- TransferResponse(BaseModel): new_item_id(UUID), new_item_number(str), new_item_type(GovernanceItemType), link_id(UUID)
```

### Step 4: Create GovernanceLinkService
```
Create services/governance_link_service.py:

class GovernanceLinkService:
  __init__(self, db: Session)

Methods:
- create_link(source_type, source_id, target_type, target_id, link_type, created_by, notes) → GovernanceItemLink
  - Validate source and target exist (query appropriate table based on type)
  - Prevent self-linking (same type + same id)
  - Create the link record

- list_links_for_item(item_type, item_id) → list[LinkResponse]
  - Find all links where item is source OR target
  - Resolve titles/numbers for each linked item by querying the appropriate table

- delete_link(link_id) → void

- transfer_item(source_type, source_id, target_type, created_by, title_override, assigned_to, notes) → TransferResponse
  - Read the source item (issue/decision/task)
  - Create a new item of target_type, copying: title, description, project_id, wave_id, metadata dimensions, tags
  - Create a 'transferred' link between source and new item
  - Return the new item details

- list_transfers(item_type, item_id) → list of transferred items

Helper: _resolve_item(item_type, item_id) → dict with id, title, number (queries the right table)
```

### Step 5: Create link API endpoints
```
Create api/v1/endpoints/governance_links.py:

router = APIRouter(prefix="/governance-links", tags=["Governance - Links"])

POST   /governance-links                           — Create link (201)
GET    /governance-links/{item_type}/{item_id}      — List links for item
DELETE /governance-links/{link_id}                  — Delete link (204)
POST   /governance-links/transfer                   — Transfer item (201)
GET    /governance-links/transfers/{item_type}/{item_id} — List transfers

Wire into api/v1/router.py (NO additional prefix — router already has the prefix):
api_router.include_router(governance_links.router, tags=["Governance - Links"])

Note: Unlike issues/decisions/tasks, this router should NOT get a second prefix in
router.py since the endpoint paths are already fully qualified.
```

### Step 6: Run migration and verify
```
docker exec -it df-dasm-api alembic upgrade head
docker compose up -d --build api
sleep 10
curl -s http://localhost:8000/health
curl -s http://localhost:8000/docs | Select-String "governance-links"
```

### Step 7: Clear
```
/clear
```

---

## SESSION 4: Labels System — Structured Tags with Colors
**Claude Code Skills You'll Learn:** Junction table patterns, seed data, CRUD scaffolding

### Step 1: Create the labels migration
```
Read the latest migration chain to get the down revision.

Create migration: migrations/versions/20260209_0035_governance_labels.py

CREATE TABLE governance_labels:
- id (UUID PK, gen_random_uuid)
- project_id (UUID, FK → projects.id CASCADE, NOT NULL, indexed)
- name (String 100, NOT NULL)
- color_hex (String 7, NOT NULL, default='#6366f1') — hex color like #ff0000
- category (new enum 'labelcategory': priority, status, area, workflow, custom) — NOT NULL, default='custom'
- icon (String 50, nullable) — optional emoji or icon name
- description (Text, nullable)
- is_active (Boolean, default=True)
- sort_order (Integer, default=0)
- created_by (String 100, NOT NULL)
- created_at, updated_at (DateTime, NOT NULL)
Unique constraint: (project_id, name)
Indexes: (project_id, is_active), category

CREATE TABLE governance_item_labels (junction):
- id (UUID PK, gen_random_uuid)
- item_type (enum 'governanceitemtype': issue/decision/task) — NOT NULL
- item_id (UUID, NOT NULL) — polymorphic, no FK
- label_id (UUID, FK → governance_labels.id CASCADE, NOT NULL)
- assigned_by (String 100, NOT NULL)
- assigned_at (DateTime, NOT NULL, utcnow default)
Unique constraint: (item_type, item_id, label_id) — prevent duplicate labels
Indexes: (item_type, item_id), label_id

Use values_callable for the labelcategory enum.
Show me before running.
```

> **What you're learning:** The junction table uses the same polymorphic pattern
> as governance_item_links — item_type + item_id without FK constraints. This lets
> one label table serve Issues, Decisions, AND Tasks. The unique constraint prevents
> assigning the same label twice.

### Step 2: Add models and schemas
```
Add to src/models/governance_models.py:
- LabelCategory enum: priority, status, area, workflow, custom
- GovernanceLabel model (table: governance_labels)
- GovernanceItemLabel model (table: governance_item_labels)

Add to schemas/governance_schemas.py:
- LabelCategory enum
- LabelCreate: project_id(UUID), name(str 1-100), color_hex(str, default='#6366f1'), category(LabelCategory, default=custom), icon(opt str), description(opt str), sort_order(int, default=0)
- LabelUpdate: name(opt), color_hex(opt), category(opt), icon(opt), description(opt), is_active(opt bool), sort_order(opt int)
- LabelResponse: id, project_id, name, color_hex, category, icon, description, is_active, sort_order, created_by, created_at, updated_at. ConfigDict(from_attributes=True)
- ItemLabelAssign: item_type(GovernanceItemType), item_id(UUID), label_id(UUID)
- ItemLabelRemove: item_type(GovernanceItemType), item_id(UUID), label_id(UUID)

Show me the diff.
```

### Step 3: Create GovernanceLabelService
```
Create services/governance_label_service.py:

class GovernanceLabelService:
  __init__(self, db: Session)

Methods:
- create_label(project_id, name, color_hex, category, created_by, **kwargs) → GovernanceLabel
- update_label(label_id, **kwargs) → GovernanceLabel
- delete_label(label_id) → void (hard delete — also cascades to junction table)
- list_labels(project_id, category, is_active) → list[GovernanceLabel]
- assign_label(item_type, item_id, label_id, assigned_by) → GovernanceItemLabel
  - Validate the label exists and is active
  - Validate the item exists (query appropriate table)
  - Create junction record (upsert — skip if already exists)
- remove_label(item_type, item_id, label_id) → void
- list_labels_for_item(item_type, item_id) → list[LabelResponse]
- list_items_with_label(label_id, item_type) → list of item IDs
```

### Step 4: Create label API endpoints
```
Create api/v1/endpoints/governance_labels.py:

router = APIRouter(prefix="/governance-labels", tags=["Governance - Labels"])

POST   /governance-labels                                       — Create label (201)
GET    /governance-labels                                       — List labels (filter: project_id, category, is_active)
PUT    /governance-labels/{label_id}                             — Update label
DELETE /governance-labels/{label_id}                             — Delete label (204)
POST   /governance-labels/assign                                — Assign label to item
DELETE /governance-labels/{item_type}/{item_id}/{label_id}       — Remove label from item
GET    /governance-labels/for-item/{item_type}/{item_id}         — List labels for an item

Wire into api/v1/router.py (NO additional prefix):
api_router.include_router(governance_labels.router, tags=["Governance - Labels"])
```

### Step 5: Run migration and verify
```
docker exec -it df-dasm-api alembic upgrade head
docker compose up -d --build api
sleep 10
curl -s http://localhost:8000/health
```

### Step 6: Clear
```
/clear
```

---

## SESSION 5: Aging & SLA Configuration
**Claude Code Skills You'll Learn:** Computed properties, date math, reporting queries

### Step 1: Create the SLA migration
```
Create migration: migrations/versions/20260209_0036_sla_configurations.py
Down revision: revision ID of _0035.

CREATE TABLE sla_configurations:
- id (UUID PK, gen_random_uuid)
- project_id (UUID, FK → projects.id CASCADE, NOT NULL, indexed)
- item_type (enum 'governanceitemtype': issue/decision/task) — NOT NULL
- name (String 200, NOT NULL) — e.g., "Critical Issues SLA"
- severity (String 50, nullable) — matches IssueSeverity/DecisionImpact values, null = any
- priority_min (Integer, nullable) — min priority (1), null = any
- priority_max (Integer, nullable) — max priority (5), null = any
- response_time_hours (Integer, NOT NULL) — hours to first response/assignment
- resolution_time_hours (Integer, NOT NULL) — hours to resolution/completion
- is_active (Boolean, default=True)
- created_by (String 100, NOT NULL)
- created_at, updated_at (DateTime, NOT NULL)
Unique constraint: (project_id, item_type, severity, priority_min, priority_max)
Indexes: (project_id, item_type, is_active)

CREATE TABLE governance_saved_filters:
- id (UUID PK, gen_random_uuid)
- project_id (UUID, FK → projects.id CASCADE, NOT NULL, indexed)
- user_id (String 100, NOT NULL) — who created the filter
- filter_name (String 200, NOT NULL)
- item_type (enum 'governanceitemtype', nullable) — null = applies to all types
- filter_config (JSONB, NOT NULL) — {status: [], severity: [], assigned_to: [], ...}
- is_default (Boolean, default=False) — user's default filter for this type
- created_at, updated_at (DateTime, NOT NULL)
Unique constraint: (project_id, user_id, filter_name)
Indexes: (project_id, user_id)

Show me before running.
```

### Step 2: Add models and schemas
```
Add to src/models/governance_models.py:
- SLAConfiguration model
- GovernanceSavedFilter model

Add to schemas/governance_schemas.py:
- SLAConfigCreate: project_id, item_type, name, severity(opt), priority_min(opt), priority_max(opt), response_time_hours, resolution_time_hours
- SLAConfigUpdate: name(opt), severity(opt), priority_min(opt), priority_max(opt), response_time_hours(opt), resolution_time_hours(opt), is_active(opt)
- SLAConfigResponse: all fields + id, created_by, created_at, updated_at
- AgingItem: item_type, item_id, item_number, title, status, severity_or_priority, created_at, due_date(opt), age_hours(float), sla_response_hours(opt), sla_resolution_hours(opt), response_breached(bool), resolution_breached(bool), assigned_to(opt)
- AgingReport: items(list[AgingItem]), total_items, breached_count, at_risk_count(within 80% of SLA), healthy_count, by_type(dict), by_severity(dict)
- SavedFilterCreate: project_id, filter_name, item_type(opt), filter_config(dict), is_default(bool=False)
- SavedFilterResponse: id, project_id, user_id, filter_name, item_type, filter_config, is_default, created_at
```

### Step 3: Create SLA service
```
Create services/sla_service.py:

class SLAService:
  __init__(self, db: Session)

Methods:
- create_config(project_id, item_type, name, response_time_hours, resolution_time_hours, created_by, **kwargs) → SLAConfiguration
- update_config(config_id, **kwargs) → SLAConfiguration
- delete_config(config_id) → void
- list_configs(project_id, item_type, is_active) → list

- get_aging_report(project_id, item_type=None, severity=None, assigned_to=None) → AgingReport
  Logic:
  1. Query all open issues + pending decisions + active tasks for the project
  2. For each item, calculate age_hours = (now - created_at).total_seconds() / 3600
  3. Find matching SLA config (by item_type, severity/priority)
  4. Determine if response_breached (age > response_time_hours and not assigned)
  5. Determine if resolution_breached (age > resolution_time_hours and not resolved/done)
  6. Categorize: breached, at_risk (age > 80% of SLA), healthy
  7. Return AgingReport with breakdowns

- get_sla_breaches(project_id) → list[AgingItem] (only breached items)

- check_item_sla(item_type, item_id) → SLA status for a single item
```

> **What you're learning:** The aging report queries across three tables
> (issues, decisions, tasks) and applies SLA rules to each. The 80% threshold
> for "at risk" is a common SLA pattern that gives teams warning before breach.

### Step 4: Create SLA and saved filter endpoints
```
Create api/v1/endpoints/sla_configs.py:

router = APIRouter(prefix="/sla-configs", tags=["Governance - SLA"])

POST   /sla-configs                      — Create SLA config (201)
GET    /sla-configs                      — List configs (filter: project_id, item_type)
PUT    /sla-configs/{config_id}          — Update config
DELETE /sla-configs/{config_id}          — Delete config (204)
GET    /sla-configs/aging-report         — Get aging report (query: project_id, item_type, severity, assigned_to)
GET    /sla-configs/breaches             — Get SLA breaches (query: project_id)

Create api/v1/endpoints/governance_filters.py:

router = APIRouter(prefix="/governance-filters", tags=["Governance - Saved Filters"])

POST   /governance-filters               — Create saved filter (201)
GET    /governance-filters               — List filters (query: project_id, user_id, item_type)
PUT    /governance-filters/{filter_id}   — Update filter
DELETE /governance-filters/{filter_id}   — Delete filter (204)

Wire both into api/v1/router.py (NO additional prefix).
```

### Step 5: Run migration and verify
```
docker exec -it df-dasm-api alembic upgrade head
docker compose up -d --build api
sleep 10
curl -s http://localhost:8000/health
```

### Step 6: Clear
```
/clear
```

---

## SESSION 6: Frontend — 4-Tab Governance Tracker
**Claude Code Skills You'll Learn:** Large-scale frontend refactoring, component extraction, TypeScript enums

### Step 1: Update governance types
```
Read frontend/src/lib/governance-types.ts.

Add these new types (append to existing file):

Enums:
- TaskStatus: 'todo' | 'in_progress' | 'on_hold' | 'blocked' | 'in_review' | 'done' | 'cancelled'
- TaskType: 'data_mapping' | 'data_validation' | 'data_cleansing' | 'configuration' | 'testing' | 'documentation' | 'review' | 'approval' | 'deployment' | 'other'
- GovernanceItemType: 'issue' | 'decision' | 'task'
- LinkType: 'related' | 'blocks' | 'caused_by' | 'implements' | 'derived_from' | 'duplicate' | 'transferred'
- DependencyType: 'finish_to_start' | 'start_to_start' | 'finish_to_finish'
- LabelCategory: 'priority' | 'status' | 'area' | 'workflow' | 'custom'

Display configs:
- TASK_STATUS_CONFIG (like ISSUE_STATUS_CONFIG): todo→slate, in_progress→cyan, on_hold→amber, blocked→red, in_review→purple, done→emerald, cancelled→slate
- TASK_TYPE_CONFIG (like ISSUE_TYPE_CONFIG with icons)

Interfaces (follow existing pattern — all fields as typed):
- TaskCreate, TaskUpdate, TaskResponse, TaskListResponse, TaskStatistics
- TaskDependencyCreate, TaskDependencyResponse
- TaskListParams (like IssueListParams)
- LabelCreate, LabelUpdate, LabelResponse
- ItemLabelAssign
- LinkCreate, LinkResponse, TransferRequest, TransferResponse
- SLAConfigCreate, SLAConfigResponse
- AgingItem, AgingReport
- SavedFilterCreate, SavedFilterResponse

Show me the additions before applying.
```

### Step 2: Update governance API layer
```
Read frontend/src/lib/governance-api.ts.

Add to the same file:

tasksApi object (20 methods, same pattern as issuesApi):
- create, list, get, getByNumber, update, delete
- changeStatus, assign, updateCompletion
- addDependency, listDependencies, removeDependency
- addComment, listComments, updateComment, deleteComment
- listHistory
- bulkStatus, bulkAssign
- statistics

labelsApi object (7 methods):
- create, list, update, delete
- assign (POST /governance-labels/assign)
- remove (DELETE /governance-labels/{type}/{id}/{labelId})
- listForItem (GET /governance-labels/for-item/{type}/{id})

linksApi object (5 methods):
- create, listForItem, delete, transfer, listTransfers

slaApi object (6 methods):
- createConfig, listConfigs, updateConfig, deleteConfig
- agingReport, breaches

filtersApi object (4 methods):
- create, list, update, delete

All using the existing request() helper and qs() builder.
Path prefix for tasks: /api/v1/tasks/tasks (double prefix).
Path prefix for labels: /api/v1/governance-labels (single prefix).
Path prefix for links: /api/v1/governance-links (single prefix).
```

### Step 3: Add React Query hooks
```
Read frontend/src/hooks/useGovernance.ts.

Add to the same file:

Query key factories:
- govKeys.tasks.all, .list(params), .detail(id), .byNumber(num), .comments(id), .history(id), .dependencies(id), .stats(params)
- govKeys.labels.all, .list(params), .forItem(type, id)
- govKeys.links.forItem(type, id)
- govKeys.sla.configs(projectId), .aging(params), .breaches(projectId)
- govKeys.filters.list(params)

Query hooks:
- useTasks(params), useTask(id), useTaskByNumber(num), useTaskStatistics(params)
- useTaskComments(taskId), useTaskHistory(taskId), useTaskDependencies(taskId)
- useLabels(params), useLabelsForItem(type, id)
- useLinksForItem(type, id)
- useSLAConfigs(projectId), useAgingReport(params), useSLABreaches(projectId)
- useSavedFilters(params)

Mutation hooks:
- useCreateTask, useUpdateTask, useDeleteTask
- useChangeTaskStatus, useAssignTask, useUpdateTaskCompletion
- useAddTaskDependency, useRemoveTaskDependency
- useAddTaskComment, useUpdateTaskComment, useDeleteTaskComment
- useBulkTaskStatus, useBulkTaskAssign
- useCreateLabel, useUpdateLabel, useDeleteLabel
- useAssignLabel, useRemoveLabel
- useCreateLink, useDeleteLink, useTransferItem
- useCreateSLAConfig, useUpdateSLAConfig, useDeleteSLAConfig
- useCreateSavedFilter, useUpdateSavedFilter, useDeleteSavedFilter

Follow exact invalidation patterns from existing hooks.
Show me before applying.
```

> **What you're learning:** React Query's invalidation pattern is critical. When a
> mutation succeeds, you must invalidate the right query keys so the UI refreshes.
> Follow the existing patterns: invalidate `.all` for list queries, plus `.detail(id)`
> for the specific item.

### Step 4: Refactor GovernancePage to 4 tabs
```
Read frontend/src/pages/GovernancePage.tsx (the full file).

Refactor to support 4 tabs: Dashboard, Issues, Decisions, Tasks.

Key changes:
1. Add activeTab state: 'dashboard' | 'issues' | 'decisions' | 'tasks'
2. Dashboard tab shows combined stats + aging summary (we'll build this in SESSION 7)
   For now, render a placeholder: "Dashboard coming soon"
3. Issues tab — keep existing issues UI as-is
4. Decisions tab — keep existing decisions UI as-is
5. Tasks tab — new UI following issues pattern:
   - Filter bar: search, status(TaskStatus), type(TaskType), priority(1-5), assigned_to
   - Task list with selection checkboxes
   - TaskRow component (like IssueRow): task_number, title, status badge, priority,
     type badge, assigned_to, due_date, completion % bar, sub-task count, comment count
   - TaskDetailPanel (like IssueDetailPanel): header with title + status selector,
     description, sub-tabs (Comments, History, Dependencies, Details)
   - CreateTaskDialog (like CreateIssueDialog): title, description, type, priority,
     assigned_to, due_date, estimated_hours
   - Bulk actions: status update, assign

Add project_id selector to the page header (fixing the hardcoded '' issue).
Use a project dropdown that sets a shared projectId state, passed to all API calls.

This is a large change. Show me the component structure and key state changes
before applying. Then apply section by section.
```

### Step 5: Verify TypeScript compilation
```
Run TypeScript check:
cd frontend && npx tsc -b

Fix any errors. Common issues:
- Unused imports from refactoring (noUnusedLocals in tsc -b mode)
- Missing type exports
- Null checks on optional fields
```

> **What you're learning:** Docker uses `tsc -b` which is stricter than `tsc --noEmit`.
> It enforces `noUnusedLocals`, so any import you add but don't use will fail the build.
> Always run `tsc -b` after large refactors.

### Step 6: Clear
```
/clear
```

---

## SESSION 7: Dashboard & Stakeholder Views
**Claude Code Skills You'll Learn:** Aggregation endpoints, chart data preparation, role-based views

### Step 1: Create the dashboard service
```
Create services/governance_dashboard_service.py:

class GovernanceDashboardService:
  __init__(self, db: Session)

Methods:
- get_combined_statistics(project_id, wave_id=None, days=30) → dict
  Combines:
  - IssueService.get_issue_statistics()
  - DecisionService.get_decision_statistics()
  - TaskService.get_task_statistics()
  Returns: { issues: IssueStatistics, decisions: DecisionStatistics, tasks: TaskStatistics,
             combined: { total_items, open_items, overdue_items, resolution_rate } }

- get_aging_summary(project_id) → dict
  Calls SLAService.get_aging_report() and returns:
  - Total open items by type
  - Breached count by type
  - At-risk count by type
  - Aging buckets: 0-24h, 1-3d, 3-7d, 7-14d, 14d+

- get_assignee_workload(project_id) → list[dict]
  Groups all open items by assigned_to:
  - For each assignee: { name, issue_count, decision_count, task_count,
    overdue_count, total_estimated_hours, total_actual_hours }

- unified_search(project_id, query, item_types=None, skip=0, limit=20) → dict
  Search across issues, decisions, and tasks by title/number/description.
  Returns: { items: [{ item_type, item_id, item_number, title, status, ... }], total }
```

### Step 2: Create dashboard API endpoints
```
Create api/v1/endpoints/governance_dashboard.py:

router = APIRouter(prefix="/governance-dashboard", tags=["Governance - Dashboard"])

GET /governance-dashboard/statistics     — Combined statistics (query: project_id, wave_id, days)
GET /governance-dashboard/aging-summary  — Aging summary (query: project_id)
GET /governance-dashboard/workload       — Assignee workload (query: project_id)
GET /governance-dashboard/search         — Unified search (query: project_id, q, item_types, skip, limit)

Wire into api/v1/router.py (NO additional prefix).
```

### Step 3: Build the Dashboard tab
```
Read frontend/src/pages/GovernancePage.tsx.

Replace the "Dashboard coming soon" placeholder with:

1. KPI Cards row (4 cards):
   - Total Open Items (issues + decisions + tasks count)
   - SLA Breaches (count of breached items, red if > 0)
   - Resolution Rate (resolved / total * 100, as percentage)
   - Overdue Items (items past due_date, amber/red based on count)

2. Aging Summary section:
   - Horizontal bar chart (simple div-based, no chart library needed)
   - Buckets: 0-24h, 1-3d, 3-7d, 7-14d, 14d+
   - Color: green → amber → red as age increases
   - Each bar shows count of items

3. By-Status breakdown:
   - Three columns side by side: Issues, Decisions, Tasks
   - Each shows a mini status distribution (status → count)
   - Use the status color configs from governance-types.ts

4. Assignee Workload table:
   - Columns: Assignee, Issues, Decisions, Tasks, Overdue, Est. Hours
   - Sorted by total item count descending

5. Unified search bar at the top:
   - Search input that queries /governance-dashboard/search
   - Results dropdown showing item_type icon, number, title, status badge
   - Click navigates to the relevant tab and selects the item

Use React Query hooks: useDashboardStatistics, useAgingReport, useAssigneeWorkload.
Style with existing Tailwind classes matching the current GovernancePage design.
```

> **What you're learning:** Building dashboards from existing service data requires
> no new tables — just aggregation queries. The bar chart uses plain divs with
> width percentages, avoiding heavy chart library dependencies.

### Step 4: Add dashboard API and hooks
```
Add to frontend/src/lib/governance-api.ts:

dashboardApi object:
- statistics(params: { project_id: string; wave_id?: string; days?: number }) → combined stats
- agingSummary(params: { project_id: string }) → aging data
- workload(params: { project_id: string }) → assignee workload list
- search(params: { project_id: string; q: string; item_types?: string; skip?: number; limit?: number }) → search results

Add to frontend/src/hooks/useGovernance.ts:
- useDashboardStatistics(projectId, waveId, days)
- useAgingSummary(projectId)
- useAssigneeWorkload(projectId)
- useDashboardSearch(projectId, query) — with debounce via enabled flag
```

### Step 5: Verify
```
cd frontend && npx tsc -b
docker compose up -d --build api
sleep 10
curl -s http://localhost:8000/health
```

### Step 6: Clear
```
/clear
```

---

## SESSION 8: Auto-Generation Engine
**Claude Code Skills You'll Learn:** Event-driven patterns, Celery tasks, service integration

### Step 1: Research existing trigger points
```
Use a subagent to investigate these files and identify exact function names
and line numbers where auto-generation triggers should fire:

1. services/decision_service.py — the implement_decision method
   → Should auto-create a Task when a decision is marked implemented

2. services/issue_service.py — the create_issue method
   → When is_auto_generated=True and severity=critical, auto-create a Task

3. The file upload completion handler (find it)
   → Auto-create an Issue if file processing detects data quality problems

4. The wave entity assignment service (find it)
   → Auto-create Tasks for each entity assigned to a wave

5. services/notification_helpers.py (if exists)
   → Integration point for notification triggers

For each, identify the exact function, line number, and what should be triggered.
Do NOT modify any files yet.
```

> **What you're learning:** Subagents investigate without filling your context window.
> The subagent reads all those files, finds the right injection points, and reports
> back a concise summary. You then use that summary to make surgical changes.

### Step 2: Create the auto-generation service
```
Create services/governance_auto_generation.py:

class GovernanceAutoGenerator:
  __init__(self, db: Session)

Methods:
- auto_task_from_decision(decision_id, created_by) → Task
  When a decision is implemented:
  - Create a Task with title: "Implement: {decision.title}"
  - Copy: project_id, wave_id, metadata dimensions, tags
  - Set task_type based on decision_type mapping:
    data_mapping → data_mapping, validation_rule → data_validation, etc.
  - Set source_type='decision', source_id=decision.id
  - Create a 'derived_from' link between decision and task
  - Return the created task

- auto_task_from_critical_issue(issue_id, created_by) → Task
  When a critical issue is created:
  - Create a Task with title: "Resolve: {issue.title}"
  - Copy: project_id, wave_id, metadata dimensions
  - Set priority=1 (highest), task_type based on issue_type
  - Create an 'implements' link
  - Return the task

- auto_tasks_from_wave_assignment(wave_id, entity_type_id, created_by) → list[Task]
  When an entity is assigned to a wave:
  - Create Tasks: "Data Mapping: {entity.name}", "Data Validation: {entity.name}",
    "Testing: {entity.name}"
  - Set project_id from wave, entity_type_id, wave_id
  - Return list of created tasks

- auto_issue_from_file_quality(file_id, quality_results, created_by) → Issue
  When file processing detects quality problems:
  - Create Issue with severity based on error count
  - Set source=auto_profiling, is_auto_generated=True
  - Include affected_data from quality_results
  - Return the issue

All methods wrap operations in try/except — auto-generation failures must never
break the primary operation. Log errors but don't raise.
```

### Step 3: Add triggers to existing services
```
Now add the auto-generation triggers. For each change, show me the diff before applying.

1. services/decision_service.py — in implement_decision(), after the implementation
   is committed successfully, call:
   GovernanceAutoGenerator(db).auto_task_from_decision(decision.id, implemented_by)
   Wrap in try/except with logging.

2. services/issue_service.py — in create_issue(), if severity == 'critical' and
   source in ('auto_validation', 'auto_rule'), call:
   GovernanceAutoGenerator(db).auto_task_from_critical_issue(issue.id, raised_by)
   Wrap in try/except.

Show me each diff separately so I can review.
```

> **What you're learning:** The try/except wrapper is critical — notification and
> auto-generation are secondary effects. If they fail, the primary operation
> (implementing a decision, creating an issue) must still succeed. Always log
> the error for debugging.

### Step 4: Verify
```
docker compose up -d --build api
sleep 10
docker compose logs --tail=50 api
```

### Step 5: Clear
```
/clear
```

---

## SESSION 9: Advanced Filters & Export
**Claude Code Skills You'll Learn:** Complex query building, CSV generation, saved filter patterns

### Step 1: Add saved filter service
```
Create services/governance_filter_service.py:

class GovernanceFilterService:
  __init__(self, db: Session)

Methods:
- create_filter(project_id, user_id, filter_name, filter_config, item_type, is_default) → SavedFilter
  - If is_default=True, unset other defaults for same user+type
- update_filter(filter_id, **kwargs) → SavedFilter
- delete_filter(filter_id) → void
- list_filters(project_id, user_id, item_type) → list
- get_default_filter(project_id, user_id, item_type) → SavedFilter or None

filter_config structure:
{
  "status": ["open", "in_progress"],
  "severity": ["critical", "high"],
  "assigned_to": ["user@example.com"],
  "operating_company_id": "uuid...",
  "erp_system_id": "uuid...",
  "entity_type_id": "uuid...",
  "label_ids": ["uuid...", "uuid..."],
  "overdue": true,
  "date_range": { "from": "2026-01-01", "to": "2026-12-31" }
}
```

### Step 2: Add CSV export endpoints
```
Add export endpoints to each governance endpoint file:

In api/v1/endpoints/issues.py, add:
GET /issues/export/csv — Export issues as CSV
  Query params: same as list_issues + all metadata dimension filters
  Returns: StreamingResponse with Content-Disposition header
  Uses csv.writer to stream rows

In api/v1/endpoints/decisions.py, add:
GET /decisions/export/csv — Same pattern

In api/v1/endpoints/tasks.py, add:
GET /tasks/export/csv — Same pattern

Each export:
1. Queries items with all filters applied (no pagination — get all)
2. Writes CSV header row with column names
3. Streams rows using StreamingResponse for memory efficiency
4. Filename: {type}_export_{date}.csv
```

> **What you're learning:** StreamingResponse is critical for CSV exports — it avoids
> loading all data into memory. The generator yields rows one at a time while the
> HTTP response streams to the client.

### Step 3: Build the frontend filter bar
```
Read frontend/src/pages/GovernancePage.tsx.

Add a shared filter bar component that appears on Issues, Decisions, and Tasks tabs:

FilterBar component props:
- projectId: string
- filters: Record<string, any>
- onFilterChange: (key, value) => void
- onClearFilters: () => void
- onExportCSV: () => void
- itemType: 'issue' | 'decision' | 'task'

Renders:
1. Row of filter dropdowns:
   - Status (enum values for the item type)
   - Severity/Impact/Priority (depends on item type)
   - Type (issue type / decision type / task type)
   - Assigned To (text input)
   - Operating Company (dropdown, fetched from API)
   - Entity Type (dropdown, fetched from API)
   - Labels (multi-select, fetched from labels API)
   - Overdue only (checkbox)
2. "Clear Filters" button
3. "Export CSV" button
4. "Save Filter" button (opens dialog to name and save current filter config)
5. Saved filter dropdown (loads saved filters for current user + type)

Wire the filter values to the list API params so filtering is live.
```

### Step 4: Verify
```
cd frontend && npx tsc -b
docker compose up -d --build api
sleep 10
curl -s http://localhost:8000/health
```

### Step 5: Clear
```
/clear
```

---

## SESSION 10: Testing & Verification
**Claude Code Skills You'll Learn:** Comprehensive test generation, E2E testing, full-stack verification

### Step 1: Generate unit tests for new services
```
Create comprehensive tests:

1. tests/unit/test_task_service.py
   - test_create_task (verify task_number generation, defaults)
   - test_list_tasks_with_filters (project_id, status, type, priority)
   - test_update_task_tracks_history
   - test_change_status_creates_comment
   - test_assign_task
   - test_update_completion_auto_done (100% → status=done)
   - test_add_dependency
   - test_remove_dependency
   - test_delete_task_soft_delete
   - test_get_task_statistics

2. tests/unit/test_governance_link_service.py
   - test_create_link
   - test_prevent_self_link
   - test_list_links_bidirectional
   - test_transfer_issue_to_task
   - test_transfer_decision_to_task
   - test_delete_link

3. tests/unit/test_governance_label_service.py
   - test_create_label
   - test_assign_label_to_issue
   - test_assign_label_to_task
   - test_prevent_duplicate_label_assignment
   - test_remove_label
   - test_list_labels_for_item

4. tests/unit/test_sla_service.py
   - test_create_sla_config
   - test_aging_report_healthy
   - test_aging_report_breached
   - test_aging_report_at_risk

5. tests/unit/test_auto_generation.py
   - test_auto_task_from_implemented_decision
   - test_auto_task_from_critical_issue
   - test_auto_generation_failure_doesnt_break_parent

Follow existing test patterns from tests/unit/.
```

### Step 2: Run unit tests
```
docker exec -it df-dasm-api python -m pytest tests/unit/test_task_service.py -v
docker exec -it df-dasm-api python -m pytest tests/unit/test_governance_link_service.py -v
docker exec -it df-dasm-api python -m pytest tests/unit/test_governance_label_service.py -v
docker exec -it df-dasm-api python -m pytest tests/unit/test_sla_service.py -v
docker exec -it df-dasm-api python -m pytest tests/unit/test_auto_generation.py -v
```

> **What you're learning:** When tests fail, Claude sees the traceback immediately.
> The tight feedback loop — run tests, see error, fix, re-run — is Claude Code's
> superpower. No copy-pasting error messages.

### Step 3: Create E2E test script
```
Create tests/e2e/test-governance-tracker-e2e.ps1

Follow the pattern from existing E2E test scripts.

Test flow:
1. Login as Admin
2. Create a project with ERP system assignment
3. Create an SLA configuration for the project
4. Create a label for the project
5. Create an Issue with metadata dimensions (entity_type_id, operating_company_id)
6. Create a Decision linked to the issue
7. Create a Task
8. Assign the label to all three items
9. Create links: issue ↔ decision (related), decision → task (implements)
10. Transfer the issue to a new task
11. Change task status to done
12. Get aging report — verify items appear correctly
13. Get dashboard statistics — verify combined counts
14. Export issues as CSV — verify response
15. Unified search — search by title, verify results from all types
16. Cleanup: verify soft deletes work

Each step should verify the HTTP status code and key response fields.
```

### Step 4: Run E2E tests
```
powershell -File tests/e2e/test-governance-tracker-e2e.ps1
```

### Step 5: Frontend TypeScript verification
```
cd frontend && npx tsc -b
```

### Step 6: Full stack health check
```
Do a complete verification:
1. Check all new files exist (models, schemas, services, endpoints, migration)
2. Verify all migrations applied: docker exec -it df-dasm-api alembic current
3. Verify all new tables exist in DB
4. Verify API endpoints registered: curl http://localhost:8000/openapi.json and search for task/label/link/sla/dashboard
5. Run all unit tests
6. Check for any TODO or placeholder code
7. Check for unused imports (tsc -b)

Give me a final status report.
```

---

## CLAUDE CODE CHEAT SHEET

### Essential Commands
| Command | When to Use |
|---------|------------|
| `/clear` | Between sessions to free context |
| `/context` | Check context window usage |
| `/compact` | Manually compress (keeps working, less detail) |
| `Esc` | STOP Claude immediately if it's going wrong |
| `claude --resume` | Resume a previous session |
| `claude --continue` | Continue the last session |

### Migration Chain After All Sessions
```
_0031 (latest today)
  → _0032_governance_tracker_v2 (tasks, task_comments, task_history, task_dependencies + enums)
  → _0033_add_governance_metadata_dimensions (5 FK cols on issues, decisions, tasks + due_date on decisions)
  → _0034_governance_cross_linking (governance_item_links + linktype enum)
  → _0035_governance_labels (governance_labels, governance_item_labels + labelcategory enum)
  → _0036_sla_configurations (sla_configurations, governance_saved_filters)
```

### New API Endpoint Summary

| Group | Count | Path Pattern | Prefix in router.py |
|-------|-------|-------------|-------------------|
| Tasks | 20 | `/api/v1/tasks/tasks/*` | `prefix="/tasks"` (double prefix) |
| Labels | 7 | `/api/v1/governance-labels/*` | None (single prefix) |
| Links | 5 | `/api/v1/governance-links/*` | None (single prefix) |
| SLA | 6 | `/api/v1/sla-configs/*` | None (single prefix) |
| Dashboard | 4 | `/api/v1/governance-dashboard/*` | None (single prefix) |
| Filters | 4 | `/api/v1/governance-filters/*` | None (single prefix) |

### New Database Tables

| Table | Purpose | Key Features |
|-------|---------|-------------|
| `tasks` | Task tracking | TSK-NNNN numbers, sub-tasks, completion %, soft-delete |
| `task_comments` | Task comments | Threaded, typed (comment/status_change/etc.) |
| `task_history` | Task audit trail | Field-level change tracking |
| `task_dependencies` | Task blocking | finish_to_start, start_to_start, finish_to_finish |
| `governance_labels` | Colored labels | Project-scoped, categorized, with sort order |
| `governance_item_labels` | Label assignments | Polymorphic junction (issue/decision/task) |
| `governance_item_links` | Cross-links | Polymorphic, typed (related/blocks/caused_by/etc.) |
| `sla_configurations` | SLA rules | Per-project, per-type, severity/priority matching |
| `governance_saved_filters` | Saved filter presets | Per-user, per-type, JSONB config |

### New Enums

| Enum | Values | Used By |
|------|--------|---------|
| `taskstatus` | todo, in_progress, on_hold, blocked, in_review, done, cancelled | tasks.status |
| `tasktype` | data_mapping, data_validation, data_cleansing, configuration, testing, documentation, review, approval, deployment, other | tasks.task_type |
| `governanceitemtype` | issue, decision, task | links, labels, SLA, tasks.source_type |
| `linktype` | related, blocks, caused_by, implements, derived_from, duplicate, transferred | governance_item_links.link_type |
| `dependencytype` | finish_to_start, start_to_start, finish_to_finish | task_dependencies.dependency_type |
| `labelcategory` | priority, status, area, workflow, custom | governance_labels.category |

### Files Created/Modified

**New Backend Files:**
```
services/task_service.py
services/governance_label_service.py
services/governance_link_service.py
services/sla_service.py
services/governance_dashboard_service.py
services/governance_auto_generation.py
services/governance_filter_service.py
api/v1/endpoints/tasks.py
api/v1/endpoints/governance_labels.py
api/v1/endpoints/governance_links.py
api/v1/endpoints/sla_configs.py
api/v1/endpoints/governance_dashboard.py
api/v1/endpoints/governance_filters.py
migrations/versions/20260209_0032_governance_tracker_v2.py
migrations/versions/20260209_0033_add_governance_metadata_dimensions.py
migrations/versions/20260209_0034_governance_cross_linking.py
migrations/versions/20260209_0035_governance_labels.py
migrations/versions/20260209_0036_sla_configurations.py
tests/unit/test_task_service.py
tests/unit/test_governance_link_service.py
tests/unit/test_governance_label_service.py
tests/unit/test_sla_service.py
tests/unit/test_auto_generation.py
tests/e2e/test-governance-tracker-e2e.ps1
```

**Modified Backend Files:**
```
src/models/governance_models.py (add Task, TaskComment, TaskHistory, TaskDependency, GovernanceItemLink, GovernanceLabel, GovernanceItemLabel, SLAConfiguration, GovernanceSavedFilter models + enums)
src/models/__init__.py (add new model imports)
schemas/governance_schemas.py (add all new schemas + enums)
services/issue_service.py (add metadata dimension filters, auto-generation trigger)
services/decision_service.py (add metadata dimension filters, due_date, auto-generation trigger)
api/v1/endpoints/issues.py (add metadata filter params, CSV export)
api/v1/endpoints/decisions.py (add metadata filter params, CSV export)
api/v1/router.py (register 6 new routers)
```

**Modified/New Frontend Files:**
```
frontend/src/lib/governance-types.ts (add Task/Label/Link/SLA types + display configs)
frontend/src/lib/governance-api.ts (add tasksApi, labelsApi, linksApi, slaApi, dashboardApi, filtersApi)
frontend/src/hooks/useGovernance.ts (add 30+ new hooks)
frontend/src/pages/GovernancePage.tsx (refactor to 4 tabs: Dashboard/Issues/Decisions/Tasks)
```

### Prompting Patterns That Work Well

**"Show me before applying"**
```
Show me the diff before making changes to governance_models.py
```
→ Gives you review control

**"Use a subagent to investigate"**
```
Use a subagent to investigate how the existing IssueService handles history tracking
```
→ Researches without filling your context

**"Follow patterns from [existing file]"**
```
Create TaskService following patterns from services/issue_service.py
```
→ Ensures consistency with your codebase

**"One migration at a time"**
```
Just create the tasks table migration. We'll do labels in the next session.
```
→ Keeps migrations reviewable and reversible

### Anti-Patterns to Avoid
| Don't | Do Instead |
|-------|-----------|
| "Build all 9 new tables in one migration" | One migration per feature group (tasks, links, labels, SLA) |
| Create FKs on polymorphic item_id columns | Use item_type + item_id without FK (validate in service layer) |
| Forget `values_callable` on new enums | Always use `values_callable=lambda x: [e.value for e in x]` |
| Add `Co-Authored-By` to commits | This project doesn't use co-author attribution |
| Skip `tsc -b` after frontend changes | Docker build uses `tsc -b` which is stricter than `tsc --noEmit` |
| Let context fill up past 70% | `/clear` between sessions |
| Modify 10 files at once | One service/endpoint at a time for important changes |
