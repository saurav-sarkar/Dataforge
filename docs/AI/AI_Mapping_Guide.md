# DataForge AI -- AI-Assisted Field Mapping Guide

**Module:** DASM (Data Conversion & Governance Workbench)
**Version:** Week 23
**Last Updated:** 2026-02-27

---

## Table of Contents

1. [Overview](#1-overview)
2. [Thesaurus Matching](#2-thesaurus-matching)
3. [AI Gateway Suggestions](#3-ai-gateway-suggestions)
4. [Suggestion Lifecycle](#4-suggestion-lifecycle)
5. [Transform Generation](#5-transform-generation)
6. [Reference Resolution](#6-reference-resolution)
7. [Bulk Operations](#7-bulk-operations)
8. [Quality Scoring](#8-quality-scoring)
9. [Governance Integration](#9-governance-integration)
10. [API Reference](#10-api-reference)

---

## 1. Overview

DASM's AI-assisted field mapping accelerates Oracle Fusion ERP data conversions by automating the mapping of source fields to load (target) fields. The workflow combines deterministic techniques (thesaurus matching, pattern-based transforms) with AI-powered suggestions to achieve high-accuracy mappings at scale.

**Typical mapping workflow:**

1. Source table is profiled and its schema extracted.
2. Load table definition (Oracle Fusion target) is registered with expected columns.
3. A `source_to_load_mapping` record is created linking the two tables.
4. DASM runs AI-assisted suggestion generation on unmapped fields.
5. Users review, accept, reject, or modify each suggestion.
6. Transform expressions and reference lookups are generated for accepted mappings.
7. A quality score is computed across six dimensions.
8. Governance gates enforce approval before deployment.

The system is designed for enterprise-scale migrations where hundreds of entities and thousands of fields must be mapped accurately, with full auditability of every decision.

---

## 2. Thesaurus Matching

Before invoking the AI model, DASM applies a deterministic thesaurus matching layer. This catches straightforward mappings instantly without consuming AI resources.

### How It Works

- **Abbreviation expansion:** Common ERP abbreviations are expanded for comparison (e.g., `ADDR` -> `ADDRESS`, `OU` -> `OPERATING_UNIT`, `BU` -> `BUSINESS_UNIT`, `PO` -> `PURCHASE_ORDER`, `GL` -> `GENERAL_LEDGER`).
- **Synonym resolution:** Source field names are matched against a synonym dictionary tuned for Oracle Fusion naming conventions (e.g., `VENDOR` <-> `SUPPLIER`, `CUSTOMER_NUM` <-> `ACCOUNT_NUMBER`, `DEPT` <-> `DEPARTMENT`).
- **Oracle Fusion conventions:** Target fields follow Oracle Fusion naming patterns such as `FLEX_VALUE`, `ATTRIBUTE1`-`ATTRIBUTE30` (DFF segments), `SEGMENT1`-`SEGMENT30` (KFF segments), and standard `_ID` / `_CODE` / `_NAME` suffixes.
- **Normalized comparison:** Both source and target field names are lowercased, stripped of underscores/hyphens/spaces, and compared using Levenshtein distance with a configurable similarity threshold (default: 0.85).

### Match Confidence

Thesaurus matches receive a confidence score between 0.80 and 1.00:

| Match Type | Confidence |
|---|---|
| Exact name match (after normalization) | 1.00 |
| Abbreviation expansion match | 0.95 |
| Synonym match | 0.90 |
| Fuzzy match (Levenshtein >= threshold) | 0.80 - 0.89 |

Fields that do not meet the thesaurus threshold are forwarded to the AI Gateway.

---

## 3. AI Gateway Suggestions

For fields that thesaurus matching cannot resolve, DASM sends a structured prompt to the AI Gateway.

### Model

All AI mapping suggestions use **claude-sonnet-4-20250514** via the centralized AI Gateway. The gateway manages rate limiting, token budgeting, and provider failover.

### Prompt Structure

The prompt is constructed from:

1. **Source context** -- Source field name, data type, sample values (up to 10), null percentage, distinct count, and column profile statistics.
2. **Target context** -- Full list of unmapped load table fields with their data types, descriptions, and required/optional status.
3. **Mapping context** -- Already-accepted mappings for the same source-to-load mapping (provides pattern hints).
4. **Domain hint** -- The Oracle Fusion entity type (e.g., `AP_INVOICES`, `GL_JOURNALS`, `PER_ALL_PEOPLE`) to constrain suggestions to domain-relevant fields.

### Response Format

The AI returns a ranked list of up to 3 candidate target fields per source field, each with:

- `target_field_name` -- Suggested load table column.
- `confidence` -- Float between 0.0 and 1.0.
- `reasoning` -- Brief explanation of why this mapping is suggested.
- `transform_hint` -- Optional transform pattern recommendation (e.g., `DATE_FORMAT`, `LOOKUP`).

### Confidence Scoring

AI confidence scores are calibrated against historical acceptance rates:

| Confidence Range | Interpretation |
|---|---|
| 0.90 - 1.00 | High confidence -- auto-accept candidate (if enabled) |
| 0.70 - 0.89 | Medium confidence -- recommended for review |
| 0.50 - 0.69 | Low confidence -- requires manual validation |
| Below 0.50 | Not suggested -- field flagged as unmappable |

---

## 4. Suggestion Lifecycle

Each AI suggestion follows a strict state machine:

```
                  +----------+
                  | PENDING  |
                  +----+-----+
                       |
          +------------+------------+
          |            |            |
     +----v----+  +----v----+  +---v------+
     | ACCEPTED|  | REJECTED|  | MODIFIED |
     +---------+  +---------+  +----------+
```

### States

- **PENDING** -- Suggestion has been generated but not yet reviewed. Visible in the review queue.
- **ACCEPTED** -- User confirmed the suggestion as-is. The field mapping detail record is created or updated. Triggers transform generation if a `transform_hint` was provided.
- **REJECTED** -- User dismissed the suggestion. The rejection reason is recorded for model feedback. The field remains unmapped and can receive new suggestions.
- **MODIFIED** -- User accepted the suggestion with changes (different target field, adjusted transform, etc.). The original suggestion and the user's modification are both recorded for audit.

### Audit Trail

Every state transition is logged with:

- Timestamp
- User ID
- Previous and new state
- Modification details (for MODIFIED transitions)
- Original AI confidence and reasoning

---

## 5. Transform Generation

Once a field mapping is accepted, DASM generates a transform expression to convert source data into the target format. The system uses deterministic pattern matching first, falling back to AI generation for complex cases.

### Deterministic Transform Patterns

DASM supports 15+ built-in transform patterns:

| Pattern | Description | Example |
|---|---|---|
| `DATE_FORMAT` | Date/datetime format conversion | `TO_DATE(src, 'DD-MON-YYYY')` |
| `UPPER` | Convert to uppercase | `UPPER(SUPPLIER_NAME)` |
| `LOWER` | Convert to lowercase | `LOWER(email_address)` |
| `TRIM` | Remove leading/trailing whitespace | `TRIM(BOTH FROM address_line)` |
| `CONCAT` | Concatenate multiple source fields | `CONCAT(first_name, ' ', last_name)` |
| `SPLIT` | Extract substring by delimiter/position | `SPLIT_PART(full_name, ' ', 1)` |
| `PAD` | Left/right pad to fixed width | `LPAD(account_code, 10, '0')` |
| `LOOKUP` | Reference table lookup | `LOOKUP(ref_countries, iso_code, country_name)` |
| `REPLACE` | String replacement | `REPLACE(phone, '-', '')` |
| `SUBSTRING` | Extract by position and length | `SUBSTRING(postal_code, 1, 5)` |
| `COALESCE` | Fallback chain for nullable fields | `COALESCE(mobile, home_phone, office_phone)` |
| `CAST` | Explicit type conversion | `CAST(amount AS NUMERIC(15,2))` |
| `CASE_MAP` | Conditional value mapping | `CASE status WHEN 'A' THEN 'Active' ...` |
| `DEFAULT` | Static default value | `'USD'` (for currency code) |
| `ROUND` | Numeric rounding | `ROUND(unit_price, 2)` |
| `NULLIF` | Convert sentinel values to NULL | `NULLIF(value, 'N/A')` |

### Pattern Selection Logic

1. **Data type analysis** -- Source and target data types are compared. Mismatches trigger type-specific patterns (e.g., string-to-date triggers `DATE_FORMAT`).
2. **Sample value inspection** -- Source sample values are analyzed for patterns (e.g., mixed case triggers `UPPER`, leading/trailing spaces trigger `TRIM`).
3. **Target constraints** -- Oracle Fusion target field constraints (max length, required, allowed values) inform padding, truncation, and default patterns.

### AI Fallback

When no deterministic pattern matches (e.g., complex business logic, multi-field derivations, conditional transformations based on data content), the AI Gateway generates a custom transform expression. AI-generated transforms are always marked with `ai_generated=true` and require explicit user approval.

---

## 6. Reference Resolution

Many Oracle Fusion fields require lookup values from reference tables (e.g., country codes, currency codes, legal entity IDs). DASM's reference resolution identifies which reference table and column should be used for a given mapping.

### Fuzzy Scoring Algorithm

Reference resolution uses a weighted scoring algorithm:

**Total Score = (Table Name Relevance x 0.30) + (Column Name Matching x 0.70)**

#### Table Name Relevance (30% weight)

- Normalized comparison of the reference table name against the target field's domain context.
- Tokens from the target field name (e.g., `COUNTRY_CODE` yields `country`, `code`) are matched against reference table names.
- Exact token match scores 1.0; partial match uses Levenshtein similarity.

#### Column Name Matching (70% weight)

- Each column in the candidate reference table is compared against both the source field name and the target field name.
- The best-matching column pair (lookup key + return value) determines the column score.
- Columns with names like `code`, `id`, `value`, `name`, `description` receive a **key column boost** of +0.15 since these are the most common lookup/return patterns.

#### Priority Adjustments

- **DFMiner reference tables** (prefix `ref_dfm_`) receive a **+0.1 bonus** to their total score. These tables contain fresh extracts from the live Oracle Fusion environment and are more likely to have current, accurate reference data.
- **AI fallback**: When the top-scoring reference table has a score below 0.5, or when multiple candidates score within 0.05 of each other (ambiguous), the AI Gateway is consulted to disambiguate. The AI receives the candidate list with scores, source/target field context, and sample values.

### Resolution Output

A successful reference resolution produces:

- `reference_table_id` -- UUID of the selected reference table.
- `lookup_column` -- Column used as the join key.
- `return_column` -- Column whose value is returned.
- `match_score` -- The computed fuzzy score (0.0 to 1.0).
- `resolution_method` -- One of `fuzzy`, `ai`, or `manual`.

---

## 7. Bulk Operations

For large mappings with hundreds of unmapped fields, DASM supports bulk AI suggestion generation via Celery async tasks.

### Execution Flow

1. **Trigger** -- User calls `POST /mappings/{id}/ai-suggest-bulk`. The endpoint validates the mapping exists and has unmapped fields.
2. **Task dispatch** -- A Celery task is enqueued. The endpoint returns immediately with a `task_id`.
3. **Processing** -- The Celery worker processes fields in batches (configurable batch size, default 20 fields per AI request). Each batch result is committed to the database as it completes (group-level checkpointing).
4. **Polling** -- The frontend polls `GET /mappings/{id}/ai-suggest-bulk/{task_id}` at regular intervals (default: 3 seconds). The response includes:
   - `status` -- One of `PENDING`, `PROCESSING`, `COMPLETED`, `FAILED`.
   - `progress` -- Fields processed / total fields.
   - `suggestions_generated` -- Count of suggestions created so far.
   - `errors` -- List of any per-field errors.

### Concurrency Control

Bulk suggestion tasks respect the `MAX_CONCURRENT_RULE_EXECUTIONS` system setting (workers category, default 2). If the worker pool is at capacity, the Celery task self-retries every 30 seconds until a slot is available. Duplicate detection prevents parallel bulk runs on the same mapping.

### Retry and Resume

If a bulk task fails mid-execution (worker crash, AI Gateway timeout), it can be re-triggered. The task detects which fields already have PENDING suggestions and skips them, effectively resuming from where it left off.

---

## 8. Quality Scoring

Every source-to-load mapping has a **Mapping Quality Score** computed across six dimensions. The score provides a single metric for mapping readiness and drives governance approval gates.

### Dimensions

| Code | Dimension | Weight | Description |
|---|---|---|---|
| MQ1 | Field Completeness | 25% | Percentage of source fields that have been mapped to a target field. |
| MQ2 | Required Field Coverage | 25% | Percentage of required (non-nullable) target fields that have a mapping. A mapping with all required fields covered scores 1.0. |
| MQ3 | AI Confidence Average | 15% | Mean confidence score across all AI-assisted mappings. Manual mappings are treated as 1.0 confidence. |
| MQ4 | Rule Coverage | 15% | Percentage of mapped fields that have at least one qualification or transformation rule assigned. |
| MQ5 | Reference Resolution | 10% | Percentage of lookup-type fields that have a resolved reference table. |
| MQ6 | Transform Coverage | 10% | Percentage of mapped fields that have a transform expression defined. |

### Composite Score Calculation

```
Quality Score = (MQ1 x 0.25) + (MQ2 x 0.25) + (MQ3 x 0.15)
              + (MQ4 x 0.15) + (MQ5 x 0.10) + (MQ6 x 0.10)
```

Each dimension is a value between 0.0 and 1.0. The composite score is also 0.0 to 1.0.

### Grade Assignment

| Grade | Score Range | Status |
|---|---|---|
| A | 0.90 - 1.00 | Excellent -- ready for deployment |
| B | 0.80 - 0.89 | Good -- minor gaps, review recommended |
| C | 0.70 - 0.79 | Acceptable -- several gaps need attention |
| D | 0.60 - 0.69 | Below standard -- significant work remaining |
| E | 0.40 - 0.59 | Poor -- major gaps across multiple dimensions |
| F | 0.00 - 0.39 | Failing -- mapping is largely incomplete |

### Approval Gates

Quality grades are used as governance gates:

- **Grade A or B** -- Eligible for approval and deployment.
- **Grade C** -- Requires explicit justification to proceed.
- **Grade D, E, or F** -- Blocks approval. Mapping must be improved before it can advance.

---

## 9. Governance Integration

DASM's governance system integrates with AI mapping to provide automated tagging and approval workflows.

### Auto-Tagging

When AI suggestions are accepted or quality scores change, the system can automatically apply governance tags:

- **`ai-mapped`** -- Applied when a field mapping was created from an AI suggestion.
- **`ai-transformed`** -- Applied when a transform expression was AI-generated.
- **`high-confidence`** -- Applied when the AI suggestion confidence was >= 0.90.
- **`needs-review`** -- Applied when the AI suggestion confidence was between 0.50 and 0.69.
- **`reference-resolved`** -- Applied when a reference table was automatically resolved.

Tags are stored in the `mapping_tags` table (Platform DB) and are visible in the governance dashboard.

### Approval Triggers

The governance system monitors quality score changes and triggers approval workflows:

- **Grade improvement to A or B** -- Notifies the assigned approver that the mapping is ready for review.
- **Grade degradation** (e.g., B to C after a mapping modification) -- Revokes any existing approval and flags the mapping for re-review.
- **Bulk acceptance completion** -- When a bulk AI suggestion task completes and all suggestions are reviewed, the quality score is recomputed and an approval check is triggered.

### Approval Flow

1. Quality score computed or recomputed.
2. `POST /mappings/{id}/governance/check-approval` evaluates the current grade against the approval threshold.
3. If eligible, the mapping version is submitted for approval.
4. Approver reviews the mapping, tags, and quality breakdown.
5. Approved mappings can be deployed to target environments via the deployment pipeline.

All governance actions (tag changes, approval requests, approvals, rejections) are recorded in `mapping_changelogs` for full audit traceability.

---

## 10. API Reference

All endpoints are prefixed with `/api/v1`. Authentication via JWT Bearer token is required.

### AI Suggestion Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/mappings/{id}/ai-suggest` | Generate AI suggestions for unmapped fields in a single mapping. Runs thesaurus matching first, then AI Gateway for remaining fields. Returns the list of generated suggestions. |
| `GET` | `/mappings/{id}/ai-suggestions` | List all AI suggestions for a mapping. Supports filtering by `status` (pending, accepted, rejected, modified) and pagination (`skip`, `limit`). |
| `POST` | `/mappings/{id}/ai-suggestions/{sid}/accept` | Accept a specific suggestion. Creates or updates the field mapping detail. Optionally triggers transform generation. |
| `POST` | `/mappings/{id}/ai-suggestions/{sid}/reject` | Reject a specific suggestion. Accepts an optional `reason` in the request body for audit purposes. |
| `POST` | `/mappings/{id}/ai-suggestions/{sid}/modify` | Accept a suggestion with modifications. Request body includes the modified target field, transform, or other overrides. |

### Transform and Reference Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/mappings/{id}/ai-generate-transform` | Generate transform expressions for accepted mappings that lack transforms. Uses deterministic patterns first, AI fallback for complex cases. |
| `POST` | `/mappings/{id}/ai-resolve-reference` | Resolve reference tables for lookup-type fields. Uses the fuzzy scoring algorithm with AI fallback for ambiguous cases. |

### Bulk Operations Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/mappings/{id}/ai-suggest-bulk` | Trigger bulk AI suggestion generation as an async Celery task. Returns `{ task_id }`. |
| `GET` | `/mappings/{id}/ai-suggest-bulk/{task_id}` | Poll the status of a bulk suggestion task. Returns progress, status, and any errors. |

### Quality and Governance Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/mappings/{id}/quality-score` | Compute and return the mapping quality score with all six dimension breakdowns and the overall grade (A-F). |
| `POST` | `/mappings/{id}/governance/auto-tag` | Run automatic governance tagging based on current mapping state (AI-mapped fields, confidence levels, reference resolutions). |
| `POST` | `/mappings/{id}/governance/check-approval` | Evaluate whether the mapping meets the approval threshold based on its quality grade. Triggers approval workflow if eligible. |

---

## Appendix: Configuration Settings

| Setting | Category | Default | Description |
|---|---|---|---|
| `AI_GATEWAY_BASE_URL` | Environment | -- | Base URL for the AI Gateway service |
| `AI_GATEWAY_VK_DASM` | Environment | -- | API key for DASM AI Gateway access |
| `AI_MAPPING_MODEL` | AI Config | `claude-sonnet-4-20250514` | Model used for mapping suggestions |
| `THESAURUS_SIMILARITY_THRESHOLD` | AI Config | `0.85` | Minimum similarity for thesaurus matching |
| `BULK_BATCH_SIZE` | AI Config | `20` | Fields per AI request in bulk operations |
| `AUTO_ACCEPT_THRESHOLD` | AI Config | `0.95` | Minimum confidence for auto-acceptance (when enabled) |
| `MAX_CONCURRENT_RULE_EXECUTIONS` | Workers | `2` | Max parallel Celery tasks for AI/rule operations |
