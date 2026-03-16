/**
 * DFMiner — Multi-Source TypeScript interfaces.
 * Source connectors, extraction jobs, and seed pack mappings.
 */

// ─── Connector Types ────────────────────────────────────────────────────────

export type ConnectorType =
  | 'ORACLE_FUSION' | 'ORACLE_DB' | 'MSSQL' | 'POSTGRESQL' | 'MYSQL'
  | 'DB2' | 'ORACLE_EBS' | 'SAP_ECC'
  | 'SALESFORCE' | 'WORKDAY' | 'DYNAMICS365' | 'QUICKBOOKS' | 'GOLDMINE'

export type AdapterType =
  | 'BIP_SOAP' | 'REST_API' | 'JDBC' | 'ODBC' | 'SOQL' | 'ODATA' | 'RFC_BAPI'

export type AuthType =
  | 'BASIC' | 'OAUTH' | 'TOKEN' | 'API_KEY' | 'NTLM' | 'KERBEROS' | 'CERTIFICATE'

// ─── Source Connector ───────────────────────────────────────────────────────

export interface SourceConnectorCreate {
  name: string
  description?: string
  connector_type: ConnectorType
  adapter_type: AdapterType
  hostname: string
  port?: number
  database_name?: string
  schema_name?: string
  auth_type?: AuthType
  username?: string
  password?: string
  oauth_client_id?: string
  oauth_client_secret?: string
  oauth_token_url?: string
  oauth_scope?: string
  api_key?: string
  api_key_header?: string
  connection_string?: string
  adapter_config?: Record<string, unknown>
  proxy_url?: string
  proxy_username?: string
  proxy_password?: string
  proxy_no_verify_ssl?: boolean
  query_timeout_seconds?: number
  max_rows?: number
  batch_size?: number
  project_id?: string
  erp_system_id?: string
  environment?: string
  mfa_enabled?: boolean
  mfa_secret?: string
}

export interface SourceConnectorUpdate {
  name?: string
  description?: string
  connector_type?: ConnectorType
  adapter_type?: AdapterType
  hostname?: string
  port?: number
  database_name?: string
  schema_name?: string
  auth_type?: AuthType
  username?: string
  password?: string
  oauth_client_id?: string
  oauth_client_secret?: string
  oauth_token_url?: string
  oauth_scope?: string
  api_key?: string
  api_key_header?: string
  connection_string?: string
  adapter_config?: Record<string, unknown>
  proxy_url?: string
  proxy_username?: string
  proxy_password?: string
  proxy_no_verify_ssl?: boolean
  query_timeout_seconds?: number
  max_rows?: number
  batch_size?: number
  project_id?: string
  erp_system_id?: string
  environment?: string
  is_active?: boolean
  mfa_enabled?: boolean
  mfa_secret?: string
}

export interface SourceConnectorResponse {
  id: string
  name: string
  description?: string
  connector_type: ConnectorType
  adapter_type: AdapterType
  hostname: string
  port?: number
  database_name?: string
  schema_name?: string
  auth_type: AuthType
  username?: string
  adapter_config?: Record<string, unknown>
  proxy_url?: string
  proxy_no_verify_ssl: boolean
  query_timeout_seconds: number
  max_rows: number
  batch_size: number
  project_id?: string
  erp_system_id?: string
  environment: string
  is_active: boolean
  last_tested_at?: string
  last_test_status?: string
  last_test_message?: string
  mfa_enabled: boolean
  created_by?: string
  created_at: string
  updated_at: string
}

export interface SourceConnectorListResponse {
  items: SourceConnectorResponse[]
  total: number
  skip: number
  limit: number
}

export interface ConnectionTestResponse {
  success: boolean
  message: string
  server_version?: string
  latency_ms?: number
  details?: Record<string, unknown>
}

export interface ConnectorTypeInfo {
  connector_type: string
  adapter_type: string
  adapter_class: string
  connector_types: string[]
}

export interface SchemaTablesResponse {
  tables: Array<{ name: string; type: string; schema?: string; comment?: string }>
  total_count: number
}

export interface SchemaColumnsResponse {
  table_name: string
  columns: Array<{
    name: string
    data_type: string
    nullable?: boolean
    max_length?: number
    comment?: string
  }>
}

// ─── Extraction Jobs ────────────────────────────────────────────────────────

export interface ExtractToSourceTableRequest {
  connector_id: string
  project_id: string
  entity_type_id?: string
  entity_code: string
  extraction_query?: string
  source_object?: string
  extraction_filters?: Record<string, unknown>
  seed_pack_mapping_id?: string
  table_name_override?: string
  max_rows?: number
  background?: boolean
}

export interface ExtractToSourceTableResponse {
  success: boolean
  job_id?: string
  source_table_def_id?: string
  table_name?: string
  row_count?: number
  column_count?: number
  duration_ms?: number
  column_definitions?: Array<Record<string, unknown>>
  message: string
  celery_task_id?: string
  is_background: boolean
}

export interface ExtractionJobResponse {
  id: string
  connector_id: string
  project_id: string
  entity_type_id?: string
  entity_code?: string
  extraction_type: string
  source_object?: string
  status: string
  target_table_name?: string
  source_table_def_id?: string
  row_count?: number
  column_count?: number
  duration_ms?: number
  error_message?: string
  progress_pct?: number
  progress_detail?: string
  celery_task_id?: string
  is_background: boolean
  created_by?: string
  created_at: string
  updated_at: string
}

export interface ExtractionJobListResponse {
  items: ExtractionJobResponse[]
  total: number
  skip: number
  limit: number
}

export interface ExtractionPreviewRequest {
  connector_id: string
  extraction_query?: string
  source_object?: string
  max_rows?: number
}

export interface ExtractionPreviewResponse {
  success: boolean
  columns: string[]
  sample_rows: unknown[][]
  row_count: number
  message: string
}

export interface ExportToSourceTableRequest {
  query_id: string
  project_id: string
  entity_type_id?: string
  entity_code: string
  table_name_override?: string
}

export interface ExportToSourceTableResponse {
  success: boolean
  source_table_def_id?: string
  table_name?: string
  row_count?: number
  column_count?: number
  column_definitions?: Array<Record<string, unknown>>
  message: string
}

// ─── Seed Packs ─────────────────────────────────────────────────────────────

export interface SeedPackCreate {
  connector_type: string
  erp_system_id?: string
  source_object_name: string
  source_object_type?: string
  source_module?: string
  entity_type_id?: string
  entity_code: string
  default_query?: string
  default_columns?: Record<string, unknown>
  column_mappings?: Record<string, unknown>
  default_filters?: Record<string, unknown>
  expected_row_range?: string
  display_name: string
  category?: string
  domain?: string
  priority?: number
}

export interface SeedPackUpdate {
  source_object_name?: string
  source_object_type?: string
  source_module?: string
  entity_type_id?: string
  entity_code?: string
  default_query?: string
  default_columns?: Record<string, unknown>
  column_mappings?: Record<string, unknown>
  default_filters?: Record<string, unknown>
  expected_row_range?: string
  display_name?: string
  category?: string
  domain?: string
  priority?: number
}

export interface SeedPackResponse {
  id: string
  connector_type: string
  erp_system_id?: string
  source_object_name: string
  source_object_type: string
  source_module?: string
  entity_type_id?: string
  entity_code: string
  default_query?: string
  default_columns?: Record<string, unknown>
  column_mappings?: Record<string, unknown>
  default_filters?: Record<string, unknown>
  expected_row_range?: string
  display_name: string
  category?: string
  domain?: string
  priority: number
  is_system: boolean
  created_by?: string
  created_at: string
  updated_at: string
}

export interface SeedPackListResponse {
  items: SeedPackResponse[]
  total: number
  skip: number
  limit: number
}
