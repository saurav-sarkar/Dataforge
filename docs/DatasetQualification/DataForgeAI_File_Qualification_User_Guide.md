# DataForge AI — File Qualification Assessment User Guide

> **Version**: 1.0
> **Date**: 2026-02-11
> **Module**: Data Profiling & Qualification Scoring
> **Audience**: Data Migration Leads, Data Stewards, Project Managers

---

## Table of Contents

1. [Overview](#1-overview)
2. [Key Concepts](#2-key-concepts)
3. [The Seven Scoring Dimensions](#3-the-seven-scoring-dimensions)
4. [Entity-Specific Rules](#4-entity-specific-rules)
5. [Scoring Algorithm](#5-scoring-algorithm)
6. [Decision Matrix](#6-decision-matrix)
7. [Hard Blocks](#7-hard-blocks)
8. [Confidence Scoring](#8-confidence-scoring)
9. [How to Run Qualification](#9-how-to-run-qualification)
10. [Reading the Qualification Report](#10-reading-the-qualification-report)
11. [Configuring Qualification Rules](#11-configuring-qualification-rules)
12. [Automated Issue Creation](#12-automated-issue-creation)
13. [File Status Lifecycle](#13-file-status-lifecycle)
14. [Troubleshooting](#14-troubleshooting)
15. [Reference: Default Thresholds](#15-reference-default-thresholds)
16. [Glossary](#16-glossary)

---

## 1. Overview

The **File Qualification Assessment** system evaluates uploaded data files for quality and readiness before they are loaded into Oracle Fusion Cloud. It answers one critical question:

> **"Is this file safe and clean enough to load into the target ERP system?"**

The system operates in two phases:

1. **Profiling (EDA)** — Exploratory Data Analysis that examines the file's structure, completeness, patterns, and anomalies
2. **Scoring** — Evaluates profiling results against entity-specific qualification rules across 7 dimensions, producing a readiness score and a load decision

Each file receives:
- A **Readiness Score** (0–100) — weighted aggregate of all dimension scores
- A **Confidence Score** (0.0–1.0) — system confidence in the readiness assessment
- A **Decision** — `READY_FOR_LOAD`, `READY_WITH_FIXES`, or `BLOCKED`

---

## 2. Key Concepts

| Term | Description |
|------|-------------|
| **Dimension** | A scoring axis (D1–D7) that evaluates a specific aspect of data quality |
| **Weight** | How much a dimension contributes to the final readiness score (0.0–1.0) |
| **Hard Block** | A critical threshold violation that forces a BLOCKED decision, regardless of other scores |
| **Stub Dimension** | A placeholder dimension (D4, D6) that returns 100.0 and is excluded from weight calculation — reserved for future phases |
| **Entity Type** | The data entity being evaluated (e.g., Supplier Master, Customer Master, Employee Master) |
| **Qualification Rule** | A stored configuration that defines the dimension parameters for a specific entity type |
| **Profile** | The EDA results for a single file — row/column counts, null rates, duplicates, structural issues |
| **Score** | The computed qualification result — dimension scores, readiness, confidence, and decision |

---

## 3. The Seven Scoring Dimensions

### D1 — Structural Integrity

**Purpose**: Validates that the file can be parsed correctly and all rows have consistent column alignment.

**What it checks**:
| Check | Description |
|-------|-------------|
| Malformed rows | Rows that could not be parsed (parsing errors during file load) |
| Row-shift events | Rows with column count mismatches — detected as rows where >80% of cells are null |
| Encoding errors | Unicode replacement characters (U+FFFD) indicating encoding corruption |
| Special characters | Cells containing characters beyond alphanumeric, whitespace, and common punctuation |
| Multiline data | Cells with embedded newlines that may cause import issues |
| Comma-in-cell | Cells containing commas (problematic for CSV formats) |

**Scoring formula**:
```
penalty  = (malformed_rows / total_rows) × malformed_penalty_factor
         + (row_shift_count / total_rows) × row_shift_penalty_factor
         + (encoding_errors > 0 ? encoding_error_penalty : 0)
         + max(0, special_char_pct - threshold) × 0.5
         + max(0, multiline_pct - threshold) × 0.5
         + max(0, comma_in_cell_pct - threshold) × 0.3

D1 Score = max(0, 100 - penalty)
```

**Hard block trigger**: Row-shift rate exceeds `row_shift_block_pct` (default: 5.0%).

---

### D2 — Mandatory Field Completeness

**Purpose**: Validates that all required columns exist in the file and have sufficient data population.

**What it checks**:
- Whether each configured mandatory column name appears in the file columns
- For each matched mandatory column: completeness = percentage of non-null values
- If no configured mandatory columns match the file headers, falls back to overall file completeness

**Scoring formula**:
```
For each matched mandatory column:
    completeness_pct = 100 - null_pct

D2 Score = average(completeness_pct) across all matched mandatory columns
```

**Hard block trigger**: Any mandatory column has completeness below `min_completeness_pct`.

**Example**: If `supplier_name` has 3% nulls and `min_completeness_pct = 95`, then supplier_name completeness = 97% (passes). If `country` has 8% nulls, completeness = 92% (fails, triggers hard block).

---

### D3 — Domain Validity

**Purpose**: Validates that column values conform to expected business rules — patterns, lengths, and allowed value sets.

**What it checks**:
| Check | Description |
|-------|-------------|
| Max length | Whether the longest value in a column exceeds the configured limit |
| Pattern/regex | Whether column values match a configured regular expression (e.g., email, phone) |
| Valid values | Whether top values in a column are within an allowed set (case-insensitive) |

**Scoring formula**:
```
checks_passed = 0
checks_total  = 0

For each configured max_length, pattern, valid_value:
    checks_total += 1
    if check passes: checks_passed += 1

D3 Score = (checks_passed / checks_total) × 100
```

**Hard block trigger**: None. Domain violations reduce the score but do not block.

---

### D4 — Reference Data Validity (Stub)

**Purpose**: Validates that foreign-key references exist in Oracle reference tables (e.g., country codes, currency codes, business unit lookups).

**Current status**: **Stub** — returns 100.0 and is excluded from weight normalization. Planned for a future phase when target system reference data is available.

---

### D5 — Uniqueness & Duplicates

**Purpose**: Detects and penalizes duplicate rows in the dataset.

**What it checks**:
- Full-row duplicate detection across all columns
- First occurrence is retained; subsequent duplicates are flagged
- Duplicate rate = (duplicate rows / total rows) × 100

**Scoring formula**:
```
duplicate_rate = (total_duplicate_rows / total_rows) × 100
D5 Score = max(0, 100 - duplicate_rate)
```

**Hard block trigger**: Duplicate rate exceeds `block_threshold_pct` (default varies by entity).

**Note**: Employee Master has **zero tolerance** (`block_threshold_pct = 0.0`) — any duplicates trigger a hard block.

---

### D6 — Mapping Coverage (Stub)

**Purpose**: Validates that source file columns can be mapped to Oracle Fusion target columns.

**Current status**: **Stub** — returns 100.0 and is excluded from weight normalization. Planned for a future phase when source-to-target mapping rules are implemented.

---

### D7 — Date Effectivity (HCM Only)

**Purpose**: Validates date columns for format compliance, completeness, and business logic. Only applicable to Employee/HCM entities.

**What it checks**:
| Check | Description |
|-------|-------------|
| Date type inference | Whether configured date columns are recognized as date type (not string/integer) |
| Date completeness | Whether null percentage in date columns is below threshold (default: 5%) |
| Future dates | Whether dates exceed current date plus tolerance (default: 365 days) |
| Overlapping dates | Whether effective date ranges overlap for the same entity (e.g., overlapping assignments) |

**Scoring formula**:
```
For each configured date column found in file:
    checks_total += 1
    if dtype == 'date' AND null_pct < threshold: checks_passed += 1

D7 Score = (checks_passed / checks_total) × 100
```

**Hard block trigger**: Any date effectivity violation.

---

## 4. Entity-Specific Rules

Qualification rules are configured **per entity type**. Each entity has its own set of dimensions, weights, and thresholds tailored to its data characteristics.

### 4.1 Supplier Master (6 dimensions)

| Dimension | Weight | Key Configuration |
|-----------|--------|-------------------|
| D1 Structural Integrity | 0.15 | Row-shift block at 5% |
| D2 Mandatory Completeness | 0.30 | 6 mandatory columns, 95% threshold |
| D3 Domain Validity | 0.10 | Max lengths, email/phone patterns |
| D4 Reference Validity | 0.20 | *Stub — excluded from scoring* |
| D5 Uniqueness | 0.15 | Key: `supplier_number`, block at 1% |
| D6 Mapping Coverage | 0.10 | *Stub — excluded from scoring* |

**Mandatory columns**: `supplier_name`, `supplier_number`, `country`, `business_unit`, `supplier_type`, `active_status`

**Active weight total**: 0.70 (after excluding D4 + D6) → normalized to 1.0

### 4.2 Customer Master (6 dimensions)

| Dimension | Weight | Key Configuration |
|-----------|--------|-------------------|
| D1 Structural Integrity | 0.10 | Row-shift block at 5% |
| D2 Mandatory Completeness | 0.25 | 10 mandatory columns, 97% threshold |
| D3 Domain Validity | 0.10 | Max lengths, patterns, valid values for party_type and status |
| D4 Reference Validity | 0.25 | *Stub — excluded from scoring* |
| D5 Uniqueness | 0.20 | Key: `source_system_ref`, composite: `[party_name, country]`, block at 1% |
| D6 Mapping Coverage | 0.10 | *Stub — excluded from scoring* |

**Mandatory columns**: `party_name`, `party_type`, `country`, `status`, `source_system_ref`, `account_number`, `business_unit`, `customer_class`, `currency`, `payment_terms`

**Valid values enforced**: `party_type` must be `ORGANIZATION` or `PERSON`; `status` must be `A` or `I`

**Active weight total**: 0.65 → normalized to 1.0

### 4.3 Employee Master / HCM (7 dimensions)

| Dimension | Weight | Key Configuration |
|-----------|--------|-------------------|
| D1 Structural Integrity | 0.05 | Row-shift block at 5% |
| D2 Mandatory Completeness | 0.20 | 14 mandatory columns, 98% threshold |
| D3 Domain Validity | 0.10 | Max lengths, gender/worker_type valid values |
| D4 Reference Validity | 0.20 | *Stub — excluded from scoring* |
| D5 Uniqueness | 0.15 | Key: `person_number`, **zero tolerance** (block at 0%) |
| D6 Mapping Coverage | 0.10 | *Stub — excluded from scoring* |
| D7 Date Effectivity | 0.20 | 4 date columns, format YYYY-MM-DD, overlapping check |

**Mandatory columns**: `person_number`, `first_name`, `last_name`, `date_of_birth`, `gender`, `start_date`, `legal_employer`, `worker_type`, `assignment_number`, `business_unit`, `job`, `grade`, `location`, `assignment_status`

**Valid values enforced**: `gender` must be `M`, `F`, or `X`; `worker_type` must be `E` or `C`

**Date columns**: `start_date`, `hire_date`, `effective_start_date`, `termination_date`

**Active weight total**: 0.70 (D1+D2+D3+D5+D7, excluding D4+D6) → normalized to 1.0

---

## 5. Scoring Algorithm

### 5.1 Weight Normalization

Since D4 (Reference Validity) and D6 (Mapping Coverage) are stub dimensions that always return 100.0, their weights must be excluded from the final readiness calculation. The system normalizes weights as follows:

1. **Filter**: Include only dimensions where `is_active = true` AND `is_stub = false`
2. **Sum**: Calculate total weight of active non-stub dimensions
3. **Normalize**: `normalized_weight = original_weight / total_active_weight`

**Example — Supplier Master**:

| Dimension | Original Weight | Normalized Weight |
|-----------|----------------|-------------------|
| D1 | 0.15 | 0.15 / 0.70 = **0.2143** |
| D2 | 0.30 | 0.30 / 0.70 = **0.4286** |
| D3 | 0.10 | 0.10 / 0.70 = **0.1429** |
| D5 | 0.15 | 0.15 / 0.70 = **0.2143** |
| **Total** | **0.70** | **1.0000** |

### 5.2 Readiness Score Calculation

```
Readiness = Σ (normalized_weight[dim] × dimension_score[dim])
            for all active, non-stub dimensions
```

**Range**: 0 to 100

**Hard block cap**: If any hard blocks exist, readiness is capped at 49.0 regardless of the computed value.

### 5.3 Worked Example

A Supplier file with these dimension scores:
- D1 = 95.0, D2 = 88.0, D3 = 100.0, D5 = 99.0

```
Readiness = (0.2143 × 95.0) + (0.4286 × 88.0) + (0.1429 × 100.0) + (0.2143 × 99.0)
          = 20.36 + 37.72 + 14.29 + 21.22
          = 93.59
```

No hard blocks → readiness = **93.59**. With the D2 score of 88.0 (no mandatory column below threshold), this file would be scored as `READY_FOR_LOAD` assuming adequate confidence.

---

## 6. Decision Matrix

Decisions are applied sequentially in the following priority order:

| Priority | Condition | Decision | Meaning |
|----------|-----------|----------|---------|
| 1 | Any hard block exists | `BLOCKED` | Critical issues prevent loading. File must be remediated. |
| 2 | Readiness >= 85 AND Confidence >= 0.85 | `READY_FOR_LOAD` | File passes all checks and can be loaded into Oracle Fusion. |
| 3 | Readiness >= 70 AND Confidence >= 0.65 | `READY_WITH_FIXES` | File needs minor data cleansing before loading. Actionable fixes are provided. |
| 4 | All other cases | `BLOCKED` | File does not meet minimum quality thresholds. |

### Decision Outcomes

**READY_FOR_LOAD** (Green)
The file meets all quality thresholds. No hard blocks, readiness >= 85, confidence >= 0.85. The file can proceed directly to the data load phase.

**READY_WITH_FIXES** (Amber)
The file has minor quality issues that should be addressed. No hard blocks, but readiness or confidence is below the optimal threshold. Issues are automatically created with recommended cleanup activities. After remediation, re-qualify the file.

**BLOCKED** (Red)
The file has critical data quality issues that prevent loading. Either hard block thresholds have been violated, or the overall quality is too low. Issues are automatically created with severity CRITICAL. The file must be remediated and re-qualified before proceeding.

---

## 7. Hard Blocks

Hard blocks are **critical threshold violations** that immediately force a `BLOCKED` decision. When a hard block triggers:

1. The decision is set to `BLOCKED` regardless of other dimension scores
2. The readiness score is capped at 49.0 (below the minimum for any non-blocked decision)
3. A CRITICAL-severity issue is automatically created
4. The file's processing status is set to `review`

### Current Hard Block Thresholds

| Dimension | Rule | Default Threshold | Meaning |
|-----------|------|-------------------|---------|
| D1 | Row-shift rate | 5.0% | More than 5% of rows have column misalignment |
| D2 | Mandatory completeness | 95%–98% (entity-specific) | Any mandatory column has fewer non-null values than the threshold |
| D5 | Duplicate rate | 0%–1% (entity-specific) | Duplicate rows exceed the configured tolerance |
| D7 | Date effectivity | Per-column | Date columns not recognized as date type or have excessive nulls |

### Entity-Specific Hard Block Thresholds

| Entity | D1 Row-Shift Block | D2 Completeness Min | D5 Duplicate Block |
|--------|--------------------|--------------------|-------------------|
| Supplier Master | 5.0% | 95.0% | 1.0% |
| Customer Master | 5.0% | 97.0% | 1.0% |
| Employee Master | 5.0% | 98.0% | **0.0% (zero tolerance)** |

---

## 8. Confidence Scoring

The confidence score represents the system's certainty in the readiness assessment. It ranges from 0.0 (no confidence) to 1.0 (full confidence).

### Calculation

```
Base confidence = readiness_score / 100

Penalties:
  - Each hard block:        -0.25
  - D1 (Structural) < 90:   -0.10
  - D5 (Duplicates) < 95:   -0.10

Confidence = clamp(base - total_penalties, 0.0, 1.0)
```

### Interpretation

| Confidence | Interpretation |
|------------|----------------|
| >= 0.85 | High confidence — scoring dimensions provide clear signal |
| 0.65–0.84 | Moderate confidence — some uncertainty in the assessment |
| < 0.65 | Low confidence — significant data quality concerns or hard blocks |

### Impact on Decisions

Confidence directly affects the decision:
- `READY_FOR_LOAD` requires confidence >= 0.85
- `READY_WITH_FIXES` requires confidence >= 0.65
- Below 0.65 with no hard blocks still results in `BLOCKED` due to insufficient confidence

---

## 9. How to Run Qualification

### Prerequisites

1. **Upload a file** via the Files page (CSV, XLSX, XLS, TSV formats supported)
2. **Ensure qualification rules exist** for the entity type you're qualifying against — check Settings > Rules Engine > Qualification Rules
3. **Select a project** that the file belongs to

### Step-by-Step: Qualify a Single File

1. Navigate to **Data Profiling** in the left sidebar
2. Select your **Project** from the project selector
3. Select the **Entity Type** to qualify against (e.g., Supplier Master, Customer Master, Employee Master)
4. The file list shows all uploaded files for the selected project
5. Click the **Qualify** button on the file row you want to assess
6. The system will:
   - Show a progress indicator: "Running EDA profiling..."
   - Parse the file, profile all columns, detect structural issues
   - Progress updates to "Profiling complete. Running scoring..."
   - Evaluate all configured dimensions, compute readiness and confidence
   - Display the final decision badge (BLOCKED / READY_WITH_FIXES / READY_FOR_LOAD)
7. Click on the file row to expand the **Qualification Report**

### Step-by-Step: Qualify All Files (Batch)

1. Navigate to **Data Profiling**
2. Select your **Project** and **Entity Type**
3. Click **Qualify All** in the toolbar
4. All eligible files in the project will be queued for qualification
5. Progress is tracked per file — each file is profiled and scored independently
6. Results appear as files complete (typically seconds per file)

### Re-Qualifying a File

If you've made changes to the source data or updated qualification rules:
1. Navigate to **Data Profiling**
2. Click **Qualify** on the file again
3. The previous profile and score are replaced with new results
4. Previous issues remain in the Governance section for audit trail

---

## 10. Reading the Qualification Report

After qualification completes, click on a scored file to expand the **Qualification Report**. The report has five sections:

### 10.1 Hard Blocks Callout

**Visibility**: Only appears if hard blocks were triggered. Always visible (not collapsible).

Displays a red-bordered alert listing each hard block with:
- **Dimension** — Which dimension triggered the block (e.g., D2, D5)
- **Threshold** — The configured limit (e.g., "95% minimum completeness")
- **Actual** — The measured value (e.g., "88% completeness")
- **Message** — Human-readable explanation

**Action required**: Address all hard blocks before the file can proceed. Hard blocks are the highest priority items.

### 10.2 File Overview

**Default state**: Expanded

Shows the file's structural profile:

| Metric | Description | Red if... |
|--------|-------------|-----------|
| Row Count | Total number of data rows | — |
| Column Count | Number of columns detected | — |
| File Encoding | Detected encoding (UTF-8, Latin-1, etc.) | Not UTF-8 |
| Delimiter | Detected delimiter (comma, tab, pipe) | — |
| Has Header | Whether a header row was detected | False |
| Total Null % | Overall null rate across all cells | > 10% |
| Duplicate % | Percentage of duplicate rows | > 0% |
| Malformed Rows | Rows that couldn't be parsed | > 0 |
| Row-Shift Count | Rows with column misalignment | > 0 |
| Encoding Errors | Unicode replacement characters detected | > 0 |
| Special Char % | Cells with unexpected special characters | > 10% |
| Multiline % | Cells containing embedded newlines | > 5% |
| Comma-in-Cell % | Cells containing commas | > 10% |
| Empty Columns | Columns that are 100% null | > 0 |

### 10.3 Dimension Breakdown

**Default state**: Expanded

For each active dimension (D1–D7), shows:
- **Score bar** — Visual progress bar with the dimension score (0–100)
- **Weight** — The dimension's contribution to readiness (normalized percentage)
- **What was checked** — Summary of the checks performed
- **What failed** — List of specific violations detected, if any

Color coding:
- Score >= 90: Green
- Score 70–89: Amber
- Score < 70: Red

### 10.4 Column Quality Table

**Default state**: Collapsed (click to expand)

Detailed per-column profiling results:

| Column | Data Type | Null % | Distinct % | Min Len | Max Len | Avg Len | Special Char % | Multiline % |
|--------|-----------|--------|------------|---------|---------|---------|----------------|-------------|

Problem columns (those appearing in violations) are highlighted with a warning indicator. This table helps identify exactly which columns need attention.

### 10.5 Cleanup Activities Checklist

**Default state**: Expanded

Categorized list of recommended actions:

- **[BLOCKING]** (Red) — Actions required to resolve hard blocks. Highest priority.
- **[D1]–[D7]** (Amber) — Dimension-specific improvements to raise scores.
- **General** (Blue) — Best-practice recommendations.

Also includes:
- **Confidence penalties** — Breakdown of what reduced the confidence score and by how much
- **Decision rationale** — Text explanation of why the current decision was reached

---

## 11. Configuring Qualification Rules

Qualification rules are managed under **Settings > Rules Engine > Qualification Rules**.

### 11.1 Viewing Rules

1. Navigate to **Settings** in the left sidebar
2. Select the **Rules Engine** tab
3. Click **Qualification Rules**
4. Select an **Entity Type** from the dropdown (e.g., Supplier Master)
5. The rules table shows all dimensions for that entity:
   - Dimension code and name
   - Weight (percentage contribution to readiness)
   - Active status (enabled/disabled)
   - Stub indicator (D4, D6 are stubs)

### 11.2 Editing Weights

Click on a rule row to edit:
- **Weight** — Adjust the dimension's contribution (0.00–1.00). Active non-stub weights are normalized to sum to 1.0 during scoring.
- **Is Active** — Toggle to disable a dimension entirely. Disabled dimensions are excluded from scoring.

### 11.3 Configuring Dimension Parameters

Click the **Configure** (gear icon) button on any rule row to open the **Dimension Config Sheet** — a side panel with typed form fields specific to each dimension:

**D1 — Structural Integrity Config**:
| Field | Type | Description |
|-------|------|-------------|
| `malformed_penalty_factor` | Number | Penalty multiplier for malformed rows (default: 50) |
| `row_shift_penalty_factor` | Number | Penalty multiplier for row-shift events (default: 40) |
| `encoding_error_penalty` | Number | Fixed penalty for encoding errors (default: 10) |
| `special_char_threshold_pct` | Number | Threshold before special chars are penalized (default: 10%) |
| `multiline_threshold_pct` | Number | Threshold before multiline data is penalized (default: 5%) |
| `comma_in_cell_threshold_pct` | Number | Threshold before commas in cells are penalized (default: 10%) |
| `row_shift_block_pct` | Number | **HARD BLOCK** threshold for row-shift rate (default: 5%) |

**D2 — Mandatory Field Completeness Config**:
| Field | Type | Description |
|-------|------|-------------|
| `mandatory_columns` | String list | Column names that must be present and populated (chip editor) |
| `min_completeness_pct` | Number | **HARD BLOCK** threshold — minimum completeness per mandatory column (default: 95%) |

**D3 — Domain Validity Config**:
| Field | Type | Description |
|-------|------|-------------|
| `max_lengths` | Key-value | Column name → maximum allowed character length |
| `patterns` | Key-value | Column name → regular expression pattern to validate against |
| `valid_values` | Key-value | Column name → comma-separated list of allowed values |

**D5 — Uniqueness & Duplicates Config**:
| Field | Type | Description |
|-------|------|-------------|
| `natural_key_columns` | String list | Columns forming the natural/business key |
| `block_threshold_pct` | Number | **HARD BLOCK** threshold — maximum allowed duplicate rate |
| `composite_keys` | String groups | Groups of columns for composite key duplicate detection |

**D7 — Date Effectivity Config** (HCM only):
| Field | Type | Description |
|-------|------|-------------|
| `date_columns` | String list | Column names expected to contain dates |
| `date_format` | Select | Expected date format (default: YYYY-MM-DD) |
| `future_date_tolerance_days` | Number | How far in the future dates are allowed (default: 365) |
| `check_overlapping` | Switch | Whether to check for overlapping effective date ranges |

**D4, D6 — Stub Dimensions**:
No configuration available. These dimensions are placeholders for future phases and always return a perfect score.

### 11.4 When Changes Take Effect

- Rule changes take effect **immediately** for new qualification runs
- Previously scored files are **not** retroactively re-scored
- To apply updated rules to existing files, re-qualify them from the Data Profiling page

---

## 12. Automated Issue Creation

When a file is scored with a decision other than `READY_FOR_LOAD`, the system automatically creates governance issues:

### Parent Issue
- **Title**: `Qualification: {DECISION} — {filename}`
- **Type**: DATA_QUALITY
- **Severity**: CRITICAL (if BLOCKED) or HIGH (if READY_WITH_FIXES)
- **Source**: AUTO_PROFILING
- **Content**: Readiness score, confidence score, decision, and all recommended actions

### Child Issues (per hard block)
For each hard block, a child issue is created:
- **Title**: `[{dimension}] {hard_block_message}`
- **Severity**: CRITICAL
- **Parent**: Linked to the parent issue above

### File Status Update
- File's `processing_status` is set to `review` to flag it for manual inspection in the Governance section

Issues can be viewed in the **Governance** page under the Issues tab, filtered by source = "Auto Profiling".

---

## 13. File Status Lifecycle

A file moves through the following qualification statuses:

```
┌──────────┐     ┌──────────┐     ┌───────────┐     ┌───────────┐
│  (null)  │────>│ running  │────>│ completed │     │  failed   │
│          │     │          │     │           │     │           │
└──────────┘     └────┬─────┘     └───────────┘     └───────────┘
                      │                                    ▲
                      └──── (on error) ───────────────────┘
```

| Status | Meaning |
|--------|---------|
| `null` | File has not been qualified yet |
| `running` | Profiling and/or scoring is in progress |
| `completed` | Qualification finished successfully — score and decision are available |
| `failed` | An error occurred during qualification — retry is possible |

After qualification completes, the file also has:
- `qualification_score` — The readiness score (0–100)
- `qualification_decision` — The decision (BLOCKED / READY_WITH_FIXES / READY_FOR_LOAD)
- `qualification_completed_at` — Timestamp of completion

---

## 14. Troubleshooting

### "Qualify" button is disabled
- Ensure you have selected a **Project** from the project dropdown
- Ensure you have selected an **Entity Type** from the entity type dropdown
- Both are required before qualification can be triggered

### Qualification runs but shows no report
- Verify that qualification rules exist for the selected entity type: Settings > Rules Engine > Qualification Rules
- If no rules are seeded, run the seed SQL: `migrations/seed_data/09-seed-platformdb-qualification-rules.sql`
- Check that the entity type's `entity_code` matches the rules (e.g., `SUPPLIER_MASTER`, `CUSTOMER_MASTER`, `EMPLOYEE_MASTER`)

### Qualification status stuck at "running"
- The Celery worker may have crashed or the task timed out
- The system automatically resets status to `failed` after max retries (2 retries with 60-second delays)
- If still stuck, a database administrator can reset: `UPDATE file_catalog SET qualification_status = NULL WHERE qualification_status = 'running'`
- Then re-run qualification

### All dimensions show 100.0
- This likely means all rules for the entity are stubs. Verify that non-stub rules (D1, D2, D3, D5) are seeded
- Check Settings > Qualification Rules > select the entity > confirm is_stub = false for active dimensions

### Readiness is capped at 49 despite good dimension scores
- A hard block is active. Check the Hard Blocks Callout section of the report
- Common causes: row-shift rate > 5%, mandatory column completeness below threshold, or excessive duplicates

### File format not supported
- Supported formats: `.csv`, `.tsv`, `.xlsx`, `.xls`
- The system auto-detects encoding (UTF-8, UTF-8-BOM, Latin-1, CP1252) and delimiters (comma, tab, pipe)

### Decimal/numeric values show as strings
- This is a known issue with Python Decimal serialization. The frontend wraps these with `Number()` before display. If you see raw string values, ensure the frontend components are using the latest version.

---

## 15. Reference: Default Thresholds

### Structural Integrity (D1) Defaults

| Parameter | Default | Description |
|-----------|---------|-------------|
| `malformed_penalty_factor` | 50 | Each 1% malformed rows adds 50 penalty points |
| `row_shift_penalty_factor` | 40 | Each 1% row-shift events adds 40 penalty points |
| `encoding_error_penalty` | 10 | Fixed 10-point penalty if any encoding errors exist |
| `special_char_threshold_pct` | 10.0% | Special chars below 10% are not penalized |
| `multiline_threshold_pct` | 5.0% | Multiline below 5% is not penalized |
| `comma_in_cell_threshold_pct` | 10.0% | Commas below 10% are not penalized |
| `row_shift_block_pct` | 5.0% | **HARD BLOCK** if row-shift rate > 5% |

### Mandatory Completeness (D2) Defaults

| Entity | Mandatory Columns Count | Min Completeness |
|--------|------------------------|------------------|
| Supplier | 6 | 95.0% |
| Customer | 10 | 97.0% |
| Employee | 14 | 98.0% |

### Domain Validity (D3) — Max Lengths

**Supplier**: supplier_name (240), supplier_number (30), country (60), business_unit (240)

**Customer**: party_name (360), account_number (30), country (60), business_unit (240), currency (15)

**Employee**: person_number (30), first_name (150), last_name (150), assignment_number (30), business_unit (240), job (240), grade (240), location (240)

### Uniqueness (D5) — Block Thresholds

| Entity | Natural Key | Block Threshold |
|--------|-------------|-----------------|
| Supplier | `supplier_number` | 1.0% |
| Customer | `source_system_ref` | 1.0% |
| Employee | `person_number` | **0.0% (zero tolerance)** |

### Date Effectivity (D7) — Employee Only

| Parameter | Default |
|-----------|---------|
| Date columns | `start_date`, `hire_date`, `effective_start_date`, `termination_date` |
| Date format | YYYY-MM-DD |
| Future date tolerance | 365 days |
| Check overlapping | true |

---

## 16. Glossary

| Term | Definition |
|------|------------|
| **EDA** | Exploratory Data Analysis — the profiling phase that examines file structure and content |
| **Readiness Score** | Weighted average of all active dimension scores (0–100) indicating overall data quality |
| **Confidence Score** | System certainty in the readiness assessment (0.0–1.0), reduced by penalties |
| **Hard Block** | A critical threshold violation that forces BLOCKED decision and caps readiness at 49 |
| **Stub Dimension** | A placeholder dimension (D4, D6) returning 100.0, excluded from weight normalization |
| **Weight Normalization** | Redistributing weights so active non-stub dimensions sum to 1.0 |
| **Natural Key** | The business identifier column(s) used for duplicate detection (e.g., supplier_number) |
| **Row-Shift** | A row where >80% of cells are null, indicating column misalignment during data extraction |
| **Malformed Row** | A row that could not be parsed by the file reader |
| **Entity Type** | The data category being migrated (Supplier Master, Customer Master, Employee Master) |
| **Qualification Rule** | A stored configuration defining dimension parameters for an entity type |
| **Decision Matrix** | The logic that converts readiness + confidence + hard blocks into a final BLOCKED/READY decision |
| **Oracle Fusion** | Oracle's cloud ERP platform — the target system for data migration |

---

## Design Document References

For detailed specifications and algorithm derivations, refer to:

| Document | Description |
|----------|-------------|
| `DataForgeAI-QualificationModel.docx` | Overall qualification model framework and dimension definitions |
| `DataForgeAI–Qualification Score Algorithm.docx` | Scoring formulas, weight normalization, decision matrix details |
| `DataForgeAI – Supplier Qualification Score.docx` | Supplier-specific dimensions, weights, mandatory columns, thresholds |
| `DataForgeAI – Customer Qualification Score.docx` | Customer-specific dimensions, weights, mandatory columns, thresholds |
| `DataForgeAI – Employee HCM Qualification Score.docx` | Employee/HCM dimensions including D7 Date Effectivity |
| `DataForgeAI – Employee HCM Cross-Entity Dependency Scoring.docx` | Cross-entity dependency validation for HCM data |
| `DataForgeAI_Qualification_Implementation_Plan.md` | Technical implementation plan with file inventory and architecture |

All documents are located in `docs/DatasetQualification/`.
