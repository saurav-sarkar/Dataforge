# DataForge AI -- AI Integration API Reference

Comprehensive reference for all AI-powered endpoints across the DataForge AI platform.
Covers DASM AI Mapping, Cross-System Integration, Unified AI Dashboard, and DFMiner AI SQL Engine.

**Total: 40 AI endpoints**

---

## 1. DASM AI Mapping (12 endpoints)

AI-assisted field mapping suggestions with full lifecycle:
generate, review, accept/reject/modify, transform, reference lookup, bulk operations, and quality scoring.

All endpoints are under `/api/v1/` and require authentication.

| # | Method | Path | Description |
|---|--------|------|-------------|
| 1 | POST | `/mappings/{mapping_id}/ai-suggest` | Generate AI mapping suggestions |
| 2 | GET | `/mappings/{mapping_id}/ai-suggestions` | List suggestions for a mapping |
| 3 | GET | `/mappings/{mapping_id}/ai-suggestions/{suggestion_id}` | Get suggestion detail |
| 4 | POST | `/mappings/{mapping_id}/ai-suggestions/{suggestion_id}/accept` | Accept a suggestion |
| 5 | POST | `/mappings/{mapping_id}/ai-suggestions/{suggestion_id}/reject` | Reject a suggestion |
| 6 | POST | `/mappings/{mapping_id}/ai-suggestions/{suggestion_id}/modify` | Modify and accept a suggestion |
| 7 | POST | `/mappings/{mapping_id}/ai-suggestions/bulk-accept` | Bulk accept suggestions |
| 8 | POST | `/mappings/{mapping_id}/ai-suggest-all` | Bulk suggest all unmapped fields (async) |
| 9 | GET | `/mappings/{mapping_id}/ai-suggest-all/{task_id}/status` | Poll bulk suggest task status |
| 10 | POST | `/mappings/{mapping_id}/ai-generate-transform` | Generate transformation rule |
| 11 | POST | `/mappings/{mapping_id}/ai-resolve-reference` | Resolve reference table lookup |
| 12 | GET | `/mappings/{mapping_id}/quality-score` | Get mapping quality score (MQ1-MQ6) |

### Endpoint Details

#### POST `/mappings/{mapping_id}/ai-suggest`

Generate AI mapping suggestions for a source-to-load mapping.

**Process:**
1. Thesaurus matching (free, handles ~60% of obvious matches)
2. AI Gateway suggestions for remaining unmapped fields
3. All suggestions persisted with status `pending`
4. Returns suggestions for user review

Nothing is applied without explicit user action ("AI recommends, humans decide").

**Request body** (`AIMappingSuggestRequest`):
- `target_fields` (list[str], optional) -- Specific target fields to suggest for. Omit for all unmapped.
- `model` (str, optional) -- AI model override.
- `include_low_confidence` (bool, default false) -- Include suggestions below the confidence threshold.

**Response** (`AIMappingSuggestResponse`):
- `mapping_id`, `total_suggestions`, `suggestions[]` with confidence scores, source/target fields, mapping types.

---

#### GET `/mappings/{mapping_id}/ai-suggestions`

List all AI mapping suggestions for a mapping.

**Query parameters:**
- `status` (str, optional) -- Filter by: `pending`, `accepted`, `rejected`, `modified`.
- `min_confidence` (float, optional, 0.0-1.0) -- Minimum confidence threshold.

**Response** (`AIMappingSuggestionListResponse`):
- `mapping_id`, `total`, `suggestions[]`.

---

#### GET `/mappings/{mapping_id}/ai-suggestions/{suggestion_id}`

Get detailed information about a specific AI mapping suggestion. Validates that the suggestion belongs to the specified mapping.

---

#### POST `/mappings/{mapping_id}/ai-suggestions/{suggestion_id}/accept`

Accept a pending AI suggestion. Creates a `FieldMappingDetail` in Client Data DB and a DRAFT Rule in Platform DB.

Triggers governance hooks (non-fatal):
- Auto-tags the mapping as AI-generated.
- Checks whether approval workflow should be triggered.

**Request body** (`SuggestionAcceptRequest`): Optional overrides.

**Response** (`SuggestionAcceptResponse`):
- `suggestion_id`, `field_mapping_detail_id`, `rule_id`, `status`.

---

#### POST `/mappings/{mapping_id}/ai-suggestions/{suggestion_id}/reject`

Reject a pending AI suggestion. Requires a mandatory reason.

**Request body** (`SuggestionRejectRequest`):
- `reason` (str, required) -- Reason for rejection.

---

#### POST `/mappings/{mapping_id}/ai-suggestions/{suggestion_id}/modify`

Modify suggestion fields (source field, mapping type, transform expression, lookup table, constant value) then accept. Creates `FieldMappingDetail` + Rule with modified values.

**Request body** (`SuggestionModifyRequest`):
- Any subset of: `source_field`, `mapping_type`, `transform_expression`, `lookup_table`, `constant_value`.

---

#### POST `/mappings/{mapping_id}/ai-suggestions/bulk-accept`

Accept multiple suggestions in a single operation. Supports filtering by IDs, batch, or confidence threshold.

Triggers governance hooks (non-fatal) after completion.

**Request body** (`BulkAcceptRequest`):
- `suggestion_ids` (list[UUID], optional) -- Specific IDs to accept.
- `batch_id` (UUID, optional) -- Accept all in a batch.
- `min_confidence` (float, optional) -- Accept all above threshold.

**Response** (`BulkAcceptResponse`):
- `accepted_count`, `skipped_count`, `errors[]`.

---

#### POST `/mappings/{mapping_id}/ai-suggest-all`

Queue a Celery task to generate AI suggestions for all unmapped target fields in batches. Returns immediately with a task ID for polling.

**Request body** (`BulkSuggestRequest`):
- `model` (str, optional) -- AI model override.
- `include_low_confidence` (bool, default false).
- `batch_size` (int, optional) -- Fields per batch.

**Response** (`BulkSuggestTaskResponse`):
- `task_id`, `mapping_id`, `total_target_fields`, `status` ("queued").

---

#### GET `/mappings/{mapping_id}/ai-suggest-all/{task_id}/status`

Check progress of a running bulk suggest Celery task.

**Response** (`BulkSuggestStatusResponse`):
- `task_id`, `state` (PENDING/PROGRESS/SUCCESS/FAILURE), `current`, `total`, `percent`, `result`, `error`.

---

#### POST `/mappings/{mapping_id}/ai-generate-transform`

Generate a transformation rule for a source-to-target field pair. Tries deterministic patterns first (date format, case conversion, concatenation), falls back to AI for complex transforms.

**Request body** (`TransformGenerateRequest`):
- `source_field`, `target_field`, `source_type`, `target_type`, `sample_data` (list).

**Response** (`TransformGenerateResponse`):
- `transform_expression`, `transform_type`, `confidence`, `explanation`.

---

#### POST `/mappings/{mapping_id}/ai-resolve-reference`

Resolve the best reference/lookup table for a target field. Scores candidates deterministically based on name similarity and column overlap, falls back to AI for ambiguous cases.

**Request body** (`ReferenceResolveRequest`):
- `target_field_name`, `target_field_type`, `mapping_id`.

**Response** (`ReferenceResolveResponse`):
- `reference_table`, `lookup_column`, `display_column`, `confidence`, `candidates[]`.

---

#### GET `/mappings/{mapping_id}/quality-score`

Compute a six-dimension quality score for a mapping.

**Dimensions (MQ1-MQ6):**
- **MQ1** -- Field completeness (% of target fields mapped)
- **MQ2** -- Required field coverage (% of required fields mapped)
- **MQ3** -- AI confidence (average confidence of AI suggestions)
- **MQ4** -- Rule coverage (% of mapped fields with rules)
- **MQ5** -- Reference coverage (% of lookup fields with reference tables)
- **MQ6** -- Transform coverage (% of type-mismatched fields with transforms)

**Response** (`MappingQualityScoreResponse`):
- `overall_score`, `dimensions{}`, `grade` (A-F), `recommendations[]`.

---

### Governance Hooks

The following governance actions are triggered automatically (non-fatal) when suggestions are accepted:

- **Auto-tag**: Tags the mapping as `ai-generated` via `MappingGovernanceIntegrationService.tag_mapping_as_ai_generated()`.
- **Approval check**: Evaluates whether the mapping now requires approval via `MappingGovernanceIntegrationService.check_and_trigger_approval()`.

These are internal hooks within the accept and bulk-accept endpoints, not standalone API endpoints.

---

## 2. DASM Cross-System Integration (2 endpoints)

Bridge between DFMiner and DASM for reference table sharing and integration status monitoring.

All endpoints are under `/api/v1/cross-system/` and require authentication.

| # | Method | Path | Description |
|---|--------|------|-------------|
| 1 | GET | `/cross-system/dfminer-ref-tables` | List DFMiner-exported reference tables |
| 2 | GET | `/cross-system/bridge-status` | Aggregate bridge status |

### Endpoint Details

#### GET `/cross-system/dfminer-ref-tables`

List reference tables exported by DFMiner into Client Data DB. These tables use the `ref_dfm_` prefix to distinguish them from DASM-native reference tables.

**Query parameters:**
- `active_only` (bool, default true) -- Only return active reference tables.

**Response** (`DFMinerRefTableListResponse`):
- `total`, `tables[]` with table name, row count, extraction timestamp, Oracle environment, active status.

---

#### GET `/cross-system/bridge-status`

Get aggregate DFMiner-to-DASM integration bridge status. Reports on reference table counts, freshness, and connection health.

**Response** (`CrossSystemBridgeStatusResponse`):
- `total_ref_tables`, `active_ref_tables`, `total_rows`, `last_sync`, `health_status`.

---

## 3. DASM Unified AI Dashboard (3 endpoints)

Combined analytics dashboard for AI usage across both DFMiner and DASM modules.

All endpoints are under `/api/v1/ai-dashboard/` and require authentication.

| # | Method | Path | Description |
|---|--------|------|-------------|
| 1 | GET | `/ai-dashboard/unified` | Combined AI dashboard |
| 2 | GET | `/ai-dashboard/dfminer-metrics` | DFMiner AI metrics |
| 3 | GET | `/ai-dashboard/dasm-mapping-metrics` | DASM mapping AI metrics |

### Endpoint Details

#### GET `/ai-dashboard/unified`

Get unified AI dashboard combining DFMiner SQL generation metrics and DASM mapping suggestion metrics in a single response.

**Query parameters:**
- `days` (int, 1-365, default 30) -- Reporting period in days.

**Response** (`UnifiedAIDashboardResponse`):
- Combined metrics from both DFMiner and DASM AI subsystems.

---

#### GET `/ai-dashboard/dfminer-metrics`

Get DFMiner AI query engine metrics: SQL generation counts, accuracy rates, feedback scores, training corpus size.

**Query parameters:**
- `days` (int, 1-365, default 30) -- Reporting period in days.

**Response** (`DFMinerAIMetrics`):
- Generation counts, fix counts, confidence distribution, feedback ratings.

---

#### GET `/ai-dashboard/dasm-mapping-metrics`

Get DASM AI mapping suggestion metrics: suggestion counts, acceptance rates, rejection reasons, quality score distribution.

**Query parameters:**
- `days` (int, 1-365, default 30) -- Reporting period in days.

**Response** (`DASMAIMappingMetrics`):
- Suggestion counts by status, acceptance rate, average confidence, quality score trends.

---

## 4. DFMiner AI (23 endpoints)

Natural language to SQL generation, query explanation, feedback loop, training pipeline, schema indexing, embedding management, validation, and query suggestions.

All endpoints are under `/api/dfminer/ai/` and require authentication.

### 4.1 SQL Generation (3 endpoints)

| # | Method | Path | Description |
|---|--------|------|-------------|
| 1 | POST | `/ai/generate-sql` | Generate SQL from natural language |
| 2 | POST | `/ai/fix-sql` | Fix a failed SQL query |
| 3 | POST | `/ai/explain-sql` | Explain SQL in plain language |

#### POST `/ai/generate-sql`

Generate Oracle Fusion SQL from a natural language prompt. Uses cached schema metadata and embedding-based RAG for context enrichment.

**Request body** (`GenerateSQLRequest`):
- `prompt` (str, required) -- Natural language question.
- `connection_id` (str, required) -- Target Oracle connection.
- `table_hint` (str, optional) -- Hint for which table(s) to query.

**Response** (`GenerateSQLResponse`):
- `query_id`, `sql`, `tables_used[]`, `confidence`, `explanation`.

---

#### POST `/ai/fix-sql`

Suggest a fix for a failed SQL query. Analyzes the error message and SQL structure to provide a corrected query.

**Request body** (`FixSQLRequest`):
- `sql` (str, required) -- The failed SQL.
- `error_message` (str, required) -- The Oracle error message.
- `connection_id` (str, required).

**Response** (`FixSQLResponse`):
- `fixed_sql`, `changes_made[]`, `explanation`.

---

#### POST `/ai/explain-sql`

Explain a SQL query in plain, non-technical language.

**Request body** (`ExplainSQLRequest`):
- `sql` (str, required) -- The SQL to explain.
- `connection_id` (str, optional).

**Response** (`ExplainSQLResponse`):
- `explanation` (str).

---

### 4.2 Query History (2 endpoints)

| # | Method | Path | Description |
|---|--------|------|-------------|
| 4 | GET | `/ai/queries` | List AI query history |
| 5 | GET | `/ai/queries/{query_id}` | Get AI query detail |

#### GET `/ai/queries`

List AI query history for the current user. Paginated with optional connection filter.

**Query parameters:**
- `connection_id` (str, optional) -- Filter by connection.
- `skip` (int, default 0), `limit` (int, default 20, max 100).

**Response** (`AIQueryHistoryListResponse`):
- `items[]`, `total`, `skip`, `limit`.

---

#### GET `/ai/queries/{query_id}`

Get a specific AI query record by ID. Restricted to the current user's queries.

---

### 4.3 Feedback (3 endpoints)

| # | Method | Path | Description |
|---|--------|------|-------------|
| 6 | POST | `/ai/feedback` | Submit feedback on an AI query |
| 7 | GET | `/ai/feedback/{query_id}` | List feedback for a query |
| 8 | GET | `/ai/feedback-stats` | Get feedback statistics |

#### POST `/ai/feedback`

Submit feedback on an AI-generated query (rating + optional correction). Triggers the learning loop: negative feedback with a corrected SQL creates a `query_pair` training document for admin approval.

**Request body** (`FeedbackCreateRequest`):
- `ai_query_id` (str, required) -- The AI query to provide feedback on.
- `rating` (int, required) -- Rating value.
- `comment` (str, optional) -- Free-text comment.
- `corrected_sql` (str, optional) -- User-corrected SQL (triggers training doc creation).

---

#### GET `/ai/feedback/{query_id}`

List all feedback entries for a specific AI query.

---

#### GET `/ai/feedback-stats`

Get feedback statistics and learning loop metrics.

**Query parameters:**
- `connection_id` (str, optional) -- Filter by connection.

**Response** (`FeedbackStatsResponse`):
- Total feedback count, average rating, correction rate, training docs generated.

---

### 4.4 Training Corpus (3 endpoints)

| # | Method | Path | Description |
|---|--------|------|-------------|
| 9 | GET | `/ai/training-corpus` | List training corpus documents |
| 10 | POST | `/ai/training-corpus` | Create a training corpus document |
| 11 | POST | `/ai/training-corpus/approve` | Approve documents for AI context |

#### GET `/ai/training-corpus`

List training corpus documents with optional filters.

**Query parameters:**
- `doc_type` (str, optional) -- Filter by document type (e.g., `table`, `column`, `query_pair`, `template`).
- `is_approved` (bool, optional) -- Filter by approval status.
- `skip` (int, default 0), `limit` (int, default 50, max 200).

---

#### POST `/ai/training-corpus`

Create a new training corpus document (manual entry or from template).

**Request body** (`TrainingCorpusCreateRequest`):
- `doc_type`, `doc_id`, `title`, `text`, `metadata`, `source`.

---

#### POST `/ai/training-corpus/approve`

Approve training documents for inclusion in AI context (RAG retrieval). Only approved documents are used during SQL generation.

**Request body** (`TrainingCorpusApproveRequest`):
- `doc_ids` (list[str], required) -- Document IDs to approve.

**Response:**
- `approved_count` (int).

---

### 4.5 Training Pipeline (5 endpoints)

| # | Method | Path | Description |
|---|--------|------|-------------|
| 12 | POST | `/ai/train/schema` | Train from schema metadata (async) |
| 13 | POST | `/ai/train/saved-queries` | Train from saved queries (async) |
| 14 | POST | `/ai/train/history` | Train from AI query history (async) |
| 15 | POST | `/ai/train/reembed` | Re-embed all approved documents (async) |
| 16 | GET | `/ai/training/stats` | Get training pipeline statistics |

#### POST `/ai/train/schema`

Launch async Celery task to train from schema metadata for a connection. Creates table, column, and relationship training documents with embeddings.

**Request body** (`TrainSchemaRequest`):
- `connection_id` (str, required).

**Response** (`TrainingTaskResponse`):
- `task_id`, `task_type` ("train_schema"), `status` ("queued"), `message`.

---

#### POST `/ai/train/saved-queries`

Launch async training from user-saved SQL queries. Creates template documents with embeddings from the saved query library.

**Request body** (`TrainSavedQueriesRequest`):
- `connection_id` (str, optional).

---

#### POST `/ai/train/history`

Launch async training from AI query history. Mines high-rated queries and creates `query_pair` training documents.

**Request body** (`TrainFromHistoryRequest`):
- `connection_id` (str, optional).
- `min_rating` (int, optional) -- Minimum feedback rating to include.

---

#### POST `/ai/train/reembed`

Launch async re-embedding of all approved training corpus documents. Useful after model updates or batch approvals.

No request body required.

---

#### GET `/ai/training/stats`

Get training pipeline statistics: corpus document counts by type, embedding totals, query accuracy metrics.

**Response** (`TrainingStatsResponse`):
- Document counts by type, embedding count, latest training run info.

---

### 4.6 Schema Indexing (1 endpoint)

| # | Method | Path | Description |
|---|--------|------|-------------|
| 17 | POST | `/ai/index-schema` | Index schema into training corpus + embeddings |

#### POST `/ai/index-schema`

Index the cached schema for a connection into training corpus documents and vector embeddings for semantic search.

**Request body** (`SchemaIndexRequest`):
- `connection_id` (str, required).

**Response** (`SchemaIndexResponse`):
- `connection_id`, `tables_indexed`, `columns_indexed`, `embeddings_created`, `message`.

---

### 4.7 Embeddings (4 endpoints)

| # | Method | Path | Description |
|---|--------|------|-------------|
| 18 | GET | `/ai/embeddings/stats` | Get embedding statistics |
| 19 | POST | `/ai/embeddings/batch` | Batch create/update embeddings |
| 20 | POST | `/ai/embeddings/reindex` | Reindex IVFFlat with tuned params |
| 21 | GET | `/ai/embeddings/tuning-stats` | Get comprehensive embedding + cache stats |

#### GET `/ai/embeddings/stats`

Get basic statistics about stored embeddings: total count, breakdown by document type.

---

#### POST `/ai/embeddings/batch`

Batch-create or update embeddings for multiple documents. Processes items in chunks of 20 via the AI Gateway.

**Request body:**
- `items` (list[dict]) -- Documents to embed, each with `doc_id`, `text`, `metadata`.

**Response** (`BatchEmbeddingResponse`):
- `total`, `created`, `updated`, `failed`.

---

#### POST `/ai/embeddings/reindex`

Drop and recreate the IVFFlat vector index with a tuned `lists` parameter. Admin-only operation. During reindex, searches fall back to sequential scan.

**Query parameters:**
- `lists` (int, optional) -- IVFFlat lists parameter. Auto-calculated from data size if omitted.

---

#### GET `/ai/embeddings/tuning-stats`

Get comprehensive embedding statistics including totals by document type, index information (type, lists, size), and Redis cache statistics.

**Response** (`EmbeddingTuningStatsResponse`):
- `total_embeddings`, `by_doc_type{}`, `index_info{}`, `cache_stats{}`.

---

### 4.8 SQL Validation (1 endpoint)

| # | Method | Path | Description |
|---|--------|------|-------------|
| 22 | POST | `/ai/validate-sql` | Validate AI-generated SQL against schema |

#### POST `/ai/validate-sql`

Validate AI-generated SQL against schema metadata. Returns a correctness score (0-100) with errors, warnings, and suggestions. Advisory by default; blocks execution if the score falls below `AI_SQL_BLOCK_THRESHOLD`.

**Request body** (`ValidateSQLRequest`):
- `sql` (str, required) -- The SQL to validate.
- `connection_id` (str, required) -- Connection whose schema to validate against.

**Response** (`ValidateSQLResponse`):
- `score` (int, 0-100), `valid` (bool), `blocked` (bool), `errors[]`, `warnings[]`, `suggestions[]`.

---

### 4.9 Structured Explain (1 endpoint)

| # | Method | Path | Description |
|---|--------|------|-------------|
| 23 | POST | `/ai/explain` | Structured SQL explanation |

#### POST `/ai/explain`

Structured SQL explanation combining deterministic SQL parsing with LLM-generated business meaning. Also runs validation to provide a correctness score.

**Three-step process:**
1. Parse SQL structure (deterministic) -- extracts tables, joins, filters, aggregations.
2. Get LLM explanation (business meaning) -- plain-language description of what the query does.
3. Run validation -- schema correctness score.

**Request body** (`StructuredExplainRequest`):
- `sql` (str, required).
- `connection_id` (str, optional).

**Response** (`StructuredExplainResponse`):
- `structure` (tables, joins, filters, group_by, order_by, subqueries).
- `explanation`, `business_meaning`.
- `tables_referenced[]`, `operations[]` (JOIN, FILTER, GROUP BY, etc.).
- `validation` (embedded `ValidateSQLResponse`).

---

### 4.10 Query Suggestions (1 endpoint)

| # | Method | Path | Description |
|---|--------|------|-------------|
| 24 | POST | `/ai/suggest` | Generate follow-up query suggestions |

#### POST `/ai/suggest`

Generate follow-up query suggestions based on current context. Uses a hybrid approach: rule-based patterns + training corpus matching + LLM generation.

**Request body** (`SuggestQueriesRequest`):
- `sql` (str, optional) -- Current SQL context.
- `connection_id` (str, required).
- `question` (str, optional) -- Current natural language question.

**Response** (`SuggestQueriesResponse`):
- `suggestions[]` -- Each with `title`, `description`, `sql`, `confidence`.

---

## Endpoint Summary

| Module | Category | Count |
|--------|----------|-------|
| DASM | AI Mapping | 12 |
| DASM | Cross-System Integration | 2 |
| DASM | Unified AI Dashboard | 3 |
| DFMiner | AI SQL Engine | 23 |
| **Total** | | **40** |

## Authentication

- **DASM endpoints** (`/api/v1/`): JWT bearer token via `Authorization: Bearer <token>`. Uses `get_current_user_id` or `get_current_user` dependency.
- **DFMiner endpoints** (`/api/dfminer/`): JWT bearer token via `Authorization: Bearer <token>`. Uses `get_current_user_id` dependency.

All AI endpoints are audit-logged (DFMiner logs to `dfminer_audit_log`; DASM logs to platform audit trail).

## Related Documentation

- `docs/AI/AI_Mapping_Guide.md` -- AI mapping workflow guide
- `docs/AI/DataForgeAI-AI-Integration-Implementation-Plan.md` -- Implementation plan
- `docs/AI/DataForgeAI-AI-Query-Engine-v1.2-Engineering-Guide.md` -- DFMiner AI engineering guide
- `docs/AI/DataForgeAI-AI-Query-Engine-v1.4-AI-Safety-Governance-Spec.md` -- AI safety and governance spec
- `docs/AI/DataForgeAI-AI-Query-Engine-v1.5-AI-Accuracy-Benchmark-Spec.md` -- AI accuracy benchmark spec
