# DataForge AI - API Documentation

**Generated:** 2026-01-13 14:05:19

**Total Endpoints:** 298

**Base URL:** `http://localhost:8000`

---

## Table of Contents

1. [API](#api) (2 endpoints)
2. [Batches](#batches) (7 endpoints)
3. [Data Cleaning](#data-cleaning) (5 endpoints)
4. [Database](#database) (2 endpoints)
5. [Dataset Versions](#dataset-versions) (10 endpoints)
6. [Datasets](#datasets) (9 endpoints)
7. [Decisions](#decisions) (9 endpoints)
8. [Entity Types](#entity-types) (9 endpoints)
9. [Erp Modules](#erp-modules) (8 endpoints)
10. [Erp Systems](#erp-systems) (7 endpoints)
11. [File Management](#file-management) (7 endpoints)
12. [Issues - Enhanced](#issues---enhanced) (18 endpoints)
13. [Load Methods](#load-methods) (6 endpoints)
14. [Operating Companies](#operating-companies) (9 endpoints)
15. [Oracle Configs](#oracle-configs) (10 endpoints)
16. [Oracle Fusion Loader](#oracle-fusion-loader) (19 endpoints)
17. [Oracle Loads](#oracle-loads) (13 endpoints)
18. [Oracle Payloads](#oracle-payloads) (6 endpoints)
19. [Oracle Templates](#oracle-templates) (8 endpoints)
20. [Project Rules](#project-rules) (8 endpoints)
21. [Projects](#projects) (7 endpoints)
22. [Reconciliation](#reconciliation) (11 endpoints)
23. [Reports & Analytics](#reports-and-analytics) (11 endpoints)
24. [Roles](#roles) (17 endpoints)
25. [Rule Categories](#rule-categories) (9 endpoints)
26. [Rule Executions](#rule-executions) (9 endpoints)
27. [Rule Scopes](#rule-scopes) (10 endpoints)
28. [Rule Simulator](#rule-simulator) (6 endpoints)
29. [Rules](#rules) (14 endpoints)
30. [Sign-offs & Approvals](#sign-offs-and-approvals) (9 endpoints)
31. [Users](#users) (16 endpoints)
32. [Waves](#waves) (7 endpoints)

---


## API


### GET /

**Function:** `root`

**Summary:** """Root endpoint with API information."""


**Description:**

```
"""Root endpoint with API information."""
return {
"service": "DataForge AI - DASM API",
"version": "1.0.0",
"docs": "/docs",
"health": "/health"
}
# Include API router
app.include_router(api_router, prefix="/api/v1")
if __name__ == "__main__":
import uvicorn
uvicorn.run(
"main:app",
host="0.0.0.0",
port=8000,
reload=True,
log_level="info"
)
```

**Source:** `main.py:199`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /health

**Function:** `health_check`

**Summary:** """


**Description:**

```
"""
Health check endpoint.
Returns the status of the API and database connections.
```

**Source:** `main.py:161`


**Request Example:**

```bash
curl "http://localhost:8000/health"
```

**Response:**

```json
{
  "status": "success"
}
```

---


## Batches


### DELETE /

**Summary:** """


**Description:**

```
"""
Delete a batch.
⚠️ **Restrictions**:
- Cannot delete if batch has associated datasets
- Associated files will be cascade deleted
Delete or reassign datasets first before deleting the batch.
```

**Source:** `api\v1\endpoints\batches.py:190`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
List all batches with pagination and optional filtering.
- **skip**: Number of records to skip (default: 0)
- **limit**: Maximum number of records to return (default: 100, max: 1000)
- **project_id**: Filter by project ID
- **wave_id**: Filter by wave ID (use 'null' for batches not assigned to a wave)
- **operating_company_id**: Filter by operating company ID (use 'null' for batches without OpCo)
- **status**: Filter by batch status (RECEIVED, PROCESSING, COMPLETED, FAILED)
```

**Source:** `api\v1\endpoints\batches.py:63`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get a batch by ID.
Returns detailed batch information including statistics and related entity names.
```

**Source:** `api\v1\endpoints\batches.py:120`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get batch statistics including:
- File count and total record count
- File counts by status (INGESTED, PROCESSING, COMPLETED, FAILED)
- Dataset count (datasets created from this batch)
```

**Source:** `api\v1\endpoints\batches.py:214`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Create a new batch.
- **batch_name**: Batch name (required)
- **project_id**: Parent project ID (required)
- **received_date**: Date batch was received (required)
- **wave_id**: Wave ID (optional)
- **operating_company_id**: Operating company ID (optional)
- **source_system**: Source system name (optional)
- **extract_date**: Data extraction date (optional)
```

**Source:** `api\v1\endpoints\batches.py:24`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Recalculate and update batch statistics from actual files.
This endpoint:
- Counts all files in the batch
- Sums up total records across all files
- Updates the batch's file_count and total_record_count fields
Useful after files are added, removed, or updated.
```

**Source:** `api\v1\endpoints\batches.py:242`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### PUT /

**Summary:** """


**Description:**

```
"""
Update an existing batch.
Only provided fields will be updated. Omitted fields remain unchanged.
Common updates:
- Change batch status (RECEIVED → PROCESSING → COMPLETED/FAILED)
- Assign to a wave
- Assign to an operating company
- Update notes
```

**Source:** `api\v1\endpoints\batches.py:151`


**Request Example:**

```bash
curl -X PUT "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


## Data Cleaning


### POST /clean/{file_id}

**Function:** `clean_file`

**Summary:** """


**Description:**

```
"""
Start data cleaning for a file
Queues a Celery task to clean the data using Rules Engine.
Returns immediately with task ID for status checking.
**Process:**
1. Validates file exists
2. Queues Celery cleaning task
3. Returns task ID for progress tracking
**Parameters:**
- file_id: UUID of file in file_catalog
- entity_type: CUSTOMER, SUPPLIER, or EMPLOYEE
- project_id: Optional project ID for project-specific rules
- config: Optional configuration overrides
**Returns:**
- task_id: Celery task ID
- status: PENDING
**Handbook Rules Applied:**
- ADDR-G-xxx: Address normalization
- CUST-G-xxx/SUPP-G-xxx: Entity name cleaning
- CUST-COMM-xxx/SUPP-COMM-xxx: Contact information
```

**Source:** `api\v1\endpoints\data_cleaning.py:40`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/clean/{file_id}" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /download/{file_id}

**Function:** `download_cleaned_file`

**Summary:** """


**Description:**

```
"""
Download cleaned file
Returns a pre-signed URL to download the cleaned CSV from MinIO.
**Parameters:**
- file_id: UUID of file
**Returns:**
- Pre-signed MinIO URL (valid for 1 hour)
- Or direct file stream
```

**Source:** `api\v1\endpoints\data_cleaning.py:275`


**Request Example:**

```bash
curl "http://localhost:8000/download/{file_id}"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /execution-history/{file_id}

**Function:** `get_execution_history`

**Summary:** """


**Description:**

```
"""
Get detailed execution history for a file
Returns rule-by-rule execution details showing what changed.
**Parameters:**
- file_id: UUID of file
- limit: Number of sample changes per rule
**Returns:**
- List of rules executed
- Sample changes for each rule
- Before/after values
- Confidence scores
```

**Source:** `api\v1\endpoints\data_cleaning.py:351`


**Request Example:**

```bash
curl "http://localhost:8000/execution-history/{file_id}"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /results/{file_id}

**Function:** `get_cleaning_results`

**Summary:** """


**Description:**

```
"""
Get cleaning results for a file
Returns statistics and metadata about the cleaning operation.
**Parameters:**
- file_id: UUID of file
**Returns:**
- Execution statistics
- Quality score
- Transformation counts
- Download URL
```

**Source:** `api\v1\endpoints\data_cleaning.py:212`


**Request Example:**

```bash
curl "http://localhost:8000/results/{file_id}"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /status/{task_id}

**Function:** `get_cleaning_status`

**Summary:** """


**Description:**

```
"""
Get status of cleaning task
Check the progress of a running cleaning task.
**Parameters:**
- task_id: Celery task ID from /clean endpoint
**Returns:**
- Progress information with current record and percentage
**Status Values:**
- PENDING: Task queued but not started
- RUNNING: Task is processing records
- COMPLETED: Task finished successfully
- FAILED: Task encountered an error
```

**Source:** `api\v1\endpoints\data_cleaning.py:125`


**Request Example:**

```bash
curl "http://localhost:8000/status/{task_id}"
```

**Response:**

```json
{
  "status": "success"
}
```

---


## Database


### GET /items

**Function:** `get_items`

**Summary:** """


**Description:**

```
"""
yield from db_config.get_platform_session()
# ============================================================================
# ✅ ADDED: Default get_db function for backward compatibility
# ============================================================================
def get_db() -> Generator[Session, None, None]:
```

**Source:** `src\core\database.py:141`


**Request Example:**

```bash
curl "http://localhost:8000/items"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /items

**Function:** `get_items`

**Summary:** """


**Description:**

```
"""
yield from db_config.get_platform_session()
```

**Source:** `src\core\database.py:174`


**Request Example:**

```bash
curl "http://localhost:8000/items"
```

**Response:**

```json
{
  "status": "success"
}
```

---


## Dataset Versions


### DELETE /

**Summary:** """


**Description:**

```
"""
Delete a dataset version.
⚠️ **Restrictions**:
- Can only delete DRAFT or READY versions
- Cannot delete LOCKED or ARCHIVED versions
- Cannot delete if version has child versions
Delete child versions first before deleting the parent.
```

**Source:** `api\v1\endpoints\dataset_versions.py:235`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Source:** `api\v1\endpoints\dataset_versions.py:77`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get a dataset version by ID.
Returns detailed version information including:
- Version number and status
- Record and column counts
- Source information (batch, file, parent version)
- Lock information (if locked)
- Profiling summary
```

**Source:** `api\v1\endpoints\dataset_versions.py:144`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get dataset version statistics including:
- Version number and status
- Record and column counts
- Column schema count (number of column definitions)
- Parent version information
- Lock information
```

**Source:** `api\v1\endpoints\dataset_versions.py:406`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get all versions for a specific dataset.
Returns versions ordered by version number (newest first).
Useful for viewing version history and tracking changes over time.
```

**Source:** `api\v1\endpoints\dataset_versions.py:437`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Create a new dataset version.
Version numbers are auto-incremented per dataset.
- **dataset_id**: Parent dataset ID (required)
- **batch_id**: Source batch ID (optional)
- **file_id**: Source file ID (optional)
- **parent_version_id**: Parent version for transformations (optional)
- **transform_set_id**: Transform set applied (optional)
- **record_count**: Number of records (optional, default: 0)
- **column_count**: Number of columns (optional, default: 0)
- **status**: Version status (optional, default: DRAFT)
- **notes**: Version notes (optional)
- **profile_summary**: Profiling data (optional)
```

**Source:** `api\v1\endpoints\dataset_versions.py:26`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Update version status with automatic validation of state transitions.
**Valid transitions:**
- DRAFT → READY, ARCHIVED
- READY → LOCKED, DRAFT, ARCHIVED
- LOCKED → ARCHIVED
- ARCHIVED → (none, final state)
When transitioning to LOCKED:
- locked_at timestamp is set
- locked_by is set to current user
Notes are appended to version notes with timestamp.
```

**Source:** `api\v1\endpoints\dataset_versions.py:260`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Lock a dataset version (READY → LOCKED).
Only READY versions can be locked.
Locking a version:
- Changes status to LOCKED
- Sets locked_at timestamp
- Sets locked_by to current user
- Appends lock notes to version notes
- Prevents any further modifications
Use this when a version is finalized and should not be changed.
```

**Source:** `api\v1\endpoints\dataset_versions.py:310`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Archive a dataset version.
Can archive from any status (DRAFT, READY, or LOCKED).
Archiving a version:
- Changes status to ARCHIVED
- Appends archive notes
- Final state (cannot transition from ARCHIVED)
Use this for old versions that should be retained but not actively used.
```

**Source:** `api\v1\endpoints\dataset_versions.py:359`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### PUT /

**Summary:** """


**Description:**

```
"""
Update an existing dataset version.
Only DRAFT and READY versions can be updated.
LOCKED and ARCHIVED versions cannot be modified.
Only provided fields will be updated. Omitted fields remain unchanged.
Common updates:
- Update record/column counts after profiling
- Add/update profiling summary
- Add notes
```

**Source:** `api\v1\endpoints\dataset_versions.py:187`


**Request Example:**

```bash
curl -X PUT "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


## Datasets


### DELETE /

**Summary:** """


**Description:**

```
"""
Delete a dataset.
⚠️ **Restrictions**:
- Cannot delete if dataset has child datasets
- Cannot delete if dataset has versions
Delete or reassign children and delete versions first before deleting the dataset.
```

**Source:** `api\v1\endpoints\datasets.py:353`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Source:** `api\v1\endpoints\datasets.py:76`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get dataset hierarchy as a tree structure.
Returns root datasets with nested children showing parent-child relationships.
Useful for visualizing dataset organization and dependencies.
```

**Source:** `api\v1\endpoints\datasets.py:151`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get a dataset by its code within a specific project.
Dataset codes are unique per project, so both project_id and dataset_code are required.
```

**Source:** `api\v1\endpoints\datasets.py:170`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get a dataset by ID.
Returns detailed dataset information including all relationships and version tracking.
```

**Source:** `api\v1\endpoints\datasets.py:217`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get all direct children of a dataset.
Returns only immediate children, not grandchildren or deeper descendants.
Use the hierarchy endpoint for full tree structure.
```

**Source:** `api\v1\endpoints\datasets.py:257`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get dataset statistics including:
- Current version number
- Total version count
- Ready version number (if set)
- Child dataset count
- Total records across all versions
- Version counts by status (DRAFT, READY, LOCKED, ARCHIVED)
```

**Source:** `api\v1\endpoints\datasets.py:377`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Create a new dataset.
- **dataset_code**: Dataset code - unique per project (required)
- **dataset_name**: Dataset name (required)
- **project_id**: Parent project ID (required)
- **operating_company_id**: Operating company ID (optional)
- **erp_system_id**: ERP system ID (optional)
- **erp_module_id**: ERP module ID (optional)
- **entity_type_id**: Entity type ID (optional)
- **parent_dataset_id**: Parent dataset ID for hierarchical datasets (optional)
- **domain**: Domain (optional, deprecated)
- **entity_type**: Entity type string (optional, deprecated)
- **description**: Dataset description (optional)
```

**Source:** `api\v1\endpoints\datasets.py:24`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### PUT /

**Summary:** """


**Description:**

```
"""
Update an existing dataset.
Only provided fields will be updated. Omitted fields remain unchanged.
Common updates:
- Change dataset name or description
- Assign to operating company, ERP system/module, or entity type
- Update parent dataset
- Set ready version
```

**Source:** `api\v1\endpoints\datasets.py:305`


**Request Example:**

```bash
curl -X PUT "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


## Decisions


### DELETE /

**Summary:** """


**Description:**

```
"""
Delete a decision (soft delete).
**Important:**
- Soft delete preserves audit trail
- Decision remains in database but marked as deleted
- Can be restored if needed
- Maintains referential integrity
- Related implementations may be affected
**Use Cases:**
- Remove draft decisions
- Clean up duplicate entries
- Archive obsolete decisions
**Note:** Consider superseding rather than deleting for audit purposes.
```

**Source:** `api\v1\endpoints\decisions.py:358`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Source:** `api\v1\endpoints\decisions.py:119`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get detailed decision information.
**Returns:**
- Complete decision details
- Related entity information
- Approval history
- Implementation status
- Evidence and metadata
- Audit trail
**Use Cases:**
- Decision review
- Approval processing
- Implementation tracking
- Audit documentation
- Knowledge reference
```

**Source:** `api\v1\endpoints\decisions.py:219`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get decision statistics and metrics.
**Metrics:**
- Total decisions
- Distribution by status
- Distribution by type
- Distribution by impact
- Pending approvals count
- Approved decisions count
- Implemented decisions count
- Requiring client approval count
- Average approval time
**Filters:**
- By project
- By wave
- By time period
**Use Cases:**
- Dashboard displays
- Governance metrics
- Project velocity monitoring
- Approval workflow analysis
- Decision-making trends
```

**Source:** `api\v1\endpoints\decisions.py:425`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Create a new decision.
**Decision Lifecycle:**
1. Proposed (draft)
2. Review (pending_approval)
3. Approval (approved/rejected)
4. Implementation (implemented)
5. Archive (superseded)
**Required Information:**
- Project association
- Title and description
- Decision type and impact
- User who proposed the decision
- Rationale
**Optional Context:**
- Wave or dataset association
- Related issue
- Alternative options considered
- Client approval requirement
- Supporting evidence
**Use Cases:**
- Data mapping decisions
- Business rule definitions
- Validation logic choices
- Scope change approvals
- Technical architecture decisions
```

**Source:** `api\v1\endpoints\decisions.py:33`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Approve or reject a decision.
**Process:**
1. Validates decision exists and is pending approval
2. Records approval/rejection
3. Updates status accordingly
4. Timestamps approval
5. Records approver and notes
**Requirements:**
- Decision must be in 'pending_approval' status
- Approver identification required
- Approval notes optional but recommended
**Approval Types:**
- Internal approval (team/lead)
- Client approval (when required)
**Status Changes:**
- Approved → 'approved' status
- Rejected → 'rejected' status
```

**Source:** `api\v1\endpoints\decisions.py:491`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Submit a decision for approval.
**Process:**
1. Validates decision exists and is in draft
2. Validates required fields are complete
3. Changes status to pending_approval
4. Triggers approval workflow
**Requirements:**
- Decision must be in 'draft' status
- All required fields must be populated
- Rationale must be provided
```

**Source:** `api\v1\endpoints\decisions.py:567`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Mark a decision as implemented.
**Process:**
1. Validates decision exists and is approved
2. Records implementation details
3. Updates status to 'implemented'
4. Timestamps implementation
**Requirements:**
- Decision must be in 'approved' status
- Implementer identification required
- Implementation notes optional but recommended
```

**Source:** `api\v1\endpoints\decisions.py:638`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### PUT /

**Summary:** """


**Description:**

```
"""
Update a decision.
**Updatable Fields:**
- title: Decision title
- description: Decision details
- decision_type: Category
- impact: Impact level
- status: Current status
- rationale: Decision rationale
- alternatives_considered: Other options
- requires_client_approval: Approval requirement
- approved_by: Approver
- approval_notes: Approval comments
- evidence: Supporting data
- metadata: Additional info
**Status Transitions:**
- draft → pending_approval → approved → implemented
- Any status → rejected
- approved → superseded (when replaced)
**Use Cases:**
- Refine decision details
- Update rationale
- Record approval
- Change status
- Add evidence
```

**Source:** `api\v1\endpoints\decisions.py:275`


**Request Example:**

```bash
curl -X PUT "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


## Entity Types


### DELETE /

**Summary:** """


**Description:**

```
"""
Delete an entity type.
⚠️ **Restrictions**:
- Cannot delete if entity type has child entity types
```

**Source:** `api\v1\endpoints\entity_types.py:245`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """List all entity types with pagination and optional filtering."""


**Description:**

```
"""List all entity types with pagination and optional filtering."""
entity_types, total = EntityTypeService.list_entity_types(
db,
skip=pagination.skip,
limit=pagination.limit,
erp_module_id=erp_module_id,
parent_entity_type_id=parent_entity_type_id,
category=category,
domain=domain
)
# Convert to response models
items = []
for entity_type in entity_types:
response = EntityTypeResponse.model_validate(entity_type)
if entity_type.erp_module:
response.erp_module_name = entity_type.erp_module.module_name
if entity_type.parent_entity_type:
response.parent_entity_name = entity_type.parent_entity_type.entity_name
# Count children
from sqlalchemy import func
from src.models.organization_models import EntityType
child_count = db.query(func.count(EntityType.id)).filter(
EntityType.parent_entity_type_id == entity_type.id
).scalar() or 0
response.child_count = child_count
items.append(response)
return EntityTypeListResponse(
total=total,
```

**Source:** `api\v1\endpoints\entity_types.py:59`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """Get entity type hierarchy as a tree structure."""


**Description:**

```
"""Get entity type hierarchy as a tree structure."""
return EntityTypeService.get_entity_type_tree(db, erp_module_id)
@router.get(
"/by-code/{entity_code}",
response_model=EntityTypeResponse,
summary="Get entity type by code",
description="Get an entity type by its unique code"
)
async def get_entity_type_by_code(
entity_code: str = Path(..., description="Entity code"),
db: Session = Depends(get_db)
):
```

**Source:** `api\v1\endpoints\entity_types.py:109`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """Get an entity type by its unique code."""


**Description:**

```
"""Get an entity type by its unique code."""
entity_type = EntityTypeService.get_entity_type_by_code(db, entity_code)
if not entity_type:
from fastapi import HTTPException
raise HTTPException(
status_code=status.HTTP_404_NOT_FOUND,
detail=f"Entity type with code '{entity_code}' not found"
)
response = EntityTypeResponse.model_validate(entity_type)
if entity_type.erp_module:
response.erp_module_name = entity_type.erp_module.module_name
if entity_type.parent_entity_type:
response.parent_entity_name = entity_type.parent_entity_type.entity_name
# Count children
from sqlalchemy import func
from src.models.organization_models import EntityType
child_count = db.query(func.count(EntityType.id)).filter(
EntityType.parent_entity_type_id == entity_type.id
).scalar() or 0
response.child_count = child_count
return response
@router.get(
"/{entity_type_id}",
response_model=EntityTypeResponse,
summary="Get entity type by ID",
description="Get detailed information about a specific entity type"
```

**Source:** `api\v1\endpoints\entity_types.py:123`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """Get an entity type by ID."""


**Description:**

```
"""Get an entity type by ID."""
entity_type = EntityTypeService.get_entity_type_or_404(db, entity_type_id)
response = EntityTypeResponse.model_validate(entity_type)
if entity_type.erp_module:
response.erp_module_name = entity_type.erp_module.module_name
if entity_type.parent_entity_type:
response.parent_entity_name = entity_type.parent_entity_type.entity_name
# Count children
from sqlalchemy import func
from src.models.organization_models import EntityType
child_count = db.query(func.count(EntityType.id)).filter(
EntityType.parent_entity_type_id == entity_type.id
).scalar() or 0
response.child_count = child_count
return response
@router.get(
"/{entity_type_id}/children",
response_model=list[EntityTypeResponse],
summary="Get entity type children",
description="Get all direct children of an entity type"
)
async def get_entity_type_children(
entity_type_id: str = Path(..., description="Entity Type ID (UUID)"),
db: Session = Depends(get_db)
):
```

**Source:** `api\v1\endpoints\entity_types.py:158`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """Get all direct children of an entity type."""


**Description:**

```
"""Get all direct children of an entity type."""
EntityTypeService.get_entity_type_or_404(db, entity_type_id)
children = EntityTypeService.get_entity_type_children(db, entity_type_id)
results = []
for child in children:
response = EntityTypeResponse.model_validate(child)
if child.erp_module:
response.erp_module_name = child.erp_module.module_name
if child.parent_entity_type:
response.parent_entity_name = child.parent_entity_type.entity_name
response.child_count = 0
results.append(response)
return results
@router.put(
"/{entity_type_id}",
response_model=EntityTypeResponse,
summary="Update entity type",
description="Update an existing entity type"
)
async def update_entity_type(
entity_type_id: str = Path(..., description="Entity Type ID (UUID)"),
entity_type_update: EntityTypeUpdate = ...,
db: Session = Depends(get_db),
current_user: str = Depends(get_current_user_required)
):
```

**Source:** `api\v1\endpoints\entity_types.py:187`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """Get entity type statistics including child entity type counts."""


**Description:**

```
"""Get entity type statistics including child entity type counts."""
EntityTypeService.get_entity_type_or_404(db, entity_type_id)
stats = EntityTypeService.get_entity_type_statistics(db, entity_type_id)
return EntityTypeStatistics(
entity_type_id=entity_type_id,
**stats
)
```

**Source:** `api\v1\endpoints\entity_types.py:266`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Create a new entity type.
- **entity_code**: Unique entity code (e.g., 'SUPPLIER_MASTER') (required)
- **entity_name**: Display name (e.g., 'Supplier Master Data') (required)
- **erp_module_id**: ERP module ID (optional)
- **parent_entity_type_id**: Parent entity type ID (optional)
- **category**: Category (e.g., 'MASTER', 'TRANSACTION') (optional)
- **domain**: Business domain (e.g., 'PROCUREMENT') (optional)
```

**Source:** `api\v1\endpoints\entity_types.py:24`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### PUT /

**Summary:** """Update an existing entity type."""


**Description:**

```
"""Update an existing entity type."""
db_entity_type = EntityTypeService.update_entity_type(db, entity_type_id, entity_type_update, current_user)
response = EntityTypeResponse.model_validate(db_entity_type)
if db_entity_type.erp_module:
response.erp_module_name = db_entity_type.erp_module.module_name
if db_entity_type.parent_entity_type:
response.parent_entity_name = db_entity_type.parent_entity_type.entity_name
# Count children
from sqlalchemy import func
from src.models.organization_models import EntityType
child_count = db.query(func.count(EntityType.id)).filter(
EntityType.parent_entity_type_id == db_entity_type.id
).scalar() or 0
response.child_count = child_count
return response
@router.delete(
"/{entity_type_id}",
status_code=status.HTTP_204_NO_CONTENT,
summary="Delete entity type",
description="Delete an entity type"
)
async def delete_entity_type(
entity_type_id: str = Path(..., description="Entity Type ID (UUID)"),
db: Session = Depends(get_db),
current_user: str = Depends(get_current_user_required)
):
```

**Source:** `api\v1\endpoints\entity_types.py:214`


**Request Example:**

```bash
curl -X PUT "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


## Erp Modules


### DELETE /

**Summary:** """


**Description:**

```
"""
Delete an ERP module.
⚠️ **Restrictions**:
- Cannot delete if module has child modules
```

**Source:** `api\v1\endpoints\erp_modules.py:207`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """List all ERP modules with pagination and optional filtering."""


**Description:**

```
"""List all ERP modules with pagination and optional filtering."""
modules, total = ERPModuleService.list_modules(
db,
skip=pagination.skip,
limit=pagination.limit,
erp_system_id=erp_system_id,
parent_module_id=parent_module_id,
functional_area=functional_area,
is_active=is_active
)
# Convert to response models
items = []
for module in modules:
response = ERPModuleResponse.model_validate(module)
if module.erp_system:
response.erp_system_name = module.erp_system.system_name
if module.parent_module:
response.parent_module_name = module.parent_module.module_name
# Count children
from sqlalchemy import func
from src.models.organization_models import ERPModule
child_count = db.query(func.count(ERPModule.id)).filter(
ERPModule.parent_module_id == module.id
).scalar() or 0
response.child_count = child_count
items.append(response)
return ERPModuleListResponse(
total=total,
```

**Source:** `api\v1\endpoints\erp_modules.py:57`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """Get ERP module hierarchy as a tree structure."""


**Description:**

```
"""Get ERP module hierarchy as a tree structure."""
return ERPModuleService.get_module_tree(db, erp_system_id)
@router.get(
"/{module_id}",
response_model=ERPModuleResponse,
summary="Get ERP module by ID",
description="Get detailed information about a specific ERP module"
)
async def get_erp_module(
module_id: str = Path(..., description="Module ID (UUID)"),
db: Session = Depends(get_db)
):
```

**Source:** `api\v1\endpoints\erp_modules.py:107`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """Get an ERP module by ID."""


**Description:**

```
"""Get an ERP module by ID."""
module = ERPModuleService.get_module_or_404(db, module_id)
response = ERPModuleResponse.model_validate(module)
if module.erp_system:
response.erp_system_name = module.erp_system.system_name
if module.parent_module:
response.parent_module_name = module.parent_module.module_name
# Count children
from sqlalchemy import func
from src.models.organization_models import ERPModule
child_count = db.query(func.count(ERPModule.id)).filter(
ERPModule.parent_module_id == module.id
).scalar() or 0
response.child_count = child_count
return response
@router.get(
"/{module_id}/children",
response_model=list[ERPModuleResponse],
summary="Get module children",
description="Get all direct children of a module"
)
async def get_erp_module_children(
module_id: str = Path(..., description="Module ID (UUID)"),
db: Session = Depends(get_db)
):
```

**Source:** `api\v1\endpoints\erp_modules.py:121`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """Get all direct children of a module."""


**Description:**

```
"""Get all direct children of a module."""
ERPModuleService.get_module_or_404(db, module_id)
children = ERPModuleService.get_module_children(db, module_id)
results = []
for child in children:
response = ERPModuleResponse.model_validate(child)
if child.erp_system:
response.erp_system_name = child.erp_system.system_name
if child.parent_module:
response.parent_module_name = child.parent_module.module_name
response.child_count = 0
results.append(response)
return results
@router.put(
"/{module_id}",
response_model=ERPModuleResponse,
summary="Update ERP module",
description="Update an existing ERP module"
)
async def update_erp_module(
module_id: str = Path(..., description="Module ID (UUID)"),
module_update: ERPModuleUpdate = ...,
db: Session = Depends(get_db)
):
```

**Source:** `api\v1\endpoints\erp_modules.py:150`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """Get ERP module statistics including child module counts."""


**Description:**

```
"""Get ERP module statistics including child module counts."""
ERPModuleService.get_module_or_404(db, module_id)
stats = ERPModuleService.get_module_statistics(db, module_id)
return ERPModuleStatistics(
module_id=module_id,
**stats
)
```

**Source:** `api\v1\endpoints\erp_modules.py:227`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Create a new ERP module.
- **erp_system_id**: Parent ERP system ID (required)
- **module_code**: Module code (e.g., 'GL', 'AP') (required)
- **module_name**: Module name (e.g., 'General Ledger') (required)
- **parent_module_id**: Parent module ID for sub-modules (optional)
- **functional_area**: Functional area (optional)
```

**Source:** `api\v1\endpoints\erp_modules.py:24`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### PUT /

**Summary:** """Update an existing ERP module."""


**Description:**

```
"""Update an existing ERP module."""
db_module = ERPModuleService.update_module(db, module_id, module_update)
response = ERPModuleResponse.model_validate(db_module)
if db_module.erp_system:
response.erp_system_name = db_module.erp_system.system_name
if db_module.parent_module:
response.parent_module_name = db_module.parent_module.module_name
# Count children
from sqlalchemy import func
from src.models.organization_models import ERPModule
child_count = db.query(func.count(ERPModule.id)).filter(
ERPModule.parent_module_id == db_module.id
).scalar() or 0
response.child_count = child_count
return response
@router.delete(
"/{module_id}",
status_code=status.HTTP_204_NO_CONTENT,
summary="Delete ERP module",
description="Delete an ERP module"
)
async def delete_erp_module(
module_id: str = Path(..., description="Module ID (UUID)"),
db: Session = Depends(get_db)
):
```

**Source:** `api\v1\endpoints\erp_modules.py:177`


**Request Example:**

```bash
curl -X PUT "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


## Erp Systems


### DELETE /

**Summary:** """


**Description:**

```
"""
Delete an ERP system.
⚠️ **Restrictions**:
- Cannot delete if system has modules
```

**Source:** `api\v1\endpoints\erp_systems.py:156`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """List all ERP systems with pagination and optional filtering."""


**Description:**

```
"""List all ERP systems with pagination and optional filtering."""
systems, total = ERPSystemService.list_systems(
db,
skip=pagination.skip,
limit=pagination.limit,
vendor=vendor,
is_active=is_active,
is_supported=is_supported
)
# Convert to response models
items = []
for system in systems:
response = ERPSystemResponse.model_validate(system)
response.module_count = len(system.modules) if system.modules else 0
items.append(response)
return ERPSystemListResponse(
total=total,
skip=pagination.skip,
limit=pagination.limit,
items=items
)
@router.get(
"/by-code/{system_code}",
response_model=ERPSystemResponse,
summary="Get ERP system by code",
description="Get an ERP system by its unique code"
```

**Source:** `api\v1\endpoints\erp_systems.py:54`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """Get an ERP system by its unique code."""


**Description:**

```
"""Get an ERP system by its unique code."""
system = ERPSystemService.get_system_by_code(db, system_code)
if not system:
from fastapi import HTTPException
raise HTTPException(
status_code=status.HTTP_404_NOT_FOUND,
detail=f"ERP system with code '{system_code}' not found"
)
response = ERPSystemResponse.model_validate(system)
response.module_count = len(system.modules) if system.modules else 0
return response
@router.get(
"/{system_id}",
response_model=ERPSystemResponse,
summary="Get ERP system by ID",
description="Get detailed information about a specific ERP system"
)
async def get_erp_system(
system_id: str = Path(..., description="System ID (UUID)"),
db: Session = Depends(get_db)
):
```

**Source:** `api\v1\endpoints\erp_systems.py:92`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """Get an ERP system by ID."""


**Description:**

```
"""Get an ERP system by ID."""
system = ERPSystemService.get_system_or_404(db, system_id)
response = ERPSystemResponse.model_validate(system)
response.module_count = len(system.modules) if system.modules else 0
return response
@router.put(
"/{system_id}",
response_model=ERPSystemResponse,
summary="Update ERP system",
description="Update an existing ERP system"
)
async def update_erp_system(
system_id: str = Path(..., description="System ID (UUID)"),
system_update: ERPSystemUpdate = ...,
db: Session = Depends(get_db)
):
```

**Source:** `api\v1\endpoints\erp_systems.py:117`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """Get ERP system statistics including module counts."""


**Description:**

```
"""Get ERP system statistics including module counts."""
ERPSystemService.get_system_or_404(db, system_id)
stats = ERPSystemService.get_system_statistics(db, system_id)
return ERPSystemStatistics(
system_id=system_id,
**stats
)
```

**Source:** `api\v1\endpoints\erp_systems.py:176`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Create a new ERP system.
- **system_code**: Unique system code (e.g., 'ORACLE_FUSION') (required)
- **system_name**: Display name (e.g., 'Oracle Fusion Cloud') (required)
- **vendor**: Vendor name (e.g., 'Oracle') (required)
- **version**: Version/release (optional)
- **supports_fbdi**: Supports FBDI (optional, default: false)
- **supports_rest_api**: Supports REST API (optional, default: false)
- **supports_soap_api**: Supports SOAP (optional, default: false)
```

**Source:** `api\v1\endpoints\erp_systems.py:23`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### PUT /

**Summary:** """Update an existing ERP system."""


**Description:**

```
"""Update an existing ERP system."""
db_system = ERPSystemService.update_system(db, system_id, system_update)
response = ERPSystemResponse.model_validate(db_system)
response.module_count = len(db_system.modules) if db_system.modules else 0
return response
@router.delete(
"/{system_id}",
status_code=status.HTTP_204_NO_CONTENT,
summary="Delete ERP system",
description="Delete an ERP system"
)
async def delete_erp_system(
system_id: str = Path(..., description="System ID (UUID)"),
db: Session = Depends(get_db)
):
```

**Source:** `api\v1\endpoints\erp_systems.py:136`


**Request Example:**

```bash
curl -X PUT "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


## File Management


### DELETE /

**Summary:** """Delete file from catalog and storage."""


**Description:**

```
"""Delete file from catalog and storage."""
try:
service = FileCatalogService(db)
success = await service.delete_file(file_id, current_user, hard_delete)
if not success:
raise HTTPException(
status_code=status.HTTP_404_NOT_FOUND,
detail=f"File not found: {file_id}"
)
delete_type = "hard deleted" if hard_delete else "soft deleted"
logger.info(f"File {delete_type}: {file_id}")
except HTTPException:
raise
except Exception as e:
logger.error(f"Failed to delete file: {str(e)}", exc_info=True)
raise HTTPException(
status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
detail=f"Failed to delete file: {str(e)}"
)
@router.get(
"/{file_id}/download",
summary="Get download URL",
description="Generate pre-signed URL for file download (expires in 1 hour by default)"
)
async def get_download_url(
```

**Source:** `api\v1\endpoints\files.py:362`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """Get comprehensive file details from catalog."""


**Description:**

```
"""Get comprehensive file details from catalog."""
try:
service = FileCatalogService(db)
file_detail = await service.get_file(file_id, current_user)
if not file_detail:
raise HTTPException(
status_code=status.HTTP_404_NOT_FOUND,
detail=f"File not found: {file_id}"
)
return file_detail
except HTTPException:
raise
except Exception as e:
logger.error(f"Failed to get file details: {str(e)}", exc_info=True)
raise HTTPException(
status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
detail=f"Failed to get file details: {str(e)}"
)
@router.post(
"/search",
response_model=FileSearchResponse,
summary="Search files with advanced filters",
```

**Source:** `api\v1\endpoints\files.py:244`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """Get pre-signed URL for file download."""


**Description:**

```
"""Get pre-signed URL for file download."""
try:
service = FileCatalogService(db)
download_url = await service.get_download_url(file_id, current_user, expiry_hours)
if not download_url:
raise HTTPException(
status_code=status.HTTP_404_NOT_FOUND,
detail=f"File not found: {file_id}"
)
return {
"success": True,
"file_id": str(file_id),
"download_url": download_url,
"expires_in_seconds": expiry_hours * 3600
}
except HTTPException:
raise
except Exception as e:
logger.error(f"Failed to generate download URL: {str(e)}", exc_info=True)
raise HTTPException(
status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
detail=f"Failed to generate download URL: {str(e)}"
)
# ============================================================================
# DEPRECATED ENDPOINTS - For backward compatibility
```

**Source:** `api\v1\endpoints\files.py:398`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Source:** `api\v1\endpoints\files.py:441`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### PATCH /

**Summary:** """Update file attributes in catalog."""


**Description:**

```
"""Update file attributes in catalog."""
try:
service = FileCatalogService(db)
result = await service.update_file(file_id, request, current_user)
logger.info(f"File attributes updated: {file_id}")
return result
except ValueError as e:
raise HTTPException(
status_code=status.HTTP_404_NOT_FOUND,
detail=str(e)
)
except Exception as e:
logger.error(f"Failed to update file: {str(e)}", exc_info=True)
raise HTTPException(
status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
detail=f"Failed to update file: {str(e)}"
)
@router.delete(
"/{file_id}",
status_code=status.HTTP_204_NO_CONTENT,
summary="Delete file",
description="Soft delete file (can be recovered) or hard delete (permanent removal)"
)
async def delete_file(
file_id: UUID,
hard_delete: bool = False,
```

**Source:** `api\v1\endpoints\files.py:329`


**Request Example:**

```bash
curl -X PATCH "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** description="""


**Description:**

```
description="""
Upload a file to the comprehensive file catalog with 110+ attributes.
**Comprehensive Context Captured:**
- Organizational hierarchy (Project, Wave, OpCo, Batch, Dataset)
- File identification & storage (MinIO details, hashes)
- Classification & purpose (category, tags, purpose)
- Processing & validation status
- Quality metrics
- Business context (owners, stewards)
- Oracle Fusion context (ERP, module, load method)
- Security & access control
- Complete audit trail
**Auto-assigned:**
- uploaded_by: From current logged-in user
- upload_timestamp: Current timestamp
- processing_status: 'uploaded'
- file_id: Auto-generated UUID
```

**Source:** `api\v1\endpoints\files.py:38`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** description="""


**Description:**

```
description="""
Advanced file search with 30+ filter fields:
**Organizational Filters:**
- project_ids, wave_ids, batch_ids
- operating_company_ids, entity_type_ids
**Classification Filters:**
- file_purposes, file_categories, file_types
- file_tags (array contains)
**Status Filters:**
- processing_statuses, validation_statuses
- is_validated, is_confidential, is_pii
**Time Filters:**
- uploaded_after, uploaded_before
- created_after, created_before
**Search:**
- filename_pattern (wildcard search)
**Sorting & Pagination:**
- sort_by, sort_order (asc/desc)
- page, page_size
```

**Source:** `api\v1\endpoints\files.py:278`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


## Issues - Enhanced


### DELETE /

**Summary:** """Soft delete issue"""


**Description:**

```
"""Soft delete issue"""
try:
issue_service = IssueService(db)
success = issue_service.delete_issue(issue_id, deleted_by)
if not success:
raise HTTPException(
status_code=status.HTTP_404_NOT_FOUND,
detail=f"Issue {issue_id} not found"
)
except HTTPException:
raise
except Exception as e:
raise HTTPException(
status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
detail=f"Failed to delete issue: {str(e)}"
)
# ============================================================================
# STATUS MANAGEMENT ENDPOINTS
# ============================================================================
@router.post(
"/{issue_id}/status",
response_model=IssueResponse,
summary="Change issue status",
description="Change status with optional comment"
)
```

**Source:** `api\v1\endpoints\issues.py:327`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### DELETE /

**Summary:** """Delete comment"""


**Description:**

```
"""Delete comment"""
try:
issue_service = IssueService(db)
success = issue_service.delete_comment(comment_id)
if not success:
raise HTTPException(
status_code=status.HTTP_404_NOT_FOUND,
detail=f"Comment {comment_id} not found"
)
except HTTPException:
raise
except Exception as e:
raise HTTPException(
status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
detail=f"Failed to delete comment: {str(e)}"
)
# ============================================================================
# HISTORY ENDPOINTS
# ============================================================================
@router.get(
"/{issue_id}/history",
response_model=HistoryListResponse,
summary="Get issue history",
description="Get complete audit trail for an issue"
)
```

**Source:** `api\v1\endpoints\issues.py:628`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Source:** `api\v1\endpoints\issues.py:114`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """Get detailed issue information with counts"""


**Description:**

```
"""Get detailed issue information with counts"""
try:
issue_service = IssueService(db)
issue = issue_service.get_issue_detail(issue_id)
if not issue:
raise HTTPException(
status_code=status.HTTP_404_NOT_FOUND,
detail=f"Issue {issue_id} not found"
)
# Get counts
comment_count = issue_service.count_comments(issue_id)
issue_response = IssueResponse.model_validate(issue)
issue_response.comment_count = comment_count
return issue_response
except HTTPException:
raise
except Exception as e:
raise HTTPException(
status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
detail=f"Failed to get issue: {str(e)}"
)
@router.get(
"/number/{issue_number}",
```

**Source:** `api\v1\endpoints\issues.py:215`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """Get issue by issue number"""


**Description:**

```
"""Get issue by issue number"""
try:
issue_service = IssueService(db)
issue = issue_service.get_issue_by_number(issue_number)
if not issue:
raise HTTPException(
status_code=status.HTTP_404_NOT_FOUND,
detail=f"Issue {issue_number} not found"
)
return IssueResponse.model_validate(issue)
except HTTPException:
raise
except Exception as e:
raise HTTPException(
status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
detail=f"Failed to get issue: {str(e)}"
)
@router.put(
"/{issue_id}",
response_model=IssueResponse,
summary="Update issue",
description="Update issue with change tracking"
)
async def update_issue(
issue_id: UUID,
```

**Source:** `api\v1\endpoints\issues.py:253`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """List comments"""


**Description:**

```
"""List comments"""
try:
issue_service = IssueService(db)
comments = issue_service.list_comments(
issue_id=issue_id,
skip=skip,
limit=limit
)
total = issue_service.count_comments(issue_id)
pages = (total + limit - 1) // limit
page = (skip // limit) + 1
return CommentListResponse(
items=[CommentResponse.model_validate(c) for c in comments],
total=total,
page=page,
page_size=limit,
pages=pages
)
except Exception as e:
raise HTTPException(
status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
detail=f"Failed to list comments: {str(e)}"
)
@router.put(
```

**Source:** `api\v1\endpoints\issues.py:551`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """Get issue change history"""


**Description:**

```
"""Get issue change history"""
try:
issue_service = IssueService(db)
history = issue_service.list_history(
issue_id=issue_id,
skip=skip,
limit=limit
)
total = issue_service.count_history(issue_id)
pages = (total + limit - 1) // limit
page = (skip // limit) + 1
return HistoryListResponse(
items=[HistoryResponse.model_validate(h) for h in history],
total=total,
page=page,
page_size=limit,
pages=pages
)
except Exception as e:
raise HTTPException(
status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
detail=f"Failed to get history: {str(e)}"
)
# ============================================================================
```

**Source:** `api\v1\endpoints\issues.py:663`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """Get issue statistics with auto-generation breakdown"""


**Description:**

```
"""Get issue statistics with auto-generation breakdown"""
try:
issue_service = IssueService(db)
filters = {}
if project_id:
filters['project_id'] = project_id
if wave_id:
filters['wave_id'] = wave_id
stats = issue_service.get_issue_statistics(
filters=filters,
days=days
)
return IssueStatistics(**stats)
except Exception as e:
raise HTTPException(
status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
detail=f"Failed to get statistics: {str(e)}"
)
```

**Source:** `api\v1\endpoints\issues.py:796`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Create a new issue.
**Features:**
- Manual or auto-generated issues
- Fine-grained data tracking (row/column level)
- Validation context for auto-generated issues
- Evidence and attachment support
- Tag-based categorization
```

**Source:** `api\v1\endpoints\issues.py:42`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """Change issue status"""


**Description:**

```
"""Change issue status"""
try:
issue_service = IssueService(db)
issue = issue_service.change_status(
issue_id=issue_id,
new_status=new_status,
changed_by=changed_by,
comment=comment
)
return IssueResponse.model_validate(issue)
except ValueError as e:
raise HTTPException(
status_code=status.HTTP_404_NOT_FOUND,
detail=str(e)
)
except Exception as e:
raise HTTPException(
status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
detail=f"Failed to change status: {str(e)}"
)
@router.post(
"/{issue_id}/assign",
response_model=IssueResponse,
summary="Assign issue",
description="Assign issue to user with notification"
```

**Source:** `api\v1\endpoints\issues.py:362`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """Assign issue to user"""


**Description:**

```
"""Assign issue to user"""
try:
issue_service = IssueService(db)
issue = issue_service.assign_issue(
issue_id=issue_id,
assigned_to=assigned_to,
assigned_by=assigned_by,
comment=comment
)
return IssueResponse.model_validate(issue)
except ValueError as e:
raise HTTPException(
status_code=status.HTTP_404_NOT_FOUND,
detail=str(e)
)
except Exception as e:
raise HTTPException(
status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
detail=f"Failed to assign issue: {str(e)}"
)
@router.post(
"/{issue_id}/resolve",
response_model=IssueResponse,
summary="Resolve issue",
description="Mark issue as resolved with resolution details"
```

**Source:** `api\v1\endpoints\issues.py:400`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """Resolve issue"""


**Description:**

```
"""Resolve issue"""
try:
issue_service = IssueService(db)
issue = issue_service.resolve_issue(
issue_id=issue_id,
resolution=resolution,
resolved_by=resolved_by
)
return IssueResponse.model_validate(issue)
except ValueError as e:
raise HTTPException(
status_code=status.HTTP_404_NOT_FOUND,
detail=str(e)
)
except Exception as e:
raise HTTPException(
status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
detail=f"Failed to resolve issue: {str(e)}"
)
@router.post(
"/{issue_id}/reopen",
response_model=IssueResponse,
summary="Reopen issue",
description="Reopen a resolved or closed issue"
)
```

**Source:** `api\v1\endpoints\issues.py:438`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """Reopen issue"""


**Description:**

```
"""Reopen issue"""
try:
issue_service = IssueService(db)
issue = issue_service.reopen_issue(
issue_id=issue_id,
reason=reason,
reopened_by=reopened_by
)
return IssueResponse.model_validate(issue)
except ValueError as e:
raise HTTPException(
status_code=status.HTTP_404_NOT_FOUND,
detail=str(e)
)
except Exception as e:
raise HTTPException(
status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
detail=f"Failed to reopen issue: {str(e)}"
)
# ============================================================================
# COMMENTS ENDPOINTS
# ============================================================================
@router.post(
"/{issue_id}/comments",
```

**Source:** `api\v1\endpoints\issues.py:474`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """Add comment to issue"""


**Description:**

```
"""Add comment to issue"""
try:
issue_service = IssueService(db)
comment = issue_service.create_comment(
issue_id=issue_id,
comment=comment_data.comment,
commented_by=commented_by,
comment_type=comment_data.comment_type,
parent_comment_id=comment_data.parent_comment_id,
mentions=comment_data.mentions,
attachments=comment_data.attachments,
metadata=comment_data.metadata
)
return CommentResponse.model_validate(comment)
except Exception as e:
raise HTTPException(
status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
detail=f"Failed to create comment: {str(e)}"
)
@router.get(
"/{issue_id}/comments",
response_model=CommentListResponse,
summary="List comments",
description="Get comments for an issue"
)
```

**Source:** `api\v1\endpoints\issues.py:514`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """Bulk update issue status"""


**Description:**

```
"""Bulk update issue status"""
try:
issue_service = IssueService(db)
results = []
for issue_id in bulk_data.issue_ids:
try:
issue = issue_service.change_status(
issue_id=issue_id,
new_status=bulk_data.new_status,
changed_by=bulk_data.updated_by,
comment=bulk_data.comment
)
results.append({
'issue_id': str(issue_id),
'success': True
})
except Exception as e:
results.append({
'issue_id': str(issue_id),
'success': False,
'error': str(e)
})
return {'results': results}
except Exception as e:
raise HTTPException(
status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
detail=f"Bulk update failed: {str(e)}"
```

**Source:** `api\v1\endpoints\issues.py:708`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """Bulk assign issues"""


**Description:**

```
"""Bulk assign issues"""
try:
issue_service = IssueService(db)
results = []
for issue_id in bulk_data.issue_ids:
try:
issue = issue_service.assign_issue(
issue_id=issue_id,
assigned_to=bulk_data.assigned_to,
assigned_by=bulk_data.updated_by,
comment=bulk_data.comment
)
results.append({
'issue_id': str(issue_id),
'success': True
})
except Exception as e:
results.append({
'issue_id': str(issue_id),
'success': False,
'error': str(e)
})
return {'results': results}
except Exception as e:
raise HTTPException(
status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
detail=f"Bulk assignment failed: {str(e)}"
```

**Source:** `api\v1\endpoints\issues.py:750`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### PUT /

**Summary:** """Update issue - all changes are tracked in history"""


**Description:**

```
"""Update issue - all changes are tracked in history"""
try:
issue_service = IssueService(db)
# Build update dictionary
updates = {}
for field, value in update_data.dict(exclude_unset=True).items():
if value is not None:
updates[field] = value
issue = issue_service.update_issue(
issue_id=issue_id,
updated_by=updated_by,
**updates
)
return IssueResponse.model_validate(issue)
except ValueError as e:
raise HTTPException(
status_code=status.HTTP_404_NOT_FOUND,
detail=str(e)
)
except Exception as e:
raise HTTPException(
status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
detail=f"Failed to update issue: {str(e)}"
)
```

**Source:** `api\v1\endpoints\issues.py:285`


**Request Example:**

```bash
curl -X PUT "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### PUT /

**Summary:** """Update comment"""


**Description:**

```
"""Update comment"""
try:
issue_service = IssueService(db)
comment = issue_service.update_comment(
comment_id=comment_id,
comment=comment_data.comment,
attachments=comment_data.attachments
)
return CommentResponse.model_validate(comment)
except ValueError as e:
raise HTTPException(
status_code=status.HTTP_404_NOT_FOUND,
detail=str(e)
)
except Exception as e:
raise HTTPException(
status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
detail=f"Failed to update comment: {str(e)}"
)
@router.delete(
"/{issue_id}/comments/{comment_id}",
status_code=status.HTTP_204_NO_CONTENT,
summary="Delete comment",
description="Remove a comment"
)
```

**Source:** `api\v1\endpoints\issues.py:592`


**Request Example:**

```bash
curl -X PUT "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


## Load Methods


### GET /

**Summary:** """


**Description:**

```
"""
Get all supported load methods for an entity type.
Returns:
- Default load method
- List of supported methods (FBDI, REST_API, HDL, etc.)
- Configuration for each method (templates, endpoints, etc.)
Use this to determine which load methods are available for a specific entity type.
```

**Source:** `api\v1\endpoints\load_methods.py:27`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get load execution status for a dataset version.
Returns:
- Load method used
- Current status (PENDING, RUNNING, COMPLETED, FAILED)
- Job ID for tracking in ERP
- Start and completion timestamps
- Record counts (processed, success, failed)
- Duration
- Error message if failed
Use this to monitor long-running load processes.
**Status Values:**
- `PENDING`: Load initiated, waiting to start
- `RUNNING`: Load in progress
- `COMPLETED`: Load finished successfully
- `FAILED`: Load failed with errors
```

**Source:** `api\v1\endpoints\load_methods.py:256`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Configure load method and parameters for a dataset version.
This sets up how the data will be loaded into the ERP system.
**FBDI Configuration Example:**
```json
{
"load_method": "FBDI",
"template_name": "SupplierImportTemplate.xlsm",
"import_process": "ImportSuppliers",
"batch_size": 5000,
"notification_email": "data-team@company.com",
"auto_submit": true
}
```
**REST API Configuration Example:**
```json
{
"load_method": "REST_API",
"endpoint": "/fscmRestApi/resources/11.13.18.05/suppliers",
"method": "POST",
"batch_size": 100
}
```
**HDL Configuration Example:**
```json
{
```

**Source:** `api\v1\endpoints\load_methods.py:98`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Generate FBDI Excel file for a dataset version.
This creates a properly formatted FBDI template with:
- Data from the dataset version
- Validation sheet (optional)
- ZIP compression (optional)
The file is saved to object storage and can be downloaded or uploaded to Oracle Fusion.
**Prerequisites:**
- Version must have load_method configured as 'FBDI'
- FBDI template must be configured
**Generated File:**
- Excel file with data formatted for Oracle Fusion
- Optional validation sheet for data quality checks
- Optional ZIP compression for easier upload
```

**Source:** `api\v1\endpoints\load_methods.py:160`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Execute data load for a dataset version.
This initiates the actual load process:
**For FBDI:**
1. Generates FBDI file if not already generated
2. Uploads file to Oracle Fusion
3. Submits import process
4. Returns job ID for monitoring
**For REST API:**
1. Makes REST API calls with data
2. Handles batching and pagination
3. Tracks success/failure counts
**For HDL:**
1. Generates HDL file
2. Uploads to Oracle Fusion
3. Submits HDL load process
**Prerequisites:**
- Version status must be READY
- Load method must be configured
**Options:**
- `auto_submit`: Automatically submit import process (default: false)
- `validate_only`: Only validate data, don't import (default: false)
- `batch_name`: Custom batch name for tracking
- `notification_email`: Email for completion notification
```

**Source:** `api\v1\endpoints\load_methods.py:205`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### PUT /

**Summary:** """


**Description:**

```
"""
Update load method configuration for an entity type.
You can update:
- Default load method
- Supported load methods list
- Configuration for each method
Example configuration for Oracle Fusion Suppliers:
```json
{
"default_load_method": "FBDI",
"supported_load_methods": ["FBDI", "REST_API", "SOAP"],
"load_method_configs": {
"FBDI": {
"template_name": "SupplierImportTemplate.xlsm",
"import_process": "ImportSuppliers",
"max_batch_size": 10000
},
"REST_API": {
"endpoint": "/fscmRestApi/resources/11.13.18.05/suppliers",
"batch_size": 100
}
}
}
```
```

**Source:** `api\v1\endpoints\load_methods.py:51`


**Request Example:**

```bash
curl -X PUT "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


## Operating Companies


### DELETE /

**Summary:** """


**Description:**

```
"""
Delete an operating company.
⚠️ **Restrictions**:
- Cannot delete if it has child operating companies
- Cannot delete if it has associated datasets
Delete or reassign children/datasets first.
```

**Source:** `api\v1\endpoints\operating_companies.py:220`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
List all operating companies with pagination and optional filtering.
- **skip**: Number of records to skip (default: 0)
- **limit**: Maximum number of records to return (default: 100, max: 1000)
- **country**: Filter by country
- **is_active**: Filter by active status (true/false)
- **parent_id**: Filter by parent operating company (null for root companies)
```

**Source:** `api\v1\endpoints\operating_companies.py:58`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get the complete operating company hierarchy tree.
Returns root-level operating companies with their nested children.
Useful for displaying organizational structure.
```

**Source:** `api\v1\endpoints\operating_companies.py:106`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get an operating company by ID.
Returns detailed operating company information including statistics.
```

**Source:** `api\v1\endpoints\operating_companies.py:124`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get an operating company by its unique code.
```

**Source:** `api\v1\endpoints\operating_companies.py:152`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get operating company statistics including child count, dataset count, etc.
```

**Source:** `api\v1\endpoints\operating_companies.py:244`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get all direct child operating companies.
Returns only immediate children, not grandchildren.
```

**Source:** `api\v1\endpoints\operating_companies.py:268`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Create a new operating company.
- **opco_code**: Unique operating company code (required)
- **opco_name**: Operating company name (required)
- **project_id**: Parent project ID (required)
- **parent_opco_id**: Parent operating company ID for hierarchy (optional)
- **legal_entity_name**: Legal entity name (optional)
- **country**: Country (optional)
```

**Source:** `api\v1\endpoints\operating_companies.py:23`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### PUT /

**Summary:** """


**Description:**

```
"""
Update an existing operating company.
Only provided fields will be updated. Omitted fields remain unchanged.
⚠️ **Note**: Changing parent_opco_id will move the company in the hierarchy.
Circular references are prevented.
```

**Source:** `api\v1\endpoints\operating_companies.py:185`


**Request Example:**

```bash
curl -X PUT "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


## Oracle Configs


### DELETE /

**Summary:** """


**Description:**

```
"""
Delete an Oracle API configuration.
**Warning:** This will cascade delete:
- Related payload templates
- Related load jobs
- All associated data
Use with caution in production environments.
```

**Source:** `api\v1\endpoints\oracle_configs.py:151`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Source:** `api\v1\endpoints\oracle_configs.py:56`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get a specific Oracle API configuration.
Returns complete configuration details including:
- Connection settings
- Authentication configuration
- API endpoints
- Testing history
```

**Source:** `api\v1\endpoints\oracle_configs.py:102`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get Oracle API metadata for the configured entity.
Returns information about:
- Available REST endpoints
- Supported operations (GET, POST, PUT, DELETE)
- Required and optional fields
- API documentation links
- Version compatibility
This is useful for:
- Understanding API structure
- Building payload templates
- Validation rule creation
```

**Source:** `api\v1\endpoints\oracle_configs.py:282`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get all active Oracle API configurations for a specific entity type.
**Use Cases:**
- Find all Supplier configurations across environments
- Select configuration for data load
- Compare settings between DEV/UAT/PROD
**Parameters:**
- **entity_type**: Entity type (SUPPLIER, CUSTOMER, ITEM, etc.)
- **environment**: Optional environment filter (DEV, UAT, PROD)
**Returns:** List of active configurations matching criteria
```

**Source:** `api\v1\endpoints\oracle_configs.py:310`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Create a new Oracle API configuration.
- **config_name**: Descriptive name for the configuration
- **oracle_cloud_version**: Oracle Cloud version (e.g., 23B, 24A)
- **rest_api_version**: REST API version (e.g., 11.13.18.05)
- **instance_url**: Oracle Cloud instance URL
- **environment**: DEV, UAT, or PROD
- **auth_type**: OAUTH, BASIC, or TOKEN
- **entity_type**: SUPPLIER, CUSTOMER, ITEM, etc.
```

**Source:** `api\v1\endpoints\oracle_configs.py:31`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Test connection to Oracle Fusion Cloud API.
This endpoint will:
1. Authenticate with Oracle using configured credentials
2. Make a test API call to verify connectivity
3. Measure response time
4. Update the configuration with test results
**Parameters:**
- **test_endpoint**: Optional specific endpoint to test
- **timeout_seconds**: Request timeout (default: 30s)
**Returns:**
- Connection success/failure status
- Response time in milliseconds
- Oracle version information
- Error details if failed
```

**Source:** `api\v1\endpoints\oracle_configs.py:179`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Authenticate with Oracle Fusion Cloud API.
Depending on auth_type configured:
- **OAUTH**: Obtains OAuth 2.0 access token
- **BASIC**: Prepares Basic Auth credentials
- **TOKEN**: Validates static token
**Parameters:**
- **force_refresh**: Force token refresh even if current token is valid
**Returns:**
- Authentication success/failure
- Token obtained status
- Token expiration time (for OAuth)
- Error details if failed
```

**Source:** `api\v1\endpoints\oracle_configs.py:216`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Force refresh the Oracle authentication token.
This is useful when:
- Current token is about to expire
- Token has been revoked
- Testing authentication setup
Equivalent to calling authenticate with force_refresh=True
```

**Source:** `api\v1\endpoints\oracle_configs.py:251`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### PUT /

**Summary:** """


**Description:**

```
"""
Update an Oracle API configuration.
Only provided fields will be updated. Omitted fields remain unchanged.
**Note:** Updating credentials will re-encrypt them automatically.
```

**Source:** `api\v1\endpoints\oracle_configs.py:125`


**Request Example:**

```bash
curl -X PUT "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


## Oracle Fusion Loader


### DELETE /

**Summary:** """


**Description:**

```
"""
Delete endpoint configuration.
**Parameters:**
- **endpoint_id**: UUID of the endpoint to delete
**Returns:**
- 204 No Content on success
```

**Source:** `api\v1\endpoints\oracle_fusion_endpoints.py:232`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get endpoint configuration by ID.
**Parameters:**
- **endpoint_id**: UUID of the endpoint
**Returns:**
- Endpoint configuration
```

**Source:** `api\v1\endpoints\oracle_fusion_endpoints.py:97`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get endpoint configuration by code.
**Parameters:**
- **endpoint_code**: Unique endpoint code
**Returns:**
- Endpoint configuration
```

**Source:** `api\v1\endpoints\oracle_fusion_endpoints.py:127`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
List endpoint configurations with optional filters.
**Query Parameters:**
- **skip**: Pagination offset (default: 0)
- **limit**: Maximum results (default: 100, max: 1000)
- **protocol**: Filter by REST or SOAP
- **is_active**: Filter by active status
- **entity_type_id**: Filter by entity type
**Returns:**
- List of endpoint configurations
```

**Source:** `api\v1\endpoints\oracle_fusion_endpoints.py:157`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get latest schema for endpoint.
**Parameters:**
- **endpoint_code**: Unique endpoint code
**Returns:**
- Latest schema extraction results
```

**Source:** `api\v1\endpoints\oracle_fusion_endpoints.py:319`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
List extracted schemas.
**Query Parameters:**
- **endpoint_code**: Filter by endpoint
- **skip**: Pagination offset
- **limit**: Maximum results
**Returns:**
- List of schema extractions
```

**Source:** `api\v1\endpoints\oracle_fusion_endpoints.py:349`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get load execution details.
**Parameters:**
- **execution_id**: UUID of the load execution
**Returns:**
- Execution status, progress, and statistics
```

**Source:** `api\v1\endpoints\oracle_fusion_endpoints.py:443`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
List load executions with filters.
**Query Parameters:**
- **endpoint_id**: Filter by endpoint
- **project_id**: Filter by project
- **status**: Filter by execution status
- **skip**: Pagination offset
- **limit**: Maximum results
**Returns:**
- List of load executions
```

**Source:** `api\v1\endpoints\oracle_fusion_endpoints.py:473`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get record-level load details.
**Parameters:**
- **execution_id**: UUID of the load execution
- **skip**: Pagination offset
- **limit**: Maximum results
**Returns:**
- List of individual record load results
```

**Source:** `api\v1\endpoints\oracle_fusion_endpoints.py:512`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
List validation issues.
**Query Parameters:**
- **endpoint_id**: Filter by endpoint
- **severity**: Filter by severity (ERROR, WARNING, INFO)
- **status**: Filter by issue status (open, resolved)
- **skip**: Pagination offset
- **limit**: Maximum results
**Returns:**
- List of validation issues
```

**Source:** `api\v1\endpoints\oracle_fusion_endpoints.py:654`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get Oracle reference data for a source record.
**Parameters:**
- **endpoint_code**: Endpoint code
- **source_record_id**: Source system record ID
**Returns:**
- Oracle IDs (Party ID, Supplier ID, etc.)
```

**Source:** `api\v1\endpoints\oracle_fusion_endpoints.py:697`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
List reference data.
**Query Parameters:**
- **endpoint_code**: Filter by endpoint
- **entity_type**: Filter by entity type
- **project_id**: Filter by project
- **skip**: Pagination offset
- **limit**: Maximum results
**Returns:**
- List of reference data entries
```

**Source:** `api\v1\endpoints\oracle_fusion_endpoints.py:733`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Health check endpoint.
**Returns:**
- Service status
```

**Source:** `api\v1\endpoints\oracle_fusion_endpoints.py:776`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Create a new Oracle Fusion endpoint configuration.
**Parameters:**
- **endpoint_code**: Unique identifier for the endpoint
- **endpoint_name**: Human-readable name
- **protocol**: REST or SOAP
- **clientdata_table_name**: Source table in ClientData DB
- **field_mappings**: Mapping configuration (v1 or v2)
**Returns:**
- Created endpoint configuration
```

**Source:** `api\v1\endpoints\oracle_fusion_endpoints.py:53`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Trigger schema extraction task.
This endpoint queues an asynchronous task to extract the schema
from an Oracle Fusion REST or SOAP endpoint.
**Parameters:**
- **endpoint_url**: Oracle Fusion endpoint URL
- **protocol**: REST or SOAP
- **endpoint_code**: Unique code for this endpoint
- **oracle_username**: Oracle credentials
- **oracle_password**: Oracle credentials
**Returns:**
- Task ID and status for tracking
**Note:** Use GET /schemas/{endpoint_code} to retrieve extracted schema
```

**Source:** `api\v1\endpoints\oracle_fusion_endpoints.py:266`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Trigger bulk data load task.
This endpoint queues an asynchronous task to load data from ClientData DB
to Oracle Fusion using the configured endpoint.
**Parameters:**
- **endpoint_code**: Endpoint to use for loading
- **execution_mode**: serial or parallel
- **thread_count**: Number of parallel threads (if parallel)
- **dataset_version_id**: Optional dataset version
- **project_id**: Optional project association
- **batch_id**: Optional batch association
**Returns:**
- Execution ID and task ID for tracking
**Note:** Use GET /loads/{execution_id} to monitor progress
```

**Source:** `api\v1\endpoints\oracle_fusion_endpoints.py:386`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Validate endpoint configuration.
Checks:
- Required fields for protocol (REST/SOAP)
- Field mappings present
- ClientData table configured
**Parameters:**
- **endpoint_id**: UUID of endpoint to validate
**Returns:**
- Validation results with any issues found
```

**Source:** `api\v1\endpoints\oracle_fusion_endpoints.py:568`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Test endpoint connectivity.
Sends a test payload to verify:
- Endpoint is reachable
- Authentication works
- Payload structure is valid
**Parameters:**
- **endpoint_id**: UUID of endpoint to test
- **test_payload**: Sample payload for testing
**Returns:**
- Task ID for async test execution
```

**Source:** `api\v1\endpoints\oracle_fusion_endpoints.py:607`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### PUT /

**Summary:** """


**Description:**

```
"""
Update endpoint configuration.
**Parameters:**
- **endpoint_id**: UUID of the endpoint to update
- **endpoint_data**: Fields to update (only provided fields will be updated)
**Returns:**
- Updated endpoint configuration
```

**Source:** `api\v1\endpoints\oracle_fusion_endpoints.py:196`


**Request Example:**

```bash
curl -X PUT "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


## Oracle Loads


### GET /

**Source:** `api\v1\endpoints\oracle_loads.py:157`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get detailed information about a load job.
```

**Source:** `api\v1\endpoints\oracle_loads.py:193`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get current status of a load job.
```

**Source:** `api\v1\endpoints\oracle_loads.py:210`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get detailed results for all records in a job.
```

**Source:** `api\v1\endpoints\oracle_loads.py:354`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get detailed error information for failed records.
```

**Source:** `api\v1\endpoints\oracle_loads.py:392`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get summary statistics for a job.
```

**Source:** `api\v1\endpoints\oracle_loads.py:437`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get all currently active (non-terminal) jobs.
```

**Source:** `api\v1\endpoints\oracle_loads.py:464`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Submit a load job to Oracle Fusion Cloud.
This endpoint:
1. Validates the configuration and template
2. Submits the payload to Oracle REST API
3. Returns job details with Oracle job ID
4. Job status can be monitored via polling endpoints
**Process Flow:**
```
Submit Payload → Oracle API → Get Job ID → Poll Status → Get Results
```
**Parameters:**
- **job_name**: Descriptive name for the job
- **oracle_api_config_id**: Oracle config to use
- **oracle_template_id**: Template used for payload generation
- **dataset_id**: Source dataset
- **payload_json**: Oracle JSON payload (generated previously)
- **auto_monitor**: Automatically monitor job after submission
**Returns:**
- Job ID
- Oracle job ID
- Initial status (usually PENDING)
- Submission timestamp
```

**Source:** `api\v1\endpoints\oracle_loads.py:41`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Submit multiple load jobs by splitting a dataset into batches.
This is useful for:
- Processing large datasets in manageable chunks
- Staying within Oracle API limits
- Parallel processing for faster loads
**Parameters:**
- **dataset_id**: Dataset to split into batches
- **oracle_api_config_id**: Oracle config to use
- **oracle_template_id**: Payload template to use
- **batch_size**: Records per batch (default: 100)
- **max_concurrent_jobs**: Maximum parallel jobs (default: 5)
- **load_mode**: INSERT, UPDATE, or UPSERT
**Returns:**
- Number of jobs created and submitted
- List of job IDs
- Any errors encountered
**Note:** Jobs are submitted sequentially. Use monitoring endpoints to track progress.
```

**Source:** `api\v1\endpoints\oracle_loads.py:105`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Monitor job until completion or timeout.
```

**Source:** `api\v1\endpoints\oracle_loads.py:249`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Cancel a running load job.
```

**Source:** `api\v1\endpoints\oracle_loads.py:295`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Retry failed records from a completed job.
```

**Source:** `api\v1\endpoints\oracle_loads.py:320`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Trigger reconciliation for successful records.
```

**Source:** `api\v1\endpoints\oracle_loads.py:479`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


## Oracle Payloads


### GET /

**Summary:** """


**Description:**

```
"""
Get a previously generated payload.
**Note:** This endpoint requires payload storage implementation.
Currently returns 501 Not Implemented.
Future implementation will:
- Store generated payloads
- Allow retrieval by ID
- Include generation metadata
- Support versioning
```

**Source:** `api\v1\endpoints\oracle_payloads.py:312`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Generate Oracle-ready JSON payload from CSV dataset.
This endpoint:
1. Loads CSV data from the specified dataset
2. Applies the specified payload template
3. Transforms CSV rows to Oracle JSON format
4. Validates data (if requested)
5. Returns the generated payload
**Process Flow:**
```
CSV Data → Template Mapping → Oracle JSON → Validation → Payload
```
**Parameters:**
- **dataset_id**: ID of the dataset containing CSV data
- **template_id**: ID of the payload template to use
- **batch_size**: Optional batch size for processing (default: all)
- **start_row**: Starting row number (default: 0)
- **end_row**: Ending row number (default: None = all rows)
- **validate_before_generate**: Validate data before generating (default: True)
**Returns:**
- Generation success/failure
- Total records processed
- Successfully generated records
- Failed records
- Generated Oracle JSON payload
- Payload size in KB
```

**Source:** `api\v1\endpoints\oracle_payloads.py:29`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Generate multiple Oracle payloads by splitting dataset into batches.
This is useful for:
- Processing large datasets
- Staying within Oracle API limits
- Parallel processing
- Managing memory usage
**Process:**
1. Dataset is split into batches of specified size
2. Each batch is processed independently
3. Generates separate payload for each batch
4. Returns all batch payloads
**Parameters:**
- **dataset_id**: ID of the dataset
- **template_id**: ID of the template
- **batch_size**: Records per batch (default: 100)
- **max_batches**: Maximum number of batches (default: None = all)
- **validate_before_generate**: Validate each batch (default: True)
**Returns:**
- Total batches generated
- Total records processed
- Success/failure counts
- List of batch payloads
- Errors (if any)
**Example Use Case:**
```

**Source:** `api\v1\endpoints\oracle_payloads.py:114`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Validate a generated Oracle payload against template rules.
This endpoint checks:
- All required fields are present
- Field values match expected data types
- Field lengths don't exceed Oracle limits
- Values are in valid value sets (if specified)
- Payload structure matches template
**Validation Levels:**
- **Basic**: Check required fields and structure
- **Strict**: Apply all Oracle field rules and constraints
**Parameters:**
- **payload**: Oracle JSON payload to validate
- **template_id**: Template ID for validation rules
- **strict_validation**: Enable strict validation (default: True)
**Returns:**
- Validation success/failure
- List of validation errors
- List of warnings
- Field-specific errors
- Missing required fields
- Invalid data types
- Field length violations
- Value set violations
**Use Cases:**
```

**Source:** `api\v1\endpoints\oracle_payloads.py:177`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Preview Oracle payload transformation without generating full payload.
This endpoint:
1. Processes a small sample of records (default: 5)
2. Shows exactly how they'll be transformed
3. Includes validation summary
4. Calculates field coverage statistics
**Use Cases:**
- Test transformation before full generation
- Verify field mappings with real data
- Check data quality
- Estimate success rates
**Parameters:**
- **dataset_id**: ID of the dataset
- **template_id**: ID of the template
- **preview_count**: Number of records to preview (1-100, default: 5)
- **include_validation**: Include validation summary (default: True)
**Returns:**
- Total records in dataset
- Number of records previewed
- Sample generated payloads
- Validation summary
- Field coverage statistics (% of records with each field populated)
**Example Response:**
```json
```

**Source:** `api\v1\endpoints\oracle_payloads.py:234`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Download a generated payload as a file.
**Note:** This endpoint requires payload storage implementation.
Currently returns 501 Not Implemented.
Future implementation will support:
- JSON format
- XML format (if Oracle supports)
- Include metadata
- Compression options
```

**Source:** `api\v1\endpoints\oracle_payloads.py:339`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


## Oracle Templates


### DELETE /

**Summary:** """


**Description:**

```
"""
Delete an Oracle payload template.
**Warning:** This cannot be undone. Templates used in load jobs
will lose their reference.
```

**Source:** `api\v1\endpoints\oracle_templates.py:172`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Source:** `api\v1\endpoints\oracle_templates.py:80`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get a specific Oracle payload template.
Returns complete template details including:
- Payload structure
- Field mappings
- Validation rules
- Default values
- API version compatibility
```

**Source:** `api\v1\endpoints\oracle_templates.py:122`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get all active Oracle payload templates for a specific entity type.
**Use Cases:**
- Find all Supplier templates
- Select template for data transformation
- Compare templates between Oracle versions
**Parameters:**
- **entity_type**: Entity type (SUPPLIER, CUSTOMER, ITEM, etc.)
- **oracle_cloud_version**: Optional version filter (23B, 24A, etc.)
**Returns:** List of active templates matching criteria
```

**Source:** `api\v1\endpoints\oracle_templates.py:294`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Create a new Oracle payload template.
A template defines how to transform CSV data into Oracle-ready JSON payloads.
**Key Components:**
- **payload_template**: JSON structure with ${variable} placeholders
- **field_mappings**: Maps CSV columns to Oracle JSON paths
- **required_fields**: List of mandatory CSV columns
- **optional_fields**: List of optional CSV columns
- **default_values**: Default values for missing fields
- **validation_rules**: Oracle-specific validation rules
**Example:**
```json
{
"template_name": "Supplier with Sites",
"payload_template": {
"Supplier": "${supplier_name}",
"TaxpayerId": "${tax_id}",
"SupplierSites": [{
"SupplierSiteName": "${site_name}",
"SupplierAddress": {
"City": "${city}"
}
}]
},
"field_mappings": {
"supplier_name": "Supplier",
"tax_id": "TaxpayerId",
```

**Source:** `api\v1\endpoints\oracle_templates.py:30`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Validate an Oracle payload template against sample data.
This endpoint checks:
- All required fields are present in sample data
- Field values match expected data types
- Field lengths don't exceed Oracle limits
- Values are in valid value sets
- Template can successfully generate a payload
**Use Cases:**
- Test template before using in production
- Validate CSV data structure
- Debug field mapping issues
**Parameters:**
- **sample_data**: Sample CSV row data (dict of column:value)
- **validate_oracle_rules**: Apply Oracle field validation rules
**Returns:**
- Validation success/failure
- List of validation errors
- List of warnings
- Missing required fields
- Generated payload (if validation passed)
```

**Source:** `api\v1\endpoints\oracle_templates.py:196`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Preview Oracle payload generation with sample data.
This endpoint:
1. Takes multiple sample CSV rows
2. Transforms each row using the template
3. Returns generated Oracle JSON payloads
4. Includes validation summary (if requested)
**Use Cases:**
- Test template transformation logic
- Verify field mappings
- Preview payload structure before bulk generation
- Debug data transformation issues
**Parameters:**
- **sample_data**: List of sample CSV rows (max 10 rows)
- **include_validation**: Include validation summary in response
**Returns:**
- Total records processed
- Generated Oracle JSON payloads
- Validation summary (if requested)
- Transformation errors (if any)
- Warnings
**Limits:**
- Maximum 10 sample rows per request
- For larger previews, use the payload generation endpoint
```

**Source:** `api\v1\endpoints\oracle_templates.py:241`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### PUT /

**Summary:** """


**Description:**

```
"""
Update an Oracle payload template.
Only provided fields will be updated. Omitted fields remain unchanged.
**Note:** If updating payload_template or field_mappings, the template
structure will be revalidated automatically.
```

**Source:** `api\v1\endpoints\oracle_templates.py:145`


**Request Example:**

```bash
curl -X PUT "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


## Project Rules


### DELETE /

**Summary:** """


**Description:**

```
"""
Remove a project-rule association.
**Important:**
- Does not delete the rule itself
- Only removes the association
- Cannot be undone (soft delete)
- May affect project validation workflows
**Use Cases:**
- Remove obsolete rules
- Clean up rule configurations
- Restructure rule execution
```

**Source:** `api\v1\endpoints\project_rules.py:360`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Source:** `api\v1\endpoints\project_rules.py:129`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get all projects that use this rule.
**Returns:**
- Project associations using this rule
- Project-specific configurations
- Usage statistics
**Use Cases:**
- Assess rule impact
- Plan rule changes
- Identify rule dependencies
- Track rule adoption
```

**Source:** `api\v1\endpoints\project_rules.py:217`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get summary statistics for project rules.
**Metrics:**
- Total rules count
- Active vs inactive
- Mandatory vs optional
- Rules by category
- Execution order coverage
**Use Cases:**
- Dashboard displays
- Project health checks
- Rule coverage analysis
- Compliance reporting
```

**Source:** `api\v1\endpoints\project_rules.py:515`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get summary statistics for a rule's project usage.
**Metrics:**
- Total projects using rule
- Active associations
- Mandatory requirements
- Project names list
**Use Cases:**
- Rule impact analysis
- Change planning
- Adoption tracking
- Dependency mapping
```

**Source:** `api\v1\endpoints\project_rules.py:574`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Associate a rule to a project with specific configuration.
**Process:**
1. Validates project exists and is active
2. Validates rule exists and is active
3. Checks for duplicate associations
4. Creates association with configuration
5. Sets execution order
**Configuration Options:**
- execution_order: Order in which rule executes
- is_mandatory: Whether rule must pass
- configuration: Project-specific rule parameters
```

**Source:** `api\v1\endpoints\project_rules.py:33`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Associate multiple rules to a project at once.
**Features:**
- Sequential execution order assignment
- Automatic order numbering
- Skip existing associations
- Validate all rules before creation
- Atomic operation (all or nothing)
**Use Cases:**
- Initialize project with standard ruleset
- Add rule category to project
- Bulk import rule configuration
- Clone rule setup from template
```

**Source:** `api\v1\endpoints\project_rules.py:417`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### PUT /

**Summary:** """


**Description:**

```
"""
Update a project-rule association.
**Updatable Fields:**
- execution_order: Change rule execution sequence
- is_mandatory: Change mandatory requirement
- is_active: Activate/deactivate association
- configuration: Update project-specific settings
**Use Cases:**
- Reorder rule execution
- Change rule criticality
- Update rule parameters
- Temporarily disable rules
```

**Source:** `api\v1\endpoints\project_rules.py:299`


**Request Example:**

```bash
curl -X PUT "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


## Projects


### DELETE /

**Summary:** """


**Description:**

```
"""
Delete a project.
⚠️ **Warning**: This will permanently delete:
- The project
- All waves in the project
- All batches in the project
- All datasets in the project
- All related data
This action cannot be undone.
```

**Source:** `api\v1\endpoints\projects.py:193`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
List all projects with pagination and optional filtering.
- **skip**: Number of records to skip (default: 0)
- **limit**: Maximum number of records to return (default: 100, max: 1000)
- **status**: Filter by project status (ACTIVE, COMPLETED, ARCHIVED, ON_HOLD)
- **client_name**: Filter by client name (case-insensitive partial match)
```

**Source:** `api\v1\endpoints\projects.py:57`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get a project by ID.
Returns detailed project information including statistics.
```

**Source:** `api\v1\endpoints\projects.py:102`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get a project by its unique code.
```

**Source:** `api\v1\endpoints\projects.py:130`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get project statistics including wave count, dataset count, etc.
```

**Source:** `api\v1\endpoints\projects.py:220`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Create a new project.
- **project_code**: Unique project code (required)
- **project_name**: Project name (required)
- **client_name**: Client organization name (optional)
- **target_system**: Target ERP system (optional)
- **go_live_date**: Planned go-live date (optional)
```

**Source:** `api\v1\endpoints\projects.py:23`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### PUT /

**Summary:** """


**Description:**

```
"""
Update an existing project.
Only provided fields will be updated. Omitted fields remain unchanged.
```

**Source:** `api\v1\endpoints\projects.py:163`


**Request Example:**

```bash
curl -X PUT "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


## Reconciliation


### GET /

**Summary:** """


**Description:**

```
"""
List all reconciliations with optional filtering.
**Filters:**
- **load_job_id**: Show reconciliations for specific load job
- **status**: Filter by status (PENDING, IN_PROGRESS, COMPLETED, etc.)
**Returns:**
- List of reconciliations
- Total count
- Pagination info
```

**Source:** `api\v1\endpoints\reconciliations.py:104`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get detailed reconciliation information.
**Returns:**
- Complete reconciliation details
- Count comparisons
- Match percentage
- Approval status
- Execution details
```

**Source:** `api\v1\endpoints\reconciliations.py:145`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get current reconciliation status.
**Use for:**
- Monitoring reconciliation progress
- Quick status checks
- Dashboard displays
**Returns:**
- Current status
- Progress indicators
- Count summaries
- Match percentage
```

**Source:** `api\v1\endpoints\reconciliations.py:168`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get all discrepancies for a reconciliation.
**Discrepancy Types:**
- **COUNT_MISMATCH**: Source vs Oracle count differs
- **MISSING_IN_ORACLE**: Record not loaded to Oracle
- **MISSING_IN_SOURCE**: Record in Oracle but not in source
- **FIELD_VALUE_MISMATCH**: Field values don't match
**Filters:**
- **status_filter**: OPEN, INVESTIGATING, RESOLVED, etc.
- **type_filter**: Specific discrepancy type
**Returns:**
- List of discrepancies
- Source and Oracle values
- Severity levels
- Resolution status
```

**Source:** `api\v1\endpoints\reconciliations.py:328`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Generate comprehensive reconciliation report.
**Report Includes:**
- Executive summary
- Count comparisons
- Match percentage
- Discrepancy breakdown by type and severity
- Resolution status
- Approval details
- Execution timeline
**Use Cases:**
- Business reporting
- Audit documentation
- Stakeholder communication
- Quality metrics
**Returns:**
- Complete reconciliation report with all details
```

**Source:** `api\v1\endpoints\reconciliations.py:426`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get overall reconciliation statistics.
**Statistics Include:**
- Total reconciliations run
- Breakdown by status
- Approval/rejection counts
- Average match percentage
**Use Cases:**
- Dashboard metrics
- Quality trends
- Performance monitoring
- Executive reporting
**Returns:**
- Comprehensive statistics across all reconciliations
```

**Source:** `api\v1\endpoints\reconciliations.py:460`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Trigger reconciliation for a completed Oracle load job.
**Reconciliation Types:**
- **COUNT**: Compare record counts only (fastest)
- **DETAIL**: Count + check for missing records
- **FULL**: Complete field-level comparison (comprehensive)
**Process:**
1. Validates load job is completed
2. Compares source data vs Oracle data
3. Identifies discrepancies
4. Generates reconciliation report
5. Auto-approves if configured and 100% match
**Use Cases:**
- Verify all records loaded successfully
- Identify data quality issues
- Audit trail for compliance
- Business sign-off workflows
**Parameters:**
- **load_job_id**: Job to reconcile (must be COMPLETED)
- **reconciliation_type**: COUNT, DETAIL, or FULL
- **download_oracle_data**: Fetch data from Oracle for comparison
- **compare_fields**: Specific fields to compare (optional)
- **auto_approve**: Auto-approve if 100% match
**Returns:**
- Reconciliation ID for tracking
```

**Source:** `api\v1\endpoints\reconciliations.py:39`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Approve reconciliation results.
**Requirements:**
- Reconciliation must be COMPLETED
- User must have approval permissions
**Effect:**
- Marks reconciliation as APPROVED
- Records approver and timestamp
- Enables production use of loaded data
**Use Cases:**
- Business sign-off on loaded data
- Compliance approval
- Quality assurance approval
**Parameters:**
- **comments**: Optional approval notes
**Returns:**
- Approval confirmation
- Approver details
- Timestamp
```

**Source:** `api\v1\endpoints\reconciliations.py:213`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Reject reconciliation results.
**Requirements:**
- Reconciliation must be COMPLETED
- Rejection reason is mandatory
**Effect:**
- Marks reconciliation as REJECTED
- Records rejector and reason
- Triggers corrective action workflow
**Use Cases:**
- Too many discrepancies found
- Data quality issues detected
- Business rules violations
**Parameters:**
- **reason**: Rejection reason (required, min 10 chars)
**Next Steps After Rejection:**
1. Fix source data issues
2. Re-run load job
3. Trigger new reconciliation
**Returns:**
- Rejection confirmation
- Rejector details
- Rejection reason
```

**Source:** `api\v1\endpoints\reconciliations.py:266`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Resolve a discrepancy.
**Resolution Process:**
1. Investigate the discrepancy
2. Take corrective action (fix data, update rules, etc.)
3. Document resolution
4. Mark as resolved
**Parameters:**
- **resolution_notes**: Detailed explanation of resolution (required)
**Returns:**
- Resolution confirmation
- Resolver details
- Resolution timestamp
```

**Source:** `api\v1\endpoints\reconciliations.py:378`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Trigger reconciliation for multiple load jobs.
**Use Cases:**
- Reconcile entire wave of loads
- Batch processing for efficiency
- Automated reconciliation workflows
**Parameters:**
- **load_job_ids**: List of job IDs to reconcile (max 50)
- **reconciliation_type**: COUNT, DETAIL, or FULL
- **auto_approve**: Auto-approve 100% matches
**Process:**
- Validates all jobs are completed
- Triggers reconciliation for each job
- Returns success/failure details
**Returns:**
- Count of reconciliations created
- List of reconciliation IDs
- Any failed jobs with error details
```

**Source:** `api\v1\endpoints\reconciliations.py:494`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


## Reports & Analytics


### GET /

**Summary:** """


**Description:**

```
"""
Get comprehensive load statistics.
**Metrics Included:**
- Total jobs by status
- Total records (submitted, loaded, failed)
- Overall success rate
- Average job duration
**Use Cases:**
- Executive dashboards
- Performance monitoring
- Capacity planning
- Quality tracking
```

**Source:** `api\v1\endpoints\reports.py:40`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get comprehensive data quality metrics.
**Metrics Included:**
- Average match percentage
- Approval/rejection rates
- Discrepancy counts and types
- Severity distribution
**Use Cases:**
- Quality assurance
- Data governance reporting
- Continuous improvement
- Stakeholder confidence
```

**Source:** `api\v1\endpoints\reports.py:77`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get performance analytics.
**Metrics Included:**
- Average/min/max job duration
- Throughput (records/second)
- Completed job counts
**Use Cases:**
- Performance optimization
- Resource planning
- Bottleneck identification
- SLA tracking
```

**Source:** `api\v1\endpoints\reports.py:114`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get executive dashboard.
**Includes:**
- Load statistics
- Quality metrics
- Performance analytics
- Sign-off progress
- Executive summary
**Use Cases:**
- Executive reporting
- Project status reviews
- Stakeholder updates
- Go/no-go decisions
```

**Source:** `api\v1\endpoints\reports.py:195`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get detailed load history.
**Includes for Each Job:**
- Job details and status
- Record counts and success rates
- Reconciliation status and match %
- Sign-off status and stage
- Duration and timestamps
**Use Cases:**
- Historical analysis
- Audit trails
- Pattern identification
- Issue investigation
```

**Source:** `api\v1\endpoints\reports.py:229`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Get historical trends.
**Metrics:**
- success_rate: % of successfully loaded records
- throughput: Records processed per time period
- error_rate: % of failed records
**Grouping:**
- daily: Day-by-day trends
- weekly: Week-by-week trends
- monthly: Month-by-month trends
**Use Cases:**
- Trend analysis
- Predictive planning
- Quality improvement tracking
- Performance trends
```

**Source:** `api\v1\endpoints\reports.py:150`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Export load job data.
**Formats:**
- CSV: Comma-separated values for Excel
- JSON: Structured data for programmatic use
**Includes:**
- All load job details
- Record counts and success rates
- Duration and timestamps
- Project and wave context
```

**Source:** `api\v1\endpoints\reports.py:274`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Export quality metrics.
**Includes:**
- Reconciliation results
- Match percentages
- Approval/rejection status
- Discrepancy counts
```

**Source:** `api\v1\endpoints\reports.py:322`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Export discrepancies.
**Includes:**
- Discrepancy type and severity
- Source vs Oracle values
- Resolution status
- Field-level details
```

**Source:** `api\v1\endpoints\reports.py:362`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Export sign-offs.
**Includes:**
- All stages and roles
- Approval/rejection status
- Signed by and timestamps
- Prerequisites and gates
```

**Source:** `api\v1\endpoints\reports.py:392`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Generate custom report.
**Report Types:**
- **EXECUTIVE_SUMMARY**: Complete executive dashboard
- **DATA_QUALITY**: Quality metrics and discrepancies
- **PERFORMANCE_ANALYTICS**: Performance trends and metrics
- **SIGN_OFF_PROGRESS**: Approval workflow status
**Output:** Structured JSON report with all relevant metrics
```

**Source:** `api\v1\endpoints\reports.py:427`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


## Roles


### GET /

**Function:** `get_roles`

**Summary:** """


**Description:**

```
"""
Get list of roles with pagination and filters
```

**Source:** `api\v1\endpoints\roles.py:47`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Function:** `create_role`

**Summary:** """


**Description:**

```
"""
Create a new role (admin only)
```

**Source:** `api\v1\endpoints\roles.py:32`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /assignments

**Function:** `get_user_role_assignments`

**Summary:** """


**Description:**

```
"""
Get user-role assignments with filters
```

**Source:** `api\v1\endpoints\roles.py:173`


**Request Example:**

```bash
curl "http://localhost:8000/assignments"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /assignments

**Function:** `assign_role_to_user`

**Summary:** """


**Description:**

```
"""
Assign a role to a user (with optional project/wave context)
```

**Source:** `api\v1\endpoints\roles.py:158`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/assignments" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /assignments/bulk/assign

**Function:** `bulk_assign_role`

**Summary:** """


**Description:**

```
"""
Assign role to multiple users
```

**Source:** `api\v1\endpoints\roles.py:267`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/assignments/bulk/assign" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /assignments/bulk/revoke

**Function:** `bulk_revoke_role`

**Summary:** """


**Description:**

```
"""
Revoke role from multiple users
```

**Source:** `api\v1\endpoints\roles.py:285`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/assignments/bulk/revoke" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### DELETE /assignments/{assignment_id}

**Function:** `revoke_role_from_user`

**Summary:** """


**Description:**

```
"""
Revoke role from user (delete assignment)
```

**Source:** `api\v1\endpoints\roles.py:248`


**Request Example:**

```bash
curl "http://localhost:8000/assignments/{assignment_id}"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /assignments/{assignment_id}

**Function:** `get_user_role_assignment`

**Summary:** """


**Description:**

```
"""
Get user-role assignment by ID
```

**Source:** `api\v1\endpoints\roles.py:211`


**Request Example:**

```bash
curl "http://localhost:8000/assignments/{assignment_id}"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### PUT /assignments/{assignment_id}

**Function:** `update_user_role_assignment`

**Summary:** """


**Description:**

```
"""
Update user-role assignment
```

**Source:** `api\v1\endpoints\roles.py:232`


**Request Example:**

```bash
curl -X PUT "http://localhost:8000/assignments/{assignment_id}" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /code/{role_code}

**Function:** `get_role_by_code`

**Summary:** """


**Description:**

```
"""
Get role by code (e.g., PM, DC_LEAD, etc.)
```

**Source:** `api\v1\endpoints\roles.py:102`


**Request Example:**

```bash
curl "http://localhost:8000/code/{role_code}"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /raci/activity/{activity_id}

**Function:** `get_activity_raci_matrix`

**Summary:** """


**Description:**

```
"""
Get RACI matrix for a specific activity (e.g., DCV-01)
Shows which roles are R (Responsible), A (Accountable), C (Consulted), I (Informed), S (Sign-off)
```

**Source:** `api\v1\endpoints\roles.py:304`


**Request Example:**

```bash
curl "http://localhost:8000/raci/activity/{activity_id}"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /sign-off-authority/{scope}

**Function:** `get_roles_by_sign_off_scope`

**Summary:** """


**Description:**

```
"""
Get all roles that have sign-off authority for a specific scope
Scopes: project_governance, dcv_cycles, domain, technical, environment,
test_readiness, volume_acceptance, cutover, financial, hypercare_exit
```

**Source:** `api\v1\endpoints\roles.py:358`


**Request Example:**

```bash
curl "http://localhost:8000/sign-off-authority/{scope}"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /statistics/overview

**Function:** `get_role_statistics`

**Summary:** """


**Description:**

```
"""
Get role statistics
```

**Source:** `api\v1\endpoints\roles.py:340`


**Request Example:**

```bash
curl "http://localhost:8000/statistics/overview"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### DELETE /{role_id}

**Function:** `delete_role`

**Summary:** """


**Description:**

```
"""
Delete role (admin only, cannot delete system roles)
```

**Source:** `api\v1\endpoints\roles.py:139`


**Request Example:**

```bash
curl "http://localhost:8000/{role_id}"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /{role_id}

**Function:** `get_role`

**Summary:** """


**Description:**

```
"""
Get role by ID
```

**Source:** `api\v1\endpoints\roles.py:81`


**Request Example:**

```bash
curl "http://localhost:8000/{role_id}"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### PUT /{role_id}

**Function:** `update_role`

**Summary:** """


**Description:**

```
"""
Update role (admin only, limited updates for system roles)
```

**Source:** `api\v1\endpoints\roles.py:123`


**Request Example:**

```bash
curl -X PUT "http://localhost:8000/{role_id}" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /{role_id}/activities

**Function:** `get_role_activities`

**Summary:** """


**Description:**

```
"""
Get all activities for a role, grouped by RACI type
Returns: {"R": [...], "A": [...], "C": [...], "I": [...], "S": [...]}
```

**Source:** `api\v1\endpoints\roles.py:320`


**Request Example:**

```bash
curl "http://localhost:8000/{role_id}/activities"
```

**Response:**

```json
{
  "status": "success"
}
```

---


## Rule Categories


### DELETE /

**Summary:** """


**Description:**

```
"""
Delete a rule category.
By default, performs a soft delete (deactivates the category).
Use hard_delete=true for permanent deletion.
⚠️ **Warning**: Hard delete will permanently remove the category.
This action cannot be undone.
```

**Source:** `api\v1\endpoints\rule_categories.py:157`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
List all rule categories with pagination and optional filtering.
- **skip**: Number of records to skip (default: 0)
- **limit**: Maximum number of records to return (default: 100, max: 1000)
- **is_active**: Filter by active/inactive status
```

**Source:** `api\v1\endpoints\rule_categories.py:47`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get a rule category by ID.
```

**Source:** `api\v1\endpoints\rule_categories.py:75`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get a rule category by its unique code.
```

**Source:** `api\v1\endpoints\rule_categories.py:101`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get category statistics including rule counts.
```

**Source:** `api\v1\endpoints\rule_categories.py:245`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Create a new rule category.
- **category_code**: Unique category code (e.g., ADDR_VAL, DATA_QUAL)
- **category_name**: Display name for the category
- **description**: Optional description
- **parent_category_id**: Optional parent category for hierarchy
```

**Source:** `api\v1\endpoints\rule_categories.py:21`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Activate a deactivated rule category.
```

**Source:** `api\v1\endpoints\rule_categories.py:191`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Deactivate a rule category (soft delete).
```

**Source:** `api\v1\endpoints\rule_categories.py:218`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### PUT /

**Summary:** """


**Description:**

```
"""
Update an existing rule category.
Only provided fields will be updated. Omitted fields remain unchanged.
```

**Source:** `api\v1\endpoints\rule_categories.py:127`


**Request Example:**

```bash
curl -X PUT "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


## Rule Executions


### GET /

**Source:** `api\v1\endpoints\rule_executions.py:192`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get detailed execution information including:
- Execution metadata
- Rule and dataset information
- Execution statistics
- Result summary
```

**Source:** `api\v1\endpoints\rule_executions.py:265`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get execution history for a specific rule.
**Use Cases:**
- Monitor rule performance
- Analyze rule effectiveness
- Debug rule issues
- Track rule usage
```

**Source:** `api\v1\endpoints\rule_executions.py:310`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get execution history for a specific dataset.
**Use Cases:**
- Track dataset quality checks
- Monitor validation history
- Analyze dataset processing
- Debug dataset issues
```

**Source:** `api\v1\endpoints\rule_executions.py:380`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get detailed record-level execution results.
**Returns:**
- Record-by-record processing results
- Field-level changes
- Validation messages
- Pass/fail status per record
**Use Cases:**
- Debug rule behavior
- Analyze validation failures
- Review transformation results
- Generate audit reports
```

**Source:** `api\v1\endpoints\rule_executions.py:519`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get execution statistics and metrics.
**Metrics:**
- Total executions
- Success/failure rates
- Average duration
- Records processed
- Performance trends
**Filters:**
- By rule
- By dataset
- By time period
```

**Source:** `api\v1\endpoints\rule_executions.py:596`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Execute a rule and return the execution record.
**Process:**
1. Validates rule exists and is active
2. Validates dataset if provided
3. Creates execution record
4. Triggers async execution worker (if enabled)
5. Returns execution tracking record
**Status Flow:**
- pending → running → completed/failed
```

**Source:** `api\v1\endpoints\rule_executions.py:36`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Execute multiple rules in batch mode.
**Features:**
- Sequential or parallel execution
- Shared execution context
- Atomic batch tracking
- Individual execution records per rule
**Use Cases:**
- Apply multiple validation rules
- Run transformation pipeline
- Execute ruleset against dataset
```

**Source:** `api\v1\endpoints\rule_executions.py:115`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Retry a failed execution.
**Features:**
- Reuse original execution context
- Modify context for retry
- Reset context to defaults
- Create new execution record
- Link to original execution
**Requirements:**
- Original execution must be in 'failed' status
```

**Source:** `api\v1\endpoints\rule_executions.py:450`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


## Rule Scopes


### DELETE /

**Summary:** """


**Description:**

```
"""
Delete a rule scope.
By default, performs a soft delete (deactivates the scope).
Use hard_delete=true for permanent deletion.
⚠️ **Warning**: Hard delete will permanently remove the scope.
This action cannot be undone.
```

**Source:** `api\v1\endpoints\rule_scopes.py:187`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
List all rule scopes with pagination and optional filtering.
- **skip**: Number of records to skip (default: 0)
- **limit**: Maximum number of records to return (default: 100, max: 1000)
- **is_active**: Filter by active/inactive status
- **scope_type**: Filter by type (GLOBAL, COUNTRY, REGION, OPCO)
- **country_code**: Filter by country code
```

**Source:** `api\v1\endpoints\rule_scopes.py:48`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get a rule scope by ID.
```

**Source:** `api\v1\endpoints\rule_scopes.py:82`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get a rule scope by its unique code.
```

**Source:** `api\v1\endpoints\rule_scopes.py:108`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get all applicable scopes for a country.
Returns GLOBAL scope + country-specific scopes.
Example: For "US", returns GLOBAL scope + US scope.
```

**Source:** `api\v1\endpoints\rule_scopes.py:134`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get scope statistics including rule counts.
```

**Source:** `api\v1\endpoints\rule_scopes.py:275`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Create a new rule scope.
- **scope_code**: Unique scope code (e.g., GLOBAL, US, EMEA, OPCO_123)
- **scope_type**: Type of scope (GLOBAL, COUNTRY, REGION, OPCO)
- **country_code**: Required for COUNTRY type
- **region_code**: Optional for REGION type
- **opco_code**: Optional for OPCO type
```

**Source:** `api\v1\endpoints\rule_scopes.py:21`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Activate a deactivated rule scope.
```

**Source:** `api\v1\endpoints\rule_scopes.py:221`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Deactivate a rule scope (soft delete).
```

**Source:** `api\v1\endpoints\rule_scopes.py:248`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### PUT /

**Summary:** """


**Description:**

```
"""
Update an existing rule scope.
Only provided fields will be updated. Omitted fields remain unchanged.
```

**Source:** `api\v1\endpoints\rule_scopes.py:157`


**Request Example:**

```bash
curl -X PUT "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


## Rule Simulator


### GET /

**Summary:** """


**Description:**

```
"""
Generate sample test scenarios for a rule.
**Use Cases:**
- Get example inputs/outputs
- Generate test cases automatically
- Understand rule behavior
- Create documentation examples
**Response:**
- Multiple test scenarios
- Input data examples
- Expected output
- Explanations
**Scenario Types:**
- **Success scenarios**: Valid inputs that pass
- **Failure scenarios**: Invalid inputs that fail
- **Edge cases**: Boundary conditions
- **No-match scenarios**: Inputs that don't change
```

**Source:** `api\v1\endpoints\rule_simulator.py:261`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Health check endpoint for rule simulator service.
```

**Source:** `api\v1\endpoints\rule_simulator.py:311`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Simulate execution of a single rule against sample data.
**Use Cases:**
- Test a rule before deploying to production
- Preview transformations on sample data
- Debug rule logic
- Validate rule behavior
**Request Body:**
- **sample_data**: Dictionary with sample record
- **field_name**: Optional specific field to transform
**Response:**
- Original and transformed data
- Step-by-step transformation
- Execution time
- Success/failure status
**Example:**
```json
{
"sample_data": {"address": "123  Main   Street"},
"field_name": "address"
}
```
```

**Source:** `api\v1\endpoints\rule_simulator.py:26`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Simulate execution of multiple rules in sequence.
**Use Cases:**
- Test rule execution order
- Validate rule chains
- Preview multi-step transformations
- Check for rule interactions
**Request Body:**
- **rule_ids**: List of rule IDs in execution order
- **sample_data**: Sample record to transform
- **stop_on_error**: Stop if a rule fails (default: false)
**Response:**
- Original and final data
- Individual rule results
- Success/failure counts
- Execution timeline
**Example:**
```json
{
"rule_ids": ["uuid1", "uuid2", "uuid3"],
"sample_data": {"address": "123  Main Street", "city": "boston"},
"stop_on_error": false
}
```
```

**Source:** `api\v1\endpoints\rule_simulator.py:84`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Validate a rule definition before creating/updating.
**Use Cases:**
- Pre-validate rule syntax before saving
- Check for common errors
- Get validation suggestions
- Ensure rule correctness
**Supported Rule Types:**
- REGEX: Pattern and replacement validation
- VALIDATION: Required fields check
- FUNCTION: Function name validation
- SQL: Query syntax validation
- PYTHON: Code structure validation
- LOOKUP: Lookup table validation
- API: Endpoint validation
**Request Body:**
```json
{
"rule_type": "REGEX",
"rule_definition": {
"pattern": "\\\\s+",
"replacement": " "
}
}
```
**Response:**
```

**Source:** `api\v1\endpoints\rule_simulator.py:142`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Detect conflicts between multiple rules.
**Use Cases:**
- Find contradicting rules
- Identify redundant rules
- Check for order dependencies
- Validate ruleset integrity
**Conflict Types:**
- **CONTRADICTORY**: Rules that undo each other (e.g., upper + lower)
- **REDUNDANT**: Duplicate or overlapping rules
- **ORDER_DEPENDENT**: Rules sensitive to execution order
**Severity Levels:**
- **HIGH**: Critical conflicts requiring immediate attention
- **MEDIUM**: Potential issues worth reviewing
- **LOW**: Minor optimizations
**Request Body:**
```json
{
"rule_ids": ["uuid1", "uuid2"],
"sample_data": {"field": "test"}
}
```
**Response:**
- Total rules checked
- Number of conflicts found
```

**Source:** `api\v1\endpoints\rule_simulator.py:199`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


## Rules


### DELETE /

**Summary:** """


**Description:**

```
"""
Delete a rule.
By default, performs a soft delete (sets status to INACTIVE).
Use hard_delete=true for permanent deletion.
⚠️ **Warning**: Hard delete will permanently remove the rule.
This action cannot be undone.
```

**Source:** `api\v1\endpoints\rules.py:182`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Source:** `api\v1\endpoints\rules.py:52`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get a rule by ID.
```

**Source:** `api\v1\endpoints\rules.py:100`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get a rule by its unique code.
```

**Source:** `api\v1\endpoints\rules.py:126`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get all rules in a specific category.
```

**Source:** `api\v1\endpoints\rules.py:364`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get all rules in a specific scope.
```

**Source:** `api\v1\endpoints\rules.py:384`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get overall rules statistics.
Returns counts by:
- Status (ACTIVE, INACTIVE, DRAFT)
- Type (REGEX, VALIDATION, FUNCTION, etc.)
- Category
- Scope
```

**Source:** `api\v1\endpoints\rules.py:404`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Create a new rule.
- **rule_code**: Unique rule code (e.g., ADDR-001, VAL-002)
- **rule_type**: Type (REGEX, VALIDATION, FUNCTION, SQL, PYTHON, LOOKUP, API, COMPOSITE)
- **rule_definition**: Type-specific configuration (JSON)
- **category_id**: Category assignment
- **scope_id**: Scope assignment
- **priority**: Execution priority (lower = higher priority)
- **execution_order**: Order within priority group
```

**Source:** `api\v1\endpoints\rules.py:23`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Activate a rule.
```

**Source:** `api\v1\endpoints\rules.py:216`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Deactivate a rule.
```

**Source:** `api\v1\endpoints\rules.py:243`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Clone an existing rule.
Creates a copy of the rule with a new rule code.
```

**Source:** `api\v1\endpoints\rules.py:270`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Bulk import multiple rules.
- Validates all rules before importing
- Returns success/failure counts and details
- Supports skip_duplicates option
```

**Source:** `api\v1\endpoints\rules.py:309`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Bulk delete multiple rules.
Returns count of deleted rules.
```

**Source:** `api\v1\endpoints\rules.py:338`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### PUT /

**Summary:** """


**Description:**

```
"""
Update an existing rule.
Only provided fields will be updated. Omitted fields remain unchanged.
```

**Source:** `api\v1\endpoints\rules.py:152`


**Request Example:**

```bash
curl -X PUT "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


## Sign-offs & Approvals


### GET /

**Source:** `api\v1\endpoints\sign_offs.py:88`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get detailed sign-off information.
**Includes:**
- Complete sign-off details
- Approval/rejection information
- Evidence and metrics
- Prerequisites status
- Gating information
```

**Source:** `api\v1\endpoints\sign_offs.py:139`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get pending sign-offs.
**Use Cases:**
- User's pending action items
- Project pending approvals
- Wave-specific pending items
- Role-based task list
**Returns:**
- All sign-offs in PENDING status
- Ordered by creation date
- Filtered by role if specified
```

**Source:** `api\v1\endpoints\sign_offs.py:162`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Check stage gate status.
**Stage Gates:**
- DATA_MAPPING → LOAD_PREPARATION
- LOAD_PREPARATION → SAMPLE_LOAD
- SAMPLE_LOAD → FULL_LOAD (blocked until sample approved)
- FULL_LOAD → POST_LOAD_VALIDATION
- POST_LOAD_VALIDATION → PRODUCTION_RELEASE
**Returns:**
- can_proceed: Boolean gate status
- blockers: List of missing prerequisites
- required_roles: Roles needed for this stage
- min_approvals: Minimum approvals required
**Use Cases:**
- Pre-flight checks before stage transition
- UI button enable/disable logic
- Workflow automation decisions
- User guidance on next steps
```

**Source:** `api\v1\endpoints\sign_offs.py:303`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get progress through all stages.
**For Each Stage:**
- Required approvals count
- Current approval status
- Approved/rejected/pending counts
- Stage completion status
- Required roles list
**Use Cases:**
- Project status dashboard
- Progress visualization
- Bottleneck identification
- Planning and forecasting
**Returns:**
- Complete stage-by-stage breakdown
- Overall project approval status
```

**Source:** `api\v1\endpoints\sign_offs.py:345`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Create a sign-off request.
**Workflow Stages:**
1. **DATA_MAPPING**: Data mapping completed and validated
2. **LOAD_PREPARATION**: Load templates and data prepared
3. **SAMPLE_LOAD**: Sample data (5-10 rows) loaded successfully
4. **FULL_LOAD**: Full production data load
5. **POST_LOAD_VALIDATION**: Post-load reconciliation complete
6. **PRODUCTION_RELEASE**: Final production release approval
**Roles:**
- PROJECT_MANAGER: Overall project approval
- FUNCTIONAL_CONSULTANT: Functional validation
- BUSINESS_OWNER: Business acceptance
- DATA_STEWARD: Data quality approval
- TECHNICAL_LEAD: Technical validation
- COMPLIANCE_OFFICER: Compliance approval
**Prerequisites:**
- System automatically checks prerequisites
- Blocks creation if prerequisites not met
- Returns current prerequisite status
**Returns:**
- Sign-off record with current status
- Prerequisites met flag
- Can proceed flag (for gating)
```

**Source:** `api\v1\endpoints\sign_offs.py:31`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Approve a sign-off.
**Requirements:**
- Sign-off must be in PENDING status
- Prerequisites must be met
- Valid user credentials
**For SAMPLE_LOAD Stage:**
- Must provide metrics
- metrics.records_tested must be ≤10
- metrics.success_rate recommended
**Effect:**
- Marks sign-off as APPROVED
- Records approver and timestamp
- Updates gating logic
- May unblock next stage
**Evidence:**
- Attach screenshots, documents
- Link to test results
- Reference reconciliation reports
**Returns:**
- Updated sign-off
- can_proceed flag indicates if stage is complete
```

**Source:** `api\v1\endpoints\sign_offs.py:207`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Reject a sign-off.
**Requirements:**
- Sign-off must be in PENDING status
- Rejection reason mandatory (min 10 chars)
**Effect:**
- Marks sign-off as REJECTED
- Blocks progression to next stage
- Triggers corrective action workflow
**Next Steps:**
- Resolve issues identified
- Create new sign-off request
- Re-validate prerequisites
**Returns:**
- Updated sign-off with rejection details
- can_proceed will be False
```

**Source:** `api\v1\endpoints\sign_offs.py:257`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Batch create sign-offs.
**Use Cases:**
- Initialize project approval workflow
- Set up wave-specific approvals
- Bulk sign-off creation
**Process:**
- Creates sign-offs for all specified stages
- Creates for all required roles per stage
- Validates prerequisites
- Returns success/failure per stage
**Returns:**
- Count of successfully created sign-offs
- List of sign-off IDs
- List of failed creations with reasons
```

**Source:** `api\v1\endpoints\sign_offs.py:389`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


## Users


### GET /

**Function:** `get_users`

**Summary:** """


**Description:**

```
"""
Get list of users with pagination and filters
```

**Source:** `api\v1\endpoints\users.py:117`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Function:** `create_user`

**Summary:** """


**Description:**

```
"""
Create a new user (admin only)
```

**Source:** `api\v1\endpoints\users.py:102`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /bulk/activate

**Function:** `bulk_activate_users`

**Summary:** """


**Description:**

```
"""
Activate multiple users (admin only)
```

**Source:** `api\v1\endpoints\users.py:335`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/bulk/activate" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /bulk/deactivate

**Function:** `bulk_deactivate_users`

**Summary:** """


**Description:**

```
"""
Deactivate multiple users (admin only)
```

**Source:** `api\v1\endpoints\users.py:350`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/bulk/deactivate" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /check-permission

**Function:** `check_permission`

**Summary:** """


**Description:**

```
"""
Check if a user has specific permission
```

**Source:** `api\v1\endpoints\users.py:298`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/check-permission" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /login

**Function:** `login`

**Summary:** """


**Description:**

```
"""
Authenticate user and return JWT token
```

**Source:** `api\v1\endpoints\users.py:33`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/login" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /logout

**Function:** `logout`

**Summary:** """


**Description:**

```
"""
Logout current user (client should discard token)
```

**Source:** `api\v1\endpoints\users.py:70`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/logout" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /me

**Function:** `get_current_user_profile`

**Summary:** """


**Description:**

```
"""
Get current user's profile with roles and permissions
```

**Source:** `api\v1\endpoints\users.py:78`


**Request Example:**

```bash
curl "http://localhost:8000/me"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /statistics/overview

**Function:** `get_user_statistics`

**Summary:** """


**Description:**

```
"""
Get user statistics (admin only)
```

**Source:** `api\v1\endpoints\users.py:317`


**Request Example:**

```bash
curl "http://localhost:8000/statistics/overview"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### DELETE /{user_id}

**Function:** `delete_user`

**Summary:** """


**Description:**

```
"""
Delete user (soft delete - deactivate) (admin only)
```

**Source:** `api\v1\endpoints\users.py:209`


**Request Example:**

```bash
curl "http://localhost:8000/{user_id}"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /{user_id}

**Function:** `get_user`

**Summary:** """


**Description:**

```
"""
Get user by ID
```

**Source:** `api\v1\endpoints\users.py:151`


**Request Example:**

```bash
curl "http://localhost:8000/{user_id}"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### PUT /{user_id}

**Function:** `update_user`

**Summary:** """


**Description:**

```
"""
Update user
```

**Source:** `api\v1\endpoints\users.py:193`


**Request Example:**

```bash
curl -X PUT "http://localhost:8000/{user_id}" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /{user_id}/activate

**Function:** `activate_user`

**Summary:** """


**Description:**

```
"""
Activate user (admin only)
```

**Source:** `api\v1\endpoints\users.py:255`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/{user_id}/activate" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /{user_id}/change-password

**Function:** `change_password`

**Summary:** """


**Description:**

```
"""
Change user password (users can only change their own password)
```

**Source:** `api\v1\endpoints\users.py:228`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/{user_id}/change-password" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /{user_id}/deactivate

**Function:** `deactivate_user`

**Summary:** """


**Description:**

```
"""
Deactivate user (admin only)
```

**Source:** `api\v1\endpoints\users.py:279`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/{user_id}/deactivate" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /{user_id}/profile

**Function:** `get_user_profile`

**Summary:** """


**Description:**

```
"""
Get user profile with roles and permissions
```

**Source:** `api\v1\endpoints\users.py:172`


**Request Example:**

```bash
curl "http://localhost:8000/{user_id}/profile"
```

**Response:**

```json
{
  "status": "success"
}
```

---


## Waves


### DELETE /

**Summary:** """


**Description:**

```
"""
Delete a wave.
⚠️ **Warning**: This will permanently delete:
- The wave
- All batches in the wave
- All datasets in the wave
- All related data
This action cannot be undone.
```

**Source:** `api\v1\endpoints\waves.py:193`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
List all waves with pagination and optional filtering.
- **skip**: Number of records to skip (default: 0)
- **limit**: Maximum number of records to return (default: 100, max: 1000)
- **project_id**: Filter by project ID
- **status**: Filter by wave status (PLANNED, IN_PROGRESS, COMPLETED, CANCELLED)
```

**Source:** `api\v1\endpoints\waves.py:56`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get a wave by ID.
Returns detailed wave information including statistics.
```

**Source:** `api\v1\endpoints\waves.py:101`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get a wave by its unique code within a project.
```

**Source:** `api\v1\endpoints\waves.py:129`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### GET /

**Summary:** """


**Description:**

```
"""
Get wave statistics including batch count, dataset count, etc.
```

**Source:** `api\v1\endpoints\waves.py:219`


**Request Example:**

```bash
curl "http://localhost:8000/"
```

**Response:**

```json
{
  "status": "success"
}
```

---


### POST /

**Summary:** """


**Description:**

```
"""
Create a new wave.
- **wave_code**: Unique wave code within project (required)
- **wave_name**: Wave name (required)
- **project_id**: Parent project ID (required)
- **cutoff_date**: Data cutoff date (optional)
- **target_load_date**: Target load date (optional)
```

**Source:** `api\v1\endpoints\waves.py:22`


**Request Example:**

```bash
curl -X POST "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---


### PUT /

**Summary:** """


**Description:**

```
"""
Update an existing wave.
Only provided fields will be updated. Omitted fields remain unchanged.
```

**Source:** `api\v1\endpoints\waves.py:163`


**Request Example:**

```bash
curl -X PUT "http://localhost:8000/" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "value"
  }'
```

**Response:**

```json
{
  "status": "success"
}
```

---
