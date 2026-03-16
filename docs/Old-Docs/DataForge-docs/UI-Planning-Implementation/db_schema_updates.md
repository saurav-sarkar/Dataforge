# DataForge AI - Database Schema Updates for UI Support

## 📝 Purpose
This document identifies required database schema changes to support the UI implementation.

---

## ✅ Current Tables (Already Implemented)

- `projects`
- `waves`
- `operating_companies`
- `batches`
- `datasets`
- `issues`
- `decisions`
- `comments`
- `sign_offs`
- `audit_logs`

---

## 🆕 New Tables Required

### 1. `jobs` Table

**Purpose:** Track all asynchronous job executions (loads, validations, reconciliations)

```sql
CREATE TABLE jobs (
    id SERIAL PRIMARY KEY,
    job_type VARCHAR(50) NOT NULL, -- 'SAMPLE_LOAD', 'FULL_LOAD', 'VALIDATION', 'RECONCILIATION'
    status VARCHAR(20) NOT NULL DEFAULT 'PENDING', -- 'PENDING', 'RUNNING', 'COMPLETED', 'FAILED', 'CANCELLED'
    progress INTEGER DEFAULT 0, -- 0-100
    
    -- Relationships
    project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    wave_id INTEGER REFERENCES waves(id) ON DELETE SET NULL,
    batch_id INTEGER REFERENCES batches(id) ON DELETE SET NULL,
    dataset_id INTEGER REFERENCES datasets(id) ON DELETE SET NULL,
    
    -- Execution details
    started_at TIMESTAMP WITH TIME ZONE,
    completed_at TIMESTAMP WITH TIME ZONE,
    duration_seconds INTEGER,
    
    -- Results
    records_processed INTEGER DEFAULT 0,
    records_failed INTEGER DEFAULT 0,
    error_message TEXT,
    result_summary JSONB,
    
    -- Metadata
    parameters JSONB, -- Job-specific parameters
    metadata JSONB,
    
    -- Audit
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    created_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_jobs_project_id ON jobs(project_id);
CREATE INDEX idx_jobs_status ON jobs(status);
CREATE INDEX idx_jobs_created_at ON jobs(created_at DESC);
```

### 2. `job_logs` Table

**Purpose:** Store detailed logs for WebSocket streaming

```sql
CREATE TABLE job_logs (
    id BIGSERIAL PRIMARY KEY,
    job_id INTEGER NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    level VARCHAR(20) NOT NULL, -- 'DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'
    message TEXT NOT NULL,
    context JSONB,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_job_logs_job_id ON job_logs(job_id);
CREATE INDEX idx_job_logs_timestamp ON job_logs(timestamp DESC);
CREATE INDEX idx_job_logs_level ON job_logs(level);
```

### 3. `data_mappings` Table

**Purpose:** Store source-to-target field mappings

```sql
CREATE TABLE data_mappings (
    id SERIAL PRIMARY KEY,
    
    -- Relationships
    dataset_id INTEGER NOT NULL REFERENCES datasets(id) ON DELETE CASCADE,
    project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    
    -- Mapping details
    source_field VARCHAR(255) NOT NULL,
    source_data_type VARCHAR(50),
    target_field VARCHAR(255) NOT NULL,
    target_data_type VARCHAR(50),
    
    -- Transformation
    transformation_rule TEXT, -- SQL, Python, or rule ID
    transformation_type VARCHAR(50), -- 'DIRECT', 'CALCULATED', 'LOOKUP', 'DERIVED'
    
    -- Validation
    validation_status VARCHAR(20) DEFAULT 'UNKNOWN', -- 'VALID', 'INVALID', 'WARNING'
    validation_message TEXT,
    
    -- Approval
    is_approved BOOLEAN DEFAULT FALSE,
    approved_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
    approved_at TIMESTAMP WITH TIME ZONE,
    
    -- Metadata
    metadata JSONB,
    
    -- Audit
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    created_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
    
    CONSTRAINT unique_dataset_source_target UNIQUE(dataset_id, source_field, target_field)
);

CREATE INDEX idx_data_mappings_dataset_id ON data_mappings(dataset_id);
CREATE INDEX idx_data_mappings_project_id ON data_mappings(project_id);
CREATE INDEX idx_data_mappings_validation_status ON data_mappings(validation_status);
```

### 4. `reconciliation_results` Table

**Purpose:** Store reconciliation comparison results

```sql
CREATE TABLE reconciliation_results (
    id SERIAL PRIMARY KEY,
    
    -- Relationships
    job_id INTEGER NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    dataset_id INTEGER NOT NULL REFERENCES datasets(id) ON DELETE CASCADE,
    
    -- Reconciliation type
    reconciliation_type VARCHAR(50) NOT NULL, -- 'COUNT', 'ATTRIBUTE', 'VARIANCE'
    
    -- Comparison
    source_count INTEGER,
    target_count INTEGER,
    matched_count INTEGER,
    unmatched_count INTEGER,
    variance_count INTEGER,
    
    -- Attribute-level (for ATTRIBUTE type)
    attribute_name VARCHAR(255),
    source_value TEXT,
    target_value TEXT,
    variance_type VARCHAR(50), -- 'MISSING', 'EXTRA', 'MISMATCH'
    
    -- Status
    status VARCHAR(20) DEFAULT 'PENDING', -- 'PENDING', 'MATCHED', 'VARIANCE', 'FAILED'
    
    -- Metadata
    metadata JSONB,
    
    -- Audit
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_reconciliation_job_id ON reconciliation_results(job_id);
CREATE INDEX idx_reconciliation_dataset_id ON reconciliation_results(dataset_id);
CREATE INDEX idx_reconciliation_status ON reconciliation_results(status);
```

### 5. `sign_off_evidence` Table

**Purpose:** Track evidence attachments for sign-offs

```sql
CREATE TABLE sign_off_evidence (
    id SERIAL PRIMARY KEY,
    
    sign_off_id INTEGER NOT NULL REFERENCES sign_offs(id) ON DELETE CASCADE,
    
    -- Evidence details
    evidence_type VARCHAR(50) NOT NULL, -- 'FILE', 'SCREENSHOT', 'REPORT', 'METRIC'
    file_path VARCHAR(500),
    file_name VARCHAR(255),
    file_size INTEGER,
    mime_type VARCHAR(100),
    
    -- Content
    description TEXT,
    content JSONB, -- For structured evidence (e.g., metrics)
    
    -- Metadata
    metadata JSONB,
    
    -- Audit
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    created_by INTEGER REFERENCES users(id) ON DELETE SET NULL
);

CREATE INDEX idx_sign_off_evidence_sign_off_id ON sign_off_evidence(sign_off_id);
```

### 6. `gate_definitions` Table

**Purpose:** Define gates and their prerequisites

```sql
CREATE TABLE gate_definitions (
    id SERIAL PRIMARY KEY,
    
    name VARCHAR(100) NOT NULL UNIQUE, -- 'MAPPING_APPROVAL', 'LOAD_APPROVAL'
    display_name VARCHAR(200) NOT NULL,
    description TEXT,
    
    -- Prerequisites
    required_sign_offs INTEGER DEFAULT 1,
    required_roles JSONB, -- Array of role names
    
    -- Gate logic
    prerequisite_gates JSONB, -- Array of gate names that must be completed first
    prerequisite_conditions JSONB, -- Custom conditions (e.g., {"quality_score": ">= 80"})
    
    -- Lifecycle
    lifecycle_stage VARCHAR(50), -- 'MAPPING', 'PREPARATION', 'EXECUTION', 'RECONCILIATION'
    
    -- Status
    is_active BOOLEAN DEFAULT TRUE,
    
    -- Metadata
    metadata JSONB,
    
    -- Audit
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
```

### 7. `project_gates` Table

**Purpose:** Track gate status per project

```sql
CREATE TABLE project_gates (
    id SERIAL PRIMARY KEY,
    
    project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    gate_definition_id INTEGER NOT NULL REFERENCES gate_definitions(id) ON DELETE CASCADE,
    
    -- Status
    status VARCHAR(20) DEFAULT 'CLOSED', -- 'OPEN', 'CLOSED', 'CONDITIONAL'
    blocked_by TEXT[], -- Array of reasons why gate is blocked
    
    -- Opened
    opened_at TIMESTAMP WITH TIME ZONE,
    opened_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
    
    -- Closed
    closed_at TIMESTAMP WITH TIME ZONE,
    closed_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
    closed_reason TEXT,
    
    -- Metadata
    metadata JSONB,
    
    -- Audit
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    CONSTRAINT unique_project_gate UNIQUE(project_id, gate_definition_id)
);

CREATE INDEX idx_project_gates_project_id ON project_gates(project_id);
CREATE INDEX idx_project_gates_status ON project_gates(status);
```

---

## 🔄 Updates to Existing Tables

### `datasets` Table
**Add columns:**
```sql
ALTER TABLE datasets ADD COLUMN quality_status VARCHAR(20) DEFAULT 'UNKNOWN';
ALTER TABLE datasets ADD COLUMN quality_score INTEGER; -- 0-100
ALTER TABLE datasets ADD COLUMN is_latest BOOLEAN DEFAULT TRUE;
ALTER TABLE datasets ADD COLUMN version INTEGER DEFAULT 1;
```

### `sign_offs` Table
**Add columns:**
```sql
ALTER TABLE sign_offs ADD COLUMN gate VARCHAR(100); -- Link to gate_definitions
ALTER TABLE sign_offs ADD COLUMN rejection_reason TEXT;
ALTER TABLE sign_offs ADD COLUMN evidence_references TEXT[]; -- Array of file paths
```

### `audit_logs` Table
**Add columns for UI action tracking:**
```sql
ALTER TABLE audit_logs ADD COLUMN ui_action VARCHAR(100); -- e.g., 'LOGIN', 'PROJECT_CREATE'
ALTER TABLE audit_logs ADD COLUMN session_id VARCHAR(255);
ALTER TABLE audit_logs ADD COLUMN ip_address INET;
```

---

## 📊 Seed Data Required

### 1. Default Gate Definitions
```sql
INSERT INTO gate_definitions (name, display_name, description, lifecycle_stage, required_roles) VALUES
('MAPPING_APPROVAL', 'Mapping Approval', 'Approve data mappings before load preparation', 'MAPPING', '["Data Steward", "Functional Owner"]'),
('LOAD_PREPARATION_APPROVAL', 'Load Preparation Approval', 'Approve prepared data before execution', 'PREPARATION', '["Data Steward", "Technical Lead"]'),
('SAMPLE_LOAD_APPROVAL', 'Sample Load Approval', 'Approve sample load results', 'EXECUTION', '["Functional Owner"]'),
('RECONCILIATION_APPROVAL', 'Reconciliation Approval', 'Approve reconciliation results', 'RECONCILIATION', '["Functional Owner", "Auditor"]'),
('GO_LIVE_APPROVAL', 'Go-Live Approval', 'Final approval for production deployment', 'RECONCILIATION', '["Business Owner", "Program Manager"]');
```

---

## 🔧 Migration Strategy

### Phase 1: Core Job Infrastructure (Week 1)
- Create `jobs` table
- Create `job_logs` table
- Update `datasets` table

### Phase 2: Mapping & Reconciliation (Week 2)
- Create `data_mappings` table
- Create `reconciliation_results` table

### Phase 3: Sign-offs & Gates (Week 2)
- Create `sign_off_evidence` table
- Create `gate_definitions` table
- Create `project_gates` table
- Update `sign_offs` table
- Seed default gates

### Phase 4: Audit Enhancement (Week 3)
- Update `audit_logs` table

---

## ✅ Validation Checklist

- [ ] All foreign key relationships defined
- [ ] All indexes created for performance
- [ ] Cascade delete rules configured
- [ ] Default values set appropriately
- [ ] JSONB columns used for flexible metadata
- [ ] Timestamp columns use TIME ZONE
- [ ] Audit columns (created_at, updated_at, created_by) present
- [ ] Seed data inserted
- [ ] Migration tested on clean database
- [ ] Rollback migration tested

---

**Document Status:** 🟡 READY FOR IMPLEMENTATION
