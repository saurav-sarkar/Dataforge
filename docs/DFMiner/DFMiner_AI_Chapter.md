# DFMiner -- AI SQL Engine Guide

> Week 23 | DataForge AI Platform
> Module: `dfminer/src/services/ai_*`, `dfminer/src/api/endpoints/ai.py`

---

## Table of Contents

1. [NL-to-SQL Architecture](#1-nl-to-sql-architecture)
2. [Schema Embeddings](#2-schema-embeddings)
3. [Training Pipeline](#3-training-pipeline)
4. [Feedback Learning Loop](#4-feedback-learning-loop)
5. [SQL Validation and Safety](#5-sql-validation-and-safety)
6. [Reference Table Export to DASM](#6-reference-table-export-to-dasm)
7. [Performance Tuning](#7-performance-tuning)
8. [API Endpoint Reference (23 Endpoints)](#8-api-endpoint-reference-23-endpoints)

---

## 1. NL-to-SQL Architecture

DFMiner translates natural language questions into Oracle Fusion Cloud SQL through a multi-stage pipeline that combines prompt engineering, schema metadata, and retrieval-augmented generation (RAG).

### Request Flow

```
User Question
    |
    v
+---------------------+
| AISQLService        |
| generate_sql()      |
+---------------------+
    |
    |-- (1) SchemaContextBuilder.get_relevant_context()
    |       -> EmbeddingService.search_similar()  [PGVector cosine search]
    |       -> Returns top-8 relevant training docs (similarity >= 0.3)
    |
    |-- (2) schema_cache.get_tables() + get_columns()
    |       -> Redis-cached Oracle Fusion metadata
    |       -> Top 50 tables x 20 columns per table
    |
    |-- (3) LLM call via AI Gateway
    |       -> System prompt + combined context + user question
    |
    v
Generated SQL + Explanation + Confidence + Tables Used
    |
    v
DFMinerAIQuery record (history tracking)
```

### Prompt Engineering

Three dedicated system prompts govern the LLM's behavior:

**Generation prompt** (`SYSTEM_PROMPT_GENERATE`) -- Enforces Oracle SQL syntax rules: SELECT-only, ROWNUM for limiting, UPPERCASE naming, effective-date filters on `_F` tables, `TO_DATE()` for date handling, and `SYSDATE` for current date comparisons. The response format is constrained to a JSON object with `sql`, `explanation`, `tables_used`, and `confidence` fields.

**Fix prompt** (`SYSTEM_PROMPT_FIX`) -- Encodes common Oracle/BIP error patterns (ORA-00942, ORA-00904, ORA-00933, ORA-01722, ORA-17128) with resolution strategies. Preserves the original query intent while applying corrections.

**Explain prompt** (`SYSTEM_PROMPT_EXPLAIN`) -- Produces plain-language descriptions covering data retrieved, tables involved, filtering/grouping/sorting, and join relationships.

### Context Assembly

Each LLM call assembles context from two sources:

1. **Embedding-based RAG** -- The user's question is embedded and compared against the `dfminer_ai_embeddings` table using cosine similarity. The top-8 relevant documents (table docs, column docs, relationship docs, query pairs, templates) are included if their similarity score meets the 0.3 threshold.

2. **Schema cache** -- Direct table/column metadata from Redis (populated by the schema refresh pipeline). If the user provides a `table_hint`, matching tables are sorted to the top. Context is capped at 50 tables with 20 columns each to stay within token limits.

### AI Gateway Integration

All LLM calls route through the AI Gateway using the `claude-sonnet-4-20250514` model. Configuration:

| Setting | Purpose |
|---------|---------|
| `AI_GATEWAY_BASE_URL` | Gateway URL |
| `AI_GATEWAY_API_VERSION` | API version path segment |
| `AI_GATEWAY_VK_DFMINER` | Virtual key for SQL generation/fix/explain |
| `AI_GATEWAY_VK_EMBEDDINGS` | Virtual key for embedding generation |
| `AI_GATEWAY_TIMEOUT` | Request timeout (httpx) |

The service handles three failure modes: `504 Gateway Timeout` for timeouts, `502 Bad Gateway` for AI errors, and `503 Service Unavailable` for connection failures.

### Query History Tracking

Every generation is recorded in `dfminer_ai_queries` with:

| Column | Description |
|--------|-------------|
| `question` | Original natural language prompt |
| `generated_sql` | AI-generated SQL |
| `executed_sql` | SQL actually executed (may differ after user edits) |
| `explanation` | LLM explanation |
| `tables_used` | JSON array of referenced tables |
| `confidence` | `low`, `medium`, or `high` |
| `correctness_score` | Set by feedback loop (-1, 0, +1) |
| `status` | `generated`, `executed`, `failed` |
| `rows_returned` | Row count after execution |
| `execution_time_ms` | Execution duration |
| `context_docs` | Metadata about which RAG docs were used |

---

## 2. Schema Embeddings

DFMiner uses PostgreSQL's PGVector extension to store and search 1536-dimension vector embeddings for semantic retrieval of schema documentation.

### Vector Storage

```
Table: dfminer_ai_embeddings
  id           UUID PK
  doc_type     VARCHAR(50)   -- table_doc, column_doc, relationship_doc, template_doc, glossary_doc, query_pair
  doc_id       VARCHAR(255)  -- e.g., table:HZ_PARTIES, columns:PER_ALL_PEOPLE_F
  text         TEXT          -- Natural language document
  embedding    VECTOR(1536)  -- 1536-dim float vector (nullable for keyword-only fallback)
  metadata     JSONB         -- Connection ID, module, table name, etc.
  created_at   TIMESTAMPTZ
```

### Embedding Model

Vectors are generated by the `text-embedding-3-large` model (1536 dimensions) via the AI Gateway `/embeddings` endpoint. The `EmbeddingService` handles both single and batch vector generation.

### IVFFlat Index

Cosine similarity search uses an IVFFlat index:

```sql
CREATE INDEX ix_dfminer_ai_embeddings_ivfflat
ON dfminer_ai_embeddings
USING ivfflat (embedding vector_cosine_ops)
WITH (lists = <N>);
```

The `lists` parameter is dynamically tuned: `max(100, int(sqrt(row_count)))`. This balances search speed against recall accuracy. The index can be rebuilt on demand via the `/ai/embeddings/reindex` endpoint.

### Search Strategy

The `search_similar()` method implements a three-tier fallback:

1. **PGVector cosine similarity** -- Primary path. Uses `1 - (embedding <=> query_vector)` for similarity scoring, ordered by ascending cosine distance.
2. **Keyword search** -- Falls back when vector generation fails. Uses `ILIKE` matching on the first 5 words of the query text.
3. **Sequential scan** -- Falls back when the PGVector extension is unavailable or the query execution fails.

### Document Types in the Embedding Store

| doc_type | Source | Content |
|----------|--------|---------|
| `table_doc` | Schema extract | Table name, module, column list, effective-date notes, suffix patterns (`_F`, `_TL`, `_VL`) |
| `column_doc` | Schema extract | Detailed column-level information (name, type, nullable) per table |
| `relationship_doc` | Schema extract | Inferred FK relationships from `_ID` column naming conventions |
| `template_doc` | Saved queries | User-saved SQL with name, description, folder |
| `query_pair` | Feedback loop / history mining | Question-to-SQL pairs from positive feedback or admin-corrected queries |
| `glossary_doc` | Manual | Business terminology definitions |

---

## 3. Training Pipeline

The training pipeline ingests data from four sources and converts it into embedded training documents for RAG retrieval. All heavy operations run as Celery async tasks on the `dfminer` queue.

### Four Training Sources

#### Source 1: Schema Metadata

**Celery task:** `dfminer.train_schema`
**Service:** `SchemaContextBuilder.index_connection_schema()`

Flow:
1. Read tables/columns from Redis schema cache for a connection
2. For each table, generate a `table_doc` with name, module, column list, effective-date notes, and Fusion suffix patterns
3. For each table's columns, generate a `column_doc` with detailed column information
4. Detect FK relationships by scanning `_ID` columns and matching against known table names (with `_F`, `_TL`, `_VL`, `S` suffix variants)
5. Upsert all documents into `dfminer_ai_training_corpus`
6. Generate and store vector embeddings in `dfminer_ai_embeddings`

Schema-extracted documents are auto-approved (`is_approved=True`) since they come from the authoritative metadata source.

#### Source 2: Saved Queries

**Celery task:** `dfminer.train_saved_queries`
**Service:** `TrainingPipelineService.train_from_saved_queries()`

Flow:
1. Query `dfminer_saved_queries` (optionally filtered by connection)
2. For each saved query, build a `template_doc` containing name, description, folder/category, and SQL text
3. Upsert into training corpus and create embeddings

#### Source 3: Query History

**Celery task:** `dfminer.train_from_history`
**Service:** `TrainingPipelineService.train_from_history()`

Flow:
1. Query `dfminer_ai_queries` for records with `correctness_score >= min_rating` and non-null `generated_sql`
2. For each qualifying query, create a `query_pair` document: `Question: <question>\nSQL: <generated_sql>`
3. High-rated queries from history mining are auto-approved
4. Upsert into training corpus and create embeddings

#### Source 4: Manual Corpus

**API:** `POST /ai/training-corpus`

Administrators can manually create training documents of any `doc_type` (glossary terms, business rules, Oracle Fusion patterns). Manual documents start as unapproved and require explicit approval via `POST /ai/training-corpus/approve` before they appear in RAG retrieval.

### Re-embedding

**Celery task:** `dfminer.reembed_all`
**Service:** `TrainingPipelineService.reembed_all()`

Regenerates embeddings for all approved corpus documents. Useful after:
- Embedding model updates
- Bulk document approvals
- Periodic refresh (schedulable via Celery Beat)

The task has a 30-minute soft time limit and 2000-second hard limit for large corpora.

### Approval Workflow

```
New Document (is_approved=false)
    |
    v
POST /ai/training-corpus/approve
    |
    v
is_approved = true
approved_by = user_id
approved_at = timestamp
    |
    v
Available for RAG retrieval
```

Exceptions to the approval requirement:
- Schema-extracted documents (`source=schema_extract`) are auto-approved
- Positive-feedback query pairs are auto-approved (the user confirmed correctness)
- History-mined high-rated queries are auto-approved

### Celery Task Configuration

All training tasks share the `TrainingTask` base class with:

| Setting | Value |
|---------|-------|
| `max_retries` | 1 |
| `default_retry_delay` | 60s (120s retry on failure) |
| `acks_late` | `True` (acknowledge after completion) |
| Queue | `dfminer` |
| Worker | `df-dasm-dfminer-worker` |

---

## 4. Feedback Learning Loop

The feedback system creates a closed-loop learning pipeline: user ratings on AI-generated queries automatically produce new training data that improves future SQL generation.

### Rating System

Users submit feedback via `POST /ai/feedback` with:

| Field | Type | Description |
|-------|------|-------------|
| `rating` | `-1`, `0`, `+1` | Bad, neutral, good |
| `comment` | text (optional) | Free-form feedback |
| `corrected_sql` | text (optional) | User-corrected SQL (for negative ratings) |

### Learning Loop Flow

```
User rates AI query
    |
    +-- rating > 0 (positive)
    |       |
    |       v
    |   Auto-create query_pair (is_approved=true)
    |   Doc: "Question: <question>\nSQL: <generated_sql>"
    |   -> Immediately available for RAG
    |
    +-- rating < 0 AND corrected_sql provided
    |       |
    |       v
    |   Auto-create query_pair (is_approved=false)
    |   Doc: "Question: <question>\nSQL: <corrected_sql>\nOriginal (incorrect) SQL: <generated_sql>"
    |   -> Requires admin approval before RAG inclusion
    |
    +-- rating = 0 (neutral)
            |
            v
        No training data created
```

### Feedback Statistics

The `GET /ai/feedback-stats` endpoint provides:

- Total feedback count (positive, negative, neutral)
- Count of feedback with SQL corrections
- Query pairs created from the learning loop
- Query pairs approved by admins

### Deduplication

The feedback service checks for existing `query_pair` documents by `doc_id` before creating new ones. If a correction already exists for a query, the document text is updated rather than duplicated.

---

## 5. SQL Validation and Safety

DFMiner implements a multi-layer SQL safety system that prevents destructive operations and validates query correctness against schema metadata.

### Layer 1: DML Guard

**Service:** `dml_guard.validate_sql()`

The DML Guard is a hard block that runs before any SQL reaches the database. It:

1. Strips comments (single-line `--` and multi-line `/* */`)
2. Strips string literals (prevents keyword injection via quoted strings)
3. Scans for 16 blocked keywords:

```
INSERT, UPDATE, DELETE, DROP, CREATE, ALTER, TRUNCATE, MERGE,
GRANT, REVOKE, EXEC, EXECUTE, CALL, BEGIN, COMMIT, ROLLBACK,
SAVEPOINT, LOCK, SET
```

4. Verifies the statement begins with `SELECT` or `WITH` (CTE support)

If any blocked keyword is detected, a `DMLGuardError` is raised and the query is immediately rejected.

### Layer 2: Schema Validation

**Service:** `AISQLValidator.validate()`

After passing the DML Guard, the validator performs structural checks:

**Table existence** -- Extracts table names from `FROM` and `JOIN` clauses, checks against the Redis schema cache, then falls back to the Fusion catalog. Each missing table deducts 20 points.

**Column existence** -- For qualified references (`table.column` or `alias.column`), verifies the column exists in the cached schema. Builds an alias map from `FROM table alias` and `JOIN table alias` patterns. Each missing column deducts 10 points.

**Cartesian product detection** -- If 2+ tables appear in the `FROM` clause without explicit `JOIN` or `WHERE`-based join conditions, flags a potential Cartesian product (-15 points).

**Effective-date filter check** -- Tables with `_F` suffix (Oracle Fusion effective-dated tables) are checked for `EFFECTIVE_START_DATE`, `EFFECTIVE_END_DATE`, and `SYSDATE` references. Missing filters deduct 5 points per table.

### Scoring

| Check | Penalty |
|-------|---------|
| DML violation | -100 (immediate block) |
| No tables referenced | -30 |
| Missing table | -20 per table |
| Cartesian product | -15 |
| Missing column | -10 per column |
| Missing effective-date filter on _F table | -5 per table |

The score is clamped to the 0-100 range.

### Block Threshold

The `AI_SQL_BLOCK_THRESHOLD` setting (configurable in environment) determines the minimum score required for execution. If the validation score falls below this threshold, the response includes `blocked: true` and the frontend prevents execution.

The validator operates in **advisory mode** by default -- it reports errors, warnings, and suggestions but only blocks if the score drops below the configured threshold.

### Validation Response

```json
{
  "valid": true,
  "score": 85,
  "blocked": false,
  "errors": [],
  "warnings": ["Table PER_ALL_PEOPLE_F is effective-dated but no date filter found"],
  "suggestions": ["Add WHERE EFFECTIVE_START_DATE <= SYSDATE AND EFFECTIVE_END_DATE >= SYSDATE for PER_ALL_PEOPLE_F"],
  "tables_found": ["PER_ALL_PEOPLE_F", "PER_ALL_ASSIGNMENTS_F"],
  "tables_missing": [],
  "columns_found": ["PER_ALL_PEOPLE_F.PERSON_ID"],
  "columns_missing": []
}
```

---

## 6. Reference Table Export to DASM

DFMiner query results can be saved as reference tables in the Client Data DB for use by the DASM mapping and enrichment pipelines.

### Table Naming Convention

All DFMiner-created reference tables use the `ref_dfm_` prefix to avoid collision with DASM-native `ref_` tables. The table name is sanitized (lowercase, alphanumeric + underscores only).

### Standard Columns

Every reference table includes four standard columns alongside the data columns:

| Column | Type | Description |
|--------|------|-------------|
| `_ref_id` | SERIAL PK | Auto-incrementing primary key |
| `_extracted_at` | TIMESTAMPTZ | Timestamp of data extraction |
| `_oracle_environment` | TEXT | Source Oracle environment identifier (nullable) |
| `_is_active` | BOOLEAN | Soft-delete flag (default `true`) |

### Creation Flow

```
Completed DFMiner query (status='completed')
    |
    v
RefTableService.create_reference_table()
    |
    |-- (1) Validate: query exists, status=completed, has result_data
    |-- (2) Infer column definitions from result data (name, type, max_length, nullable)
    |-- (3) Generate DDL (drop-and-recreate on Client Data DB)
    |-- (4) Batch-insert data rows (500-row batches)
    |-- (5) Register in reference_table_definitions
    v
Reference table available in Client Data DB
```

### Registration in DASM

The table is registered in `reference_table_definitions` (Client Data DB) with:

| Field | Value |
|-------|-------|
| `reference_type` | `'dfminer_query'` |
| `source_object_name` | Main table extracted from the SQL `FROM` clause |
| `extraction_status` | `'completed'` |
| `extraction_query` | Original SQL text |
| `table_version` | `'v1'` |
| `is_active` | `true` |
| `is_system` | `false` |

The `column_definitions` and `key_columns` are stored as JSONB for schema introspection by downstream DASM services.

### DASM AI Priority Boost

Reference tables with `reference_type='dfminer_query'` receive a `+0.1` priority boost in DASM's AI mapping suggestions. This reflects the fact that DFMiner-extracted reference data is curated, query-specific, and directly relevant to the user's data conversion context.

### Upsert Behavior

If a reference table with the same `table_name` already exists:
- The physical table is dropped and recreated (DDL-level replacement)
- The `reference_table_definitions` row is updated via `ON CONFLICT (table_name) DO UPDATE`
- Column definitions, row counts, and timestamps are refreshed

---

## 7. Performance Tuning

### Redis Embedding Cache

**Service:** `EmbeddingCacheService`
**Location:** Redis DB 5 (shared with schema cache and rate limiter)

| Setting | Value |
|---------|-------|
| Key prefix | `dfminer:emb:` |
| Key format | `dfminer:emb:{doc_type}:{doc_id}` |
| TTL | 3600 seconds (1 hour) |

The cache eliminates redundant AI Gateway calls for embedding vectors:

- **Cache hit path:** `get_cached(doc_type, doc_id)` returns the vector from Redis, skipping the embedding API.
- **Cache miss path:** Vector is generated via AI Gateway, then stored with `set_cached()` and a 1-hour TTL.
- **Query embedding cache:** Search queries are also cached (`query:{hash}`) so repeated similar questions reuse the same vector.
- **Cache warming:** `warm_cache(db, top_k=100)` pre-populates Redis with the most recently accessed embeddings from the database.

### Batch Embedding Processing

The `batch_upsert()` method processes embedding creation in chunks of 20 items:

```
Input: N items
    |
    v
Split into chunks of 20
    |
    v
For each chunk:
    (1) Collect text values
    (2) Call AI Gateway /embeddings with batch input
    (3) Sort returned vectors by index
    (4) Upsert each item (create or update in DB)
    (5) Flush after each chunk
    |
    v
Return: {total, created, updated, failed, errors}
```

The chunk size of 20 balances API payload size against the number of round trips. Each chunk is independently committed, so partial failures do not roll back successfully processed items.

### Dynamic IVFFlat Index Tuning

The IVFFlat index `lists` parameter controls the number of inverted lists used for approximate nearest neighbor search. The optimal value depends on the total number of embeddings.

**Formula:** `lists = max(100, int(sqrt(row_count)))`

| Row Count | Lists | Effect |
|-----------|-------|--------|
| < 10,000 | 100 | Default minimum, broad search |
| 10,000 | 100 | sqrt(10000) = 100 |
| 100,000 | 317 | More lists, faster search |
| 1,000,000 | 1000 | High cardinality, narrow clusters |

**Reindex operation** (`POST /ai/embeddings/reindex`):

1. Read current index metadata from `pg_indexes`
2. Calculate optimal `lists` (or use the explicitly provided value)
3. Drop existing IVFFlat index
4. Create new index with tuned `lists` parameter
5. Run `ANALYZE` on the table
6. Return `{old_lists, new_lists, rows, duration_ms}`

During reindex, PGVector falls back to sequential scan for any concurrent search queries.

### Tuning Statistics

The `GET /ai/embeddings/tuning-stats` endpoint provides a unified view:

- **Embedding totals** by `doc_type` (with vector vs. without vector counts)
- **Index info** -- index name, `lists` parameter, estimated row count, full index definition
- **Cache stats** -- number of cached entries, prefix, TTL

---

## 8. API Endpoint Reference (23 Endpoints)

All endpoints are prefixed with `/api/dfminer/ai/` and require JWT authentication.

### SQL Generation (3 endpoints)

| # | Method | Path | Description |
|---|--------|------|-------------|
| 1 | `POST` | `/ai/generate-sql` | Generate Oracle Fusion SQL from a natural language prompt. Uses embedding-based RAG + schema cache for context. Returns SQL, explanation, tables used, confidence level, and query history ID. |
| 2 | `POST` | `/ai/fix-sql` | Analyze a failed SQL query and its Oracle/BIP error message, then suggest a corrected query. Returns the original SQL, fixed SQL, explanation, and list of changes made. |
| 3 | `POST` | `/ai/explain-sql` | Explain a SQL query in plain language for business users. Returns a narrative explanation, tables referenced, and operations detected (JOIN, GROUP BY, etc.). |

### Query History (2 endpoints)

| # | Method | Path | Description |
|---|--------|------|-------------|
| 4 | `GET` | `/ai/queries` | List AI query history for the current user. Supports `connection_id` filter and pagination (`skip`, `limit`). Returns items with nested feedback records. |
| 5 | `GET` | `/ai/queries/{query_id}` | Get a specific AI query by ID. Includes generated SQL, executed SQL, confidence, correctness score, execution time, and row count. |

### Feedback (3 endpoints)

| # | Method | Path | Description |
|---|--------|------|-------------|
| 6 | `POST` | `/ai/feedback` | Submit feedback on an AI-generated query. Accepts `rating` (-1/0/+1), optional `comment`, and optional `corrected_sql`. Triggers the learning loop: negative + correction creates a `query_pair` for admin approval; positive creates an auto-approved `query_pair`. |
| 7 | `GET` | `/ai/feedback/{query_id}` | List all feedback records for a specific AI query. |
| 8 | `GET` | `/ai/feedback-stats` | Get feedback statistics: total counts by rating, corrections count, query pairs created and approved. Supports optional `connection_id` filter. |

### Training Corpus (3 endpoints)

| # | Method | Path | Description |
|---|--------|------|-------------|
| 9 | `GET` | `/ai/training-corpus` | List training corpus documents. Supports `doc_type` and `is_approved` filters with pagination (`skip`, `limit` up to 200). |
| 10 | `POST` | `/ai/training-corpus` | Create a new training corpus document. Accepts `doc_type`, `doc_id`, `title`, `text`, `metadata`, and `source`. Created as unapproved by default. |
| 11 | `POST` | `/ai/training-corpus/approve` | Approve one or more training documents by ID. Sets `is_approved=true`, records `approved_by` and `approved_at`. Approved documents become available for RAG retrieval. |

### Training Pipeline (5 endpoints)

| # | Method | Path | Description |
|---|--------|------|-------------|
| 12 | `POST` | `/ai/train/schema` | Launch async Celery task to index schema metadata for a connection. Creates `table_doc`, `column_doc`, and `relationship_doc` training documents with embeddings. Returns `task_id` for tracking. |
| 13 | `POST` | `/ai/train/saved-queries` | Launch async Celery task to extract saved queries as `template_doc` training documents. Optional `connection_id` filter. Returns `task_id`. |
| 14 | `POST` | `/ai/train/history` | Launch async Celery task to mine AI query history for high-rated queries. Creates `query_pair` docs from question-SQL pairs. Accepts `connection_id` and `min_rating` filters. Returns `task_id`. |
| 15 | `POST` | `/ai/train/reembed` | Launch async Celery task to regenerate embeddings for all approved corpus documents. Useful after model updates or batch approvals. 30-minute soft time limit. |
| 16 | `GET` | `/ai/training/stats` | Get training pipeline statistics: corpus counts by doc_type (total and approved), embedding totals by type, and AI query metrics (total and rated). |

### Schema Indexing (1 endpoint)

| # | Method | Path | Description |
|---|--------|------|-------------|
| 17 | `POST` | `/ai/index-schema` | Index cached schema metadata for a connection into training corpus + embeddings (synchronous). Returns counts: `tables_indexed`, `columns_indexed`, `embeddings_created`. |

### Embeddings (4 endpoints)

| # | Method | Path | Description |
|---|--------|------|-------------|
| 18 | `GET` | `/ai/embeddings/stats` | Get embedding statistics by `doc_type`: total count and count with vectors. |
| 19 | `POST` | `/ai/embeddings/batch` | Batch-create or update embeddings for multiple documents. Processes items in chunks of 20 via AI Gateway. Returns `{total, created, updated, failed, errors}`. |
| 20 | `POST` | `/ai/embeddings/reindex` | Drop and recreate the IVFFlat index with a tuned `lists` parameter. Auto-calculates optimal value if not provided. Admin-only. Returns `{old_lists, new_lists, rows, duration_ms}`. |
| 21 | `GET` | `/ai/embeddings/tuning-stats` | Get comprehensive statistics: embedding totals, IVFFlat index metadata (name, lists param, estimated rows, definition), and Redis cache stats (cached count, prefix, TTL). |

### SQL Validation (1 endpoint)

| # | Method | Path | Description |
|---|--------|------|-------------|
| 22 | `POST` | `/ai/validate-sql` | Validate SQL against schema metadata. Runs DML guard + table/column existence + Cartesian detection + effective-date checks. Returns a correctness score (0-100), errors, warnings, suggestions, and `blocked` flag if score < `AI_SQL_BLOCK_THRESHOLD`. |

### Structured Explain (1 endpoint)

| # | Method | Path | Description |
|---|--------|------|-------------|
| 23 | `POST` | `/ai/explain` | Structured SQL explanation combining deterministic parsing (tables, columns, joins, filters, GROUP BY, ORDER BY, subquery detection, aggregation detection, ROWNUM limit) with LLM-generated business meaning. Also runs validation and returns the correctness score. |

### Query Suggestions (1 endpoint)

| # | Method | Path | Description |
|---|--------|------|-------------|
| 24 | `POST` | `/ai/suggest` | Generate follow-up query suggestions using a hybrid approach: (1) rule-based patterns from related Oracle Fusion tables and module-specific templates, (2) corpus-based matches from approved `query_pair` and `template_doc` documents, (3) LLM-generated creative suggestions. Returns up to 6 deduplicated suggestions with title, description, SQL snippet, and source (`rule`/`corpus`/`llm`). |

> **Note:** The 23 distinct endpoint registrations map to 24 rows in this table because `/ai/suggest` was added alongside the Week 23 embedding tuning endpoints. The router at `dfminer/src/api/endpoints/ai.py` wires all routes under the `/ai` prefix.

---

## Data Model Summary

### Platform DB Tables (dfminer_ prefix)

| Table | Purpose |
|-------|---------|
| `dfminer_ai_queries` | NL-to-SQL generation history (question, generated SQL, execution metrics, confidence, correctness score) |
| `dfminer_ai_feedback` | User ratings and corrections on AI queries (rating, comment, corrected_sql) |
| `dfminer_ai_training_corpus` | Training documents for RAG (doc_type, doc_id, text, approval workflow) |
| `dfminer_ai_embeddings` | PGVector embeddings (1536-dim vectors, cosine similarity search via IVFFlat) |

### Client Data DB Tables

| Table | Purpose |
|-------|---------|
| `ref_dfm_*` | DFMiner-created reference tables with standard columns (`_ref_id`, `_extracted_at`, `_oracle_environment`, `_is_active`) |
| `reference_table_definitions` | Registry row with `reference_type='dfminer_query'` for each exported reference table |

### Key Relationships

```
DFMinerAIQuery  1 --- * DFMinerAIFeedback     (ai_query_id FK, CASCADE delete)
DFMinerAIQuery  1 --- * DFMinerAITrainingCorpus (via doc_metadata.ai_query_id, application-level)
DFMinerAITrainingCorpus 1 --- 1 DFMinerAIEmbedding (via doc_type + doc_id, application-level)
```

---

## Configuration Reference

| Environment Variable | Default | Description |
|----------------------|---------|-------------|
| `AI_GATEWAY_BASE_URL` | -- | AI Gateway base URL |
| `AI_GATEWAY_API_VERSION` | -- | API version path (e.g., `v1`) |
| `AI_GATEWAY_VK_DFMINER` | -- | Virtual key for SQL generation LLM calls |
| `AI_GATEWAY_VK_EMBEDDINGS` | -- | Virtual key for embedding API calls |
| `AI_GATEWAY_TIMEOUT` | -- | HTTP timeout for AI Gateway requests |
| `AI_SQL_BLOCK_THRESHOLD` | -- | Minimum validation score to allow execution (0-100) |
| `REDIS_URL` (DB 5) | -- | Redis instance for embedding cache, schema cache, event bus |

---

## File Index

| File | Purpose |
|------|---------|
| `dfminer/src/api/endpoints/ai.py` | 23 FastAPI route handlers for the AI engine |
| `dfminer/src/services/ai_sql_service.py` | Core NL-to-SQL generation, fix, and explain logic |
| `dfminer/src/services/ai_sql_validator.py` | Multi-layer SQL validation with scoring |
| `dfminer/src/services/ai_feedback_service.py` | Feedback processing and learning loop |
| `dfminer/src/services/ai_suggest_service.py` | Hybrid query suggestion engine (rule + corpus + LLM) |
| `dfminer/src/services/embedding_service.py` | Vector embedding CRUD, search, batch upsert, index tuning |
| `dfminer/src/services/embedding_cache_service.py` | Redis-backed embedding cache (DB 5, 1hr TTL) |
| `dfminer/src/services/schema_context_builder.py` | Schema-to-document conversion and RAG context assembly |
| `dfminer/src/services/training_pipeline_service.py` | Training data orchestration from 4 sources |
| `dfminer/src/services/dml_guard.py` | DML/DDL keyword blocker (SELECT-only enforcement) |
| `dfminer/src/services/ref_table_service.py` | Reference table creation and DASM registration |
| `dfminer/src/workers/training_tasks.py` | Celery tasks for async training pipeline |
| `dfminer/src/models/ai_query.py` | `DFMinerAIQuery` SQLAlchemy model |
| `dfminer/src/models/ai_feedback.py` | `DFMinerAIFeedback` SQLAlchemy model |
| `dfminer/src/models/ai_training_corpus.py` | `DFMinerAITrainingCorpus` SQLAlchemy model |
| `dfminer/src/models/ai_embedding.py` | `DFMinerAIEmbedding` SQLAlchemy model (PGVector) |
| `dfminer/src/schemas/ai.py` | Pydantic request/response schemas for AI endpoints |
| `dfminer/src/schemas/embedding_tuning.py` | Pydantic schemas for batch embeddings and index tuning |
