# Database Schema: dataforge_platform

**Extracted:** 2026-01-18T09:46:35.408423

**Total Tables:** 61

**Total Records:** 98

---

## Table of Contents

1. [alembic_version](#alembic-version) (1 rows)
2. [audit_logs](#audit-logs) (1 rows)
3. [batches](#batches) (1 rows)
4. [cell_overrides](#cell-overrides) (0 rows)
5. [column_profiles](#column-profiles) (0 rows)
6. [column_tags](#column-tags) (0 rows)
7. [dataset_versions](#dataset-versions) (0 rows)
8. [datasets](#datasets) (0 rows)
9. [decision_comments](#decision-comments) (0 rows)
10. [decision_history](#decision-history) (0 rows)
11. [decisions](#decisions) (0 rows)
12. [entity_relationships](#entity-relationships) (6 rows)
13. [entity_types](#entity-types) (11 rows)
14. [erp_modules](#erp-modules) (21 rows)
15. [erp_systems](#erp-systems) (4 rows)
16. [file_catalog](#file-catalog) (1 rows)
17. [files](#files) (0 rows)
18. [issue_comments](#issue-comments) (0 rows)
19. [issue_history](#issue-history) (0 rows)
20. [issues](#issues) (0 rows)
21. [notifications](#notifications) (0 rows)
22. [operating_companies](#operating-companies) (0 rows)
23. [oracle_api_configs](#oracle-api-configs) (0 rows)
24. [oracle_fusion_endpoint_templates](#oracle-fusion-endpoint-templates) (0 rows)
25. [oracle_fusion_endpoint_tests](#oracle-fusion-endpoint-tests) (0 rows)
26. [oracle_fusion_endpoints](#oracle-fusion-endpoints) (0 rows)
27. [oracle_fusion_load_details](#oracle-fusion-load-details) (0 rows)
28. [oracle_fusion_load_executions](#oracle-fusion-load-executions) (0 rows)
29. [oracle_fusion_reference_data](#oracle-fusion-reference-data) (0 rows)
30. [oracle_fusion_schemas](#oracle-fusion-schemas) (0 rows)
31. [oracle_fusion_validation_issues](#oracle-fusion-validation-issues) (0 rows)
32. [oracle_load_jobs](#oracle-load-jobs) (0 rows)
33. [oracle_load_results](#oracle-load-results) (0 rows)
34. [oracle_payload_templates](#oracle-payload-templates) (0 rows)
35. [project_rules](#project-rules) (0 rows)
36. [projects](#projects) (1 rows)
37. [readiness_checks](#readiness-checks) (0 rows)
38. [reconciliation_discrepancies](#reconciliation-discrepancies) (0 rows)
39. [reconciliations](#reconciliations) (0 rows)
40. [report_schedules](#report-schedules) (0 rows)
41. [roles](#roles) (16 rows)
42. [row_anomalies](#row-anomalies) (0 rows)
43. [rule_categories](#rule-categories) (5 rows)
44. [rule_dependencies](#rule-dependencies) (0 rows)
45. [rule_execution_details](#rule-execution-details) (0 rows)
46. [rule_executions](#rule-executions) (0 rows)
47. [rule_scopes](#rule-scopes) (3 rows)
48. [rule_templates](#rule-templates) (0 rows)
49. [rules](#rules) (10 rows)
50. [ruleset_rules](#ruleset-rules) (0 rows)
51. [rulesets](#rulesets) (0 rows)
52. [transform_operations](#transform-operations) (0 rows)
53. [transform_sets](#transform-sets) (0 rows)
54. [transform_templates](#transform-templates) (0 rows)
55. [user_roles](#user-roles) (16 rows)
56. [users](#users) (1 rows)
57. [version_column_tags](#version-column-tags) (0 rows)
58. [version_columns](#version-columns) (0 rows)
59. [version_rows](#version-rows) (0 rows)
60. [waves](#waves) (0 rows)
61. [workflow_sign_offs](#workflow-sign-offs) (0 rows)

---


## alembic_version

**Row Count:** 1

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| version_num | character varying(255) | No | - | 255 |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| alembic_version_pkc | PRIMARY KEY | `PRIMARY KEY (version_num)` |

### Indexes

| Name | Definition |
|------|------------|
| alembic_version_pkc | `CREATE UNIQUE INDEX alembic_version_pkc ON public.alembic_version USING btree...` |

---


## audit_logs

**Row Count:** 1

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| event_type | character varying(100) | No | - | 100 |
| entity_type | character varying(100) | Yes | - | 100 |
| entity_id | uuid | Yes | - | - |
| user_id | uuid | Yes | - | - |
| user_name | character varying(255) | Yes | - | 255 |
| action | character varying(255) | No | - | 255 |
| description | text | Yes | - | - |
| before_state | jsonb | Yes | - | - |
| after_state | jsonb | Yes | - | - |
| changes | jsonb | Yes | - | - |
| ip_address | character varying(45) | Yes | - | 45 |
| user_agent | character varying(500) | Yes | - | 500 |
| session_id | character varying(255) | Yes | - | 255 |
| id | uuid | No | - | - |
| created_at | timestamptz | No | now() | - |
| updated_at | timestamptz | No | now() | - |
| meta_data | jsonb | Yes | - | - |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| audit_logs_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |
| fk_audit_logs_user | FOREIGN KEY | `FOREIGN KEY (user_id) REFERENCES users(id)` |

### Foreign Keys

| Column | References | Constraint |
|--------|------------|------------|
| user_id | users.id | fk_audit_logs_user |

### Indexes

| Name | Definition |
|------|------------|
| audit_logs_pkey | `CREATE UNIQUE INDEX audit_logs_pkey ON public.audit_logs USING btree (id)` |
| idx_audit_logs_user | `CREATE INDEX idx_audit_logs_user ON public.audit_logs USING btree (user_id)` |
| idx_audit_logs_created | `CREATE INDEX idx_audit_logs_created ON public.audit_logs USING btree (created...` |
| ix_audit_logs_event_type | `CREATE INDEX ix_audit_logs_event_type ON public.audit_logs USING btree (event...` |
| ix_audit_logs_user_id | `CREATE INDEX ix_audit_logs_user_id ON public.audit_logs USING btree (user_id)` |
| ix_audit_logs_created_at | `CREATE INDEX ix_audit_logs_created_at ON public.audit_logs USING btree (creat...` |
| idx_audit_logs_type | `CREATE INDEX idx_audit_logs_type ON public.audit_logs USING btree (event_type)` |
| ix_audit_logs_entity_id | `CREATE INDEX ix_audit_logs_entity_id ON public.audit_logs USING btree (entity...` |
| idx_audit_logs_entity | `CREATE INDEX idx_audit_logs_entity ON public.audit_logs USING btree (entity_t...` |
| ix_audit_logs_updated_at | `CREATE INDEX ix_audit_logs_updated_at ON public.audit_logs USING btree (updat...` |

---


## batches

**Row Count:** 1

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| project_id | uuid | No | - | - |
| wave_id | uuid | Yes | - | - |
| operating_company_id | uuid | Yes | - | - |
| batch_name | character varying(255) | No | - | 255 |
| source_system | character varying(100) | Yes | - | 100 |
| extract_date | date | Yes | - | - |
| received_date | date | No | - | - |
| uploader_user_id | uuid | Yes | - | - |
| notes | text | Yes | - | - |
| status | batchstatus | No | - | - |
| file_count | int4 | No | - | - |
| total_record_count | int4 | No | - | - |
| metadata | json | Yes | - | - |
| id | uuid | No | - | - |
| created_at | timestamptz | No | now() | - |
| updated_at | timestamptz | No | now() | - |
| created_by | uuid | Yes | - | - |
| updated_by | uuid | Yes | - | - |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| batches_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |
| fk_batches_project | FOREIGN KEY | `FOREIGN KEY (project_id) REFERENCES projects(id)` |
| fk_batches_wave | FOREIGN KEY | `FOREIGN KEY (wave_id) REFERENCES waves(id)` |
| fk_batches_opco | FOREIGN KEY | `FOREIGN KEY (operating_company_id) REFERENCES operating_c...` |
| fk_batches_uploader | FOREIGN KEY | `FOREIGN KEY (uploader_user_id) REFERENCES users(id)` |

### Foreign Keys

| Column | References | Constraint |
|--------|------------|------------|
| project_id | projects.id | fk_batches_project |
| wave_id | waves.id | fk_batches_wave |
| operating_company_id | operating_companies.id | fk_batches_opco |
| uploader_user_id | users.id | fk_batches_uploader |

### Indexes

| Name | Definition |
|------|------------|
| batches_pkey | `CREATE UNIQUE INDEX batches_pkey ON public.batches USING btree (id)` |
| ix_batches_operating_company_id | `CREATE INDEX ix_batches_operating_company_id ON public.batches USING btree (o...` |
| ix_batches_wave_id | `CREATE INDEX ix_batches_wave_id ON public.batches USING btree (wave_id)` |
| idx_batches_dates | `CREATE INDEX idx_batches_dates ON public.batches USING btree (extract_date, r...` |
| idx_batches_status | `CREATE INDEX idx_batches_status ON public.batches USING btree (status)` |
| ix_batches_updated_by | `CREATE INDEX ix_batches_updated_by ON public.batches USING btree (updated_by)` |
| idx_batches_opco | `CREATE INDEX idx_batches_opco ON public.batches USING btree (operating_compan...` |
| ix_batches_created_at | `CREATE INDEX ix_batches_created_at ON public.batches USING btree (created_at)` |
| ix_batches_created_by | `CREATE INDEX ix_batches_created_by ON public.batches USING btree (created_by)` |
| ix_batches_updated_at | `CREATE INDEX ix_batches_updated_at ON public.batches USING btree (updated_at)` |
| ix_batches_project_id | `CREATE INDEX ix_batches_project_id ON public.batches USING btree (project_id)` |

---


## cell_overrides

**Row Count:** 0

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| version_id | uuid | No | - | - |
| row_id | uuid | No | - | - |
| column_key | character varying(100) | No | - | 100 |
| original_value | text | Yes | - | - |
| override_value | text | Yes | - | - |
| reason | text | Yes | - | - |
| issue_id | uuid | Yes | - | - |
| applied_by | uuid | No | - | - |
| applied_at | timestamptz | No | - | - |
| requires_approval | bool | No | - | - |
| is_approved | bool | No | - | - |
| approved_by | uuid | Yes | - | - |
| approved_at | timestamptz | Yes | - | - |
| is_active | bool | No | - | - |
| superseded_by_override_id | uuid | Yes | - | - |
| id | uuid | No | - | - |
| created_at | timestamptz | No | now() | - |
| updated_at | timestamptz | No | now() | - |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| cell_overrides_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |
| fk_cell_overrides_version | FOREIGN KEY | `FOREIGN KEY (version_id) REFERENCES dataset_versions(id)` |
| fk_cell_overrides_row | FOREIGN KEY | `FOREIGN KEY (row_id) REFERENCES version_rows(id)` |
| fk_cell_overrides_issue | FOREIGN KEY | `FOREIGN KEY (issue_id) REFERENCES issues(id)` |
| fk_cell_overrides_superseded_by | FOREIGN KEY | `FOREIGN KEY (superseded_by_override_id) REFERENCES cell_o...` |

### Foreign Keys

| Column | References | Constraint |
|--------|------------|------------|
| version_id | dataset_versions.id | fk_cell_overrides_version |
| row_id | version_rows.id | fk_cell_overrides_row |
| issue_id | issues.id | fk_cell_overrides_issue |
| superseded_by_override_id | cell_overrides.id | fk_cell_overrides_superseded_by |

### Indexes

| Name | Definition |
|------|------------|
| cell_overrides_pkey | `CREATE UNIQUE INDEX cell_overrides_pkey ON public.cell_overrides USING btree ...` |
| ix_cell_overrides_issue_id | `CREATE INDEX ix_cell_overrides_issue_id ON public.cell_overrides USING btree ...` |
| idx_cell_overrides_version | `CREATE INDEX idx_cell_overrides_version ON public.cell_overrides USING btree ...` |
| ix_cell_overrides_version_id | `CREATE INDEX ix_cell_overrides_version_id ON public.cell_overrides USING btre...` |
| ix_cell_overrides_row_id | `CREATE INDEX ix_cell_overrides_row_id ON public.cell_overrides USING btree (r...` |
| idx_cell_overrides_row | `CREATE INDEX idx_cell_overrides_row ON public.cell_overrides USING btree (row...` |
| ix_cell_overrides_created_at | `CREATE INDEX ix_cell_overrides_created_at ON public.cell_overrides USING btre...` |
| ix_cell_overrides_updated_at | `CREATE INDEX ix_cell_overrides_updated_at ON public.cell_overrides USING btre...` |
| idx_cell_overrides_active | `CREATE INDEX idx_cell_overrides_active ON public.cell_overrides USING btree (...` |
| ix_cell_overrides_superseded_by_override_id | `CREATE INDEX ix_cell_overrides_superseded_by_override_id ON public.cell_overr...` |

---


## column_profiles

**Row Count:** 0

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| version_id | uuid | No | - | - |
| column_id | uuid | No | - | - |
| row_count | int8 | No | - | - |
| null_count | int8 | No | - | - |
| null_percentage | float8 | No | - | - |
| distinct_count | int8 | Yes | - | - |
| distinct_percentage | float8 | Yes | - | - |
| min_length | int4 | Yes | - | - |
| max_length | int4 | Yes | - | - |
| avg_length | float8 | Yes | - | - |
| min_value | float8 | Yes | - | - |
| max_value | float8 | Yes | - | - |
| mean_value | float8 | Yes | - | - |
| median_value | float8 | Yes | - | - |
| std_dev | float8 | Yes | - | - |
| top_patterns | jsonb | Yes | - | - |
| top_values | jsonb | Yes | - | - |
| outlier_count | int4 | No | - | - |
| outlier_percentage | float8 | No | - | - |
| profile_data | jsonb | Yes | - | - |
| id | uuid | No | - | - |
| created_at | timestamptz | No | now() | - |
| updated_at | timestamptz | No | now() | - |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| column_profiles_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |
| fk_column_profiles_version | FOREIGN KEY | `FOREIGN KEY (version_id) REFERENCES dataset_versions(id)` |
| fk_column_profiles_column | FOREIGN KEY | `FOREIGN KEY (column_id) REFERENCES version_columns(id)` |

### Foreign Keys

| Column | References | Constraint |
|--------|------------|------------|
| version_id | dataset_versions.id | fk_column_profiles_version |
| column_id | version_columns.id | fk_column_profiles_column |

### Indexes

| Name | Definition |
|------|------------|
| column_profiles_pkey | `CREATE UNIQUE INDEX column_profiles_pkey ON public.column_profiles USING btre...` |
| uq_profile_per_column | `CREATE UNIQUE INDEX uq_profile_per_column ON public.column_profiles USING btr...` |
| ix_column_profiles_column_id | `CREATE INDEX ix_column_profiles_column_id ON public.column_profiles USING btr...` |
| idx_column_profiles_version | `CREATE INDEX idx_column_profiles_version ON public.column_profiles USING btre...` |
| ix_column_profiles_created_at | `CREATE INDEX ix_column_profiles_created_at ON public.column_profiles USING bt...` |
| ix_column_profiles_version_id | `CREATE INDEX ix_column_profiles_version_id ON public.column_profiles USING bt...` |
| ix_column_profiles_updated_at | `CREATE INDEX ix_column_profiles_updated_at ON public.column_profiles USING bt...` |

---


## column_tags

**Row Count:** 0

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| tag_code | character varying(100) | No | - | 100 |
| tag_group | character varying(50) | Yes | - | 50 |
| display_name | character varying(255) | No | - | 255 |
| description | text | Yes | - | - |
| expected_data_type | datatype | Yes | - | - |
| validation_pattern | character varying(500) | Yes | - | 500 |
| is_system_tag | bool | No | - | - |
| metadata | json | Yes | - | - |
| id | uuid | No | - | - |
| created_at | timestamptz | No | now() | - |
| updated_at | timestamptz | No | now() | - |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| column_tags_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |

### Indexes

| Name | Definition |
|------|------------|
| column_tags_pkey | `CREATE UNIQUE INDEX column_tags_pkey ON public.column_tags USING btree (id)` |
| ix_column_tags_updated_at | `CREATE INDEX ix_column_tags_updated_at ON public.column_tags USING btree (upd...` |
| ix_column_tags_tag_code | `CREATE UNIQUE INDEX ix_column_tags_tag_code ON public.column_tags USING btree...` |
| ix_column_tags_created_at | `CREATE INDEX ix_column_tags_created_at ON public.column_tags USING btree (cre...` |

---


## dataset_versions

**Row Count:** 0

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| dataset_id | uuid | No | - | - |
| batch_id | uuid | Yes | - | - |
| file_id | uuid | Yes | - | - |
| parent_version_id | uuid | Yes | - | - |
| transform_set_id | uuid | Yes | - | - |
| version_number | int4 | No | - | - |
| status | versionstatus | No | - | - |
| locked_at | timestamptz | Yes | - | - |
| locked_by | uuid | Yes | - | - |
| record_count | int8 | No | - | - |
| column_count | int4 | No | - | - |
| profile_summary | json | Yes | - | - |
| notes | text | Yes | - | - |
| id | uuid | No | - | - |
| created_at | timestamptz | No | now() | - |
| updated_at | timestamptz | No | now() | - |
| created_by | uuid | Yes | - | - |
| updated_by | uuid | Yes | - | - |
| load_method | character varying(50) | Yes | - | 50 |
| load_config | json | Yes | - | - |
| load_file_path | character varying(1000) | Yes | - | 1000 |
| load_job_id | character varying(255) | Yes | - | 255 |
| load_status | character varying(50) | Yes | - | 50 |
| load_started_at | timestamptz | Yes | - | - |
| load_completed_at | timestamptz | Yes | - | - |
| load_error_message | text | Yes | - | - |
| load_records_processed | int4 | Yes | - | - |
| load_records_success | int4 | Yes | - | - |
| load_records_failed | int4 | Yes | - | - |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| dataset_versions_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |
| fk_dataset_versions_dataset | FOREIGN KEY | `FOREIGN KEY (dataset_id) REFERENCES datasets(id)` |
| fk_dataset_versions_batch | FOREIGN KEY | `FOREIGN KEY (batch_id) REFERENCES batches(id)` |
| fk_dataset_versions_file | FOREIGN KEY | `FOREIGN KEY (file_id) REFERENCES files(id)` |
| fk_dataset_versions_parent | FOREIGN KEY | `FOREIGN KEY (parent_version_id) REFERENCES dataset_versio...` |
| fk_dataset_versions_transform | FOREIGN KEY | `FOREIGN KEY (transform_set_id) REFERENCES transform_sets(id)` |

### Foreign Keys

| Column | References | Constraint |
|--------|------------|------------|
| dataset_id | datasets.id | fk_dataset_versions_dataset |
| batch_id | batches.id | fk_dataset_versions_batch |
| file_id | files.id | fk_dataset_versions_file |
| parent_version_id | dataset_versions.id | fk_dataset_versions_parent |
| transform_set_id | transform_sets.id | fk_dataset_versions_transform |

### Indexes

| Name | Definition |
|------|------------|
| dataset_versions_pkey | `CREATE UNIQUE INDEX dataset_versions_pkey ON public.dataset_versions USING bt...` |
| uq_version_number_per_dataset | `CREATE UNIQUE INDEX uq_version_number_per_dataset ON public.dataset_versions ...` |
| idx_dataset_versions_status | `CREATE INDEX idx_dataset_versions_status ON public.dataset_versions USING btr...` |
| idx_dataset_versions_parent | `CREATE INDEX idx_dataset_versions_parent ON public.dataset_versions USING btr...` |
| ix_dataset_versions_dataset_id | `CREATE INDEX ix_dataset_versions_dataset_id ON public.dataset_versions USING ...` |
| ix_dataset_versions_transform_set_id | `CREATE INDEX ix_dataset_versions_transform_set_id ON public.dataset_versions ...` |
| ix_dataset_versions_updated_at | `CREATE INDEX ix_dataset_versions_updated_at ON public.dataset_versions USING ...` |
| ix_dataset_versions_created_by | `CREATE INDEX ix_dataset_versions_created_by ON public.dataset_versions USING ...` |
| ix_dataset_versions_parent_version_id | `CREATE INDEX ix_dataset_versions_parent_version_id ON public.dataset_versions...` |
| ix_dataset_versions_created_at | `CREATE INDEX ix_dataset_versions_created_at ON public.dataset_versions USING ...` |
| ix_dataset_versions_batch_id | `CREATE INDEX ix_dataset_versions_batch_id ON public.dataset_versions USING bt...` |
| ix_dataset_versions_file_id | `CREATE INDEX ix_dataset_versions_file_id ON public.dataset_versions USING btr...` |
| ix_dataset_versions_updated_by | `CREATE INDEX ix_dataset_versions_updated_by ON public.dataset_versions USING ...` |

---


## datasets

**Row Count:** 0

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| project_id | uuid | No | - | - |
| operating_company_id | uuid | Yes | - | - |
| erp_system_id | uuid | Yes | - | - |
| erp_module_id | uuid | Yes | - | - |
| entity_type_id | uuid | Yes | - | - |
| parent_dataset_id | uuid | Yes | - | - |
| dataset_code | character varying(100) | No | - | 100 |
| dataset_name | character varying(255) | No | - | 255 |
| domain | character varying(100) | Yes | - | 100 |
| entity_type | character varying(100) | Yes | - | 100 |
| description | text | Yes | - | - |
| current_version_number | int4 | No | - | - |
| ready_version_id | uuid | Yes | - | - |
| metadata | json | Yes | - | - |
| id | uuid | No | - | - |
| created_at | timestamptz | No | now() | - |
| updated_at | timestamptz | No | now() | - |
| created_by | uuid | Yes | - | - |
| updated_by | uuid | Yes | - | - |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| datasets_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |
| fk_datasets_project | FOREIGN KEY | `FOREIGN KEY (project_id) REFERENCES projects(id)` |
| fk_datasets_opco | FOREIGN KEY | `FOREIGN KEY (operating_company_id) REFERENCES operating_c...` |
| fk_datasets_erp_system | FOREIGN KEY | `FOREIGN KEY (erp_system_id) REFERENCES erp_systems(id)` |
| fk_datasets_erp_module | FOREIGN KEY | `FOREIGN KEY (erp_module_id) REFERENCES erp_modules(id)` |
| fk_datasets_entity_type | FOREIGN KEY | `FOREIGN KEY (entity_type_id) REFERENCES entity_types(id)` |
| fk_datasets_parent | FOREIGN KEY | `FOREIGN KEY (parent_dataset_id) REFERENCES datasets(id)` |

### Foreign Keys

| Column | References | Constraint |
|--------|------------|------------|
| project_id | projects.id | fk_datasets_project |
| operating_company_id | operating_companies.id | fk_datasets_opco |
| erp_system_id | erp_systems.id | fk_datasets_erp_system |
| erp_module_id | erp_modules.id | fk_datasets_erp_module |
| entity_type_id | entity_types.id | fk_datasets_entity_type |
| parent_dataset_id | datasets.id | fk_datasets_parent |

### Indexes

| Name | Definition |
|------|------------|
| datasets_pkey | `CREATE UNIQUE INDEX datasets_pkey ON public.datasets USING btree (id)` |
| uq_dataset_code_per_project | `CREATE UNIQUE INDEX uq_dataset_code_per_project ON public.datasets USING btre...` |
| idx_datasets_domain | `CREATE INDEX idx_datasets_domain ON public.datasets USING btree (domain)` |
| idx_datasets_erp_module | `CREATE INDEX idx_datasets_erp_module ON public.datasets USING btree (erp_modu...` |
| ix_datasets_erp_module_id | `CREATE INDEX ix_datasets_erp_module_id ON public.datasets USING btree (erp_mo...` |
| ix_datasets_entity_type_id | `CREATE INDEX ix_datasets_entity_type_id ON public.datasets USING btree (entit...` |
| ix_datasets_updated_by | `CREATE INDEX ix_datasets_updated_by ON public.datasets USING btree (updated_by)` |
| idx_datasets_parent | `CREATE INDEX idx_datasets_parent ON public.datasets USING btree (parent_datas...` |
| ix_datasets_operating_company_id | `CREATE INDEX ix_datasets_operating_company_id ON public.datasets USING btree ...` |
| ix_datasets_erp_system_id | `CREATE INDEX ix_datasets_erp_system_id ON public.datasets USING btree (erp_sy...` |
| ix_datasets_created_by | `CREATE INDEX ix_datasets_created_by ON public.datasets USING btree (created_by)` |
| ix_datasets_updated_at | `CREATE INDEX ix_datasets_updated_at ON public.datasets USING btree (updated_at)` |
| idx_datasets_opco | `CREATE INDEX idx_datasets_opco ON public.datasets USING btree (operating_comp...` |
| idx_datasets_erp_system | `CREATE INDEX idx_datasets_erp_system ON public.datasets USING btree (erp_syst...` |
| idx_datasets_entity_type | `CREATE INDEX idx_datasets_entity_type ON public.datasets USING btree (entity_...` |
| ix_datasets_project_id | `CREATE INDEX ix_datasets_project_id ON public.datasets USING btree (project_id)` |
| ix_datasets_ready_version_id | `CREATE INDEX ix_datasets_ready_version_id ON public.datasets USING btree (rea...` |
| ix_datasets_parent_dataset_id | `CREATE INDEX ix_datasets_parent_dataset_id ON public.datasets USING btree (pa...` |
| ix_datasets_created_at | `CREATE INDEX ix_datasets_created_at ON public.datasets USING btree (created_at)` |

---


## decision_comments

**Row Count:** 0

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| id | uuid | No | - | - |
| decision_id | uuid | No | - | - |
| parent_comment_id | uuid | Yes | - | - |
| comment_type | commenttype | No | - | - |
| comment_text | text | No | - | - |
| mentions | jsonb | Yes | - | - |
| attachments | jsonb | Yes | - | - |
| created_by | character varying(100) | No | - | 100 |
| created_at | timestamp | No | - | - |
| updated_at | timestamp | Yes | - | - |
| is_deleted | bool | No | - | - |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| decision_comments_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |
| fk_decision_comments_decision | FOREIGN KEY | `FOREIGN KEY (decision_id) REFERENCES decisions(id)` |
| fk_decision_comments_parent | FOREIGN KEY | `FOREIGN KEY (parent_comment_id) REFERENCES decision_comme...` |

### Foreign Keys

| Column | References | Constraint |
|--------|------------|------------|
| decision_id | decisions.id | fk_decision_comments_decision |
| parent_comment_id | decision_comments.id | fk_decision_comments_parent |

### Indexes

| Name | Definition |
|------|------------|
| decision_comments_pkey | `CREATE UNIQUE INDEX decision_comments_pkey ON public.decision_comments USING ...` |
| idx_decision_comment_created | `CREATE INDEX idx_decision_comment_created ON public.decision_comments USING b...` |
| ix_decision_comments_created_at | `CREATE INDEX ix_decision_comments_created_at ON public.decision_comments USIN...` |
| ix_decision_comments_created_by | `CREATE INDEX ix_decision_comments_created_by ON public.decision_comments USIN...` |
| ix_decision_comments_decision_id | `CREATE INDEX ix_decision_comments_decision_id ON public.decision_comments USI...` |
| ix_decision_comments_parent_comment_id | `CREATE INDEX ix_decision_comments_parent_comment_id ON public.decision_commen...` |

---


## decision_history

**Row Count:** 0

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| id | uuid | No | - | - |
| decision_id | uuid | No | - | - |
| field_name | character varying(100) | No | - | 100 |
| old_value | text | Yes | - | - |
| new_value | text | Yes | - | - |
| old_value_json | jsonb | Yes | - | - |
| new_value_json | jsonb | Yes | - | - |
| change_type | character varying(50) | No | - | 50 |
| change_description | text | Yes | - | - |
| changed_by | character varying(100) | No | - | 100 |
| changed_at | timestamp | No | - | - |
| ip_address | character varying(45) | Yes | - | 45 |
| user_agent | character varying(500) | Yes | - | 500 |
| meta_data | jsonb | Yes | - | - |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| decision_history_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |
| fk_decision_history_decision | FOREIGN KEY | `FOREIGN KEY (decision_id) REFERENCES decisions(id)` |

### Foreign Keys

| Column | References | Constraint |
|--------|------------|------------|
| decision_id | decisions.id | fk_decision_history_decision |

### Indexes

| Name | Definition |
|------|------------|
| decision_history_pkey | `CREATE UNIQUE INDEX decision_history_pkey ON public.decision_history USING bt...` |
| idx_decision_history_time | `CREATE INDEX idx_decision_history_time ON public.decision_history USING btree...` |
| ix_decision_history_changed_at | `CREATE INDEX ix_decision_history_changed_at ON public.decision_history USING ...` |
| ix_decision_history_changed_by | `CREATE INDEX ix_decision_history_changed_by ON public.decision_history USING ...` |
| ix_decision_history_decision_id | `CREATE INDEX ix_decision_history_decision_id ON public.decision_history USING...` |

---


## decisions

**Row Count:** 0

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| project_id | uuid | No | - | - |
| issue_id | uuid | Yes | - | - |
| title | character varying(500) | No | - | 500 |
| description | text | No | - | - |
| rationale | text | No | - | - |
| status | decisionstatus | No | - | - |
| proposed_by | character varying(100) | No | - | 100 |
| proposed_at | timestamp | No | - | - |
| approved_by | character varying(100) | Yes | - | 100 |
| approved_at | timestamp | Yes | - | - |
| approval_notes | text | Yes | - | - |
| requires_client_approval | bool | No | - | - |
| client_approved_by | character varying(100) | Yes | - | 100 |
| client_approved_at | timestamp | Yes | - | - |
| id | uuid | No | - | - |
| created_at | timestamp | No | now() | - |
| updated_at | timestamp | No | now() | - |
| created_by | character varying(100) | No | - | 100 |
| updated_by | character varying(100) | No | - | 100 |
| decision_number | character varying(50) | No | - | 50 |
| wave_id | uuid | Yes | - | - |
| dataset_id | uuid | Yes | - | - |
| superseded_by_id | uuid | Yes | - | - |
| supersedes_id | uuid | Yes | - | - |
| impact | decisionimpact | No | - | - |
| alternatives_considered | jsonb | Yes | - | - |
| implementation_notes | text | Yes | - | - |
| requires_business_approval | bool | No | - | - |
| requires_technical_approval | bool | No | - | - |
| technical_approved_by | character varying(100) | Yes | - | 100 |
| technical_approved_at | timestamp | Yes | - | - |
| technical_approval_notes | text | Yes | - | - |
| client_approval_notes | text | Yes | - | - |
| implemented_by | character varying(100) | Yes | - | 100 |
| implemented_at | timestamp | Yes | - | - |
| implementation_evidence | jsonb | Yes | - | - |
| affected_entities | jsonb | Yes | - | - |
| affected_records_estimate | int4 | Yes | - | - |
| attachments | jsonb | Yes | - | - |
| tags | jsonb | Yes | - | - |
| is_deleted | bool | No | - | - |
| deleted_at | timestamp | Yes | - | - |
| deleted_by | character varying(100) | Yes | - | 100 |
| decision_type | decisiontype | No | - | - |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| decisions_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |
| fk_decisions_project | FOREIGN KEY | `FOREIGN KEY (project_id) REFERENCES projects(id)` |
| fk_decisions_issue | FOREIGN KEY | `FOREIGN KEY (issue_id) REFERENCES issues(id)` |
| fk_decisions_wave | FOREIGN KEY | `FOREIGN KEY (wave_id) REFERENCES waves(id)` |
| fk_decisions_dataset | FOREIGN KEY | `FOREIGN KEY (dataset_id) REFERENCES datasets(id)` |
| fk_decisions_superseded_by | FOREIGN KEY | `FOREIGN KEY (superseded_by_id) REFERENCES decisions(id)` |
| fk_decisions_supersedes | FOREIGN KEY | `FOREIGN KEY (supersedes_id) REFERENCES decisions(id)` |

### Foreign Keys

| Column | References | Constraint |
|--------|------------|------------|
| project_id | projects.id | fk_decisions_project |
| issue_id | issues.id | fk_decisions_issue |
| wave_id | waves.id | fk_decisions_wave |
| dataset_id | datasets.id | fk_decisions_dataset |
| superseded_by_id | decisions.id | fk_decisions_superseded_by |
| supersedes_id | decisions.id | fk_decisions_supersedes |

### Indexes

| Name | Definition |
|------|------------|
| decisions_pkey | `CREATE UNIQUE INDEX decisions_pkey ON public.decisions USING btree (id)` |
| ix_decisions_issue_id | `CREATE INDEX ix_decisions_issue_id ON public.decisions USING btree (issue_id)` |
| ix_decisions_project_id | `CREATE INDEX ix_decisions_project_id ON public.decisions USING btree (project...` |
| ix_decisions_created_at | `CREATE INDEX ix_decisions_created_at ON public.decisions USING btree (created...` |
| idx_decision_number | `CREATE INDEX idx_decision_number ON public.decisions USING btree (decision_nu...` |
| idx_decision_project_status | `CREATE INDEX idx_decision_project_status ON public.decisions USING btree (pro...` |
| idx_decision_proposed | `CREATE INDEX idx_decision_proposed ON public.decisions USING btree (proposed_...` |
| idx_decision_type_impact | `CREATE INDEX idx_decision_type_impact ON public.decisions USING btree (decisi...` |
| ix_decisions_dataset_id | `CREATE INDEX ix_decisions_dataset_id ON public.decisions USING btree (dataset...` |
| ix_decisions_decision_number | `CREATE UNIQUE INDEX ix_decisions_decision_number ON public.decisions USING bt...` |
| ix_decisions_decision_type | `CREATE INDEX ix_decisions_decision_type ON public.decisions USING btree (deci...` |
| ix_decisions_impact | `CREATE INDEX ix_decisions_impact ON public.decisions USING btree (impact)` |
| ix_decisions_proposed_by | `CREATE INDEX ix_decisions_proposed_by ON public.decisions USING btree (propos...` |
| ix_decisions_status | `CREATE INDEX ix_decisions_status ON public.decisions USING btree (status)` |
| ix_decisions_wave_id | `CREATE INDEX ix_decisions_wave_id ON public.decisions USING btree (wave_id)` |

---


## entity_relationships

**Row Count:** 6

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| parent_entity_type_id | uuid | No | - | - |
| child_entity_type_id | uuid | No | - | - |
| relationship_type | character varying(50) | No | - | 50 |
| cardinality | character varying(20) | Yes | - | 20 |
| is_mandatory | bool | No | - | - |
| load_order_priority | int4 | No | - | - |
| parent_key_column | character varying(100) | Yes | - | 100 |
| child_foreign_key_column | character varying(100) | Yes | - | 100 |
| description | text | Yes | - | - |
| metadata | json | Yes | - | - |
| id | uuid | No | - | - |
| created_at | timestamptz | No | now() | - |
| updated_at | timestamptz | No | now() | - |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| entity_relationships_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |
| fk_entity_relationships_parent | FOREIGN KEY | `FOREIGN KEY (parent_entity_type_id) REFERENCES entity_typ...` |
| fk_entity_relationships_child | FOREIGN KEY | `FOREIGN KEY (child_entity_type_id) REFERENCES entity_type...` |

### Foreign Keys

| Column | References | Constraint |
|--------|------------|------------|
| parent_entity_type_id | entity_types.id | fk_entity_relationships_parent |
| child_entity_type_id | entity_types.id | fk_entity_relationships_child |

### Indexes

| Name | Definition |
|------|------------|
| entity_relationships_pkey | `CREATE UNIQUE INDEX entity_relationships_pkey ON public.entity_relationships ...` |
| uq_entity_relationship | `CREATE UNIQUE INDEX uq_entity_relationship ON public.entity_relationships USI...` |
| idx_entity_relationships_type | `CREATE INDEX idx_entity_relationships_type ON public.entity_relationships USI...` |
| ix_entity_relationships_child_entity_type_id | `CREATE INDEX ix_entity_relationships_child_entity_type_id ON public.entity_re...` |
| ix_entity_relationships_created_at | `CREATE INDEX ix_entity_relationships_created_at ON public.entity_relationship...` |
| idx_entity_relationships_load_order | `CREATE INDEX idx_entity_relationships_load_order ON public.entity_relationshi...` |
| ix_entity_relationships_parent_entity_type_id | `CREATE INDEX ix_entity_relationships_parent_entity_type_id ON public.entity_r...` |
| ix_entity_relationships_updated_at | `CREATE INDEX ix_entity_relationships_updated_at ON public.entity_relationship...` |

---


## entity_types

**Row Count:** 11

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| erp_module_id | uuid | Yes | - | - |
| parent_entity_type_id | uuid | Yes | - | - |
| entity_code | character varying(100) | No | - | 100 |
| entity_name | character varying(255) | No | - | 255 |
| category | character varying(100) | Yes | - | 100 |
| domain | character varying(100) | Yes | - | 100 |
| level | int4 | No | - | - |
| is_standalone | bool | No | - | - |
| description | text | Yes | - | - |
| erp_object_name | character varying(255) | Yes | - | 255 |
| fbdi_template_name | character varying(255) | Yes | - | 255 |
| api_endpoint | character varying(500) | Yes | - | 500 |
| expected_row_count_range | character varying(50) | Yes | - | 50 |
| typical_columns | json | Yes | - | - |
| required_columns | json | Yes | - | - |
| is_active | bool | No | - | - |
| is_system_defined | bool | No | - | - |
| metadata | json | Yes | - | - |
| id | uuid | No | - | - |
| created_at | timestamptz | No | now() | - |
| updated_at | timestamptz | No | now() | - |
| created_by | uuid | Yes | - | - |
| updated_by | uuid | Yes | - | - |
| default_load_method | character varying(50) | Yes | - | 50 |
| supported_load_methods | json | Yes | - | - |
| load_method_configs | json | Yes | - | - |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| entity_types_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |
| fk_entity_types_module | FOREIGN KEY | `FOREIGN KEY (erp_module_id) REFERENCES erp_modules(id)` |
| fk_entity_types_parent | FOREIGN KEY | `FOREIGN KEY (parent_entity_type_id) REFERENCES entity_typ...` |

### Foreign Keys

| Column | References | Constraint |
|--------|------------|------------|
| erp_module_id | erp_modules.id | fk_entity_types_module |
| parent_entity_type_id | entity_types.id | fk_entity_types_parent |

### Indexes

| Name | Definition |
|------|------------|
| entity_types_pkey | `CREATE UNIQUE INDEX entity_types_pkey ON public.entity_types USING btree (id)` |
| idx_entity_types_system_defined | `CREATE INDEX idx_entity_types_system_defined ON public.entity_types USING btr...` |
| idx_entity_types_level | `CREATE INDEX idx_entity_types_level ON public.entity_types USING btree (level)` |
| ix_entity_types_parent_entity_type_id | `CREATE INDEX ix_entity_types_parent_entity_type_id ON public.entity_types USI...` |
| ix_entity_types_created_at | `CREATE INDEX ix_entity_types_created_at ON public.entity_types USING btree (c...` |
| idx_entity_types_category | `CREATE INDEX idx_entity_types_category ON public.entity_types USING btree (ca...` |
| ix_entity_types_erp_module_id | `CREATE INDEX ix_entity_types_erp_module_id ON public.entity_types USING btree...` |
| ix_entity_types_entity_code | `CREATE UNIQUE INDEX ix_entity_types_entity_code ON public.entity_types USING ...` |
| ix_entity_types_updated_by | `CREATE INDEX ix_entity_types_updated_by ON public.entity_types USING btree (u...` |
| idx_entity_types_domain | `CREATE INDEX idx_entity_types_domain ON public.entity_types USING btree (domain)` |
| ix_entity_types_created_by | `CREATE INDEX ix_entity_types_created_by ON public.entity_types USING btree (c...` |
| ix_entity_types_updated_at | `CREATE INDEX ix_entity_types_updated_at ON public.entity_types USING btree (u...` |

---


## erp_modules

**Row Count:** 21

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| erp_system_id | uuid | No | - | - |
| parent_module_id | uuid | Yes | - | - |
| module_code | character varying(50) | No | - | 50 |
| module_name | character varying(255) | No | - | 255 |
| functional_area | character varying(100) | Yes | - | 100 |
| sub_area | character varying(100) | Yes | - | 100 |
| level | int4 | No | - | - |
| description | text | Yes | - | - |
| is_active | bool | No | - | - |
| metadata | json | Yes | - | - |
| id | uuid | No | - | - |
| created_at | timestamptz | No | now() | - |
| updated_at | timestamptz | No | now() | - |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| erp_modules_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |
| fk_erp_modules_system | FOREIGN KEY | `FOREIGN KEY (erp_system_id) REFERENCES erp_systems(id)` |
| fk_erp_modules_parent | FOREIGN KEY | `FOREIGN KEY (parent_module_id) REFERENCES erp_modules(id)` |

### Foreign Keys

| Column | References | Constraint |
|--------|------------|------------|
| erp_system_id | erp_systems.id | fk_erp_modules_system |
| parent_module_id | erp_modules.id | fk_erp_modules_parent |

### Indexes

| Name | Definition |
|------|------------|
| erp_modules_pkey | `CREATE UNIQUE INDEX erp_modules_pkey ON public.erp_modules USING btree (id)` |
| uq_module_code_per_system | `CREATE UNIQUE INDEX uq_module_code_per_system ON public.erp_modules USING btr...` |
| ix_erp_modules_updated_at | `CREATE INDEX ix_erp_modules_updated_at ON public.erp_modules USING btree (upd...` |
| idx_erp_modules_functional_area | `CREATE INDEX idx_erp_modules_functional_area ON public.erp_modules USING btre...` |
| ix_erp_modules_erp_system_id | `CREATE INDEX ix_erp_modules_erp_system_id ON public.erp_modules USING btree (...` |
| ix_erp_modules_parent_module_id | `CREATE INDEX ix_erp_modules_parent_module_id ON public.erp_modules USING btre...` |
| ix_erp_modules_created_at | `CREATE INDEX ix_erp_modules_created_at ON public.erp_modules USING btree (cre...` |

---


## erp_systems

**Row Count:** 4

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| system_code | character varying(50) | No | - | 50 |
| system_name | character varying(255) | No | - | 255 |
| vendor | character varying(100) | No | - | 100 |
| version | character varying(50) | Yes | - | 50 |
| description | text | Yes | - | - |
| supports_fbdi | bool | No | - | - |
| supports_rest_api | bool | No | - | - |
| supports_soap_api | bool | No | - | - |
| is_active | bool | No | - | - |
| is_supported | bool | No | - | - |
| documentation_url | character varying(500) | Yes | - | 500 |
| metadata | json | Yes | - | - |
| id | uuid | No | - | - |
| created_at | timestamptz | No | now() | - |
| updated_at | timestamptz | No | now() | - |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| erp_systems_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |

### Indexes

| Name | Definition |
|------|------------|
| erp_systems_pkey | `CREATE UNIQUE INDEX erp_systems_pkey ON public.erp_systems USING btree (id)` |
| idx_erp_systems_active | `CREATE INDEX idx_erp_systems_active ON public.erp_systems USING btree (is_act...` |
| ix_erp_systems_created_at | `CREATE INDEX ix_erp_systems_created_at ON public.erp_systems USING btree (cre...` |
| ix_erp_systems_updated_at | `CREATE INDEX ix_erp_systems_updated_at ON public.erp_systems USING btree (upd...` |
| ix_erp_systems_system_code | `CREATE UNIQUE INDEX ix_erp_systems_system_code ON public.erp_systems USING bt...` |
| idx_erp_systems_supported | `CREATE INDEX idx_erp_systems_supported ON public.erp_systems USING btree (is_...` |

---


## file_catalog

**Row Count:** 1

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| file_id | uuid | No | gen_random_uuid() | - |
| project_id | uuid | No | - | - |
| project_code | character varying(50) | No | - | 50 |
| project_name | character varying(200) | Yes | - | 200 |
| wave_id | uuid | Yes | - | - |
| wave_name | character varying(100) | Yes | - | 100 |
| wave_sequence | int4 | Yes | - | - |
| operating_company_id | uuid | Yes | - | - |
| operating_company_code | character varying(50) | Yes | - | 50 |
| operating_company_name | character varying(200) | Yes | - | 200 |
| batch_id | uuid | Yes | - | - |
| batch_name | character varying(100) | Yes | - | 100 |
| dataset_id | uuid | Yes | - | - |
| dataset_name | character varying(200) | Yes | - | 200 |
| entity_type_id | uuid | Yes | - | - |
| entity_type_name | character varying(100) | Yes | - | 100 |
| original_filename | character varying(255) | No | - | 255 |
| stored_filename | character varying(500) | No | - | 500 |
| file_path | text | No | - | - |
| minio_bucket | character varying(100) | No | - | 100 |
| minio_object_key | text | No | - | - |
| minio_object_url | text | Yes | - | - |
| file_size_bytes | int8 | No | - | - |
| file_size_mb | numeric | Yes | - | - |
| mime_type | character varying(100) | Yes | - | 100 |
| file_extension | character varying(10) | Yes | - | 10 |
| file_encoding | character varying(50) | Yes | - | 50 |
| sha256_hash | character varying(64) | No | - | 64 |
| md5_hash | character varying(32) | Yes | - | 32 |
| file_purpose | character varying(100) | Yes | - | 100 |
| file_category | character varying(50) | Yes | - | 50 |
| file_type | character varying(50) | Yes | - | 50 |
| file_source | character varying(100) | Yes | - | 100 |
| file_description | text | Yes | - | - |
| file_tags | jsonb | Yes | - | - |
| record_count | int4 | Yes | - | - |
| column_count | int4 | Yes | - | - |
| has_header | bool | Yes | - | - |
| delimiter | character varying(5) | Yes | - | 5 |
| sheet_name | character varying(100) | Yes | - | 100 |
| data_profile | jsonb | Yes | - | - |
| processing_status | character varying(50) | No | - | 50 |
| processing_stage | character varying(50) | Yes | - | 50 |
| processing_started_at | timestamptz | Yes | - | - |
| processing_completed_at | timestamptz | Yes | - | - |
| processing_duration_seconds | int4 | Yes | - | - |
| processing_error | text | Yes | - | - |
| processing_logs | jsonb | Yes | - | - |
| is_validated | bool | No | - | - |
| validation_status | character varying(50) | Yes | - | 50 |
| validation_score | numeric | Yes | - | - |
| validation_timestamp | timestamptz | Yes | - | - |
| validated_by | uuid | Yes | - | - |
| validation_rules_applied | jsonb | Yes | - | - |
| validation_results | jsonb | Yes | - | - |
| validation_errors | jsonb | Yes | - | - |
| validation_warnings | jsonb | Yes | - | - |
| completeness_score | numeric | Yes | - | - |
| accuracy_score | numeric | Yes | - | - |
| consistency_score | numeric | Yes | - | - |
| duplicate_count | int4 | Yes | - | - |
| null_count | int4 | Yes | - | - |
| error_record_count | int4 | Yes | - | - |
| uploaded_by | uuid | No | - | - |
| uploaded_by_username | character varying(100) | Yes | - | 100 |
| uploaded_by_email | character varying(255) | Yes | - | 255 |
| upload_timestamp | timestamptz | No | now() | - |
| upload_ip_address | character varying(45) | Yes | - | 45 |
| upload_user_agent | text | Yes | - | - |
| upload_session_id | character varying(100) | Yes | - | 100 |
| is_confidential | bool | Yes | - | - |
| is_pii | bool | Yes | - | - |
| is_encrypted | bool | Yes | - | - |
| encryption_algorithm | character varying(50) | Yes | - | 50 |
| access_level | character varying(50) | Yes | - | 50 |
| retention_days | int4 | Yes | - | - |
| expiry_date | timestamptz | Yes | - | - |
| parent_file_id | uuid | Yes | - | - |
| version_number | int4 | Yes | - | - |
| is_latest_version | bool | Yes | - | - |
| replaced_by_file_id | uuid | Yes | - | - |
| source_file_ids | _uuid | Yes | - | - |
| lineage_path | text | Yes | - | - |
| business_owner | uuid | Yes | - | - |
| business_owner_name | character varying(200) | Yes | - | 200 |
| technical_owner | uuid | Yes | - | - |
| technical_owner_name | character varying(200) | Yes | - | 200 |
| data_steward | uuid | Yes | - | - |
| data_steward_name | character varying(200) | Yes | - | 200 |
| target_erp_system_id | uuid | Yes | - | - |
| target_erp_name | character varying(100) | Yes | - | 100 |
| target_module | character varying(100) | Yes | - | 100 |
| target_object | character varying(100) | Yes | - | 100 |
| load_method | character varying(50) | Yes | - | 50 |
| load_template | character varying(200) | Yes | - | 200 |
| download_count | int4 | Yes | - | - |
| last_downloaded_at | timestamptz | Yes | - | - |
| last_downloaded_by | uuid | Yes | - | - |
| view_count | int4 | Yes | - | - |
| last_viewed_at | timestamptz | Yes | - | - |
| custom_attributes | jsonb | Yes | - | - |
| metadata | jsonb | Yes | - | - |
| created_at | timestamptz | No | now() | - |
| created_by | uuid | No | - | - |
| updated_at | timestamptz | Yes | - | - |
| updated_by | uuid | Yes | - | - |
| is_deleted | bool | No | - | - |
| deleted_at | timestamptz | Yes | - | - |
| deleted_by | uuid | Yes | - | - |
| deletion_reason | text | Yes | - | - |
| cleaning_execution_id | uuid | Yes | - | - |
| quality_score | numeric | Yes | - | - |
| cleaning_status | character varying(50) | Yes | - | 50 |
| cleaning_started_at | timestamptz | Yes | - | - |
| cleaning_completed_at | timestamptz | Yes | - | - |
| cleaning_duration_seconds | numeric | Yes | - | - |
| cleaning_records_processed | int4 | Yes | - | - |
| cleaning_records_modified | int4 | Yes | - | - |
| cleaning_error_message | text | Yes | - | - |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| file_catalog_pkey | PRIMARY KEY | `PRIMARY KEY (file_id)` |
| file_catalog_minio_object_key_key | UNIQUE | `UNIQUE (minio_object_key)` |
| file_catalog_sha256_hash_key | UNIQUE | `UNIQUE (sha256_hash)` |
| fk_file_catalog_project | FOREIGN KEY | `FOREIGN KEY (project_id) REFERENCES projects(id)` |
| fk_file_catalog_wave | FOREIGN KEY | `FOREIGN KEY (wave_id) REFERENCES waves(id)` |
| fk_file_catalog_opco | FOREIGN KEY | `FOREIGN KEY (operating_company_id) REFERENCES operating_c...` |
| fk_file_catalog_batch | FOREIGN KEY | `FOREIGN KEY (batch_id) REFERENCES batches(id)` |
| fk_file_catalog_dataset | FOREIGN KEY | `FOREIGN KEY (dataset_id) REFERENCES datasets(id)` |
| fk_file_catalog_entity_type | FOREIGN KEY | `FOREIGN KEY (entity_type_id) REFERENCES entity_types(id)` |
| fk_file_catalog_uploaded_by | FOREIGN KEY | `FOREIGN KEY (uploaded_by) REFERENCES users(id)` |
| fk_file_catalog_validated_by | FOREIGN KEY | `FOREIGN KEY (validated_by) REFERENCES users(id)` |
| fk_file_catalog_created_by | FOREIGN KEY | `FOREIGN KEY (created_by) REFERENCES users(id)` |
| fk_file_catalog_updated_by | FOREIGN KEY | `FOREIGN KEY (updated_by) REFERENCES users(id)` |
| fk_file_catalog_deleted_by | FOREIGN KEY | `FOREIGN KEY (deleted_by) REFERENCES users(id)` |
| fk_file_catalog_parent | FOREIGN KEY | `FOREIGN KEY (parent_file_id) REFERENCES file_catalog(file...` |
| fk_file_catalog_replaced_by | FOREIGN KEY | `FOREIGN KEY (replaced_by_file_id) REFERENCES file_catalog...` |
| fk_file_catalog_erp_system | FOREIGN KEY | `FOREIGN KEY (target_erp_system_id) REFERENCES erp_systems...` |
| fk_file_catalog_business_owner | FOREIGN KEY | `FOREIGN KEY (business_owner) REFERENCES users(id)` |
| fk_file_catalog_technical_owner | FOREIGN KEY | `FOREIGN KEY (technical_owner) REFERENCES users(id)` |
| fk_file_catalog_data_steward | FOREIGN KEY | `FOREIGN KEY (data_steward) REFERENCES users(id)` |
| fk_file_catalog_cleaning_execution | FOREIGN KEY | `FOREIGN KEY (cleaning_execution_id) REFERENCES rule_execu...` |

### Foreign Keys

| Column | References | Constraint |
|--------|------------|------------|
| project_id | projects.id | fk_file_catalog_project |
| wave_id | waves.id | fk_file_catalog_wave |
| operating_company_id | operating_companies.id | fk_file_catalog_opco |
| batch_id | batches.id | fk_file_catalog_batch |
| dataset_id | datasets.id | fk_file_catalog_dataset |
| entity_type_id | entity_types.id | fk_file_catalog_entity_type |
| uploaded_by | users.id | fk_file_catalog_uploaded_by |
| validated_by | users.id | fk_file_catalog_validated_by |
| created_by | users.id | fk_file_catalog_created_by |
| updated_by | users.id | fk_file_catalog_updated_by |
| deleted_by | users.id | fk_file_catalog_deleted_by |
| parent_file_id | file_catalog.file_id | fk_file_catalog_parent |
| replaced_by_file_id | file_catalog.file_id | fk_file_catalog_replaced_by |
| target_erp_system_id | erp_systems.id | fk_file_catalog_erp_system |
| business_owner | users.id | fk_file_catalog_business_owner |
| technical_owner | users.id | fk_file_catalog_technical_owner |
| data_steward | users.id | fk_file_catalog_data_steward |
| cleaning_execution_id | rule_executions.id | fk_file_catalog_cleaning_execution |

### Indexes

| Name | Definition |
|------|------------|
| file_catalog_pkey | `CREATE UNIQUE INDEX file_catalog_pkey ON public.file_catalog USING btree (fil...` |
| file_catalog_minio_object_key_key | `CREATE UNIQUE INDEX file_catalog_minio_object_key_key ON public.file_catalog ...` |
| file_catalog_sha256_hash_key | `CREATE UNIQUE INDEX file_catalog_sha256_hash_key ON public.file_catalog USING...` |
| idx_file_catalog_project_id | `CREATE INDEX idx_file_catalog_project_id ON public.file_catalog USING btree (...` |
| idx_file_catalog_wave_id | `CREATE INDEX idx_file_catalog_wave_id ON public.file_catalog USING btree (wav...` |
| idx_file_catalog_batch_id | `CREATE INDEX idx_file_catalog_batch_id ON public.file_catalog USING btree (ba...` |
| idx_file_catalog_dataset_id | `CREATE INDEX idx_file_catalog_dataset_id ON public.file_catalog USING btree (...` |
| idx_file_catalog_entity_type_id | `CREATE INDEX idx_file_catalog_entity_type_id ON public.file_catalog USING btr...` |
| idx_file_catalog_processing_status | `CREATE INDEX idx_file_catalog_processing_status ON public.file_catalog USING ...` |
| idx_file_catalog_validation_status | `CREATE INDEX idx_file_catalog_validation_status ON public.file_catalog USING ...` |
| idx_file_catalog_is_validated | `CREATE INDEX idx_file_catalog_is_validated ON public.file_catalog USING btree...` |
| idx_file_catalog_uploaded_by | `CREATE INDEX idx_file_catalog_uploaded_by ON public.file_catalog USING btree ...` |
| idx_file_catalog_upload_timestamp | `CREATE INDEX idx_file_catalog_upload_timestamp ON public.file_catalog USING b...` |
| idx_file_catalog_created_at | `CREATE INDEX idx_file_catalog_created_at ON public.file_catalog USING btree (...` |
| idx_file_catalog_original_filename | `CREATE INDEX idx_file_catalog_original_filename ON public.file_catalog USING ...` |
| idx_file_catalog_mime_type | `CREATE INDEX idx_file_catalog_mime_type ON public.file_catalog USING btree (m...` |
| idx_file_catalog_file_type | `CREATE INDEX idx_file_catalog_file_type ON public.file_catalog USING btree (f...` |
| idx_file_catalog_is_deleted | `CREATE INDEX idx_file_catalog_is_deleted ON public.file_catalog USING btree (...` |
| idx_file_catalog_is_latest_version | `CREATE INDEX idx_file_catalog_is_latest_version ON public.file_catalog USING ...` |
| idx_file_catalog_version_number | `CREATE INDEX idx_file_catalog_version_number ON public.file_catalog USING btr...` |
| idx_file_catalog_project_status | `CREATE INDEX idx_file_catalog_project_status ON public.file_catalog USING btr...` |
| idx_file_catalog_project_upload | `CREATE INDEX idx_file_catalog_project_upload ON public.file_catalog USING btr...` |
| idx_file_catalog_wave_status | `CREATE INDEX idx_file_catalog_wave_status ON public.file_catalog USING btree ...` |
| idx_file_catalog_active | `CREATE INDEX idx_file_catalog_active ON public.file_catalog USING btree (is_d...` |
| idx_file_catalog_custom_attributes | `CREATE INDEX idx_file_catalog_custom_attributes ON public.file_catalog USING ...` |
| idx_file_catalog_metadata | `CREATE INDEX idx_file_catalog_metadata ON public.file_catalog USING gin (meta...` |
| idx_file_catalog_tags | `CREATE INDEX idx_file_catalog_tags ON public.file_catalog USING gin (file_tags)` |
| idx_file_catalog_description_fts | `CREATE INDEX idx_file_catalog_description_fts ON public.file_catalog USING gi...` |
| ix_file_catalog_cleaning_status | `CREATE INDEX ix_file_catalog_cleaning_status ON public.file_catalog USING btr...` |
| ix_file_catalog_quality_score | `CREATE INDEX ix_file_catalog_quality_score ON public.file_catalog USING btree...` |
| ix_file_catalog_cleaning_started_at | `CREATE INDEX ix_file_catalog_cleaning_started_at ON public.file_catalog USING...` |
| ix_file_catalog_cleaning_completed_at | `CREATE INDEX ix_file_catalog_cleaning_completed_at ON public.file_catalog USI...` |

---


## files

**Row Count:** 0

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| batch_id | uuid | No | - | - |
| original_filename | character varying(500) | No | - | 500 |
| file_type | filetype | No | - | - |
| mime_type | character varying(100) | No | - | 100 |
| file_size_bytes | int8 | No | - | - |
| sha256_hash | character varying(64) | No | - | 64 |
| row_count | int8 | No | - | - |
| sheet_name | character varying(255) | Yes | - | 255 |
| detected_delimiter | character varying(10) | Yes | - | 10 |
| encoding | character varying(50) | No | - | 50 |
| header_signature_hash | character varying(64) | Yes | - | 64 |
| object_store_url | character varying(1000) | No | - | 1000 |
| object_store_bucket | character varying(255) | No | - | 255 |
| object_store_key | character varying(500) | No | - | 500 |
| status | filestatus | No | - | - |
| processing_started_at | timestamptz | Yes | - | - |
| processing_completed_at | timestamptz | Yes | - | - |
| processing_duration_ms | int4 | Yes | - | - |
| processing_error | text | Yes | - | - |
| sample_profile | json | Yes | - | - |
| id | uuid | No | - | - |
| created_at | timestamptz | No | now() | - |
| updated_at | timestamptz | No | now() | - |
| oracle_fusion_endpoint_id | uuid | Yes | - | - |
| oracle_api_config_id | uuid | Yes | - | - |
| dataset_id | uuid | Yes | - | - |
| target_entity_type_id | uuid | Yes | - | - |
| intended_load_method | character varying(50) | Yes | - | 50 |
| load_method_override_reason | text | Yes | - | - |
| target_environment | character varying(50) | Yes | - | 50 |
| expected_record_count | int4 | Yes | - | - |
| data_quality_threshold | float8 | Yes | - | - |
| upload_purpose | text | Yes | - | - |
| business_priority | character varying(20) | Yes | - | 20 |
| required_by_date | date | Yes | - | - |
| depends_on_file_id | uuid | Yes | - | - |
| dependency_type | character varying(50) | Yes | - | 50 |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| files_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |
| fk_files_batch | FOREIGN KEY | `FOREIGN KEY (batch_id) REFERENCES batches(id)` |
| fk_files_oracle_fusion_endpoint | FOREIGN KEY | `FOREIGN KEY (oracle_fusion_endpoint_id) REFERENCES oracle...` |
| fk_files_oracle_api_config | FOREIGN KEY | `FOREIGN KEY (oracle_api_config_id) REFERENCES oracle_api_...` |
| fk_files_dataset | FOREIGN KEY | `FOREIGN KEY (dataset_id) REFERENCES datasets(id) ON DELET...` |
| fk_files_entity_type | FOREIGN KEY | `FOREIGN KEY (target_entity_type_id) REFERENCES entity_typ...` |
| fk_files_depends_on | FOREIGN KEY | `FOREIGN KEY (depends_on_file_id) REFERENCES files(id) ON ...` |

### Foreign Keys

| Column | References | Constraint |
|--------|------------|------------|
| batch_id | batches.id | fk_files_batch |
| oracle_fusion_endpoint_id | oracle_fusion_endpoints.id | fk_files_oracle_fusion_endpoint |
| oracle_api_config_id | oracle_api_configs.id | fk_files_oracle_api_config |
| dataset_id | datasets.id | fk_files_dataset |
| target_entity_type_id | entity_types.id | fk_files_entity_type |
| depends_on_file_id | files.id | fk_files_depends_on |

### Indexes

| Name | Definition |
|------|------------|
| files_pkey | `CREATE UNIQUE INDEX files_pkey ON public.files USING btree (id)` |
| ix_files_sha256_hash | `CREATE UNIQUE INDEX ix_files_sha256_hash ON public.files USING btree (sha256_...` |
| ix_files_created_at | `CREATE INDEX ix_files_created_at ON public.files USING btree (created_at)` |
| idx_files_status | `CREATE INDEX idx_files_status ON public.files USING btree (status)` |
| ix_files_batch_id | `CREATE INDEX ix_files_batch_id ON public.files USING btree (batch_id)` |
| ix_files_header_signature_hash | `CREATE INDEX ix_files_header_signature_hash ON public.files USING btree (head...` |
| idx_files_hash | `CREATE INDEX idx_files_hash ON public.files USING btree (sha256_hash)` |
| ix_files_updated_at | `CREATE INDEX ix_files_updated_at ON public.files USING btree (updated_at)` |
| idx_files_oracle_endpoint | `CREATE INDEX idx_files_oracle_endpoint ON public.files USING btree (oracle_fu...` |
| idx_files_oracle_config | `CREATE INDEX idx_files_oracle_config ON public.files USING btree (oracle_api_...` |
| idx_files_dataset | `CREATE INDEX idx_files_dataset ON public.files USING btree (dataset_id)` |
| idx_files_target_entity | `CREATE INDEX idx_files_target_entity ON public.files USING btree (target_enti...` |
| idx_files_environment | `CREATE INDEX idx_files_environment ON public.files USING btree (target_enviro...` |
| idx_files_priority | `CREATE INDEX idx_files_priority ON public.files USING btree (business_priority)` |
| idx_files_required_by | `CREATE INDEX idx_files_required_by ON public.files USING btree (required_by_d...` |
| idx_files_depends_on | `CREATE INDEX idx_files_depends_on ON public.files USING btree (depends_on_fil...` |

---


## issue_comments

**Row Count:** 0

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| id | uuid | No | - | - |
| issue_id | uuid | No | - | - |
| parent_comment_id | uuid | Yes | - | - |
| comment_type | commenttype | No | - | - |
| comment_text | text | No | - | - |
| mentions | jsonb | Yes | - | - |
| old_status | character varying(50) | Yes | - | 50 |
| new_status | character varying(50) | Yes | - | 50 |
| attachments | jsonb | Yes | - | - |
| created_by | character varying(100) | No | - | 100 |
| created_at | timestamp | No | - | - |
| updated_at | timestamp | Yes | - | - |
| is_deleted | bool | No | - | - |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| issue_comments_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |
| fk_issue_comments_issue | FOREIGN KEY | `FOREIGN KEY (issue_id) REFERENCES issues(id)` |
| fk_issue_comments_parent | FOREIGN KEY | `FOREIGN KEY (parent_comment_id) REFERENCES issue_comments...` |

### Foreign Keys

| Column | References | Constraint |
|--------|------------|------------|
| issue_id | issues.id | fk_issue_comments_issue |
| parent_comment_id | issue_comments.id | fk_issue_comments_parent |

### Indexes

| Name | Definition |
|------|------------|
| issue_comments_pkey | `CREATE UNIQUE INDEX issue_comments_pkey ON public.issue_comments USING btree ...` |
| idx_comment_issue_created | `CREATE INDEX idx_comment_issue_created ON public.issue_comments USING btree (...` |
| idx_comment_type | `CREATE INDEX idx_comment_type ON public.issue_comments USING btree (comment_t...` |
| ix_issue_comments_created_at | `CREATE INDEX ix_issue_comments_created_at ON public.issue_comments USING btre...` |
| ix_issue_comments_created_by | `CREATE INDEX ix_issue_comments_created_by ON public.issue_comments USING btre...` |
| ix_issue_comments_issue_id | `CREATE INDEX ix_issue_comments_issue_id ON public.issue_comments USING btree ...` |
| ix_issue_comments_parent_comment_id | `CREATE INDEX ix_issue_comments_parent_comment_id ON public.issue_comments USI...` |

---


## issue_history

**Row Count:** 0

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| id | uuid | No | - | - |
| issue_id | uuid | No | - | - |
| field_name | character varying(100) | No | - | 100 |
| old_value | text | Yes | - | - |
| new_value | text | Yes | - | - |
| old_value_json | jsonb | Yes | - | - |
| new_value_json | jsonb | Yes | - | - |
| change_type | character varying(50) | No | - | 50 |
| change_description | text | Yes | - | - |
| changed_by | character varying(100) | No | - | 100 |
| changed_at | timestamp | No | - | - |
| ip_address | character varying(45) | Yes | - | 45 |
| user_agent | character varying(500) | Yes | - | 500 |
| meta_data | jsonb | Yes | - | - |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| issue_history_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |
| fk_issue_history_issue | FOREIGN KEY | `FOREIGN KEY (issue_id) REFERENCES issues(id)` |

### Foreign Keys

| Column | References | Constraint |
|--------|------------|------------|
| issue_id | issues.id | fk_issue_history_issue |

### Indexes

| Name | Definition |
|------|------------|
| issue_history_pkey | `CREATE UNIQUE INDEX issue_history_pkey ON public.issue_history USING btree (id)` |
| idx_history_field | `CREATE INDEX idx_history_field ON public.issue_history USING btree (field_name)` |
| idx_history_issue_time | `CREATE INDEX idx_history_issue_time ON public.issue_history USING btree (issu...` |
| idx_history_user | `CREATE INDEX idx_history_user ON public.issue_history USING btree (changed_by)` |
| ix_issue_history_changed_at | `CREATE INDEX ix_issue_history_changed_at ON public.issue_history USING btree ...` |
| ix_issue_history_changed_by | `CREATE INDEX ix_issue_history_changed_by ON public.issue_history USING btree ...` |
| ix_issue_history_issue_id | `CREATE INDEX ix_issue_history_issue_id ON public.issue_history USING btree (i...` |

---


## issues

**Row Count:** 0

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| project_id | uuid | No | - | - |
| dataset_id | uuid | Yes | - | - |
| title | character varying(500) | No | - | 500 |
| description | text | No | - | - |
| severity | issueseverity | No | - | - |
| category | character varying(100) | Yes | - | 100 |
| tags | jsonb | Yes | - | - |
| status | issuestatus | No | - | - |
| assigned_to | character varying(100) | Yes | - | 100 |
| assigned_at | timestamp | Yes | - | - |
| resolved_by | character varying(100) | Yes | - | 100 |
| resolved_at | timestamp | Yes | - | - |
| resolution_notes | text | Yes | - | - |
| evidence | jsonb | Yes | - | - |
| id | uuid | No | - | - |
| created_at | timestamp | No | now() | - |
| updated_at | timestamp | No | now() | - |
| created_by | character varying(100) | No | - | 100 |
| updated_by | character varying(100) | No | - | 100 |
| issue_number | character varying(50) | No | - | 50 |
| wave_id | uuid | Yes | - | - |
| rule_id | uuid | Yes | - | - |
| batch_id | uuid | Yes | - | - |
| parent_issue_id | uuid | Yes | - | - |
| priority | int4 | No | - | - |
| source | issuesource | No | - | - |
| is_auto_generated | bool | No | - | - |
| raised_by | character varying(100) | No | - | 100 |
| raised_at | timestamp | No | - | - |
| affected_records | int4 | Yes | - | - |
| affected_fields | jsonb | Yes | - | - |
| affected_data | jsonb | Yes | - | - |
| validation_context | jsonb | Yes | - | - |
| attachments | jsonb | Yes | - | - |
| watchers | jsonb | Yes | - | - |
| due_date | timestamp | Yes | - | - |
| estimated_hours | int4 | Yes | - | - |
| actual_hours | int4 | Yes | - | - |
| is_deleted | bool | No | - | - |
| deleted_at | timestamp | Yes | - | - |
| deleted_by | character varying(100) | Yes | - | 100 |
| issue_type | issuetype | No | - | - |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| issues_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |
| fk_issues_project | FOREIGN KEY | `FOREIGN KEY (project_id) REFERENCES projects(id)` |
| fk_issues_dataset | FOREIGN KEY | `FOREIGN KEY (dataset_id) REFERENCES datasets(id)` |
| fk_issues_wave | FOREIGN KEY | `FOREIGN KEY (wave_id) REFERENCES waves(id)` |
| fk_issues_rule | FOREIGN KEY | `FOREIGN KEY (rule_id) REFERENCES rules(id)` |
| fk_issues_batch | FOREIGN KEY | `FOREIGN KEY (batch_id) REFERENCES batches(id)` |
| fk_issues_parent | FOREIGN KEY | `FOREIGN KEY (parent_issue_id) REFERENCES issues(id)` |

### Foreign Keys

| Column | References | Constraint |
|--------|------------|------------|
| project_id | projects.id | fk_issues_project |
| dataset_id | datasets.id | fk_issues_dataset |
| wave_id | waves.id | fk_issues_wave |
| rule_id | rules.id | fk_issues_rule |
| batch_id | batches.id | fk_issues_batch |
| parent_issue_id | issues.id | fk_issues_parent |

### Indexes

| Name | Definition |
|------|------------|
| issues_pkey | `CREATE UNIQUE INDEX issues_pkey ON public.issues USING btree (id)` |
| ix_issues_dataset_id | `CREATE INDEX ix_issues_dataset_id ON public.issues USING btree (dataset_id)` |
| ix_issues_project_id | `CREATE INDEX ix_issues_project_id ON public.issues USING btree (project_id)` |
| ix_issues_assigned_to | `CREATE INDEX ix_issues_assigned_to ON public.issues USING btree (assigned_to)` |
| ix_issues_created_at | `CREATE INDEX ix_issues_created_at ON public.issues USING btree (created_at)` |
| idx_issue_assigned | `CREATE INDEX idx_issue_assigned ON public.issues USING btree (assigned_to, st...` |
| idx_issue_auto_generated | `CREATE INDEX idx_issue_auto_generated ON public.issues USING btree (is_auto_g...` |
| idx_issue_created | `CREATE INDEX idx_issue_created ON public.issues USING btree (created_at)` |
| idx_issue_dataset_type | `CREATE INDEX idx_issue_dataset_type ON public.issues USING btree (dataset_id,...` |
| idx_issue_number | `CREATE INDEX idx_issue_number ON public.issues USING btree (issue_number)` |
| idx_issue_project_status | `CREATE INDEX idx_issue_project_status ON public.issues USING btree (project_i...` |
| idx_issue_severity_status | `CREATE INDEX idx_issue_severity_status ON public.issues USING btree (severity...` |
| ix_issues_batch_id | `CREATE INDEX ix_issues_batch_id ON public.issues USING btree (batch_id)` |
| ix_issues_is_auto_generated | `CREATE INDEX ix_issues_is_auto_generated ON public.issues USING btree (is_aut...` |
| ix_issues_issue_number | `CREATE UNIQUE INDEX ix_issues_issue_number ON public.issues USING btree (issu...` |
| ix_issues_issue_type | `CREATE INDEX ix_issues_issue_type ON public.issues USING btree (issue_type)` |
| ix_issues_parent_issue_id | `CREATE INDEX ix_issues_parent_issue_id ON public.issues USING btree (parent_i...` |
| ix_issues_raised_by | `CREATE INDEX ix_issues_raised_by ON public.issues USING btree (raised_by)` |
| ix_issues_rule_id | `CREATE INDEX ix_issues_rule_id ON public.issues USING btree (rule_id)` |
| ix_issues_severity | `CREATE INDEX ix_issues_severity ON public.issues USING btree (severity)` |
| ix_issues_source | `CREATE INDEX ix_issues_source ON public.issues USING btree (source)` |
| ix_issues_status | `CREATE INDEX ix_issues_status ON public.issues USING btree (status)` |
| ix_issues_wave_id | `CREATE INDEX ix_issues_wave_id ON public.issues USING btree (wave_id)` |

---


## notifications

**Row Count:** 0

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| id | uuid | No | - | - |
| notification_type | character varying(50) | No | - | 50 |
| event_type | character varying(50) | No | - | 50 |
| project_id | uuid | Yes | - | - |
| wave_id | uuid | Yes | - | - |
| load_job_id | uuid | Yes | - | - |
| reconciliation_id | uuid | Yes | - | - |
| sign_off_id | uuid | Yes | - | - |
| recipients | jsonb | No | - | - |
| subject | character varying(500) | Yes | - | 500 |
| message | text | No | - | - |
| status | character varying(20) | No | 'PENDING'::character varying | 20 |
| sent_at | timestamp | Yes | - | - |
| error_message | text | Yes | - | - |
| request_payload | jsonb | Yes | - | - |
| response_payload | jsonb | Yes | - | - |
| retry_count | int4 | No | 0 | - |
| max_retries | int4 | No | 3 | - |
| created_at | timestamp | No | now() | - |
| created_by | character varying(100) | No | 'system'::character varying | 100 |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| notifications_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |
| fk_notifications_project | FOREIGN KEY | `FOREIGN KEY (project_id) REFERENCES projects(id)` |
| fk_notifications_wave | FOREIGN KEY | `FOREIGN KEY (wave_id) REFERENCES waves(id)` |
| fk_notifications_load_job | FOREIGN KEY | `FOREIGN KEY (load_job_id) REFERENCES oracle_load_jobs(id)` |
| fk_notifications_reconciliation | FOREIGN KEY | `FOREIGN KEY (reconciliation_id) REFERENCES reconciliation...` |
| fk_notifications_sign_off | FOREIGN KEY | `FOREIGN KEY (sign_off_id) REFERENCES workflow_sign_offs(id)` |

### Foreign Keys

| Column | References | Constraint |
|--------|------------|------------|
| project_id | projects.id | fk_notifications_project |
| wave_id | waves.id | fk_notifications_wave |
| load_job_id | oracle_load_jobs.id | fk_notifications_load_job |
| reconciliation_id | reconciliations.id | fk_notifications_reconciliation |
| sign_off_id | workflow_sign_offs.id | fk_notifications_sign_off |

### Indexes

| Name | Definition |
|------|------------|
| notifications_pkey | `CREATE UNIQUE INDEX notifications_pkey ON public.notifications USING btree (id)` |
| idx_notifications_notification_type | `CREATE INDEX idx_notifications_notification_type ON public.notifications USIN...` |
| idx_notifications_event_type | `CREATE INDEX idx_notifications_event_type ON public.notifications USING btree...` |
| idx_notifications_status | `CREATE INDEX idx_notifications_status ON public.notifications USING btree (st...` |
| idx_notifications_created_at | `CREATE INDEX idx_notifications_created_at ON public.notifications USING btree...` |
| idx_notifications_project_id | `CREATE INDEX idx_notifications_project_id ON public.notifications USING btree...` |

---


## operating_companies

**Row Count:** 0

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| project_id | uuid | No | - | - |
| parent_opco_id | uuid | Yes | - | - |
| opco_code | character varying(50) | No | - | 50 |
| opco_name | character varying(255) | No | - | 255 |
| short_name | character varying(100) | Yes | - | 100 |
| legal_entity_name | character varying(255) | Yes | - | 255 |
| country | character varying(100) | Yes | - | 100 |
| region | character varying(100) | Yes | - | 100 |
| currency | character varying(10) | Yes | - | 10 |
| level | int4 | No | - | - |
| path | character varying(500) | Yes | - | 500 |
| is_active | bool | No | - | - |
| business_unit | character varying(100) | Yes | - | 100 |
| ledger_name | character varying(100) | Yes | - | 100 |
| metadata | json | Yes | - | - |
| id | uuid | No | - | - |
| created_at | timestamptz | No | now() | - |
| updated_at | timestamptz | No | now() | - |
| created_by | uuid | Yes | - | - |
| updated_by | uuid | Yes | - | - |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| operating_companies_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |
| fk_operating_companies_project | FOREIGN KEY | `FOREIGN KEY (project_id) REFERENCES projects(id)` |
| fk_operating_companies_parent | FOREIGN KEY | `FOREIGN KEY (parent_opco_id) REFERENCES operating_compani...` |

### Foreign Keys

| Column | References | Constraint |
|--------|------------|------------|
| project_id | projects.id | fk_operating_companies_project |
| parent_opco_id | operating_companies.id | fk_operating_companies_parent |

### Indexes

| Name | Definition |
|------|------------|
| operating_companies_pkey | `CREATE UNIQUE INDEX operating_companies_pkey ON public.operating_companies US...` |
| uq_opco_code_per_project | `CREATE UNIQUE INDEX uq_opco_code_per_project ON public.operating_companies US...` |
| ix_operating_companies_parent_opco_id | `CREATE INDEX ix_operating_companies_parent_opco_id ON public.operating_compan...` |
| ix_operating_companies_updated_at | `CREATE INDEX ix_operating_companies_updated_at ON public.operating_companies ...` |
| ix_operating_companies_project_id | `CREATE INDEX ix_operating_companies_project_id ON public.operating_companies ...` |
| ix_operating_companies_created_at | `CREATE INDEX ix_operating_companies_created_at ON public.operating_companies ...` |
| idx_operating_companies_level | `CREATE INDEX idx_operating_companies_level ON public.operating_companies USIN...` |
| ix_operating_companies_created_by | `CREATE INDEX ix_operating_companies_created_by ON public.operating_companies ...` |
| ix_operating_companies_updated_by | `CREATE INDEX ix_operating_companies_updated_by ON public.operating_companies ...` |
| idx_operating_companies_active | `CREATE INDEX idx_operating_companies_active ON public.operating_companies USI...` |

---


## oracle_api_configs

**Row Count:** 0

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| id | uuid | No | gen_random_uuid() | - |
| config_name | character varying(200) | No | - | 200 |
| oracle_cloud_version | character varying(50) | No | - | 50 |
| rest_api_version | character varying(50) | No | - | 50 |
| instance_url | character varying(500) | No | - | 500 |
| environment | character varying(50) | No | - | 50 |
| pod_name | character varying(100) | Yes | - | 100 |
| auth_type | character varying(50) | No | - | 50 |
| auth_url | character varying(500) | Yes | - | 500 |
| client_id | character varying(200) | Yes | - | 200 |
| client_secret_encrypted | character varying(500) | Yes | - | 500 |
| username | character varying(200) | Yes | - | 200 |
| password_encrypted | character varying(500) | Yes | - | 500 |
| scope | character varying(200) | Yes | - | 200 |
| token_expiry_seconds | int4 | Yes | 3600 | - |
| entity_type | character varying(100) | No | - | 100 |
| sub_entity_type | character varying(100) | Yes | - | 100 |
| api_base_path | character varying(500) | Yes | - | 500 |
| api_version_path | character varying(100) | Yes | - | 100 |
| api_entity_path | character varying(200) | Yes | - | 200 |
| http_method | character varying(10) | No | 'POST'::character varying | 10 |
| content_type | character varying(100) | Yes | 'application/json'::charact... | 100 |
| accept_header | character varying(100) | Yes | 'application/json'::charact... | 100 |
| supports_batch | bool | Yes | false | - |
| max_batch_size | int4 | Yes | 100 | - |
| supports_pagination | bool | Yes | true | - |
| page_size | int4 | Yes | 50 | - |
| supports_merge | bool | Yes | false | - |
| supports_delete | bool | Yes | false | - |
| requires_finder | bool | Yes | false | - |
| finder_name | character varying(100) | Yes | - | 100 |
| max_retries | int4 | Yes | 3 | - |
| retry_delay_seconds | int4 | Yes | 5 | - |
| timeout_seconds | int4 | Yes | 120 | - |
| api_documentation_url | character varying(500) | Yes | - | 500 |
| api_release_notes_url | character varying(500) | Yes | - | 500 |
| last_tested_at | timestamp | Yes | - | - |
| last_test_status | character varying(50) | Yes | - | 50 |
| last_test_message | text | Yes | - | - |
| is_active | bool | Yes | true | - |
| created_at | timestamp | No | now() | - |
| created_by | character varying(100) | No | - | 100 |
| updated_at | timestamp | No | now() | - |
| updated_by | character varying(100) | No | - | 100 |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| oracle_api_configs_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |

### Indexes

| Name | Definition |
|------|------------|
| oracle_api_configs_pkey | `CREATE UNIQUE INDEX oracle_api_configs_pkey ON public.oracle_api_configs USIN...` |
| uq_oracle_config_entity_env_version | `CREATE UNIQUE INDEX uq_oracle_config_entity_env_version ON public.oracle_api_...` |
| idx_oracle_configs_entity | `CREATE INDEX idx_oracle_configs_entity ON public.oracle_api_configs USING btr...` |
| idx_oracle_configs_environment | `CREATE INDEX idx_oracle_configs_environment ON public.oracle_api_configs USIN...` |
| idx_oracle_configs_active | `CREATE INDEX idx_oracle_configs_active ON public.oracle_api_configs USING btr...` |
| idx_oracle_configs_cloud_version | `CREATE INDEX idx_oracle_configs_cloud_version ON public.oracle_api_configs US...` |
| idx_oracle_configs_api_version | `CREATE INDEX idx_oracle_configs_api_version ON public.oracle_api_configs USIN...` |

---


## oracle_fusion_endpoint_templates

**Row Count:** 0

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| id | uuid | No | gen_random_uuid() | - |
| schema_id | uuid | No | - | - |
| endpoint_code | character varying(100) | No | - | 100 |
| suggested_field_mappings | jsonb | No | - | - |
| suggested_response_mapping | jsonb | Yes | - | - |
| required_source_fields | jsonb | Yes | - | - |
| optional_source_fields | jsonb | Yes | - | - |
| template_request_payload | jsonb | Yes | - | - |
| validation_rules | jsonb | Yes | - | - |
| implementation_notes | text | Yes | - | - |
| common_issues | text | Yes | - | - |
| is_recommended | bool | No | true | - |
| confidence_score | numeric | Yes | - | - |
| generated_at | timestamp | No | now() | - |
| generated_by | character varying(100) | No | 'system'::character varying | 100 |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| oracle_fusion_endpoint_templates_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |
| fk_oracle_fusion_endpoint_templates_schema | FOREIGN KEY | `FOREIGN KEY (schema_id) REFERENCES oracle_fusion_schemas(id)` |

### Foreign Keys

| Column | References | Constraint |
|--------|------------|------------|
| schema_id | oracle_fusion_schemas.id | fk_oracle_fusion_endpoint_templates_schema |

### Indexes

| Name | Definition |
|------|------------|
| oracle_fusion_endpoint_templates_pkey | `CREATE UNIQUE INDEX oracle_fusion_endpoint_templates_pkey ON public.oracle_fu...` |
| idx_oracle_fusion_templates_schema | `CREATE INDEX idx_oracle_fusion_templates_schema ON public.oracle_fusion_endpo...` |
| idx_oracle_fusion_templates_endpoint | `CREATE INDEX idx_oracle_fusion_templates_endpoint ON public.oracle_fusion_end...` |

---


## oracle_fusion_endpoint_tests

**Row Count:** 0

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| id | uuid | No | gen_random_uuid() | - |
| endpoint_id | uuid | Yes | - | - |
| endpoint_code | character varying(100) | No | - | 100 |
| test_type | character varying(50) | No | - | 50 |
| test_environment | character varying(50) | Yes | - | 50 |
| test_payload | jsonb | No | - | - |
| test_headers | jsonb | Yes | - | - |
| executed_at | timestamp | Yes | - | - |
| execution_duration_ms | int4 | Yes | - | - |
| test_status | character varying(50) | No | - | 50 |
| http_status_code | int4 | Yes | - | - |
| response_body | jsonb | Yes | - | - |
| response_headers | jsonb | Yes | - | - |
| validations_passed | jsonb | Yes | - | - |
| validations_failed | jsonb | Yes | - | - |
| error_details | text | Yes | - | - |
| oracle_ids_captured | jsonb | Yes | - | - |
| rollback_required | bool | No | false | - |
| rollback_completed | bool | No | false | - |
| rollback_details | jsonb | Yes | - | - |
| initiated_by | character varying(100) | Yes | - | 100 |
| created_at | timestamp | No | now() | - |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| oracle_fusion_endpoint_tests_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |
| fk_oracle_fusion_endpoint_tests_endpoint | FOREIGN KEY | `FOREIGN KEY (endpoint_id) REFERENCES oracle_fusion_endpoi...` |

### Foreign Keys

| Column | References | Constraint |
|--------|------------|------------|
| endpoint_id | oracle_fusion_endpoints.id | fk_oracle_fusion_endpoint_tests_endpoint |

### Indexes

| Name | Definition |
|------|------------|
| oracle_fusion_endpoint_tests_pkey | `CREATE UNIQUE INDEX oracle_fusion_endpoint_tests_pkey ON public.oracle_fusion...` |
| idx_oracle_fusion_tests_endpoint | `CREATE INDEX idx_oracle_fusion_tests_endpoint ON public.oracle_fusion_endpoin...` |
| idx_oracle_fusion_tests_status | `CREATE INDEX idx_oracle_fusion_tests_status ON public.oracle_fusion_endpoint_...` |

---


## oracle_fusion_endpoints

**Row Count:** 0

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| id | uuid | No | gen_random_uuid() | - |
| endpoint_code | character varying(100) | No | - | 100 |
| endpoint_name | character varying(200) | No | - | 200 |
| description | text | Yes | - | - |
| erp_system_id | uuid | Yes | - | - |
| erp_module_id | uuid | Yes | - | - |
| entity_type_id | uuid | Yes | - | - |
| entity_sub_type_id | uuid | Yes | - | - |
| protocol | character varying(10) | No | - | 10 |
| rest_endpoint_url | character varying(500) | Yes | - | 500 |
| rest_method | character varying(10) | Yes | - | 10 |
| rest_parent_endpoint_id | uuid | Yes | - | - |
| rest_parent_id_field | character varying(100) | Yes | - | 100 |
| soap_service_url | character varying(500) | Yes | - | 500 |
| soap_operation | character varying(200) | Yes | - | 200 |
| soap_namespace | character varying(500) | Yes | - | 500 |
| request_payload_template | jsonb | Yes | - | - |
| request_headers | jsonb | Yes | - | - |
| response_id_field | character varying(100) | Yes | - | 100 |
| response_mapping | jsonb | Yes | - | - |
| clientdata_table_name | character varying(200) | No | - | 200 |
| clientdata_schema_name | character varying(100) | No | 'public'::character varying | 100 |
| field_mapping_version | character varying(10) | No | 'v1'::character varying | 10 |
| field_mappings | jsonb | No | - | - |
| reference_data_joins | jsonb | Yes | - | - |
| batch_size | int4 | No | 100 | - |
| max_parallel_threads | int4 | No | 5 | - |
| retry_count | int4 | No | 3 | - |
| retry_delay_seconds | int4 | No | 5 | - |
| timeout_seconds | int4 | No | 300 | - |
| depends_on_endpoint_id | uuid | Yes | - | - |
| dependency_type | character varying(50) | Yes | - | 50 |
| dependency_field_mapping | jsonb | Yes | - | - |
| load_sequence | int4 | Yes | - | - |
| pre_load_validation_rules | jsonb | Yes | - | - |
| post_load_validation_rules | jsonb | Yes | - | - |
| is_active | bool | No | true | - |
| is_test_mode | bool | No | false | - |
| created_by | character varying(100) | Yes | - | 100 |
| created_at | timestamp | No | now() | - |
| updated_at | timestamp | No | now() | - |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| oracle_fusion_endpoints_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |
| fk_oracle_fusion_endpoints_system | FOREIGN KEY | `FOREIGN KEY (erp_system_id) REFERENCES erp_systems(id)` |
| fk_oracle_fusion_endpoints_module | FOREIGN KEY | `FOREIGN KEY (erp_module_id) REFERENCES erp_modules(id)` |
| fk_oracle_fusion_endpoints_entity_type | FOREIGN KEY | `FOREIGN KEY (entity_type_id) REFERENCES entity_types(id)` |
| fk_oracle_fusion_endpoints_entity_sub_type | FOREIGN KEY | `FOREIGN KEY (entity_sub_type_id) REFERENCES entity_types(id)` |
| fk_oracle_fusion_endpoints_rest_parent | FOREIGN KEY | `FOREIGN KEY (rest_parent_endpoint_id) REFERENCES oracle_f...` |
| fk_oracle_fusion_endpoints_depends_on | FOREIGN KEY | `FOREIGN KEY (depends_on_endpoint_id) REFERENCES oracle_fu...` |

### Foreign Keys

| Column | References | Constraint |
|--------|------------|------------|
| erp_system_id | erp_systems.id | fk_oracle_fusion_endpoints_system |
| erp_module_id | erp_modules.id | fk_oracle_fusion_endpoints_module |
| entity_type_id | entity_types.id | fk_oracle_fusion_endpoints_entity_type |
| entity_sub_type_id | entity_types.id | fk_oracle_fusion_endpoints_entity_sub_type |
| rest_parent_endpoint_id | oracle_fusion_endpoints.id | fk_oracle_fusion_endpoints_rest_parent |
| depends_on_endpoint_id | oracle_fusion_endpoints.id | fk_oracle_fusion_endpoints_depends_on |

### Indexes

| Name | Definition |
|------|------------|
| oracle_fusion_endpoints_pkey | `CREATE UNIQUE INDEX oracle_fusion_endpoints_pkey ON public.oracle_fusion_endp...` |
| oracle_fusion_endpoints_endpoint_code_key | `CREATE UNIQUE INDEX oracle_fusion_endpoints_endpoint_code_key ON public.oracl...` |
| idx_oracle_fusion_endpoints_code | `CREATE INDEX idx_oracle_fusion_endpoints_code ON public.oracle_fusion_endpoin...` |
| idx_oracle_fusion_endpoints_entity | `CREATE INDEX idx_oracle_fusion_endpoints_entity ON public.oracle_fusion_endpo...` |
| idx_oracle_fusion_endpoints_protocol | `CREATE INDEX idx_oracle_fusion_endpoints_protocol ON public.oracle_fusion_end...` |
| idx_oracle_fusion_endpoints_active | `CREATE INDEX idx_oracle_fusion_endpoints_active ON public.oracle_fusion_endpo...` |

---


## oracle_fusion_load_details

**Row Count:** 0

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| id | uuid | No | gen_random_uuid() | - |
| execution_id | uuid | No | - | - |
| endpoint_id | uuid | No | - | - |
| source_record_id | character varying(200) | Yes | - | 200 |
| source_row_number | int4 | Yes | - | - |
| request_payload | jsonb | Yes | - | - |
| request_headers | jsonb | Yes | - | - |
| response_status_code | int4 | Yes | - | - |
| response_body | jsonb | Yes | - | - |
| response_headers | jsonb | Yes | - | - |
| oracle_ids_captured | jsonb | Yes | - | - |
| load_status | character varying(50) | No | - | 50 |
| error_message | text | Yes | - | - |
| error_code | character varying(100) | Yes | - | 100 |
| retry_count | int4 | No | 0 | - |
| last_retry_at | timestamp | Yes | - | - |
| processing_time_ms | int4 | Yes | - | - |
| created_at | timestamp | No | now() | - |
| updated_at | timestamp | No | now() | - |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| oracle_fusion_load_details_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |
| fk_oracle_fusion_load_details_execution | FOREIGN KEY | `FOREIGN KEY (execution_id) REFERENCES oracle_fusion_load_...` |
| fk_oracle_fusion_load_details_endpoint | FOREIGN KEY | `FOREIGN KEY (endpoint_id) REFERENCES oracle_fusion_endpoi...` |

### Foreign Keys

| Column | References | Constraint |
|--------|------------|------------|
| execution_id | oracle_fusion_load_executions.id | fk_oracle_fusion_load_details_execution |
| endpoint_id | oracle_fusion_endpoints.id | fk_oracle_fusion_load_details_endpoint |

### Indexes

| Name | Definition |
|------|------------|
| oracle_fusion_load_details_pkey | `CREATE UNIQUE INDEX oracle_fusion_load_details_pkey ON public.oracle_fusion_l...` |
| idx_oracle_fusion_details_execution | `CREATE INDEX idx_oracle_fusion_details_execution ON public.oracle_fusion_load...` |
| idx_oracle_fusion_details_status | `CREATE INDEX idx_oracle_fusion_details_status ON public.oracle_fusion_load_de...` |

---


## oracle_fusion_load_executions

**Row Count:** 0

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| id | uuid | No | gen_random_uuid() | - |
| endpoint_id | uuid | No | - | - |
| dataset_version_id | uuid | Yes | - | - |
| load_file_id | uuid | Yes | - | - |
| project_id | uuid | Yes | - | - |
| batch_id | uuid | Yes | - | - |
| execution_mode | character varying(50) | No | 'serial'::character varying | 50 |
| thread_count | int4 | No | 1 | - |
| oracle_environment | character varying(50) | Yes | - | 50 |
| oracle_pod_url | character varying(500) | Yes | - | 500 |
| oracle_username | character varying(200) | Yes | - | 200 |
| status | character varying(50) | No | 'pending'::character varying | 50 |
| total_records | int4 | Yes | - | - |
| records_processed | int4 | No | 0 | - |
| records_succeeded | int4 | No | 0 | - |
| records_failed | int4 | No | 0 | - |
| records_skipped | int4 | No | 0 | - |
| started_at | timestamp | Yes | - | - |
| completed_at | timestamp | Yes | - | - |
| duration_seconds | int4 | Yes | - | - |
| oracle_job_ids | jsonb | Yes | - | - |
| success_details | jsonb | Yes | - | - |
| error_summary | jsonb | Yes | - | - |
| celery_task_id | character varying(255) | Yes | - | 255 |
| celery_worker_name | character varying(200) | Yes | - | 200 |
| initiated_by | character varying(100) | Yes | - | 100 |
| created_at | timestamp | No | now() | - |
| updated_at | timestamp | No | now() | - |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| oracle_fusion_load_executions_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |
| fk_oracle_fusion_load_executions_endpoint | FOREIGN KEY | `FOREIGN KEY (endpoint_id) REFERENCES oracle_fusion_endpoi...` |
| fk_oracle_fusion_load_executions_version | FOREIGN KEY | `FOREIGN KEY (dataset_version_id) REFERENCES dataset_versi...` |
| fk_oracle_fusion_load_executions_file | FOREIGN KEY | `FOREIGN KEY (load_file_id) REFERENCES files(id)` |
| fk_oracle_fusion_load_executions_project | FOREIGN KEY | `FOREIGN KEY (project_id) REFERENCES projects(id)` |
| fk_oracle_fusion_load_executions_batch | FOREIGN KEY | `FOREIGN KEY (batch_id) REFERENCES batches(id)` |

### Foreign Keys

| Column | References | Constraint |
|--------|------------|------------|
| endpoint_id | oracle_fusion_endpoints.id | fk_oracle_fusion_load_executions_endpoint |
| dataset_version_id | dataset_versions.id | fk_oracle_fusion_load_executions_version |
| load_file_id | files.id | fk_oracle_fusion_load_executions_file |
| project_id | projects.id | fk_oracle_fusion_load_executions_project |
| batch_id | batches.id | fk_oracle_fusion_load_executions_batch |

### Indexes

| Name | Definition |
|------|------------|
| oracle_fusion_load_executions_pkey | `CREATE UNIQUE INDEX oracle_fusion_load_executions_pkey ON public.oracle_fusio...` |
| idx_oracle_fusion_executions_endpoint | `CREATE INDEX idx_oracle_fusion_executions_endpoint ON public.oracle_fusion_lo...` |
| idx_oracle_fusion_executions_status | `CREATE INDEX idx_oracle_fusion_executions_status ON public.oracle_fusion_load...` |
| idx_oracle_fusion_executions_project | `CREATE INDEX idx_oracle_fusion_executions_project ON public.oracle_fusion_loa...` |

---


## oracle_fusion_reference_data

**Row Count:** 0

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| id | uuid | No | gen_random_uuid() | - |
| endpoint_code | character varying(100) | No | - | 100 |
| entity_type | character varying(100) | No | - | 100 |
| source_record_id | character varying(200) | No | - | 200 |
| source_system_code | character varying(100) | Yes | - | 100 |
| oracle_party_id | character varying(200) | Yes | - | 200 |
| oracle_supplier_id | character varying(200) | Yes | - | 200 |
| oracle_customer_id | character varying(200) | Yes | - | 200 |
| oracle_site_id | character varying(200) | Yes | - | 200 |
| oracle_address_id | character varying(200) | Yes | - | 200 |
| oracle_contact_id | character varying(200) | Yes | - | 200 |
| oracle_bank_account_id | character varying(200) | Yes | - | 200 |
| oracle_party_name | character varying(500) | Yes | - | 500 |
| oracle_party_number | character varying(200) | Yes | - | 200 |
| oracle_account_number | character varying(200) | Yes | - | 200 |
| oracle_all_ids | jsonb | Yes | - | - |
| project_id | uuid | Yes | - | - |
| load_execution_id | uuid | Yes | - | - |
| is_active | bool | No | true | - |
| created_at | timestamp | No | now() | - |
| updated_at | timestamp | No | now() | - |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| oracle_fusion_reference_data_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |
| fk_oracle_fusion_reference_data_project | FOREIGN KEY | `FOREIGN KEY (project_id) REFERENCES projects(id)` |
| fk_oracle_fusion_reference_data_execution | FOREIGN KEY | `FOREIGN KEY (load_execution_id) REFERENCES oracle_fusion_...` |

### Foreign Keys

| Column | References | Constraint |
|--------|------------|------------|
| project_id | projects.id | fk_oracle_fusion_reference_data_project |
| load_execution_id | oracle_fusion_load_executions.id | fk_oracle_fusion_reference_data_execution |

### Indexes

| Name | Definition |
|------|------------|
| oracle_fusion_reference_data_pkey | `CREATE UNIQUE INDEX oracle_fusion_reference_data_pkey ON public.oracle_fusion...` |
| idx_oracle_fusion_refdata_endpoint | `CREATE INDEX idx_oracle_fusion_refdata_endpoint ON public.oracle_fusion_refer...` |
| idx_oracle_fusion_refdata_entity | `CREATE INDEX idx_oracle_fusion_refdata_entity ON public.oracle_fusion_referen...` |
| idx_oracle_fusion_refdata_source | `CREATE INDEX idx_oracle_fusion_refdata_source ON public.oracle_fusion_referen...` |

---


## oracle_fusion_schemas

**Row Count:** 0

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| id | uuid | No | gen_random_uuid() | - |
| endpoint_code | character varying(100) | No | - | 100 |
| endpoint_url | character varying(500) | No | - | 500 |
| protocol | character varying(10) | No | - | 10 |
| oracle_environment | character varying(50) | Yes | - | 50 |
| oracle_pod_url | character varying(500) | Yes | - | 500 |
| extraction_method | character varying(50) | Yes | - | 50 |
| raw_schema | jsonb | No | - | - |
| fields | jsonb | No | - | - |
| required_fields | jsonb | Yes | - | - |
| optional_fields | jsonb | Yes | - | - |
| nested_structures | jsonb | Yes | - | - |
| sample_request_payload | jsonb | Yes | - | - |
| sample_response_payload | jsonb | Yes | - | - |
| extraction_timestamp | timestamp | No | now() | - |
| extraction_success | bool | No | true | - |
| extraction_error | text | Yes | - | - |
| schema_version | character varying(50) | Yes | - | 50 |
| is_latest | bool | No | true | - |
| created_by | character varying(100) | Yes | - | 100 |
| created_at | timestamp | No | now() | - |
| updated_at | timestamp | No | now() | - |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| oracle_fusion_schemas_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |

### Indexes

| Name | Definition |
|------|------------|
| oracle_fusion_schemas_pkey | `CREATE UNIQUE INDEX oracle_fusion_schemas_pkey ON public.oracle_fusion_schema...` |
| idx_oracle_fusion_schemas_endpoint | `CREATE INDEX idx_oracle_fusion_schemas_endpoint ON public.oracle_fusion_schem...` |
| idx_oracle_fusion_schemas_protocol | `CREATE INDEX idx_oracle_fusion_schemas_protocol ON public.oracle_fusion_schem...` |
| idx_oracle_fusion_schemas_latest | `CREATE INDEX idx_oracle_fusion_schemas_latest ON public.oracle_fusion_schemas...` |

---


## oracle_fusion_validation_issues

**Row Count:** 0

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| id | uuid | No | gen_random_uuid() | - |
| endpoint_id | uuid | Yes | - | - |
| endpoint_code | character varying(100) | No | - | 100 |
| validation_type | character varying(50) | No | - | 50 |
| severity | character varying(20) | No | - | 20 |
| issue_category | character varying(50) | Yes | - | 50 |
| issue_description | text | No | - | - |
| field_name | character varying(200) | Yes | - | 200 |
| expected_value | text | Yes | - | - |
| actual_value | text | Yes | - | - |
| clientdata_table_name | character varying(200) | Yes | - | 200 |
| source_field_name | character varying(200) | Yes | - | 200 |
| suggested_fix | text | Yes | - | - |
| auto_fixable | bool | No | false | - |
| test_payload | jsonb | Yes | - | - |
| test_response | jsonb | Yes | - | - |
| error_message | text | Yes | - | - |
| issue_status | character varying(50) | No | 'open'::character varying | 50 |
| resolved_at | timestamp | Yes | - | - |
| resolved_by | character varying(100) | Yes | - | 100 |
| resolution_notes | text | Yes | - | - |
| detected_at | timestamp | No | now() | - |
| detected_by | character varying(100) | Yes | - | 100 |
| last_checked_at | timestamp | Yes | - | - |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| oracle_fusion_validation_issues_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |
| fk_oracle_fusion_validation_issues_endpoint | FOREIGN KEY | `FOREIGN KEY (endpoint_id) REFERENCES oracle_fusion_endpoi...` |

### Foreign Keys

| Column | References | Constraint |
|--------|------------|------------|
| endpoint_id | oracle_fusion_endpoints.id | fk_oracle_fusion_validation_issues_endpoint |

### Indexes

| Name | Definition |
|------|------------|
| oracle_fusion_validation_issues_pkey | `CREATE UNIQUE INDEX oracle_fusion_validation_issues_pkey ON public.oracle_fus...` |
| idx_oracle_fusion_validation_endpoint | `CREATE INDEX idx_oracle_fusion_validation_endpoint ON public.oracle_fusion_va...` |
| idx_oracle_fusion_validation_status | `CREATE INDEX idx_oracle_fusion_validation_status ON public.oracle_fusion_vali...` |

---


## oracle_load_jobs

**Row Count:** 0

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| id | uuid | No | gen_random_uuid() | - |
| job_name | character varying(200) | Yes | - | 200 |
| project_id | uuid | Yes | - | - |
| wave_id | uuid | Yes | - | - |
| dataset_id | uuid | Yes | - | - |
| oracle_api_config_id | uuid | No | - | - |
| oracle_template_id | uuid | Yes | - | - |
| job_type | character varying(50) | Yes | - | 50 |
| load_mode | character varying(50) | Yes | - | 50 |
| batch_number | int4 | Yes | - | - |
| payload_json | jsonb | Yes | - | - |
| payload_size_kb | int4 | Yes | - | - |
| record_count | int4 | Yes | - | - |
| status | character varying(50) | Yes | - | 50 |
| submitted_at | timestamp | Yes | - | - |
| submitted_by | character varying(100) | Yes | - | 100 |
| completed_at | timestamp | Yes | - | - |
| oracle_job_id | character varying(200) | Yes | - | 200 |
| oracle_request_id | character varying(200) | Yes | - | 200 |
| oracle_response | jsonb | Yes | - | - |
| records_submitted | int4 | Yes | - | - |
| records_loaded | int4 | Yes | - | - |
| records_failed | int4 | Yes | - | - |
| error_count | int4 | Yes | - | - |
| error_details | jsonb | Yes | - | - |
| created_at | timestamp | No | now() | - |
| created_by | character varying(100) | No | - | 100 |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| oracle_load_jobs_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |
| fk_oracle_load_jobs_project | FOREIGN KEY | `FOREIGN KEY (project_id) REFERENCES projects(id)` |
| fk_oracle_load_jobs_wave | FOREIGN KEY | `FOREIGN KEY (wave_id) REFERENCES waves(id)` |
| fk_oracle_load_jobs_dataset | FOREIGN KEY | `FOREIGN KEY (dataset_id) REFERENCES datasets(id)` |

### Foreign Keys

| Column | References | Constraint |
|--------|------------|------------|
| project_id | projects.id | fk_oracle_load_jobs_project |
| wave_id | waves.id | fk_oracle_load_jobs_wave |
| dataset_id | datasets.id | fk_oracle_load_jobs_dataset |

### Indexes

| Name | Definition |
|------|------------|
| oracle_load_jobs_pkey | `CREATE UNIQUE INDEX oracle_load_jobs_pkey ON public.oracle_load_jobs USING bt...` |
| idx_oracle_jobs_project | `CREATE INDEX idx_oracle_jobs_project ON public.oracle_load_jobs USING btree (...` |
| idx_oracle_jobs_wave | `CREATE INDEX idx_oracle_jobs_wave ON public.oracle_load_jobs USING btree (wav...` |
| idx_oracle_jobs_dataset | `CREATE INDEX idx_oracle_jobs_dataset ON public.oracle_load_jobs USING btree (...` |
| idx_oracle_jobs_config | `CREATE INDEX idx_oracle_jobs_config ON public.oracle_load_jobs USING btree (o...` |
| idx_oracle_jobs_status | `CREATE INDEX idx_oracle_jobs_status ON public.oracle_load_jobs USING btree (s...` |
| idx_oracle_jobs_submitted_at | `CREATE INDEX idx_oracle_jobs_submitted_at ON public.oracle_load_jobs USING bt...` |
| idx_oracle_jobs_oracle_job_id | `CREATE INDEX idx_oracle_jobs_oracle_job_id ON public.oracle_load_jobs USING b...` |

---


## oracle_load_results

**Row Count:** 0

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| id | uuid | No | gen_random_uuid() | - |
| load_job_id | uuid | No | - | - |
| source_row_number | int4 | Yes | - | - |
| source_record_id | character varying(200) | Yes | - | 200 |
| entity_type | character varying(100) | Yes | - | 100 |
| oracle_object_id | character varying(200) | Yes | - | 200 |
| oracle_object_number | character varying(200) | Yes | - | 200 |
| load_status | character varying(50) | Yes | - | 50 |
| error_message | text | Yes | - | - |
| error_code | character varying(50) | Yes | - | 50 |
| reconciled | bool | Yes | false | - |
| reconciled_at | timestamp | Yes | - | - |
| reconciled_by | character varying(100) | Yes | - | 100 |
| created_at | timestamp | No | now() | - |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| oracle_load_results_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |
| fk_oracle_load_results_job | FOREIGN KEY | `FOREIGN KEY (load_job_id) REFERENCES oracle_load_jobs(id)` |

### Foreign Keys

| Column | References | Constraint |
|--------|------------|------------|
| load_job_id | oracle_load_jobs.id | fk_oracle_load_results_job |

### Indexes

| Name | Definition |
|------|------------|
| oracle_load_results_pkey | `CREATE UNIQUE INDEX oracle_load_results_pkey ON public.oracle_load_results US...` |
| idx_oracle_results_job | `CREATE INDEX idx_oracle_results_job ON public.oracle_load_results USING btree...` |
| idx_oracle_results_status | `CREATE INDEX idx_oracle_results_status ON public.oracle_load_results USING bt...` |
| idx_oracle_results_source_row | `CREATE INDEX idx_oracle_results_source_row ON public.oracle_load_results USIN...` |
| idx_oracle_results_oracle_id | `CREATE INDEX idx_oracle_results_oracle_id ON public.oracle_load_results USING...` |
| idx_oracle_results_reconciled | `CREATE INDEX idx_oracle_results_reconciled ON public.oracle_load_results USIN...` |

---


## oracle_payload_templates

**Row Count:** 0

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| id | uuid | No | gen_random_uuid() | - |
| template_name | character varying(200) | No | - | 200 |
| oracle_api_config_id | uuid | No | - | - |
| oracle_cloud_version | character varying(50) | No | - | 50 |
| rest_api_version | character varying(50) | No | - | 50 |
| entity_type | character varying(100) | No | - | 100 |
| sub_entity_type | character varying(100) | Yes | - | 100 |
| payload_template | jsonb | No | - | - |
| sample_payload | jsonb | Yes | - | - |
| field_mappings | jsonb | No | - | - |
| required_fields | _text | No | - | - |
| optional_fields | _text | Yes | - | - |
| conditional_fields | jsonb | Yes | - | - |
| default_values | jsonb | Yes | - | - |
| field_max_lengths | jsonb | Yes | - | - |
| field_data_types | jsonb | Yes | - | - |
| value_set_validations | jsonb | Yes | - | - |
| min_api_version | character varying(50) | Yes | - | 50 |
| max_api_version | character varying(50) | Yes | - | 50 |
| deprecated_fields | _text | Yes | - | - |
| new_fields_in_version | jsonb | Yes | - | - |
| description | text | Yes | - | - |
| documentation_url | character varying(500) | Yes | - | 500 |
| is_active | bool | Yes | true | - |
| created_at | timestamp | No | now() | - |
| created_by | character varying(100) | No | - | 100 |
| updated_at | timestamp | No | now() | - |
| updated_by | character varying(100) | No | - | 100 |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| oracle_payload_templates_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |
| fk_oracle_payload_templates_config | FOREIGN KEY | `FOREIGN KEY (oracle_api_config_id) REFERENCES oracle_api_...` |

### Foreign Keys

| Column | References | Constraint |
|--------|------------|------------|
| oracle_api_config_id | oracle_api_configs.id | fk_oracle_payload_templates_config |

### Indexes

| Name | Definition |
|------|------------|
| oracle_payload_templates_pkey | `CREATE UNIQUE INDEX oracle_payload_templates_pkey ON public.oracle_payload_te...` |
| uq_template_entity_version_name | `CREATE UNIQUE INDEX uq_template_entity_version_name ON public.oracle_payload_...` |
| idx_oracle_templates_entity | `CREATE INDEX idx_oracle_templates_entity ON public.oracle_payload_templates U...` |
| idx_oracle_templates_config | `CREATE INDEX idx_oracle_templates_config ON public.oracle_payload_templates U...` |
| idx_oracle_templates_active | `CREATE INDEX idx_oracle_templates_active ON public.oracle_payload_templates U...` |
| idx_oracle_templates_cloud_version | `CREATE INDEX idx_oracle_templates_cloud_version ON public.oracle_payload_temp...` |

---


## project_rules

**Row Count:** 0

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| id | uuid | No | gen_random_uuid() | - |
| project_id | uuid | No | - | - |
| rule_id | uuid | No | - | - |
| is_enabled | bool | Yes | - | - |
| override_priority | int4 | Yes | - | - |
| override_config | json | Yes | - | - |
| approved_by | character varying(255) | Yes | - | 255 |
| approved_at | timestamptz | Yes | - | - |
| approval_notes | text | Yes | - | - |
| created_at | timestamptz | No | now() | - |
| updated_at | timestamptz | No | now() | - |
| created_by | character varying(255) | Yes | - | 255 |
| updated_by | character varying(255) | Yes | - | 255 |
| excluded_datasets | jsonb | Yes | - | - |
| excluded_batches | jsonb | Yes | - | - |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| project_rules_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |
| fk_project_rules_project | FOREIGN KEY | `FOREIGN KEY (project_id) REFERENCES projects(id)` |
| fk_project_rules_rule | FOREIGN KEY | `FOREIGN KEY (rule_id) REFERENCES rules(id)` |

### Foreign Keys

| Column | References | Constraint |
|--------|------------|------------|
| project_id | projects.id | fk_project_rules_project |
| rule_id | rules.id | fk_project_rules_rule |

### Indexes

| Name | Definition |
|------|------------|
| project_rules_pkey | `CREATE UNIQUE INDEX project_rules_pkey ON public.project_rules USING btree (id)` |
| ix_project_rules_is_enabled | `CREATE INDEX ix_project_rules_is_enabled ON public.project_rules USING btree ...` |
| ix_project_rules_project_id | `CREATE INDEX ix_project_rules_project_id ON public.project_rules USING btree ...` |
| ix_project_rules_rule_id | `CREATE INDEX ix_project_rules_rule_id ON public.project_rules USING btree (ru...` |

---


## projects

**Row Count:** 1

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| project_code | character varying(50) | No | - | 50 |
| project_name | character varying(255) | No | - | 255 |
| client_name | character varying(255) | Yes | - | 255 |
| description | text | Yes | - | - |
| target_system | character varying(100) | Yes | - | 100 |
| go_live_date | date | Yes | - | - |
| status | projectstatus | No | - | - |
| completion_notes | text | Yes | - | - |
| completed_at | timestamptz | Yes | - | - |
| metadata | json | Yes | - | - |
| id | uuid | No | - | - |
| created_at | timestamptz | No | now() | - |
| updated_at | timestamptz | No | now() | - |
| created_by | uuid | Yes | - | - |
| updated_by | uuid | Yes | - | - |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| projects_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |

### Indexes

| Name | Definition |
|------|------------|
| projects_pkey | `CREATE UNIQUE INDEX projects_pkey ON public.projects USING btree (id)` |
| ix_projects_created_by | `CREATE INDEX ix_projects_created_by ON public.projects USING btree (created_by)` |
| ix_projects_created_at | `CREATE INDEX ix_projects_created_at ON public.projects USING btree (created_at)` |
| idx_projects_status | `CREATE INDEX idx_projects_status ON public.projects USING btree (status)` |
| ix_projects_project_code | `CREATE UNIQUE INDEX ix_projects_project_code ON public.projects USING btree (...` |
| ix_projects_updated_at | `CREATE INDEX ix_projects_updated_at ON public.projects USING btree (updated_at)` |
| ix_projects_updated_by | `CREATE INDEX ix_projects_updated_by ON public.projects USING btree (updated_by)` |
| idx_projects_client | `CREATE INDEX idx_projects_client ON public.projects USING btree (client_name)` |

---


## readiness_checks

**Row Count:** 0

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| version_id | uuid | No | - | - |
| check_code | character varying(100) | No | - | 100 |
| check_name | character varying(255) | No | - | 255 |
| check_type | character varying(50) | No | - | 50 |
| check_parameters | json | Yes | - | - |
| executed_at | timestamptz | Yes | - | - |
| status | readinesscheckstatus | No | - | - |
| result_message | text | Yes | - | - |
| result_details | json | Yes | - | - |
| failure_count | int4 | No | - | - |
| warning_count | int4 | No | - | - |
| evidence_summary | json | Yes | - | - |
| id | uuid | No | - | - |
| created_at | timestamptz | No | now() | - |
| updated_at | timestamptz | No | now() | - |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| readiness_checks_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |
| fk_readiness_checks_version | FOREIGN KEY | `FOREIGN KEY (version_id) REFERENCES dataset_versions(id)` |

### Foreign Keys

| Column | References | Constraint |
|--------|------------|------------|
| version_id | dataset_versions.id | fk_readiness_checks_version |

### Indexes

| Name | Definition |
|------|------------|
| readiness_checks_pkey | `CREATE UNIQUE INDEX readiness_checks_pkey ON public.readiness_checks USING bt...` |
| uq_check_code_per_version | `CREATE UNIQUE INDEX uq_check_code_per_version ON public.readiness_checks USIN...` |
| idx_readiness_checks_status | `CREATE INDEX idx_readiness_checks_status ON public.readiness_checks USING btr...` |
| ix_readiness_checks_updated_at | `CREATE INDEX ix_readiness_checks_updated_at ON public.readiness_checks USING ...` |
| ix_readiness_checks_created_at | `CREATE INDEX ix_readiness_checks_created_at ON public.readiness_checks USING ...` |
| ix_readiness_checks_version_id | `CREATE INDEX ix_readiness_checks_version_id ON public.readiness_checks USING ...` |

---


## reconciliation_discrepancies

**Row Count:** 0

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| id | uuid | No | - | - |
| reconciliation_id | uuid | No | - | - |
| source_row_number | int4 | Yes | - | - |
| source_record_id | character varying(200) | Yes | - | 200 |
| oracle_object_id | character varying(200) | Yes | - | 200 |
| discrepancy_type | character varying(50) | No | - | 50 |
| field_name | character varying(200) | Yes | - | 200 |
| source_value | text | Yes | - | - |
| oracle_value | text | Yes | - | - |
| severity | character varying(20) | Yes | 'MEDIUM'::character varying | 20 |
| status | character varying(20) | No | 'OPEN'::character varying | 20 |
| resolution_notes | text | Yes | - | - |
| resolved_by | character varying(100) | Yes | - | 100 |
| resolved_at | timestamp | Yes | - | - |
| details | jsonb | Yes | - | - |
| created_at | timestamp | No | now() | - |
| created_by | character varying(100) | No | 'system'::character varying | 100 |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| reconciliation_discrepancies_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |
| fk_reconciliation_discrepancies_reconciliation | FOREIGN KEY | `FOREIGN KEY (reconciliation_id) REFERENCES reconciliation...` |

### Foreign Keys

| Column | References | Constraint |
|--------|------------|------------|
| reconciliation_id | reconciliations.id | fk_reconciliation_discrepancies_reconciliation |

### Indexes

| Name | Definition |
|------|------------|
| reconciliation_discrepancies_pkey | `CREATE UNIQUE INDEX reconciliation_discrepancies_pkey ON public.reconciliatio...` |
| idx_recon_discrepancies_reconciliation_id | `CREATE INDEX idx_recon_discrepancies_reconciliation_id ON public.reconciliati...` |
| idx_recon_discrepancies_status | `CREATE INDEX idx_recon_discrepancies_status ON public.reconciliation_discrepa...` |
| idx_recon_discrepancies_type | `CREATE INDEX idx_recon_discrepancies_type ON public.reconciliation_discrepanc...` |
| idx_recon_discrepancies_severity | `CREATE INDEX idx_recon_discrepancies_severity ON public.reconciliation_discre...` |

---


## reconciliations

**Row Count:** 0

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| id | uuid | No | - | - |
| load_job_id | uuid | No | - | - |
| project_id | uuid | Yes | - | - |
| wave_id | uuid | Yes | - | - |
| dataset_id | uuid | Yes | - | - |
| reconciliation_name | character varying(200) | Yes | - | 200 |
| reconciliation_type | character varying(20) | No | 'FULL'::character varying | 20 |
| status | character varying(20) | No | 'PENDING'::character varying | 20 |
| source_record_count | int4 | Yes | - | - |
| oracle_record_count | int4 | Yes | - | - |
| matched_record_count | int4 | Yes | - | - |
| discrepancy_count | int4 | Yes | - | - |
| match_percentage | numeric | Yes | - | - |
| config | jsonb | Yes | - | - |
| reconciliation_result | jsonb | Yes | - | - |
| started_at | timestamp | Yes | - | - |
| completed_at | timestamp | Yes | - | - |
| duration_seconds | int4 | Yes | - | - |
| approved | bool | No | false | - |
| approved_by | character varying(100) | Yes | - | 100 |
| approved_at | timestamp | Yes | - | - |
| approval_comments | text | Yes | - | - |
| rejected | bool | No | false | - |
| rejected_by | character varying(100) | Yes | - | 100 |
| rejected_at | timestamp | Yes | - | - |
| rejection_reason | text | Yes | - | - |
| error_message | text | Yes | - | - |
| error_details | jsonb | Yes | - | - |
| created_at | timestamp | No | now() | - |
| created_by | character varying(100) | No | 'system'::character varying | 100 |
| updated_at | timestamp | No | now() | - |
| updated_by | character varying(100) | Yes | - | 100 |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| reconciliations_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |
| fk_reconciliations_load_job | FOREIGN KEY | `FOREIGN KEY (load_job_id) REFERENCES oracle_load_jobs(id)` |
| fk_reconciliations_project | FOREIGN KEY | `FOREIGN KEY (project_id) REFERENCES projects(id)` |
| fk_reconciliations_wave | FOREIGN KEY | `FOREIGN KEY (wave_id) REFERENCES waves(id)` |
| fk_reconciliations_dataset | FOREIGN KEY | `FOREIGN KEY (dataset_id) REFERENCES datasets(id)` |

### Foreign Keys

| Column | References | Constraint |
|--------|------------|------------|
| load_job_id | oracle_load_jobs.id | fk_reconciliations_load_job |
| project_id | projects.id | fk_reconciliations_project |
| wave_id | waves.id | fk_reconciliations_wave |
| dataset_id | datasets.id | fk_reconciliations_dataset |

### Indexes

| Name | Definition |
|------|------------|
| reconciliations_pkey | `CREATE UNIQUE INDEX reconciliations_pkey ON public.reconciliations USING btre...` |
| idx_reconciliations_load_job_id | `CREATE INDEX idx_reconciliations_load_job_id ON public.reconciliations USING ...` |
| idx_reconciliations_status | `CREATE INDEX idx_reconciliations_status ON public.reconciliations USING btree...` |
| idx_reconciliations_created_at | `CREATE INDEX idx_reconciliations_created_at ON public.reconciliations USING b...` |
| idx_reconciliations_project_id | `CREATE INDEX idx_reconciliations_project_id ON public.reconciliations USING b...` |
| idx_reconciliations_wave_id | `CREATE INDEX idx_reconciliations_wave_id ON public.reconciliations USING btre...` |

---


## report_schedules

**Row Count:** 0

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| id | uuid | No | - | - |
| report_name | character varying(200) | No | - | 200 |
| report_type | character varying(50) | No | - | 50 |
| description | text | Yes | - | - |
| schedule_type | character varying(20) | No | - | 20 |
| schedule_config | jsonb | No | - | - |
| parameters | jsonb | Yes | - | - |
| recipients | jsonb | No | - | - |
| enabled | bool | No | true | - |
| last_run_at | timestamp | Yes | - | - |
| next_run_at | timestamp | Yes | - | - |
| last_run_status | character varying(20) | Yes | - | 20 |
| last_run_error | text | Yes | - | - |
| created_at | timestamp | No | now() | - |
| created_by | character varying(100) | No | - | 100 |
| updated_at | timestamp | No | now() | - |
| updated_by | character varying(100) | Yes | - | 100 |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| report_schedules_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |

### Indexes

| Name | Definition |
|------|------------|
| report_schedules_pkey | `CREATE UNIQUE INDEX report_schedules_pkey ON public.report_schedules USING bt...` |
| idx_report_schedules_report_type | `CREATE INDEX idx_report_schedules_report_type ON public.report_schedules USIN...` |
| idx_report_schedules_enabled | `CREATE INDEX idx_report_schedules_enabled ON public.report_schedules USING bt...` |
| idx_report_schedules_next_run_at | `CREATE INDEX idx_report_schedules_next_run_at ON public.report_schedules USIN...` |

---


## roles

**Row Count:** 16

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| id | uuid | No | - | - |
| role_code | character varying(50) | No | - | 50 |
| role_name | character varying(200) | No | - | 200 |
| description | text | Yes | - | - |
| permissions | jsonb | No | '{}'::jsonb | - |
| can_sign_off | bool | No | false | - |
| sign_off_scope | character varying(100) | Yes | - | 100 |
| parent_role_id | uuid | Yes | - | - |
| raci_responsibilities | jsonb | Yes | - | - |
| is_active | bool | No | true | - |
| is_system_role | bool | No | false | - |
| created_at | timestamp | No | now() | - |
| created_by | character varying(100) | Yes | - | 100 |
| updated_at | timestamp | No | now() | - |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| roles_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |
| fk_roles_parent | FOREIGN KEY | `FOREIGN KEY (parent_role_id) REFERENCES roles(id)` |

### Foreign Keys

| Column | References | Constraint |
|--------|------------|------------|
| parent_role_id | roles.id | fk_roles_parent |

### Indexes

| Name | Definition |
|------|------------|
| roles_pkey | `CREATE UNIQUE INDEX roles_pkey ON public.roles USING btree (id)` |
| roles_role_code_key | `CREATE UNIQUE INDEX roles_role_code_key ON public.roles USING btree (role_code)` |
| idx_roles_role_code | `CREATE INDEX idx_roles_role_code ON public.roles USING btree (role_code)` |
| idx_roles_is_active | `CREATE INDEX idx_roles_is_active ON public.roles USING btree (is_active)` |
| idx_roles_can_sign_off | `CREATE INDEX idx_roles_can_sign_off ON public.roles USING btree (can_sign_off)` |

---


## row_anomalies

**Row Count:** 0

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| version_id | uuid | No | - | - |
| row_id | uuid | No | - | - |
| anomaly_type | character varying(100) | No | - | 100 |
| severity | character varying(20) | No | - | 20 |
| affected_columns | jsonb | Yes | - | - |
| description | text | No | - | - |
| details | jsonb | Yes | - | - |
| detected_by_check_id | uuid | Yes | - | - |
| detected_at | timestamptz | No | - | - |
| status | character varying(20) | No | - | 20 |
| resolution_notes | text | Yes | - | - |
| resolved_by | uuid | Yes | - | - |
| resolved_at | timestamptz | Yes | - | - |
| evidence_snapshot | jsonb | Yes | - | - |
| id | uuid | No | - | - |
| created_at | timestamptz | No | now() | - |
| updated_at | timestamptz | No | now() | - |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| row_anomalies_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |
| fk_row_anomalies_version | FOREIGN KEY | `FOREIGN KEY (version_id) REFERENCES dataset_versions(id)` |
| fk_row_anomalies_row | FOREIGN KEY | `FOREIGN KEY (row_id) REFERENCES version_rows(id)` |
| fk_row_anomalies_check | FOREIGN KEY | `FOREIGN KEY (detected_by_check_id) REFERENCES readiness_c...` |

### Foreign Keys

| Column | References | Constraint |
|--------|------------|------------|
| version_id | dataset_versions.id | fk_row_anomalies_version |
| row_id | version_rows.id | fk_row_anomalies_row |
| detected_by_check_id | readiness_checks.id | fk_row_anomalies_check |

### Indexes

| Name | Definition |
|------|------------|
| row_anomalies_pkey | `CREATE UNIQUE INDEX row_anomalies_pkey ON public.row_anomalies USING btree (id)` |
| idx_row_anomalies_version | `CREATE INDEX idx_row_anomalies_version ON public.row_anomalies USING btree (v...` |
| idx_row_anomalies_version_status | `CREATE INDEX idx_row_anomalies_version_status ON public.row_anomalies USING b...` |
| ix_row_anomalies_updated_at | `CREATE INDEX ix_row_anomalies_updated_at ON public.row_anomalies USING btree ...` |
| ix_row_anomalies_created_at | `CREATE INDEX ix_row_anomalies_created_at ON public.row_anomalies USING btree ...` |
| idx_row_anomalies_type | `CREATE INDEX idx_row_anomalies_type ON public.row_anomalies USING btree (anom...` |
| idx_row_anomalies_status | `CREATE INDEX idx_row_anomalies_status ON public.row_anomalies USING btree (st...` |
| ix_row_anomalies_version_id | `CREATE INDEX ix_row_anomalies_version_id ON public.row_anomalies USING btree ...` |
| ix_row_anomalies_row_id | `CREATE INDEX ix_row_anomalies_row_id ON public.row_anomalies USING btree (row...` |
| idx_row_anomalies_row | `CREATE INDEX idx_row_anomalies_row ON public.row_anomalies USING btree (row_id)` |
| idx_row_anomalies_severity | `CREATE INDEX idx_row_anomalies_severity ON public.row_anomalies USING btree (...` |

---


## rule_categories

**Row Count:** 5

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| id | uuid | No | gen_random_uuid() | - |
| category_code | character varying(50) | No | - | 50 |
| category_name | character varying(255) | No | - | 255 |
| module | character varying(100) | Yes | - | 100 |
| description | text | Yes | - | - |
| display_order | int4 | Yes | - | - |
| is_active | bool | Yes | - | - |
| created_at | timestamptz | No | now() | - |
| updated_at | timestamptz | No | now() | - |
| created_by | character varying(255) | Yes | - | 255 |
| updated_by | character varying(255) | Yes | - | 255 |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| rule_categories_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |

### Indexes

| Name | Definition |
|------|------------|
| rule_categories_pkey | `CREATE UNIQUE INDEX rule_categories_pkey ON public.rule_categories USING btre...` |
| ix_rule_categories_category_code | `CREATE UNIQUE INDEX ix_rule_categories_category_code ON public.rule_categorie...` |
| ix_rule_categories_module | `CREATE INDEX ix_rule_categories_module ON public.rule_categories USING btree ...` |

---


## rule_dependencies

**Row Count:** 0

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| id | uuid | No | gen_random_uuid() | - |
| rule_id | uuid | No | - | - |
| depends_on_rule_id | uuid | No | - | - |
| dependency_type | character varying(50) | No | - | 50 |
| description | text | Yes | - | - |
| created_at | timestamptz | No | now() | - |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| rule_dependencies_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |
| fk_rule_dependencies_rule | FOREIGN KEY | `FOREIGN KEY (rule_id) REFERENCES rules(id)` |
| fk_rule_dependencies_depends_on | FOREIGN KEY | `FOREIGN KEY (depends_on_rule_id) REFERENCES rules(id)` |

### Foreign Keys

| Column | References | Constraint |
|--------|------------|------------|
| rule_id | rules.id | fk_rule_dependencies_rule |
| depends_on_rule_id | rules.id | fk_rule_dependencies_depends_on |

### Indexes

| Name | Definition |
|------|------------|
| rule_dependencies_pkey | `CREATE UNIQUE INDEX rule_dependencies_pkey ON public.rule_dependencies USING ...` |
| ix_rule_dependencies_depends_on_rule_id | `CREATE INDEX ix_rule_dependencies_depends_on_rule_id ON public.rule_dependenc...` |
| ix_rule_dependencies_rule_id | `CREATE INDEX ix_rule_dependencies_rule_id ON public.rule_dependencies USING b...` |

---


## rule_execution_details

**Row Count:** 0

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| id | uuid | No | gen_random_uuid() | - |
| execution_id | uuid | No | - | - |
| record_id | character varying(255) | Yes | - | 255 |
| field_name | character varying(255) | Yes | - | 255 |
| value_before | text | Yes | - | - |
| value_after | text | Yes | - | - |
| passed | bool | Yes | - | - |
| validation_message | text | Yes | - | - |
| confidence_score | int4 | Yes | - | - |
| created_at | timestamptz | No | now() | - |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| rule_execution_details_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |
| fk_rule_execution_details_execution | FOREIGN KEY | `FOREIGN KEY (execution_id) REFERENCES rule_executions(id)` |

### Foreign Keys

| Column | References | Constraint |
|--------|------------|------------|
| execution_id | rule_executions.id | fk_rule_execution_details_execution |

### Indexes

| Name | Definition |
|------|------------|
| rule_execution_details_pkey | `CREATE UNIQUE INDEX rule_execution_details_pkey ON public.rule_execution_deta...` |
| ix_rule_execution_details_execution_id | `CREATE INDEX ix_rule_execution_details_execution_id ON public.rule_execution_...` |
| ix_rule_execution_details_record_id | `CREATE INDEX ix_rule_execution_details_record_id ON public.rule_execution_det...` |

---


## rule_executions

**Row Count:** 0

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| id | uuid | No | gen_random_uuid() | - |
| rule_id | uuid | No | - | - |
| dataset_version_id | uuid | Yes | - | - |
| batch_id | uuid | Yes | - | - |
| execution_timestamp | timestamptz | No | now() | - |
| execution_duration_ms | int4 | Yes | - | - |
| records_processed | int4 | Yes | - | - |
| records_passed | int4 | Yes | - | - |
| records_failed | int4 | Yes | - | - |
| records_modified | int4 | Yes | - | - |
| execution_status | character varying(50) | Yes | - | 50 |
| error_message | text | Yes | - | - |
| error_details | json | Yes | - | - |
| executed_by | character varying(255) | Yes | - | 255 |
| execution_mode | character varying(50) | Yes | - | 50 |
| created_at | timestamptz | No | now() | - |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| rule_executions_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |
| fk_rule_executions_rule | FOREIGN KEY | `FOREIGN KEY (rule_id) REFERENCES rules(id)` |
| fk_rule_executions_version | FOREIGN KEY | `FOREIGN KEY (dataset_version_id) REFERENCES dataset_versi...` |
| fk_rule_executions_batch | FOREIGN KEY | `FOREIGN KEY (batch_id) REFERENCES batches(id)` |

### Foreign Keys

| Column | References | Constraint |
|--------|------------|------------|
| rule_id | rules.id | fk_rule_executions_rule |
| dataset_version_id | dataset_versions.id | fk_rule_executions_version |
| batch_id | batches.id | fk_rule_executions_batch |

### Indexes

| Name | Definition |
|------|------------|
| rule_executions_pkey | `CREATE UNIQUE INDEX rule_executions_pkey ON public.rule_executions USING btre...` |
| ix_rule_executions_batch_id | `CREATE INDEX ix_rule_executions_batch_id ON public.rule_executions USING btre...` |
| ix_rule_executions_dataset_version_id | `CREATE INDEX ix_rule_executions_dataset_version_id ON public.rule_executions ...` |
| ix_rule_executions_execution_status | `CREATE INDEX ix_rule_executions_execution_status ON public.rule_executions US...` |
| ix_rule_executions_execution_timestamp | `CREATE INDEX ix_rule_executions_execution_timestamp ON public.rule_executions...` |
| ix_rule_executions_rule_id | `CREATE INDEX ix_rule_executions_rule_id ON public.rule_executions USING btree...` |

---


## rule_scopes

**Row Count:** 3

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| id | uuid | No | gen_random_uuid() | - |
| scope_code | character varying(50) | No | - | 50 |
| scope_name | character varying(255) | No | - | 255 |
| scope_type | character varying(50) | No | - | 50 |
| country_code | character varying(2) | Yes | - | 2 |
| description | text | Yes | - | - |
| is_active | bool | Yes | - | - |
| created_at | timestamptz | No | now() | - |
| updated_at | timestamptz | No | now() | - |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| rule_scopes_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |

### Indexes

| Name | Definition |
|------|------------|
| rule_scopes_pkey | `CREATE UNIQUE INDEX rule_scopes_pkey ON public.rule_scopes USING btree (id)` |
| ix_rule_scopes_country_code | `CREATE INDEX ix_rule_scopes_country_code ON public.rule_scopes USING btree (c...` |
| ix_rule_scopes_scope_code | `CREATE UNIQUE INDEX ix_rule_scopes_scope_code ON public.rule_scopes USING btr...` |
| ix_rule_scopes_scope_type | `CREATE INDEX ix_rule_scopes_scope_type ON public.rule_scopes USING btree (sco...` |

---


## rule_templates

**Row Count:** 0

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| id | uuid | No | gen_random_uuid() | - |
| template_code | character varying(100) | No | - | 100 |
| template_name | character varying(255) | No | - | 255 |
| category | character varying(100) | Yes | - | 100 |
| description | text | Yes | - | - |
| rule_type | character varying(50) | No | - | 50 |
| template_definition | json | No | - | - |
| parameters_schema | json | Yes | - | - |
| example_usage | text | Yes | - | - |
| example_parameters | json | Yes | - | - |
| is_active | bool | Yes | - | - |
| created_at | timestamptz | No | now() | - |
| updated_at | timestamptz | No | now() | - |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| rule_templates_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |

### Indexes

| Name | Definition |
|------|------------|
| rule_templates_pkey | `CREATE UNIQUE INDEX rule_templates_pkey ON public.rule_templates USING btree ...` |
| ix_rule_templates_category | `CREATE INDEX ix_rule_templates_category ON public.rule_templates USING btree ...` |
| ix_rule_templates_template_code | `CREATE UNIQUE INDEX ix_rule_templates_template_code ON public.rule_templates ...` |

---


## rules

**Row Count:** 10

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| id | uuid | No | gen_random_uuid() | - |
| rule_code | character varying(100) | No | - | 100 |
| rule_name | character varying(255) | No | - | 255 |
| category_id | uuid | No | - | - |
| scope_id | uuid | No | - | - |
| description | text | No | - | - |
| example_before | text | Yes | - | - |
| example_after | text | Yes | - | - |
| reason | text | Yes | - | - |
| rule_type | character varying(50) | No | - | 50 |
| rule_definition | json | No | - | - |
| priority | int4 | Yes | - | - |
| execution_order | int4 | Yes | - | - |
| is_blocking | bool | Yes | - | - |
| status | character varying(50) | Yes | - | 50 |
| version | character varying(50) | Yes | - | 50 |
| effective_from | date | Yes | - | - |
| effective_to | date | Yes | - | - |
| business_owner | character varying(255) | Yes | - | 255 |
| technical_owner | character varying(255) | Yes | - | 255 |
| created_at | timestamptz | No | now() | - |
| updated_at | timestamptz | No | now() | - |
| created_by | character varying(255) | Yes | - | 255 |
| updated_by | character varying(255) | Yes | - | 255 |
| applicable_erp_systems | jsonb | Yes | - | - |
| applicable_entity_types | jsonb | Yes | - | - |
| tags | jsonb | Yes | - | - |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| rules_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |
| fk_rules_category | FOREIGN KEY | `FOREIGN KEY (category_id) REFERENCES rule_categories(id)` |
| fk_rules_scope | FOREIGN KEY | `FOREIGN KEY (scope_id) REFERENCES rule_scopes(id)` |

### Foreign Keys

| Column | References | Constraint |
|--------|------------|------------|
| category_id | rule_categories.id | fk_rules_category |
| scope_id | rule_scopes.id | fk_rules_scope |

### Indexes

| Name | Definition |
|------|------------|
| rules_pkey | `CREATE UNIQUE INDEX rules_pkey ON public.rules USING btree (id)` |
| ix_rules_category_id | `CREATE INDEX ix_rules_category_id ON public.rules USING btree (category_id)` |
| ix_rules_execution_order | `CREATE INDEX ix_rules_execution_order ON public.rules USING btree (execution_...` |
| ix_rules_priority | `CREATE INDEX ix_rules_priority ON public.rules USING btree (priority)` |
| ix_rules_rule_code | `CREATE UNIQUE INDEX ix_rules_rule_code ON public.rules USING btree (rule_code)` |
| ix_rules_scope_id | `CREATE INDEX ix_rules_scope_id ON public.rules USING btree (scope_id)` |
| ix_rules_status | `CREATE INDEX ix_rules_status ON public.rules USING btree (status)` |

---


## ruleset_rules

**Row Count:** 0

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| ruleset_id | uuid | No | - | - |
| rule_code | character varying(100) | No | - | 100 |
| rule_name | character varying(255) | No | - | 255 |
| priority | int4 | No | - | - |
| description | text | Yes | - | - |
| rule_expression | text | No | - | - |
| applies_to_column | character varying(255) | Yes | - | 255 |
| applies_to_columns | jsonb | Yes | - | - |
| on_failure | character varying(50) | No | - | 50 |
| is_active | bool | No | - | - |
| execution_order | int4 | No | - | - |
| meta_data | jsonb | Yes | - | - |
| id | uuid | No | - | - |
| created_at | timestamptz | No | now() | - |
| updated_at | timestamptz | No | now() | - |
| created_by | uuid | Yes | - | - |
| updated_by | uuid | Yes | - | - |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| ruleset_rules_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |
| fk_ruleset_rules_ruleset | FOREIGN KEY | `FOREIGN KEY (ruleset_id) REFERENCES rulesets(id)` |

### Foreign Keys

| Column | References | Constraint |
|--------|------------|------------|
| ruleset_id | rulesets.id | fk_ruleset_rules_ruleset |

### Indexes

| Name | Definition |
|------|------------|
| ruleset_rules_pkey | `CREATE UNIQUE INDEX ruleset_rules_pkey ON public.ruleset_rules USING btree (id)` |
| uq_rule_code_per_ruleset | `CREATE UNIQUE INDEX uq_rule_code_per_ruleset ON public.ruleset_rules USING bt...` |
| idx_rules_active | `CREATE INDEX idx_rules_active ON public.ruleset_rules USING btree (is_active)` |
| ix_ruleset_rules_created_at | `CREATE INDEX ix_ruleset_rules_created_at ON public.ruleset_rules USING btree ...` |
| ix_ruleset_rules_created_by | `CREATE INDEX ix_ruleset_rules_created_by ON public.ruleset_rules USING btree ...` |
| ix_ruleset_rules_ruleset_id | `CREATE INDEX ix_ruleset_rules_ruleset_id ON public.ruleset_rules USING btree ...` |
| ix_ruleset_rules_updated_at | `CREATE INDEX ix_ruleset_rules_updated_at ON public.ruleset_rules USING btree ...` |
| ix_ruleset_rules_updated_by | `CREATE INDEX ix_ruleset_rules_updated_by ON public.ruleset_rules USING btree ...` |

---


## rulesets

**Row Count:** 0

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| project_id | uuid | No | - | - |
| ruleset_code | character varying(100) | No | - | 100 |
| ruleset_name | character varying(255) | No | - | 255 |
| version | int4 | No | - | - |
| description | text | Yes | - | - |
| rule_type | character varying(50) | No | - | 50 |
| applies_to_domain | character varying(100) | Yes | - | 100 |
| is_locked | bool | No | - | - |
| locked_at | timestamptz | Yes | - | - |
| locked_by | uuid | Yes | - | - |
| is_active | bool | No | - | - |
| id | uuid | No | - | - |
| created_at | timestamptz | No | now() | - |
| updated_at | timestamptz | No | now() | - |
| created_by | uuid | Yes | - | - |
| updated_by | uuid | Yes | - | - |
| meta_data | jsonb | Yes | - | - |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| rulesets_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |
| fk_rulesets_project | FOREIGN KEY | `FOREIGN KEY (project_id) REFERENCES projects(id)` |

### Foreign Keys

| Column | References | Constraint |
|--------|------------|------------|
| project_id | projects.id | fk_rulesets_project |

### Indexes

| Name | Definition |
|------|------------|
| rulesets_pkey | `CREATE UNIQUE INDEX rulesets_pkey ON public.rulesets USING btree (id)` |
| uq_ruleset_version | `CREATE UNIQUE INDEX uq_ruleset_version ON public.rulesets USING btree (projec...` |
| idx_rulesets_locked | `CREATE INDEX idx_rulesets_locked ON public.rulesets USING btree (is_locked)` |
| ix_rulesets_updated_at | `CREATE INDEX ix_rulesets_updated_at ON public.rulesets USING btree (updated_at)` |
| ix_rulesets_updated_by | `CREATE INDEX ix_rulesets_updated_by ON public.rulesets USING btree (updated_by)` |
| idx_rulesets_type | `CREATE INDEX idx_rulesets_type ON public.rulesets USING btree (rule_type)` |
| ix_rulesets_project_id | `CREATE INDEX ix_rulesets_project_id ON public.rulesets USING btree (project_id)` |
| ix_rulesets_created_at | `CREATE INDEX ix_rulesets_created_at ON public.rulesets USING btree (created_at)` |
| ix_rulesets_created_by | `CREATE INDEX ix_rulesets_created_by ON public.rulesets USING btree (created_by)` |

---


## transform_operations

**Row Count:** 0

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| transform_set_id | uuid | No | - | - |
| step_order | int4 | No | - | - |
| operation_type | transformoperationtype | No | - | - |
| operation_name | character varying(255) | No | - | 255 |
| description | text | Yes | - | - |
| scope_type | scopetype | No | - | - |
| scope_filter_expression | text | Yes | - | - |
| scope_row_ids | json | Yes | - | - |
| parameters | json | No | - | - |
| is_executed | bool | No | - | - |
| execution_order | int4 | Yes | - | - |
| rows_affected | int4 | No | - | - |
| execution_error | text | Yes | - | - |
| is_valid | bool | No | - | - |
| validation_errors | json | Yes | - | - |
| metadata | json | Yes | - | - |
| id | uuid | No | - | - |
| created_at | timestamptz | No | now() | - |
| updated_at | timestamptz | No | now() | - |
| created_by | uuid | Yes | - | - |
| updated_by | uuid | Yes | - | - |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| transform_operations_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |
| fk_transform_operations_transform_set | FOREIGN KEY | `FOREIGN KEY (transform_set_id) REFERENCES transform_sets(id)` |

### Foreign Keys

| Column | References | Constraint |
|--------|------------|------------|
| transform_set_id | transform_sets.id | fk_transform_operations_transform_set |

### Indexes

| Name | Definition |
|------|------------|
| transform_operations_pkey | `CREATE UNIQUE INDEX transform_operations_pkey ON public.transform_operations ...` |
| uq_step_order_per_set | `CREATE UNIQUE INDEX uq_step_order_per_set ON public.transform_operations USIN...` |
| idx_transform_operations_type | `CREATE INDEX idx_transform_operations_type ON public.transform_operations USI...` |
| ix_transform_operations_transform_set_id | `CREATE INDEX ix_transform_operations_transform_set_id ON public.transform_ope...` |
| ix_transform_operations_created_by | `CREATE INDEX ix_transform_operations_created_by ON public.transform_operation...` |
| ix_transform_operations_updated_by | `CREATE INDEX ix_transform_operations_updated_by ON public.transform_operation...` |
| ix_transform_operations_updated_at | `CREATE INDEX ix_transform_operations_updated_at ON public.transform_operation...` |
| ix_transform_operations_created_at | `CREATE INDEX ix_transform_operations_created_at ON public.transform_operation...` |

---


## transform_sets

**Row Count:** 0

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| dataset_id | uuid | No | - | - |
| parent_version_id | uuid | No | - | - |
| template_id | uuid | Yes | - | - |
| set_name | character varying(255) | No | - | 255 |
| description | text | Yes | - | - |
| status | transformstatus | No | - | - |
| job_id | character varying(100) | Yes | - | 100 |
| execution_started_at | timestamptz | Yes | - | - |
| execution_completed_at | timestamptz | Yes | - | - |
| execution_duration_ms | int4 | Yes | - | - |
| execution_error | text | Yes | - | - |
| operations_count | int4 | No | - | - |
| rows_processed | int4 | No | - | - |
| rows_affected | int4 | No | - | - |
| metadata | json | Yes | - | - |
| id | uuid | No | - | - |
| created_at | timestamptz | No | now() | - |
| updated_at | timestamptz | No | now() | - |
| created_by | uuid | Yes | - | - |
| updated_by | uuid | Yes | - | - |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| transform_sets_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |
| fk_transform_sets_dataset | FOREIGN KEY | `FOREIGN KEY (dataset_id) REFERENCES datasets(id)` |
| fk_transform_sets_parent_version | FOREIGN KEY | `FOREIGN KEY (parent_version_id) REFERENCES dataset_versio...` |
| fk_transform_sets_template | FOREIGN KEY | `FOREIGN KEY (template_id) REFERENCES transform_templates(id)` |

### Foreign Keys

| Column | References | Constraint |
|--------|------------|------------|
| dataset_id | datasets.id | fk_transform_sets_dataset |
| parent_version_id | dataset_versions.id | fk_transform_sets_parent_version |
| template_id | transform_templates.id | fk_transform_sets_template |

### Indexes

| Name | Definition |
|------|------------|
| transform_sets_pkey | `CREATE UNIQUE INDEX transform_sets_pkey ON public.transform_sets USING btree ...` |
| ix_transform_sets_job_id | `CREATE INDEX ix_transform_sets_job_id ON public.transform_sets USING btree (j...` |
| ix_transform_sets_updated_at | `CREATE INDEX ix_transform_sets_updated_at ON public.transform_sets USING btre...` |
| ix_transform_sets_updated_by | `CREATE INDEX ix_transform_sets_updated_by ON public.transform_sets USING btre...` |
| idx_transform_sets_status | `CREATE INDEX idx_transform_sets_status ON public.transform_sets USING btree (...` |
| ix_transform_sets_dataset_id | `CREATE INDEX ix_transform_sets_dataset_id ON public.transform_sets USING btre...` |
| ix_transform_sets_created_at | `CREATE INDEX ix_transform_sets_created_at ON public.transform_sets USING btre...` |
| ix_transform_sets_created_by | `CREATE INDEX ix_transform_sets_created_by ON public.transform_sets USING btre...` |
| idx_transform_sets_job | `CREATE INDEX idx_transform_sets_job ON public.transform_sets USING btree (job...` |
| ix_transform_sets_parent_version_id | `CREATE INDEX ix_transform_sets_parent_version_id ON public.transform_sets USI...` |
| ix_transform_sets_template_id | `CREATE INDEX ix_transform_sets_template_id ON public.transform_sets USING btr...` |

---


## transform_templates

**Row Count:** 0

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| project_id | uuid | No | - | - |
| source_transform_set_id | uuid | Yes | - | - |
| decision_id | uuid | Yes | - | - |
| template_code | character varying(100) | No | - | 100 |
| template_name | character varying(255) | No | - | 255 |
| description | text | Yes | - | - |
| domain | character varying(100) | Yes | - | 100 |
| entity_type | character varying(100) | Yes | - | 100 |
| operations_definition | json | No | - | - |
| is_active | bool | No | - | - |
| usage_count | int4 | No | - | - |
| last_used_at | timestamptz | Yes | - | - |
| metadata | json | Yes | - | - |
| id | uuid | No | - | - |
| created_at | timestamptz | No | now() | - |
| updated_at | timestamptz | No | now() | - |
| created_by | uuid | Yes | - | - |
| updated_by | uuid | Yes | - | - |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| transform_templates_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |
| fk_transform_templates_project | FOREIGN KEY | `FOREIGN KEY (project_id) REFERENCES projects(id)` |
| fk_transform_templates_source_set | FOREIGN KEY | `FOREIGN KEY (source_transform_set_id) REFERENCES transfor...` |
| fk_transform_templates_decision | FOREIGN KEY | `FOREIGN KEY (decision_id) REFERENCES decisions(id)` |

### Foreign Keys

| Column | References | Constraint |
|--------|------------|------------|
| project_id | projects.id | fk_transform_templates_project |
| source_transform_set_id | transform_sets.id | fk_transform_templates_source_set |
| decision_id | decisions.id | fk_transform_templates_decision |

### Indexes

| Name | Definition |
|------|------------|
| transform_templates_pkey | `CREATE UNIQUE INDEX transform_templates_pkey ON public.transform_templates US...` |
| uq_template_code_per_project | `CREATE UNIQUE INDEX uq_template_code_per_project ON public.transform_template...` |
| ix_transform_templates_project_id | `CREATE INDEX ix_transform_templates_project_id ON public.transform_templates ...` |
| ix_transform_templates_created_by | `CREATE INDEX ix_transform_templates_created_by ON public.transform_templates ...` |
| ix_transform_templates_decision_id | `CREATE INDEX ix_transform_templates_decision_id ON public.transform_templates...` |
| idx_transform_templates_domain | `CREATE INDEX idx_transform_templates_domain ON public.transform_templates USI...` |
| ix_transform_templates_created_at | `CREATE INDEX ix_transform_templates_created_at ON public.transform_templates ...` |
| ix_transform_templates_updated_at | `CREATE INDEX ix_transform_templates_updated_at ON public.transform_templates ...` |
| ix_transform_templates_updated_by | `CREATE INDEX ix_transform_templates_updated_by ON public.transform_templates ...` |

---


## user_roles

**Row Count:** 16

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| id | uuid | No | - | - |
| user_id | uuid | No | - | - |
| role_id | uuid | No | - | - |
| project_id | uuid | Yes | - | - |
| wave_id | uuid | Yes | - | - |
| valid_from | timestamp | No | now() | - |
| valid_until | timestamp | Yes | - | - |
| assigned_by | uuid | Yes | - | - |
| assigned_at | timestamp | No | now() | - |
| notes | text | Yes | - | - |
| is_primary | bool | No | false | - |
| is_active | bool | No | true | - |
| created_at | timestamptz | No | now() | - |
| updated_at | timestamptz | No | now() | - |
| created_by | uuid | Yes | - | - |
| updated_by | uuid | Yes | - | - |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| user_roles_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |
| fk_user_roles_user | FOREIGN KEY | `FOREIGN KEY (user_id) REFERENCES users(id)` |
| fk_user_roles_role | FOREIGN KEY | `FOREIGN KEY (role_id) REFERENCES roles(id)` |
| fk_user_roles_project | FOREIGN KEY | `FOREIGN KEY (project_id) REFERENCES projects(id)` |
| fk_user_roles_wave | FOREIGN KEY | `FOREIGN KEY (wave_id) REFERENCES waves(id)` |
| fk_user_roles_created_by | FOREIGN KEY | `FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE S...` |
| fk_user_roles_updated_by | FOREIGN KEY | `FOREIGN KEY (updated_by) REFERENCES users(id) ON DELETE S...` |

### Foreign Keys

| Column | References | Constraint |
|--------|------------|------------|
| user_id | users.id | fk_user_roles_user |
| role_id | roles.id | fk_user_roles_role |
| project_id | projects.id | fk_user_roles_project |
| wave_id | waves.id | fk_user_roles_wave |
| created_by | users.id | fk_user_roles_created_by |
| updated_by | users.id | fk_user_roles_updated_by |

### Indexes

| Name | Definition |
|------|------------|
| user_roles_pkey | `CREATE UNIQUE INDEX user_roles_pkey ON public.user_roles USING btree (id)` |
| uq_user_role_project_wave | `CREATE UNIQUE INDEX uq_user_role_project_wave ON public.user_roles USING btre...` |
| idx_user_roles_user_id | `CREATE INDEX idx_user_roles_user_id ON public.user_roles USING btree (user_id)` |
| idx_user_roles_role_id | `CREATE INDEX idx_user_roles_role_id ON public.user_roles USING btree (role_id)` |
| idx_user_roles_project_id | `CREATE INDEX idx_user_roles_project_id ON public.user_roles USING btree (proj...` |
| idx_user_roles_wave_id | `CREATE INDEX idx_user_roles_wave_id ON public.user_roles USING btree (wave_id)` |
| idx_user_roles_valid_from | `CREATE INDEX idx_user_roles_valid_from ON public.user_roles USING btree (vali...` |
| idx_user_roles_valid_until | `CREATE INDEX idx_user_roles_valid_until ON public.user_roles USING btree (val...` |
| idx_user_roles_is_active | `CREATE INDEX idx_user_roles_is_active ON public.user_roles USING btree (is_ac...` |
| idx_user_roles_created_at | `CREATE INDEX idx_user_roles_created_at ON public.user_roles USING btree (crea...` |
| idx_user_roles_updated_at | `CREATE INDEX idx_user_roles_updated_at ON public.user_roles USING btree (upda...` |
| idx_user_roles_created_by | `CREATE INDEX idx_user_roles_created_by ON public.user_roles USING btree (crea...` |
| idx_user_roles_updated_by | `CREATE INDEX idx_user_roles_updated_by ON public.user_roles USING btree (upda...` |

---


## users

**Row Count:** 1

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| id | uuid | No | - | - |
| username | character varying(100) | No | - | 100 |
| email | character varying(200) | No | - | 200 |
| password_hash | character varying(255) | No | - | 255 |
| full_name | character varying(200) | No | - | 200 |
| department | character varying(100) | Yes | - | 100 |
| phone | character varying(50) | Yes | - | 50 |
| location | character varying(100) | Yes | - | 100 |
| is_active | bool | No | true | - |
| is_superuser | bool | No | false | - |
| created_at | timestamp | No | now() | - |
| created_by | character varying(100) | Yes | - | 100 |
| updated_at | timestamp | No | now() | - |
| updated_by | character varying(100) | Yes | - | 100 |
| last_login_at | timestamp | Yes | - | - |
| avatar_url | character varying(500) | Yes | - | 500 |
| timezone | character varying(50) | Yes | 'UTC'::character varying | 50 |
| preferences | jsonb | Yes | - | - |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| users_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |

### Indexes

| Name | Definition |
|------|------------|
| users_pkey | `CREATE UNIQUE INDEX users_pkey ON public.users USING btree (id)` |
| users_username_key | `CREATE UNIQUE INDEX users_username_key ON public.users USING btree (username)` |
| users_email_key | `CREATE UNIQUE INDEX users_email_key ON public.users USING btree (email)` |
| idx_users_email | `CREATE INDEX idx_users_email ON public.users USING btree (email)` |
| idx_users_username | `CREATE INDEX idx_users_username ON public.users USING btree (username)` |
| idx_users_is_active | `CREATE INDEX idx_users_is_active ON public.users USING btree (is_active)` |
| idx_users_created_at | `CREATE INDEX idx_users_created_at ON public.users USING btree (created_at)` |

---


## version_column_tags

**Row Count:** 0

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| column_id | uuid | No | - | - |
| tag_id | uuid | No | - | - |
| confidence_score | float8 | Yes | - | - |
| is_primary | bool | No | - | - |
| id | uuid | No | - | - |
| created_at | timestamptz | No | now() | - |
| updated_at | timestamptz | No | now() | - |
| created_by | uuid | Yes | - | - |
| updated_by | uuid | Yes | - | - |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| version_column_tags_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |
| fk_version_column_tags_column | FOREIGN KEY | `FOREIGN KEY (column_id) REFERENCES version_columns(id)` |
| fk_version_column_tags_tag | FOREIGN KEY | `FOREIGN KEY (tag_id) REFERENCES column_tags(id)` |

### Foreign Keys

| Column | References | Constraint |
|--------|------------|------------|
| column_id | version_columns.id | fk_version_column_tags_column |
| tag_id | column_tags.id | fk_version_column_tags_tag |

### Indexes

| Name | Definition |
|------|------------|
| version_column_tags_pkey | `CREATE UNIQUE INDEX version_column_tags_pkey ON public.version_column_tags US...` |
| uq_column_tag | `CREATE UNIQUE INDEX uq_column_tag ON public.version_column_tags USING btree (...` |
| ix_version_column_tags_column_id | `CREATE INDEX ix_version_column_tags_column_id ON public.version_column_tags U...` |
| ix_version_column_tags_created_at | `CREATE INDEX ix_version_column_tags_created_at ON public.version_column_tags ...` |
| ix_version_column_tags_created_by | `CREATE INDEX ix_version_column_tags_created_by ON public.version_column_tags ...` |
| ix_version_column_tags_tag_id | `CREATE INDEX ix_version_column_tags_tag_id ON public.version_column_tags USIN...` |
| ix_version_column_tags_updated_at | `CREATE INDEX ix_version_column_tags_updated_at ON public.version_column_tags ...` |
| ix_version_column_tags_updated_by | `CREATE INDEX ix_version_column_tags_updated_by ON public.version_column_tags ...` |

---


## version_columns

**Row Count:** 0

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| version_id | uuid | No | - | - |
| logical_column_key | character varying(100) | No | - | 100 |
| source_column_name | character varying(255) | No | - | 255 |
| display_name | character varying(255) | No | - | 255 |
| ordinal_position | int4 | No | - | - |
| data_type | datatype | No | - | - |
| format_hint | character varying(100) | Yes | - | 100 |
| is_active | bool | No | - | - |
| is_required | bool | No | - | - |
| parent_column_id | uuid | Yes | - | - |
| derivation_expression | text | Yes | - | - |
| null_count | int8 | No | - | - |
| null_percentage | float8 | Yes | - | - |
| distinct_count | int8 | Yes | - | - |
| min_length | int4 | Yes | - | - |
| max_length | int4 | Yes | - | - |
| pattern_summary | json | Yes | - | - |
| metadata | json | Yes | - | - |
| id | uuid | No | - | - |
| created_at | timestamptz | No | now() | - |
| updated_at | timestamptz | No | now() | - |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| version_columns_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |
| fk_version_columns_version | FOREIGN KEY | `FOREIGN KEY (version_id) REFERENCES dataset_versions(id)` |
| fk_version_columns_parent | FOREIGN KEY | `FOREIGN KEY (parent_column_id) REFERENCES version_columns...` |

### Foreign Keys

| Column | References | Constraint |
|--------|------------|------------|
| version_id | dataset_versions.id | fk_version_columns_version |
| parent_column_id | version_columns.id | fk_version_columns_parent |

### Indexes

| Name | Definition |
|------|------------|
| version_columns_pkey | `CREATE UNIQUE INDEX version_columns_pkey ON public.version_columns USING btre...` |
| uq_column_key_per_version | `CREATE UNIQUE INDEX uq_column_key_per_version ON public.version_columns USING...` |
| idx_version_columns_active | `CREATE INDEX idx_version_columns_active ON public.version_columns USING btree...` |
| ix_version_columns_version_id | `CREATE INDEX ix_version_columns_version_id ON public.version_columns USING bt...` |
| ix_version_columns_updated_at | `CREATE INDEX ix_version_columns_updated_at ON public.version_columns USING bt...` |
| idx_version_columns_position | `CREATE INDEX idx_version_columns_position ON public.version_columns USING btr...` |
| ix_version_columns_created_at | `CREATE INDEX ix_version_columns_created_at ON public.version_columns USING bt...` |
| ix_version_columns_parent_column_id | `CREATE INDEX ix_version_columns_parent_column_id ON public.version_columns US...` |

---


## version_rows

**Row Count:** 0

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| version_id | uuid | No | - | - |
| row_number | int8 | No | - | - |
| row_data | jsonb | No | - | - |
| source_file_row_number | int8 | Yes | - | - |
| row_hash | character varying(64) | Yes | - | 64 |
| parent_row_id | uuid | Yes | - | - |
| is_active | bool | No | - | - |
| has_anomalies | bool | No | - | - |
| has_overrides | bool | No | - | - |
| id | uuid | No | - | - |
| created_at | timestamptz | No | now() | - |
| updated_at | timestamptz | No | now() | - |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| version_rows_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |
| fk_version_rows_version | FOREIGN KEY | `FOREIGN KEY (version_id) REFERENCES dataset_versions(id)` |
| fk_version_rows_parent | FOREIGN KEY | `FOREIGN KEY (parent_row_id) REFERENCES version_rows(id)` |

### Foreign Keys

| Column | References | Constraint |
|--------|------------|------------|
| version_id | dataset_versions.id | fk_version_rows_version |
| parent_row_id | version_rows.id | fk_version_rows_parent |

### Indexes

| Name | Definition |
|------|------------|
| version_rows_pkey | `CREATE UNIQUE INDEX version_rows_pkey ON public.version_rows USING btree (id)` |
| uq_row_number_per_version | `CREATE UNIQUE INDEX uq_row_number_per_version ON public.version_rows USING bt...` |
| idx_version_rows_anomalies | `CREATE INDEX idx_version_rows_anomalies ON public.version_rows USING btree (h...` |
| ix_version_rows_updated_at | `CREATE INDEX ix_version_rows_updated_at ON public.version_rows USING btree (u...` |
| idx_version_rows_hash | `CREATE INDEX idx_version_rows_hash ON public.version_rows USING btree (row_hash)` |
| idx_version_rows_anomalies_active | `CREATE INDEX idx_version_rows_anomalies_active ON public.version_rows USING b...` |
| ix_version_rows_parent_row_id | `CREATE INDEX ix_version_rows_parent_row_id ON public.version_rows USING btree...` |
| ix_version_rows_created_at | `CREATE INDEX ix_version_rows_created_at ON public.version_rows USING btree (c...` |
| idx_version_rows_active | `CREATE INDEX idx_version_rows_active ON public.version_rows USING btree (is_a...` |
| ix_version_rows_version_id | `CREATE INDEX ix_version_rows_version_id ON public.version_rows USING btree (v...` |
| ix_version_rows_row_hash | `CREATE INDEX ix_version_rows_row_hash ON public.version_rows USING btree (row...` |
| idx_version_rows_version | `CREATE INDEX idx_version_rows_version ON public.version_rows USING btree (ver...` |

---


## waves

**Row Count:** 0

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| project_id | uuid | No | - | - |
| wave_code | character varying(50) | No | - | 50 |
| wave_name | character varying(255) | No | - | 255 |
| wave_number | int4 | No | - | - |
| description | text | Yes | - | - |
| planned_start_date | date | Yes | - | - |
| planned_end_date | date | Yes | - | - |
| actual_start_date | date | Yes | - | - |
| actual_end_date | date | Yes | - | - |
| status | wavestatus | No | - | - |
| metadata | json | Yes | - | - |
| id | uuid | No | - | - |
| created_at | timestamptz | No | now() | - |
| updated_at | timestamptz | No | now() | - |
| created_by | uuid | Yes | - | - |
| updated_by | uuid | Yes | - | - |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| waves_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |
| fk_waves_project | FOREIGN KEY | `FOREIGN KEY (project_id) REFERENCES projects(id)` |

### Foreign Keys

| Column | References | Constraint |
|--------|------------|------------|
| project_id | projects.id | fk_waves_project |

### Indexes

| Name | Definition |
|------|------------|
| waves_pkey | `CREATE UNIQUE INDEX waves_pkey ON public.waves USING btree (id)` |
| uq_wave_code_per_project | `CREATE UNIQUE INDEX uq_wave_code_per_project ON public.waves USING btree (pro...` |
| idx_waves_status | `CREATE INDEX idx_waves_status ON public.waves USING btree (status)` |
| ix_waves_updated_at | `CREATE INDEX ix_waves_updated_at ON public.waves USING btree (updated_at)` |
| ix_waves_created_at | `CREATE INDEX ix_waves_created_at ON public.waves USING btree (created_at)` |
| ix_waves_project_id | `CREATE INDEX ix_waves_project_id ON public.waves USING btree (project_id)` |
| ix_waves_updated_by | `CREATE INDEX ix_waves_updated_by ON public.waves USING btree (updated_by)` |
| ix_waves_created_by | `CREATE INDEX ix_waves_created_by ON public.waves USING btree (created_by)` |

---


## workflow_sign_offs

**Row Count:** 0

### Columns

| Column | Type | Nullable | Default | Max Length |
|--------|------|----------|---------|------------|
| id | uuid | No | - | - |
| project_id | uuid | No | - | - |
| wave_id | uuid | Yes | - | - |
| dataset_id | uuid | Yes | - | - |
| load_job_id | uuid | Yes | - | - |
| reconciliation_id | uuid | Yes | - | - |
| stage | character varying(50) | No | - | 50 |
| role | character varying(50) | No | - | 50 |
| status | character varying(20) | No | 'PENDING'::character varying | 20 |
| signed_by | character varying(100) | Yes | - | 100 |
| signed_by_email | character varying(200) | Yes | - | 200 |
| signed_at | timestamp | Yes | - | - |
| comments | text | Yes | - | - |
| rejection_reason | text | Yes | - | - |
| prerequisites_met | bool | No | false | - |
| can_proceed | bool | No | false | - |
| evidence | jsonb | Yes | - | - |
| metrics | jsonb | Yes | - | - |
| valid_from | timestamp | Yes | - | - |
| valid_until | timestamp | Yes | - | - |
| sequence_number | int4 | Yes | - | - |
| parent_sign_off_id | uuid | Yes | - | - |
| created_at | timestamp | No | now() | - |
| created_by | character varying(100) | No | 'system'::character varying | 100 |
| updated_at | timestamp | No | now() | - |
| updated_by | character varying(100) | Yes | - | 100 |

### Constraints

| Name | Type | Definition |
|------|------|------------|
| workflow_sign_offs_pkey | PRIMARY KEY | `PRIMARY KEY (id)` |
| fk_workflow_sign_offs_project | FOREIGN KEY | `FOREIGN KEY (project_id) REFERENCES projects(id)` |
| fk_workflow_sign_offs_wave | FOREIGN KEY | `FOREIGN KEY (wave_id) REFERENCES waves(id)` |
| fk_workflow_sign_offs_dataset | FOREIGN KEY | `FOREIGN KEY (dataset_id) REFERENCES datasets(id)` |
| fk_workflow_sign_offs_load_job | FOREIGN KEY | `FOREIGN KEY (load_job_id) REFERENCES oracle_load_jobs(id)` |
| fk_workflow_sign_offs_reconciliation | FOREIGN KEY | `FOREIGN KEY (reconciliation_id) REFERENCES reconciliation...` |
| fk_workflow_sign_offs_parent | FOREIGN KEY | `FOREIGN KEY (parent_sign_off_id) REFERENCES workflow_sign...` |

### Foreign Keys

| Column | References | Constraint |
|--------|------------|------------|
| project_id | projects.id | fk_workflow_sign_offs_project |
| wave_id | waves.id | fk_workflow_sign_offs_wave |
| dataset_id | datasets.id | fk_workflow_sign_offs_dataset |
| load_job_id | oracle_load_jobs.id | fk_workflow_sign_offs_load_job |
| reconciliation_id | reconciliations.id | fk_workflow_sign_offs_reconciliation |
| parent_sign_off_id | workflow_sign_offs.id | fk_workflow_sign_offs_parent |

### Indexes

| Name | Definition |
|------|------------|
| workflow_sign_offs_pkey | `CREATE UNIQUE INDEX workflow_sign_offs_pkey ON public.workflow_sign_offs USIN...` |
| idx_workflow_sign_offs_project_id | `CREATE INDEX idx_workflow_sign_offs_project_id ON public.workflow_sign_offs U...` |
| idx_workflow_sign_offs_wave_id | `CREATE INDEX idx_workflow_sign_offs_wave_id ON public.workflow_sign_offs USIN...` |
| idx_workflow_sign_offs_stage | `CREATE INDEX idx_workflow_sign_offs_stage ON public.workflow_sign_offs USING ...` |
| idx_workflow_sign_offs_role | `CREATE INDEX idx_workflow_sign_offs_role ON public.workflow_sign_offs USING b...` |
| idx_workflow_sign_offs_status | `CREATE INDEX idx_workflow_sign_offs_status ON public.workflow_sign_offs USING...` |
| idx_workflow_sign_offs_signed_at | `CREATE INDEX idx_workflow_sign_offs_signed_at ON public.workflow_sign_offs US...` |
| idx_workflow_sign_offs_created_at | `CREATE INDEX idx_workflow_sign_offs_created_at ON public.workflow_sign_offs U...` |

---
