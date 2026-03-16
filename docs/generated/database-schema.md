# DataForge AI — Database Schema Report

**Extracted:** 2026-02-09 11:17:25  
**Architecture:** Dual-database (Platform + Client Data)


================================================================================

# Platform DB

_Metadata, configs, users, projects, waves, rules, audit, governance_

**Database:** dataforge_platform  
**Host:** localhost:5432  
**Tables:** 123

---

## Table of Contents

- [ai_provider_configs](#ai-provider-configs)
- [ai_usage_logs](#ai-usage-logs)
- [ai_use_case_configs](#ai-use-case-configs)
- [alembic_version](#alembic-version)
- [audit_logs](#audit-logs)
- [batches](#batches)
- [cell_overrides](#cell-overrides)
- [column_profiles](#column-profiles)
- [column_tags](#column-tags)
- [config_client](#config-client)
- [config_env_keys](#config-env-keys)
- [config_hashes](#config-hashes)
- [config_keys](#config-keys)
- [config_log_store](#config-log-store)
- [config_mcp_clients](#config-mcp-clients)
- [config_models](#config-models)
- [config_plugins](#config-plugins)
- [config_providers](#config-providers)
- [config_vector_store](#config-vector-store)
- [dataset_versions](#dataset-versions)
- [datasets](#datasets)
- [decision_comments](#decision-comments)
- [decision_history](#decision-history)
- [decisions](#decisions)
- [deployment_environments](#deployment-environments)
- [discovery_run_results](#discovery-run-results)
- [discovery_runs](#discovery-runs)
- [distributed_locks](#distributed-locks)
- [entity_relationships](#entity-relationships)
- [entity_types](#entity-types)
- [erp_modules](#erp-modules)
- [erp_systems](#erp-systems)
- [field_mapping_details](#field-mapping-details)
- [file_catalog](#file-catalog)
- [files](#files)
- [framework_configs](#framework-configs)
- [governance_budgets](#governance-budgets)
- [governance_config](#governance-config)
- [governance_customers](#governance-customers)
- [governance_item_labels](#governance-item-labels)
- [governance_item_links](#governance-item-links)
- [governance_labels](#governance-labels)
- [governance_model_configs](#governance-model-configs)
- [governance_model_pricing](#governance-model-pricing)
- [governance_rate_limits](#governance-rate-limits)
- [governance_saved_filters](#governance-saved-filters)
- [governance_teams](#governance-teams)
- [governance_virtual_key_mcp_configs](#governance-virtual-key-mcp-configs)
- [governance_virtual_key_provider_config_keys](#governance-virtual-key-provider-config-keys)
- [governance_virtual_key_provider_configs](#governance-virtual-key-provider-configs)
- [governance_virtual_keys](#governance-virtual-keys)
- [issue_comments](#issue-comments)
- [issue_history](#issue-history)
- [issues](#issues)
- [load_table_definitions](#load-table-definitions)
- [logs](#logs)
- [mapping_approval_rules](#mapping-approval-rules)
- [mapping_approvals](#mapping-approvals)
- [mapping_changelogs](#mapping-changelogs)
- [mapping_environment_deployments](#mapping-environment-deployments)
- [mapping_execution_errors](#mapping-execution-errors)
- [mapping_execution_records](#mapping-execution-records)
- [mapping_executions](#mapping-executions)
- [mapping_tags](#mapping-tags)
- [mapping_versions](#mapping-versions)
- [migrations](#migrations)
- [notification_preferences](#notification-preferences)
- [notifications](#notifications)
- [operating_companies](#operating-companies)
- [oracle_api_configs](#oracle-api-configs)
- [oracle_fusion_endpoint_templates](#oracle-fusion-endpoint-templates)
- [oracle_fusion_endpoint_tests](#oracle-fusion-endpoint-tests)
- [oracle_fusion_endpoints](#oracle-fusion-endpoints)
- [oracle_fusion_load_details](#oracle-fusion-load-details)
- [oracle_fusion_load_executions](#oracle-fusion-load-executions)
- [oracle_fusion_reference_data](#oracle-fusion-reference-data)
- [oracle_fusion_schemas](#oracle-fusion-schemas)
- [oracle_fusion_validation_issues](#oracle-fusion-validation-issues)
- [oracle_load_jobs](#oracle-load-jobs)
- [oracle_load_results](#oracle-load-results)
- [oracle_payload_templates](#oracle-payload-templates)
- [osm_validation_results](#osm-validation-results)
- [project_erp_systems](#project-erp-systems)
- [project_rules](#project-rules)
- [projects](#projects)
- [readiness_checks](#readiness-checks)
- [reconciliation_discrepancies](#reconciliation-discrepancies)
- [reconciliations](#reconciliations)
- [reference_table_definitions](#reference-table-definitions)
- [report_schedules](#report-schedules)
- [roles](#roles)
- [row_anomalies](#row-anomalies)
- [rule_categories](#rule-categories)
- [rule_dependencies](#rule-dependencies)
- [rule_execution_details](#rule-execution-details)
- [rule_executions](#rule-executions)
- [rule_scopes](#rule-scopes)
- [rule_templates](#rule-templates)
- [rules](#rules)
- [ruleset_rules](#ruleset-rules)
- [rulesets](#rulesets)
- [sessions](#sessions)
- [sla_configurations](#sla-configurations)
- [source_table_definitions](#source-table-definitions)
- [source_to_load_mappings](#source-to-load-mappings)
- [system_settings](#system-settings)
- [task_comments](#task-comments)
- [task_dependencies](#task-dependencies)
- [task_history](#task-history)
- [tasks](#tasks)
- [transform_operations](#transform-operations)
- [transform_sets](#transform-sets)
- [transform_templates](#transform-templates)
- [transformation_results](#transformation-results)
- [user_roles](#user-roles)
- [users](#users)
- [version_column_tags](#version-column-tags)
- [version_columns](#version-columns)
- [version_rows](#version-rows)
- [wave_entity_assignments](#wave-entity-assignments)
- [wave_opco_assignments](#wave-opco-assignments)
- [waves](#waves)
- [workflow_sign_offs](#workflow-sign-offs)

---

## ai_provider_configs

**Columns:** 30  
**Indexes:** 4  
**Foreign Keys:** 0  
**Row Count:** 3

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `provider_code` | character varying | 50 | - | - | NO | - |
| `provider_name` | character varying | 200 | - | - | NO | - |
| `provider_type` | character varying | 50 | - | - | NO | - |
| `description` | text | - | - | - | YES | - |
| `api_endpoint` | character varying | 500 | - | - | NO | - |
| `api_key_encrypted` | text | - | - | - | YES | - |
| `api_key_env_var` | character varying | 100 | - | - | YES | - |
| `auth_type` | character varying | 50 | - | - | NO | 'api_key'::character varying |
| `auth_header_name` | character varying | 100 | - | - | YES | 'Authorization'::character varying |
| `auth_header_prefix` | character varying | 50 | - | - | YES | 'Bearer'::character varying |
| `model_name` | character varying | 100 | - | - | NO | - |
| `model_version` | character varying | 50 | - | - | YES | - |
| `max_tokens` | integer | - | 32 | - | NO | 4096 |
| `temperature` | numeric | - | 3 | 2 | NO | 0.1 |
| `top_p` | numeric | - | 3 | 2 | YES | - |
| `rate_limit_rpm` | integer | - | 32 | - | YES | - |
| `rate_limit_tpm` | integer | - | 32 | - | YES | - |
| `timeout_seconds` | integer | - | 32 | - | NO | 60 |
| `max_retries` | integer | - | 32 | - | NO | 3 |
| `cost_per_1k_input_tokens` | numeric | - | 10 | 6 | YES | - |
| `cost_per_1k_output_tokens` | numeric | - | 10 | 6 | YES | - |
| `is_active` | boolean | - | - | - | NO | true |
| `is_default` | boolean | - | - | - | NO | false |
| `last_tested_at` | timestamp without time zone | - | - | - | YES | - |
| `last_test_status` | character varying | 50 | - | - | YES | - |
| `last_test_error` | text | - | - | - | YES | - |
| `created_by` | character varying | 100 | - | - | YES | - |
| `created_at` | timestamp without time zone | - | - | - | NO | CURRENT_TIMESTAMP |
| `updated_at` | timestamp without time zone | - | - | - | NO | CURRENT_TIMESTAMP |

### Indexes

- **ai_provider_configs_pkey**
  ```sql
  CREATE UNIQUE INDEX ai_provider_configs_pkey ON public.ai_provider_configs USING btree (id)
  ```

- **uq_ai_provider_code**
  ```sql
  CREATE UNIQUE INDEX uq_ai_provider_code ON public.ai_provider_configs USING btree (provider_code)
  ```

- **idx_ai_provider_active**
  ```sql
  CREATE INDEX idx_ai_provider_active ON public.ai_provider_configs USING btree (is_active)
  ```

- **idx_ai_provider_default**
  ```sql
  CREATE INDEX idx_ai_provider_default ON public.ai_provider_configs USING btree (is_default)
  ```

---

## ai_usage_logs

**Columns:** 21  
**Indexes:** 6  
**Foreign Keys:** 3  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `provider_id` | uuid | - | - | - | NO | - |
| `use_case_id` | uuid | - | - | - | YES | - |
| `use_case_code` | character varying | 50 | - | - | YES | - |
| `project_id` | uuid | - | - | - | YES | - |
| `user_id` | uuid | - | - | - | YES | - |
| `user_name` | character varying | 100 | - | - | YES | - |
| `request_source` | character varying | 100 | - | - | YES | - |
| `model_used` | character varying | 100 | - | - | YES | - |
| `input_tokens` | integer | - | 32 | - | YES | - |
| `output_tokens` | integer | - | 32 | - | YES | - |
| `total_tokens` | integer | - | 32 | - | YES | - |
| `request_timestamp` | timestamp without time zone | - | - | - | NO | CURRENT_TIMESTAMP |
| `response_timestamp` | timestamp without time zone | - | - | - | YES | - |
| `duration_ms` | integer | - | 32 | - | YES | - |
| `estimated_cost` | numeric | - | 10 | 6 | YES | - |
| `status` | character varying | 50 | - | - | NO | 'pending'::character varying |
| `error_message` | text | - | - | - | YES | - |
| `error_code` | character varying | 50 | - | - | YES | - |
| `request_hash` | character varying | 64 | - | - | YES | - |
| `response_hash` | character varying | 64 | - | - | YES | - |

### Foreign Keys

| Column | References |
|--------|------------|
| `provider_id` | `ai_provider_configs.id` |
| `use_case_id` | `ai_use_case_configs.id` |
| `project_id` | `projects.id` |

### Indexes

- **ai_usage_logs_pkey**
  ```sql
  CREATE UNIQUE INDEX ai_usage_logs_pkey ON public.ai_usage_logs USING btree (id)
  ```

- **idx_ai_usage_provider**
  ```sql
  CREATE INDEX idx_ai_usage_provider ON public.ai_usage_logs USING btree (provider_id)
  ```

- **idx_ai_usage_use_case**
  ```sql
  CREATE INDEX idx_ai_usage_use_case ON public.ai_usage_logs USING btree (use_case_code)
  ```

- **idx_ai_usage_timestamp**
  ```sql
  CREATE INDEX idx_ai_usage_timestamp ON public.ai_usage_logs USING btree (request_timestamp)
  ```

- **idx_ai_usage_project**
  ```sql
  CREATE INDEX idx_ai_usage_project ON public.ai_usage_logs USING btree (project_id)
  ```

- **idx_ai_usage_status**
  ```sql
  CREATE INDEX idx_ai_usage_status ON public.ai_usage_logs USING btree (status)
  ```

---

## ai_use_case_configs

**Columns:** 20  
**Indexes:** 4  
**Foreign Keys:** 1  
**Row Count:** 5

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `use_case_code` | character varying | 50 | - | - | NO | - |
| `use_case_name` | character varying | 200 | - | - | NO | - |
| `description` | text | - | - | - | YES | - |
| `category` | character varying | 50 | - | - | YES | - |
| `provider_id` | uuid | - | - | - | NO | - |
| `system_prompt` | text | - | - | - | YES | - |
| `prompt_template` | text | - | - | - | NO | - |
| `response_format` | character varying | 50 | - | - | NO | 'json'::character varying |
| `response_schema` | jsonb | - | - | - | YES | - |
| `model_override` | character varying | 100 | - | - | YES | - |
| `temperature_override` | numeric | - | 3 | 2 | YES | - |
| `max_tokens_override` | integer | - | 32 | - | YES | - |
| `is_enabled` | boolean | - | - | - | NO | true |
| `requires_approval` | boolean | - | - | - | NO | false |
| `daily_limit` | integer | - | 32 | - | YES | - |
| `monthly_limit` | integer | - | 32 | - | YES | - |
| `created_by` | character varying | 100 | - | - | YES | - |
| `created_at` | timestamp without time zone | - | - | - | NO | CURRENT_TIMESTAMP |
| `updated_at` | timestamp without time zone | - | - | - | NO | CURRENT_TIMESTAMP |

### Foreign Keys

| Column | References |
|--------|------------|
| `provider_id` | `ai_provider_configs.id` |

### Indexes

- **ai_use_case_configs_pkey**
  ```sql
  CREATE UNIQUE INDEX ai_use_case_configs_pkey ON public.ai_use_case_configs USING btree (id)
  ```

- **uq_ai_use_case_code**
  ```sql
  CREATE UNIQUE INDEX uq_ai_use_case_code ON public.ai_use_case_configs USING btree (use_case_code)
  ```

- **idx_ai_use_case_enabled**
  ```sql
  CREATE INDEX idx_ai_use_case_enabled ON public.ai_use_case_configs USING btree (is_enabled)
  ```

- **idx_ai_use_case_category**
  ```sql
  CREATE INDEX idx_ai_use_case_category ON public.ai_use_case_configs USING btree (category)
  ```

---

## alembic_version

**Columns:** 1  
**Indexes:** 1  
**Foreign Keys:** 0  
**Row Count:** 1

**Primary Key:** `version_num`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `version_num` | character varying | 255 | - | - | NO | - |

### Indexes

- **alembic_version_pkc**
  ```sql
  CREATE UNIQUE INDEX alembic_version_pkc ON public.alembic_version USING btree (version_num)
  ```

---

## audit_logs

**Columns:** 17  
**Indexes:** 10  
**Foreign Keys:** 1  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `event_type` | character varying | 100 | - | - | NO | - |
| `entity_type` | character varying | 100 | - | - | YES | - |
| `entity_id` | uuid | - | - | - | YES | - |
| `user_id` | uuid | - | - | - | YES | - |
| `user_name` | character varying | 255 | - | - | YES | - |
| `action` | character varying | 255 | - | - | NO | - |
| `description` | text | - | - | - | YES | - |
| `before_state` | jsonb | - | - | - | YES | - |
| `after_state` | jsonb | - | - | - | YES | - |
| `changes` | jsonb | - | - | - | YES | - |
| `ip_address` | character varying | 45 | - | - | YES | - |
| `user_agent` | character varying | 500 | - | - | YES | - |
| `session_id` | character varying | 255 | - | - | YES | - |
| `id` | uuid | - | - | - | NO | - |
| `created_at` | timestamp with time zone | - | - | - | NO | now() |
| `updated_at` | timestamp with time zone | - | - | - | NO | now() |
| `meta_data` | jsonb | - | - | - | YES | - |

### Foreign Keys

| Column | References |
|--------|------------|
| `user_id` | `users.id` |

### Indexes

- **audit_logs_pkey**
  ```sql
  CREATE UNIQUE INDEX audit_logs_pkey ON public.audit_logs USING btree (id)
  ```

- **idx_audit_logs_user**
  ```sql
  CREATE INDEX idx_audit_logs_user ON public.audit_logs USING btree (user_id)
  ```

- **idx_audit_logs_created**
  ```sql
  CREATE INDEX idx_audit_logs_created ON public.audit_logs USING btree (created_at)
  ```

- **ix_audit_logs_event_type**
  ```sql
  CREATE INDEX ix_audit_logs_event_type ON public.audit_logs USING btree (event_type)
  ```

- **ix_audit_logs_user_id**
  ```sql
  CREATE INDEX ix_audit_logs_user_id ON public.audit_logs USING btree (user_id)
  ```

- **ix_audit_logs_created_at**
  ```sql
  CREATE INDEX ix_audit_logs_created_at ON public.audit_logs USING btree (created_at)
  ```

- **idx_audit_logs_type**
  ```sql
  CREATE INDEX idx_audit_logs_type ON public.audit_logs USING btree (event_type)
  ```

- **ix_audit_logs_entity_id**
  ```sql
  CREATE INDEX ix_audit_logs_entity_id ON public.audit_logs USING btree (entity_id)
  ```

- **idx_audit_logs_entity**
  ```sql
  CREATE INDEX idx_audit_logs_entity ON public.audit_logs USING btree (entity_type, entity_id)
  ```

- **ix_audit_logs_updated_at**
  ```sql
  CREATE INDEX ix_audit_logs_updated_at ON public.audit_logs USING btree (updated_at)
  ```

---

## batches

**Columns:** 19  
**Indexes:** 12  
**Foreign Keys:** 5  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `project_id` | uuid | - | - | - | NO | - |
| `wave_id` | uuid | - | - | - | YES | - |
| `operating_company_id` | uuid | - | - | - | YES | - |
| `batch_name` | character varying | 255 | - | - | NO | - |
| `source_system` | character varying | 100 | - | - | YES | - |
| `extract_date` | date | - | - | - | YES | - |
| `received_date` | date | - | - | - | YES | - |
| `uploader_user_id` | uuid | - | - | - | YES | - |
| `notes` | text | - | - | - | YES | - |
| `status` | USER-DEFINED | - | - | - | NO | - |
| `file_count` | integer | - | 32 | - | NO | - |
| `total_record_count` | integer | - | 32 | - | NO | - |
| `metadata` | json | - | - | - | YES | - |
| `id` | uuid | - | - | - | NO | - |
| `created_at` | timestamp with time zone | - | - | - | NO | now() |
| `updated_at` | timestamp with time zone | - | - | - | NO | now() |
| `created_by` | uuid | - | - | - | YES | - |
| `updated_by` | uuid | - | - | - | YES | - |
| `entity_type_id` | uuid | - | - | - | YES | - |

### Foreign Keys

| Column | References |
|--------|------------|
| `project_id` | `projects.id` |
| `wave_id` | `waves.id` |
| `operating_company_id` | `operating_companies.id` |
| `uploader_user_id` | `users.id` |
| `entity_type_id` | `entity_types.id` |

### Indexes

- **batches_pkey**
  ```sql
  CREATE UNIQUE INDEX batches_pkey ON public.batches USING btree (id)
  ```

- **ix_batches_operating_company_id**
  ```sql
  CREATE INDEX ix_batches_operating_company_id ON public.batches USING btree (operating_company_id)
  ```

- **ix_batches_wave_id**
  ```sql
  CREATE INDEX ix_batches_wave_id ON public.batches USING btree (wave_id)
  ```

- **idx_batches_dates**
  ```sql
  CREATE INDEX idx_batches_dates ON public.batches USING btree (extract_date, received_date)
  ```

- **idx_batches_status**
  ```sql
  CREATE INDEX idx_batches_status ON public.batches USING btree (status)
  ```

- **ix_batches_updated_by**
  ```sql
  CREATE INDEX ix_batches_updated_by ON public.batches USING btree (updated_by)
  ```

- **idx_batches_opco**
  ```sql
  CREATE INDEX idx_batches_opco ON public.batches USING btree (operating_company_id)
  ```

- **ix_batches_created_at**
  ```sql
  CREATE INDEX ix_batches_created_at ON public.batches USING btree (created_at)
  ```

- **ix_batches_created_by**
  ```sql
  CREATE INDEX ix_batches_created_by ON public.batches USING btree (created_by)
  ```

- **ix_batches_updated_at**
  ```sql
  CREATE INDEX ix_batches_updated_at ON public.batches USING btree (updated_at)
  ```

- **ix_batches_project_id**
  ```sql
  CREATE INDEX ix_batches_project_id ON public.batches USING btree (project_id)
  ```

- **ix_batches_entity_type_id**
  ```sql
  CREATE INDEX ix_batches_entity_type_id ON public.batches USING btree (entity_type_id)
  ```

---

## cell_overrides

**Columns:** 18  
**Indexes:** 10  
**Foreign Keys:** 4  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `version_id` | uuid | - | - | - | NO | - |
| `row_id` | uuid | - | - | - | NO | - |
| `column_key` | character varying | 100 | - | - | NO | - |
| `original_value` | text | - | - | - | YES | - |
| `override_value` | text | - | - | - | YES | - |
| `reason` | text | - | - | - | YES | - |
| `issue_id` | uuid | - | - | - | YES | - |
| `applied_by` | uuid | - | - | - | NO | - |
| `applied_at` | timestamp with time zone | - | - | - | NO | - |
| `requires_approval` | boolean | - | - | - | NO | - |
| `is_approved` | boolean | - | - | - | NO | - |
| `approved_by` | uuid | - | - | - | YES | - |
| `approved_at` | timestamp with time zone | - | - | - | YES | - |
| `is_active` | boolean | - | - | - | NO | - |
| `superseded_by_override_id` | uuid | - | - | - | YES | - |
| `id` | uuid | - | - | - | NO | - |
| `created_at` | timestamp with time zone | - | - | - | NO | now() |
| `updated_at` | timestamp with time zone | - | - | - | NO | now() |

### Foreign Keys

| Column | References |
|--------|------------|
| `version_id` | `dataset_versions.id` |
| `row_id` | `version_rows.id` |
| `issue_id` | `issues.id` |
| `superseded_by_override_id` | `cell_overrides.id` |

### Indexes

- **cell_overrides_pkey**
  ```sql
  CREATE UNIQUE INDEX cell_overrides_pkey ON public.cell_overrides USING btree (id)
  ```

- **ix_cell_overrides_issue_id**
  ```sql
  CREATE INDEX ix_cell_overrides_issue_id ON public.cell_overrides USING btree (issue_id)
  ```

- **idx_cell_overrides_version**
  ```sql
  CREATE INDEX idx_cell_overrides_version ON public.cell_overrides USING btree (version_id)
  ```

- **ix_cell_overrides_version_id**
  ```sql
  CREATE INDEX ix_cell_overrides_version_id ON public.cell_overrides USING btree (version_id)
  ```

- **ix_cell_overrides_row_id**
  ```sql
  CREATE INDEX ix_cell_overrides_row_id ON public.cell_overrides USING btree (row_id)
  ```

- **idx_cell_overrides_row**
  ```sql
  CREATE INDEX idx_cell_overrides_row ON public.cell_overrides USING btree (row_id)
  ```

- **ix_cell_overrides_created_at**
  ```sql
  CREATE INDEX ix_cell_overrides_created_at ON public.cell_overrides USING btree (created_at)
  ```

- **ix_cell_overrides_updated_at**
  ```sql
  CREATE INDEX ix_cell_overrides_updated_at ON public.cell_overrides USING btree (updated_at)
  ```

- **idx_cell_overrides_active**
  ```sql
  CREATE INDEX idx_cell_overrides_active ON public.cell_overrides USING btree (is_active)
  ```

- **ix_cell_overrides_superseded_by_override_id**
  ```sql
  CREATE INDEX ix_cell_overrides_superseded_by_override_id ON public.cell_overrides USING btree (superseded_by_override_id)
  ```

---

## column_profiles

**Columns:** 23  
**Indexes:** 7  
**Foreign Keys:** 2  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `version_id` | uuid | - | - | - | NO | - |
| `column_id` | uuid | - | - | - | NO | - |
| `row_count` | bigint | - | 64 | - | NO | - |
| `null_count` | bigint | - | 64 | - | NO | - |
| `null_percentage` | double precision | - | 53 | - | NO | - |
| `distinct_count` | bigint | - | 64 | - | YES | - |
| `distinct_percentage` | double precision | - | 53 | - | YES | - |
| `min_length` | integer | - | 32 | - | YES | - |
| `max_length` | integer | - | 32 | - | YES | - |
| `avg_length` | double precision | - | 53 | - | YES | - |
| `min_value` | double precision | - | 53 | - | YES | - |
| `max_value` | double precision | - | 53 | - | YES | - |
| `mean_value` | double precision | - | 53 | - | YES | - |
| `median_value` | double precision | - | 53 | - | YES | - |
| `std_dev` | double precision | - | 53 | - | YES | - |
| `top_patterns` | jsonb | - | - | - | YES | - |
| `top_values` | jsonb | - | - | - | YES | - |
| `outlier_count` | integer | - | 32 | - | NO | - |
| `outlier_percentage` | double precision | - | 53 | - | NO | - |
| `profile_data` | jsonb | - | - | - | YES | - |
| `id` | uuid | - | - | - | NO | - |
| `created_at` | timestamp with time zone | - | - | - | NO | now() |
| `updated_at` | timestamp with time zone | - | - | - | NO | now() |

### Foreign Keys

| Column | References |
|--------|------------|
| `version_id` | `dataset_versions.id` |
| `column_id` | `version_columns.id` |

### Indexes

- **column_profiles_pkey**
  ```sql
  CREATE UNIQUE INDEX column_profiles_pkey ON public.column_profiles USING btree (id)
  ```

- **uq_profile_per_column**
  ```sql
  CREATE UNIQUE INDEX uq_profile_per_column ON public.column_profiles USING btree (version_id, column_id)
  ```

- **ix_column_profiles_column_id**
  ```sql
  CREATE INDEX ix_column_profiles_column_id ON public.column_profiles USING btree (column_id)
  ```

- **idx_column_profiles_version**
  ```sql
  CREATE INDEX idx_column_profiles_version ON public.column_profiles USING btree (version_id)
  ```

- **ix_column_profiles_created_at**
  ```sql
  CREATE INDEX ix_column_profiles_created_at ON public.column_profiles USING btree (created_at)
  ```

- **ix_column_profiles_version_id**
  ```sql
  CREATE INDEX ix_column_profiles_version_id ON public.column_profiles USING btree (version_id)
  ```

- **ix_column_profiles_updated_at**
  ```sql
  CREATE INDEX ix_column_profiles_updated_at ON public.column_profiles USING btree (updated_at)
  ```

---

## column_tags

**Columns:** 11  
**Indexes:** 4  
**Foreign Keys:** 0  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `tag_code` | character varying | 100 | - | - | NO | - |
| `tag_group` | character varying | 50 | - | - | YES | - |
| `display_name` | character varying | 255 | - | - | NO | - |
| `description` | text | - | - | - | YES | - |
| `expected_data_type` | USER-DEFINED | - | - | - | YES | - |
| `validation_pattern` | character varying | 500 | - | - | YES | - |
| `is_system_tag` | boolean | - | - | - | NO | - |
| `metadata` | json | - | - | - | YES | - |
| `id` | uuid | - | - | - | NO | - |
| `created_at` | timestamp with time zone | - | - | - | NO | now() |
| `updated_at` | timestamp with time zone | - | - | - | NO | now() |

### Indexes

- **column_tags_pkey**
  ```sql
  CREATE UNIQUE INDEX column_tags_pkey ON public.column_tags USING btree (id)
  ```

- **ix_column_tags_updated_at**
  ```sql
  CREATE INDEX ix_column_tags_updated_at ON public.column_tags USING btree (updated_at)
  ```

- **ix_column_tags_tag_code**
  ```sql
  CREATE UNIQUE INDEX ix_column_tags_tag_code ON public.column_tags USING btree (tag_code)
  ```

- **ix_column_tags_created_at**
  ```sql
  CREATE INDEX ix_column_tags_created_at ON public.column_tags USING btree (created_at)
  ```

---

## config_client

**Columns:** 22  
**Indexes:** 3  
**Foreign Keys:** 0  
**Row Count:** 1

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | bigint | - | 64 | - | NO | nextval('config_client_id_seq'::regclass) |
| `drop_excess_requests` | boolean | - | - | - | YES | false |
| `prometheus_labels_json` | text | - | - | - | YES | - |
| `allowed_origins_json` | text | - | - | - | YES | - |
| `allowed_headers_json` | text | - | - | - | YES | - |
| `header_filter_config_json` | text | - | - | - | YES | - |
| `initial_pool_size` | bigint | - | 64 | - | YES | 300 |
| `enable_logging` | boolean | - | - | - | YES | - |
| `disable_content_logging` | boolean | - | - | - | YES | false |
| `disable_db_pings_in_health` | boolean | - | - | - | YES | false |
| `log_retention_days` | bigint | - | 64 | - | YES | 365 |
| `enable_governance` | boolean | - | - | - | YES | - |
| `enforce_governance_header` | boolean | - | - | - | YES | - |
| `allow_direct_keys` | boolean | - | - | - | YES | - |
| `max_request_body_size_mb` | bigint | - | 64 | - | YES | 100 |
| `mcp_agent_depth` | bigint | - | 64 | - | YES | 10 |
| `mcp_tool_execution_timeout` | bigint | - | 64 | - | YES | 30 |
| `mcp_code_mode_binding_level` | text | - | - | - | YES | 'server'::text |
| `enable_litellm_fallbacks` | boolean | - | - | - | YES | false |
| `config_hash` | character varying | 255 | - | - | YES | - |
| `created_at` | timestamp with time zone | - | - | - | NO | - |
| `updated_at` | timestamp with time zone | - | - | - | NO | - |

### Indexes

- **config_client_pkey**
  ```sql
  CREATE UNIQUE INDEX config_client_pkey ON public.config_client USING btree (id)
  ```

- **idx_config_client_updated_at**
  ```sql
  CREATE INDEX idx_config_client_updated_at ON public.config_client USING btree (updated_at)
  ```

- **idx_config_client_created_at**
  ```sql
  CREATE INDEX idx_config_client_created_at ON public.config_client USING btree (created_at)
  ```

---

## config_env_keys

**Columns:** 7  
**Indexes:** 5  
**Foreign Keys:** 0  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | bigint | - | 64 | - | NO | nextval('config_env_keys_id_seq'::regclass) |
| `env_var` | character varying | 255 | - | - | NO | - |
| `provider` | character varying | 50 | - | - | YES | - |
| `key_type` | character varying | 50 | - | - | NO | - |
| `config_path` | character varying | 500 | - | - | NO | - |
| `key_id` | character varying | 255 | - | - | YES | - |
| `created_at` | timestamp with time zone | - | - | - | NO | - |

### Indexes

- **config_env_keys_pkey**
  ```sql
  CREATE UNIQUE INDEX config_env_keys_pkey ON public.config_env_keys USING btree (id)
  ```

- **idx_config_env_keys_created_at**
  ```sql
  CREATE INDEX idx_config_env_keys_created_at ON public.config_env_keys USING btree (created_at)
  ```

- **idx_config_env_keys_key_id**
  ```sql
  CREATE INDEX idx_config_env_keys_key_id ON public.config_env_keys USING btree (key_id)
  ```

- **idx_config_env_keys_provider**
  ```sql
  CREATE INDEX idx_config_env_keys_provider ON public.config_env_keys USING btree (provider)
  ```

- **idx_config_env_keys_env_var**
  ```sql
  CREATE INDEX idx_config_env_keys_env_var ON public.config_env_keys USING btree (env_var)
  ```

---

## config_hashes

**Columns:** 4  
**Indexes:** 4  
**Foreign Keys:** 0  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | bigint | - | 64 | - | NO | nextval('config_hashes_id_seq'::regclass) |
| `hash` | character varying | 255 | - | - | NO | - |
| `created_at` | timestamp with time zone | - | - | - | NO | - |
| `updated_at` | timestamp with time zone | - | - | - | NO | - |

### Indexes

- **config_hashes_pkey**
  ```sql
  CREATE UNIQUE INDEX config_hashes_pkey ON public.config_hashes USING btree (id)
  ```

- **idx_config_hashes_updated_at**
  ```sql
  CREATE INDEX idx_config_hashes_updated_at ON public.config_hashes USING btree (updated_at)
  ```

- **idx_config_hashes_created_at**
  ```sql
  CREATE INDEX idx_config_hashes_created_at ON public.config_hashes USING btree (created_at)
  ```

- **idx_config_hashes_hash**
  ```sql
  CREATE UNIQUE INDEX idx_config_hashes_hash ON public.config_hashes USING btree (hash)
  ```

---

## config_keys

**Columns:** 31  
**Indexes:** 7  
**Foreign Keys:** 1  
**Row Count:** 4

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | bigint | - | 64 | - | NO | nextval('config_keys_id_seq'::regclass) |
| `name` | character varying | 255 | - | - | NO | - |
| `provider_id` | bigint | - | 64 | - | NO | - |
| `provider` | character varying | 50 | - | - | YES | - |
| `key_id` | character varying | 255 | - | - | NO | - |
| `value` | text | - | - | - | NO | - |
| `models_json` | text | - | - | - | YES | - |
| `weight` | numeric | - | - | - | YES | - |
| `enabled` | boolean | - | - | - | YES | true |
| `created_at` | timestamp with time zone | - | - | - | NO | - |
| `updated_at` | timestamp with time zone | - | - | - | NO | - |
| `config_hash` | character varying | 255 | - | - | YES | - |
| `azure_endpoint` | text | - | - | - | YES | - |
| `azure_api_version` | character varying | 50 | - | - | YES | - |
| `azure_deployments_json` | text | - | - | - | YES | - |
| `azure_client_id` | character varying | 255 | - | - | YES | - |
| `azure_client_secret` | text | - | - | - | YES | - |
| `azure_tenant_id` | character varying | 255 | - | - | YES | - |
| `vertex_project_id` | character varying | 255 | - | - | YES | - |
| `vertex_project_number` | character varying | 255 | - | - | YES | - |
| `vertex_region` | character varying | 100 | - | - | YES | - |
| `vertex_auth_credentials` | text | - | - | - | YES | - |
| `vertex_deployments_json` | text | - | - | - | YES | - |
| `bedrock_access_key` | character varying | 255 | - | - | YES | - |
| `bedrock_secret_key` | text | - | - | - | YES | - |
| `bedrock_session_token` | text | - | - | - | YES | - |
| `bedrock_region` | character varying | 100 | - | - | YES | - |
| `bedrock_arn` | text | - | - | - | YES | - |
| `bedrock_deployments_json` | text | - | - | - | YES | - |
| `bedrock_batch_s3_config_json` | text | - | - | - | YES | - |
| `use_for_batch_api` | boolean | - | - | - | YES | false |

### Foreign Keys

| Column | References |
|--------|------------|
| `provider_id` | `config_providers.id` |

### Indexes

- **config_keys_pkey**
  ```sql
  CREATE UNIQUE INDEX config_keys_pkey ON public.config_keys USING btree (id)
  ```

- **idx_config_keys_updated_at**
  ```sql
  CREATE INDEX idx_config_keys_updated_at ON public.config_keys USING btree (updated_at)
  ```

- **idx_config_keys_created_at**
  ```sql
  CREATE INDEX idx_config_keys_created_at ON public.config_keys USING btree (created_at)
  ```

- **idx_key_id**
  ```sql
  CREATE UNIQUE INDEX idx_key_id ON public.config_keys USING btree (key_id)
  ```

- **idx_config_keys_provider**
  ```sql
  CREATE INDEX idx_config_keys_provider ON public.config_keys USING btree (provider)
  ```

- **idx_config_keys_provider_id**
  ```sql
  CREATE INDEX idx_config_keys_provider_id ON public.config_keys USING btree (provider_id)
  ```

- **idx_key_name**
  ```sql
  CREATE UNIQUE INDEX idx_key_name ON public.config_keys USING btree (name)
  ```

---

## config_log_store

**Columns:** 6  
**Indexes:** 3  
**Foreign Keys:** 0  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | bigint | - | 64 | - | NO | nextval('config_log_store_id_seq'::regclass) |
| `enabled` | boolean | - | - | - | YES | - |
| `type` | character varying | 50 | - | - | NO | - |
| `config` | text | - | - | - | YES | - |
| `created_at` | timestamp with time zone | - | - | - | NO | - |
| `updated_at` | timestamp with time zone | - | - | - | NO | - |

### Indexes

- **config_log_store_pkey**
  ```sql
  CREATE UNIQUE INDEX config_log_store_pkey ON public.config_log_store USING btree (id)
  ```

- **idx_config_log_store_updated_at**
  ```sql
  CREATE INDEX idx_config_log_store_updated_at ON public.config_log_store USING btree (updated_at)
  ```

- **idx_config_log_store_created_at**
  ```sql
  CREATE INDEX idx_config_log_store_created_at ON public.config_log_store USING btree (created_at)
  ```

---

## config_mcp_clients

**Columns:** 14  
**Indexes:** 5  
**Foreign Keys:** 0  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | bigint | - | 64 | - | NO | nextval('config_mcp_clients_id_seq'::regclass) |
| `client_id` | character varying | 255 | - | - | NO | - |
| `name` | character varying | 255 | - | - | NO | - |
| `is_code_mode_client` | boolean | - | - | - | YES | false |
| `connection_type` | character varying | 20 | - | - | NO | - |
| `connection_string` | text | - | - | - | YES | - |
| `stdio_config_json` | text | - | - | - | YES | - |
| `tools_to_execute_json` | text | - | - | - | YES | - |
| `tools_to_auto_execute_json` | text | - | - | - | YES | - |
| `headers_json` | text | - | - | - | YES | - |
| `is_ping_available` | boolean | - | - | - | YES | true |
| `config_hash` | character varying | 255 | - | - | YES | - |
| `created_at` | timestamp with time zone | - | - | - | NO | - |
| `updated_at` | timestamp with time zone | - | - | - | NO | - |

### Indexes

- **config_mcp_clients_pkey**
  ```sql
  CREATE UNIQUE INDEX config_mcp_clients_pkey ON public.config_mcp_clients USING btree (id)
  ```

- **idx_config_mcp_clients_updated_at**
  ```sql
  CREATE INDEX idx_config_mcp_clients_updated_at ON public.config_mcp_clients USING btree (updated_at)
  ```

- **idx_config_mcp_clients_created_at**
  ```sql
  CREATE INDEX idx_config_mcp_clients_created_at ON public.config_mcp_clients USING btree (created_at)
  ```

- **idx_config_mcp_clients_name**
  ```sql
  CREATE UNIQUE INDEX idx_config_mcp_clients_name ON public.config_mcp_clients USING btree (name)
  ```

- **idx_config_mcp_clients_client_id**
  ```sql
  CREATE UNIQUE INDEX idx_config_mcp_clients_client_id ON public.config_mcp_clients USING btree (client_id)
  ```

---

## config_models

**Columns:** 5  
**Indexes:** 3  
**Foreign Keys:** 1  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | text | - | - | - | NO | - |
| `provider_id` | bigint | - | 64 | - | NO | - |
| `name` | text | - | - | - | YES | - |
| `created_at` | timestamp with time zone | - | - | - | YES | - |
| `updated_at` | timestamp with time zone | - | - | - | YES | - |

### Foreign Keys

| Column | References |
|--------|------------|
| `provider_id` | `config_providers.id` |

### Indexes

- **config_models_pkey**
  ```sql
  CREATE UNIQUE INDEX config_models_pkey ON public.config_models USING btree (id)
  ```

- **idx_provider_name**
  ```sql
  CREATE UNIQUE INDEX idx_provider_name ON public.config_models USING btree (provider_id, name)
  ```

- **idx_config_models_provider_id**
  ```sql
  CREATE INDEX idx_config_models_provider_id ON public.config_models USING btree (provider_id)
  ```

---

## config_plugins

**Columns:** 10  
**Indexes:** 4  
**Foreign Keys:** 0  
**Row Count:** 3

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | bigint | - | 64 | - | NO | nextval('config_plugins_id_seq'::regclass) |
| `name` | character varying | 255 | - | - | NO | - |
| `enabled` | boolean | - | - | - | YES | - |
| `path` | text | - | - | - | YES | - |
| `config_json` | text | - | - | - | YES | - |
| `created_at` | timestamp with time zone | - | - | - | NO | - |
| `version` | smallint | - | 16 | - | NO | 1 |
| `updated_at` | timestamp with time zone | - | - | - | NO | - |
| `is_custom` | boolean | - | - | - | NO | false |
| `config_hash` | character varying | 255 | - | - | YES | - |

### Indexes

- **config_plugins_pkey**
  ```sql
  CREATE UNIQUE INDEX config_plugins_pkey ON public.config_plugins USING btree (id)
  ```

- **idx_config_plugins_updated_at**
  ```sql
  CREATE INDEX idx_config_plugins_updated_at ON public.config_plugins USING btree (updated_at)
  ```

- **idx_config_plugins_created_at**
  ```sql
  CREATE INDEX idx_config_plugins_created_at ON public.config_plugins USING btree (created_at)
  ```

- **idx_config_plugins_name**
  ```sql
  CREATE UNIQUE INDEX idx_config_plugins_name ON public.config_plugins USING btree (name)
  ```

---

## config_providers

**Columns:** 13  
**Indexes:** 6  
**Foreign Keys:** 2  
**Row Count:** 4

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | bigint | - | 64 | - | NO | nextval('config_providers_id_seq'::regclass) |
| `name` | character varying | 50 | - | - | NO | - |
| `network_config_json` | text | - | - | - | YES | - |
| `concurrency_buffer_json` | text | - | - | - | YES | - |
| `proxy_config_json` | text | - | - | - | YES | - |
| `custom_provider_config_json` | text | - | - | - | YES | - |
| `send_back_raw_request` | boolean | - | - | - | YES | - |
| `send_back_raw_response` | boolean | - | - | - | YES | - |
| `created_at` | timestamp with time zone | - | - | - | NO | - |
| `updated_at` | timestamp with time zone | - | - | - | NO | - |
| `budget_id` | character varying | 255 | - | - | YES | - |
| `rate_limit_id` | character varying | 255 | - | - | YES | - |
| `config_hash` | character varying | 255 | - | - | YES | - |

### Foreign Keys

| Column | References |
|--------|------------|
| `budget_id` | `governance_budgets.id` |
| `rate_limit_id` | `governance_rate_limits.id` |

### Indexes

- **config_providers_pkey**
  ```sql
  CREATE UNIQUE INDEX config_providers_pkey ON public.config_providers USING btree (id)
  ```

- **idx_provider_rate_limit**
  ```sql
  CREATE INDEX idx_provider_rate_limit ON public.config_providers USING btree (rate_limit_id)
  ```

- **idx_provider_budget**
  ```sql
  CREATE INDEX idx_provider_budget ON public.config_providers USING btree (budget_id)
  ```

- **idx_config_providers_updated_at**
  ```sql
  CREATE INDEX idx_config_providers_updated_at ON public.config_providers USING btree (updated_at)
  ```

- **idx_config_providers_created_at**
  ```sql
  CREATE INDEX idx_config_providers_created_at ON public.config_providers USING btree (created_at)
  ```

- **idx_config_providers_name**
  ```sql
  CREATE UNIQUE INDEX idx_config_providers_name ON public.config_providers USING btree (name)
  ```

---

## config_vector_store

**Columns:** 9  
**Indexes:** 3  
**Foreign Keys:** 0  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | bigint | - | 64 | - | NO | nextval('config_vector_store_id_seq'::regclass) |
| `enabled` | boolean | - | - | - | YES | - |
| `type` | character varying | 50 | - | - | NO | - |
| `ttl_seconds` | bigint | - | 64 | - | YES | 300 |
| `cache_by_model` | boolean | - | - | - | YES | - |
| `cache_by_provider` | boolean | - | - | - | YES | - |
| `config` | text | - | - | - | YES | - |
| `created_at` | timestamp with time zone | - | - | - | NO | - |
| `updated_at` | timestamp with time zone | - | - | - | NO | - |

### Indexes

- **config_vector_store_pkey**
  ```sql
  CREATE UNIQUE INDEX config_vector_store_pkey ON public.config_vector_store USING btree (id)
  ```

- **idx_config_vector_store_updated_at**
  ```sql
  CREATE INDEX idx_config_vector_store_updated_at ON public.config_vector_store USING btree (updated_at)
  ```

- **idx_config_vector_store_created_at**
  ```sql
  CREATE INDEX idx_config_vector_store_created_at ON public.config_vector_store USING btree (created_at)
  ```

---

## dataset_versions

**Columns:** 29  
**Indexes:** 13  
**Foreign Keys:** 5  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `dataset_id` | uuid | - | - | - | NO | - |
| `batch_id` | uuid | - | - | - | YES | - |
| `file_id` | uuid | - | - | - | YES | - |
| `parent_version_id` | uuid | - | - | - | YES | - |
| `transform_set_id` | uuid | - | - | - | YES | - |
| `version_number` | integer | - | 32 | - | NO | - |
| `status` | USER-DEFINED | - | - | - | NO | - |
| `locked_at` | timestamp with time zone | - | - | - | YES | - |
| `locked_by` | uuid | - | - | - | YES | - |
| `record_count` | bigint | - | 64 | - | NO | - |
| `column_count` | integer | - | 32 | - | NO | - |
| `profile_summary` | json | - | - | - | YES | - |
| `notes` | text | - | - | - | YES | - |
| `id` | uuid | - | - | - | NO | - |
| `created_at` | timestamp with time zone | - | - | - | NO | now() |
| `updated_at` | timestamp with time zone | - | - | - | NO | now() |
| `created_by` | uuid | - | - | - | YES | - |
| `updated_by` | uuid | - | - | - | YES | - |
| `load_method` | character varying | 50 | - | - | YES | - |
| `load_config` | json | - | - | - | YES | - |
| `load_file_path` | character varying | 1000 | - | - | YES | - |
| `load_job_id` | character varying | 255 | - | - | YES | - |
| `load_status` | character varying | 50 | - | - | YES | - |
| `load_started_at` | timestamp with time zone | - | - | - | YES | - |
| `load_completed_at` | timestamp with time zone | - | - | - | YES | - |
| `load_error_message` | text | - | - | - | YES | - |
| `load_records_processed` | integer | - | 32 | - | YES | - |
| `load_records_success` | integer | - | 32 | - | YES | - |
| `load_records_failed` | integer | - | 32 | - | YES | - |

### Foreign Keys

| Column | References |
|--------|------------|
| `dataset_id` | `datasets.id` |
| `batch_id` | `batches.id` |
| `file_id` | `files.id` |
| `parent_version_id` | `dataset_versions.id` |
| `transform_set_id` | `transform_sets.id` |

### Indexes

- **dataset_versions_pkey**
  ```sql
  CREATE UNIQUE INDEX dataset_versions_pkey ON public.dataset_versions USING btree (id)
  ```

- **uq_version_number_per_dataset**
  ```sql
  CREATE UNIQUE INDEX uq_version_number_per_dataset ON public.dataset_versions USING btree (dataset_id, version_number)
  ```

- **idx_dataset_versions_status**
  ```sql
  CREATE INDEX idx_dataset_versions_status ON public.dataset_versions USING btree (status)
  ```

- **idx_dataset_versions_parent**
  ```sql
  CREATE INDEX idx_dataset_versions_parent ON public.dataset_versions USING btree (parent_version_id)
  ```

- **ix_dataset_versions_dataset_id**
  ```sql
  CREATE INDEX ix_dataset_versions_dataset_id ON public.dataset_versions USING btree (dataset_id)
  ```

- **ix_dataset_versions_transform_set_id**
  ```sql
  CREATE INDEX ix_dataset_versions_transform_set_id ON public.dataset_versions USING btree (transform_set_id)
  ```

- **ix_dataset_versions_updated_at**
  ```sql
  CREATE INDEX ix_dataset_versions_updated_at ON public.dataset_versions USING btree (updated_at)
  ```

- **ix_dataset_versions_created_by**
  ```sql
  CREATE INDEX ix_dataset_versions_created_by ON public.dataset_versions USING btree (created_by)
  ```

- **ix_dataset_versions_parent_version_id**
  ```sql
  CREATE INDEX ix_dataset_versions_parent_version_id ON public.dataset_versions USING btree (parent_version_id)
  ```

- **ix_dataset_versions_created_at**
  ```sql
  CREATE INDEX ix_dataset_versions_created_at ON public.dataset_versions USING btree (created_at)
  ```

- **ix_dataset_versions_batch_id**
  ```sql
  CREATE INDEX ix_dataset_versions_batch_id ON public.dataset_versions USING btree (batch_id)
  ```

- **ix_dataset_versions_file_id**
  ```sql
  CREATE INDEX ix_dataset_versions_file_id ON public.dataset_versions USING btree (file_id)
  ```

- **ix_dataset_versions_updated_by**
  ```sql
  CREATE INDEX ix_dataset_versions_updated_by ON public.dataset_versions USING btree (updated_by)
  ```

---

## datasets

**Columns:** 19  
**Indexes:** 19  
**Foreign Keys:** 6  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `project_id` | uuid | - | - | - | NO | - |
| `operating_company_id` | uuid | - | - | - | YES | - |
| `erp_system_id` | uuid | - | - | - | YES | - |
| `erp_module_id` | uuid | - | - | - | YES | - |
| `entity_type_id` | uuid | - | - | - | YES | - |
| `parent_dataset_id` | uuid | - | - | - | YES | - |
| `dataset_code` | character varying | 100 | - | - | NO | - |
| `dataset_name` | character varying | 255 | - | - | NO | - |
| `domain` | character varying | 100 | - | - | YES | - |
| `entity_type` | character varying | 100 | - | - | YES | - |
| `description` | text | - | - | - | YES | - |
| `current_version_number` | integer | - | 32 | - | NO | - |
| `ready_version_id` | uuid | - | - | - | YES | - |
| `metadata` | json | - | - | - | YES | - |
| `id` | uuid | - | - | - | NO | - |
| `created_at` | timestamp with time zone | - | - | - | NO | now() |
| `updated_at` | timestamp with time zone | - | - | - | NO | now() |
| `created_by` | uuid | - | - | - | YES | - |
| `updated_by` | uuid | - | - | - | YES | - |

### Foreign Keys

| Column | References |
|--------|------------|
| `project_id` | `projects.id` |
| `operating_company_id` | `operating_companies.id` |
| `erp_system_id` | `erp_systems.id` |
| `erp_module_id` | `erp_modules.id` |
| `entity_type_id` | `entity_types.id` |
| `parent_dataset_id` | `datasets.id` |

### Indexes

- **datasets_pkey**
  ```sql
  CREATE UNIQUE INDEX datasets_pkey ON public.datasets USING btree (id)
  ```

- **uq_dataset_code_per_project**
  ```sql
  CREATE UNIQUE INDEX uq_dataset_code_per_project ON public.datasets USING btree (project_id, dataset_code)
  ```

- **idx_datasets_domain**
  ```sql
  CREATE INDEX idx_datasets_domain ON public.datasets USING btree (domain)
  ```

- **idx_datasets_erp_module**
  ```sql
  CREATE INDEX idx_datasets_erp_module ON public.datasets USING btree (erp_module_id)
  ```

- **ix_datasets_erp_module_id**
  ```sql
  CREATE INDEX ix_datasets_erp_module_id ON public.datasets USING btree (erp_module_id)
  ```

- **ix_datasets_entity_type_id**
  ```sql
  CREATE INDEX ix_datasets_entity_type_id ON public.datasets USING btree (entity_type_id)
  ```

- **ix_datasets_updated_by**
  ```sql
  CREATE INDEX ix_datasets_updated_by ON public.datasets USING btree (updated_by)
  ```

- **idx_datasets_parent**
  ```sql
  CREATE INDEX idx_datasets_parent ON public.datasets USING btree (parent_dataset_id)
  ```

- **ix_datasets_operating_company_id**
  ```sql
  CREATE INDEX ix_datasets_operating_company_id ON public.datasets USING btree (operating_company_id)
  ```

- **ix_datasets_erp_system_id**
  ```sql
  CREATE INDEX ix_datasets_erp_system_id ON public.datasets USING btree (erp_system_id)
  ```

- **ix_datasets_created_by**
  ```sql
  CREATE INDEX ix_datasets_created_by ON public.datasets USING btree (created_by)
  ```

- **ix_datasets_updated_at**
  ```sql
  CREATE INDEX ix_datasets_updated_at ON public.datasets USING btree (updated_at)
  ```

- **idx_datasets_opco**
  ```sql
  CREATE INDEX idx_datasets_opco ON public.datasets USING btree (operating_company_id)
  ```

- **idx_datasets_erp_system**
  ```sql
  CREATE INDEX idx_datasets_erp_system ON public.datasets USING btree (erp_system_id)
  ```

- **idx_datasets_entity_type**
  ```sql
  CREATE INDEX idx_datasets_entity_type ON public.datasets USING btree (entity_type_id)
  ```

- **ix_datasets_project_id**
  ```sql
  CREATE INDEX ix_datasets_project_id ON public.datasets USING btree (project_id)
  ```

- **ix_datasets_ready_version_id**
  ```sql
  CREATE INDEX ix_datasets_ready_version_id ON public.datasets USING btree (ready_version_id)
  ```

- **ix_datasets_parent_dataset_id**
  ```sql
  CREATE INDEX ix_datasets_parent_dataset_id ON public.datasets USING btree (parent_dataset_id)
  ```

- **ix_datasets_created_at**
  ```sql
  CREATE INDEX ix_datasets_created_at ON public.datasets USING btree (created_at)
  ```

---

## decision_comments

**Columns:** 11  
**Indexes:** 6  
**Foreign Keys:** 2  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | - |
| `decision_id` | uuid | - | - | - | NO | - |
| `parent_comment_id` | uuid | - | - | - | YES | - |
| `comment_type` | USER-DEFINED | - | - | - | NO | - |
| `comment_text` | text | - | - | - | NO | - |
| `mentions` | jsonb | - | - | - | YES | - |
| `attachments` | jsonb | - | - | - | YES | - |
| `created_by` | character varying | 100 | - | - | NO | - |
| `created_at` | timestamp without time zone | - | - | - | NO | - |
| `updated_at` | timestamp without time zone | - | - | - | YES | - |
| `is_deleted` | boolean | - | - | - | NO | - |

### Foreign Keys

| Column | References |
|--------|------------|
| `decision_id` | `decisions.id` |
| `parent_comment_id` | `decision_comments.id` |

### Indexes

- **decision_comments_pkey**
  ```sql
  CREATE UNIQUE INDEX decision_comments_pkey ON public.decision_comments USING btree (id)
  ```

- **idx_decision_comment_created**
  ```sql
  CREATE INDEX idx_decision_comment_created ON public.decision_comments USING btree (decision_id, created_at)
  ```

- **ix_decision_comments_created_at**
  ```sql
  CREATE INDEX ix_decision_comments_created_at ON public.decision_comments USING btree (created_at)
  ```

- **ix_decision_comments_created_by**
  ```sql
  CREATE INDEX ix_decision_comments_created_by ON public.decision_comments USING btree (created_by)
  ```

- **ix_decision_comments_decision_id**
  ```sql
  CREATE INDEX ix_decision_comments_decision_id ON public.decision_comments USING btree (decision_id)
  ```

- **ix_decision_comments_parent_comment_id**
  ```sql
  CREATE INDEX ix_decision_comments_parent_comment_id ON public.decision_comments USING btree (parent_comment_id)
  ```

---

## decision_history

**Columns:** 14  
**Indexes:** 5  
**Foreign Keys:** 1  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | - |
| `decision_id` | uuid | - | - | - | NO | - |
| `field_name` | character varying | 100 | - | - | NO | - |
| `old_value` | text | - | - | - | YES | - |
| `new_value` | text | - | - | - | YES | - |
| `old_value_json` | jsonb | - | - | - | YES | - |
| `new_value_json` | jsonb | - | - | - | YES | - |
| `change_type` | character varying | 50 | - | - | NO | - |
| `change_description` | text | - | - | - | YES | - |
| `changed_by` | character varying | 100 | - | - | NO | - |
| `changed_at` | timestamp without time zone | - | - | - | NO | - |
| `ip_address` | character varying | 45 | - | - | YES | - |
| `user_agent` | character varying | 500 | - | - | YES | - |
| `meta_data` | jsonb | - | - | - | YES | - |

### Foreign Keys

| Column | References |
|--------|------------|
| `decision_id` | `decisions.id` |

### Indexes

- **decision_history_pkey**
  ```sql
  CREATE UNIQUE INDEX decision_history_pkey ON public.decision_history USING btree (id)
  ```

- **idx_decision_history_time**
  ```sql
  CREATE INDEX idx_decision_history_time ON public.decision_history USING btree (decision_id, changed_at)
  ```

- **ix_decision_history_changed_at**
  ```sql
  CREATE INDEX ix_decision_history_changed_at ON public.decision_history USING btree (changed_at)
  ```

- **ix_decision_history_changed_by**
  ```sql
  CREATE INDEX ix_decision_history_changed_by ON public.decision_history USING btree (changed_by)
  ```

- **ix_decision_history_decision_id**
  ```sql
  CREATE INDEX ix_decision_history_decision_id ON public.decision_history USING btree (decision_id)
  ```

---

## decisions

**Columns:** 52  
**Indexes:** 19  
**Foreign Keys:** 11  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `project_id` | uuid | - | - | - | NO | - |
| `issue_id` | uuid | - | - | - | YES | - |
| `title` | character varying | 500 | - | - | NO | - |
| `description` | text | - | - | - | NO | - |
| `rationale` | text | - | - | - | NO | - |
| `status` | USER-DEFINED | - | - | - | NO | - |
| `proposed_by` | character varying | 100 | - | - | NO | - |
| `proposed_at` | timestamp without time zone | - | - | - | NO | - |
| `approved_by` | character varying | 100 | - | - | YES | - |
| `approved_at` | timestamp without time zone | - | - | - | YES | - |
| `approval_notes` | text | - | - | - | YES | - |
| `requires_client_approval` | boolean | - | - | - | NO | - |
| `client_approved_by` | character varying | 100 | - | - | YES | - |
| `client_approved_at` | timestamp without time zone | - | - | - | YES | - |
| `id` | uuid | - | - | - | NO | - |
| `created_at` | timestamp without time zone | - | - | - | NO | now() |
| `updated_at` | timestamp without time zone | - | - | - | NO | now() |
| `created_by` | character varying | 100 | - | - | NO | - |
| `updated_by` | character varying | 100 | - | - | NO | - |
| `decision_number` | character varying | 50 | - | - | NO | - |
| `wave_id` | uuid | - | - | - | YES | - |
| `dataset_id` | uuid | - | - | - | YES | - |
| `superseded_by_id` | uuid | - | - | - | YES | - |
| `supersedes_id` | uuid | - | - | - | YES | - |
| `impact` | USER-DEFINED | - | - | - | NO | - |
| `alternatives_considered` | jsonb | - | - | - | YES | - |
| `implementation_notes` | text | - | - | - | YES | - |
| `requires_business_approval` | boolean | - | - | - | NO | - |
| `requires_technical_approval` | boolean | - | - | - | NO | - |
| `technical_approved_by` | character varying | 100 | - | - | YES | - |
| `technical_approved_at` | timestamp without time zone | - | - | - | YES | - |
| `technical_approval_notes` | text | - | - | - | YES | - |
| `client_approval_notes` | text | - | - | - | YES | - |
| `implemented_by` | character varying | 100 | - | - | YES | - |
| `implemented_at` | timestamp without time zone | - | - | - | YES | - |
| `implementation_evidence` | jsonb | - | - | - | YES | - |
| `affected_entities` | jsonb | - | - | - | YES | - |
| `affected_records_estimate` | integer | - | 32 | - | YES | - |
| `attachments` | jsonb | - | - | - | YES | - |
| `tags` | jsonb | - | - | - | YES | - |
| `is_deleted` | boolean | - | - | - | NO | - |
| `deleted_at` | timestamp without time zone | - | - | - | YES | - |
| `deleted_by` | character varying | 100 | - | - | YES | - |
| `decision_type` | USER-DEFINED | - | - | - | NO | - |
| `assigned_to` | character varying | 100 | - | - | YES | - |
| `assigned_at` | timestamp without time zone | - | - | - | YES | - |
| `operating_company_id` | uuid | - | - | - | YES | - |
| `erp_system_id` | uuid | - | - | - | YES | - |
| `erp_module_id` | uuid | - | - | - | YES | - |
| `entity_type_id` | uuid | - | - | - | YES | - |
| `sub_entity_type_id` | uuid | - | - | - | YES | - |
| `due_date` | timestamp without time zone | - | - | - | YES | - |

### Foreign Keys

| Column | References |
|--------|------------|
| `project_id` | `projects.id` |
| `issue_id` | `issues.id` |
| `wave_id` | `waves.id` |
| `dataset_id` | `datasets.id` |
| `superseded_by_id` | `decisions.id` |
| `supersedes_id` | `decisions.id` |
| `operating_company_id` | `operating_companies.id` |
| `erp_system_id` | `erp_systems.id` |
| `erp_module_id` | `erp_modules.id` |
| `entity_type_id` | `entity_types.id` |
| `sub_entity_type_id` | `entity_types.id` |

### Indexes

- **decisions_pkey**
  ```sql
  CREATE UNIQUE INDEX decisions_pkey ON public.decisions USING btree (id)
  ```

- **ix_decisions_issue_id**
  ```sql
  CREATE INDEX ix_decisions_issue_id ON public.decisions USING btree (issue_id)
  ```

- **ix_decisions_project_id**
  ```sql
  CREATE INDEX ix_decisions_project_id ON public.decisions USING btree (project_id)
  ```

- **ix_decisions_created_at**
  ```sql
  CREATE INDEX ix_decisions_created_at ON public.decisions USING btree (created_at)
  ```

- **idx_decision_number**
  ```sql
  CREATE INDEX idx_decision_number ON public.decisions USING btree (decision_number)
  ```

- **idx_decision_proposed**
  ```sql
  CREATE INDEX idx_decision_proposed ON public.decisions USING btree (proposed_by, proposed_at)
  ```

- **ix_decisions_dataset_id**
  ```sql
  CREATE INDEX ix_decisions_dataset_id ON public.decisions USING btree (dataset_id)
  ```

- **ix_decisions_decision_number**
  ```sql
  CREATE UNIQUE INDEX ix_decisions_decision_number ON public.decisions USING btree (decision_number)
  ```

- **ix_decisions_impact**
  ```sql
  CREATE INDEX ix_decisions_impact ON public.decisions USING btree (impact)
  ```

- **ix_decisions_proposed_by**
  ```sql
  CREATE INDEX ix_decisions_proposed_by ON public.decisions USING btree (proposed_by)
  ```

- **ix_decisions_wave_id**
  ```sql
  CREATE INDEX ix_decisions_wave_id ON public.decisions USING btree (wave_id)
  ```

- **ix_decisions_assigned_to**
  ```sql
  CREATE INDEX ix_decisions_assigned_to ON public.decisions USING btree (assigned_to)
  ```

- **idx_decision_type_impact**
  ```sql
  CREATE INDEX idx_decision_type_impact ON public.decisions USING btree (decision_type, impact)
  ```

- **ix_decisions_decision_type**
  ```sql
  CREATE INDEX ix_decisions_decision_type ON public.decisions USING btree (decision_type)
  ```

- **idx_decision_project_status**
  ```sql
  CREATE INDEX idx_decision_project_status ON public.decisions USING btree (project_id, status)
  ```

- **ix_decisions_status**
  ```sql
  CREATE INDEX ix_decisions_status ON public.decisions USING btree (status)
  ```

- **idx_decisions_opco**
  ```sql
  CREATE INDEX idx_decisions_opco ON public.decisions USING btree (operating_company_id)
  ```

- **idx_decisions_erp_system**
  ```sql
  CREATE INDEX idx_decisions_erp_system ON public.decisions USING btree (erp_system_id)
  ```

- **idx_decisions_entity_type**
  ```sql
  CREATE INDEX idx_decisions_entity_type ON public.decisions USING btree (entity_type_id)
  ```

---

## deployment_environments

**Columns:** 16  
**Indexes:** 4  
**Foreign Keys:** 1  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `project_id` | uuid | - | - | - | NO | - |
| `environment_code` | character varying | 50 | - | - | NO | - |
| `environment_name` | character varying | 200 | - | - | NO | - |
| `environment_type` | character varying | 50 | - | - | NO | - |
| `description` | text | - | - | - | YES | - |
| `oracle_pod_url` | character varying | 500 | - | - | YES | - |
| `oracle_instance_name` | character varying | 200 | - | - | YES | - |
| `connection_config` | jsonb | - | - | - | YES | - |
| `sequence_order` | integer | - | 32 | - | NO | 0 |
| `is_production` | boolean | - | - | - | NO | false |
| `requires_approval` | boolean | - | - | - | NO | true |
| `is_active` | boolean | - | - | - | NO | true |
| `created_by` | character varying | 100 | - | - | YES | - |
| `created_at` | timestamp without time zone | - | - | - | NO | now() |
| `updated_at` | timestamp without time zone | - | - | - | NO | now() |

### Foreign Keys

| Column | References |
|--------|------------|
| `project_id` | `projects.id` |

### Indexes

- **deployment_environments_pkey**
  ```sql
  CREATE UNIQUE INDEX deployment_environments_pkey ON public.deployment_environments USING btree (id)
  ```

- **uq_deployment_env_project_code**
  ```sql
  CREATE UNIQUE INDEX uq_deployment_env_project_code ON public.deployment_environments USING btree (project_id, environment_code)
  ```

- **ix_deployment_env_project**
  ```sql
  CREATE INDEX ix_deployment_env_project ON public.deployment_environments USING btree (project_id)
  ```

- **ix_deployment_env_type**
  ```sql
  CREATE INDEX ix_deployment_env_type ON public.deployment_environments USING btree (environment_type)
  ```

---

## discovery_run_results

**Columns:** 29  
**Indexes:** 5  
**Foreign Keys:** 3  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `discovery_run_id` | uuid | - | - | - | NO | - |
| `resource_name` | character varying | 500 | - | - | NO | - |
| `resource_url` | character varying | 1000 | - | - | YES | - |
| `protocol` | character varying | 10 | - | - | NO | 'REST'::character varying |
| `suggested_entity_code` | character varying | 100 | - | - | YES | - |
| `suggested_entity_name` | character varying | 255 | - | - | YES | - |
| `suggested_module_code` | character varying | 50 | - | - | YES | - |
| `suggested_domain` | character varying | 100 | - | - | YES | - |
| `classification_confidence` | numeric | - | 5 | 2 | YES | - |
| `action` | USER-DEFINED | - | - | - | NO | 'new'::resultaction |
| `diff_summary` | text | - | - | - | YES | - |
| `diff_details` | jsonb | - | - | - | YES | - |
| `is_breaking_change` | boolean | - | - | - | NO | false |
| `discovered_schema` | jsonb | - | - | - | YES | - |
| `discovered_fields` | jsonb | - | - | - | YES | - |
| `discovered_child_resources` | jsonb | - | - | - | YES | - |
| `matched_endpoint_id` | uuid | - | - | - | YES | - |
| `matched_entity_type_id` | uuid | - | - | - | YES | - |
| `review_status` | USER-DEFINED | - | - | - | NO | 'pending'::reviewstatus |
| `reviewed_by` | character varying | 100 | - | - | YES | - |
| `reviewed_at` | timestamp without time zone | - | - | - | YES | - |
| `review_notes` | text | - | - | - | YES | - |
| `committed` | boolean | - | - | - | NO | false |
| `committed_at` | timestamp without time zone | - | - | - | YES | - |
| `committed_endpoint_id` | uuid | - | - | - | YES | - |
| `committed_entity_type_id` | uuid | - | - | - | YES | - |
| `created_at` | timestamp without time zone | - | - | - | NO | now() |
| `updated_at` | timestamp without time zone | - | - | - | NO | now() |

### Foreign Keys

| Column | References |
|--------|------------|
| `discovery_run_id` | `discovery_runs.id` |
| `matched_endpoint_id` | `oracle_fusion_endpoints.id` |
| `matched_entity_type_id` | `entity_types.id` |

### Indexes

- **discovery_run_results_pkey**
  ```sql
  CREATE UNIQUE INDEX discovery_run_results_pkey ON public.discovery_run_results USING btree (id)
  ```

- **ix_discovery_run_results_discovery_run_id**
  ```sql
  CREATE INDEX ix_discovery_run_results_discovery_run_id ON public.discovery_run_results USING btree (discovery_run_id)
  ```

- **idx_drr_run_action**
  ```sql
  CREATE INDEX idx_drr_run_action ON public.discovery_run_results USING btree (discovery_run_id, action)
  ```

- **idx_drr_review_status**
  ```sql
  CREATE INDEX idx_drr_review_status ON public.discovery_run_results USING btree (review_status)
  ```

- **idx_drr_resource_name**
  ```sql
  CREATE INDEX idx_drr_resource_name ON public.discovery_run_results USING btree (resource_name)
  ```

---

## discovery_runs

**Columns:** 29  
**Indexes:** 5  
**Foreign Keys:** 3  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `project_id` | uuid | - | - | - | NO | - |
| `oracle_config_id` | uuid | - | - | - | YES | - |
| `erp_system_id` | uuid | - | - | - | YES | - |
| `discovery_type` | USER-DEFINED | - | - | - | NO | 'rest'::discoverytype |
| `pod_base_url` | character varying | 500 | - | - | NO | - |
| `rest_version` | character varying | 50 | - | - | YES | - |
| `auth_type` | character varying | 50 | - | - | NO | 'BASIC'::character varying |
| `auth_credentials_encrypted` | text | - | - | - | YES | - |
| `max_requests_per_second` | integer | - | 32 | - | NO | 5 |
| `max_concurrent_requests` | integer | - | 32 | - | NO | 3 |
| `timeout_seconds` | integer | - | 32 | - | NO | 120 |
| `status` | USER-DEFINED | - | - | - | NO | 'pending'::discoverystatus |
| `status_message` | text | - | - | - | YES | - |
| `progress_pct` | integer | - | 32 | - | NO | 0 |
| `total_resources_found` | integer | - | 32 | - | NO | 0 |
| `new_resources` | integer | - | 32 | - | NO | 0 |
| `updated_resources` | integer | - | 32 | - | NO | 0 |
| `unchanged_resources` | integer | - | 32 | - | NO | 0 |
| `deprecated_resources` | integer | - | 32 | - | NO | 0 |
| `errors_count` | integer | - | 32 | - | NO | 0 |
| `started_at` | timestamp without time zone | - | - | - | YES | - |
| `completed_at` | timestamp without time zone | - | - | - | YES | - |
| `duration_seconds` | integer | - | 32 | - | YES | - |
| `celery_task_id` | character varying | 255 | - | - | YES | - |
| `initiated_by` | character varying | 100 | - | - | NO | 'system'::character varying |
| `created_at` | timestamp without time zone | - | - | - | NO | now() |
| `updated_at` | timestamp without time zone | - | - | - | NO | now() |
| `metadata_` | jsonb | - | - | - | YES | - |

### Foreign Keys

| Column | References |
|--------|------------|
| `project_id` | `projects.id` |
| `oracle_config_id` | `oracle_api_configs.id` |
| `erp_system_id` | `erp_systems.id` |

### Indexes

- **discovery_runs_pkey**
  ```sql
  CREATE UNIQUE INDEX discovery_runs_pkey ON public.discovery_runs USING btree (id)
  ```

- **ix_discovery_runs_project_id**
  ```sql
  CREATE INDEX ix_discovery_runs_project_id ON public.discovery_runs USING btree (project_id)
  ```

- **ix_discovery_runs_oracle_config_id**
  ```sql
  CREATE INDEX ix_discovery_runs_oracle_config_id ON public.discovery_runs USING btree (oracle_config_id)
  ```

- **idx_discovery_runs_status**
  ```sql
  CREATE INDEX idx_discovery_runs_status ON public.discovery_runs USING btree (status)
  ```

- **idx_discovery_runs_project_status**
  ```sql
  CREATE INDEX idx_discovery_runs_project_status ON public.discovery_runs USING btree (project_id, status)
  ```

---

## distributed_locks

**Columns:** 4  
**Indexes:** 2  
**Foreign Keys:** 0  
**Row Count:** 0

**Primary Key:** `lock_key`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `lock_key` | character varying | 255 | - | - | NO | - |
| `holder_id` | character varying | 255 | - | - | NO | - |
| `expires_at` | timestamp without time zone | - | - | - | NO | - |
| `created_at` | timestamp without time zone | - | - | - | YES | CURRENT_TIMESTAMP |

### Indexes

- **distributed_locks_pkey**
  ```sql
  CREATE UNIQUE INDEX distributed_locks_pkey ON public.distributed_locks USING btree (lock_key)
  ```

- **idx_distributed_locks_expires_at**
  ```sql
  CREATE INDEX idx_distributed_locks_expires_at ON public.distributed_locks USING btree (expires_at)
  ```

---

## entity_relationships

**Columns:** 13  
**Indexes:** 8  
**Foreign Keys:** 2  
**Row Count:** 6

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `parent_entity_type_id` | uuid | - | - | - | NO | - |
| `child_entity_type_id` | uuid | - | - | - | NO | - |
| `relationship_type` | character varying | 50 | - | - | NO | - |
| `cardinality` | character varying | 20 | - | - | YES | - |
| `is_mandatory` | boolean | - | - | - | NO | - |
| `load_order_priority` | integer | - | 32 | - | NO | - |
| `parent_key_column` | character varying | 100 | - | - | YES | - |
| `child_foreign_key_column` | character varying | 100 | - | - | YES | - |
| `description` | text | - | - | - | YES | - |
| `metadata` | json | - | - | - | YES | - |
| `id` | uuid | - | - | - | NO | - |
| `created_at` | timestamp with time zone | - | - | - | NO | now() |
| `updated_at` | timestamp with time zone | - | - | - | NO | now() |

### Foreign Keys

| Column | References |
|--------|------------|
| `parent_entity_type_id` | `entity_types.id` |
| `child_entity_type_id` | `entity_types.id` |

### Indexes

- **entity_relationships_pkey**
  ```sql
  CREATE UNIQUE INDEX entity_relationships_pkey ON public.entity_relationships USING btree (id)
  ```

- **uq_entity_relationship**
  ```sql
  CREATE UNIQUE INDEX uq_entity_relationship ON public.entity_relationships USING btree (parent_entity_type_id, child_entity_type_id)
  ```

- **idx_entity_relationships_type**
  ```sql
  CREATE INDEX idx_entity_relationships_type ON public.entity_relationships USING btree (relationship_type)
  ```

- **ix_entity_relationships_child_entity_type_id**
  ```sql
  CREATE INDEX ix_entity_relationships_child_entity_type_id ON public.entity_relationships USING btree (child_entity_type_id)
  ```

- **ix_entity_relationships_created_at**
  ```sql
  CREATE INDEX ix_entity_relationships_created_at ON public.entity_relationships USING btree (created_at)
  ```

- **idx_entity_relationships_load_order**
  ```sql
  CREATE INDEX idx_entity_relationships_load_order ON public.entity_relationships USING btree (load_order_priority)
  ```

- **ix_entity_relationships_parent_entity_type_id**
  ```sql
  CREATE INDEX ix_entity_relationships_parent_entity_type_id ON public.entity_relationships USING btree (parent_entity_type_id)
  ```

- **ix_entity_relationships_updated_at**
  ```sql
  CREATE INDEX ix_entity_relationships_updated_at ON public.entity_relationships USING btree (updated_at)
  ```

---

## entity_types

**Columns:** 29  
**Indexes:** 12  
**Foreign Keys:** 3  
**Row Count:** 11

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `erp_module_id` | uuid | - | - | - | YES | - |
| `parent_entity_type_id` | uuid | - | - | - | YES | - |
| `entity_code` | character varying | 100 | - | - | NO | - |
| `entity_name` | character varying | 255 | - | - | NO | - |
| `category` | character varying | 100 | - | - | YES | - |
| `domain` | character varying | 100 | - | - | YES | - |
| `level` | integer | - | 32 | - | NO | - |
| `is_standalone` | boolean | - | - | - | NO | - |
| `description` | text | - | - | - | YES | - |
| `erp_object_name` | character varying | 255 | - | - | YES | - |
| `fbdi_template_name` | character varying | 255 | - | - | YES | - |
| `api_endpoint` | character varying | 500 | - | - | YES | - |
| `expected_row_count_range` | character varying | 50 | - | - | YES | - |
| `typical_columns` | json | - | - | - | YES | - |
| `required_columns` | json | - | - | - | YES | - |
| `is_active` | boolean | - | - | - | NO | - |
| `is_system_defined` | boolean | - | - | - | NO | - |
| `metadata` | json | - | - | - | YES | - |
| `id` | uuid | - | - | - | NO | - |
| `created_at` | timestamp with time zone | - | - | - | NO | now() |
| `updated_at` | timestamp with time zone | - | - | - | NO | now() |
| `created_by` | uuid | - | - | - | YES | - |
| `updated_by` | uuid | - | - | - | YES | - |
| `default_load_method` | character varying | 50 | - | - | YES | - |
| `supported_load_methods` | json | - | - | - | YES | - |
| `load_method_configs` | json | - | - | - | YES | - |
| `discovery_run_id` | uuid | - | - | - | YES | - |
| `is_discovered` | boolean | - | - | - | NO | false |
| `oracle_resource_name` | character varying | 500 | - | - | YES | - |

### Foreign Keys

| Column | References |
|--------|------------|
| `erp_module_id` | `erp_modules.id` |
| `parent_entity_type_id` | `entity_types.id` |
| `discovery_run_id` | `discovery_runs.id` |

### Indexes

- **entity_types_pkey**
  ```sql
  CREATE UNIQUE INDEX entity_types_pkey ON public.entity_types USING btree (id)
  ```

- **idx_entity_types_system_defined**
  ```sql
  CREATE INDEX idx_entity_types_system_defined ON public.entity_types USING btree (is_system_defined)
  ```

- **idx_entity_types_level**
  ```sql
  CREATE INDEX idx_entity_types_level ON public.entity_types USING btree (level)
  ```

- **ix_entity_types_parent_entity_type_id**
  ```sql
  CREATE INDEX ix_entity_types_parent_entity_type_id ON public.entity_types USING btree (parent_entity_type_id)
  ```

- **ix_entity_types_created_at**
  ```sql
  CREATE INDEX ix_entity_types_created_at ON public.entity_types USING btree (created_at)
  ```

- **idx_entity_types_category**
  ```sql
  CREATE INDEX idx_entity_types_category ON public.entity_types USING btree (category)
  ```

- **ix_entity_types_erp_module_id**
  ```sql
  CREATE INDEX ix_entity_types_erp_module_id ON public.entity_types USING btree (erp_module_id)
  ```

- **ix_entity_types_entity_code**
  ```sql
  CREATE UNIQUE INDEX ix_entity_types_entity_code ON public.entity_types USING btree (entity_code)
  ```

- **ix_entity_types_updated_by**
  ```sql
  CREATE INDEX ix_entity_types_updated_by ON public.entity_types USING btree (updated_by)
  ```

- **idx_entity_types_domain**
  ```sql
  CREATE INDEX idx_entity_types_domain ON public.entity_types USING btree (domain)
  ```

- **ix_entity_types_created_by**
  ```sql
  CREATE INDEX ix_entity_types_created_by ON public.entity_types USING btree (created_by)
  ```

- **ix_entity_types_updated_at**
  ```sql
  CREATE INDEX ix_entity_types_updated_at ON public.entity_types USING btree (updated_at)
  ```

---

## erp_modules

**Columns:** 13  
**Indexes:** 7  
**Foreign Keys:** 2  
**Row Count:** 21

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `erp_system_id` | uuid | - | - | - | NO | - |
| `parent_module_id` | uuid | - | - | - | YES | - |
| `module_code` | character varying | 50 | - | - | NO | - |
| `module_name` | character varying | 255 | - | - | NO | - |
| `functional_area` | character varying | 100 | - | - | YES | - |
| `sub_area` | character varying | 100 | - | - | YES | - |
| `level` | integer | - | 32 | - | NO | - |
| `description` | text | - | - | - | YES | - |
| `is_active` | boolean | - | - | - | NO | - |
| `metadata` | json | - | - | - | YES | - |
| `id` | uuid | - | - | - | NO | - |
| `created_at` | timestamp with time zone | - | - | - | NO | now() |
| `updated_at` | timestamp with time zone | - | - | - | NO | now() |

### Foreign Keys

| Column | References |
|--------|------------|
| `erp_system_id` | `erp_systems.id` |
| `parent_module_id` | `erp_modules.id` |

### Indexes

- **erp_modules_pkey**
  ```sql
  CREATE UNIQUE INDEX erp_modules_pkey ON public.erp_modules USING btree (id)
  ```

- **uq_module_code_per_system**
  ```sql
  CREATE UNIQUE INDEX uq_module_code_per_system ON public.erp_modules USING btree (erp_system_id, module_code)
  ```

- **ix_erp_modules_updated_at**
  ```sql
  CREATE INDEX ix_erp_modules_updated_at ON public.erp_modules USING btree (updated_at)
  ```

- **idx_erp_modules_functional_area**
  ```sql
  CREATE INDEX idx_erp_modules_functional_area ON public.erp_modules USING btree (functional_area)
  ```

- **ix_erp_modules_erp_system_id**
  ```sql
  CREATE INDEX ix_erp_modules_erp_system_id ON public.erp_modules USING btree (erp_system_id)
  ```

- **ix_erp_modules_parent_module_id**
  ```sql
  CREATE INDEX ix_erp_modules_parent_module_id ON public.erp_modules USING btree (parent_module_id)
  ```

- **ix_erp_modules_created_at**
  ```sql
  CREATE INDEX ix_erp_modules_created_at ON public.erp_modules USING btree (created_at)
  ```

---

## erp_systems

**Columns:** 15  
**Indexes:** 6  
**Foreign Keys:** 0  
**Row Count:** 4

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `system_code` | character varying | 50 | - | - | NO | - |
| `system_name` | character varying | 255 | - | - | NO | - |
| `vendor` | character varying | 100 | - | - | NO | - |
| `version` | character varying | 50 | - | - | YES | - |
| `description` | text | - | - | - | YES | - |
| `supports_fbdi` | boolean | - | - | - | NO | - |
| `supports_rest_api` | boolean | - | - | - | NO | - |
| `supports_soap_api` | boolean | - | - | - | NO | - |
| `is_active` | boolean | - | - | - | NO | - |
| `is_supported` | boolean | - | - | - | NO | - |
| `documentation_url` | character varying | 500 | - | - | YES | - |
| `metadata` | json | - | - | - | YES | - |
| `id` | uuid | - | - | - | NO | - |
| `created_at` | timestamp with time zone | - | - | - | NO | now() |
| `updated_at` | timestamp with time zone | - | - | - | NO | now() |

### Indexes

- **erp_systems_pkey**
  ```sql
  CREATE UNIQUE INDEX erp_systems_pkey ON public.erp_systems USING btree (id)
  ```

- **idx_erp_systems_active**
  ```sql
  CREATE INDEX idx_erp_systems_active ON public.erp_systems USING btree (is_active)
  ```

- **ix_erp_systems_created_at**
  ```sql
  CREATE INDEX ix_erp_systems_created_at ON public.erp_systems USING btree (created_at)
  ```

- **ix_erp_systems_updated_at**
  ```sql
  CREATE INDEX ix_erp_systems_updated_at ON public.erp_systems USING btree (updated_at)
  ```

- **ix_erp_systems_system_code**
  ```sql
  CREATE UNIQUE INDEX ix_erp_systems_system_code ON public.erp_systems USING btree (system_code)
  ```

- **idx_erp_systems_supported**
  ```sql
  CREATE INDEX idx_erp_systems_supported ON public.erp_systems USING btree (is_supported)
  ```

---

## field_mapping_details

**Columns:** 26  
**Indexes:** 4  
**Foreign Keys:** 1  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `mapping_config_id` | uuid | - | - | - | NO | - |
| `source_field_name` | character varying | 200 | - | - | YES | - |
| `source_field_type` | character varying | 50 | - | - | YES | - |
| `source_field_position` | integer | - | 32 | - | YES | - |
| `target_field_name` | character varying | 200 | - | - | NO | - |
| `target_field_type` | character varying | 50 | - | - | YES | - |
| `target_api_path` | character varying | 500 | - | - | YES | - |
| `is_required` | boolean | - | - | - | NO | false |
| `max_length` | integer | - | 32 | - | YES | - |
| `mapping_type` | character varying | 50 | - | - | NO | 'direct'::character varying |
| `transform_rule` | jsonb | - | - | - | YES | - |
| `default_value` | text | - | - | - | YES | - |
| `lookup_config` | jsonb | - | - | - | YES | - |
| `conditional_logic` | jsonb | - | - | - | YES | - |
| `ai_confidence` | numeric | - | 5 | 2 | YES | - |
| `ai_reasoning` | text | - | - | - | YES | - |
| `ai_alternatives` | jsonb | - | - | - | YES | - |
| `user_modified` | boolean | - | - | - | NO | false |
| `modified_by` | character varying | 100 | - | - | YES | - |
| `modified_at` | timestamp without time zone | - | - | - | YES | - |
| `modification_reason` | text | - | - | - | YES | - |
| `validation_status` | character varying | 50 | - | - | YES | - |
| `validation_message` | text | - | - | - | YES | - |
| `created_at` | timestamp without time zone | - | - | - | NO | CURRENT_TIMESTAMP |
| `updated_at` | timestamp without time zone | - | - | - | NO | CURRENT_TIMESTAMP |

### Foreign Keys

| Column | References |
|--------|------------|
| `mapping_config_id` | `source_to_load_mappings.id` |

### Indexes

- **field_mapping_details_pkey**
  ```sql
  CREATE UNIQUE INDEX field_mapping_details_pkey ON public.field_mapping_details USING btree (id)
  ```

- **idx_field_mapping_config**
  ```sql
  CREATE INDEX idx_field_mapping_config ON public.field_mapping_details USING btree (mapping_config_id)
  ```

- **idx_field_mapping_target**
  ```sql
  CREATE INDEX idx_field_mapping_target ON public.field_mapping_details USING btree (target_field_name)
  ```

- **idx_field_mapping_type**
  ```sql
  CREATE INDEX idx_field_mapping_type ON public.field_mapping_details USING btree (mapping_type)
  ```

---

## file_catalog

**Columns:** 142  
**Indexes:** 35  
**Foreign Keys:** 19  
**Row Count:** 0

**Primary Key:** `file_id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `file_id` | uuid | - | - | - | NO | gen_random_uuid() |
| `project_id` | uuid | - | - | - | NO | - |
| `project_code` | character varying | 50 | - | - | NO | - |
| `project_name` | character varying | 200 | - | - | YES | - |
| `wave_id` | uuid | - | - | - | YES | - |
| `wave_name` | character varying | 100 | - | - | YES | - |
| `wave_sequence` | integer | - | 32 | - | YES | - |
| `operating_company_id` | uuid | - | - | - | YES | - |
| `operating_company_code` | character varying | 50 | - | - | YES | - |
| `operating_company_name` | character varying | 200 | - | - | YES | - |
| `batch_id` | uuid | - | - | - | YES | - |
| `batch_name` | character varying | 100 | - | - | YES | - |
| `dataset_id` | uuid | - | - | - | YES | - |
| `dataset_name` | character varying | 200 | - | - | YES | - |
| `entity_type_id` | uuid | - | - | - | YES | - |
| `entity_type_name` | character varying | 100 | - | - | YES | - |
| `original_filename` | character varying | 255 | - | - | NO | - |
| `stored_filename` | character varying | 500 | - | - | NO | - |
| `file_path` | text | - | - | - | NO | - |
| `minio_bucket` | character varying | 100 | - | - | NO | - |
| `minio_object_key` | text | - | - | - | NO | - |
| `minio_object_url` | text | - | - | - | YES | - |
| `file_size_bytes` | bigint | - | 64 | - | NO | - |
| `file_size_mb` | numeric | - | 10 | 2 | YES | - |
| `mime_type` | character varying | 100 | - | - | YES | - |
| `file_extension` | character varying | 10 | - | - | YES | - |
| `file_encoding` | character varying | 50 | - | - | YES | - |
| `sha256_hash` | character varying | 64 | - | - | NO | - |
| `md5_hash` | character varying | 32 | - | - | YES | - |
| `file_purpose` | character varying | 100 | - | - | YES | - |
| `file_category` | character varying | 50 | - | - | YES | - |
| `file_type` | character varying | 50 | - | - | YES | - |
| `file_source` | character varying | 100 | - | - | YES | - |
| `file_description` | text | - | - | - | YES | - |
| `file_tags` | jsonb | - | - | - | YES | - |
| `record_count` | integer | - | 32 | - | YES | - |
| `column_count` | integer | - | 32 | - | YES | - |
| `has_header` | boolean | - | - | - | YES | - |
| `delimiter` | character varying | 5 | - | - | YES | - |
| `sheet_name` | character varying | 100 | - | - | YES | - |
| `data_profile` | jsonb | - | - | - | YES | - |
| `processing_status` | character varying | 50 | - | - | NO | - |
| `processing_stage` | character varying | 50 | - | - | YES | - |
| `processing_started_at` | timestamp with time zone | - | - | - | YES | - |
| `processing_completed_at` | timestamp with time zone | - | - | - | YES | - |
| `processing_duration_seconds` | integer | - | 32 | - | YES | - |
| `processing_error` | text | - | - | - | YES | - |
| `processing_logs` | jsonb | - | - | - | YES | - |
| `is_validated` | boolean | - | - | - | NO | - |
| `validation_status` | character varying | 50 | - | - | YES | - |
| `validation_score` | numeric | - | 5 | 2 | YES | - |
| `validation_timestamp` | timestamp with time zone | - | - | - | YES | - |
| `validated_by` | uuid | - | - | - | YES | - |
| `validation_rules_applied` | jsonb | - | - | - | YES | - |
| `validation_results` | jsonb | - | - | - | YES | - |
| `validation_errors` | jsonb | - | - | - | YES | - |
| `validation_warnings` | jsonb | - | - | - | YES | - |
| `completeness_score` | numeric | - | 5 | 2 | YES | - |
| `accuracy_score` | numeric | - | 5 | 2 | YES | - |
| `consistency_score` | numeric | - | 5 | 2 | YES | - |
| `duplicate_count` | integer | - | 32 | - | YES | - |
| `null_count` | integer | - | 32 | - | YES | - |
| `error_record_count` | integer | - | 32 | - | YES | - |
| `uploaded_by` | uuid | - | - | - | NO | - |
| `uploaded_by_username` | character varying | 100 | - | - | YES | - |
| `uploaded_by_email` | character varying | 255 | - | - | YES | - |
| `upload_timestamp` | timestamp with time zone | - | - | - | NO | now() |
| `upload_ip_address` | character varying | 45 | - | - | YES | - |
| `upload_user_agent` | text | - | - | - | YES | - |
| `upload_session_id` | character varying | 100 | - | - | YES | - |
| `is_confidential` | boolean | - | - | - | YES | - |
| `is_pii` | boolean | - | - | - | YES | - |
| `is_encrypted` | boolean | - | - | - | YES | - |
| `encryption_algorithm` | character varying | 50 | - | - | YES | - |
| `access_level` | character varying | 50 | - | - | YES | - |
| `retention_days` | integer | - | 32 | - | YES | - |
| `expiry_date` | timestamp with time zone | - | - | - | YES | - |
| `parent_file_id` | uuid | - | - | - | YES | - |
| `version_number` | integer | - | 32 | - | YES | - |
| `is_latest_version` | boolean | - | - | - | YES | - |
| `replaced_by_file_id` | uuid | - | - | - | YES | - |
| `source_file_ids` | ARRAY | - | - | - | YES | - |
| `lineage_path` | text | - | - | - | YES | - |
| `business_owner` | uuid | - | - | - | YES | - |
| `business_owner_name` | character varying | 200 | - | - | YES | - |
| `technical_owner` | uuid | - | - | - | YES | - |
| `technical_owner_name` | character varying | 200 | - | - | YES | - |
| `data_steward` | uuid | - | - | - | YES | - |
| `data_steward_name` | character varying | 200 | - | - | YES | - |
| `target_erp_system_id` | uuid | - | - | - | YES | - |
| `target_erp_name` | character varying | 100 | - | - | YES | - |
| `target_module` | character varying | 100 | - | - | YES | - |
| `target_object` | character varying | 100 | - | - | YES | - |
| `load_method` | character varying | 50 | - | - | YES | - |
| `load_template` | character varying | 200 | - | - | YES | - |
| `download_count` | integer | - | 32 | - | YES | - |
| `last_downloaded_at` | timestamp with time zone | - | - | - | YES | - |
| `last_downloaded_by` | uuid | - | - | - | YES | - |
| `view_count` | integer | - | 32 | - | YES | - |
| `last_viewed_at` | timestamp with time zone | - | - | - | YES | - |
| `custom_attributes` | jsonb | - | - | - | YES | - |
| `metadata` | jsonb | - | - | - | YES | - |
| `created_at` | timestamp with time zone | - | - | - | NO | now() |
| `created_by` | uuid | - | - | - | NO | - |
| `updated_at` | timestamp with time zone | - | - | - | YES | - |
| `updated_by` | uuid | - | - | - | YES | - |
| `is_deleted` | boolean | - | - | - | NO | - |
| `deleted_at` | timestamp with time zone | - | - | - | YES | - |
| `deleted_by` | uuid | - | - | - | YES | - |
| `deletion_reason` | text | - | - | - | YES | - |
| `cleaning_execution_id` | uuid | - | - | - | YES | - |
| `quality_score` | numeric | - | 5 | 2 | YES | - |
| `cleaning_status` | character varying | 50 | - | - | YES | - |
| `cleaning_started_at` | timestamp with time zone | - | - | - | YES | - |
| `cleaning_completed_at` | timestamp with time zone | - | - | - | YES | - |
| `cleaning_duration_seconds` | numeric | - | 10 | 2 | YES | - |
| `cleaning_records_processed` | integer | - | 32 | - | YES | - |
| `cleaning_records_modified` | integer | - | 32 | - | YES | - |
| `cleaning_error_message` | text | - | - | - | YES | - |
| `transformed_at` | timestamp with time zone | - | - | - | YES | - |
| `transformed_file_path` | text | - | - | - | YES | - |
| `transformation_status` | character varying | 50 | - | - | YES | - |
| `transformation_execution_id` | uuid | - | - | - | YES | - |
| `transformation_started_at` | timestamp with time zone | - | - | - | YES | - |
| `transformation_completed_at` | timestamp with time zone | - | - | - | YES | - |
| `transformation_duration_seconds` | numeric | - | - | - | YES | - |
| `transformation_records_processed` | integer | - | 32 | - | YES | - |
| `transformation_rules_applied` | integer | - | 32 | - | YES | - |
| `transformation_error_message` | text | - | - | - | YES | - |
| `osm_validated_at` | timestamp with time zone | - | - | - | YES | - |
| `osm_enriched_file_path` | text | - | - | - | YES | - |
| `osm_validation_status` | character varying | 50 | - | - | YES | - |
| `osm_validation_execution_id` | uuid | - | - | - | YES | - |
| `osm_validation_started_at` | timestamp with time zone | - | - | - | YES | - |
| `osm_validation_completed_at` | timestamp with time zone | - | - | - | YES | - |
| `osm_validation_duration_seconds` | numeric | - | - | - | YES | - |
| `osm_addresses_validated` | integer | - | 32 | - | YES | - |
| `osm_addresses_enriched` | integer | - | 32 | - | YES | - |
| `osm_enrichment_summary` | jsonb | - | - | - | YES | - |
| `osm_validation_error_message` | text | - | - | - | YES | - |
| `erp_module_id` | uuid | - | - | - | YES | - |
| `erp_module_name` | character varying | 255 | - | - | YES | - |

### Foreign Keys

| Column | References |
|--------|------------|
| `project_id` | `projects.id` |
| `wave_id` | `waves.id` |
| `operating_company_id` | `operating_companies.id` |
| `batch_id` | `batches.id` |
| `dataset_id` | `datasets.id` |
| `entity_type_id` | `entity_types.id` |
| `uploaded_by` | `users.id` |
| `validated_by` | `users.id` |
| `created_by` | `users.id` |
| `updated_by` | `users.id` |
| `deleted_by` | `users.id` |
| `parent_file_id` | `file_catalog.file_id` |
| `replaced_by_file_id` | `file_catalog.file_id` |
| `target_erp_system_id` | `erp_systems.id` |
| `business_owner` | `users.id` |
| `technical_owner` | `users.id` |
| `data_steward` | `users.id` |
| `cleaning_execution_id` | `rule_executions.id` |
| `erp_module_id` | `erp_modules.id` |

### Indexes

- **file_catalog_pkey**
  ```sql
  CREATE UNIQUE INDEX file_catalog_pkey ON public.file_catalog USING btree (file_id)
  ```

- **file_catalog_minio_object_key_key**
  ```sql
  CREATE UNIQUE INDEX file_catalog_minio_object_key_key ON public.file_catalog USING btree (minio_object_key)
  ```

- **file_catalog_sha256_hash_key**
  ```sql
  CREATE UNIQUE INDEX file_catalog_sha256_hash_key ON public.file_catalog USING btree (sha256_hash)
  ```

- **idx_file_catalog_project_id**
  ```sql
  CREATE INDEX idx_file_catalog_project_id ON public.file_catalog USING btree (project_id)
  ```

- **idx_file_catalog_wave_id**
  ```sql
  CREATE INDEX idx_file_catalog_wave_id ON public.file_catalog USING btree (wave_id)
  ```

- **idx_file_catalog_batch_id**
  ```sql
  CREATE INDEX idx_file_catalog_batch_id ON public.file_catalog USING btree (batch_id)
  ```

- **idx_file_catalog_dataset_id**
  ```sql
  CREATE INDEX idx_file_catalog_dataset_id ON public.file_catalog USING btree (dataset_id)
  ```

- **idx_file_catalog_entity_type_id**
  ```sql
  CREATE INDEX idx_file_catalog_entity_type_id ON public.file_catalog USING btree (entity_type_id)
  ```

- **idx_file_catalog_processing_status**
  ```sql
  CREATE INDEX idx_file_catalog_processing_status ON public.file_catalog USING btree (processing_status)
  ```

- **idx_file_catalog_validation_status**
  ```sql
  CREATE INDEX idx_file_catalog_validation_status ON public.file_catalog USING btree (validation_status)
  ```

- **idx_file_catalog_is_validated**
  ```sql
  CREATE INDEX idx_file_catalog_is_validated ON public.file_catalog USING btree (is_validated)
  ```

- **idx_file_catalog_uploaded_by**
  ```sql
  CREATE INDEX idx_file_catalog_uploaded_by ON public.file_catalog USING btree (uploaded_by)
  ```

- **idx_file_catalog_upload_timestamp**
  ```sql
  CREATE INDEX idx_file_catalog_upload_timestamp ON public.file_catalog USING btree (upload_timestamp)
  ```

- **idx_file_catalog_created_at**
  ```sql
  CREATE INDEX idx_file_catalog_created_at ON public.file_catalog USING btree (created_at)
  ```

- **idx_file_catalog_original_filename**
  ```sql
  CREATE INDEX idx_file_catalog_original_filename ON public.file_catalog USING btree (original_filename)
  ```

- **idx_file_catalog_mime_type**
  ```sql
  CREATE INDEX idx_file_catalog_mime_type ON public.file_catalog USING btree (mime_type)
  ```

- **idx_file_catalog_file_type**
  ```sql
  CREATE INDEX idx_file_catalog_file_type ON public.file_catalog USING btree (file_type)
  ```

- **idx_file_catalog_is_deleted**
  ```sql
  CREATE INDEX idx_file_catalog_is_deleted ON public.file_catalog USING btree (is_deleted)
  ```

- **idx_file_catalog_is_latest_version**
  ```sql
  CREATE INDEX idx_file_catalog_is_latest_version ON public.file_catalog USING btree (is_latest_version)
  ```

- **idx_file_catalog_version_number**
  ```sql
  CREATE INDEX idx_file_catalog_version_number ON public.file_catalog USING btree (version_number)
  ```

- **idx_file_catalog_project_status**
  ```sql
  CREATE INDEX idx_file_catalog_project_status ON public.file_catalog USING btree (project_id, processing_status)
  ```

- **idx_file_catalog_project_upload**
  ```sql
  CREATE INDEX idx_file_catalog_project_upload ON public.file_catalog USING btree (project_id, upload_timestamp)
  ```

- **idx_file_catalog_wave_status**
  ```sql
  CREATE INDEX idx_file_catalog_wave_status ON public.file_catalog USING btree (wave_id, processing_status)
  ```

- **idx_file_catalog_active**
  ```sql
  CREATE INDEX idx_file_catalog_active ON public.file_catalog USING btree (is_deleted, is_latest_version)
  ```

- **idx_file_catalog_custom_attributes**
  ```sql
  CREATE INDEX idx_file_catalog_custom_attributes ON public.file_catalog USING gin (custom_attributes)
  ```

- **idx_file_catalog_metadata**
  ```sql
  CREATE INDEX idx_file_catalog_metadata ON public.file_catalog USING gin (metadata)
  ```

- **idx_file_catalog_tags**
  ```sql
  CREATE INDEX idx_file_catalog_tags ON public.file_catalog USING gin (file_tags)
  ```

- **idx_file_catalog_description_fts**
  ```sql
  CREATE INDEX idx_file_catalog_description_fts ON public.file_catalog USING gin (to_tsvector('english'::regconfig, COALESCE(file_description, ''::text)))
  ```

- **ix_file_catalog_cleaning_status**
  ```sql
  CREATE INDEX ix_file_catalog_cleaning_status ON public.file_catalog USING btree (cleaning_status)
  ```

- **ix_file_catalog_quality_score**
  ```sql
  CREATE INDEX ix_file_catalog_quality_score ON public.file_catalog USING btree (quality_score)
  ```

- **ix_file_catalog_cleaning_started_at**
  ```sql
  CREATE INDEX ix_file_catalog_cleaning_started_at ON public.file_catalog USING btree (cleaning_started_at)
  ```

- **ix_file_catalog_cleaning_completed_at**
  ```sql
  CREATE INDEX ix_file_catalog_cleaning_completed_at ON public.file_catalog USING btree (cleaning_completed_at)
  ```

- **idx_file_catalog_transformation_status**
  ```sql
  CREATE INDEX idx_file_catalog_transformation_status ON public.file_catalog USING btree (transformation_status)
  ```

- **idx_file_catalog_osm_validation_status**
  ```sql
  CREATE INDEX idx_file_catalog_osm_validation_status ON public.file_catalog USING btree (osm_validation_status)
  ```

- **ix_file_catalog_erp_module_id**
  ```sql
  CREATE INDEX ix_file_catalog_erp_module_id ON public.file_catalog USING btree (erp_module_id)
  ```

---

## files

**Columns:** 37  
**Indexes:** 16  
**Foreign Keys:** 6  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `batch_id` | uuid | - | - | - | NO | - |
| `original_filename` | character varying | 500 | - | - | NO | - |
| `file_type` | USER-DEFINED | - | - | - | NO | - |
| `mime_type` | character varying | 100 | - | - | NO | - |
| `file_size_bytes` | bigint | - | 64 | - | NO | - |
| `sha256_hash` | character varying | 64 | - | - | NO | - |
| `row_count` | bigint | - | 64 | - | NO | - |
| `sheet_name` | character varying | 255 | - | - | YES | - |
| `detected_delimiter` | character varying | 10 | - | - | YES | - |
| `encoding` | character varying | 50 | - | - | NO | - |
| `header_signature_hash` | character varying | 64 | - | - | YES | - |
| `object_store_url` | character varying | 1000 | - | - | NO | - |
| `object_store_bucket` | character varying | 255 | - | - | NO | - |
| `object_store_key` | character varying | 500 | - | - | NO | - |
| `status` | USER-DEFINED | - | - | - | NO | - |
| `processing_started_at` | timestamp with time zone | - | - | - | YES | - |
| `processing_completed_at` | timestamp with time zone | - | - | - | YES | - |
| `processing_duration_ms` | integer | - | 32 | - | YES | - |
| `processing_error` | text | - | - | - | YES | - |
| `sample_profile` | json | - | - | - | YES | - |
| `id` | uuid | - | - | - | NO | - |
| `created_at` | timestamp with time zone | - | - | - | NO | now() |
| `updated_at` | timestamp with time zone | - | - | - | NO | now() |
| `oracle_fusion_endpoint_id` | uuid | - | - | - | YES | - |
| `oracle_api_config_id` | uuid | - | - | - | YES | - |
| `dataset_id` | uuid | - | - | - | YES | - |
| `target_entity_type_id` | uuid | - | - | - | YES | - |
| `intended_load_method` | character varying | 50 | - | - | YES | - |
| `load_method_override_reason` | text | - | - | - | YES | - |
| `target_environment` | character varying | 50 | - | - | YES | - |
| `expected_record_count` | integer | - | 32 | - | YES | - |
| `data_quality_threshold` | double precision | - | 53 | - | YES | - |
| `upload_purpose` | text | - | - | - | YES | - |
| `business_priority` | character varying | 20 | - | - | YES | - |
| `required_by_date` | date | - | - | - | YES | - |
| `depends_on_file_id` | uuid | - | - | - | YES | - |
| `dependency_type` | character varying | 50 | - | - | YES | - |

### Foreign Keys

| Column | References |
|--------|------------|
| `batch_id` | `batches.id` |
| `oracle_fusion_endpoint_id` | `oracle_fusion_endpoints.id` |
| `oracle_api_config_id` | `oracle_api_configs.id` |
| `dataset_id` | `datasets.id` |
| `target_entity_type_id` | `entity_types.id` |
| `depends_on_file_id` | `files.id` |

### Indexes

- **files_pkey**
  ```sql
  CREATE UNIQUE INDEX files_pkey ON public.files USING btree (id)
  ```

- **ix_files_sha256_hash**
  ```sql
  CREATE UNIQUE INDEX ix_files_sha256_hash ON public.files USING btree (sha256_hash)
  ```

- **ix_files_created_at**
  ```sql
  CREATE INDEX ix_files_created_at ON public.files USING btree (created_at)
  ```

- **idx_files_status**
  ```sql
  CREATE INDEX idx_files_status ON public.files USING btree (status)
  ```

- **ix_files_batch_id**
  ```sql
  CREATE INDEX ix_files_batch_id ON public.files USING btree (batch_id)
  ```

- **ix_files_header_signature_hash**
  ```sql
  CREATE INDEX ix_files_header_signature_hash ON public.files USING btree (header_signature_hash)
  ```

- **idx_files_hash**
  ```sql
  CREATE INDEX idx_files_hash ON public.files USING btree (sha256_hash)
  ```

- **ix_files_updated_at**
  ```sql
  CREATE INDEX ix_files_updated_at ON public.files USING btree (updated_at)
  ```

- **idx_files_oracle_endpoint**
  ```sql
  CREATE INDEX idx_files_oracle_endpoint ON public.files USING btree (oracle_fusion_endpoint_id)
  ```

- **idx_files_oracle_config**
  ```sql
  CREATE INDEX idx_files_oracle_config ON public.files USING btree (oracle_api_config_id)
  ```

- **idx_files_dataset**
  ```sql
  CREATE INDEX idx_files_dataset ON public.files USING btree (dataset_id)
  ```

- **idx_files_target_entity**
  ```sql
  CREATE INDEX idx_files_target_entity ON public.files USING btree (target_entity_type_id)
  ```

- **idx_files_environment**
  ```sql
  CREATE INDEX idx_files_environment ON public.files USING btree (target_environment)
  ```

- **idx_files_priority**
  ```sql
  CREATE INDEX idx_files_priority ON public.files USING btree (business_priority)
  ```

- **idx_files_required_by**
  ```sql
  CREATE INDEX idx_files_required_by ON public.files USING btree (required_by_date)
  ```

- **idx_files_depends_on**
  ```sql
  CREATE INDEX idx_files_depends_on ON public.files USING btree (depends_on_file_id)
  ```

---

## framework_configs

**Columns:** 3  
**Indexes:** 1  
**Foreign Keys:** 0  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | bigint | - | 64 | - | NO | nextval('framework_configs_id_seq'::regclass) |
| `pricing_url` | text | - | - | - | YES | - |
| `pricing_sync_interval` | bigint | - | 64 | - | YES | - |

### Indexes

- **framework_configs_pkey**
  ```sql
  CREATE UNIQUE INDEX framework_configs_pkey ON public.framework_configs USING btree (id)
  ```

---

## governance_budgets

**Columns:** 8  
**Indexes:** 4  
**Foreign Keys:** 0  
**Row Count:** 3

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | character varying | 255 | - | - | NO | - |
| `max_limit` | numeric | - | - | - | NO | - |
| `reset_duration` | character varying | 50 | - | - | NO | - |
| `last_reset` | timestamp with time zone | - | - | - | YES | - |
| `current_usage` | numeric | - | - | - | YES | 0 |
| `config_hash` | character varying | 255 | - | - | YES | - |
| `created_at` | timestamp with time zone | - | - | - | NO | - |
| `updated_at` | timestamp with time zone | - | - | - | NO | - |

### Indexes

- **governance_budgets_pkey**
  ```sql
  CREATE UNIQUE INDEX governance_budgets_pkey ON public.governance_budgets USING btree (id)
  ```

- **idx_governance_budgets_updated_at**
  ```sql
  CREATE INDEX idx_governance_budgets_updated_at ON public.governance_budgets USING btree (updated_at)
  ```

- **idx_governance_budgets_created_at**
  ```sql
  CREATE INDEX idx_governance_budgets_created_at ON public.governance_budgets USING btree (created_at)
  ```

- **idx_governance_budgets_last_reset**
  ```sql
  CREATE INDEX idx_governance_budgets_last_reset ON public.governance_budgets USING btree (last_reset)
  ```

---

## governance_config

**Columns:** 2  
**Indexes:** 1  
**Foreign Keys:** 0  
**Row Count:** 2

**Primary Key:** `key`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `key` | character varying | 255 | - | - | NO | - |
| `value` | text | - | - | - | YES | - |

### Indexes

- **governance_config_pkey**
  ```sql
  CREATE UNIQUE INDEX governance_config_pkey ON public.governance_config USING btree (key)
  ```

---

## governance_customers

**Columns:** 6  
**Indexes:** 4  
**Foreign Keys:** 1  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | character varying | 255 | - | - | NO | - |
| `name` | character varying | 255 | - | - | NO | - |
| `budget_id` | character varying | 255 | - | - | YES | - |
| `config_hash` | character varying | 255 | - | - | YES | - |
| `created_at` | timestamp with time zone | - | - | - | NO | - |
| `updated_at` | timestamp with time zone | - | - | - | NO | - |

### Foreign Keys

| Column | References |
|--------|------------|
| `budget_id` | `governance_budgets.id` |

### Indexes

- **governance_customers_pkey**
  ```sql
  CREATE UNIQUE INDEX governance_customers_pkey ON public.governance_customers USING btree (id)
  ```

- **idx_governance_customers_updated_at**
  ```sql
  CREATE INDEX idx_governance_customers_updated_at ON public.governance_customers USING btree (updated_at)
  ```

- **idx_governance_customers_created_at**
  ```sql
  CREATE INDEX idx_governance_customers_created_at ON public.governance_customers USING btree (created_at)
  ```

- **idx_governance_customers_budget_id**
  ```sql
  CREATE INDEX idx_governance_customers_budget_id ON public.governance_customers USING btree (budget_id)
  ```

---

## governance_item_labels

**Columns:** 6  
**Indexes:** 4  
**Foreign Keys:** 1  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `item_type` | USER-DEFINED | - | - | - | NO | - |
| `item_id` | uuid | - | - | - | NO | - |
| `label_id` | uuid | - | - | - | NO | - |
| `assigned_by` | character varying | 100 | - | - | NO | - |
| `assigned_at` | timestamp without time zone | - | - | - | NO | now() |

### Foreign Keys

| Column | References |
|--------|------------|
| `label_id` | `governance_labels.id` |

### Indexes

- **governance_item_labels_pkey**
  ```sql
  CREATE UNIQUE INDEX governance_item_labels_pkey ON public.governance_item_labels USING btree (id)
  ```

- **uq_governance_item_label**
  ```sql
  CREATE UNIQUE INDEX uq_governance_item_label ON public.governance_item_labels USING btree (item_type, item_id, label_id)
  ```

- **idx_gov_item_label_item**
  ```sql
  CREATE INDEX idx_gov_item_label_item ON public.governance_item_labels USING btree (item_type, item_id)
  ```

- **idx_gov_item_label_label**
  ```sql
  CREATE INDEX idx_gov_item_label_label ON public.governance_item_labels USING btree (label_id)
  ```

---

## governance_item_links

**Columns:** 9  
**Indexes:** 5  
**Foreign Keys:** 0  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `source_type` | USER-DEFINED | - | - | - | NO | - |
| `source_id` | uuid | - | - | - | NO | - |
| `target_type` | USER-DEFINED | - | - | - | NO | - |
| `target_id` | uuid | - | - | - | NO | - |
| `link_type` | USER-DEFINED | - | - | - | NO | 'related'::linktype |
| `notes` | text | - | - | - | YES | - |
| `created_by` | character varying | 100 | - | - | NO | - |
| `created_at` | timestamp without time zone | - | - | - | NO | now() |

### Indexes

- **governance_item_links_pkey**
  ```sql
  CREATE UNIQUE INDEX governance_item_links_pkey ON public.governance_item_links USING btree (id)
  ```

- **uq_governance_item_link**
  ```sql
  CREATE UNIQUE INDEX uq_governance_item_link ON public.governance_item_links USING btree (source_type, source_id, target_type, target_id, link_type)
  ```

- **idx_gov_link_source**
  ```sql
  CREATE INDEX idx_gov_link_source ON public.governance_item_links USING btree (source_type, source_id)
  ```

- **idx_gov_link_target**
  ```sql
  CREATE INDEX idx_gov_link_target ON public.governance_item_links USING btree (target_type, target_id)
  ```

- **idx_gov_link_type**
  ```sql
  CREATE INDEX idx_gov_link_type ON public.governance_item_links USING btree (link_type)
  ```

---

## governance_labels

**Columns:** 12  
**Indexes:** 4  
**Foreign Keys:** 1  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `project_id` | uuid | - | - | - | NO | - |
| `name` | character varying | 100 | - | - | NO | - |
| `color_hex` | character varying | 7 | - | - | NO | '#6B7280'::character varying |
| `category` | USER-DEFINED | - | - | - | NO | 'custom'::labelcategory |
| `icon` | character varying | 50 | - | - | YES | - |
| `description` | text | - | - | - | YES | - |
| `is_active` | boolean | - | - | - | NO | true |
| `sort_order` | integer | - | 32 | - | NO | 0 |
| `created_by` | character varying | 100 | - | - | NO | - |
| `created_at` | timestamp without time zone | - | - | - | NO | now() |
| `updated_at` | timestamp without time zone | - | - | - | NO | now() |

### Foreign Keys

| Column | References |
|--------|------------|
| `project_id` | `projects.id` |

### Indexes

- **governance_labels_pkey**
  ```sql
  CREATE UNIQUE INDEX governance_labels_pkey ON public.governance_labels USING btree (id)
  ```

- **uq_governance_label_name**
  ```sql
  CREATE UNIQUE INDEX uq_governance_label_name ON public.governance_labels USING btree (project_id, name)
  ```

- **idx_gov_label_project**
  ```sql
  CREATE INDEX idx_gov_label_project ON public.governance_labels USING btree (project_id)
  ```

- **idx_gov_label_category**
  ```sql
  CREATE INDEX idx_gov_label_category ON public.governance_labels USING btree (category)
  ```

---

## governance_model_configs

**Columns:** 8  
**Indexes:** 6  
**Foreign Keys:** 2  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | character varying | 255 | - | - | NO | - |
| `model_name` | character varying | 255 | - | - | NO | - |
| `provider` | character varying | 50 | - | - | YES | - |
| `budget_id` | character varying | 255 | - | - | YES | - |
| `rate_limit_id` | character varying | 255 | - | - | YES | - |
| `config_hash` | character varying | 255 | - | - | YES | - |
| `created_at` | timestamp with time zone | - | - | - | NO | - |
| `updated_at` | timestamp with time zone | - | - | - | NO | - |

### Foreign Keys

| Column | References |
|--------|------------|
| `budget_id` | `governance_budgets.id` |
| `rate_limit_id` | `governance_rate_limits.id` |

### Indexes

- **governance_model_configs_pkey**
  ```sql
  CREATE UNIQUE INDEX governance_model_configs_pkey ON public.governance_model_configs USING btree (id)
  ```

- **idx_governance_model_configs_updated_at**
  ```sql
  CREATE INDEX idx_governance_model_configs_updated_at ON public.governance_model_configs USING btree (updated_at)
  ```

- **idx_governance_model_configs_created_at**
  ```sql
  CREATE INDEX idx_governance_model_configs_created_at ON public.governance_model_configs USING btree (created_at)
  ```

- **idx_model_config_rate_limit**
  ```sql
  CREATE INDEX idx_model_config_rate_limit ON public.governance_model_configs USING btree (rate_limit_id)
  ```

- **idx_model_config_budget**
  ```sql
  CREATE INDEX idx_model_config_budget ON public.governance_model_configs USING btree (budget_id)
  ```

- **idx_model_provider**
  ```sql
  CREATE UNIQUE INDEX idx_model_provider ON public.governance_model_configs USING btree (model_name, provider)
  ```

---

## governance_model_pricing

**Columns:** 30  
**Indexes:** 2  
**Foreign Keys:** 0  
**Row Count:** 2438

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | bigint | - | 64 | - | NO | nextval('governance_model_pricing_id_seq'::regclass) |
| `model` | character varying | 255 | - | - | NO | - |
| `provider` | character varying | 50 | - | - | NO | - |
| `input_cost_per_token` | numeric | - | - | - | NO | - |
| `output_cost_per_token` | numeric | - | - | - | NO | - |
| `mode` | character varying | 50 | - | - | NO | - |
| `input_cost_per_video_per_second` | numeric | - | - | - | YES | - |
| `input_cost_per_audio_per_second` | numeric | - | - | - | YES | - |
| `input_cost_per_character` | numeric | - | - | - | YES | - |
| `output_cost_per_character` | numeric | - | - | - | YES | - |
| `input_cost_per_token_above128k_tokens` | numeric | - | - | - | YES | - |
| `input_cost_per_character_above128k_tokens` | numeric | - | - | - | YES | - |
| `input_cost_per_image_above128k_tokens` | numeric | - | - | - | YES | - |
| `input_cost_per_video_per_second_above128k_tokens` | numeric | - | - | - | YES | - |
| `input_cost_per_audio_per_second_above128k_tokens` | numeric | - | - | - | YES | - |
| `output_cost_per_token_above128k_tokens` | numeric | - | - | - | YES | - |
| `output_cost_per_character_above128k_tokens` | numeric | - | - | - | YES | - |
| `input_cost_per_token_above_200k_tokens` | numeric | - | - | - | YES | - |
| `output_cost_per_token_above_200k_tokens` | numeric | - | - | - | YES | - |
| `cache_creation_input_token_cost_above_200k_tokens` | numeric | - | - | - | YES | - |
| `cache_read_input_token_cost_above_200k_tokens` | numeric | - | - | - | YES | - |
| `cache_read_input_token_cost` | numeric | - | - | - | YES | - |
| `cache_creation_input_token_cost` | numeric | - | - | - | YES | - |
| `input_cost_per_token_batches` | numeric | - | - | - | YES | - |
| `output_cost_per_token_batches` | numeric | - | - | - | YES | - |
| `input_cost_per_image_token` | numeric | - | - | - | YES | - |
| `output_cost_per_image_token` | numeric | - | - | - | YES | - |
| `input_cost_per_image` | numeric | - | - | - | YES | - |
| `output_cost_per_image` | numeric | - | - | - | YES | - |
| `cache_read_input_image_token_cost` | numeric | - | - | - | YES | - |

### Indexes

- **governance_model_pricing_pkey**
  ```sql
  CREATE UNIQUE INDEX governance_model_pricing_pkey ON public.governance_model_pricing USING btree (id)
  ```

- **idx_model_provider_mode**
  ```sql
  CREATE UNIQUE INDEX idx_model_provider_mode ON public.governance_model_pricing USING btree (model, provider, mode)
  ```

---

## governance_rate_limits

**Columns:** 12  
**Indexes:** 5  
**Foreign Keys:** 0  
**Row Count:** 3

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | character varying | 255 | - | - | NO | - |
| `token_max_limit` | bigint | - | 64 | - | YES | - |
| `token_reset_duration` | character varying | 50 | - | - | YES | - |
| `token_current_usage` | bigint | - | 64 | - | YES | 0 |
| `token_last_reset` | timestamp with time zone | - | - | - | YES | - |
| `request_max_limit` | bigint | - | 64 | - | YES | - |
| `request_reset_duration` | character varying | 50 | - | - | YES | - |
| `request_current_usage` | bigint | - | 64 | - | YES | 0 |
| `request_last_reset` | timestamp with time zone | - | - | - | YES | - |
| `config_hash` | character varying | 255 | - | - | YES | - |
| `created_at` | timestamp with time zone | - | - | - | NO | - |
| `updated_at` | timestamp with time zone | - | - | - | NO | - |

### Indexes

- **governance_rate_limits_pkey**
  ```sql
  CREATE UNIQUE INDEX governance_rate_limits_pkey ON public.governance_rate_limits USING btree (id)
  ```

- **idx_governance_rate_limits_updated_at**
  ```sql
  CREATE INDEX idx_governance_rate_limits_updated_at ON public.governance_rate_limits USING btree (updated_at)
  ```

- **idx_governance_rate_limits_created_at**
  ```sql
  CREATE INDEX idx_governance_rate_limits_created_at ON public.governance_rate_limits USING btree (created_at)
  ```

- **idx_governance_rate_limits_request_last_reset**
  ```sql
  CREATE INDEX idx_governance_rate_limits_request_last_reset ON public.governance_rate_limits USING btree (request_last_reset)
  ```

- **idx_governance_rate_limits_token_last_reset**
  ```sql
  CREATE INDEX idx_governance_rate_limits_token_last_reset ON public.governance_rate_limits USING btree (token_last_reset)
  ```

---

## governance_saved_filters

**Columns:** 9  
**Indexes:** 3  
**Foreign Keys:** 1  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `project_id` | uuid | - | - | - | NO | - |
| `user_id` | character varying | 100 | - | - | NO | - |
| `filter_name` | character varying | 200 | - | - | NO | - |
| `item_type` | USER-DEFINED | - | - | - | NO | - |
| `filter_config` | jsonb | - | - | - | NO | '{}'::jsonb |
| `is_default` | boolean | - | - | - | NO | false |
| `created_at` | timestamp without time zone | - | - | - | NO | now() |
| `updated_at` | timestamp without time zone | - | - | - | NO | now() |

### Foreign Keys

| Column | References |
|--------|------------|
| `project_id` | `projects.id` |

### Indexes

- **governance_saved_filters_pkey**
  ```sql
  CREATE UNIQUE INDEX governance_saved_filters_pkey ON public.governance_saved_filters USING btree (id)
  ```

- **uq_governance_saved_filter**
  ```sql
  CREATE UNIQUE INDEX uq_governance_saved_filter ON public.governance_saved_filters USING btree (project_id, user_id, filter_name, item_type)
  ```

- **idx_gov_saved_filter_user**
  ```sql
  CREATE INDEX idx_gov_saved_filter_user ON public.governance_saved_filters USING btree (project_id, user_id, item_type)
  ```

---

## governance_teams

**Columns:** 10  
**Indexes:** 5  
**Foreign Keys:** 2  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | character varying | 255 | - | - | NO | - |
| `name` | character varying | 255 | - | - | NO | - |
| `customer_id` | character varying | 255 | - | - | YES | - |
| `budget_id` | character varying | 255 | - | - | YES | - |
| `profile` | text | - | - | - | YES | - |
| `config` | text | - | - | - | YES | - |
| `claims` | text | - | - | - | YES | - |
| `config_hash` | character varying | 255 | - | - | YES | - |
| `created_at` | timestamp with time zone | - | - | - | NO | - |
| `updated_at` | timestamp with time zone | - | - | - | NO | - |

### Foreign Keys

| Column | References |
|--------|------------|
| `customer_id` | `governance_customers.id` |
| `budget_id` | `governance_budgets.id` |

### Indexes

- **governance_teams_pkey**
  ```sql
  CREATE UNIQUE INDEX governance_teams_pkey ON public.governance_teams USING btree (id)
  ```

- **idx_governance_teams_updated_at**
  ```sql
  CREATE INDEX idx_governance_teams_updated_at ON public.governance_teams USING btree (updated_at)
  ```

- **idx_governance_teams_created_at**
  ```sql
  CREATE INDEX idx_governance_teams_created_at ON public.governance_teams USING btree (created_at)
  ```

- **idx_governance_teams_budget_id**
  ```sql
  CREATE INDEX idx_governance_teams_budget_id ON public.governance_teams USING btree (budget_id)
  ```

- **idx_governance_teams_customer_id**
  ```sql
  CREATE INDEX idx_governance_teams_customer_id ON public.governance_teams USING btree (customer_id)
  ```

---

## governance_virtual_key_mcp_configs

**Columns:** 4  
**Indexes:** 2  
**Foreign Keys:** 2  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | bigint | - | 64 | - | NO | nextval('governance_virtual_key_mcp_configs_id_seq'::regclass) |
| `virtual_key_id` | character varying | 255 | - | - | NO | - |
| `mcp_client_id` | bigint | - | 64 | - | NO | - |
| `tools_to_execute` | text | - | - | - | YES | - |

### Foreign Keys

| Column | References |
|--------|------------|
| `mcp_client_id` | `config_mcp_clients.id` |
| `virtual_key_id` | `governance_virtual_keys.id` |

### Indexes

- **governance_virtual_key_mcp_configs_pkey**
  ```sql
  CREATE UNIQUE INDEX governance_virtual_key_mcp_configs_pkey ON public.governance_virtual_key_mcp_configs USING btree (id)
  ```

- **idx_vk_mcpclient**
  ```sql
  CREATE UNIQUE INDEX idx_vk_mcpclient ON public.governance_virtual_key_mcp_configs USING btree (virtual_key_id, mcp_client_id)
  ```

---

## governance_virtual_key_provider_config_keys

**Columns:** 2  
**Indexes:** 2  
**Foreign Keys:** 2  
**Row Count:** 0

**Primary Key:** `table_virtual_key_provider_config_id, table_key_id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `table_virtual_key_provider_config_id` | bigint | - | 64 | - | NO | - |
| `table_key_id` | bigint | - | 64 | - | NO | - |

### Foreign Keys

| Column | References |
|--------|------------|
| `table_virtual_key_provider_config_id` | `governance_virtual_key_provider_configs.id` |
| `table_key_id` | `config_keys.id` |

### Indexes

- **governance_virtual_key_provider_config_keys_pkey**
  ```sql
  CREATE UNIQUE INDEX governance_virtual_key_provider_config_keys_pkey ON public.governance_virtual_key_provider_config_keys USING btree (table_virtual_key_provider_config_id, table_key_id)
  ```

- **idx_vk_provider_config_key**
  ```sql
  CREATE UNIQUE INDEX idx_vk_provider_config_key ON public.governance_virtual_key_provider_config_keys USING btree (table_virtual_key_provider_config_id, table_key_id)
  ```

---

## governance_virtual_key_provider_configs

**Columns:** 7  
**Indexes:** 5  
**Foreign Keys:** 3  
**Row Count:** 8

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | bigint | - | 64 | - | NO | nextval('governance_virtual_key_provider_configs_id_seq'::regclass) |
| `virtual_key_id` | character varying | 255 | - | - | NO | - |
| `provider` | character varying | 50 | - | - | NO | - |
| `weight` | numeric | - | - | - | YES | - |
| `allowed_models` | text | - | - | - | YES | - |
| `budget_id` | character varying | 255 | - | - | YES | - |
| `rate_limit_id` | character varying | 255 | - | - | YES | - |

### Foreign Keys

| Column | References |
|--------|------------|
| `virtual_key_id` | `governance_virtual_keys.id` |
| `budget_id` | `governance_budgets.id` |
| `rate_limit_id` | `governance_rate_limits.id` |

### Indexes

- **governance_virtual_key_provider_configs_pkey**
  ```sql
  CREATE UNIQUE INDEX governance_virtual_key_provider_configs_pkey ON public.governance_virtual_key_provider_configs USING btree (id)
  ```

- **idx_governance_virtual_key_provider_configs_rate_limit_id**
  ```sql
  CREATE INDEX idx_governance_virtual_key_provider_configs_rate_limit_id ON public.governance_virtual_key_provider_configs USING btree (rate_limit_id)
  ```

- **idx_governance_virtual_key_provider_configs_budget_id**
  ```sql
  CREATE INDEX idx_governance_virtual_key_provider_configs_budget_id ON public.governance_virtual_key_provider_configs USING btree (budget_id)
  ```

- **idx_provider_config_budget**
  ```sql
  CREATE INDEX idx_provider_config_budget ON public.governance_virtual_key_provider_configs USING btree (budget_id)
  ```

- **idx_provider_config_rate_limit**
  ```sql
  CREATE INDEX idx_provider_config_rate_limit ON public.governance_virtual_key_provider_configs USING btree (rate_limit_id)
  ```

---

## governance_virtual_keys

**Columns:** 12  
**Indexes:** 9  
**Foreign Keys:** 4  
**Row Count:** 5

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | character varying | 255 | - | - | NO | - |
| `name` | character varying | 255 | - | - | NO | - |
| `description` | text | - | - | - | YES | - |
| `value` | character varying | 255 | - | - | NO | - |
| `is_active` | boolean | - | - | - | YES | true |
| `team_id` | character varying | 255 | - | - | YES | - |
| `customer_id` | character varying | 255 | - | - | YES | - |
| `budget_id` | character varying | 255 | - | - | YES | - |
| `rate_limit_id` | character varying | 255 | - | - | YES | - |
| `config_hash` | character varying | 255 | - | - | YES | - |
| `created_at` | timestamp with time zone | - | - | - | NO | - |
| `updated_at` | timestamp with time zone | - | - | - | NO | - |

### Foreign Keys

| Column | References |
|--------|------------|
| `budget_id` | `governance_budgets.id` |
| `rate_limit_id` | `governance_rate_limits.id` |
| `team_id` | `governance_teams.id` |
| `customer_id` | `governance_customers.id` |

### Indexes

- **governance_virtual_keys_pkey**
  ```sql
  CREATE UNIQUE INDEX governance_virtual_keys_pkey ON public.governance_virtual_keys USING btree (id)
  ```

- **idx_governance_virtual_keys_updated_at**
  ```sql
  CREATE INDEX idx_governance_virtual_keys_updated_at ON public.governance_virtual_keys USING btree (updated_at)
  ```

- **idx_governance_virtual_keys_created_at**
  ```sql
  CREATE INDEX idx_governance_virtual_keys_created_at ON public.governance_virtual_keys USING btree (created_at)
  ```

- **idx_governance_virtual_keys_rate_limit_id**
  ```sql
  CREATE INDEX idx_governance_virtual_keys_rate_limit_id ON public.governance_virtual_keys USING btree (rate_limit_id)
  ```

- **idx_governance_virtual_keys_budget_id**
  ```sql
  CREATE INDEX idx_governance_virtual_keys_budget_id ON public.governance_virtual_keys USING btree (budget_id)
  ```

- **idx_governance_virtual_keys_customer_id**
  ```sql
  CREATE INDEX idx_governance_virtual_keys_customer_id ON public.governance_virtual_keys USING btree (customer_id)
  ```

- **idx_governance_virtual_keys_team_id**
  ```sql
  CREATE INDEX idx_governance_virtual_keys_team_id ON public.governance_virtual_keys USING btree (team_id)
  ```

- **idx_virtual_key_value**
  ```sql
  CREATE UNIQUE INDEX idx_virtual_key_value ON public.governance_virtual_keys USING btree (value)
  ```

- **idx_virtual_key_name**
  ```sql
  CREATE UNIQUE INDEX idx_virtual_key_name ON public.governance_virtual_keys USING btree (name)
  ```

---

## issue_comments

**Columns:** 13  
**Indexes:** 7  
**Foreign Keys:** 2  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | - |
| `issue_id` | uuid | - | - | - | NO | - |
| `parent_comment_id` | uuid | - | - | - | YES | - |
| `comment_type` | USER-DEFINED | - | - | - | NO | - |
| `comment_text` | text | - | - | - | NO | - |
| `mentions` | jsonb | - | - | - | YES | - |
| `old_status` | character varying | 50 | - | - | YES | - |
| `new_status` | character varying | 50 | - | - | YES | - |
| `attachments` | jsonb | - | - | - | YES | - |
| `created_by` | character varying | 100 | - | - | NO | - |
| `created_at` | timestamp without time zone | - | - | - | NO | - |
| `updated_at` | timestamp without time zone | - | - | - | YES | - |
| `is_deleted` | boolean | - | - | - | NO | - |

### Foreign Keys

| Column | References |
|--------|------------|
| `issue_id` | `issues.id` |
| `parent_comment_id` | `issue_comments.id` |

### Indexes

- **issue_comments_pkey**
  ```sql
  CREATE UNIQUE INDEX issue_comments_pkey ON public.issue_comments USING btree (id)
  ```

- **idx_comment_issue_created**
  ```sql
  CREATE INDEX idx_comment_issue_created ON public.issue_comments USING btree (issue_id, created_at)
  ```

- **ix_issue_comments_created_at**
  ```sql
  CREATE INDEX ix_issue_comments_created_at ON public.issue_comments USING btree (created_at)
  ```

- **ix_issue_comments_created_by**
  ```sql
  CREATE INDEX ix_issue_comments_created_by ON public.issue_comments USING btree (created_by)
  ```

- **ix_issue_comments_issue_id**
  ```sql
  CREATE INDEX ix_issue_comments_issue_id ON public.issue_comments USING btree (issue_id)
  ```

- **ix_issue_comments_parent_comment_id**
  ```sql
  CREATE INDEX ix_issue_comments_parent_comment_id ON public.issue_comments USING btree (parent_comment_id)
  ```

- **idx_comment_type**
  ```sql
  CREATE INDEX idx_comment_type ON public.issue_comments USING btree (comment_type)
  ```

---

## issue_history

**Columns:** 14  
**Indexes:** 7  
**Foreign Keys:** 1  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | - |
| `issue_id` | uuid | - | - | - | NO | - |
| `field_name` | character varying | 100 | - | - | NO | - |
| `old_value` | text | - | - | - | YES | - |
| `new_value` | text | - | - | - | YES | - |
| `old_value_json` | jsonb | - | - | - | YES | - |
| `new_value_json` | jsonb | - | - | - | YES | - |
| `change_type` | character varying | 50 | - | - | NO | - |
| `change_description` | text | - | - | - | YES | - |
| `changed_by` | character varying | 100 | - | - | NO | - |
| `changed_at` | timestamp without time zone | - | - | - | NO | - |
| `ip_address` | character varying | 45 | - | - | YES | - |
| `user_agent` | character varying | 500 | - | - | YES | - |
| `meta_data` | jsonb | - | - | - | YES | - |

### Foreign Keys

| Column | References |
|--------|------------|
| `issue_id` | `issues.id` |

### Indexes

- **issue_history_pkey**
  ```sql
  CREATE UNIQUE INDEX issue_history_pkey ON public.issue_history USING btree (id)
  ```

- **idx_history_field**
  ```sql
  CREATE INDEX idx_history_field ON public.issue_history USING btree (field_name)
  ```

- **idx_history_issue_time**
  ```sql
  CREATE INDEX idx_history_issue_time ON public.issue_history USING btree (issue_id, changed_at)
  ```

- **idx_history_user**
  ```sql
  CREATE INDEX idx_history_user ON public.issue_history USING btree (changed_by)
  ```

- **ix_issue_history_changed_at**
  ```sql
  CREATE INDEX ix_issue_history_changed_at ON public.issue_history USING btree (changed_at)
  ```

- **ix_issue_history_changed_by**
  ```sql
  CREATE INDEX ix_issue_history_changed_by ON public.issue_history USING btree (changed_by)
  ```

- **ix_issue_history_issue_id**
  ```sql
  CREATE INDEX ix_issue_history_issue_id ON public.issue_history USING btree (issue_id)
  ```

---

## issues

**Columns:** 47  
**Indexes:** 26  
**Foreign Keys:** 11  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `project_id` | uuid | - | - | - | NO | - |
| `dataset_id` | uuid | - | - | - | YES | - |
| `title` | character varying | 500 | - | - | NO | - |
| `description` | text | - | - | - | NO | - |
| `severity` | USER-DEFINED | - | - | - | NO | - |
| `category` | character varying | 100 | - | - | YES | - |
| `tags` | jsonb | - | - | - | YES | - |
| `status` | USER-DEFINED | - | - | - | NO | - |
| `assigned_to` | character varying | 100 | - | - | YES | - |
| `assigned_at` | timestamp without time zone | - | - | - | YES | - |
| `resolved_by` | character varying | 100 | - | - | YES | - |
| `resolved_at` | timestamp without time zone | - | - | - | YES | - |
| `resolution_notes` | text | - | - | - | YES | - |
| `evidence` | jsonb | - | - | - | YES | - |
| `id` | uuid | - | - | - | NO | - |
| `created_at` | timestamp without time zone | - | - | - | NO | now() |
| `updated_at` | timestamp without time zone | - | - | - | NO | now() |
| `created_by` | character varying | 100 | - | - | NO | - |
| `updated_by` | character varying | 100 | - | - | NO | - |
| `issue_number` | character varying | 50 | - | - | NO | - |
| `wave_id` | uuid | - | - | - | YES | - |
| `rule_id` | uuid | - | - | - | YES | - |
| `batch_id` | uuid | - | - | - | YES | - |
| `parent_issue_id` | uuid | - | - | - | YES | - |
| `priority` | integer | - | 32 | - | NO | - |
| `source` | USER-DEFINED | - | - | - | NO | - |
| `is_auto_generated` | boolean | - | - | - | NO | - |
| `raised_by` | character varying | 100 | - | - | NO | - |
| `raised_at` | timestamp without time zone | - | - | - | NO | - |
| `affected_records` | integer | - | 32 | - | YES | - |
| `affected_fields` | jsonb | - | - | - | YES | - |
| `affected_data` | jsonb | - | - | - | YES | - |
| `validation_context` | jsonb | - | - | - | YES | - |
| `attachments` | jsonb | - | - | - | YES | - |
| `watchers` | jsonb | - | - | - | YES | - |
| `due_date` | timestamp without time zone | - | - | - | YES | - |
| `estimated_hours` | integer | - | 32 | - | YES | - |
| `actual_hours` | integer | - | 32 | - | YES | - |
| `is_deleted` | boolean | - | - | - | NO | - |
| `deleted_at` | timestamp without time zone | - | - | - | YES | - |
| `deleted_by` | character varying | 100 | - | - | YES | - |
| `issue_type` | USER-DEFINED | - | - | - | NO | - |
| `operating_company_id` | uuid | - | - | - | YES | - |
| `erp_system_id` | uuid | - | - | - | YES | - |
| `erp_module_id` | uuid | - | - | - | YES | - |
| `entity_type_id` | uuid | - | - | - | YES | - |
| `sub_entity_type_id` | uuid | - | - | - | YES | - |

### Foreign Keys

| Column | References |
|--------|------------|
| `project_id` | `projects.id` |
| `dataset_id` | `datasets.id` |
| `wave_id` | `waves.id` |
| `rule_id` | `rules.id` |
| `batch_id` | `batches.id` |
| `parent_issue_id` | `issues.id` |
| `operating_company_id` | `operating_companies.id` |
| `erp_system_id` | `erp_systems.id` |
| `erp_module_id` | `erp_modules.id` |
| `entity_type_id` | `entity_types.id` |
| `sub_entity_type_id` | `entity_types.id` |

### Indexes

- **issues_pkey**
  ```sql
  CREATE UNIQUE INDEX issues_pkey ON public.issues USING btree (id)
  ```

- **ix_issues_dataset_id**
  ```sql
  CREATE INDEX ix_issues_dataset_id ON public.issues USING btree (dataset_id)
  ```

- **ix_issues_project_id**
  ```sql
  CREATE INDEX ix_issues_project_id ON public.issues USING btree (project_id)
  ```

- **ix_issues_assigned_to**
  ```sql
  CREATE INDEX ix_issues_assigned_to ON public.issues USING btree (assigned_to)
  ```

- **ix_issues_created_at**
  ```sql
  CREATE INDEX ix_issues_created_at ON public.issues USING btree (created_at)
  ```

- **idx_issue_auto_generated**
  ```sql
  CREATE INDEX idx_issue_auto_generated ON public.issues USING btree (is_auto_generated)
  ```

- **idx_issue_created**
  ```sql
  CREATE INDEX idx_issue_created ON public.issues USING btree (created_at)
  ```

- **idx_issue_number**
  ```sql
  CREATE INDEX idx_issue_number ON public.issues USING btree (issue_number)
  ```

- **ix_issues_batch_id**
  ```sql
  CREATE INDEX ix_issues_batch_id ON public.issues USING btree (batch_id)
  ```

- **ix_issues_is_auto_generated**
  ```sql
  CREATE INDEX ix_issues_is_auto_generated ON public.issues USING btree (is_auto_generated)
  ```

- **ix_issues_issue_number**
  ```sql
  CREATE UNIQUE INDEX ix_issues_issue_number ON public.issues USING btree (issue_number)
  ```

- **ix_issues_parent_issue_id**
  ```sql
  CREATE INDEX ix_issues_parent_issue_id ON public.issues USING btree (parent_issue_id)
  ```

- **ix_issues_raised_by**
  ```sql
  CREATE INDEX ix_issues_raised_by ON public.issues USING btree (raised_by)
  ```

- **ix_issues_rule_id**
  ```sql
  CREATE INDEX ix_issues_rule_id ON public.issues USING btree (rule_id)
  ```

- **ix_issues_wave_id**
  ```sql
  CREATE INDEX ix_issues_wave_id ON public.issues USING btree (wave_id)
  ```

- **idx_issue_dataset_type**
  ```sql
  CREATE INDEX idx_issue_dataset_type ON public.issues USING btree (dataset_id, issue_type)
  ```

- **ix_issues_issue_type**
  ```sql
  CREATE INDEX ix_issues_issue_type ON public.issues USING btree (issue_type)
  ```

- **ix_issues_severity**
  ```sql
  CREATE INDEX ix_issues_severity ON public.issues USING btree (severity)
  ```

- **idx_issue_assigned**
  ```sql
  CREATE INDEX idx_issue_assigned ON public.issues USING btree (assigned_to, status)
  ```

- **idx_issue_project_status**
  ```sql
  CREATE INDEX idx_issue_project_status ON public.issues USING btree (project_id, status)
  ```

- **ix_issues_status**
  ```sql
  CREATE INDEX ix_issues_status ON public.issues USING btree (status)
  ```

- **idx_issue_severity_status**
  ```sql
  CREATE INDEX idx_issue_severity_status ON public.issues USING btree (severity, status)
  ```

- **ix_issues_source**
  ```sql
  CREATE INDEX ix_issues_source ON public.issues USING btree (source)
  ```

- **idx_issues_opco**
  ```sql
  CREATE INDEX idx_issues_opco ON public.issues USING btree (operating_company_id)
  ```

- **idx_issues_erp_system**
  ```sql
  CREATE INDEX idx_issues_erp_system ON public.issues USING btree (erp_system_id)
  ```

- **idx_issues_entity_type**
  ```sql
  CREATE INDEX idx_issues_entity_type ON public.issues USING btree (entity_type_id)
  ```

---

## load_table_definitions

**Columns:** 25  
**Indexes:** 5  
**Foreign Keys:** 3  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `endpoint_id` | uuid | - | - | - | NO | - |
| `project_id` | uuid | - | - | - | YES | - |
| `table_name` | character varying | 200 | - | - | NO | - |
| `schema_name` | character varying | 100 | - | - | NO | 'public'::character varying |
| `display_name` | character varying | 200 | - | - | YES | - |
| `description` | text | - | - | - | YES | - |
| `source_schema_id` | uuid | - | - | - | YES | - |
| `api_endpoint_url` | character varying | 500 | - | - | YES | - |
| `api_protocol` | character varying | 20 | - | - | YES | - |
| `column_definitions` | jsonb | - | - | - | NO | - |
| `api_field_mappings` | jsonb | - | - | - | YES | - |
| `required_columns` | ARRAY | - | - | - | YES | - |
| `optional_columns` | ARRAY | - | - | - | YES | - |
| `standard_columns_included` | jsonb | - | - | - | YES | - |
| `generation_status` | character varying | 50 | - | - | NO | 'pending'::character varying |
| `generation_error` | text | - | - | - | YES | - |
| `generated_ddl` | text | - | - | - | YES | - |
| `generated_at` | timestamp without time zone | - | - | - | YES | - |
| `table_version` | character varying | 20 | - | - | NO | 'v1'::character varying |
| `is_active` | boolean | - | - | - | NO | true |
| `replaced_by_id` | uuid | - | - | - | YES | - |
| `created_by` | character varying | 100 | - | - | YES | - |
| `created_at` | timestamp without time zone | - | - | - | NO | CURRENT_TIMESTAMP |
| `updated_at` | timestamp without time zone | - | - | - | NO | CURRENT_TIMESTAMP |

### Foreign Keys

| Column | References |
|--------|------------|
| `endpoint_id` | `oracle_fusion_endpoints.id` |
| `project_id` | `projects.id` |
| `source_schema_id` | `oracle_fusion_schemas.id` |

### Indexes

- **load_table_definitions_pkey**
  ```sql
  CREATE UNIQUE INDEX load_table_definitions_pkey ON public.load_table_definitions USING btree (id)
  ```

- **uq_load_table_endpoint_version**
  ```sql
  CREATE UNIQUE INDEX uq_load_table_endpoint_version ON public.load_table_definitions USING btree (endpoint_id, table_version)
  ```

- **idx_load_table_def_endpoint**
  ```sql
  CREATE INDEX idx_load_table_def_endpoint ON public.load_table_definitions USING btree (endpoint_id)
  ```

- **idx_load_table_def_project**
  ```sql
  CREATE INDEX idx_load_table_def_project ON public.load_table_definitions USING btree (project_id)
  ```

- **idx_load_table_def_status**
  ```sql
  CREATE INDEX idx_load_table_def_status ON public.load_table_definitions USING btree (generation_status)
  ```

---

## logs

**Columns:** 40  
**Indexes:** 15  
**Foreign Keys:** 0  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | character varying | 255 | - | - | NO | - |
| `parent_request_id` | character varying | 255 | - | - | YES | - |
| `timestamp` | timestamp with time zone | - | - | - | NO | - |
| `object_type` | character varying | 255 | - | - | NO | - |
| `provider` | character varying | 255 | - | - | NO | - |
| `model` | character varying | 255 | - | - | NO | - |
| `number_of_retries` | bigint | - | 64 | - | YES | 0 |
| `fallback_index` | bigint | - | 64 | - | YES | 0 |
| `selected_key_id` | character varying | 255 | - | - | YES | - |
| `selected_key_name` | character varying | 255 | - | - | YES | - |
| `virtual_key_id` | character varying | 255 | - | - | YES | - |
| `virtual_key_name` | character varying | 255 | - | - | YES | - |
| `input_history` | text | - | - | - | YES | - |
| `responses_input_history` | text | - | - | - | YES | - |
| `output_message` | text | - | - | - | YES | - |
| `responses_output` | text | - | - | - | YES | - |
| `embedding_output` | text | - | - | - | YES | - |
| `params` | text | - | - | - | YES | - |
| `tools` | text | - | - | - | YES | - |
| `tool_calls` | text | - | - | - | YES | - |
| `speech_input` | text | - | - | - | YES | - |
| `transcription_input` | text | - | - | - | YES | - |
| `image_generation_input` | text | - | - | - | YES | - |
| `speech_output` | text | - | - | - | YES | - |
| `transcription_output` | text | - | - | - | YES | - |
| `image_generation_output` | text | - | - | - | YES | - |
| `cache_debug` | text | - | - | - | YES | - |
| `latency` | numeric | - | - | - | YES | - |
| `token_usage` | text | - | - | - | YES | - |
| `cost` | numeric | - | - | - | YES | - |
| `status` | character varying | 50 | - | - | NO | - |
| `error_details` | text | - | - | - | YES | - |
| `stream` | boolean | - | - | - | YES | false |
| `content_summary` | text | - | - | - | YES | - |
| `raw_request` | text | - | - | - | YES | - |
| `raw_response` | text | - | - | - | YES | - |
| `prompt_tokens` | bigint | - | 64 | - | YES | 0 |
| `completion_tokens` | bigint | - | 64 | - | YES | 0 |
| `total_tokens` | bigint | - | 64 | - | YES | 0 |
| `created_at` | timestamp with time zone | - | - | - | NO | - |

### Indexes

- **logs_pkey**
  ```sql
  CREATE UNIQUE INDEX logs_pkey ON public.logs USING btree (id)
  ```

- **idx_logs_created_at**
  ```sql
  CREATE INDEX idx_logs_created_at ON public.logs USING btree (created_at)
  ```

- **idx_logs_total_tokens**
  ```sql
  CREATE INDEX idx_logs_total_tokens ON public.logs USING btree (total_tokens)
  ```

- **idx_logs_status**
  ```sql
  CREATE INDEX idx_logs_status ON public.logs USING btree (status)
  ```

- **idx_logs_cost**
  ```sql
  CREATE INDEX idx_logs_cost ON public.logs USING btree (cost)
  ```

- **idx_logs_latency**
  ```sql
  CREATE INDEX idx_logs_latency ON public.logs USING btree (latency)
  ```

- **idx_logs_virtual_key_id**
  ```sql
  CREATE INDEX idx_logs_virtual_key_id ON public.logs USING btree (virtual_key_id)
  ```

- **idx_logs_selected_key_id**
  ```sql
  CREATE INDEX idx_logs_selected_key_id ON public.logs USING btree (selected_key_id)
  ```

- **idx_logs_model**
  ```sql
  CREATE INDEX idx_logs_model ON public.logs USING btree (model)
  ```

- **idx_logs_provider**
  ```sql
  CREATE INDEX idx_logs_provider ON public.logs USING btree (provider)
  ```

- **idx_logs_object**
  ```sql
  CREATE INDEX idx_logs_object ON public.logs USING btree (object_type)
  ```

- **idx_logs_timestamp**
  ```sql
  CREATE INDEX idx_logs_timestamp ON public.logs USING btree ("timestamp")
  ```

- **idx_logs_object_type**
  ```sql
  CREATE INDEX idx_logs_object_type ON public.logs USING btree (object_type)
  ```

- **idx_logs_status_timestamp**
  ```sql
  CREATE INDEX idx_logs_status_timestamp ON public.logs USING btree (status, "timestamp")
  ```

- **idx_logs_status_created_at**
  ```sql
  CREATE INDEX idx_logs_status_created_at ON public.logs USING btree (status, created_at)
  ```

---

## mapping_approval_rules

**Columns:** 21  
**Indexes:** 6  
**Foreign Keys:** 4  
**Row Count:** 2

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `project_id` | uuid | - | - | - | YES | - |
| `rule_name` | character varying | 200 | - | - | NO | - |
| `rule_code` | character varying | 100 | - | - | NO | - |
| `description` | text | - | - | - | YES | - |
| `entity_type_id` | uuid | - | - | - | YES | - |
| `erp_module_id` | uuid | - | - | - | YES | - |
| `operating_company_id` | uuid | - | - | - | YES | - |
| `applies_to_all` | boolean | - | - | - | NO | false |
| `approval_sequence` | jsonb | - | - | - | NO | - |
| `min_approvals_required` | integer | - | 32 | - | NO | 1 |
| `allow_self_approval` | boolean | - | - | - | NO | false |
| `require_sequential` | boolean | - | - | - | NO | true |
| `auto_approve_on_all` | boolean | - | - | - | NO | true |
| `approval_timeout_hours` | integer | - | 32 | - | YES | - |
| `escalation_role_code` | character varying | 50 | - | - | YES | - |
| `priority` | integer | - | 32 | - | NO | 0 |
| `is_active` | boolean | - | - | - | NO | true |
| `created_by` | character varying | 100 | - | - | YES | - |
| `created_at` | timestamp without time zone | - | - | - | NO | now() |
| `updated_at` | timestamp without time zone | - | - | - | NO | now() |

### Foreign Keys

| Column | References |
|--------|------------|
| `project_id` | `projects.id` |
| `entity_type_id` | `entity_types.id` |
| `erp_module_id` | `erp_modules.id` |
| `operating_company_id` | `operating_companies.id` |

### Indexes

- **mapping_approval_rules_pkey**
  ```sql
  CREATE UNIQUE INDEX mapping_approval_rules_pkey ON public.mapping_approval_rules USING btree (id)
  ```

- **uq_approval_rule_project_code**
  ```sql
  CREATE UNIQUE INDEX uq_approval_rule_project_code ON public.mapping_approval_rules USING btree (project_id, rule_code)
  ```

- **ix_approval_rule_project**
  ```sql
  CREATE INDEX ix_approval_rule_project ON public.mapping_approval_rules USING btree (project_id)
  ```

- **ix_approval_rule_entity**
  ```sql
  CREATE INDEX ix_approval_rule_entity ON public.mapping_approval_rules USING btree (entity_type_id)
  ```

- **ix_approval_rule_module**
  ```sql
  CREATE INDEX ix_approval_rule_module ON public.mapping_approval_rules USING btree (erp_module_id)
  ```

- **ix_approval_rule_priority**
  ```sql
  CREATE INDEX ix_approval_rule_priority ON public.mapping_approval_rules USING btree (priority, is_active)
  ```

---

## mapping_approvals

**Columns:** 22  
**Indexes:** 7  
**Foreign Keys:** 5  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `mapping_id` | uuid | - | - | - | NO | - |
| `version_id` | uuid | - | - | - | NO | - |
| `rule_id` | uuid | - | - | - | YES | - |
| `step_number` | integer | - | 32 | - | NO | - |
| `approval_type` | character varying | 50 | - | - | NO | - |
| `required_role_code` | character varying | 50 | - | - | NO | - |
| `required_role_id` | uuid | - | - | - | YES | - |
| `approver_user_id` | uuid | - | - | - | YES | - |
| `approver_username` | character varying | 100 | - | - | YES | - |
| `approver_role_code` | character varying | 50 | - | - | YES | - |
| `approval_status` | character varying | 50 | - | - | NO | 'pending'::character varying |
| `decision_at` | timestamp without time zone | - | - | - | YES | - |
| `decision_notes` | text | - | - | - | YES | - |
| `rejection_reason` | text | - | - | - | YES | - |
| `delegated_from_user_id` | uuid | - | - | - | YES | - |
| `is_delegated` | boolean | - | - | - | NO | false |
| `due_at` | timestamp without time zone | - | - | - | YES | - |
| `reminder_sent_at` | timestamp without time zone | - | - | - | YES | - |
| `escalated_at` | timestamp without time zone | - | - | - | YES | - |
| `created_at` | timestamp without time zone | - | - | - | NO | now() |
| `updated_at` | timestamp without time zone | - | - | - | NO | now() |

### Foreign Keys

| Column | References |
|--------|------------|
| `mapping_id` | `source_to_load_mappings.id` |
| `version_id` | `mapping_versions.id` |
| `rule_id` | `mapping_approval_rules.id` |
| `required_role_id` | `roles.id` |
| `approver_user_id` | `users.id` |

### Indexes

- **mapping_approvals_pkey**
  ```sql
  CREATE UNIQUE INDEX mapping_approvals_pkey ON public.mapping_approvals USING btree (id)
  ```

- **uq_approval_version_step**
  ```sql
  CREATE UNIQUE INDEX uq_approval_version_step ON public.mapping_approvals USING btree (version_id, step_number)
  ```

- **ix_approval_mapping**
  ```sql
  CREATE INDEX ix_approval_mapping ON public.mapping_approvals USING btree (mapping_id)
  ```

- **ix_approval_version**
  ```sql
  CREATE INDEX ix_approval_version ON public.mapping_approvals USING btree (version_id)
  ```

- **ix_approval_status**
  ```sql
  CREATE INDEX ix_approval_status ON public.mapping_approvals USING btree (approval_status)
  ```

- **ix_approval_approver**
  ```sql
  CREATE INDEX ix_approval_approver ON public.mapping_approvals USING btree (approver_user_id)
  ```

- **ix_approval_pending**
  ```sql
  CREATE INDEX ix_approval_pending ON public.mapping_approvals USING btree (approval_status, required_role_code)
  ```

---

## mapping_changelogs

**Columns:** 16  
**Indexes:** 5  
**Foreign Keys:** 2  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `mapping_id` | uuid | - | - | - | NO | - |
| `version_id` | uuid | - | - | - | YES | - |
| `change_type` | character varying | 50 | - | - | NO | - |
| `change_category` | character varying | 50 | - | - | YES | - |
| `field_name` | character varying | 200 | - | - | YES | - |
| `previous_value` | jsonb | - | - | - | YES | - |
| `new_value` | jsonb | - | - | - | YES | - |
| `change_description` | text | - | - | - | YES | - |
| `from_version_number` | integer | - | 32 | - | YES | - |
| `to_version_number` | integer | - | 32 | - | YES | - |
| `is_breaking_change` | boolean | - | - | - | NO | false |
| `impact_level` | character varying | 20 | - | - | YES | - |
| `changed_by` | character varying | 100 | - | - | YES | - |
| `changed_at` | timestamp without time zone | - | - | - | NO | now() |
| `change_reason` | text | - | - | - | YES | - |

### Foreign Keys

| Column | References |
|--------|------------|
| `mapping_id` | `source_to_load_mappings.id` |
| `version_id` | `mapping_versions.id` |

### Indexes

- **mapping_changelogs_pkey**
  ```sql
  CREATE UNIQUE INDEX mapping_changelogs_pkey ON public.mapping_changelogs USING btree (id)
  ```

- **ix_changelog_mapping**
  ```sql
  CREATE INDEX ix_changelog_mapping ON public.mapping_changelogs USING btree (mapping_id)
  ```

- **ix_changelog_version**
  ```sql
  CREATE INDEX ix_changelog_version ON public.mapping_changelogs USING btree (version_id)
  ```

- **ix_changelog_type**
  ```sql
  CREATE INDEX ix_changelog_type ON public.mapping_changelogs USING btree (change_type)
  ```

- **ix_changelog_time**
  ```sql
  CREATE INDEX ix_changelog_time ON public.mapping_changelogs USING btree (changed_at)
  ```

---

## mapping_environment_deployments

**Columns:** 15  
**Indexes:** 6  
**Foreign Keys:** 3  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `mapping_id` | uuid | - | - | - | NO | - |
| `version_id` | uuid | - | - | - | NO | - |
| `environment_id` | uuid | - | - | - | NO | - |
| `deployment_status` | character varying | 50 | - | - | NO | 'pending'::character varying |
| `deployed_at` | timestamp without time zone | - | - | - | YES | - |
| `deployed_by` | character varying | 100 | - | - | YES | - |
| `deployment_notes` | text | - | - | - | YES | - |
| `is_active` | boolean | - | - | - | NO | false |
| `activated_at` | timestamp without time zone | - | - | - | YES | - |
| `deactivated_at` | timestamp without time zone | - | - | - | YES | - |
| `previous_version_id` | uuid | - | - | - | YES | - |
| `rollback_reason` | text | - | - | - | YES | - |
| `created_at` | timestamp without time zone | - | - | - | NO | now() |
| `updated_at` | timestamp without time zone | - | - | - | NO | now() |

### Foreign Keys

| Column | References |
|--------|------------|
| `mapping_id` | `source_to_load_mappings.id` |
| `version_id` | `mapping_versions.id` |
| `environment_id` | `deployment_environments.id` |

### Indexes

- **mapping_environment_deployments_pkey**
  ```sql
  CREATE UNIQUE INDEX mapping_environment_deployments_pkey ON public.mapping_environment_deployments USING btree (id)
  ```

- **uq_active_deployment_per_env**
  ```sql
  CREATE UNIQUE INDEX uq_active_deployment_per_env ON public.mapping_environment_deployments USING btree (mapping_id, environment_id) WHERE (is_active = true)
  ```

- **ix_env_deploy_mapping**
  ```sql
  CREATE INDEX ix_env_deploy_mapping ON public.mapping_environment_deployments USING btree (mapping_id)
  ```

- **ix_env_deploy_version**
  ```sql
  CREATE INDEX ix_env_deploy_version ON public.mapping_environment_deployments USING btree (version_id)
  ```

- **ix_env_deploy_env**
  ```sql
  CREATE INDEX ix_env_deploy_env ON public.mapping_environment_deployments USING btree (environment_id)
  ```

- **ix_env_deploy_active**
  ```sql
  CREATE INDEX ix_env_deploy_active ON public.mapping_environment_deployments USING btree (mapping_id, environment_id, is_active)
  ```

---

## mapping_execution_errors

**Columns:** 28  
**Indexes:** 11  
**Foreign Keys:** 2  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `execution_id` | uuid | - | - | - | NO | - |
| `record_id` | uuid | - | - | - | YES | - |
| `error_category` | character varying | 100 | - | - | NO | - |
| `error_code` | character varying | 50 | - | - | YES | - |
| `error_severity` | character varying | 20 | - | - | NO | 'error'::character varying |
| `error_message` | text | - | - | - | NO | - |
| `error_detail` | text | - | - | - | YES | - |
| `error_hint` | text | - | - | - | YES | - |
| `source_field` | character varying | 200 | - | - | YES | - |
| `target_field` | character varying | 200 | - | - | YES | - |
| `source_value` | text | - | - | - | YES | - |
| `expected_type` | character varying | 100 | - | - | YES | - |
| `actual_type` | character varying | 100 | - | - | YES | - |
| `source_row_number` | integer | - | 32 | - | YES | - |
| `batch_number` | integer | - | 32 | - | YES | - |
| `transform_rule_name` | character varying | 200 | - | - | YES | - |
| `transform_rule_config` | jsonb | - | - | - | YES | - |
| `lookup_table` | character varying | 200 | - | - | YES | - |
| `lookup_key` | character varying | 200 | - | - | YES | - |
| `stack_trace` | text | - | - | - | YES | - |
| `is_resolved` | boolean | - | - | - | NO | false |
| `resolved_by` | character varying | 100 | - | - | YES | - |
| `resolved_at` | timestamp without time zone | - | - | - | YES | - |
| `resolution_notes` | text | - | - | - | YES | - |
| `resolution_action` | character varying | 100 | - | - | YES | - |
| `occurred_at` | timestamp without time zone | - | - | - | NO | CURRENT_TIMESTAMP |
| `created_at` | timestamp without time zone | - | - | - | NO | CURRENT_TIMESTAMP |

### Foreign Keys

| Column | References |
|--------|------------|
| `execution_id` | `mapping_executions.id` |
| `record_id` | `mapping_execution_records.id` |

### Indexes

- **mapping_execution_errors_pkey**
  ```sql
  CREATE UNIQUE INDEX mapping_execution_errors_pkey ON public.mapping_execution_errors USING btree (id)
  ```

- **ix_mapping_execution_errors_execution_id**
  ```sql
  CREATE INDEX ix_mapping_execution_errors_execution_id ON public.mapping_execution_errors USING btree (execution_id)
  ```

- **ix_mapping_execution_errors_error_category**
  ```sql
  CREATE INDEX ix_mapping_execution_errors_error_category ON public.mapping_execution_errors USING btree (error_category)
  ```

- **ix_mapping_execution_errors_record_id**
  ```sql
  CREATE INDEX ix_mapping_execution_errors_record_id ON public.mapping_execution_errors USING btree (record_id)
  ```

- **ix_mapping_execution_errors_error_code**
  ```sql
  CREATE INDEX ix_mapping_execution_errors_error_code ON public.mapping_execution_errors USING btree (error_code)
  ```

- **idx_exec_errors_exec_category**
  ```sql
  CREATE INDEX idx_exec_errors_exec_category ON public.mapping_execution_errors USING btree (execution_id, error_category)
  ```

- **idx_exec_errors_exec_severity**
  ```sql
  CREATE INDEX idx_exec_errors_exec_severity ON public.mapping_execution_errors USING btree (execution_id, error_severity)
  ```

- **idx_exec_errors_unresolved**
  ```sql
  CREATE INDEX idx_exec_errors_unresolved ON public.mapping_execution_errors USING btree (execution_id, is_resolved)
  ```

- **idx_exec_errors_occurred_at**
  ```sql
  CREATE INDEX idx_exec_errors_occurred_at ON public.mapping_execution_errors USING btree (occurred_at)
  ```

- **idx_exec_errors_source_field**
  ```sql
  CREATE INDEX idx_exec_errors_source_field ON public.mapping_execution_errors USING btree (source_field)
  ```

- **idx_exec_errors_target_field**
  ```sql
  CREATE INDEX idx_exec_errors_target_field ON public.mapping_execution_errors USING btree (target_field)
  ```

---

## mapping_execution_records

**Columns:** 31  
**Indexes:** 8  
**Foreign Keys:** 1  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `execution_id` | uuid | - | - | - | NO | - |
| `source_table_name` | character varying | 200 | - | - | NO | - |
| `source_record_id` | uuid | - | - | - | YES | - |
| `source_row_number` | integer | - | 32 | - | YES | - |
| `source_record_hash` | character varying | 64 | - | - | YES | - |
| `status` | USER-DEFINED | - | - | - | NO | 'pending'::record_execution_status |
| `status_message` | text | - | - | - | YES | - |
| `batch_number` | integer | - | 32 | - | YES | - |
| `processing_order` | integer | - | 32 | - | YES | - |
| `source_data` | jsonb | - | - | - | YES | - |
| `transformed_data` | jsonb | - | - | - | YES | - |
| `lookup_results` | jsonb | - | - | - | YES | - |
| `applied_defaults` | jsonb | - | - | - | YES | - |
| `applied_transforms` | jsonb | - | - | - | YES | - |
| `load_table_name` | character varying | 200 | - | - | YES | - |
| `load_record_id` | uuid | - | - | - | YES | - |
| `validation_passed` | boolean | - | - | - | YES | - |
| `validation_warnings` | jsonb | - | - | - | YES | - |
| `validation_errors` | jsonb | - | - | - | YES | - |
| `transform_started_at` | timestamp without time zone | - | - | - | YES | - |
| `transform_completed_at` | timestamp without time zone | - | - | - | YES | - |
| `transform_duration_ms` | numeric | - | 10 | 3 | YES | - |
| `lookup_duration_ms` | numeric | - | 10 | 3 | YES | - |
| `validation_duration_ms` | numeric | - | 10 | 3 | YES | - |
| `error_count` | integer | - | 32 | - | NO | 0 |
| `has_errors` | boolean | - | - | - | NO | false |
| `retry_count` | integer | - | 32 | - | NO | 0 |
| `last_retry_at` | timestamp without time zone | - | - | - | YES | - |
| `created_at` | timestamp without time zone | - | - | - | NO | CURRENT_TIMESTAMP |
| `updated_at` | timestamp without time zone | - | - | - | NO | CURRENT_TIMESTAMP |

### Foreign Keys

| Column | References |
|--------|------------|
| `execution_id` | `mapping_executions.id` |

### Indexes

- **mapping_execution_records_pkey**
  ```sql
  CREATE UNIQUE INDEX mapping_execution_records_pkey ON public.mapping_execution_records USING btree (id)
  ```

- **ix_mapping_execution_records_execution_id**
  ```sql
  CREATE INDEX ix_mapping_execution_records_execution_id ON public.mapping_execution_records USING btree (execution_id)
  ```

- **ix_mapping_execution_records_status**
  ```sql
  CREATE INDEX ix_mapping_execution_records_status ON public.mapping_execution_records USING btree (status)
  ```

- **idx_exec_records_exec_status**
  ```sql
  CREATE INDEX idx_exec_records_exec_status ON public.mapping_execution_records USING btree (execution_id, status)
  ```

- **idx_exec_records_source_record**
  ```sql
  CREATE INDEX idx_exec_records_source_record ON public.mapping_execution_records USING btree (execution_id, source_record_id)
  ```

- **idx_exec_records_batch**
  ```sql
  CREATE INDEX idx_exec_records_batch ON public.mapping_execution_records USING btree (execution_id, batch_number)
  ```

- **idx_exec_records_has_errors**
  ```sql
  CREATE INDEX idx_exec_records_has_errors ON public.mapping_execution_records USING btree (execution_id, has_errors)
  ```

- **idx_exec_records_load_record**
  ```sql
  CREATE INDEX idx_exec_records_load_record ON public.mapping_execution_records USING btree (load_record_id)
  ```

---

## mapping_executions

**Columns:** 51  
**Indexes:** 10  
**Foreign Keys:** 6  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `mapping_id` | uuid | - | - | - | NO | - |
| `mapping_version_id` | uuid | - | - | - | YES | - |
| `project_id` | uuid | - | - | - | NO | - |
| `source_table_id` | uuid | - | - | - | NO | - |
| `load_table_id` | uuid | - | - | - | NO | - |
| `execution_name` | character varying | 200 | - | - | YES | - |
| `execution_code` | character varying | 100 | - | - | YES | - |
| `batch_id` | character varying | 100 | - | - | YES | - |
| `celery_task_id` | character varying | 255 | - | - | YES | - |
| `status` | USER-DEFINED | - | - | - | NO | 'pending'::mapping_execution_status |
| `status_message` | text | - | - | - | YES | - |
| `execution_mode` | character varying | 50 | - | - | NO | 'full'::character varying |
| `source_filter` | jsonb | - | - | - | YES | - |
| `batch_size` | integer | - | 32 | - | NO | 1000 |
| `max_errors_before_abort` | integer | - | 32 | - | YES | 100 |
| `total_source_records` | integer | - | 32 | - | YES | - |
| `records_processed` | integer | - | 32 | - | NO | 0 |
| `records_transformed` | integer | - | 32 | - | NO | 0 |
| `records_skipped` | integer | - | 32 | - | NO | 0 |
| `records_failed` | integer | - | 32 | - | NO | 0 |
| `progress_percent` | numeric | - | 5 | 2 | NO | '0'::numeric |
| `current_batch` | integer | - | 32 | - | NO | 0 |
| `total_batches` | integer | - | 32 | - | YES | - |
| `queued_at` | timestamp without time zone | - | - | - | YES | - |
| `started_at` | timestamp without time zone | - | - | - | YES | - |
| `completed_at` | timestamp without time zone | - | - | - | YES | - |
| `duration_seconds` | numeric | - | 12 | 3 | YES | - |
| `estimated_completion` | timestamp without time zone | - | - | - | YES | - |
| `records_per_second` | numeric | - | 10 | 2 | YES | - |
| `avg_transform_time_ms` | numeric | - | 10 | 3 | YES | - |
| `avg_lookup_time_ms` | numeric | - | 10 | 3 | YES | - |
| `field_mappings_snapshot` | jsonb | - | - | - | YES | - |
| `transform_rules_snapshot` | jsonb | - | - | - | YES | - |
| `reference_joins_snapshot` | jsonb | - | - | - | YES | - |
| `default_values_snapshot` | jsonb | - | - | - | YES | - |
| `error_summary` | jsonb | - | - | - | YES | - |
| `last_error` | text | - | - | - | YES | - |
| `error_categories` | jsonb | - | - | - | YES | - |
| `retry_count` | integer | - | 32 | - | NO | 0 |
| `max_retries` | integer | - | 32 | - | NO | 3 |
| `parent_execution_id` | uuid | - | - | - | YES | - |
| `output_load_table` | character varying | 200 | - | - | YES | - |
| `output_row_count` | integer | - | 32 | - | YES | - |
| `initiated_by` | character varying | 100 | - | - | YES | - |
| `initiated_by_email` | character varying | 200 | - | - | YES | - |
| `cancelled_by` | character varying | 100 | - | - | YES | - |
| `cancelled_at` | timestamp without time zone | - | - | - | YES | - |
| `cancellation_reason` | text | - | - | - | YES | - |
| `created_at` | timestamp without time zone | - | - | - | NO | CURRENT_TIMESTAMP |
| `updated_at` | timestamp without time zone | - | - | - | NO | CURRENT_TIMESTAMP |

### Foreign Keys

| Column | References |
|--------|------------|
| `mapping_id` | `source_to_load_mappings.id` |
| `mapping_version_id` | `mapping_versions.id` |
| `project_id` | `projects.id` |
| `source_table_id` | `source_table_definitions.id` |
| `load_table_id` | `load_table_definitions.id` |
| `parent_execution_id` | `mapping_executions.id` |

### Indexes

- **mapping_executions_pkey**
  ```sql
  CREATE UNIQUE INDEX mapping_executions_pkey ON public.mapping_executions USING btree (id)
  ```

- **ix_mapping_executions_celery_task_id**
  ```sql
  CREATE INDEX ix_mapping_executions_celery_task_id ON public.mapping_executions USING btree (celery_task_id)
  ```

- **ix_mapping_executions_mapping_id**
  ```sql
  CREATE INDEX ix_mapping_executions_mapping_id ON public.mapping_executions USING btree (mapping_id)
  ```

- **ix_mapping_executions_project_id**
  ```sql
  CREATE INDEX ix_mapping_executions_project_id ON public.mapping_executions USING btree (project_id)
  ```

- **ix_mapping_executions_status**
  ```sql
  CREATE INDEX ix_mapping_executions_status ON public.mapping_executions USING btree (status)
  ```

- **ix_mapping_executions_batch_id**
  ```sql
  CREATE INDEX ix_mapping_executions_batch_id ON public.mapping_executions USING btree (batch_id)
  ```

- **idx_mapping_exec_project_status**
  ```sql
  CREATE INDEX idx_mapping_exec_project_status ON public.mapping_executions USING btree (project_id, status)
  ```

- **idx_mapping_exec_created_at**
  ```sql
  CREATE INDEX idx_mapping_exec_created_at ON public.mapping_executions USING btree (created_at)
  ```

- **idx_mapping_exec_started_at**
  ```sql
  CREATE INDEX idx_mapping_exec_started_at ON public.mapping_executions USING btree (started_at)
  ```

- **idx_mapping_exec_completed_at**
  ```sql
  CREATE INDEX idx_mapping_exec_completed_at ON public.mapping_executions USING btree (completed_at)
  ```

---

## mapping_tags

**Columns:** 9  
**Indexes:** 6  
**Foreign Keys:** 1  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `mapping_id` | uuid | - | - | - | NO | - |
| `tag_key` | character varying | 100 | - | - | NO | - |
| `tag_value` | character varying | 500 | - | - | YES | - |
| `tag_type` | character varying | 50 | - | - | NO | 'custom'::character varying |
| `reference_id` | uuid | - | - | - | YES | - |
| `reference_type` | character varying | 50 | - | - | YES | - |
| `created_by` | character varying | 100 | - | - | YES | - |
| `created_at` | timestamp without time zone | - | - | - | NO | now() |

### Foreign Keys

| Column | References |
|--------|------------|
| `mapping_id` | `source_to_load_mappings.id` |

### Indexes

- **mapping_tags_pkey**
  ```sql
  CREATE UNIQUE INDEX mapping_tags_pkey ON public.mapping_tags USING btree (id)
  ```

- **uq_mapping_tag**
  ```sql
  CREATE UNIQUE INDEX uq_mapping_tag ON public.mapping_tags USING btree (mapping_id, tag_key, tag_value)
  ```

- **ix_mapping_tag_mapping**
  ```sql
  CREATE INDEX ix_mapping_tag_mapping ON public.mapping_tags USING btree (mapping_id)
  ```

- **ix_mapping_tag_key**
  ```sql
  CREATE INDEX ix_mapping_tag_key ON public.mapping_tags USING btree (tag_key)
  ```

- **ix_mapping_tag_type**
  ```sql
  CREATE INDEX ix_mapping_tag_type ON public.mapping_tags USING btree (tag_type)
  ```

- **ix_mapping_tag_key_value**
  ```sql
  CREATE INDEX ix_mapping_tag_key_value ON public.mapping_tags USING btree (tag_key, tag_value)
  ```

---

## mapping_versions

**Columns:** 25  
**Indexes:** 5  
**Foreign Keys:** 1  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `mapping_id` | uuid | - | - | - | NO | - |
| `version_number` | integer | - | 32 | - | NO | - |
| `version_label` | character varying | 100 | - | - | YES | - |
| `version_description` | text | - | - | - | YES | - |
| `field_mappings_snapshot` | jsonb | - | - | - | NO | - |
| `transform_rules_snapshot` | jsonb | - | - | - | YES | - |
| `validation_rules_snapshot` | jsonb | - | - | - | YES | - |
| `mapping_config_snapshot` | jsonb | - | - | - | YES | - |
| `baseline_status` | character varying | 50 | - | - | NO | 'draft'::character varying |
| `baselined_at` | timestamp without time zone | - | - | - | YES | - |
| `baselined_by` | character varying | 100 | - | - | YES | - |
| `baseline_reason` | text | - | - | - | YES | - |
| `is_forced_baseline` | boolean | - | - | - | NO | false |
| `forced_baseline_approver` | character varying | 100 | - | - | YES | - |
| `changes_from_previous` | jsonb | - | - | - | YES | - |
| `change_summary` | text | - | - | - | YES | - |
| `breaking_changes` | boolean | - | - | - | NO | false |
| `mapped_field_count` | integer | - | 32 | - | NO | 0 |
| `total_field_count` | integer | - | 32 | - | NO | 0 |
| `mapping_percentage` | integer | - | 32 | - | NO | 0 |
| `is_latest` | boolean | - | - | - | NO | true |
| `created_by` | character varying | 100 | - | - | YES | - |
| `created_at` | timestamp without time zone | - | - | - | NO | now() |
| `updated_at` | timestamp without time zone | - | - | - | NO | now() |

### Foreign Keys

| Column | References |
|--------|------------|
| `mapping_id` | `source_to_load_mappings.id` |

### Indexes

- **mapping_versions_pkey**
  ```sql
  CREATE UNIQUE INDEX mapping_versions_pkey ON public.mapping_versions USING btree (id)
  ```

- **uq_mapping_version_number**
  ```sql
  CREATE UNIQUE INDEX uq_mapping_version_number ON public.mapping_versions USING btree (mapping_id, version_number)
  ```

- **ix_mapping_version_mapping**
  ```sql
  CREATE INDEX ix_mapping_version_mapping ON public.mapping_versions USING btree (mapping_id)
  ```

- **ix_mapping_version_status**
  ```sql
  CREATE INDEX ix_mapping_version_status ON public.mapping_versions USING btree (baseline_status)
  ```

- **ix_mapping_version_latest**
  ```sql
  CREATE INDEX ix_mapping_version_latest ON public.mapping_versions USING btree (mapping_id, is_latest)
  ```

---

## migrations

**Columns:** 1  
**Indexes:** 1  
**Foreign Keys:** 0  
**Row Count:** 58

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | character varying | 255 | - | - | NO | - |

### Indexes

- **migrations_pkey**
  ```sql
  CREATE UNIQUE INDEX migrations_pkey ON public.migrations USING btree (id)
  ```

---

## notification_preferences

**Columns:** 10  
**Indexes:** 3  
**Foreign Keys:** 1  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `user_id` | uuid | - | - | - | NO | - |
| `in_app_enabled` | boolean | - | - | - | NO | true |
| `email_enabled` | boolean | - | - | - | NO | false |
| `slack_enabled` | boolean | - | - | - | NO | false |
| `quiet_hours_start` | time without time zone | - | - | - | YES | - |
| `quiet_hours_end` | time without time zone | - | - | - | YES | - |
| `event_overrides` | jsonb | - | - | - | NO | '{}'::jsonb |
| `created_at` | timestamp with time zone | - | - | - | NO | now() |
| `updated_at` | timestamp with time zone | - | - | - | NO | now() |

### Foreign Keys

| Column | References |
|--------|------------|
| `user_id` | `users.id` |

### Indexes

- **notification_preferences_pkey**
  ```sql
  CREATE UNIQUE INDEX notification_preferences_pkey ON public.notification_preferences USING btree (id)
  ```

- **uq_notification_preferences_user_id**
  ```sql
  CREATE UNIQUE INDEX uq_notification_preferences_user_id ON public.notification_preferences USING btree (user_id)
  ```

- **ix_notification_preferences_user_id**
  ```sql
  CREATE INDEX ix_notification_preferences_user_id ON public.notification_preferences USING btree (user_id)
  ```

---

## notifications

**Columns:** 29  
**Indexes:** 9  
**Foreign Keys:** 6  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | - |
| `notification_type` | character varying | 50 | - | - | NO | - |
| `event_type` | character varying | 50 | - | - | NO | - |
| `project_id` | uuid | - | - | - | YES | - |
| `wave_id` | uuid | - | - | - | YES | - |
| `load_job_id` | uuid | - | - | - | YES | - |
| `reconciliation_id` | uuid | - | - | - | YES | - |
| `sign_off_id` | uuid | - | - | - | YES | - |
| `recipients` | jsonb | - | - | - | NO | - |
| `subject` | character varying | 500 | - | - | YES | - |
| `message` | text | - | - | - | NO | - |
| `status` | character varying | 20 | - | - | NO | 'PENDING'::character varying |
| `sent_at` | timestamp without time zone | - | - | - | YES | - |
| `error_message` | text | - | - | - | YES | - |
| `request_payload` | jsonb | - | - | - | YES | - |
| `response_payload` | jsonb | - | - | - | YES | - |
| `retry_count` | integer | - | 32 | - | NO | 0 |
| `max_retries` | integer | - | 32 | - | NO | 3 |
| `created_at` | timestamp without time zone | - | - | - | NO | now() |
| `created_by` | character varying | 100 | - | - | NO | 'system'::character varying |
| `is_read` | boolean | - | - | - | NO | false |
| `read_at` | timestamp with time zone | - | - | - | YES | - |
| `read_by` | character varying | 100 | - | - | YES | - |
| `priority` | character varying | 20 | - | - | NO | 'normal'::character varying |
| `action_url` | character varying | 500 | - | - | YES | - |
| `icon` | character varying | 50 | - | - | NO | 'info'::character varying |
| `title` | character varying | 200 | - | - | YES | - |
| `decision_id` | uuid | - | - | - | YES | - |
| `severity` | character varying | 20 | - | - | NO | 'info'::character varying |

### Foreign Keys

| Column | References |
|--------|------------|
| `project_id` | `projects.id` |
| `wave_id` | `waves.id` |
| `load_job_id` | `oracle_load_jobs.id` |
| `reconciliation_id` | `reconciliations.id` |
| `sign_off_id` | `workflow_sign_offs.id` |
| `decision_id` | `decisions.id` |

### Indexes

- **notifications_pkey**
  ```sql
  CREATE UNIQUE INDEX notifications_pkey ON public.notifications USING btree (id)
  ```

- **idx_notifications_notification_type**
  ```sql
  CREATE INDEX idx_notifications_notification_type ON public.notifications USING btree (notification_type)
  ```

- **idx_notifications_event_type**
  ```sql
  CREATE INDEX idx_notifications_event_type ON public.notifications USING btree (event_type)
  ```

- **idx_notifications_status**
  ```sql
  CREATE INDEX idx_notifications_status ON public.notifications USING btree (status)
  ```

- **idx_notifications_created_at**
  ```sql
  CREATE INDEX idx_notifications_created_at ON public.notifications USING btree (created_at)
  ```

- **idx_notifications_project_id**
  ```sql
  CREATE INDEX idx_notifications_project_id ON public.notifications USING btree (project_id)
  ```

- **idx_notifications_is_read**
  ```sql
  CREATE INDEX idx_notifications_is_read ON public.notifications USING btree (is_read) WHERE (is_read = false)
  ```

- **idx_notifications_priority**
  ```sql
  CREATE INDEX idx_notifications_priority ON public.notifications USING btree (priority)
  ```

- **idx_notifications_severity**
  ```sql
  CREATE INDEX idx_notifications_severity ON public.notifications USING btree (severity)
  ```

---

## operating_companies

**Columns:** 20  
**Indexes:** 10  
**Foreign Keys:** 2  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `project_id` | uuid | - | - | - | NO | - |
| `parent_opco_id` | uuid | - | - | - | YES | - |
| `opco_code` | character varying | 50 | - | - | NO | - |
| `opco_name` | character varying | 255 | - | - | NO | - |
| `short_name` | character varying | 100 | - | - | YES | - |
| `legal_entity_name` | character varying | 255 | - | - | YES | - |
| `country` | character varying | 100 | - | - | YES | - |
| `region` | character varying | 100 | - | - | YES | - |
| `currency` | character varying | 10 | - | - | YES | - |
| `level` | integer | - | 32 | - | NO | - |
| `path` | character varying | 500 | - | - | YES | - |
| `is_active` | boolean | - | - | - | NO | - |
| `business_unit` | character varying | 100 | - | - | YES | - |
| `ledger_name` | character varying | 100 | - | - | YES | - |
| `metadata` | json | - | - | - | YES | - |
| `id` | uuid | - | - | - | NO | - |
| `created_at` | timestamp with time zone | - | - | - | NO | now() |
| `updated_at` | timestamp with time zone | - | - | - | NO | now() |
| `created_by` | uuid | - | - | - | YES | - |
| `updated_by` | uuid | - | - | - | YES | - |

### Foreign Keys

| Column | References |
|--------|------------|
| `project_id` | `projects.id` |
| `parent_opco_id` | `operating_companies.id` |

### Indexes

- **operating_companies_pkey**
  ```sql
  CREATE UNIQUE INDEX operating_companies_pkey ON public.operating_companies USING btree (id)
  ```

- **uq_opco_code_per_project**
  ```sql
  CREATE UNIQUE INDEX uq_opco_code_per_project ON public.operating_companies USING btree (project_id, opco_code)
  ```

- **ix_operating_companies_parent_opco_id**
  ```sql
  CREATE INDEX ix_operating_companies_parent_opco_id ON public.operating_companies USING btree (parent_opco_id)
  ```

- **ix_operating_companies_updated_at**
  ```sql
  CREATE INDEX ix_operating_companies_updated_at ON public.operating_companies USING btree (updated_at)
  ```

- **ix_operating_companies_project_id**
  ```sql
  CREATE INDEX ix_operating_companies_project_id ON public.operating_companies USING btree (project_id)
  ```

- **ix_operating_companies_created_at**
  ```sql
  CREATE INDEX ix_operating_companies_created_at ON public.operating_companies USING btree (created_at)
  ```

- **idx_operating_companies_level**
  ```sql
  CREATE INDEX idx_operating_companies_level ON public.operating_companies USING btree (level)
  ```

- **ix_operating_companies_created_by**
  ```sql
  CREATE INDEX ix_operating_companies_created_by ON public.operating_companies USING btree (created_by)
  ```

- **ix_operating_companies_updated_by**
  ```sql
  CREATE INDEX ix_operating_companies_updated_by ON public.operating_companies USING btree (updated_by)
  ```

- **idx_operating_companies_active**
  ```sql
  CREATE INDEX idx_operating_companies_active ON public.operating_companies USING btree (is_active)
  ```

---

## oracle_api_configs

**Columns:** 45  
**Indexes:** 8  
**Foreign Keys:** 1  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `config_name` | character varying | 200 | - | - | NO | - |
| `oracle_cloud_version` | character varying | 50 | - | - | NO | - |
| `rest_api_version` | character varying | 50 | - | - | NO | - |
| `instance_url` | character varying | 500 | - | - | NO | - |
| `environment` | character varying | 50 | - | - | NO | - |
| `pod_name` | character varying | 100 | - | - | YES | - |
| `auth_type` | character varying | 50 | - | - | NO | - |
| `auth_url` | character varying | 500 | - | - | YES | - |
| `client_id` | character varying | 200 | - | - | YES | - |
| `client_secret_encrypted` | character varying | 500 | - | - | YES | - |
| `username` | character varying | 200 | - | - | YES | - |
| `password_encrypted` | character varying | 500 | - | - | YES | - |
| `scope` | character varying | 200 | - | - | YES | - |
| `token_expiry_seconds` | integer | - | 32 | - | YES | 3600 |
| `entity_type` | character varying | 100 | - | - | NO | - |
| `sub_entity_type` | character varying | 100 | - | - | YES | - |
| `api_base_path` | character varying | 500 | - | - | YES | - |
| `api_version_path` | character varying | 100 | - | - | YES | - |
| `api_entity_path` | character varying | 200 | - | - | YES | - |
| `http_method` | character varying | 10 | - | - | NO | 'POST'::character varying |
| `content_type` | character varying | 100 | - | - | YES | 'application/json'::character varying |
| `accept_header` | character varying | 100 | - | - | YES | 'application/json'::character varying |
| `supports_batch` | boolean | - | - | - | YES | false |
| `max_batch_size` | integer | - | 32 | - | YES | 100 |
| `supports_pagination` | boolean | - | - | - | YES | true |
| `page_size` | integer | - | 32 | - | YES | 50 |
| `supports_merge` | boolean | - | - | - | YES | false |
| `supports_delete` | boolean | - | - | - | YES | false |
| `requires_finder` | boolean | - | - | - | YES | false |
| `finder_name` | character varying | 100 | - | - | YES | - |
| `max_retries` | integer | - | 32 | - | YES | 3 |
| `retry_delay_seconds` | integer | - | 32 | - | YES | 5 |
| `timeout_seconds` | integer | - | 32 | - | YES | 120 |
| `api_documentation_url` | character varying | 500 | - | - | YES | - |
| `api_release_notes_url` | character varying | 500 | - | - | YES | - |
| `last_tested_at` | timestamp without time zone | - | - | - | YES | - |
| `last_test_status` | character varying | 50 | - | - | YES | - |
| `last_test_message` | text | - | - | - | YES | - |
| `is_active` | boolean | - | - | - | YES | true |
| `created_at` | timestamp without time zone | - | - | - | NO | now() |
| `created_by` | character varying | 100 | - | - | NO | - |
| `updated_at` | timestamp without time zone | - | - | - | NO | now() |
| `updated_by` | character varying | 100 | - | - | NO | - |
| `project_id` | uuid | - | - | - | YES | - |

### Foreign Keys

| Column | References |
|--------|------------|
| `project_id` | `projects.id` |

### Indexes

- **oracle_api_configs_pkey**
  ```sql
  CREATE UNIQUE INDEX oracle_api_configs_pkey ON public.oracle_api_configs USING btree (id)
  ```

- **uq_oracle_config_entity_env_version**
  ```sql
  CREATE UNIQUE INDEX uq_oracle_config_entity_env_version ON public.oracle_api_configs USING btree (entity_type, environment, oracle_cloud_version, rest_api_version)
  ```

- **idx_oracle_configs_entity**
  ```sql
  CREATE INDEX idx_oracle_configs_entity ON public.oracle_api_configs USING btree (entity_type)
  ```

- **idx_oracle_configs_environment**
  ```sql
  CREATE INDEX idx_oracle_configs_environment ON public.oracle_api_configs USING btree (environment)
  ```

- **idx_oracle_configs_active**
  ```sql
  CREATE INDEX idx_oracle_configs_active ON public.oracle_api_configs USING btree (is_active)
  ```

- **idx_oracle_configs_cloud_version**
  ```sql
  CREATE INDEX idx_oracle_configs_cloud_version ON public.oracle_api_configs USING btree (oracle_cloud_version)
  ```

- **idx_oracle_configs_api_version**
  ```sql
  CREATE INDEX idx_oracle_configs_api_version ON public.oracle_api_configs USING btree (rest_api_version)
  ```

- **ix_oracle_api_configs_project_id**
  ```sql
  CREATE INDEX ix_oracle_api_configs_project_id ON public.oracle_api_configs USING btree (project_id)
  ```

---

## oracle_fusion_endpoint_templates

**Columns:** 15  
**Indexes:** 3  
**Foreign Keys:** 1  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `schema_id` | uuid | - | - | - | NO | - |
| `endpoint_code` | character varying | 100 | - | - | NO | - |
| `suggested_field_mappings` | jsonb | - | - | - | NO | - |
| `suggested_response_mapping` | jsonb | - | - | - | YES | - |
| `required_source_fields` | jsonb | - | - | - | YES | - |
| `optional_source_fields` | jsonb | - | - | - | YES | - |
| `template_request_payload` | jsonb | - | - | - | YES | - |
| `validation_rules` | jsonb | - | - | - | YES | - |
| `implementation_notes` | text | - | - | - | YES | - |
| `common_issues` | text | - | - | - | YES | - |
| `is_recommended` | boolean | - | - | - | NO | true |
| `confidence_score` | numeric | - | - | - | YES | - |
| `generated_at` | timestamp without time zone | - | - | - | NO | now() |
| `generated_by` | character varying | 100 | - | - | NO | 'system'::character varying |

### Foreign Keys

| Column | References |
|--------|------------|
| `schema_id` | `oracle_fusion_schemas.id` |

### Indexes

- **oracle_fusion_endpoint_templates_pkey**
  ```sql
  CREATE UNIQUE INDEX oracle_fusion_endpoint_templates_pkey ON public.oracle_fusion_endpoint_templates USING btree (id)
  ```

- **idx_oracle_fusion_templates_schema**
  ```sql
  CREATE INDEX idx_oracle_fusion_templates_schema ON public.oracle_fusion_endpoint_templates USING btree (schema_id)
  ```

- **idx_oracle_fusion_templates_endpoint**
  ```sql
  CREATE INDEX idx_oracle_fusion_templates_endpoint ON public.oracle_fusion_endpoint_templates USING btree (endpoint_code)
  ```

---

## oracle_fusion_endpoint_tests

**Columns:** 22  
**Indexes:** 3  
**Foreign Keys:** 1  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `endpoint_id` | uuid | - | - | - | YES | - |
| `endpoint_code` | character varying | 100 | - | - | NO | - |
| `test_type` | character varying | 50 | - | - | NO | - |
| `test_environment` | character varying | 50 | - | - | YES | - |
| `test_payload` | jsonb | - | - | - | NO | - |
| `test_headers` | jsonb | - | - | - | YES | - |
| `executed_at` | timestamp without time zone | - | - | - | YES | - |
| `execution_duration_ms` | integer | - | 32 | - | YES | - |
| `test_status` | character varying | 50 | - | - | NO | - |
| `http_status_code` | integer | - | 32 | - | YES | - |
| `response_body` | jsonb | - | - | - | YES | - |
| `response_headers` | jsonb | - | - | - | YES | - |
| `validations_passed` | jsonb | - | - | - | YES | - |
| `validations_failed` | jsonb | - | - | - | YES | - |
| `error_details` | text | - | - | - | YES | - |
| `oracle_ids_captured` | jsonb | - | - | - | YES | - |
| `rollback_required` | boolean | - | - | - | NO | false |
| `rollback_completed` | boolean | - | - | - | NO | false |
| `rollback_details` | jsonb | - | - | - | YES | - |
| `initiated_by` | character varying | 100 | - | - | YES | - |
| `created_at` | timestamp without time zone | - | - | - | NO | now() |

### Foreign Keys

| Column | References |
|--------|------------|
| `endpoint_id` | `oracle_fusion_endpoints.id` |

### Indexes

- **oracle_fusion_endpoint_tests_pkey**
  ```sql
  CREATE UNIQUE INDEX oracle_fusion_endpoint_tests_pkey ON public.oracle_fusion_endpoint_tests USING btree (id)
  ```

- **idx_oracle_fusion_tests_endpoint**
  ```sql
  CREATE INDEX idx_oracle_fusion_tests_endpoint ON public.oracle_fusion_endpoint_tests USING btree (endpoint_id)
  ```

- **idx_oracle_fusion_tests_status**
  ```sql
  CREATE INDEX idx_oracle_fusion_tests_status ON public.oracle_fusion_endpoint_tests USING btree (test_status)
  ```

---

## oracle_fusion_endpoints

**Columns:** 45  
**Indexes:** 8  
**Foreign Keys:** 8  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `endpoint_code` | character varying | 100 | - | - | NO | - |
| `endpoint_name` | character varying | 200 | - | - | NO | - |
| `description` | text | - | - | - | YES | - |
| `erp_system_id` | uuid | - | - | - | YES | - |
| `erp_module_id` | uuid | - | - | - | YES | - |
| `entity_type_id` | uuid | - | - | - | YES | - |
| `entity_sub_type_id` | uuid | - | - | - | YES | - |
| `protocol` | character varying | 10 | - | - | NO | - |
| `rest_endpoint_url` | character varying | 500 | - | - | YES | - |
| `rest_method` | character varying | 10 | - | - | YES | - |
| `rest_parent_endpoint_id` | uuid | - | - | - | YES | - |
| `rest_parent_id_field` | character varying | 100 | - | - | YES | - |
| `soap_service_url` | character varying | 500 | - | - | YES | - |
| `soap_operation` | character varying | 200 | - | - | YES | - |
| `soap_namespace` | character varying | 500 | - | - | YES | - |
| `request_payload_template` | jsonb | - | - | - | YES | - |
| `request_headers` | jsonb | - | - | - | YES | - |
| `response_id_field` | character varying | 100 | - | - | YES | - |
| `response_mapping` | jsonb | - | - | - | YES | - |
| `clientdata_table_name` | character varying | 200 | - | - | NO | - |
| `clientdata_schema_name` | character varying | 100 | - | - | NO | 'public'::character varying |
| `field_mapping_version` | character varying | 10 | - | - | NO | 'v1'::character varying |
| `field_mappings` | jsonb | - | - | - | NO | - |
| `reference_data_joins` | jsonb | - | - | - | YES | - |
| `batch_size` | integer | - | 32 | - | NO | 100 |
| `max_parallel_threads` | integer | - | 32 | - | NO | 5 |
| `retry_count` | integer | - | 32 | - | NO | 3 |
| `retry_delay_seconds` | integer | - | 32 | - | NO | 5 |
| `timeout_seconds` | integer | - | 32 | - | NO | 300 |
| `depends_on_endpoint_id` | uuid | - | - | - | YES | - |
| `dependency_type` | character varying | 50 | - | - | YES | - |
| `dependency_field_mapping` | jsonb | - | - | - | YES | - |
| `load_sequence` | integer | - | 32 | - | YES | - |
| `pre_load_validation_rules` | jsonb | - | - | - | YES | - |
| `post_load_validation_rules` | jsonb | - | - | - | YES | - |
| `is_active` | boolean | - | - | - | NO | true |
| `is_test_mode` | boolean | - | - | - | NO | false |
| `created_by` | character varying | 100 | - | - | YES | - |
| `created_at` | timestamp without time zone | - | - | - | NO | now() |
| `updated_at` | timestamp without time zone | - | - | - | NO | now() |
| `project_id` | uuid | - | - | - | YES | - |
| `discovery_run_id` | uuid | - | - | - | YES | - |
| `discovered_at` | timestamp without time zone | - | - | - | YES | - |
| `is_discovered` | boolean | - | - | - | NO | false |

### Foreign Keys

| Column | References |
|--------|------------|
| `erp_system_id` | `erp_systems.id` |
| `erp_module_id` | `erp_modules.id` |
| `entity_type_id` | `entity_types.id` |
| `entity_sub_type_id` | `entity_types.id` |
| `rest_parent_endpoint_id` | `oracle_fusion_endpoints.id` |
| `depends_on_endpoint_id` | `oracle_fusion_endpoints.id` |
| `project_id` | `projects.id` |
| `discovery_run_id` | `discovery_runs.id` |

### Indexes

- **oracle_fusion_endpoints_pkey**
  ```sql
  CREATE UNIQUE INDEX oracle_fusion_endpoints_pkey ON public.oracle_fusion_endpoints USING btree (id)
  ```

- **oracle_fusion_endpoints_endpoint_code_key**
  ```sql
  CREATE UNIQUE INDEX oracle_fusion_endpoints_endpoint_code_key ON public.oracle_fusion_endpoints USING btree (endpoint_code)
  ```

- **idx_oracle_fusion_endpoints_code**
  ```sql
  CREATE INDEX idx_oracle_fusion_endpoints_code ON public.oracle_fusion_endpoints USING btree (endpoint_code)
  ```

- **idx_oracle_fusion_endpoints_entity**
  ```sql
  CREATE INDEX idx_oracle_fusion_endpoints_entity ON public.oracle_fusion_endpoints USING btree (entity_type_id)
  ```

- **idx_oracle_fusion_endpoints_protocol**
  ```sql
  CREATE INDEX idx_oracle_fusion_endpoints_protocol ON public.oracle_fusion_endpoints USING btree (protocol)
  ```

- **idx_oracle_fusion_endpoints_active**
  ```sql
  CREATE INDEX idx_oracle_fusion_endpoints_active ON public.oracle_fusion_endpoints USING btree (is_active)
  ```

- **ix_oracle_fusion_endpoints_project_id**
  ```sql
  CREATE INDEX ix_oracle_fusion_endpoints_project_id ON public.oracle_fusion_endpoints USING btree (project_id)
  ```

- **ix_oracle_fusion_endpoints_project_entity**
  ```sql
  CREATE INDEX ix_oracle_fusion_endpoints_project_entity ON public.oracle_fusion_endpoints USING btree (project_id, entity_type_id)
  ```

---

## oracle_fusion_load_details

**Columns:** 19  
**Indexes:** 3  
**Foreign Keys:** 2  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `execution_id` | uuid | - | - | - | NO | - |
| `endpoint_id` | uuid | - | - | - | NO | - |
| `source_record_id` | character varying | 200 | - | - | YES | - |
| `source_row_number` | integer | - | 32 | - | YES | - |
| `request_payload` | jsonb | - | - | - | YES | - |
| `request_headers` | jsonb | - | - | - | YES | - |
| `response_status_code` | integer | - | 32 | - | YES | - |
| `response_body` | jsonb | - | - | - | YES | - |
| `response_headers` | jsonb | - | - | - | YES | - |
| `oracle_ids_captured` | jsonb | - | - | - | YES | - |
| `load_status` | character varying | 50 | - | - | NO | - |
| `error_message` | text | - | - | - | YES | - |
| `error_code` | character varying | 100 | - | - | YES | - |
| `retry_count` | integer | - | 32 | - | NO | 0 |
| `last_retry_at` | timestamp without time zone | - | - | - | YES | - |
| `processing_time_ms` | integer | - | 32 | - | YES | - |
| `created_at` | timestamp without time zone | - | - | - | NO | now() |
| `updated_at` | timestamp without time zone | - | - | - | NO | now() |

### Foreign Keys

| Column | References |
|--------|------------|
| `execution_id` | `oracle_fusion_load_executions.id` |
| `endpoint_id` | `oracle_fusion_endpoints.id` |

### Indexes

- **oracle_fusion_load_details_pkey**
  ```sql
  CREATE UNIQUE INDEX oracle_fusion_load_details_pkey ON public.oracle_fusion_load_details USING btree (id)
  ```

- **idx_oracle_fusion_details_execution**
  ```sql
  CREATE INDEX idx_oracle_fusion_details_execution ON public.oracle_fusion_load_details USING btree (execution_id)
  ```

- **idx_oracle_fusion_details_status**
  ```sql
  CREATE INDEX idx_oracle_fusion_details_status ON public.oracle_fusion_load_details USING btree (load_status)
  ```

---

## oracle_fusion_load_executions

**Columns:** 28  
**Indexes:** 4  
**Foreign Keys:** 5  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `endpoint_id` | uuid | - | - | - | NO | - |
| `dataset_version_id` | uuid | - | - | - | YES | - |
| `load_file_id` | uuid | - | - | - | YES | - |
| `project_id` | uuid | - | - | - | YES | - |
| `batch_id` | uuid | - | - | - | YES | - |
| `execution_mode` | character varying | 50 | - | - | NO | 'serial'::character varying |
| `thread_count` | integer | - | 32 | - | NO | 1 |
| `oracle_environment` | character varying | 50 | - | - | YES | - |
| `oracle_pod_url` | character varying | 500 | - | - | YES | - |
| `oracle_username` | character varying | 200 | - | - | YES | - |
| `status` | character varying | 50 | - | - | NO | 'pending'::character varying |
| `total_records` | integer | - | 32 | - | YES | - |
| `records_processed` | integer | - | 32 | - | NO | 0 |
| `records_succeeded` | integer | - | 32 | - | NO | 0 |
| `records_failed` | integer | - | 32 | - | NO | 0 |
| `records_skipped` | integer | - | 32 | - | NO | 0 |
| `started_at` | timestamp without time zone | - | - | - | YES | - |
| `completed_at` | timestamp without time zone | - | - | - | YES | - |
| `duration_seconds` | integer | - | 32 | - | YES | - |
| `oracle_job_ids` | jsonb | - | - | - | YES | - |
| `success_details` | jsonb | - | - | - | YES | - |
| `error_summary` | jsonb | - | - | - | YES | - |
| `celery_task_id` | character varying | 255 | - | - | YES | - |
| `celery_worker_name` | character varying | 200 | - | - | YES | - |
| `initiated_by` | character varying | 100 | - | - | YES | - |
| `created_at` | timestamp without time zone | - | - | - | NO | now() |
| `updated_at` | timestamp without time zone | - | - | - | NO | now() |

### Foreign Keys

| Column | References |
|--------|------------|
| `endpoint_id` | `oracle_fusion_endpoints.id` |
| `dataset_version_id` | `dataset_versions.id` |
| `load_file_id` | `files.id` |
| `project_id` | `projects.id` |
| `batch_id` | `batches.id` |

### Indexes

- **oracle_fusion_load_executions_pkey**
  ```sql
  CREATE UNIQUE INDEX oracle_fusion_load_executions_pkey ON public.oracle_fusion_load_executions USING btree (id)
  ```

- **idx_oracle_fusion_executions_endpoint**
  ```sql
  CREATE INDEX idx_oracle_fusion_executions_endpoint ON public.oracle_fusion_load_executions USING btree (endpoint_id)
  ```

- **idx_oracle_fusion_executions_status**
  ```sql
  CREATE INDEX idx_oracle_fusion_executions_status ON public.oracle_fusion_load_executions USING btree (status)
  ```

- **idx_oracle_fusion_executions_project**
  ```sql
  CREATE INDEX idx_oracle_fusion_executions_project ON public.oracle_fusion_load_executions USING btree (project_id)
  ```

---

## oracle_fusion_reference_data

**Columns:** 21  
**Indexes:** 4  
**Foreign Keys:** 2  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `endpoint_code` | character varying | 100 | - | - | NO | - |
| `entity_type` | character varying | 100 | - | - | NO | - |
| `source_record_id` | character varying | 200 | - | - | NO | - |
| `source_system_code` | character varying | 100 | - | - | YES | - |
| `oracle_party_id` | character varying | 200 | - | - | YES | - |
| `oracle_supplier_id` | character varying | 200 | - | - | YES | - |
| `oracle_customer_id` | character varying | 200 | - | - | YES | - |
| `oracle_site_id` | character varying | 200 | - | - | YES | - |
| `oracle_address_id` | character varying | 200 | - | - | YES | - |
| `oracle_contact_id` | character varying | 200 | - | - | YES | - |
| `oracle_bank_account_id` | character varying | 200 | - | - | YES | - |
| `oracle_party_name` | character varying | 500 | - | - | YES | - |
| `oracle_party_number` | character varying | 200 | - | - | YES | - |
| `oracle_account_number` | character varying | 200 | - | - | YES | - |
| `oracle_all_ids` | jsonb | - | - | - | YES | - |
| `project_id` | uuid | - | - | - | YES | - |
| `load_execution_id` | uuid | - | - | - | YES | - |
| `is_active` | boolean | - | - | - | NO | true |
| `created_at` | timestamp without time zone | - | - | - | NO | now() |
| `updated_at` | timestamp without time zone | - | - | - | NO | now() |

### Foreign Keys

| Column | References |
|--------|------------|
| `project_id` | `projects.id` |
| `load_execution_id` | `oracle_fusion_load_executions.id` |

### Indexes

- **oracle_fusion_reference_data_pkey**
  ```sql
  CREATE UNIQUE INDEX oracle_fusion_reference_data_pkey ON public.oracle_fusion_reference_data USING btree (id)
  ```

- **idx_oracle_fusion_refdata_endpoint**
  ```sql
  CREATE INDEX idx_oracle_fusion_refdata_endpoint ON public.oracle_fusion_reference_data USING btree (endpoint_code)
  ```

- **idx_oracle_fusion_refdata_entity**
  ```sql
  CREATE INDEX idx_oracle_fusion_refdata_entity ON public.oracle_fusion_reference_data USING btree (entity_type)
  ```

- **idx_oracle_fusion_refdata_source**
  ```sql
  CREATE INDEX idx_oracle_fusion_refdata_source ON public.oracle_fusion_reference_data USING btree (source_record_id)
  ```

---

## oracle_fusion_schemas

**Columns:** 23  
**Indexes:** 4  
**Foreign Keys:** 1  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `endpoint_code` | character varying | 100 | - | - | NO | - |
| `endpoint_url` | character varying | 500 | - | - | NO | - |
| `protocol` | character varying | 10 | - | - | NO | - |
| `oracle_environment` | character varying | 50 | - | - | YES | - |
| `oracle_pod_url` | character varying | 500 | - | - | YES | - |
| `extraction_method` | character varying | 50 | - | - | YES | - |
| `raw_schema` | jsonb | - | - | - | NO | - |
| `fields` | jsonb | - | - | - | NO | - |
| `required_fields` | jsonb | - | - | - | YES | - |
| `optional_fields` | jsonb | - | - | - | YES | - |
| `nested_structures` | jsonb | - | - | - | YES | - |
| `sample_request_payload` | jsonb | - | - | - | YES | - |
| `sample_response_payload` | jsonb | - | - | - | YES | - |
| `extraction_timestamp` | timestamp without time zone | - | - | - | NO | now() |
| `extraction_success` | boolean | - | - | - | NO | true |
| `extraction_error` | text | - | - | - | YES | - |
| `schema_version` | character varying | 50 | - | - | YES | - |
| `is_latest` | boolean | - | - | - | NO | true |
| `created_by` | character varying | 100 | - | - | YES | - |
| `created_at` | timestamp without time zone | - | - | - | NO | now() |
| `updated_at` | timestamp without time zone | - | - | - | NO | now() |
| `discovery_run_id` | uuid | - | - | - | YES | - |

### Foreign Keys

| Column | References |
|--------|------------|
| `discovery_run_id` | `discovery_runs.id` |

### Indexes

- **oracle_fusion_schemas_pkey**
  ```sql
  CREATE UNIQUE INDEX oracle_fusion_schemas_pkey ON public.oracle_fusion_schemas USING btree (id)
  ```

- **idx_oracle_fusion_schemas_endpoint**
  ```sql
  CREATE INDEX idx_oracle_fusion_schemas_endpoint ON public.oracle_fusion_schemas USING btree (endpoint_code)
  ```

- **idx_oracle_fusion_schemas_protocol**
  ```sql
  CREATE INDEX idx_oracle_fusion_schemas_protocol ON public.oracle_fusion_schemas USING btree (protocol)
  ```

- **idx_oracle_fusion_schemas_latest**
  ```sql
  CREATE INDEX idx_oracle_fusion_schemas_latest ON public.oracle_fusion_schemas USING btree (is_latest)
  ```

---

## oracle_fusion_validation_issues

**Columns:** 24  
**Indexes:** 3  
**Foreign Keys:** 1  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `endpoint_id` | uuid | - | - | - | YES | - |
| `endpoint_code` | character varying | 100 | - | - | NO | - |
| `validation_type` | character varying | 50 | - | - | NO | - |
| `severity` | character varying | 20 | - | - | NO | - |
| `issue_category` | character varying | 50 | - | - | YES | - |
| `issue_description` | text | - | - | - | NO | - |
| `field_name` | character varying | 200 | - | - | YES | - |
| `expected_value` | text | - | - | - | YES | - |
| `actual_value` | text | - | - | - | YES | - |
| `clientdata_table_name` | character varying | 200 | - | - | YES | - |
| `source_field_name` | character varying | 200 | - | - | YES | - |
| `suggested_fix` | text | - | - | - | YES | - |
| `auto_fixable` | boolean | - | - | - | NO | false |
| `test_payload` | jsonb | - | - | - | YES | - |
| `test_response` | jsonb | - | - | - | YES | - |
| `error_message` | text | - | - | - | YES | - |
| `issue_status` | character varying | 50 | - | - | NO | 'open'::character varying |
| `resolved_at` | timestamp without time zone | - | - | - | YES | - |
| `resolved_by` | character varying | 100 | - | - | YES | - |
| `resolution_notes` | text | - | - | - | YES | - |
| `detected_at` | timestamp without time zone | - | - | - | NO | now() |
| `detected_by` | character varying | 100 | - | - | YES | - |
| `last_checked_at` | timestamp without time zone | - | - | - | YES | - |

### Foreign Keys

| Column | References |
|--------|------------|
| `endpoint_id` | `oracle_fusion_endpoints.id` |

### Indexes

- **oracle_fusion_validation_issues_pkey**
  ```sql
  CREATE UNIQUE INDEX oracle_fusion_validation_issues_pkey ON public.oracle_fusion_validation_issues USING btree (id)
  ```

- **idx_oracle_fusion_validation_endpoint**
  ```sql
  CREATE INDEX idx_oracle_fusion_validation_endpoint ON public.oracle_fusion_validation_issues USING btree (endpoint_id)
  ```

- **idx_oracle_fusion_validation_status**
  ```sql
  CREATE INDEX idx_oracle_fusion_validation_status ON public.oracle_fusion_validation_issues USING btree (issue_status)
  ```

---

## oracle_load_jobs

**Columns:** 27  
**Indexes:** 8  
**Foreign Keys:** 3  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `job_name` | character varying | 200 | - | - | YES | - |
| `project_id` | uuid | - | - | - | YES | - |
| `wave_id` | uuid | - | - | - | YES | - |
| `dataset_id` | uuid | - | - | - | YES | - |
| `oracle_api_config_id` | uuid | - | - | - | NO | - |
| `oracle_template_id` | uuid | - | - | - | YES | - |
| `job_type` | character varying | 50 | - | - | YES | - |
| `load_mode` | character varying | 50 | - | - | YES | - |
| `batch_number` | integer | - | 32 | - | YES | - |
| `payload_json` | jsonb | - | - | - | YES | - |
| `payload_size_kb` | integer | - | 32 | - | YES | - |
| `record_count` | integer | - | 32 | - | YES | - |
| `status` | character varying | 50 | - | - | YES | - |
| `submitted_at` | timestamp without time zone | - | - | - | YES | - |
| `submitted_by` | character varying | 100 | - | - | YES | - |
| `completed_at` | timestamp without time zone | - | - | - | YES | - |
| `oracle_job_id` | character varying | 200 | - | - | YES | - |
| `oracle_request_id` | character varying | 200 | - | - | YES | - |
| `oracle_response` | jsonb | - | - | - | YES | - |
| `records_submitted` | integer | - | 32 | - | YES | - |
| `records_loaded` | integer | - | 32 | - | YES | - |
| `records_failed` | integer | - | 32 | - | YES | - |
| `error_count` | integer | - | 32 | - | YES | - |
| `error_details` | jsonb | - | - | - | YES | - |
| `created_at` | timestamp without time zone | - | - | - | NO | now() |
| `created_by` | character varying | 100 | - | - | NO | - |

### Foreign Keys

| Column | References |
|--------|------------|
| `project_id` | `projects.id` |
| `wave_id` | `waves.id` |
| `dataset_id` | `datasets.id` |

### Indexes

- **oracle_load_jobs_pkey**
  ```sql
  CREATE UNIQUE INDEX oracle_load_jobs_pkey ON public.oracle_load_jobs USING btree (id)
  ```

- **idx_oracle_jobs_project**
  ```sql
  CREATE INDEX idx_oracle_jobs_project ON public.oracle_load_jobs USING btree (project_id)
  ```

- **idx_oracle_jobs_wave**
  ```sql
  CREATE INDEX idx_oracle_jobs_wave ON public.oracle_load_jobs USING btree (wave_id)
  ```

- **idx_oracle_jobs_dataset**
  ```sql
  CREATE INDEX idx_oracle_jobs_dataset ON public.oracle_load_jobs USING btree (dataset_id)
  ```

- **idx_oracle_jobs_config**
  ```sql
  CREATE INDEX idx_oracle_jobs_config ON public.oracle_load_jobs USING btree (oracle_api_config_id)
  ```

- **idx_oracle_jobs_status**
  ```sql
  CREATE INDEX idx_oracle_jobs_status ON public.oracle_load_jobs USING btree (status)
  ```

- **idx_oracle_jobs_submitted_at**
  ```sql
  CREATE INDEX idx_oracle_jobs_submitted_at ON public.oracle_load_jobs USING btree (submitted_at)
  ```

- **idx_oracle_jobs_oracle_job_id**
  ```sql
  CREATE INDEX idx_oracle_jobs_oracle_job_id ON public.oracle_load_jobs USING btree (oracle_job_id)
  ```

---

## oracle_load_results

**Columns:** 14  
**Indexes:** 6  
**Foreign Keys:** 1  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `load_job_id` | uuid | - | - | - | NO | - |
| `source_row_number` | integer | - | 32 | - | YES | - |
| `source_record_id` | character varying | 200 | - | - | YES | - |
| `entity_type` | character varying | 100 | - | - | YES | - |
| `oracle_object_id` | character varying | 200 | - | - | YES | - |
| `oracle_object_number` | character varying | 200 | - | - | YES | - |
| `load_status` | character varying | 50 | - | - | YES | - |
| `error_message` | text | - | - | - | YES | - |
| `error_code` | character varying | 50 | - | - | YES | - |
| `reconciled` | boolean | - | - | - | YES | false |
| `reconciled_at` | timestamp without time zone | - | - | - | YES | - |
| `reconciled_by` | character varying | 100 | - | - | YES | - |
| `created_at` | timestamp without time zone | - | - | - | NO | now() |

### Foreign Keys

| Column | References |
|--------|------------|
| `load_job_id` | `oracle_load_jobs.id` |

### Indexes

- **oracle_load_results_pkey**
  ```sql
  CREATE UNIQUE INDEX oracle_load_results_pkey ON public.oracle_load_results USING btree (id)
  ```

- **idx_oracle_results_job**
  ```sql
  CREATE INDEX idx_oracle_results_job ON public.oracle_load_results USING btree (load_job_id)
  ```

- **idx_oracle_results_status**
  ```sql
  CREATE INDEX idx_oracle_results_status ON public.oracle_load_results USING btree (load_status)
  ```

- **idx_oracle_results_source_row**
  ```sql
  CREATE INDEX idx_oracle_results_source_row ON public.oracle_load_results USING btree (source_row_number)
  ```

- **idx_oracle_results_oracle_id**
  ```sql
  CREATE INDEX idx_oracle_results_oracle_id ON public.oracle_load_results USING btree (oracle_object_id)
  ```

- **idx_oracle_results_reconciled**
  ```sql
  CREATE INDEX idx_oracle_results_reconciled ON public.oracle_load_results USING btree (reconciled)
  ```

---

## oracle_payload_templates

**Columns:** 28  
**Indexes:** 6  
**Foreign Keys:** 1  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `template_name` | character varying | 200 | - | - | NO | - |
| `oracle_api_config_id` | uuid | - | - | - | NO | - |
| `oracle_cloud_version` | character varying | 50 | - | - | NO | - |
| `rest_api_version` | character varying | 50 | - | - | NO | - |
| `entity_type` | character varying | 100 | - | - | NO | - |
| `sub_entity_type` | character varying | 100 | - | - | YES | - |
| `payload_template` | jsonb | - | - | - | NO | - |
| `sample_payload` | jsonb | - | - | - | YES | - |
| `field_mappings` | jsonb | - | - | - | NO | - |
| `required_fields` | ARRAY | - | - | - | NO | - |
| `optional_fields` | ARRAY | - | - | - | YES | - |
| `conditional_fields` | jsonb | - | - | - | YES | - |
| `default_values` | jsonb | - | - | - | YES | - |
| `field_max_lengths` | jsonb | - | - | - | YES | - |
| `field_data_types` | jsonb | - | - | - | YES | - |
| `value_set_validations` | jsonb | - | - | - | YES | - |
| `min_api_version` | character varying | 50 | - | - | YES | - |
| `max_api_version` | character varying | 50 | - | - | YES | - |
| `deprecated_fields` | ARRAY | - | - | - | YES | - |
| `new_fields_in_version` | jsonb | - | - | - | YES | - |
| `description` | text | - | - | - | YES | - |
| `documentation_url` | character varying | 500 | - | - | YES | - |
| `is_active` | boolean | - | - | - | YES | true |
| `created_at` | timestamp without time zone | - | - | - | NO | now() |
| `created_by` | character varying | 100 | - | - | NO | - |
| `updated_at` | timestamp without time zone | - | - | - | NO | now() |
| `updated_by` | character varying | 100 | - | - | NO | - |

### Foreign Keys

| Column | References |
|--------|------------|
| `oracle_api_config_id` | `oracle_api_configs.id` |

### Indexes

- **oracle_payload_templates_pkey**
  ```sql
  CREATE UNIQUE INDEX oracle_payload_templates_pkey ON public.oracle_payload_templates USING btree (id)
  ```

- **uq_template_entity_version_name**
  ```sql
  CREATE UNIQUE INDEX uq_template_entity_version_name ON public.oracle_payload_templates USING btree (entity_type, oracle_cloud_version, rest_api_version, template_name)
  ```

- **idx_oracle_templates_entity**
  ```sql
  CREATE INDEX idx_oracle_templates_entity ON public.oracle_payload_templates USING btree (entity_type)
  ```

- **idx_oracle_templates_config**
  ```sql
  CREATE INDEX idx_oracle_templates_config ON public.oracle_payload_templates USING btree (oracle_api_config_id)
  ```

- **idx_oracle_templates_active**
  ```sql
  CREATE INDEX idx_oracle_templates_active ON public.oracle_payload_templates USING btree (is_active)
  ```

- **idx_oracle_templates_cloud_version**
  ```sql
  CREATE INDEX idx_oracle_templates_cloud_version ON public.oracle_payload_templates USING btree (oracle_cloud_version)
  ```

---

## osm_validation_results

**Columns:** 70  
**Indexes:** 15  
**Foreign Keys:** 1  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `file_id` | uuid | - | - | - | NO | - |
| `execution_id` | uuid | - | - | - | YES | - |
| `execution_timestamp` | timestamp with time zone | - | - | - | NO | now() |
| `validation_type` | character varying | 100 | - | - | NO | 'osm_nominatim'::character varying |
| `validation_provider` | character varying | 100 | - | - | YES | - |
| `country_filter` | character varying | 10 | - | - | YES | - |
| `configuration` | jsonb | - | - | - | YES | - |
| `total_addresses` | integer | - | 32 | - | YES | - |
| `addresses_filtered` | integer | - | 32 | - | YES | - |
| `addresses_to_validate` | integer | - | 32 | - | YES | - |
| `addresses_validated` | integer | - | 32 | - | YES | - |
| `addresses_enriched` | integer | - | 32 | - | YES | - |
| `addresses_failed` | integer | - | 32 | - | YES | - |
| `addresses_skipped` | integer | - | 32 | - | YES | - |
| `validation_by_status` | jsonb | - | - | - | YES | - |
| `validation_by_country` | jsonb | - | - | - | YES | - |
| `enrichment_fields_added` | jsonb | - | - | - | YES | - |
| `enrichment_summary` | jsonb | - | - | - | YES | - |
| `confidence_distribution` | jsonb | - | - | - | YES | - |
| `average_confidence` | numeric | - | 5 | 4 | YES | - |
| `median_confidence` | numeric | - | 5 | 4 | YES | - |
| `min_confidence` | numeric | - | 5 | 4 | YES | - |
| `max_confidence` | numeric | - | 5 | 4 | YES | - |
| `api_calls_total` | integer | - | 32 | - | YES | - |
| `api_calls_successful` | integer | - | 32 | - | YES | - |
| `api_calls_failed` | integer | - | 32 | - | YES | - |
| `api_calls_retried` | integer | - | 32 | - | YES | - |
| `api_rate_limited` | integer | - | 32 | - | YES | - |
| `api_average_response_time_ms` | integer | - | 32 | - | YES | - |
| `api_timing_statistics` | jsonb | - | - | - | YES | - |
| `timing_by_result_type` | jsonb | - | - | - | YES | - |
| `per_address_timing` | jsonb | - | - | - | YES | - |
| `timing_breakdown` | jsonb | - | - | - | YES | - |
| `slowest_addresses` | jsonb | - | - | - | YES | - |
| `fastest_batches` | jsonb | - | - | - | YES | - |
| `api_quota_used` | integer | - | 32 | - | YES | - |
| `cache_hits` | integer | - | 32 | - | YES | - |
| `cache_misses` | integer | - | 32 | - | YES | - |
| `cache_hit_rate` | numeric | - | 5 | 4 | YES | - |
| `cache_performance` | jsonb | - | - | - | YES | - |
| `countries_covered` | jsonb | - | - | - | YES | - |
| `us_states_covered` | jsonb | - | - | - | YES | - |
| `coordinate_bounds` | jsonb | - | - | - | YES | - |
| `execution_started_at` | timestamp with time zone | - | - | - | YES | - |
| `execution_completed_at` | timestamp with time zone | - | - | - | YES | - |
| `execution_duration_ms` | integer | - | 32 | - | YES | - |
| `processing_rate_addresses_per_sec` | numeric | - | 10 | 2 | YES | - |
| `estimated_completion_time` | timestamp with time zone | - | - | - | YES | - |
| `execution_status` | character varying | 50 | - | - | NO | 'queued'::character varying |
| `error_message` | text | - | - | - | YES | - |
| `error_details` | jsonb | - | - | - | YES | - |
| `errors_by_type` | jsonb | - | - | - | YES | - |
| `error_timing_impact` | jsonb | - | - | - | YES | - |
| `warnings` | jsonb | - | - | - | YES | - |
| `quality_before` | jsonb | - | - | - | YES | - |
| `quality_after` | jsonb | - | - | - | YES | - |
| `quality_improvement` | jsonb | - | - | - | YES | - |
| `executed_by` | uuid | - | - | - | YES | - |
| `execution_mode` | character varying | 50 | - | - | YES | - |
| `estimated_cost` | numeric | - | 10 | 4 | YES | - |
| `cost_currency` | character varying | 3 | - | - | YES | - |
| `cost_breakdown` | jsonb | - | - | - | YES | - |
| `created_at` | timestamp with time zone | - | - | - | NO | now() |
| `created_by` | uuid | - | - | - | YES | - |
| `metadata` | jsonb | - | - | - | YES | - |
| `validator_version` | character varying | 50 | - | - | YES | - |
| `osm_data_version` | character varying | 50 | - | - | YES | - |
| `report_generated` | boolean | - | - | - | YES | false |
| `report_path` | text | - | - | - | YES | - |

### Foreign Keys

| Column | References |
|--------|------------|
| `file_id` | `file_catalog.file_id` |

### Indexes

- **osm_validation_results_pkey**
  ```sql
  CREATE UNIQUE INDEX osm_validation_results_pkey ON public.osm_validation_results USING btree (id)
  ```

- **ix_osm_validation_results_execution_timestamp**
  ```sql
  CREATE INDEX ix_osm_validation_results_execution_timestamp ON public.osm_validation_results USING btree (execution_timestamp)
  ```

- **ix_osm_validation_results_country_filter**
  ```sql
  CREATE INDEX ix_osm_validation_results_country_filter ON public.osm_validation_results USING btree (country_filter)
  ```

- **ix_osm_validation_results_file_id**
  ```sql
  CREATE INDEX ix_osm_validation_results_file_id ON public.osm_validation_results USING btree (file_id)
  ```

- **ix_osm_validation_results_execution_id**
  ```sql
  CREATE INDEX ix_osm_validation_results_execution_id ON public.osm_validation_results USING btree (execution_id)
  ```

- **ix_osm_validation_results_execution_status**
  ```sql
  CREATE INDEX ix_osm_validation_results_execution_status ON public.osm_validation_results USING btree (execution_status)
  ```

- **idx_osm_validation_results_file_id**
  ```sql
  CREATE INDEX idx_osm_validation_results_file_id ON public.osm_validation_results USING btree (file_id)
  ```

- **idx_osm_validation_results_execution_id**
  ```sql
  CREATE INDEX idx_osm_validation_results_execution_id ON public.osm_validation_results USING btree (execution_id)
  ```

- **idx_osm_validation_results_execution_timestamp**
  ```sql
  CREATE INDEX idx_osm_validation_results_execution_timestamp ON public.osm_validation_results USING btree (execution_timestamp)
  ```

- **idx_osm_validation_results_execution_status**
  ```sql
  CREATE INDEX idx_osm_validation_results_execution_status ON public.osm_validation_results USING btree (execution_status)
  ```

- **idx_osm_validation_results_validation_type**
  ```sql
  CREATE INDEX idx_osm_validation_results_validation_type ON public.osm_validation_results USING btree (validation_type)
  ```

- **idx_osm_validation_results_country_filter**
  ```sql
  CREATE INDEX idx_osm_validation_results_country_filter ON public.osm_validation_results USING btree (country_filter)
  ```

- **idx_osm_validation_results_file_status**
  ```sql
  CREATE INDEX idx_osm_validation_results_file_status ON public.osm_validation_results USING btree (file_id, execution_status)
  ```

- **idx_osm_validation_results_performance**
  ```sql
  CREATE INDEX idx_osm_validation_results_performance ON public.osm_validation_results USING btree (execution_timestamp, execution_duration_ms)
  ```

- **idx_osm_validation_results_api_performance**
  ```sql
  CREATE INDEX idx_osm_validation_results_api_performance ON public.osm_validation_results USING btree (execution_timestamp, api_average_response_time_ms)
  ```

---

## project_erp_systems

**Columns:** 7  
**Indexes:** 4  
**Foreign Keys:** 2  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `project_id` | uuid | - | - | - | NO | - |
| `erp_system_id` | uuid | - | - | - | NO | - |
| `is_primary` | boolean | - | - | - | NO | false |
| `notes` | text | - | - | - | YES | - |
| `created_at` | timestamp with time zone | - | - | - | NO | now() |
| `created_by` | character varying | 100 | - | - | YES | - |

### Foreign Keys

| Column | References |
|--------|------------|
| `project_id` | `projects.id` |
| `erp_system_id` | `erp_systems.id` |

### Indexes

- **project_erp_systems_pkey**
  ```sql
  CREATE UNIQUE INDEX project_erp_systems_pkey ON public.project_erp_systems USING btree (id)
  ```

- **uq_project_erp_system**
  ```sql
  CREATE UNIQUE INDEX uq_project_erp_system ON public.project_erp_systems USING btree (project_id, erp_system_id)
  ```

- **ix_project_erp_systems_project_id**
  ```sql
  CREATE INDEX ix_project_erp_systems_project_id ON public.project_erp_systems USING btree (project_id)
  ```

- **ix_project_erp_systems_erp_system_id**
  ```sql
  CREATE INDEX ix_project_erp_systems_erp_system_id ON public.project_erp_systems USING btree (erp_system_id)
  ```

---

## project_rules

**Columns:** 15  
**Indexes:** 4  
**Foreign Keys:** 2  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `project_id` | uuid | - | - | - | NO | - |
| `rule_id` | uuid | - | - | - | NO | - |
| `is_enabled` | boolean | - | - | - | YES | - |
| `override_priority` | integer | - | 32 | - | YES | - |
| `override_config` | json | - | - | - | YES | - |
| `approved_by` | character varying | 255 | - | - | YES | - |
| `approved_at` | timestamp with time zone | - | - | - | YES | - |
| `approval_notes` | text | - | - | - | YES | - |
| `created_at` | timestamp with time zone | - | - | - | NO | now() |
| `updated_at` | timestamp with time zone | - | - | - | NO | now() |
| `created_by` | character varying | 255 | - | - | YES | - |
| `updated_by` | character varying | 255 | - | - | YES | - |
| `excluded_datasets` | jsonb | - | - | - | YES | - |
| `excluded_batches` | jsonb | - | - | - | YES | - |

### Foreign Keys

| Column | References |
|--------|------------|
| `project_id` | `projects.id` |
| `rule_id` | `rules.id` |

### Indexes

- **project_rules_pkey**
  ```sql
  CREATE UNIQUE INDEX project_rules_pkey ON public.project_rules USING btree (id)
  ```

- **ix_project_rules_is_enabled**
  ```sql
  CREATE INDEX ix_project_rules_is_enabled ON public.project_rules USING btree (is_enabled)
  ```

- **ix_project_rules_project_id**
  ```sql
  CREATE INDEX ix_project_rules_project_id ON public.project_rules USING btree (project_id)
  ```

- **ix_project_rules_rule_id**
  ```sql
  CREATE INDEX ix_project_rules_rule_id ON public.project_rules USING btree (rule_id)
  ```

---

## projects

**Columns:** 19  
**Indexes:** 9  
**Foreign Keys:** 1  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `project_code` | character varying | 50 | - | - | NO | - |
| `project_name` | character varying | 255 | - | - | NO | - |
| `client_name` | character varying | 255 | - | - | YES | - |
| `description` | text | - | - | - | YES | - |
| `target_system` | character varying | 100 | - | - | YES | - |
| `go_live_date` | date | - | - | - | YES | - |
| `status` | USER-DEFINED | - | - | - | NO | - |
| `completion_notes` | text | - | - | - | YES | - |
| `completed_at` | timestamp with time zone | - | - | - | YES | - |
| `metadata` | json | - | - | - | YES | - |
| `id` | uuid | - | - | - | NO | - |
| `created_at` | timestamp with time zone | - | - | - | NO | now() |
| `updated_at` | timestamp with time zone | - | - | - | NO | now() |
| `created_by` | uuid | - | - | - | YES | - |
| `updated_by` | uuid | - | - | - | YES | - |
| `cancelled_at` | timestamp with time zone | - | - | - | YES | - |
| `cancelled_by` | character varying | 100 | - | - | YES | - |
| `cancellation_reason` | text | - | - | - | YES | - |
| `deletion_decision_id` | uuid | - | - | - | YES | - |

### Foreign Keys

| Column | References |
|--------|------------|
| `deletion_decision_id` | `decisions.id` |

### Indexes

- **projects_pkey**
  ```sql
  CREATE UNIQUE INDEX projects_pkey ON public.projects USING btree (id)
  ```

- **ix_projects_created_by**
  ```sql
  CREATE INDEX ix_projects_created_by ON public.projects USING btree (created_by)
  ```

- **ix_projects_created_at**
  ```sql
  CREATE INDEX ix_projects_created_at ON public.projects USING btree (created_at)
  ```

- **idx_projects_status**
  ```sql
  CREATE INDEX idx_projects_status ON public.projects USING btree (status)
  ```

- **ix_projects_project_code**
  ```sql
  CREATE UNIQUE INDEX ix_projects_project_code ON public.projects USING btree (project_code)
  ```

- **ix_projects_updated_at**
  ```sql
  CREATE INDEX ix_projects_updated_at ON public.projects USING btree (updated_at)
  ```

- **ix_projects_updated_by**
  ```sql
  CREATE INDEX ix_projects_updated_by ON public.projects USING btree (updated_by)
  ```

- **idx_projects_client**
  ```sql
  CREATE INDEX idx_projects_client ON public.projects USING btree (client_name)
  ```

- **idx_projects_cancelled_at**
  ```sql
  CREATE INDEX idx_projects_cancelled_at ON public.projects USING btree (cancelled_at) WHERE (cancelled_at IS NOT NULL)
  ```

---

## readiness_checks

**Columns:** 15  
**Indexes:** 6  
**Foreign Keys:** 1  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `version_id` | uuid | - | - | - | NO | - |
| `check_code` | character varying | 100 | - | - | NO | - |
| `check_name` | character varying | 255 | - | - | NO | - |
| `check_type` | character varying | 50 | - | - | NO | - |
| `check_parameters` | json | - | - | - | YES | - |
| `executed_at` | timestamp with time zone | - | - | - | YES | - |
| `status` | USER-DEFINED | - | - | - | NO | - |
| `result_message` | text | - | - | - | YES | - |
| `result_details` | json | - | - | - | YES | - |
| `failure_count` | integer | - | 32 | - | NO | - |
| `warning_count` | integer | - | 32 | - | NO | - |
| `evidence_summary` | json | - | - | - | YES | - |
| `id` | uuid | - | - | - | NO | - |
| `created_at` | timestamp with time zone | - | - | - | NO | now() |
| `updated_at` | timestamp with time zone | - | - | - | NO | now() |

### Foreign Keys

| Column | References |
|--------|------------|
| `version_id` | `dataset_versions.id` |

### Indexes

- **readiness_checks_pkey**
  ```sql
  CREATE UNIQUE INDEX readiness_checks_pkey ON public.readiness_checks USING btree (id)
  ```

- **uq_check_code_per_version**
  ```sql
  CREATE UNIQUE INDEX uq_check_code_per_version ON public.readiness_checks USING btree (version_id, check_code)
  ```

- **idx_readiness_checks_status**
  ```sql
  CREATE INDEX idx_readiness_checks_status ON public.readiness_checks USING btree (status)
  ```

- **ix_readiness_checks_updated_at**
  ```sql
  CREATE INDEX ix_readiness_checks_updated_at ON public.readiness_checks USING btree (updated_at)
  ```

- **ix_readiness_checks_created_at**
  ```sql
  CREATE INDEX ix_readiness_checks_created_at ON public.readiness_checks USING btree (created_at)
  ```

- **ix_readiness_checks_version_id**
  ```sql
  CREATE INDEX ix_readiness_checks_version_id ON public.readiness_checks USING btree (version_id)
  ```

---

## reconciliation_discrepancies

**Columns:** 17  
**Indexes:** 5  
**Foreign Keys:** 1  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | - |
| `reconciliation_id` | uuid | - | - | - | NO | - |
| `source_row_number` | integer | - | 32 | - | YES | - |
| `source_record_id` | character varying | 200 | - | - | YES | - |
| `oracle_object_id` | character varying | 200 | - | - | YES | - |
| `discrepancy_type` | character varying | 50 | - | - | NO | - |
| `field_name` | character varying | 200 | - | - | YES | - |
| `source_value` | text | - | - | - | YES | - |
| `oracle_value` | text | - | - | - | YES | - |
| `severity` | character varying | 20 | - | - | YES | 'MEDIUM'::character varying |
| `status` | character varying | 20 | - | - | NO | 'OPEN'::character varying |
| `resolution_notes` | text | - | - | - | YES | - |
| `resolved_by` | character varying | 100 | - | - | YES | - |
| `resolved_at` | timestamp without time zone | - | - | - | YES | - |
| `details` | jsonb | - | - | - | YES | - |
| `created_at` | timestamp without time zone | - | - | - | NO | now() |
| `created_by` | character varying | 100 | - | - | NO | 'system'::character varying |

### Foreign Keys

| Column | References |
|--------|------------|
| `reconciliation_id` | `reconciliations.id` |

### Indexes

- **reconciliation_discrepancies_pkey**
  ```sql
  CREATE UNIQUE INDEX reconciliation_discrepancies_pkey ON public.reconciliation_discrepancies USING btree (id)
  ```

- **idx_recon_discrepancies_reconciliation_id**
  ```sql
  CREATE INDEX idx_recon_discrepancies_reconciliation_id ON public.reconciliation_discrepancies USING btree (reconciliation_id)
  ```

- **idx_recon_discrepancies_status**
  ```sql
  CREATE INDEX idx_recon_discrepancies_status ON public.reconciliation_discrepancies USING btree (status)
  ```

- **idx_recon_discrepancies_type**
  ```sql
  CREATE INDEX idx_recon_discrepancies_type ON public.reconciliation_discrepancies USING btree (discrepancy_type)
  ```

- **idx_recon_discrepancies_severity**
  ```sql
  CREATE INDEX idx_recon_discrepancies_severity ON public.reconciliation_discrepancies USING btree (severity)
  ```

---

## reconciliations

**Columns:** 32  
**Indexes:** 6  
**Foreign Keys:** 4  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | - |
| `load_job_id` | uuid | - | - | - | NO | - |
| `project_id` | uuid | - | - | - | YES | - |
| `wave_id` | uuid | - | - | - | YES | - |
| `dataset_id` | uuid | - | - | - | YES | - |
| `reconciliation_name` | character varying | 200 | - | - | YES | - |
| `reconciliation_type` | character varying | 20 | - | - | NO | 'FULL'::character varying |
| `status` | character varying | 20 | - | - | NO | 'PENDING'::character varying |
| `source_record_count` | integer | - | 32 | - | YES | - |
| `oracle_record_count` | integer | - | 32 | - | YES | - |
| `matched_record_count` | integer | - | 32 | - | YES | - |
| `discrepancy_count` | integer | - | 32 | - | YES | - |
| `match_percentage` | numeric | - | - | - | YES | - |
| `config` | jsonb | - | - | - | YES | - |
| `reconciliation_result` | jsonb | - | - | - | YES | - |
| `started_at` | timestamp without time zone | - | - | - | YES | - |
| `completed_at` | timestamp without time zone | - | - | - | YES | - |
| `duration_seconds` | integer | - | 32 | - | YES | - |
| `approved` | boolean | - | - | - | NO | false |
| `approved_by` | character varying | 100 | - | - | YES | - |
| `approved_at` | timestamp without time zone | - | - | - | YES | - |
| `approval_comments` | text | - | - | - | YES | - |
| `rejected` | boolean | - | - | - | NO | false |
| `rejected_by` | character varying | 100 | - | - | YES | - |
| `rejected_at` | timestamp without time zone | - | - | - | YES | - |
| `rejection_reason` | text | - | - | - | YES | - |
| `error_message` | text | - | - | - | YES | - |
| `error_details` | jsonb | - | - | - | YES | - |
| `created_at` | timestamp without time zone | - | - | - | NO | now() |
| `created_by` | character varying | 100 | - | - | NO | 'system'::character varying |
| `updated_at` | timestamp without time zone | - | - | - | NO | now() |
| `updated_by` | character varying | 100 | - | - | YES | - |

### Foreign Keys

| Column | References |
|--------|------------|
| `load_job_id` | `oracle_load_jobs.id` |
| `project_id` | `projects.id` |
| `wave_id` | `waves.id` |
| `dataset_id` | `datasets.id` |

### Indexes

- **reconciliations_pkey**
  ```sql
  CREATE UNIQUE INDEX reconciliations_pkey ON public.reconciliations USING btree (id)
  ```

- **idx_reconciliations_load_job_id**
  ```sql
  CREATE INDEX idx_reconciliations_load_job_id ON public.reconciliations USING btree (load_job_id)
  ```

- **idx_reconciliations_status**
  ```sql
  CREATE INDEX idx_reconciliations_status ON public.reconciliations USING btree (status)
  ```

- **idx_reconciliations_created_at**
  ```sql
  CREATE INDEX idx_reconciliations_created_at ON public.reconciliations USING btree (created_at)
  ```

- **idx_reconciliations_project_id**
  ```sql
  CREATE INDEX idx_reconciliations_project_id ON public.reconciliations USING btree (project_id)
  ```

- **idx_reconciliations_wave_id**
  ```sql
  CREATE INDEX idx_reconciliations_wave_id ON public.reconciliations USING btree (wave_id)
  ```

---

## reference_table_definitions

**Columns:** 30  
**Indexes:** 5  
**Foreign Keys:** 2  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `project_id` | uuid | - | - | - | YES | - |
| `table_name` | character varying | 200 | - | - | NO | - |
| `schema_name` | character varying | 100 | - | - | NO | 'public'::character varying |
| `display_name` | character varying | 200 | - | - | YES | - |
| `description` | text | - | - | - | YES | - |
| `oracle_object_name` | character varying | 200 | - | - | NO | - |
| `oracle_object_type` | character varying | 50 | - | - | YES | - |
| `oracle_environment` | character varying | 50 | - | - | YES | - |
| `oracle_api_config_id` | uuid | - | - | - | YES | - |
| `extraction_query` | text | - | - | - | YES | - |
| `extraction_api_endpoint` | character varying | 500 | - | - | YES | - |
| `extraction_filters` | jsonb | - | - | - | YES | - |
| `extraction_fields` | ARRAY | - | - | - | YES | - |
| `column_definitions` | jsonb | - | - | - | NO | - |
| `primary_key_columns` | ARRAY | - | - | - | YES | - |
| `row_count` | integer | - | 32 | - | YES | 0 |
| `extraction_status` | character varying | 50 | - | - | NO | 'pending'::character varying |
| `extraction_error` | text | - | - | - | YES | - |
| `last_extracted_at` | timestamp without time zone | - | - | - | YES | - |
| `extraction_duration_seconds` | integer | - | 32 | - | YES | - |
| `auto_refresh_enabled` | boolean | - | - | - | NO | false |
| `refresh_schedule_cron` | character varying | 100 | - | - | YES | - |
| `next_refresh_at` | timestamp without time zone | - | - | - | YES | - |
| `generated_ddl` | text | - | - | - | YES | - |
| `table_version` | character varying | 20 | - | - | NO | 'v1'::character varying |
| `is_active` | boolean | - | - | - | NO | true |
| `created_by` | character varying | 100 | - | - | YES | - |
| `created_at` | timestamp without time zone | - | - | - | NO | CURRENT_TIMESTAMP |
| `updated_at` | timestamp without time zone | - | - | - | NO | CURRENT_TIMESTAMP |

### Foreign Keys

| Column | References |
|--------|------------|
| `project_id` | `projects.id` |
| `oracle_api_config_id` | `oracle_api_configs.id` |

### Indexes

- **reference_table_definitions_pkey**
  ```sql
  CREATE UNIQUE INDEX reference_table_definitions_pkey ON public.reference_table_definitions USING btree (id)
  ```

- **uq_ref_table_oracle_env_version**
  ```sql
  CREATE UNIQUE INDEX uq_ref_table_oracle_env_version ON public.reference_table_definitions USING btree (oracle_object_name, oracle_environment, table_version)
  ```

- **idx_ref_table_def_project**
  ```sql
  CREATE INDEX idx_ref_table_def_project ON public.reference_table_definitions USING btree (project_id)
  ```

- **idx_ref_table_def_oracle_object**
  ```sql
  CREATE INDEX idx_ref_table_def_oracle_object ON public.reference_table_definitions USING btree (oracle_object_name)
  ```

- **idx_ref_table_def_status**
  ```sql
  CREATE INDEX idx_ref_table_def_status ON public.reference_table_definitions USING btree (extraction_status)
  ```

---

## report_schedules

**Columns:** 17  
**Indexes:** 4  
**Foreign Keys:** 0  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | - |
| `report_name` | character varying | 200 | - | - | NO | - |
| `report_type` | character varying | 50 | - | - | NO | - |
| `description` | text | - | - | - | YES | - |
| `schedule_type` | character varying | 20 | - | - | NO | - |
| `schedule_config` | jsonb | - | - | - | NO | - |
| `parameters` | jsonb | - | - | - | YES | - |
| `recipients` | jsonb | - | - | - | NO | - |
| `enabled` | boolean | - | - | - | NO | true |
| `last_run_at` | timestamp without time zone | - | - | - | YES | - |
| `next_run_at` | timestamp without time zone | - | - | - | YES | - |
| `last_run_status` | character varying | 20 | - | - | YES | - |
| `last_run_error` | text | - | - | - | YES | - |
| `created_at` | timestamp without time zone | - | - | - | NO | now() |
| `created_by` | character varying | 100 | - | - | NO | - |
| `updated_at` | timestamp without time zone | - | - | - | NO | now() |
| `updated_by` | character varying | 100 | - | - | YES | - |

### Indexes

- **report_schedules_pkey**
  ```sql
  CREATE UNIQUE INDEX report_schedules_pkey ON public.report_schedules USING btree (id)
  ```

- **idx_report_schedules_report_type**
  ```sql
  CREATE INDEX idx_report_schedules_report_type ON public.report_schedules USING btree (report_type)
  ```

- **idx_report_schedules_enabled**
  ```sql
  CREATE INDEX idx_report_schedules_enabled ON public.report_schedules USING btree (enabled)
  ```

- **idx_report_schedules_next_run_at**
  ```sql
  CREATE INDEX idx_report_schedules_next_run_at ON public.report_schedules USING btree (next_run_at)
  ```

---

## roles

**Columns:** 14  
**Indexes:** 5  
**Foreign Keys:** 1  
**Row Count:** 16

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | - |
| `role_code` | character varying | 50 | - | - | NO | - |
| `role_name` | character varying | 200 | - | - | NO | - |
| `description` | text | - | - | - | YES | - |
| `permissions` | jsonb | - | - | - | NO | '{}'::jsonb |
| `can_sign_off` | boolean | - | - | - | NO | false |
| `sign_off_scope` | character varying | 100 | - | - | YES | - |
| `parent_role_id` | uuid | - | - | - | YES | - |
| `raci_responsibilities` | jsonb | - | - | - | YES | - |
| `is_active` | boolean | - | - | - | NO | true |
| `is_system_role` | boolean | - | - | - | NO | false |
| `created_at` | timestamp without time zone | - | - | - | NO | now() |
| `created_by` | character varying | 100 | - | - | YES | - |
| `updated_at` | timestamp without time zone | - | - | - | NO | now() |

### Foreign Keys

| Column | References |
|--------|------------|
| `parent_role_id` | `roles.id` |

### Indexes

- **roles_pkey**
  ```sql
  CREATE UNIQUE INDEX roles_pkey ON public.roles USING btree (id)
  ```

- **roles_role_code_key**
  ```sql
  CREATE UNIQUE INDEX roles_role_code_key ON public.roles USING btree (role_code)
  ```

- **idx_roles_role_code**
  ```sql
  CREATE INDEX idx_roles_role_code ON public.roles USING btree (role_code)
  ```

- **idx_roles_is_active**
  ```sql
  CREATE INDEX idx_roles_is_active ON public.roles USING btree (is_active)
  ```

- **idx_roles_can_sign_off**
  ```sql
  CREATE INDEX idx_roles_can_sign_off ON public.roles USING btree (can_sign_off)
  ```

---

## row_anomalies

**Columns:** 17  
**Indexes:** 11  
**Foreign Keys:** 3  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `version_id` | uuid | - | - | - | NO | - |
| `row_id` | uuid | - | - | - | NO | - |
| `anomaly_type` | character varying | 100 | - | - | NO | - |
| `severity` | character varying | 20 | - | - | NO | - |
| `affected_columns` | jsonb | - | - | - | YES | - |
| `description` | text | - | - | - | NO | - |
| `details` | jsonb | - | - | - | YES | - |
| `detected_by_check_id` | uuid | - | - | - | YES | - |
| `detected_at` | timestamp with time zone | - | - | - | NO | - |
| `status` | character varying | 20 | - | - | NO | - |
| `resolution_notes` | text | - | - | - | YES | - |
| `resolved_by` | uuid | - | - | - | YES | - |
| `resolved_at` | timestamp with time zone | - | - | - | YES | - |
| `evidence_snapshot` | jsonb | - | - | - | YES | - |
| `id` | uuid | - | - | - | NO | - |
| `created_at` | timestamp with time zone | - | - | - | NO | now() |
| `updated_at` | timestamp with time zone | - | - | - | NO | now() |

### Foreign Keys

| Column | References |
|--------|------------|
| `version_id` | `dataset_versions.id` |
| `row_id` | `version_rows.id` |
| `detected_by_check_id` | `readiness_checks.id` |

### Indexes

- **row_anomalies_pkey**
  ```sql
  CREATE UNIQUE INDEX row_anomalies_pkey ON public.row_anomalies USING btree (id)
  ```

- **idx_row_anomalies_version**
  ```sql
  CREATE INDEX idx_row_anomalies_version ON public.row_anomalies USING btree (version_id)
  ```

- **idx_row_anomalies_version_status**
  ```sql
  CREATE INDEX idx_row_anomalies_version_status ON public.row_anomalies USING btree (version_id, status)
  ```

- **ix_row_anomalies_updated_at**
  ```sql
  CREATE INDEX ix_row_anomalies_updated_at ON public.row_anomalies USING btree (updated_at)
  ```

- **ix_row_anomalies_created_at**
  ```sql
  CREATE INDEX ix_row_anomalies_created_at ON public.row_anomalies USING btree (created_at)
  ```

- **idx_row_anomalies_type**
  ```sql
  CREATE INDEX idx_row_anomalies_type ON public.row_anomalies USING btree (anomaly_type)
  ```

- **idx_row_anomalies_status**
  ```sql
  CREATE INDEX idx_row_anomalies_status ON public.row_anomalies USING btree (status)
  ```

- **ix_row_anomalies_version_id**
  ```sql
  CREATE INDEX ix_row_anomalies_version_id ON public.row_anomalies USING btree (version_id)
  ```

- **ix_row_anomalies_row_id**
  ```sql
  CREATE INDEX ix_row_anomalies_row_id ON public.row_anomalies USING btree (row_id)
  ```

- **idx_row_anomalies_row**
  ```sql
  CREATE INDEX idx_row_anomalies_row ON public.row_anomalies USING btree (row_id)
  ```

- **idx_row_anomalies_severity**
  ```sql
  CREATE INDEX idx_row_anomalies_severity ON public.row_anomalies USING btree (severity)
  ```

---

## rule_categories

**Columns:** 11  
**Indexes:** 3  
**Foreign Keys:** 0  
**Row Count:** 5

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `category_code` | character varying | 50 | - | - | NO | - |
| `category_name` | character varying | 255 | - | - | NO | - |
| `module` | character varying | 100 | - | - | YES | - |
| `description` | text | - | - | - | YES | - |
| `display_order` | integer | - | 32 | - | YES | - |
| `is_active` | boolean | - | - | - | YES | - |
| `created_at` | timestamp with time zone | - | - | - | NO | now() |
| `updated_at` | timestamp with time zone | - | - | - | NO | now() |
| `created_by` | character varying | 255 | - | - | YES | - |
| `updated_by` | character varying | 255 | - | - | YES | - |

### Indexes

- **rule_categories_pkey**
  ```sql
  CREATE UNIQUE INDEX rule_categories_pkey ON public.rule_categories USING btree (id)
  ```

- **ix_rule_categories_category_code**
  ```sql
  CREATE UNIQUE INDEX ix_rule_categories_category_code ON public.rule_categories USING btree (category_code)
  ```

- **ix_rule_categories_module**
  ```sql
  CREATE INDEX ix_rule_categories_module ON public.rule_categories USING btree (module)
  ```

---

## rule_dependencies

**Columns:** 6  
**Indexes:** 3  
**Foreign Keys:** 2  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `rule_id` | uuid | - | - | - | NO | - |
| `depends_on_rule_id` | uuid | - | - | - | NO | - |
| `dependency_type` | character varying | 50 | - | - | NO | - |
| `description` | text | - | - | - | YES | - |
| `created_at` | timestamp with time zone | - | - | - | NO | now() |

### Foreign Keys

| Column | References |
|--------|------------|
| `rule_id` | `rules.id` |
| `depends_on_rule_id` | `rules.id` |

### Indexes

- **rule_dependencies_pkey**
  ```sql
  CREATE UNIQUE INDEX rule_dependencies_pkey ON public.rule_dependencies USING btree (id)
  ```

- **ix_rule_dependencies_depends_on_rule_id**
  ```sql
  CREATE INDEX ix_rule_dependencies_depends_on_rule_id ON public.rule_dependencies USING btree (depends_on_rule_id)
  ```

- **ix_rule_dependencies_rule_id**
  ```sql
  CREATE INDEX ix_rule_dependencies_rule_id ON public.rule_dependencies USING btree (rule_id)
  ```

---

## rule_execution_details

**Columns:** 10  
**Indexes:** 3  
**Foreign Keys:** 1  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `execution_id` | uuid | - | - | - | NO | - |
| `record_id` | character varying | 255 | - | - | YES | - |
| `field_name` | character varying | 255 | - | - | YES | - |
| `value_before` | text | - | - | - | YES | - |
| `value_after` | text | - | - | - | YES | - |
| `passed` | boolean | - | - | - | YES | - |
| `validation_message` | text | - | - | - | YES | - |
| `confidence_score` | integer | - | 32 | - | YES | - |
| `created_at` | timestamp with time zone | - | - | - | NO | now() |

### Foreign Keys

| Column | References |
|--------|------------|
| `execution_id` | `rule_executions.id` |

### Indexes

- **rule_execution_details_pkey**
  ```sql
  CREATE UNIQUE INDEX rule_execution_details_pkey ON public.rule_execution_details USING btree (id)
  ```

- **ix_rule_execution_details_execution_id**
  ```sql
  CREATE INDEX ix_rule_execution_details_execution_id ON public.rule_execution_details USING btree (execution_id)
  ```

- **ix_rule_execution_details_record_id**
  ```sql
  CREATE INDEX ix_rule_execution_details_record_id ON public.rule_execution_details USING btree (record_id)
  ```

---

## rule_executions

**Columns:** 16  
**Indexes:** 6  
**Foreign Keys:** 3  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `rule_id` | uuid | - | - | - | NO | - |
| `dataset_version_id` | uuid | - | - | - | YES | - |
| `batch_id` | uuid | - | - | - | YES | - |
| `execution_timestamp` | timestamp with time zone | - | - | - | NO | now() |
| `execution_duration_ms` | integer | - | 32 | - | YES | - |
| `records_processed` | integer | - | 32 | - | YES | - |
| `records_passed` | integer | - | 32 | - | YES | - |
| `records_failed` | integer | - | 32 | - | YES | - |
| `records_modified` | integer | - | 32 | - | YES | - |
| `execution_status` | character varying | 50 | - | - | YES | - |
| `error_message` | text | - | - | - | YES | - |
| `error_details` | json | - | - | - | YES | - |
| `executed_by` | character varying | 255 | - | - | YES | - |
| `execution_mode` | character varying | 50 | - | - | YES | - |
| `created_at` | timestamp with time zone | - | - | - | NO | now() |

### Foreign Keys

| Column | References |
|--------|------------|
| `rule_id` | `rules.id` |
| `dataset_version_id` | `dataset_versions.id` |
| `batch_id` | `batches.id` |

### Indexes

- **rule_executions_pkey**
  ```sql
  CREATE UNIQUE INDEX rule_executions_pkey ON public.rule_executions USING btree (id)
  ```

- **ix_rule_executions_batch_id**
  ```sql
  CREATE INDEX ix_rule_executions_batch_id ON public.rule_executions USING btree (batch_id)
  ```

- **ix_rule_executions_dataset_version_id**
  ```sql
  CREATE INDEX ix_rule_executions_dataset_version_id ON public.rule_executions USING btree (dataset_version_id)
  ```

- **ix_rule_executions_execution_status**
  ```sql
  CREATE INDEX ix_rule_executions_execution_status ON public.rule_executions USING btree (execution_status)
  ```

- **ix_rule_executions_execution_timestamp**
  ```sql
  CREATE INDEX ix_rule_executions_execution_timestamp ON public.rule_executions USING btree (execution_timestamp)
  ```

- **ix_rule_executions_rule_id**
  ```sql
  CREATE INDEX ix_rule_executions_rule_id ON public.rule_executions USING btree (rule_id)
  ```

---

## rule_scopes

**Columns:** 9  
**Indexes:** 4  
**Foreign Keys:** 0  
**Row Count:** 3

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `scope_code` | character varying | 50 | - | - | NO | - |
| `scope_name` | character varying | 255 | - | - | NO | - |
| `scope_type` | character varying | 50 | - | - | NO | - |
| `country_code` | character varying | 2 | - | - | YES | - |
| `description` | text | - | - | - | YES | - |
| `is_active` | boolean | - | - | - | YES | - |
| `created_at` | timestamp with time zone | - | - | - | NO | now() |
| `updated_at` | timestamp with time zone | - | - | - | NO | now() |

### Indexes

- **rule_scopes_pkey**
  ```sql
  CREATE UNIQUE INDEX rule_scopes_pkey ON public.rule_scopes USING btree (id)
  ```

- **ix_rule_scopes_country_code**
  ```sql
  CREATE INDEX ix_rule_scopes_country_code ON public.rule_scopes USING btree (country_code)
  ```

- **ix_rule_scopes_scope_code**
  ```sql
  CREATE UNIQUE INDEX ix_rule_scopes_scope_code ON public.rule_scopes USING btree (scope_code)
  ```

- **ix_rule_scopes_scope_type**
  ```sql
  CREATE INDEX ix_rule_scopes_scope_type ON public.rule_scopes USING btree (scope_type)
  ```

---

## rule_templates

**Columns:** 13  
**Indexes:** 3  
**Foreign Keys:** 0  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `template_code` | character varying | 100 | - | - | NO | - |
| `template_name` | character varying | 255 | - | - | NO | - |
| `category` | character varying | 100 | - | - | YES | - |
| `description` | text | - | - | - | YES | - |
| `rule_type` | character varying | 50 | - | - | NO | - |
| `template_definition` | json | - | - | - | NO | - |
| `parameters_schema` | json | - | - | - | YES | - |
| `example_usage` | text | - | - | - | YES | - |
| `example_parameters` | json | - | - | - | YES | - |
| `is_active` | boolean | - | - | - | YES | - |
| `created_at` | timestamp with time zone | - | - | - | NO | now() |
| `updated_at` | timestamp with time zone | - | - | - | NO | now() |

### Indexes

- **rule_templates_pkey**
  ```sql
  CREATE UNIQUE INDEX rule_templates_pkey ON public.rule_templates USING btree (id)
  ```

- **ix_rule_templates_category**
  ```sql
  CREATE INDEX ix_rule_templates_category ON public.rule_templates USING btree (category)
  ```

- **ix_rule_templates_template_code**
  ```sql
  CREATE UNIQUE INDEX ix_rule_templates_template_code ON public.rule_templates USING btree (template_code)
  ```

---

## rules

**Columns:** 27  
**Indexes:** 7  
**Foreign Keys:** 2  
**Row Count:** 10

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `rule_code` | character varying | 100 | - | - | NO | - |
| `rule_name` | character varying | 255 | - | - | NO | - |
| `category_id` | uuid | - | - | - | NO | - |
| `scope_id` | uuid | - | - | - | NO | - |
| `description` | text | - | - | - | NO | - |
| `example_before` | text | - | - | - | YES | - |
| `example_after` | text | - | - | - | YES | - |
| `reason` | text | - | - | - | YES | - |
| `rule_type` | character varying | 50 | - | - | NO | - |
| `rule_definition` | json | - | - | - | NO | - |
| `priority` | integer | - | 32 | - | YES | - |
| `execution_order` | integer | - | 32 | - | YES | - |
| `is_blocking` | boolean | - | - | - | YES | - |
| `status` | character varying | 50 | - | - | YES | - |
| `version` | character varying | 50 | - | - | YES | - |
| `effective_from` | date | - | - | - | YES | - |
| `effective_to` | date | - | - | - | YES | - |
| `business_owner` | character varying | 255 | - | - | YES | - |
| `technical_owner` | character varying | 255 | - | - | YES | - |
| `created_at` | timestamp with time zone | - | - | - | NO | now() |
| `updated_at` | timestamp with time zone | - | - | - | NO | now() |
| `created_by` | character varying | 255 | - | - | YES | - |
| `updated_by` | character varying | 255 | - | - | YES | - |
| `applicable_erp_systems` | jsonb | - | - | - | YES | - |
| `applicable_entity_types` | jsonb | - | - | - | YES | - |
| `tags` | jsonb | - | - | - | YES | - |

### Foreign Keys

| Column | References |
|--------|------------|
| `category_id` | `rule_categories.id` |
| `scope_id` | `rule_scopes.id` |

### Indexes

- **rules_pkey**
  ```sql
  CREATE UNIQUE INDEX rules_pkey ON public.rules USING btree (id)
  ```

- **ix_rules_category_id**
  ```sql
  CREATE INDEX ix_rules_category_id ON public.rules USING btree (category_id)
  ```

- **ix_rules_execution_order**
  ```sql
  CREATE INDEX ix_rules_execution_order ON public.rules USING btree (execution_order)
  ```

- **ix_rules_priority**
  ```sql
  CREATE INDEX ix_rules_priority ON public.rules USING btree (priority)
  ```

- **ix_rules_rule_code**
  ```sql
  CREATE UNIQUE INDEX ix_rules_rule_code ON public.rules USING btree (rule_code)
  ```

- **ix_rules_scope_id**
  ```sql
  CREATE INDEX ix_rules_scope_id ON public.rules USING btree (scope_id)
  ```

- **ix_rules_status**
  ```sql
  CREATE INDEX ix_rules_status ON public.rules USING btree (status)
  ```

---

## ruleset_rules

**Columns:** 17  
**Indexes:** 8  
**Foreign Keys:** 1  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `ruleset_id` | uuid | - | - | - | NO | - |
| `rule_code` | character varying | 100 | - | - | NO | - |
| `rule_name` | character varying | 255 | - | - | NO | - |
| `priority` | integer | - | 32 | - | NO | - |
| `description` | text | - | - | - | YES | - |
| `rule_expression` | text | - | - | - | NO | - |
| `applies_to_column` | character varying | 255 | - | - | YES | - |
| `applies_to_columns` | jsonb | - | - | - | YES | - |
| `on_failure` | character varying | 50 | - | - | NO | - |
| `is_active` | boolean | - | - | - | NO | - |
| `execution_order` | integer | - | 32 | - | NO | - |
| `meta_data` | jsonb | - | - | - | YES | - |
| `id` | uuid | - | - | - | NO | - |
| `created_at` | timestamp with time zone | - | - | - | NO | now() |
| `updated_at` | timestamp with time zone | - | - | - | NO | now() |
| `created_by` | uuid | - | - | - | YES | - |
| `updated_by` | uuid | - | - | - | YES | - |

### Foreign Keys

| Column | References |
|--------|------------|
| `ruleset_id` | `rulesets.id` |

### Indexes

- **ruleset_rules_pkey**
  ```sql
  CREATE UNIQUE INDEX ruleset_rules_pkey ON public.ruleset_rules USING btree (id)
  ```

- **uq_rule_code_per_ruleset**
  ```sql
  CREATE UNIQUE INDEX uq_rule_code_per_ruleset ON public.ruleset_rules USING btree (ruleset_id, rule_code)
  ```

- **idx_rules_active**
  ```sql
  CREATE INDEX idx_rules_active ON public.ruleset_rules USING btree (is_active)
  ```

- **ix_ruleset_rules_created_at**
  ```sql
  CREATE INDEX ix_ruleset_rules_created_at ON public.ruleset_rules USING btree (created_at)
  ```

- **ix_ruleset_rules_created_by**
  ```sql
  CREATE INDEX ix_ruleset_rules_created_by ON public.ruleset_rules USING btree (created_by)
  ```

- **ix_ruleset_rules_ruleset_id**
  ```sql
  CREATE INDEX ix_ruleset_rules_ruleset_id ON public.ruleset_rules USING btree (ruleset_id)
  ```

- **ix_ruleset_rules_updated_at**
  ```sql
  CREATE INDEX ix_ruleset_rules_updated_at ON public.ruleset_rules USING btree (updated_at)
  ```

- **ix_ruleset_rules_updated_by**
  ```sql
  CREATE INDEX ix_ruleset_rules_updated_by ON public.ruleset_rules USING btree (updated_by)
  ```

---

## rulesets

**Columns:** 17  
**Indexes:** 9  
**Foreign Keys:** 1  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `project_id` | uuid | - | - | - | NO | - |
| `ruleset_code` | character varying | 100 | - | - | NO | - |
| `ruleset_name` | character varying | 255 | - | - | NO | - |
| `version` | integer | - | 32 | - | NO | - |
| `description` | text | - | - | - | YES | - |
| `rule_type` | character varying | 50 | - | - | NO | - |
| `applies_to_domain` | character varying | 100 | - | - | YES | - |
| `is_locked` | boolean | - | - | - | NO | - |
| `locked_at` | timestamp with time zone | - | - | - | YES | - |
| `locked_by` | uuid | - | - | - | YES | - |
| `is_active` | boolean | - | - | - | NO | - |
| `id` | uuid | - | - | - | NO | - |
| `created_at` | timestamp with time zone | - | - | - | NO | now() |
| `updated_at` | timestamp with time zone | - | - | - | NO | now() |
| `created_by` | uuid | - | - | - | YES | - |
| `updated_by` | uuid | - | - | - | YES | - |
| `meta_data` | jsonb | - | - | - | YES | - |

### Foreign Keys

| Column | References |
|--------|------------|
| `project_id` | `projects.id` |

### Indexes

- **rulesets_pkey**
  ```sql
  CREATE UNIQUE INDEX rulesets_pkey ON public.rulesets USING btree (id)
  ```

- **uq_ruleset_version**
  ```sql
  CREATE UNIQUE INDEX uq_ruleset_version ON public.rulesets USING btree (project_id, ruleset_code, version)
  ```

- **idx_rulesets_locked**
  ```sql
  CREATE INDEX idx_rulesets_locked ON public.rulesets USING btree (is_locked)
  ```

- **ix_rulesets_updated_at**
  ```sql
  CREATE INDEX ix_rulesets_updated_at ON public.rulesets USING btree (updated_at)
  ```

- **ix_rulesets_updated_by**
  ```sql
  CREATE INDEX ix_rulesets_updated_by ON public.rulesets USING btree (updated_by)
  ```

- **idx_rulesets_type**
  ```sql
  CREATE INDEX idx_rulesets_type ON public.rulesets USING btree (rule_type)
  ```

- **ix_rulesets_project_id**
  ```sql
  CREATE INDEX ix_rulesets_project_id ON public.rulesets USING btree (project_id)
  ```

- **ix_rulesets_created_at**
  ```sql
  CREATE INDEX ix_rulesets_created_at ON public.rulesets USING btree (created_at)
  ```

- **ix_rulesets_created_by**
  ```sql
  CREATE INDEX ix_rulesets_created_by ON public.rulesets USING btree (created_by)
  ```

---

## sessions

**Columns:** 5  
**Indexes:** 5  
**Foreign Keys:** 0  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | bigint | - | 64 | - | NO | nextval('sessions_id_seq'::regclass) |
| `token` | character varying | 255 | - | - | NO | - |
| `expires_at` | timestamp with time zone | - | - | - | NO | - |
| `created_at` | timestamp with time zone | - | - | - | NO | - |
| `updated_at` | timestamp with time zone | - | - | - | NO | - |

### Indexes

- **sessions_pkey**
  ```sql
  CREATE UNIQUE INDEX sessions_pkey ON public.sessions USING btree (id)
  ```

- **idx_sessions_updated_at**
  ```sql
  CREATE INDEX idx_sessions_updated_at ON public.sessions USING btree (updated_at)
  ```

- **idx_sessions_created_at**
  ```sql
  CREATE INDEX idx_sessions_created_at ON public.sessions USING btree (created_at)
  ```

- **idx_sessions_expires_at**
  ```sql
  CREATE INDEX idx_sessions_expires_at ON public.sessions USING btree (expires_at)
  ```

- **idx_sessions_token**
  ```sql
  CREATE UNIQUE INDEX idx_sessions_token ON public.sessions USING btree (token)
  ```

---

## sla_configurations

**Columns:** 11  
**Indexes:** 2  
**Foreign Keys:** 1  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `project_id` | uuid | - | - | - | NO | - |
| `item_type` | USER-DEFINED | - | - | - | NO | - |
| `severity` | character varying | 50 | - | - | YES | - |
| `priority` | integer | - | 32 | - | YES | - |
| `response_time_hours` | integer | - | 32 | - | NO | 24 |
| `resolution_time_hours` | integer | - | 32 | - | NO | 72 |
| `is_active` | boolean | - | - | - | NO | true |
| `created_by` | character varying | 100 | - | - | NO | - |
| `created_at` | timestamp without time zone | - | - | - | NO | now() |
| `updated_at` | timestamp without time zone | - | - | - | NO | now() |

### Foreign Keys

| Column | References |
|--------|------------|
| `project_id` | `projects.id` |

### Indexes

- **sla_configurations_pkey**
  ```sql
  CREATE UNIQUE INDEX sla_configurations_pkey ON public.sla_configurations USING btree (id)
  ```

- **idx_sla_project_type**
  ```sql
  CREATE INDEX idx_sla_project_type ON public.sla_configurations USING btree (project_id, item_type)
  ```

---

## source_table_definitions

**Columns:** 26  
**Indexes:** 6  
**Foreign Keys:** 2  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `project_id` | uuid | - | - | - | NO | - |
| `table_name` | character varying | 200 | - | - | NO | - |
| `schema_name` | character varying | 100 | - | - | NO | 'public'::character varying |
| `display_name` | character varying | 200 | - | - | YES | - |
| `description` | text | - | - | - | YES | - |
| `source_file_id` | uuid | - | - | - | YES | - |
| `source_file_path` | character varying | 500 | - | - | YES | - |
| `source_file_name` | character varying | 255 | - | - | YES | - |
| `entity_type_id` | uuid | - | - | - | YES | - |
| `entity_type_code` | character varying | 100 | - | - | YES | - |
| `column_definitions` | jsonb | - | - | - | NO | - |
| `primary_key_columns` | ARRAY | - | - | - | YES | - |
| `row_count` | integer | - | 32 | - | YES | 0 |
| `generation_status` | character varying | 50 | - | - | NO | 'pending'::character varying |
| `generation_error` | text | - | - | - | YES | - |
| `generated_ddl` | text | - | - | - | YES | - |
| `table_version` | character varying | 20 | - | - | NO | 'v1'::character varying |
| `is_active` | boolean | - | - | - | NO | true |
| `replaced_by_id` | uuid | - | - | - | YES | - |
| `created_by` | character varying | 100 | - | - | YES | - |
| `created_at` | timestamp without time zone | - | - | - | NO | CURRENT_TIMESTAMP |
| `updated_at` | timestamp without time zone | - | - | - | NO | CURRENT_TIMESTAMP |
| `last_refreshed_at` | timestamp with time zone | - | - | - | YES | - |
| `ddl_statement` | text | - | - | - | YES | - |
| `file_hash` | character varying | 64 | - | - | YES | - |

### Foreign Keys

| Column | References |
|--------|------------|
| `project_id` | `projects.id` |
| `entity_type_id` | `entity_types.id` |

### Indexes

- **uq_source_table_project_name_version**
  ```sql
  CREATE UNIQUE INDEX uq_source_table_project_name_version ON public.source_table_definitions USING btree (project_id, table_name, table_version)
  ```

- **source_table_definitions_pkey**
  ```sql
  CREATE UNIQUE INDEX source_table_definitions_pkey ON public.source_table_definitions USING btree (id)
  ```

- **idx_source_table_def_project**
  ```sql
  CREATE INDEX idx_source_table_def_project ON public.source_table_definitions USING btree (project_id)
  ```

- **idx_source_table_def_status**
  ```sql
  CREATE INDEX idx_source_table_def_status ON public.source_table_definitions USING btree (generation_status)
  ```

- **idx_source_table_def_active**
  ```sql
  CREATE INDEX idx_source_table_def_active ON public.source_table_definitions USING btree (is_active)
  ```

- **idx_source_table_definitions_last_refreshed**
  ```sql
  CREATE INDEX idx_source_table_definitions_last_refreshed ON public.source_table_definitions USING btree (last_refreshed_at)
  ```

---

## source_to_load_mappings

**Columns:** 44  
**Indexes:** 9  
**Foreign Keys:** 8  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `project_id` | uuid | - | - | - | NO | - |
| `source_table_id` | uuid | - | - | - | NO | - |
| `load_table_id` | uuid | - | - | - | NO | - |
| `endpoint_id` | uuid | - | - | - | YES | - |
| `mapping_name` | character varying | 200 | - | - | NO | - |
| `mapping_code` | character varying | 100 | - | - | YES | - |
| `description` | text | - | - | - | YES | - |
| `relationship_type` | character varying | 20 | - | - | NO | 'one_to_one'::character varying |
| `source_key_columns` | ARRAY | - | - | - | YES | - |
| `cardinality_config` | jsonb | - | - | - | YES | - |
| `field_mappings` | jsonb | - | - | - | NO | - |
| `mapped_field_count` | integer | - | 32 | - | YES | 0 |
| `unmapped_source_fields` | ARRAY | - | - | - | YES | - |
| `unmapped_required_targets` | ARRAY | - | - | - | YES | - |
| `reference_joins` | jsonb | - | - | - | YES | - |
| `ai_suggestions` | jsonb | - | - | - | YES | - |
| `ai_suggestion_timestamp` | timestamp without time zone | - | - | - | YES | - |
| `ai_provider_used` | character varying | 50 | - | - | YES | - |
| `transform_rules` | jsonb | - | - | - | YES | - |
| `default_values` | jsonb | - | - | - | YES | - |
| `validation_rules` | jsonb | - | - | - | YES | - |
| `last_validation_at` | timestamp without time zone | - | - | - | YES | - |
| `validation_errors` | jsonb | - | - | - | YES | - |
| `status` | character varying | 50 | - | - | NO | 'draft'::character varying |
| `mapping_version` | character varying | 20 | - | - | NO | 'v1'::character varying |
| `is_active` | boolean | - | - | - | NO | true |
| `submitted_for_review_at` | timestamp without time zone | - | - | - | YES | - |
| `submitted_by` | character varying | 100 | - | - | YES | - |
| `reviewed_at` | timestamp without time zone | - | - | - | YES | - |
| `reviewed_by` | character varying | 100 | - | - | YES | - |
| `approved_at` | timestamp without time zone | - | - | - | YES | - |
| `approved_by` | character varying | 100 | - | - | YES | - |
| `rejection_reason` | text | - | - | - | YES | - |
| `created_by` | character varying | 100 | - | - | YES | - |
| `created_at` | timestamp without time zone | - | - | - | NO | CURRENT_TIMESTAMP |
| `updated_at` | timestamp without time zone | - | - | - | NO | CURRENT_TIMESTAMP |
| `entity_type_id` | uuid | - | - | - | YES | - |
| `erp_module_id` | uuid | - | - | - | YES | - |
| `operating_company_id` | uuid | - | - | - | YES | - |
| `current_version_id` | uuid | - | - | - | YES | - |
| `current_version_number` | integer | - | 32 | - | NO | 1 |
| `approval_workflow_id` | uuid | - | - | - | YES | - |
| `requires_approval` | boolean | - | - | - | NO | true |

### Foreign Keys

| Column | References |
|--------|------------|
| `project_id` | `projects.id` |
| `source_table_id` | `source_table_definitions.id` |
| `load_table_id` | `load_table_definitions.id` |
| `endpoint_id` | `oracle_fusion_endpoints.id` |
| `entity_type_id` | `entity_types.id` |
| `erp_module_id` | `erp_modules.id` |
| `operating_company_id` | `operating_companies.id` |
| `current_version_id` | `mapping_versions.id` |

### Indexes

- **source_to_load_mappings_pkey**
  ```sql
  CREATE UNIQUE INDEX source_to_load_mappings_pkey ON public.source_to_load_mappings USING btree (id)
  ```

- **uq_mapping_source_load_version**
  ```sql
  CREATE UNIQUE INDEX uq_mapping_source_load_version ON public.source_to_load_mappings USING btree (source_table_id, load_table_id, mapping_version)
  ```

- **idx_mapping_project**
  ```sql
  CREATE INDEX idx_mapping_project ON public.source_to_load_mappings USING btree (project_id)
  ```

- **idx_mapping_source**
  ```sql
  CREATE INDEX idx_mapping_source ON public.source_to_load_mappings USING btree (source_table_id)
  ```

- **idx_mapping_load**
  ```sql
  CREATE INDEX idx_mapping_load ON public.source_to_load_mappings USING btree (load_table_id)
  ```

- **idx_mapping_status**
  ```sql
  CREATE INDEX idx_mapping_status ON public.source_to_load_mappings USING btree (status)
  ```

- **ix_mapping_entity_type**
  ```sql
  CREATE INDEX ix_mapping_entity_type ON public.source_to_load_mappings USING btree (entity_type_id)
  ```

- **ix_mapping_erp_module**
  ```sql
  CREATE INDEX ix_mapping_erp_module ON public.source_to_load_mappings USING btree (erp_module_id)
  ```

- **ix_mapping_opco**
  ```sql
  CREATE INDEX ix_mapping_opco ON public.source_to_load_mappings USING btree (operating_company_id)
  ```

---

## system_settings

**Columns:** 14  
**Indexes:** 3  
**Foreign Keys:** 0  
**Row Count:** 79

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `category` | character varying | 50 | - | - | NO | - |
| `setting_key` | character varying | 100 | - | - | NO | - |
| `setting_value` | text | - | - | - | YES | - |
| `value_type` | character varying | 20 | - | - | NO | 'string'::character varying |
| `display_name` | character varying | 200 | - | - | YES | - |
| `description` | text | - | - | - | YES | - |
| `is_secret` | boolean | - | - | - | NO | false |
| `is_readonly` | boolean | - | - | - | NO | false |
| `select_options` | text | - | - | - | YES | - |
| `display_order` | integer | - | 32 | - | NO | 0 |
| `created_at` | timestamp without time zone | - | - | - | NO | now() |
| `updated_at` | timestamp without time zone | - | - | - | NO | now() |
| `updated_by` | character varying | 100 | - | - | YES | - |

### Indexes

- **system_settings_pkey**
  ```sql
  CREATE UNIQUE INDEX system_settings_pkey ON public.system_settings USING btree (id)
  ```

- **uq_system_settings_cat_key**
  ```sql
  CREATE UNIQUE INDEX uq_system_settings_cat_key ON public.system_settings USING btree (category, setting_key)
  ```

- **ix_system_settings_category**
  ```sql
  CREATE INDEX ix_system_settings_category ON public.system_settings USING btree (category)
  ```

---

## task_comments

**Columns:** 13  
**Indexes:** 3  
**Foreign Keys:** 2  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `task_id` | uuid | - | - | - | NO | - |
| `parent_comment_id` | uuid | - | - | - | YES | - |
| `comment_type` | USER-DEFINED | - | - | - | NO | 'comment'::commenttype |
| `comment_text` | text | - | - | - | NO | - |
| `mentions` | jsonb | - | - | - | YES | - |
| `old_status` | character varying | 50 | - | - | YES | - |
| `new_status` | character varying | 50 | - | - | YES | - |
| `attachments` | jsonb | - | - | - | YES | - |
| `created_by` | character varying | 100 | - | - | NO | - |
| `created_at` | timestamp without time zone | - | - | - | NO | now() |
| `updated_at` | timestamp without time zone | - | - | - | NO | now() |
| `is_deleted` | boolean | - | - | - | NO | false |

### Foreign Keys

| Column | References |
|--------|------------|
| `task_id` | `tasks.id` |
| `parent_comment_id` | `task_comments.id` |

### Indexes

- **task_comments_pkey**
  ```sql
  CREATE UNIQUE INDEX task_comments_pkey ON public.task_comments USING btree (id)
  ```

- **idx_task_comment_task_created**
  ```sql
  CREATE INDEX idx_task_comment_task_created ON public.task_comments USING btree (task_id, created_at)
  ```

- **idx_task_comment_parent**
  ```sql
  CREATE INDEX idx_task_comment_parent ON public.task_comments USING btree (parent_comment_id)
  ```

---

## task_dependencies

**Columns:** 7  
**Indexes:** 4  
**Foreign Keys:** 2  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `task_id` | uuid | - | - | - | NO | - |
| `depends_on_task_id` | uuid | - | - | - | NO | - |
| `dependency_type` | USER-DEFINED | - | - | - | NO | 'finish_to_start'::dependencytype |
| `notes` | text | - | - | - | YES | - |
| `created_by` | character varying | 100 | - | - | NO | - |
| `created_at` | timestamp without time zone | - | - | - | NO | now() |

### Foreign Keys

| Column | References |
|--------|------------|
| `task_id` | `tasks.id` |
| `depends_on_task_id` | `tasks.id` |

### Indexes

- **task_dependencies_pkey**
  ```sql
  CREATE UNIQUE INDEX task_dependencies_pkey ON public.task_dependencies USING btree (id)
  ```

- **uq_task_dependency**
  ```sql
  CREATE UNIQUE INDEX uq_task_dependency ON public.task_dependencies USING btree (task_id, depends_on_task_id)
  ```

- **idx_task_dep_task**
  ```sql
  CREATE INDEX idx_task_dep_task ON public.task_dependencies USING btree (task_id)
  ```

- **idx_task_dep_depends_on**
  ```sql
  CREATE INDEX idx_task_dep_depends_on ON public.task_dependencies USING btree (depends_on_task_id)
  ```

---

## task_history

**Columns:** 14  
**Indexes:** 4  
**Foreign Keys:** 1  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `task_id` | uuid | - | - | - | NO | - |
| `field_name` | character varying | 100 | - | - | NO | - |
| `old_value` | text | - | - | - | YES | - |
| `new_value` | text | - | - | - | YES | - |
| `old_value_json` | jsonb | - | - | - | YES | - |
| `new_value_json` | jsonb | - | - | - | YES | - |
| `change_type` | character varying | 50 | - | - | NO | - |
| `change_description` | text | - | - | - | YES | - |
| `changed_by` | character varying | 100 | - | - | NO | - |
| `changed_at` | timestamp without time zone | - | - | - | NO | now() |
| `ip_address` | character varying | 45 | - | - | YES | - |
| `user_agent` | character varying | 500 | - | - | YES | - |
| `meta_data` | jsonb | - | - | - | YES | '{}'::jsonb |

### Foreign Keys

| Column | References |
|--------|------------|
| `task_id` | `tasks.id` |

### Indexes

- **task_history_pkey**
  ```sql
  CREATE UNIQUE INDEX task_history_pkey ON public.task_history USING btree (id)
  ```

- **idx_task_history_task_time**
  ```sql
  CREATE INDEX idx_task_history_task_time ON public.task_history USING btree (task_id, changed_at)
  ```

- **idx_task_history_field**
  ```sql
  CREATE INDEX idx_task_history_field ON public.task_history USING btree (field_name)
  ```

- **idx_task_history_user**
  ```sql
  CREATE INDEX idx_task_history_user ON public.task_history USING btree (changed_by)
  ```

---

## tasks

**Columns:** 33  
**Indexes:** 13  
**Foreign Keys:** 8  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `task_number` | character varying | 50 | - | - | NO | - |
| `project_id` | uuid | - | - | - | NO | - |
| `wave_id` | uuid | - | - | - | YES | - |
| `operating_company_id` | uuid | - | - | - | YES | - |
| `erp_system_id` | uuid | - | - | - | YES | - |
| `erp_module_id` | uuid | - | - | - | YES | - |
| `entity_type_id` | uuid | - | - | - | YES | - |
| `sub_entity_type_id` | uuid | - | - | - | YES | - |
| `parent_task_id` | uuid | - | - | - | YES | - |
| `title` | character varying | 500 | - | - | NO | - |
| `description` | text | - | - | - | NO | - |
| `task_type` | USER-DEFINED | - | - | - | NO | - |
| `status` | USER-DEFINED | - | - | - | NO | 'todo'::taskstatus |
| `priority` | integer | - | 32 | - | NO | 3 |
| `source_type` | USER-DEFINED | - | - | - | YES | - |
| `source_id` | uuid | - | - | - | YES | - |
| `assigned_to` | character varying | 100 | - | - | YES | - |
| `assigned_at` | timestamp without time zone | - | - | - | YES | - |
| `due_date` | timestamp without time zone | - | - | - | YES | - |
| `estimated_hours` | integer | - | 32 | - | YES | - |
| `actual_hours` | integer | - | 32 | - | YES | - |
| `completion_pct` | integer | - | 32 | - | NO | 0 |
| `tags` | jsonb | - | - | - | YES | - |
| `watchers` | jsonb | - | - | - | YES | - |
| `attachments` | jsonb | - | - | - | YES | - |
| `created_at` | timestamp without time zone | - | - | - | NO | now() |
| `updated_at` | timestamp without time zone | - | - | - | NO | now() |
| `created_by` | character varying | 100 | - | - | NO | - |
| `updated_by` | character varying | 100 | - | - | NO | - |
| `is_deleted` | boolean | - | - | - | NO | false |
| `deleted_at` | timestamp without time zone | - | - | - | YES | - |
| `deleted_by` | character varying | 100 | - | - | YES | - |

### Foreign Keys

| Column | References |
|--------|------------|
| `project_id` | `projects.id` |
| `wave_id` | `waves.id` |
| `operating_company_id` | `operating_companies.id` |
| `erp_system_id` | `erp_systems.id` |
| `erp_module_id` | `erp_modules.id` |
| `entity_type_id` | `entity_types.id` |
| `sub_entity_type_id` | `entity_types.id` |
| `parent_task_id` | `tasks.id` |

### Indexes

- **tasks_pkey**
  ```sql
  CREATE UNIQUE INDEX tasks_pkey ON public.tasks USING btree (id)
  ```

- **tasks_task_number_key**
  ```sql
  CREATE UNIQUE INDEX tasks_task_number_key ON public.tasks USING btree (task_number)
  ```

- **idx_task_number**
  ```sql
  CREATE INDEX idx_task_number ON public.tasks USING btree (task_number)
  ```

- **idx_task_project_id**
  ```sql
  CREATE INDEX idx_task_project_id ON public.tasks USING btree (project_id)
  ```

- **idx_task_project_status**
  ```sql
  CREATE INDEX idx_task_project_status ON public.tasks USING btree (project_id, status)
  ```

- **idx_task_wave_id**
  ```sql
  CREATE INDEX idx_task_wave_id ON public.tasks USING btree (wave_id)
  ```

- **idx_task_assigned_status**
  ```sql
  CREATE INDEX idx_task_assigned_status ON public.tasks USING btree (assigned_to, status)
  ```

- **idx_task_created**
  ```sql
  CREATE INDEX idx_task_created ON public.tasks USING btree (created_at)
  ```

- **idx_task_parent**
  ```sql
  CREATE INDEX idx_task_parent ON public.tasks USING btree (parent_task_id)
  ```

- **idx_task_source**
  ```sql
  CREATE INDEX idx_task_source ON public.tasks USING btree (source_type, source_id)
  ```

- **idx_tasks_opco**
  ```sql
  CREATE INDEX idx_tasks_opco ON public.tasks USING btree (operating_company_id)
  ```

- **idx_tasks_erp_system**
  ```sql
  CREATE INDEX idx_tasks_erp_system ON public.tasks USING btree (erp_system_id)
  ```

- **idx_tasks_entity_type**
  ```sql
  CREATE INDEX idx_tasks_entity_type ON public.tasks USING btree (entity_type_id)
  ```

---

## transform_operations

**Columns:** 21  
**Indexes:** 8  
**Foreign Keys:** 1  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `transform_set_id` | uuid | - | - | - | NO | - |
| `step_order` | integer | - | 32 | - | NO | - |
| `operation_type` | USER-DEFINED | - | - | - | NO | - |
| `operation_name` | character varying | 255 | - | - | NO | - |
| `description` | text | - | - | - | YES | - |
| `scope_type` | USER-DEFINED | - | - | - | NO | - |
| `scope_filter_expression` | text | - | - | - | YES | - |
| `scope_row_ids` | json | - | - | - | YES | - |
| `parameters` | json | - | - | - | NO | - |
| `is_executed` | boolean | - | - | - | NO | - |
| `execution_order` | integer | - | 32 | - | YES | - |
| `rows_affected` | integer | - | 32 | - | NO | - |
| `execution_error` | text | - | - | - | YES | - |
| `is_valid` | boolean | - | - | - | NO | - |
| `validation_errors` | json | - | - | - | YES | - |
| `metadata` | json | - | - | - | YES | - |
| `id` | uuid | - | - | - | NO | - |
| `created_at` | timestamp with time zone | - | - | - | NO | now() |
| `updated_at` | timestamp with time zone | - | - | - | NO | now() |
| `created_by` | uuid | - | - | - | YES | - |
| `updated_by` | uuid | - | - | - | YES | - |

### Foreign Keys

| Column | References |
|--------|------------|
| `transform_set_id` | `transform_sets.id` |

### Indexes

- **transform_operations_pkey**
  ```sql
  CREATE UNIQUE INDEX transform_operations_pkey ON public.transform_operations USING btree (id)
  ```

- **uq_step_order_per_set**
  ```sql
  CREATE UNIQUE INDEX uq_step_order_per_set ON public.transform_operations USING btree (transform_set_id, step_order)
  ```

- **idx_transform_operations_type**
  ```sql
  CREATE INDEX idx_transform_operations_type ON public.transform_operations USING btree (operation_type)
  ```

- **ix_transform_operations_transform_set_id**
  ```sql
  CREATE INDEX ix_transform_operations_transform_set_id ON public.transform_operations USING btree (transform_set_id)
  ```

- **ix_transform_operations_created_by**
  ```sql
  CREATE INDEX ix_transform_operations_created_by ON public.transform_operations USING btree (created_by)
  ```

- **ix_transform_operations_updated_by**
  ```sql
  CREATE INDEX ix_transform_operations_updated_by ON public.transform_operations USING btree (updated_by)
  ```

- **ix_transform_operations_updated_at**
  ```sql
  CREATE INDEX ix_transform_operations_updated_at ON public.transform_operations USING btree (updated_at)
  ```

- **ix_transform_operations_created_at**
  ```sql
  CREATE INDEX ix_transform_operations_created_at ON public.transform_operations USING btree (created_at)
  ```

---

## transform_sets

**Columns:** 20  
**Indexes:** 11  
**Foreign Keys:** 3  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `dataset_id` | uuid | - | - | - | NO | - |
| `parent_version_id` | uuid | - | - | - | NO | - |
| `template_id` | uuid | - | - | - | YES | - |
| `set_name` | character varying | 255 | - | - | NO | - |
| `description` | text | - | - | - | YES | - |
| `status` | USER-DEFINED | - | - | - | NO | - |
| `job_id` | character varying | 100 | - | - | YES | - |
| `execution_started_at` | timestamp with time zone | - | - | - | YES | - |
| `execution_completed_at` | timestamp with time zone | - | - | - | YES | - |
| `execution_duration_ms` | integer | - | 32 | - | YES | - |
| `execution_error` | text | - | - | - | YES | - |
| `operations_count` | integer | - | 32 | - | NO | - |
| `rows_processed` | integer | - | 32 | - | NO | - |
| `rows_affected` | integer | - | 32 | - | NO | - |
| `metadata` | json | - | - | - | YES | - |
| `id` | uuid | - | - | - | NO | - |
| `created_at` | timestamp with time zone | - | - | - | NO | now() |
| `updated_at` | timestamp with time zone | - | - | - | NO | now() |
| `created_by` | uuid | - | - | - | YES | - |
| `updated_by` | uuid | - | - | - | YES | - |

### Foreign Keys

| Column | References |
|--------|------------|
| `dataset_id` | `datasets.id` |
| `parent_version_id` | `dataset_versions.id` |
| `template_id` | `transform_templates.id` |

### Indexes

- **transform_sets_pkey**
  ```sql
  CREATE UNIQUE INDEX transform_sets_pkey ON public.transform_sets USING btree (id)
  ```

- **ix_transform_sets_job_id**
  ```sql
  CREATE INDEX ix_transform_sets_job_id ON public.transform_sets USING btree (job_id)
  ```

- **ix_transform_sets_updated_at**
  ```sql
  CREATE INDEX ix_transform_sets_updated_at ON public.transform_sets USING btree (updated_at)
  ```

- **ix_transform_sets_updated_by**
  ```sql
  CREATE INDEX ix_transform_sets_updated_by ON public.transform_sets USING btree (updated_by)
  ```

- **idx_transform_sets_status**
  ```sql
  CREATE INDEX idx_transform_sets_status ON public.transform_sets USING btree (status)
  ```

- **ix_transform_sets_dataset_id**
  ```sql
  CREATE INDEX ix_transform_sets_dataset_id ON public.transform_sets USING btree (dataset_id)
  ```

- **ix_transform_sets_created_at**
  ```sql
  CREATE INDEX ix_transform_sets_created_at ON public.transform_sets USING btree (created_at)
  ```

- **ix_transform_sets_created_by**
  ```sql
  CREATE INDEX ix_transform_sets_created_by ON public.transform_sets USING btree (created_by)
  ```

- **idx_transform_sets_job**
  ```sql
  CREATE INDEX idx_transform_sets_job ON public.transform_sets USING btree (job_id)
  ```

- **ix_transform_sets_parent_version_id**
  ```sql
  CREATE INDEX ix_transform_sets_parent_version_id ON public.transform_sets USING btree (parent_version_id)
  ```

- **ix_transform_sets_template_id**
  ```sql
  CREATE INDEX ix_transform_sets_template_id ON public.transform_sets USING btree (template_id)
  ```

---

## transform_templates

**Columns:** 18  
**Indexes:** 9  
**Foreign Keys:** 3  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `project_id` | uuid | - | - | - | NO | - |
| `source_transform_set_id` | uuid | - | - | - | YES | - |
| `decision_id` | uuid | - | - | - | YES | - |
| `template_code` | character varying | 100 | - | - | NO | - |
| `template_name` | character varying | 255 | - | - | NO | - |
| `description` | text | - | - | - | YES | - |
| `domain` | character varying | 100 | - | - | YES | - |
| `entity_type` | character varying | 100 | - | - | YES | - |
| `operations_definition` | json | - | - | - | NO | - |
| `is_active` | boolean | - | - | - | NO | - |
| `usage_count` | integer | - | 32 | - | NO | - |
| `last_used_at` | timestamp with time zone | - | - | - | YES | - |
| `metadata` | json | - | - | - | YES | - |
| `id` | uuid | - | - | - | NO | - |
| `created_at` | timestamp with time zone | - | - | - | NO | now() |
| `updated_at` | timestamp with time zone | - | - | - | NO | now() |
| `created_by` | uuid | - | - | - | YES | - |
| `updated_by` | uuid | - | - | - | YES | - |

### Foreign Keys

| Column | References |
|--------|------------|
| `project_id` | `projects.id` |
| `source_transform_set_id` | `transform_sets.id` |
| `decision_id` | `decisions.id` |

### Indexes

- **transform_templates_pkey**
  ```sql
  CREATE UNIQUE INDEX transform_templates_pkey ON public.transform_templates USING btree (id)
  ```

- **uq_template_code_per_project**
  ```sql
  CREATE UNIQUE INDEX uq_template_code_per_project ON public.transform_templates USING btree (project_id, template_code)
  ```

- **ix_transform_templates_project_id**
  ```sql
  CREATE INDEX ix_transform_templates_project_id ON public.transform_templates USING btree (project_id)
  ```

- **ix_transform_templates_created_by**
  ```sql
  CREATE INDEX ix_transform_templates_created_by ON public.transform_templates USING btree (created_by)
  ```

- **ix_transform_templates_decision_id**
  ```sql
  CREATE INDEX ix_transform_templates_decision_id ON public.transform_templates USING btree (decision_id)
  ```

- **idx_transform_templates_domain**
  ```sql
  CREATE INDEX idx_transform_templates_domain ON public.transform_templates USING btree (domain)
  ```

- **ix_transform_templates_created_at**
  ```sql
  CREATE INDEX ix_transform_templates_created_at ON public.transform_templates USING btree (created_at)
  ```

- **ix_transform_templates_updated_at**
  ```sql
  CREATE INDEX ix_transform_templates_updated_at ON public.transform_templates USING btree (updated_at)
  ```

- **ix_transform_templates_updated_by**
  ```sql
  CREATE INDEX ix_transform_templates_updated_by ON public.transform_templates USING btree (updated_by)
  ```

---

## transformation_results

**Columns:** 40  
**Indexes:** 12  
**Foreign Keys:** 1  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `file_id` | uuid | - | - | - | NO | - |
| `execution_id` | uuid | - | - | - | YES | - |
| `execution_timestamp` | timestamp with time zone | - | - | - | NO | now() |
| `transformation_type` | character varying | 100 | - | - | NO | - |
| `entity_types` | jsonb | - | - | - | YES | - |
| `configuration` | jsonb | - | - | - | YES | - |
| `records_total` | integer | - | 32 | - | YES | - |
| `records_processed` | integer | - | 32 | - | YES | - |
| `records_modified` | integer | - | 32 | - | YES | - |
| `records_unchanged` | integer | - | 32 | - | YES | - |
| `records_failed` | integer | - | 32 | - | YES | - |
| `rules_applied_count` | integer | - | 32 | - | YES | - |
| `rules_execution_summary` | jsonb | - | - | - | YES | - |
| `rules_list` | jsonb | - | - | - | YES | - |
| `rules_timing_details` | jsonb | - | - | - | YES | - |
| `slowest_rules` | jsonb | - | - | - | YES | - |
| `most_effective_rules` | jsonb | - | - | - | YES | - |
| `timing_breakdown` | jsonb | - | - | - | YES | - |
| `quality_before` | jsonb | - | - | - | YES | - |
| `quality_after` | jsonb | - | - | - | YES | - |
| `quality_improvement` | jsonb | - | - | - | YES | - |
| `execution_started_at` | timestamp with time zone | - | - | - | YES | - |
| `execution_completed_at` | timestamp with time zone | - | - | - | YES | - |
| `execution_duration_ms` | integer | - | 32 | - | YES | - |
| `processing_rate_records_per_sec` | numeric | - | 10 | 2 | YES | - |
| `fields_modified` | jsonb | - | - | - | YES | - |
| `modifications_by_rule` | jsonb | - | - | - | YES | - |
| `field_processing_times` | jsonb | - | - | - | YES | - |
| `execution_status` | character varying | 50 | - | - | NO | 'queued'::character varying |
| `error_message` | text | - | - | - | YES | - |
| `error_details` | jsonb | - | - | - | YES | - |
| `warnings` | jsonb | - | - | - | YES | - |
| `executed_by` | uuid | - | - | - | YES | - |
| `execution_mode` | character varying | 50 | - | - | YES | - |
| `created_at` | timestamp with time zone | - | - | - | NO | now() |
| `created_by` | uuid | - | - | - | YES | - |
| `metadata` | jsonb | - | - | - | YES | - |
| `ruleset_version` | character varying | 50 | - | - | YES | - |
| `engine_version` | character varying | 50 | - | - | YES | - |

### Foreign Keys

| Column | References |
|--------|------------|
| `file_id` | `file_catalog.file_id` |

### Indexes

- **transformation_results_pkey**
  ```sql
  CREATE UNIQUE INDEX transformation_results_pkey ON public.transformation_results USING btree (id)
  ```

- **ix_transformation_results_execution_status**
  ```sql
  CREATE INDEX ix_transformation_results_execution_status ON public.transformation_results USING btree (execution_status)
  ```

- **ix_transformation_results_execution_id**
  ```sql
  CREATE INDEX ix_transformation_results_execution_id ON public.transformation_results USING btree (execution_id)
  ```

- **ix_transformation_results_execution_timestamp**
  ```sql
  CREATE INDEX ix_transformation_results_execution_timestamp ON public.transformation_results USING btree (execution_timestamp)
  ```

- **ix_transformation_results_file_id**
  ```sql
  CREATE INDEX ix_transformation_results_file_id ON public.transformation_results USING btree (file_id)
  ```

- **idx_transformation_results_file_id**
  ```sql
  CREATE INDEX idx_transformation_results_file_id ON public.transformation_results USING btree (file_id)
  ```

- **idx_transformation_results_execution_id**
  ```sql
  CREATE INDEX idx_transformation_results_execution_id ON public.transformation_results USING btree (execution_id)
  ```

- **idx_transformation_results_execution_timestamp**
  ```sql
  CREATE INDEX idx_transformation_results_execution_timestamp ON public.transformation_results USING btree (execution_timestamp)
  ```

- **idx_transformation_results_execution_status**
  ```sql
  CREATE INDEX idx_transformation_results_execution_status ON public.transformation_results USING btree (execution_status)
  ```

- **idx_transformation_results_transformation_type**
  ```sql
  CREATE INDEX idx_transformation_results_transformation_type ON public.transformation_results USING btree (transformation_type)
  ```

- **idx_transformation_results_file_status**
  ```sql
  CREATE INDEX idx_transformation_results_file_status ON public.transformation_results USING btree (file_id, execution_status)
  ```

- **idx_transformation_results_performance**
  ```sql
  CREATE INDEX idx_transformation_results_performance ON public.transformation_results USING btree (execution_timestamp, execution_duration_ms)
  ```

---

## user_roles

**Columns:** 16  
**Indexes:** 13  
**Foreign Keys:** 6  
**Row Count:** 16

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | - |
| `user_id` | uuid | - | - | - | NO | - |
| `role_id` | uuid | - | - | - | NO | - |
| `project_id` | uuid | - | - | - | YES | - |
| `wave_id` | uuid | - | - | - | YES | - |
| `valid_from` | timestamp without time zone | - | - | - | NO | now() |
| `valid_until` | timestamp without time zone | - | - | - | YES | - |
| `assigned_by` | uuid | - | - | - | YES | - |
| `assigned_at` | timestamp without time zone | - | - | - | NO | now() |
| `notes` | text | - | - | - | YES | - |
| `is_primary` | boolean | - | - | - | NO | false |
| `is_active` | boolean | - | - | - | NO | true |
| `created_at` | timestamp with time zone | - | - | - | NO | now() |
| `updated_at` | timestamp with time zone | - | - | - | NO | now() |
| `created_by` | uuid | - | - | - | YES | - |
| `updated_by` | uuid | - | - | - | YES | - |

### Foreign Keys

| Column | References |
|--------|------------|
| `user_id` | `users.id` |
| `role_id` | `roles.id` |
| `project_id` | `projects.id` |
| `wave_id` | `waves.id` |
| `created_by` | `users.id` |
| `updated_by` | `users.id` |

### Indexes

- **user_roles_pkey**
  ```sql
  CREATE UNIQUE INDEX user_roles_pkey ON public.user_roles USING btree (id)
  ```

- **uq_user_role_project_wave**
  ```sql
  CREATE UNIQUE INDEX uq_user_role_project_wave ON public.user_roles USING btree (user_id, role_id, project_id, wave_id)
  ```

- **idx_user_roles_user_id**
  ```sql
  CREATE INDEX idx_user_roles_user_id ON public.user_roles USING btree (user_id)
  ```

- **idx_user_roles_role_id**
  ```sql
  CREATE INDEX idx_user_roles_role_id ON public.user_roles USING btree (role_id)
  ```

- **idx_user_roles_project_id**
  ```sql
  CREATE INDEX idx_user_roles_project_id ON public.user_roles USING btree (project_id)
  ```

- **idx_user_roles_wave_id**
  ```sql
  CREATE INDEX idx_user_roles_wave_id ON public.user_roles USING btree (wave_id)
  ```

- **idx_user_roles_valid_from**
  ```sql
  CREATE INDEX idx_user_roles_valid_from ON public.user_roles USING btree (valid_from)
  ```

- **idx_user_roles_valid_until**
  ```sql
  CREATE INDEX idx_user_roles_valid_until ON public.user_roles USING btree (valid_until)
  ```

- **idx_user_roles_is_active**
  ```sql
  CREATE INDEX idx_user_roles_is_active ON public.user_roles USING btree (is_active)
  ```

- **idx_user_roles_created_at**
  ```sql
  CREATE INDEX idx_user_roles_created_at ON public.user_roles USING btree (created_at)
  ```

- **idx_user_roles_updated_at**
  ```sql
  CREATE INDEX idx_user_roles_updated_at ON public.user_roles USING btree (updated_at)
  ```

- **idx_user_roles_created_by**
  ```sql
  CREATE INDEX idx_user_roles_created_by ON public.user_roles USING btree (created_by)
  ```

- **idx_user_roles_updated_by**
  ```sql
  CREATE INDEX idx_user_roles_updated_by ON public.user_roles USING btree (updated_by)
  ```

---

## users

**Columns:** 18  
**Indexes:** 7  
**Foreign Keys:** 0  
**Row Count:** 1

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | - |
| `username` | character varying | 100 | - | - | NO | - |
| `email` | character varying | 200 | - | - | NO | - |
| `password_hash` | character varying | 255 | - | - | NO | - |
| `full_name` | character varying | 200 | - | - | NO | - |
| `department` | character varying | 100 | - | - | YES | - |
| `phone` | character varying | 50 | - | - | YES | - |
| `location` | character varying | 100 | - | - | YES | - |
| `is_active` | boolean | - | - | - | NO | true |
| `is_superuser` | boolean | - | - | - | NO | false |
| `created_at` | timestamp without time zone | - | - | - | NO | now() |
| `created_by` | character varying | 100 | - | - | YES | - |
| `updated_at` | timestamp without time zone | - | - | - | NO | now() |
| `updated_by` | character varying | 100 | - | - | YES | - |
| `last_login_at` | timestamp without time zone | - | - | - | YES | - |
| `avatar_url` | character varying | 500 | - | - | YES | - |
| `timezone` | character varying | 50 | - | - | YES | 'UTC'::character varying |
| `preferences` | jsonb | - | - | - | YES | - |

### Indexes

- **users_pkey**
  ```sql
  CREATE UNIQUE INDEX users_pkey ON public.users USING btree (id)
  ```

- **users_username_key**
  ```sql
  CREATE UNIQUE INDEX users_username_key ON public.users USING btree (username)
  ```

- **users_email_key**
  ```sql
  CREATE UNIQUE INDEX users_email_key ON public.users USING btree (email)
  ```

- **idx_users_email**
  ```sql
  CREATE INDEX idx_users_email ON public.users USING btree (email)
  ```

- **idx_users_username**
  ```sql
  CREATE INDEX idx_users_username ON public.users USING btree (username)
  ```

- **idx_users_is_active**
  ```sql
  CREATE INDEX idx_users_is_active ON public.users USING btree (is_active)
  ```

- **idx_users_created_at**
  ```sql
  CREATE INDEX idx_users_created_at ON public.users USING btree (created_at)
  ```

---

## version_column_tags

**Columns:** 9  
**Indexes:** 8  
**Foreign Keys:** 2  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `column_id` | uuid | - | - | - | NO | - |
| `tag_id` | uuid | - | - | - | NO | - |
| `confidence_score` | double precision | - | 53 | - | YES | - |
| `is_primary` | boolean | - | - | - | NO | - |
| `id` | uuid | - | - | - | NO | - |
| `created_at` | timestamp with time zone | - | - | - | NO | now() |
| `updated_at` | timestamp with time zone | - | - | - | NO | now() |
| `created_by` | uuid | - | - | - | YES | - |
| `updated_by` | uuid | - | - | - | YES | - |

### Foreign Keys

| Column | References |
|--------|------------|
| `column_id` | `version_columns.id` |
| `tag_id` | `column_tags.id` |

### Indexes

- **version_column_tags_pkey**
  ```sql
  CREATE UNIQUE INDEX version_column_tags_pkey ON public.version_column_tags USING btree (id)
  ```

- **uq_column_tag**
  ```sql
  CREATE UNIQUE INDEX uq_column_tag ON public.version_column_tags USING btree (column_id, tag_id)
  ```

- **ix_version_column_tags_column_id**
  ```sql
  CREATE INDEX ix_version_column_tags_column_id ON public.version_column_tags USING btree (column_id)
  ```

- **ix_version_column_tags_created_at**
  ```sql
  CREATE INDEX ix_version_column_tags_created_at ON public.version_column_tags USING btree (created_at)
  ```

- **ix_version_column_tags_created_by**
  ```sql
  CREATE INDEX ix_version_column_tags_created_by ON public.version_column_tags USING btree (created_by)
  ```

- **ix_version_column_tags_tag_id**
  ```sql
  CREATE INDEX ix_version_column_tags_tag_id ON public.version_column_tags USING btree (tag_id)
  ```

- **ix_version_column_tags_updated_at**
  ```sql
  CREATE INDEX ix_version_column_tags_updated_at ON public.version_column_tags USING btree (updated_at)
  ```

- **ix_version_column_tags_updated_by**
  ```sql
  CREATE INDEX ix_version_column_tags_updated_by ON public.version_column_tags USING btree (updated_by)
  ```

---

## version_columns

**Columns:** 21  
**Indexes:** 8  
**Foreign Keys:** 2  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `version_id` | uuid | - | - | - | NO | - |
| `logical_column_key` | character varying | 100 | - | - | NO | - |
| `source_column_name` | character varying | 255 | - | - | NO | - |
| `display_name` | character varying | 255 | - | - | NO | - |
| `ordinal_position` | integer | - | 32 | - | NO | - |
| `data_type` | USER-DEFINED | - | - | - | NO | - |
| `format_hint` | character varying | 100 | - | - | YES | - |
| `is_active` | boolean | - | - | - | NO | - |
| `is_required` | boolean | - | - | - | NO | - |
| `parent_column_id` | uuid | - | - | - | YES | - |
| `derivation_expression` | text | - | - | - | YES | - |
| `null_count` | bigint | - | 64 | - | NO | - |
| `null_percentage` | double precision | - | 53 | - | YES | - |
| `distinct_count` | bigint | - | 64 | - | YES | - |
| `min_length` | integer | - | 32 | - | YES | - |
| `max_length` | integer | - | 32 | - | YES | - |
| `pattern_summary` | json | - | - | - | YES | - |
| `metadata` | json | - | - | - | YES | - |
| `id` | uuid | - | - | - | NO | - |
| `created_at` | timestamp with time zone | - | - | - | NO | now() |
| `updated_at` | timestamp with time zone | - | - | - | NO | now() |

### Foreign Keys

| Column | References |
|--------|------------|
| `version_id` | `dataset_versions.id` |
| `parent_column_id` | `version_columns.id` |

### Indexes

- **version_columns_pkey**
  ```sql
  CREATE UNIQUE INDEX version_columns_pkey ON public.version_columns USING btree (id)
  ```

- **uq_column_key_per_version**
  ```sql
  CREATE UNIQUE INDEX uq_column_key_per_version ON public.version_columns USING btree (version_id, logical_column_key)
  ```

- **idx_version_columns_active**
  ```sql
  CREATE INDEX idx_version_columns_active ON public.version_columns USING btree (is_active)
  ```

- **ix_version_columns_version_id**
  ```sql
  CREATE INDEX ix_version_columns_version_id ON public.version_columns USING btree (version_id)
  ```

- **ix_version_columns_updated_at**
  ```sql
  CREATE INDEX ix_version_columns_updated_at ON public.version_columns USING btree (updated_at)
  ```

- **idx_version_columns_position**
  ```sql
  CREATE INDEX idx_version_columns_position ON public.version_columns USING btree (ordinal_position)
  ```

- **ix_version_columns_created_at**
  ```sql
  CREATE INDEX ix_version_columns_created_at ON public.version_columns USING btree (created_at)
  ```

- **ix_version_columns_parent_column_id**
  ```sql
  CREATE INDEX ix_version_columns_parent_column_id ON public.version_columns USING btree (parent_column_id)
  ```

---

## version_rows

**Columns:** 12  
**Indexes:** 12  
**Foreign Keys:** 2  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `version_id` | uuid | - | - | - | NO | - |
| `row_number` | bigint | - | 64 | - | NO | - |
| `row_data` | jsonb | - | - | - | NO | - |
| `source_file_row_number` | bigint | - | 64 | - | YES | - |
| `row_hash` | character varying | 64 | - | - | YES | - |
| `parent_row_id` | uuid | - | - | - | YES | - |
| `is_active` | boolean | - | - | - | NO | - |
| `has_anomalies` | boolean | - | - | - | NO | - |
| `has_overrides` | boolean | - | - | - | NO | - |
| `id` | uuid | - | - | - | NO | - |
| `created_at` | timestamp with time zone | - | - | - | NO | now() |
| `updated_at` | timestamp with time zone | - | - | - | NO | now() |

### Foreign Keys

| Column | References |
|--------|------------|
| `version_id` | `dataset_versions.id` |
| `parent_row_id` | `version_rows.id` |

### Indexes

- **version_rows_pkey**
  ```sql
  CREATE UNIQUE INDEX version_rows_pkey ON public.version_rows USING btree (id)
  ```

- **uq_row_number_per_version**
  ```sql
  CREATE UNIQUE INDEX uq_row_number_per_version ON public.version_rows USING btree (version_id, row_number)
  ```

- **idx_version_rows_anomalies**
  ```sql
  CREATE INDEX idx_version_rows_anomalies ON public.version_rows USING btree (has_anomalies)
  ```

- **ix_version_rows_updated_at**
  ```sql
  CREATE INDEX ix_version_rows_updated_at ON public.version_rows USING btree (updated_at)
  ```

- **idx_version_rows_hash**
  ```sql
  CREATE INDEX idx_version_rows_hash ON public.version_rows USING btree (row_hash)
  ```

- **idx_version_rows_anomalies_active**
  ```sql
  CREATE INDEX idx_version_rows_anomalies_active ON public.version_rows USING btree (version_id, has_anomalies) WHERE (has_anomalies = true)
  ```

- **ix_version_rows_parent_row_id**
  ```sql
  CREATE INDEX ix_version_rows_parent_row_id ON public.version_rows USING btree (parent_row_id)
  ```

- **ix_version_rows_created_at**
  ```sql
  CREATE INDEX ix_version_rows_created_at ON public.version_rows USING btree (created_at)
  ```

- **idx_version_rows_active**
  ```sql
  CREATE INDEX idx_version_rows_active ON public.version_rows USING btree (is_active)
  ```

- **ix_version_rows_version_id**
  ```sql
  CREATE INDEX ix_version_rows_version_id ON public.version_rows USING btree (version_id)
  ```

- **ix_version_rows_row_hash**
  ```sql
  CREATE INDEX ix_version_rows_row_hash ON public.version_rows USING btree (row_hash)
  ```

- **idx_version_rows_version**
  ```sql
  CREATE INDEX idx_version_rows_version ON public.version_rows USING btree (version_id)
  ```

---

## wave_entity_assignments

**Columns:** 12  
**Indexes:** 7  
**Foreign Keys:** 3  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `wave_id` | uuid | - | - | - | NO | - |
| `entity_type_id` | uuid | - | - | - | NO | - |
| `operating_company_id` | uuid | - | - | - | YES | - |
| `status` | character varying | 20 | - | - | NO | 'active'::character varying |
| `priority` | integer | - | 32 | - | YES | 0 |
| `scope_notes` | text | - | - | - | YES | - |
| `target_record_count` | integer | - | 32 | - | YES | - |
| `assigned_by` | uuid | - | - | - | YES | - |
| `assigned_at` | timestamp with time zone | - | - | - | NO | now() |
| `created_at` | timestamp with time zone | - | - | - | NO | now() |
| `updated_at` | timestamp with time zone | - | - | - | NO | now() |

### Foreign Keys

| Column | References |
|--------|------------|
| `wave_id` | `waves.id` |
| `entity_type_id` | `entity_types.id` |
| `operating_company_id` | `operating_companies.id` |

### Indexes

- **wave_entity_assignments_pkey**
  ```sql
  CREATE UNIQUE INDEX wave_entity_assignments_pkey ON public.wave_entity_assignments USING btree (id)
  ```

- **uq_wave_entity_assignment**
  ```sql
  CREATE UNIQUE INDEX uq_wave_entity_assignment ON public.wave_entity_assignments USING btree (wave_id, entity_type_id, operating_company_id)
  ```

- **ix_wave_entity_wave_id**
  ```sql
  CREATE INDEX ix_wave_entity_wave_id ON public.wave_entity_assignments USING btree (wave_id)
  ```

- **ix_wave_entity_entity_type_id**
  ```sql
  CREATE INDEX ix_wave_entity_entity_type_id ON public.wave_entity_assignments USING btree (entity_type_id)
  ```

- **ix_wave_entity_opco_id**
  ```sql
  CREATE INDEX ix_wave_entity_opco_id ON public.wave_entity_assignments USING btree (operating_company_id)
  ```

- **ix_wave_entity_status**
  ```sql
  CREATE INDEX ix_wave_entity_status ON public.wave_entity_assignments USING btree (status)
  ```

- **ix_wave_entity_priority**
  ```sql
  CREATE INDEX ix_wave_entity_priority ON public.wave_entity_assignments USING btree (priority)
  ```

---

## wave_opco_assignments

**Columns:** 8  
**Indexes:** 5  
**Foreign Keys:** 2  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | gen_random_uuid() |
| `wave_id` | uuid | - | - | - | NO | - |
| `operating_company_id` | uuid | - | - | - | NO | - |
| `is_active` | boolean | - | - | - | NO | true |
| `assigned_by` | uuid | - | - | - | YES | - |
| `notes` | text | - | - | - | YES | - |
| `created_at` | timestamp with time zone | - | - | - | NO | now() |
| `updated_at` | timestamp with time zone | - | - | - | NO | now() |

### Foreign Keys

| Column | References |
|--------|------------|
| `wave_id` | `waves.id` |
| `operating_company_id` | `operating_companies.id` |

### Indexes

- **wave_opco_assignments_pkey**
  ```sql
  CREATE UNIQUE INDEX wave_opco_assignments_pkey ON public.wave_opco_assignments USING btree (id)
  ```

- **uq_wave_opco_assignment**
  ```sql
  CREATE UNIQUE INDEX uq_wave_opco_assignment ON public.wave_opco_assignments USING btree (wave_id, operating_company_id)
  ```

- **ix_wave_opco_wave_id**
  ```sql
  CREATE INDEX ix_wave_opco_wave_id ON public.wave_opco_assignments USING btree (wave_id)
  ```

- **ix_wave_opco_opco_id**
  ```sql
  CREATE INDEX ix_wave_opco_opco_id ON public.wave_opco_assignments USING btree (operating_company_id)
  ```

- **ix_wave_opco_active**
  ```sql
  CREATE INDEX ix_wave_opco_active ON public.wave_opco_assignments USING btree (is_active)
  ```

---

## waves

**Columns:** 16  
**Indexes:** 8  
**Foreign Keys:** 1  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `project_id` | uuid | - | - | - | NO | - |
| `wave_code` | character varying | 50 | - | - | NO | - |
| `wave_name` | character varying | 255 | - | - | NO | - |
| `wave_number` | integer | - | 32 | - | NO | - |
| `description` | text | - | - | - | YES | - |
| `planned_start_date` | date | - | - | - | YES | - |
| `planned_end_date` | date | - | - | - | YES | - |
| `actual_start_date` | date | - | - | - | YES | - |
| `actual_end_date` | date | - | - | - | YES | - |
| `status` | USER-DEFINED | - | - | - | NO | - |
| `metadata` | json | - | - | - | YES | - |
| `id` | uuid | - | - | - | NO | - |
| `created_at` | timestamp with time zone | - | - | - | NO | now() |
| `updated_at` | timestamp with time zone | - | - | - | NO | now() |
| `created_by` | uuid | - | - | - | YES | - |
| `updated_by` | uuid | - | - | - | YES | - |

### Foreign Keys

| Column | References |
|--------|------------|
| `project_id` | `projects.id` |

### Indexes

- **waves_pkey**
  ```sql
  CREATE UNIQUE INDEX waves_pkey ON public.waves USING btree (id)
  ```

- **uq_wave_code_per_project**
  ```sql
  CREATE UNIQUE INDEX uq_wave_code_per_project ON public.waves USING btree (project_id, wave_code)
  ```

- **idx_waves_status**
  ```sql
  CREATE INDEX idx_waves_status ON public.waves USING btree (status)
  ```

- **ix_waves_updated_at**
  ```sql
  CREATE INDEX ix_waves_updated_at ON public.waves USING btree (updated_at)
  ```

- **ix_waves_created_at**
  ```sql
  CREATE INDEX ix_waves_created_at ON public.waves USING btree (created_at)
  ```

- **ix_waves_project_id**
  ```sql
  CREATE INDEX ix_waves_project_id ON public.waves USING btree (project_id)
  ```

- **ix_waves_updated_by**
  ```sql
  CREATE INDEX ix_waves_updated_by ON public.waves USING btree (updated_by)
  ```

- **ix_waves_created_by**
  ```sql
  CREATE INDEX ix_waves_created_by ON public.waves USING btree (created_by)
  ```

---

## workflow_sign_offs

**Columns:** 26  
**Indexes:** 8  
**Foreign Keys:** 6  
**Row Count:** 0

**Primary Key:** `id`

### Columns

| Column | Type | Length | Precision | Scale | Nullable | Default |
|--------|------|--------|-----------|-------|----------|----------|
| `id` | uuid | - | - | - | NO | - |
| `project_id` | uuid | - | - | - | NO | - |
| `wave_id` | uuid | - | - | - | YES | - |
| `dataset_id` | uuid | - | - | - | YES | - |
| `load_job_id` | uuid | - | - | - | YES | - |
| `reconciliation_id` | uuid | - | - | - | YES | - |
| `stage` | character varying | 50 | - | - | NO | - |
| `role` | character varying | 50 | - | - | NO | - |
| `status` | character varying | 20 | - | - | NO | 'PENDING'::character varying |
| `signed_by` | character varying | 100 | - | - | YES | - |
| `signed_by_email` | character varying | 200 | - | - | YES | - |
| `signed_at` | timestamp without time zone | - | - | - | YES | - |
| `comments` | text | - | - | - | YES | - |
| `rejection_reason` | text | - | - | - | YES | - |
| `prerequisites_met` | boolean | - | - | - | NO | false |
| `can_proceed` | boolean | - | - | - | NO | false |
| `evidence` | jsonb | - | - | - | YES | - |
| `metrics` | jsonb | - | - | - | YES | - |
| `valid_from` | timestamp without time zone | - | - | - | YES | - |
| `valid_until` | timestamp without time zone | - | - | - | YES | - |
| `sequence_number` | integer | - | 32 | - | YES | - |
| `parent_sign_off_id` | uuid | - | - | - | YES | - |
| `created_at` | timestamp without time zone | - | - | - | NO | now() |
| `created_by` | character varying | 100 | - | - | NO | 'system'::character varying |
| `updated_at` | timestamp without time zone | - | - | - | NO | now() |
| `updated_by` | character varying | 100 | - | - | YES | - |

### Foreign Keys

| Column | References |
|--------|------------|
| `project_id` | `projects.id` |
| `wave_id` | `waves.id` |
| `dataset_id` | `datasets.id` |
| `load_job_id` | `oracle_load_jobs.id` |
| `reconciliation_id` | `reconciliations.id` |
| `parent_sign_off_id` | `workflow_sign_offs.id` |

### Indexes

- **workflow_sign_offs_pkey**
  ```sql
  CREATE UNIQUE INDEX workflow_sign_offs_pkey ON public.workflow_sign_offs USING btree (id)
  ```

- **idx_workflow_sign_offs_project_id**
  ```sql
  CREATE INDEX idx_workflow_sign_offs_project_id ON public.workflow_sign_offs USING btree (project_id)
  ```

- **idx_workflow_sign_offs_wave_id**
  ```sql
  CREATE INDEX idx_workflow_sign_offs_wave_id ON public.workflow_sign_offs USING btree (wave_id)
  ```

- **idx_workflow_sign_offs_stage**
  ```sql
  CREATE INDEX idx_workflow_sign_offs_stage ON public.workflow_sign_offs USING btree (stage)
  ```

- **idx_workflow_sign_offs_role**
  ```sql
  CREATE INDEX idx_workflow_sign_offs_role ON public.workflow_sign_offs USING btree (role)
  ```

- **idx_workflow_sign_offs_status**
  ```sql
  CREATE INDEX idx_workflow_sign_offs_status ON public.workflow_sign_offs USING btree (status)
  ```

- **idx_workflow_sign_offs_signed_at**
  ```sql
  CREATE INDEX idx_workflow_sign_offs_signed_at ON public.workflow_sign_offs USING btree (signed_at)
  ```

- **idx_workflow_sign_offs_created_at**
  ```sql
  CREATE INDEX idx_workflow_sign_offs_created_at ON public.workflow_sign_offs USING btree (created_at)
  ```

---

## Summary Statistics

- **Total Tables:** 123
- **Total Columns:** 2410
- **Total Indexes:** 821
- **Total Foreign Keys:** 266
- **Total Rows:** 2,712

### Table Sizes

| Table | Columns | Rows |
|-------|---------|------|
| governance_model_pricing | 30 | 2,438 |
| system_settings | 14 | 79 |
| migrations | 1 | 58 |
| erp_modules | 13 | 21 |
| roles | 14 | 16 |
| user_roles | 16 | 16 |
| entity_types | 29 | 11 |
| rules | 27 | 10 |
| governance_virtual_key_provider_configs | 7 | 8 |
| entity_relationships | 13 | 6 |
| ai_use_case_configs | 20 | 5 |
| governance_virtual_keys | 12 | 5 |
| rule_categories | 11 | 5 |
| config_keys | 31 | 4 |
| config_providers | 13 | 4 |
| erp_systems | 15 | 4 |
| ai_provider_configs | 30 | 3 |
| config_plugins | 10 | 3 |
| governance_budgets | 8 | 3 |
| governance_rate_limits | 12 | 3 |
| rule_scopes | 9 | 3 |
| governance_config | 2 | 2 |
| mapping_approval_rules | 21 | 2 |
| alembic_version | 1 | 1 |
| config_client | 22 | 1 |
| users | 18 | 1 |
| ai_usage_logs | 21 | 0 |
| audit_logs | 17 | 0 |
| batches | 19 | 0 |
| cell_overrides | 18 | 0 |
| column_profiles | 23 | 0 |
| column_tags | 11 | 0 |
| config_env_keys | 7 | 0 |
| config_hashes | 4 | 0 |
| config_log_store | 6 | 0 |
| config_mcp_clients | 14 | 0 |
| config_models | 5 | 0 |
| config_vector_store | 9 | 0 |
| dataset_versions | 29 | 0 |
| datasets | 19 | 0 |
| decision_comments | 11 | 0 |
| decision_history | 14 | 0 |
| decisions | 52 | 0 |
| deployment_environments | 16 | 0 |
| discovery_run_results | 29 | 0 |
| discovery_runs | 29 | 0 |
| distributed_locks | 4 | 0 |
| field_mapping_details | 26 | 0 |
| file_catalog | 142 | 0 |
| files | 37 | 0 |
| framework_configs | 3 | 0 |
| governance_customers | 6 | 0 |
| governance_item_labels | 6 | 0 |
| governance_item_links | 9 | 0 |
| governance_labels | 12 | 0 |
| governance_model_configs | 8 | 0 |
| governance_saved_filters | 9 | 0 |
| governance_teams | 10 | 0 |
| governance_virtual_key_mcp_configs | 4 | 0 |
| governance_virtual_key_provider_config_keys | 2 | 0 |
| issue_comments | 13 | 0 |
| issue_history | 14 | 0 |
| issues | 47 | 0 |
| load_table_definitions | 25 | 0 |
| logs | 40 | 0 |
| mapping_approvals | 22 | 0 |
| mapping_changelogs | 16 | 0 |
| mapping_environment_deployments | 15 | 0 |
| mapping_execution_errors | 28 | 0 |
| mapping_execution_records | 31 | 0 |
| mapping_executions | 51 | 0 |
| mapping_tags | 9 | 0 |
| mapping_versions | 25 | 0 |
| notification_preferences | 10 | 0 |
| notifications | 29 | 0 |
| operating_companies | 20 | 0 |
| oracle_api_configs | 45 | 0 |
| oracle_fusion_endpoint_templates | 15 | 0 |
| oracle_fusion_endpoint_tests | 22 | 0 |
| oracle_fusion_endpoints | 45 | 0 |
| oracle_fusion_load_details | 19 | 0 |
| oracle_fusion_load_executions | 28 | 0 |
| oracle_fusion_reference_data | 21 | 0 |
| oracle_fusion_schemas | 23 | 0 |
| oracle_fusion_validation_issues | 24 | 0 |
| oracle_load_jobs | 27 | 0 |
| oracle_load_results | 14 | 0 |
| oracle_payload_templates | 28 | 0 |
| osm_validation_results | 70 | 0 |
| project_erp_systems | 7 | 0 |
| project_rules | 15 | 0 |
| projects | 19 | 0 |
| readiness_checks | 15 | 0 |
| reconciliation_discrepancies | 17 | 0 |
| reconciliations | 32 | 0 |
| reference_table_definitions | 30 | 0 |
| report_schedules | 17 | 0 |
| row_anomalies | 17 | 0 |
| rule_dependencies | 6 | 0 |
| rule_execution_details | 10 | 0 |
| rule_executions | 16 | 0 |
| rule_templates | 13 | 0 |
| ruleset_rules | 17 | 0 |
| rulesets | 17 | 0 |
| sessions | 5 | 0 |
| sla_configurations | 11 | 0 |
| source_table_definitions | 26 | 0 |
| source_to_load_mappings | 44 | 0 |
| task_comments | 13 | 0 |
| task_dependencies | 7 | 0 |
| task_history | 14 | 0 |
| tasks | 33 | 0 |
| transform_operations | 21 | 0 |
| transform_sets | 20 | 0 |
| transform_templates | 18 | 0 |
| transformation_results | 40 | 0 |
| version_column_tags | 9 | 0 |
| version_columns | 21 | 0 |
| version_rows | 12 | 0 |
| wave_entity_assignments | 12 | 0 |
| wave_opco_assignments | 8 | 0 |
| waves | 16 | 0 |
| workflow_sign_offs | 26 | 0 |

================================================================================

# Client Data DB

_Customer/vendor/HCM data tables (isolated)_

**Database:** dataforge_clientdata  
**Host:** localhost:5433  
**Tables:** 0

---

## Table of Contents


---

## Summary Statistics

- **Total Tables:** 0
- **Total Columns:** 0
- **Total Indexes:** 0
- **Total Foreign Keys:** 0
- **Total Rows:** 0

### Table Sizes

| Table | Columns | Rows |
|-------|---------|------|