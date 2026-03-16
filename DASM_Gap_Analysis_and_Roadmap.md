# DataForge AI - DASM Module Gap Analysis & Implementation Roadmap

## Executive Summary

The DASM (Data Acquisition & Structuring Module) documentation provides a solid foundation with clear business requirements, database schema, and high-level design. However, several critical gaps exist that must be addressed before implementation can begin.

**Status:** 📊 Design 70% Complete | Implementation 0% Complete

---

## ✅ STRENGTHS (What's Well-Defined)

### 1. **Clear Business Purpose**
- Well-articulated problem statement (spreadsheet chaos, poor governance)
- Defined scope boundaries (structure normalization, not semantic enrichment)
- Clear success metrics (>98% load success, <2% defects)

### 2. **Solid Data Architecture**
- Dual database strategy (Platform DB + Client Data DB)
- Comprehensive schema design with proper indexing
- Version immutability and lineage tracking
- Row-level exception handling via scope mechanisms

### 3. **Governance Framework**
- Integration with Issue/Decision registry
- Transform templates for reusable decisions
- Readiness checks and stage gating
- Audit trail via versioning

### 4. **Operational Clarity**
- Well-defined transform operations (RENAME, SPLIT, MERGE, etc.)
- Support for dataset-wide, filtered, and row-specific operations
- Multi-batch and multi-file handling

---

## 🚨 CRITICAL GAPS (Must Address Immediately)

### GAP 1: API Specification Completeness
**Current State:** Only outline exists  
**Impact:** HIGH - Developers cannot build without detailed contracts

**Missing Elements:**
- Detailed endpoint definitions with HTTP methods, paths, parameters
- Complete request/response schemas with examples
- Error response standards (4xx, 5xx patterns)
- Pagination strategies (cursor vs offset)
- Async job patterns (job creation → polling → completion)
- Filtering, sorting, search capabilities
- Batch operation endpoints
- Webhook/event notification patterns

**Recommendation:**
- Create OpenAPI 3.0 specification
- Generate API documentation with examples
- Include authentication/authorization headers
- Define rate limiting strategy

---

### GAP 2: Worker Implementation Details
**Current State:** Only high-level pseudocode  
**Impact:** HIGH - Core processing engine undefined

**Missing Elements:**
```
1. Operation Execution Engine
   - How operations are applied to JSONB rows
   - Column schema evolution logic
   - Error handling per operation
   - Transaction boundaries

2. Chunking Strategy
   - Optimal chunk size for large files (10K rows? 50K?)
   - Memory management
   - Progress tracking per chunk
   - Partial failure handling

3. Profiling Logic
   - Null percentage calculation
   - Pattern detection algorithms
   - Outlier identification
   - Data type inference

4. Readiness Check Implementations
   - REQUIRED_TAGS_PRESENT logic
   - NO_MIXED_PURPOSE_COLUMNS heuristics
   - SPLIT_SUCCESS_RATE calculation
   - Custom check extensibility

5. Cell Override Application
   - When to apply (before ops? after ops?)
   - Conflict resolution with transform operations
   - Performance impact on large datasets
```

**Recommendation:**
- Create detailed worker pseudocode with error handling
- Define processing algorithms for each operation type
- Specify rollback mechanisms
- Create unit test specifications

---

### GAP 3: Row Anomaly Detection Logic
**Current State:** Table structure exists, detection logic missing  
**Impact:** MEDIUM-HIGH - Key differentiator for handling real-world data issues

**Missing Elements:**
- Delimiter break detection algorithm
- Column shift pattern recognition
- Mixed field type detection
- Confidence scoring methodology
- Auto-quarantine rules
- Anomaly classification taxonomy

**Recommendation:**
- Define detection algorithms with pseudocode
- Create sample data with known anomalies
- Specify false positive handling
- Define user review workflow

---

### GAP 4: Transform Operation Validation
**Current State:** Operations defined, validation rules missing  
**Impact:** MEDIUM - Invalid operations could corrupt data

**Missing Elements:**
```
1. Pre-execution Validation
   - Does column exist in parent version?
   - Do output columns conflict with existing columns?
   - Are split strategies compatible with data?
   - Do regex patterns compile?

2. Conflict Detection
   - Multiple operations on same column
   - Circular dependencies
   - Order-dependent operations

3. Dry-run/Preview
   - Execute on sample (first 100 rows)
   - Show before/after comparison
   - Estimate success rate
```

**Recommendation:**
- Create validation rule engine
- Implement dry-run capability
- Define operation dependency graph

---

### GAP 5: File Ingestion Pipeline
**Current State:** Tables defined, processing unclear  
**Impact:** HIGH - Entry point to entire module

**Missing Elements:**
```
1. File Parsing
   - CSV delimiter detection logic
   - Excel sheet selection (if multiple)
   - Header detection (row 1? row 2?)
   - Encoding detection and handling
   - Large file streaming (>100MB)

2. Schema Detection
   - Data type inference rules
   - Format hint detection (date formats, etc.)
   - Null handling during detection

3. Fingerprinting
   - SHA256 full file hash
   - Header signature hash algorithm
   - Duplicate detection logic

4. Error Handling
   - Corrupt file handling
   - Encoding errors
   - Malformed CSV/Excel
   - Large file timeout
```

**Recommendation:**
- Use libraries: pandas, openpyxl, chardet
- Define max file size limits
- Implement streaming for large files
- Create ingestion error taxonomy

---

### GAP 6: UI/UX Design & Workflows
**Current State:** Backend-focused, no UI specifications  
**Impact:** MEDIUM - Critical for user adoption

**Missing Elements:**
```
1. Column Organization Interface
   - Drag-drop column reordering
   - Bulk column tagging
   - Column preview with sample data
   - Undo/redo capability

2. Row Anomaly Review
   - Table view with highlighted issues
   - Side-by-side comparison
   - Bulk actions (quarantine, fix, ignore)
   - Evidence display

3. Transform Pipeline Builder
   - Visual operation sequencing
   - Operation configuration forms
   - Preview results per step
   - Save as template option

4. Version Comparison
   - Diff view between versions
   - Schema changes highlight
   - Data changes sample
   - Lineage visualization

5. Readiness Dashboard
   - Traffic light indicators per check
   - Drill-down into failures
   - Sign-off workflow UI
```

**Recommendation:**
- Create wireframes for key workflows
- Define component library (React?)
- Specify real-time updates (WebSockets?)
- Design mobile-responsive layouts

---

### GAP 7: Testing & Quality Assurance Strategy
**Current State:** No testing approach defined  
**Impact:** MEDIUM - Risk of defects in production

**Missing Elements:**
```
1. Unit Tests
   - Operation execution logic
   - Validation rules
   - Profiling algorithms
   - Schema evolution

2. Integration Tests
   - End-to-end ingestion → transform → readiness
   - Multi-batch scenarios
   - Row anomaly handling
   - Template reapplication

3. Data Quality Tests
   - Known good datasets
   - Known bad datasets (with anomalies)
   - Edge cases (empty files, single row, huge files)
   - Unicode and encoding variations

4. Performance Tests
   - 1M row dataset processing time
   - Concurrent batch uploads
   - Large transform set execution
   - Database query performance
```

**Recommendation:**
- Adopt pytest for Python
- Create test data repository
- Define performance benchmarks (SLAs)
- Implement CI/CD with automated testing

---

### GAP 8: Security & Data Isolation Implementation
**Current State:** Conceptually defined, implementation missing  
**Impact:** CRITICAL - Client data must be isolated

**Missing Elements:**
```
1. Authentication & Authorization
   - JWT token management
   - RBAC implementation
   - API key management
   - Session handling

2. Data Isolation Enforcement
   - Row-level security in PostgreSQL?
   - Client data partition key generation
   - Cross-client access prevention
   - Audit logging of all access

3. Encryption
   - At-rest encryption (database level? column level?)
   - In-transit encryption (TLS 1.3)
   - Object store encryption
   - Key management strategy

4. PII Handling
   - Masking in logs
   - Redaction in error messages
   - GDPR compliance (right to delete)
```

**Recommendation:**
- Implement OAuth 2.0 / JWT
- Use PostgreSQL RLS (Row Level Security)
- Encrypt JSONB columns with sensitive data
- Create security testing checklist

---

### GAP 9: Deployment & DevOps Setup
**Current State:** Not addressed  
**Impact:** MEDIUM - Delays deployment

**Missing Elements:**
```
1. Containerization
   - Dockerfile for API service
   - Dockerfile for worker service
   - Docker Compose for local dev
   - Kubernetes manifests (future)

2. Database Initialization
   - Schema migration scripts (Alembic/Flyway)
   - Seed data for development
   - Backup/restore procedures

3. Configuration Management
   - Environment variables
   - Secrets management (Vault?)
   - Feature flags

4. Monitoring & Logging
   - Structured logging format
   - Log aggregation (ELK? CloudWatch?)
   - Metrics (Prometheus? Datadog?)
   - APM (Application Performance Monitoring)
```

**Recommendation:**
- Use Docker + Docker Compose
- Implement Alembic for migrations
- Use environment-based configuration
- Set up basic logging with structured JSON

---

### GAP 10: Integration Contracts with Downstream Modules
**Current State:** Mentioned but not specified  
**Impact:** MEDIUM - Affects AddrAI and future modules

**Missing Elements:**
```
1. Dataset Consumption API
   - How AddrAI fetches READY dataset
   - Column tag discovery
   - Row pagination for processing
   - Version locking during consumption

2. Event Notifications
   - Publish events when version becomes READY
   - Notify downstream modules
   - Event schema definition

3. Error Feedback Loop
   - How downstream modules report issues
   - Link back to DASM issues
   - Request re-structuring

4. Metadata Exchange
   - Column lineage to downstream
   - Transformation history visibility
   - Confidence scores propagation
```

**Recommendation:**
- Define REST API contract for dataset consumption
- Implement webhook system or message queue (RabbitMQ/Kafka)
- Create shared data models library
- Document integration examples

---

## 📋 ADDITIONAL CONSIDERATIONS

### 1. **Performance & Scalability**
- **Concern:** 1M+ row datasets processing time
- **Need:** Benchmarking and optimization strategy
- **Recommendation:** 
  - Parallel processing for independent operations
  - Batch inserts for JSONB rows (1000 at a time)
  - Connection pooling for database
  - Async workers with queues (Celery/RQ)

### 2. **Error Recovery**
- **Concern:** What happens if worker crashes mid-materialization?
- **Need:** Transaction boundaries and rollback
- **Recommendation:**
  - Use database transactions per version creation
  - Mark versions as FAILED with error details
  - Implement retry with exponential backoff
  - Store partial progress for resume

### 3. **User Experience**
- **Concern:** Long-running operations blocking UI
- **Need:** Real-time progress updates
- **Recommendation:**
  - WebSocket connection for live updates
  - Progress bars with ETA
  - Ability to cancel in-progress jobs
  - Email notifications for completed jobs

### 4. **Documentation**
- **Concern:** Developer onboarding and maintenance
- **Need:** Comprehensive documentation
- **Recommendation:**
  - API documentation (Swagger/Redoc)
  - Developer setup guide
  - Architecture decision records (ADRs)
  - User manual with screenshots

### 5. **Extensibility**
- **Concern:** Adding new operations in the future
- **Need:** Plugin architecture
- **Recommendation:**
  - Abstract operation interface
  - Operation registry pattern
  - Versioned operation schemas
  - Backward compatibility strategy

---

## 🗓️ IMPLEMENTATION ROADMAP

### **Phase 0: Foundation Setup (Week 1-2)**
**Deliverables:**
- [ ] Complete OpenAPI 3.0 specification
- [ ] Docker development environment
- [ ] Database initialization scripts
- [ ] CI/CD pipeline skeleton
- [ ] Logging framework setup

**Team:** DevOps + Backend Lead

---

### **Phase 1: Ingestion & Basic Versioning (Week 3-5)**
**Deliverables:**
- [ ] Project/Batch/File APIs
- [ ] CSV/Excel file parser
- [ ] Schema detection logic
- [ ] Create dataset version v1
- [ ] JSONB row storage
- [ ] Basic UI for file upload

**APIs:**
```
POST   /api/v1/dasm/projects
POST   /api/v1/dasm/projects/{id}/batches
POST   /api/v1/dasm/batches/{id}/files
GET    /api/v1/dasm/datasets/{id}/versions/{versionId}
GET    /api/v1/dasm/datasets/{id}/versions/{versionId}/rows
```

**Tests:**
- Upload 10MB CSV, verify parsing
- Upload Excel with multiple sheets
- Detect encoding issues
- Handle corrupt files

**Team:** Backend (2) + Frontend (1)

---

### **Phase 2: Column Operations & Versioning (Week 6-8)**
**Deliverables:**
- [ ] Transform Set APIs
- [ ] RENAME_COLUMN operation
- [ ] REORDER_COLUMNS operation
- [ ] TRIM operation
- [ ] Worker materialization engine (basic)
- [ ] Column organization UI
- [ ] Version v2 creation

**APIs:**
```
POST   /api/v1/dasm/versions/{id}/transform-sets
POST   /api/v1/dasm/transform-sets/{id}/operations
POST   /api/v1/dasm/transform-sets/{id}/materialize
GET    /api/v1/dasm/transform-sets/{id}/preview
```

**Tests:**
- Rename multiple columns
- Reorder 50 columns
- Chain operations
- Version comparison

**Team:** Backend (2) + Frontend (1)

---

### **Phase 3: Split/Merge & Advanced Operations (Week 9-11)**
**Deliverables:**
- [ ] SPLIT_COLUMN operation (multiple strategies)
- [ ] MERGE_COLUMNS operation
- [ ] Column tagging system
- [ ] Tag-based readiness checks
- [ ] Operation validation engine
- [ ] Dry-run/preview capability

**Operations:**
- Split full_name → first_name, last_name
- Split address → street, city, state, zip
- Merge city + state → location
- Tag columns for downstream

**Tests:**
- Split with delimiter
- Split with regex
- Split with strict=false (partial success)
- Merge with custom delimiter

**Team:** Backend (2) + Frontend (1)

---

### **Phase 4: Row-Level Fixes & Anomalies (Week 12-14)**
**Deliverables:**
- [ ] Row anomaly detection algorithms
- [ ] SWAP_VALUES operation
- [ ] SHIFT_COLUMNS operation
- [ ] EXTRACT_PATTERN operation
- [ ] Scope=ROWS and scope=FILTERED support
- [ ] Cell override system
- [ ] Anomaly review UI

**Scenarios:**
- Detect delimiter breaks
- Shift columns right for 50 rows
- Swap city/state where pattern matches
- Extract ZIP from city field
- Manual cell edits

**Tests:**
- Process dataset with known anomalies
- Apply row-specific fixes
- Verify cell overrides in new version

**Team:** Backend (2) + Frontend (1)

---

### **Phase 5: Templates & Governance (Week 15-16)**
**Deliverables:**
- [ ] Transform template creation
- [ ] Template application to new batches
- [ ] Decision linkage
- [ ] Readiness check framework
- [ ] Sign-off workflow
- [ ] Audit trail UI

**Features:**
- Save transform set as template
- Auto-apply template to batch v1
- Link template to approved decision
- Track who signed off and when

**Tests:**
- Create template from v3
- Apply to new batch, verify v2 matches
- Test decision enforcement

**Team:** Backend (1) + Frontend (1)

---

### **Phase 6: Integration & Performance (Week 17-18)**
**Deliverables:**
- [ ] AddrAI integration contract
- [ ] Async worker optimization
- [ ] Chunking for large files
- [ ] Database query optimization
- [ ] Load testing (1M rows)
- [ ] Monitoring dashboards

**Performance Targets:**
- Upload 100MB file in <2 min
- Materialize 1M rows in <5 min
- Support 10 concurrent batches

**Tests:**
- End-to-end: upload → transform → ready → consume
- Stress test with 5M rows
- Concurrent user simulation

**Team:** Backend (2) + DevOps (1)

---

### **Phase 7: Polish & Production Readiness (Week 19-20)**
**Deliverables:**
- [ ] Comprehensive error handling
- [ ] User documentation
- [ ] API documentation (Swagger)
- [ ] Security audit
- [ ] Backup/restore procedures
- [ ] Production deployment checklist

**Activities:**
- Penetration testing
- UX review and refinement
- Performance tuning
- Bug fixes from beta testing

**Team:** Full team

---

## 🎯 RECOMMENDED IMMEDIATE ACTIONS

### Week 1 (This Week):
1. **Complete API Specification** (Backend Lead)
   - Use OpenAPI 3.0 format
   - Include all endpoints from Phase 1-7
   - Add request/response examples
   - Define error schemas

2. **Setup Development Environment** (DevOps)
   - Docker Compose with PostgreSQL + MinIO
   - Development database seeded with test data
   - Hot-reload for rapid development

3. **Create Detailed Worker Pseudocode** (Senior Backend)
   - Materialization algorithm with error handling
   - Chunking strategy with code snippets
   - Profiling logic implementation

4. **Design UI Wireframes** (Frontend Lead)
   - Column organization screen
   - Row anomaly review screen
   - Transform pipeline builder
   - Version comparison view

5. **Define Test Strategy** (QA Lead)
   - Unit test coverage targets (>80%)
   - Integration test scenarios
   - Create test data repository

### Week 2 (Next Week):
1. **Implement Database Migrations** (Backend)
   - Alembic setup
   - All DASM tables from schema doc
   - Seed data script

2. **Build Ingestion API Skeleton** (Backend)
   - FastAPI or Flask setup
   - Project/Batch/File endpoints (stub)
   - Request validation with Pydantic

3. **Create UI Component Library** (Frontend)
   - Choose framework (React? Vue?)
   - Setup build pipeline
   - Create basic layout

4. **Write Integration Contract Spec** (Architect)
   - How downstream modules consume datasets
   - Event schema for READY notification
   - Error feedback mechanism

5. **Security Review** (Security Lead)
   - RBAC implementation plan
   - Data isolation enforcement strategy
   - Encryption approach

---

## 📊 SUCCESS CRITERIA

The DASM module will be considered complete when:

1. ✅ Can ingest 1M row CSV/Excel in <5 minutes
2. ✅ Can apply 10+ chained operations to create new version
3. ✅ Can detect and fix row-level anomalies (shift, swap, extract)
4. ✅ Can create and reapply templates across batches
5. ✅ Can tag columns and pass readiness checks
6. ✅ AddrAI successfully consumes READY datasets
7. ✅ Full audit trail from file → version → operation → cell
8. ✅ Zero cross-client data leakage in security tests
9. ✅ 95% code coverage in unit tests
10. ✅ User can complete full workflow in <30 min (usability test)

---

## 🚀 CONCLUSION

The DASM module design is **solid in concept but incomplete in implementation detail**. The biggest gaps are:

1. **API specification** (need detailed OpenAPI spec)
2. **Worker implementation logic** (need algorithms, not just pseudocode)
3. **Row anomaly detection** (need actual detection logic)
4. **UI/UX design** (no wireframes or workflows defined)
5. **Testing strategy** (no test plan or test data)

**Recommendation:** Before writing any code, spend **2-3 weeks** filling these gaps with:
- Complete OpenAPI spec with examples
- Detailed worker algorithms in Python pseudocode
- UI wireframes for all key screens
- Test strategy with sample datasets
- Security implementation plan

This upfront investment will prevent costly rework and ensure the team builds the right thing, the right way.

**Estimated Total Timeline:** 20 weeks (5 months) from kickoff to production-ready.

---

*Document prepared by: Claude (DataForge AI Analyst)*  
*Date: December 25, 2025*  
*Version: 1.0*
