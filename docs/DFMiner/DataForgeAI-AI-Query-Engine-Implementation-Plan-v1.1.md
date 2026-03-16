# DataForge AI Query Engine™  
## Final Phase Implementation Plan (v1.1)
**Product:** DataForge AI™  
**Module:** DFMiner  
**Component:** DataForge AI Query Engine™  
**Version:** v1.1  
**Phase:** Final Implementation Phase  

---

## 1. Vision

**DataForge AI Query Engine™** is the final evolution of **DFMiner**, transforming it from a SQL execution tool into an **AI-driven enterprise data mining engine**.

The Query Engine allows users to:

- Ask questions in natural language
- Generate validated SQL automatically
- Run safe queries
- Explain results
- Discover data insights
- Reuse queries as assets

---

## 2. Position in Overall Roadmap

This module will be implemented **only after completion of all DFMiner features.**

### Must Be Completed Before This Phase

**Phase 1 Core**
- SQL Execution Engine
- Connection Manager
- Query History
- Export Engine
- Dataset Storage
- Template Storage

**Phase 1.5 Production Hardening**
- Audit Logging
- RBAC Security
- Row Limits
- Query Timeouts
- DML Prevention
- Query Approval Controls

**Phase 2 Productivity**
- Schema Extraction Engine
- Autocomplete Engine
- Table Browser
- Column Metadata Storage
- Query Templates
- BIP Integration

---

## 3. Objectives

### Goal 1 — Natural Language SQL

User Input:
```text
Show customers without TRN in Vision Operations BU
```

System Generates:
```sql
SELECT party_name, tax_registration_number
FROM hz_parties
WHERE tax_registration_number IS NULL
  AND business_unit = 'Vision Operations';
```

### Goal 2 — Safe AI Queries

AI queries must:
- Never run DML
- Never modify data
- Never exceed row limits
- Never run full table scans without warning
- Respect RBAC

### Goal 3 — Explainable SQL

Every query must include:
- Generated SQL
- Explanation
- Tables Used
- Columns Used
- Filters Applied

### Goal 4 — Data Mining

Engine will support:
- Pattern discovery
- Missing data detection
- Data quality detection
- Duplicate detection
- Rule discovery

### Goal 5 — Reusable Assets

Users can save:
- AI queries
- AI templates
- AI insights

---

## 4. System Architecture

### High Level Flow
```text
User Query
   ↓
AI Query Service
   ↓
Schema Context Builder
   ↓
AI SQL Generator
   ↓
SQL Validator
   ↓
Safe Execution Engine
   ↓
Results + Explanation + Saved Asset (optional)
```

---

## 5. Core Components

### 5.1 AI Query Service
**Service Name:** `df-ai-query-service`

**Responsibilities**
- Accept Natural Language Queries
- Build schema context
- Call AI engine
- Validate SQL
- Execute queries
- Return results

**API Endpoints**
- `POST /api/ai/generate-sql`
- `POST /api/ai/execute`
- `POST /api/ai/explain`
- `POST /api/ai/suggest` (optional: follow-ups, filters, drill-down ideas)

---

### 5.2 Schema Context Builder

**Purpose:** The AI must understand database structure and business meaning.

**Sources**
- Schema Cache
- Table Metadata
- Column Metadata
- Relationships
- Descriptions / Data Dictionary
- Query Templates and “known good queries”

**Metadata Tables (suggested)**
- `df_schema_tables`
- `df_schema_columns`
- `df_schema_relationships`
- `df_schema_descriptions`
- `df_schema_stats` (row counts, last analyzed, sampling info)

---

### 5.3 AI SQL Generator

#### Engine Options
- Primary: **Vanna AI**
- Secondary: **Local Text2SQL model** (optional, future)
- Fallback: “template-first” generation using curated SQL snippets

#### Inputs
- User question (NL)
- User persona + permissions
- Schema context bundle (relevant tables/columns/joins)
- Constraints (row limit, timeout, blocked tables)

#### Outputs
- SQL candidate(s)
- Explanation
- Confidence score + uncertainty flags
- “Assumptions” list (what it inferred)

---

### 5.4 SQL Validator Engine (Safety Gate)

**Mandatory Checks**
1. **SELECT-only enforcement** (block: INSERT/UPDATE/DELETE/MERGE/ALTER/DROP/TRUNCATE/CREATE)
2. **Row-limit enforcement** (inject if missing)
3. **Timeout + statement cancellation**
4. **Restricted tables/columns enforcement** (RBAC)
5. **Join explosion / Cartesian product detection**
6. **Full table scan risk detection** (warn, require confirmation policy if enabled)
7. **PII/PHI masking policy** (if applicable)

---

### 5.5 Execution Engine Integration

Reuse the existing **DFMiner SQL executor** (no new executor needed).  
All AI-generated SQL must pass Validator Gate before execution.

---

## 6. AI Explanation Engine

Every query returns a structured explanation:

```text
Tables Used:
- hz_parties

Columns:
- party_name
- tax_registration_number
- business_unit

Filters:
- tax_registration_number IS NULL
- business_unit = 'Vision Operations'

Business Meaning:
- Customers missing tax registration number within the selected BU
```

---

## 7. Query Learning Engine (Continuous Improvement)

System improves over time using:
- Approved AI queries
- Saved templates
- Query history (user-approved only)
- Human feedback (thumbs up/down + corrected SQL)

**Learning storage (suggested)**
- `df_ai_queries` (history)
- `df_ai_feedback` (ratings + corrections)
- `df_ai_training_corpus` (approved, curated training items)

---

## 8. Database Tables (Suggested)

### 8.1 AI Query History: `df_ai_queries`
Columns:
- `id`, `user_id`, `question`, `generated_sql`, `executed_sql`, `status`
- `execution_time_ms`, `rows_returned`, `created_at`
- `context_tables`, `context_columns` (jsonb)
- `policy_applied` (jsonb)

### 8.2 AI Feedback: `df_ai_feedback`
- `ai_query_id`, `user_id`, `rating`, `comment`, `corrected_sql`, `created_at`

### 8.3 Training Corpus: `df_ai_training_corpus`
- `id`, `title`, `question`, `sql`, `explanation`, `tags`, `source`, `approved_by`, `approved_at`

### 8.4 Vector Store (PGVector): `df_ai_embeddings`
- `id`, `doc_type`, `doc_id`, `text`, `embedding`, `metadata` (jsonb), `created_at`

---

## 9. Security Model

### RBAC Permissions
- `dfminer.ai.query`
- `dfminer.ai.execute`
- `dfminer.ai.train` (admin only)
- `dfminer.ai.approve` (stewards/admin)

### Restrictions
- AI cannot run DML
- AI cannot access restricted tables/columns
- AI cannot bypass row limits/timeouts
- Every action is audit logged

---

## 10. UI Design

### Navigation
`DFMiner → AI Query`

### Screen Layout
```text
--------------------------------
Ask a Question
[_____________________________________]
[Generate SQL]  [Run]  [Save as Template]
--------------------------------
Generated SQL (read-only + copy)
--------------------------------
Explanation + Assumptions + Confidence
--------------------------------
Results (table) + Export
--------------------------------
Feedback: 👍 👎  “Suggest fix”
--------------------------------
```

---

## 11. Performance Targets

| Metric | Target |
|-------|--------|
| SQL generation | < 3 sec (typical) |
| Explanation | < 1 sec |
| Execution | Existing DFMiner limits |
| Embedding retrieval | < 300 ms (cached) |

---

## 12. Deployment Architecture

### Containers
- `df-backend` (existing)
- `df-ai-query` (new)
- `postgres` + `pgvector`
- (optional) `redis` for caching + rate-limits

---

## 13. Technology Stack

| Component | Technology |
|----------|------------|
| Backend | FastAPI |
| DB | PostgreSQL |
| Vector DB | PGVector |
| AI SQL | Vanna |
| LLM | Local / API (config-driven) |
| Frontend | React |

---

# 14. Training Pipelines (NEW)

Training is **not a one-time action**. It is a controlled pipeline with approvals.

## 14.1 Training Data Sources
1. **Schema metadata**  
   - tables, columns, relationships, constraints, indexes  
2. **Business glossary & data dictionary**  
   - “BU”, “TRN”, “Supplier”, “Customer”, domain terms  
3. **Curated SQL templates (“gold queries”)**  
   - best-practice joins for Fusion/EBS, reconciliations, validations  
4. **Approved query history**  
   - only after user approval + steward review (optional policy)  
5. **BIP / report definitions** (optional)
   - map business report names to SQL logic

## 14.2 Pipeline Stages (Recommended)
### Stage A — Extract
- pull schema + descriptions from DB
- normalize names and synonyms
- tag PII / restricted columns

### Stage B — Transform (Normalize)
- create canonical “doc” formats:
  - `table_doc`
  - `column_doc`
  - `relationship_doc`
  - `template_doc`
  - `glossary_doc`
- generate short descriptions where missing (human approved)

### Stage C — Embed (Vectorize)
- chunk documents (see Section 15)
- generate embeddings
- upsert into `df_ai_embeddings`

### Stage D — Train (Vanna + Retrieval)
- train Vanna on:
  - schema
  - approved templates
  - approved NL→SQL pairs
- update retrieval index metadata

### Stage E — Validate
- run a standard suite of NL questions
- compare SQL correctness + safety + performance
- store results as “training run report”

### Stage F — Approve & Promote
- training runs require:
  - steward approval (mandatory)
  - admin approval (optional)
- only then becomes “active model version”

## 14.3 Training Operations
### On-demand
- “Train now” (admin/steward)

### Scheduled
- nightly/weekly schema refresh embeddings
- weekly template retrain

### Event-based
- when a new schema version is detected
- when a new template set is published

## 14.4 Versioning
Maintain:
- `df_ai_model_versions`
- `df_ai_training_runs`

Each run stores:
- corpus size, embedding model version, success rate, regression failures

---

# 15. Schema Embedding Strategy (NEW)

This is the core of “schema-aware AI SQL”.

## 15.1 What to Embed
Embed **documents** (not raw DDL only):

### A) Table documents
Include:
- table name + short business meaning
- key columns
- typical join keys
- sample “how it’s used”

### B) Column documents
Include:
- column name + meaning
- datatype
- domain/value hints (if available)
- sensitivity tag (PII/Restricted)

### C) Relationship documents
Include:
- PK/FK mapping
- join direction
- cardinality notes (1–N, N–N)
- safe join examples

### D) Template documents
Include:
- question variants (NL)
- the SQL
- explanation
- tags (module: AR/AP/HCM/SCM, etc.)

### E) Glossary documents
Include:
- synonyms (“TRN” = tax registration number)
- abbreviations (Fusion/EBS conventions)
- BU/site/ledger meanings

## 15.2 Chunking Rules
- Keep chunks small and searchable:
  - Table doc: 200–600 tokens
  - Column doc: 60–200 tokens
  - Relationship doc: 80–300 tokens
  - Template doc: 150–500 tokens
- Store `doc_type`, `table_name`, `module`, `sensitivity`, `system` in metadata.

## 15.3 Retrieval Strategy
Use hybrid retrieval:
1. **Vector similarity** (semantic match)
2. **Keyword boosting** (table/column names, module tags)
3. **Permission filtering** (remove restricted docs)
4. **Top-K assembly** → build context bundle for generation

## 15.4 Context Assembly Strategy
Given a question:
1. detect domain/module (AR/AP/HCM/SCM)
2. retrieve Top-K docs by similarity
3. build a “Schema Context Bundle”:
   - candidate tables
   - join paths (top 3)
   - key filters
   - synonyms/glossary terms
4. hand to generator + validator constraints

## 15.5 Safety in Retrieval
- If user lacks permission to a table, it must never appear in context.
- PII columns appear only if the user has permission and masking policy is satisfied.

## 15.6 Success Metrics for Embeddings
Track:
- “table hit rate” (did retrieved tables match correct ones?)
- “join correctness rate”
- “first-pass SQL success rate”
- latency (retrieval + generation)

---

## 16. Implementation Phases (Final Phase)

### Phase 1 — Foundation (2 weeks)
- AI service scaffolding
- schema context builder
- initial embeddings + retrieval
- generate SQL endpoint

### Phase 2 — Safety (1 week)
- validator gate + policies
- RBAC + restrictions
- row limit/timeout enforcement

### Phase 3 — Training & Learning (1 week)
- training pipelines
- training run reports + versioning
- feedback capture

### Phase 4 — UI (1 week)
- AI query page
- explanation panel
- results panel + export
- feedback UX

### Phase 5 — Production Hardening (1 week)
- load/perf testing
- monitoring dashboards
- audit completeness checks
- operational runbook

---

## 17. Future Enhancements
- Automated profiling suggestions
- Anomaly detection
- Auto-generated data quality rules
- Guided “investigation workflows”
- AI dashboards (“what changed since last load?”)

---

## 18. Final Result

DFMiner becomes an **Enterprise AI Data Mining Platform** with:

- Natural Language Queries
- Safe SQL Execution
- Explainable Results
- Continuous Learning (governed)
- Reusable query assets

**Branding:** **DataForge AI Query Engine™**
