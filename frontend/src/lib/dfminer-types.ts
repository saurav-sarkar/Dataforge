// ============================================================================
// DFMiner — TypeScript Interfaces (mirrors backend Pydantic schemas)
// ============================================================================

// ─── Connections ─────────────────────────────────────────────────────────────

export interface ProxyConfigInput {
  proxy_url?: string | null
  proxy_username?: string | null
  proxy_password?: string | null
  proxy_no_verify_ssl?: boolean
}

export interface OAuthConfigInput {
  oauth_client_id?: string | null
  oauth_client_secret?: string | null
  oauth_token_url?: string | null
  oauth_scope?: string | null
}

export type ConnectorType =
  | 'ORACLE_FUSION'
  | 'ORACLE_DB'
  | 'MSSQL'
  | 'POSTGRESQL'
  | 'MYSQL'
  | 'DB2'
  | 'ORACLE_EBS'
  | 'SAP_ECC'
  | 'SALESFORCE'
  | 'WORKDAY'
  | 'DYNAMICS365'
  | 'QUICKBOOKS'
  | 'GOLDMINE'

export const CONNECTOR_TYPE_LABELS: Record<ConnectorType, string> = {
  ORACLE_FUSION: 'Oracle Fusion Cloud',
  ORACLE_DB: 'Oracle Database',
  MSSQL: 'SQL Server',
  POSTGRESQL: 'PostgreSQL',
  MYSQL: 'MySQL',
  DB2: 'IBM Db2',
  ORACLE_EBS: 'Oracle E-Business Suite',
  SAP_ECC: 'SAP ECC',
  SALESFORCE: 'Salesforce',
  WORKDAY: 'Workday',
  DYNAMICS365: 'Dynamics 365',
  QUICKBOOKS: 'QuickBooks',
  GOLDMINE: 'GoldMine',
}

export const CONNECTOR_ADAPTER_DEFAULTS: Record<ConnectorType, string> = {
  ORACLE_FUSION: 'BIP_SOAP',
  ORACLE_DB: 'JDBC',
  MSSQL: 'JDBC',
  POSTGRESQL: 'JDBC',
  MYSQL: 'JDBC',
  DB2: 'JDBC',
  ORACLE_EBS: 'JDBC',
  SAP_ECC: 'RFC_BAPI',
  SALESFORCE: 'SOQL',
  WORKDAY: 'REST_API',
  DYNAMICS365: 'ODATA',
  QUICKBOOKS: 'REST_API',
  GOLDMINE: 'ODBC',
}

/** Direct DB connector types that use hostname/port/database */
export const DIRECT_DB_TYPES: ConnectorType[] = [
  'ORACLE_DB', 'MSSQL', 'POSTGRESQL', 'MYSQL', 'DB2', 'ORACLE_EBS',
]

/** Default ports for direct DB connectors */
export const DEFAULT_PORTS: Partial<Record<ConnectorType, number>> = {
  ORACLE_DB: 1521,
  MSSQL: 1433,
  POSTGRESQL: 5432,
  MYSQL: 3306,
  DB2: 50000,
  ORACLE_EBS: 1521,
}

export interface ConnectionCreate {
  name: string
  description?: string | null
  connector_type?: ConnectorType
  adapter_type?: string
  pod_url?: string | null
  hostname?: string | null
  port?: number | null
  database_name?: string | null
  schema_name?: string | null
  connection_string?: string | null
  api_key?: string | null
  api_key_header?: string
  adapter_config?: Record<string, unknown> | null
  batch_size?: number
  erp_system_id?: string | null
  environment: 'DEV' | 'TEST' | 'UAT' | 'PROD'
  username: string
  password: string
  query_timeout_seconds?: number
  max_rows?: number
  project_id?: string | null
  proxy?: ProxyConfigInput | null
  oauth?: OAuthConfigInput | null
}

export interface ConnectionUpdate {
  name?: string
  description?: string | null
  connector_type?: ConnectorType
  adapter_type?: string
  pod_url?: string
  hostname?: string | null
  port?: number | null
  database_name?: string | null
  schema_name?: string | null
  connection_string?: string | null
  api_key?: string | null
  api_key_header?: string
  adapter_config?: Record<string, unknown> | null
  batch_size?: number
  erp_system_id?: string | null
  environment?: 'DEV' | 'TEST' | 'UAT' | 'PROD'
  username?: string
  password?: string
  query_timeout_seconds?: number
  max_rows?: number
  project_id?: string | null
  is_active?: boolean
  proxy?: ProxyConfigInput | null
  oauth?: OAuthConfigInput | null
  mfa_enabled?: boolean
}

export interface ConnectionResponse {
  id: string
  name: string
  description: string | null
  // Universal fields
  connector_type: ConnectorType
  adapter_type: string
  hostname: string | null
  port: number | null
  database_name: string | null
  schema_name: string | null
  api_key_header: string
  adapter_config: Record<string, unknown> | null
  batch_size: number
  erp_system_id: string | null
  has_connection_string: boolean
  has_api_key: boolean
  // Oracle Fusion specific
  pod_url: string
  environment: string
  username: string
  auth_type: string
  api_base_path: string | null
  rest_api_version: string | null
  oracle_config_id: string | null
  query_timeout_seconds: number
  max_rows: number
  project_id: string | null
  is_active: boolean
  last_tested_at: string | null
  last_test_status: string | null
  last_test_message: string | null
  // BIP setup status
  bip_setup_status: string | null
  bip_report_path: string | null
  bip_data_source: string | null
  bip_last_setup_at: string | null
  bip_last_setup_message: string | null
  // Proxy
  proxy_url: string | null
  proxy_no_verify_ssl: boolean
  has_proxy_auth: boolean
  // OAuth
  oauth_token_url: string | null
  oauth_scope: string | null
  has_oauth_credentials: boolean
  // MFA
  mfa_enabled: boolean
  created_at: string
  updated_at: string
  created_by: string | null
}

export interface MFASetupResponse {
  mfa_enabled: boolean
  provisioning_uri: string | null
  message: string
}

export interface MFAVerifyResponse {
  success: boolean
  message: string
}

export interface ConnectionTestResponse {
  success: boolean
  message: string
  duration_ms: number | null
  server_version: string | null
  vanna_training_task_id: string | null
}

export interface TrainingTaskStatusResponse {
  task_id: string
  status: 'PENDING' | 'STARTED' | 'SUCCESS' | 'FAILURE' | 'RETRY'
  result?: Record<string, unknown>
  error?: string
}

// ─── Schema Browse (adapter-based, for non-Oracle connections) ──────────────

export interface SchemaBrowseTableItem {
  name: string
  type: string
  schema_name: string | null
  row_estimate: number | null
  comment: string | null
}

export interface SchemaBrowseTablesResponse {
  tables: SchemaBrowseTableItem[]
  total_count: number
}

export interface SchemaBrowseColumnItem {
  name: string
  data_type: string
  nullable: boolean
  max_length: number | null
  comment: string | null
}

export interface SchemaBrowseColumnsResponse {
  table_name: string
  columns: SchemaBrowseColumnItem[]
}

// ─── Oracle Config (from Platform DB) ────────────────────────────────────────

export interface OracleConfigSummary {
  id: string
  config_name: string
  instance_url: string
  environment: string
  auth_type: string
  username: string | null
  api_base_path: string | null
  rest_api_version: string | null
  project_id: string | null
  is_active: boolean
  last_test_status: string | null
}

export interface ConnectionFromConfig {
  oracle_config_id: string
  name?: string
  query_timeout_seconds?: number
  max_rows?: number
}

// ─── Query Execution ─────────────────────────────────────────────────────────

export interface QueryExecuteRequest {
  connection_id: string
  sql: string
  max_rows?: number
  background?: boolean
}

export interface QueryExecuteResponse {
  query_id: string
  status: string
  column_names: string[] | null
  rows: unknown[][] | null
  row_count: number | null
  duration_ms: number | null
  error_message: string | null
  truncated: boolean
  is_background: boolean
  celery_task_id: string | null
}

export interface QueryStatusResponse {
  query_id: string
  status: string
  row_count: number | null
  duration_ms: number | null
  error_message: string | null
  truncated: boolean
  is_background: boolean
  celery_task_id: string | null
}

// ─── Query History ───────────────────────────────────────────────────────────

export interface QueryHistoryItem {
  id: string
  connection_id: string
  sql_text: string
  status: string
  row_count: number | null
  duration_ms: number | null
  error_message: string | null
  executed_by: string
  is_background: boolean
  celery_task_id: string | null
  created_at: string
}

export interface QueryHistoryListResponse {
  items: QueryHistoryItem[]
  total: number
  skip: number
  limit: number
}

export interface QueryHistoryDetail extends QueryHistoryItem {
  column_names: string[] | null
  result_data: Record<string, unknown> | null
}

// ─── Saved Queries ──────────────────────────────────────────────────────────

export interface SavedQueryCreate {
  name: string
  description?: string | null
  sql_text: string
  connection_id?: string | null
  folder?: string
  is_shared?: boolean
}

export interface SavedQueryUpdate {
  name?: string
  description?: string | null
  sql_text?: string
  connection_id?: string | null
  folder?: string
  sort_order?: number
  is_shared?: boolean
}

export interface SavedQueryResponse {
  id: string
  name: string
  description: string | null
  sql_text: string
  user_id: string
  connection_id: string | null
  folder: string | null
  sort_order: number
  is_shared: boolean
  created_at: string
  updated_at: string
}

// ─── BIP Setup ──────────────────────────────────────────────────────────────

export interface BIPSetupRequest {
  data_source?: 'ApplicationDB_FSCM' | 'ApplicationDB_HCM' | 'ApplicationDB_CRM'
  folder_path?: string
  force?: boolean
}

export interface BIPSetupResponse {
  success: boolean
  message: string
  bip_status: string
  report_path: string | null
  folder_path: string | null
  data_source: string | null
  duration_ms: number | null
}

export interface BIPSetupStatusResponse {
  connection_id: string
  bip_setup_status: string
  bip_report_path: string | null
  bip_data_source: string | null
  last_setup_at: string | null
  last_setup_message: string | null
}

// ─── Schema Browser ────────────────────────────────────────────────────────

export interface SchemaTableInfo {
  table_name: string
  table_type: 'TABLE' | 'VIEW'
  num_rows: number | null
  module: string | null
}

export interface SchemaColumnInfo {
  column_name: string
  data_type: string
  data_length: number | null
  data_precision: number | null
  data_scale: number | null
  nullable: string
  column_id: number | null
}

export interface SchemaTablesResponse {
  tables: SchemaTableInfo[]
  total: number
  cached: boolean
  cache_age_seconds: number | null
}

export interface SchemaColumnsResponse {
  table_name: string
  columns: SchemaColumnInfo[]
  total: number
  cached: boolean
}

export interface SchemaIndexInfo {
  index_name: string
  index_type: string
  uniqueness: string
  columns: string[]
}

export interface SchemaIndexResponse {
  table_name: string
  indexes: SchemaIndexInfo[]
  total: number
  cached: boolean
}

export interface SchemaPackageInfo {
  object_name: string
  object_type: 'PACKAGE' | 'PROCEDURE' | 'FUNCTION'
  status: string
}

export interface SchemaPackagesResponse {
  objects: SchemaPackageInfo[]
  total: number
  cached: boolean
  cache_age_seconds: number | null
}

export interface AutocompleteItem {
  label: string
  kind: 'table' | 'view' | 'column' | 'keyword'
  detail: string
  insert_text: string
}

export interface AutocompleteResponse {
  items: AutocompleteItem[]
  total: number
}

// ─── Export (Send to DASM) ──────────────────────────────────────────────────

export interface SendToDASMRequest {
  query_id: string
  project_id: string
  project_code: string
  entity_type_id?: string | null
  wave_id?: string | null
  description?: string | null
  file_format?: 'csv' | 'xlsx'
}

export interface SendToDASMResponse {
  success: boolean
  file_id: string | null
  rows_exported: number
  file_size_bytes: number
  minio_object_key: string | null
  message: string
}

// ─── Projects (read-only from DASM) ─────────────────────────────────────────

export interface DASMProjectSummary {
  id: string
  project_code: string
  project_name: string
  description: string | null
  status: string | null
}

// ─── Reference Table Export ──────────────────────────────────────────────────

export interface SaveAsRefTableRequest {
  query_id: string
  table_name: string
  display_name?: string | null
  description?: string | null
  project_id?: string | null
  key_columns?: string[] | null
  oracle_environment?: string | null
  // Organizational metadata
  wave_id?: string | null
  operating_company_id?: string | null
  batch_id?: string | null
  sub_entity_id?: string | null
  entity_type_id?: string | null
  erp_system_id?: string | null
  connector_type?: string | null
  source_system_name?: string | null
}

export interface SaveAsRefTableResponse {
  success: boolean
  ref_table_id: string
  table_name: string
  display_name: string
  column_count: number
  row_count: number
  column_definitions: Record<string, unknown>[]
  message: string
}

export interface SaveAsSourceTableRequest {
  query_id: string
  project_id: string
  entity_type_id?: string | null
  entity_code: string
  table_name_override?: string | null
  display_name?: string | null
  description?: string | null
  // Organizational metadata
  wave_id?: string | null
  operating_company_id?: string | null
  batch_id?: string | null
  sub_entity_id?: string | null
  erp_system_id?: string | null
  connector_type?: string | null
  source_system_name?: string | null
}

export interface SaveAsSourceTableResponse {
  success: boolean
  source_table_def_id: string | null
  table_name: string | null
  row_count: number | null
  column_count: number | null
  column_definitions: Record<string, unknown>[] | null
  message: string
}

// ─── AI SQL ─────────────────────────────────────────────────────────────────

export interface GenerateSQLRequest {
  prompt: string
  connection_id: string
  table_hint?: string | null
}

export interface GenerateSQLResponse {
  sql: string
  explanation: string
  tables_used: string[]
  confidence: 'low' | 'medium' | 'high'
}

export interface FixSQLRequest {
  sql: string
  error_message: string
  connection_id: string
}

export interface FixSQLResponse {
  original_sql: string
  fixed_sql: string
  explanation: string
  changes_made: string[]
}

// ─── Admin Dashboard ────────────────────────────────────────────────────────

export interface QueryAnalytics {
  total_queries: number
  completed: number
  failed: number
  cancelled: number
  avg_duration_ms: number
  p95_duration_ms: number
  error_rate: number
  top_tables: Record<string, unknown>[]
  busiest_users: Record<string, unknown>[]
  queries_by_hour: Record<string, unknown>[]
}

export interface ConnectionHealthItem {
  id: string
  name: string
  environment: string
  is_active: boolean
  bip_setup_status: string | null
  last_test_status: string | null
  last_tested_at: string | null
}

export interface ConnectionHealthOverview {
  total_connections: number
  active: number
  inactive: number
  bip_available: number
  bip_pending: number
  connections: ConnectionHealthItem[]
}

export interface RateLimitStatus {
  limit_per_minute: number
  active_users: Record<string, unknown>[]
}

export interface AdminDashboardResponse {
  query_analytics: QueryAnalytics
  connection_health: ConnectionHealthOverview
  rate_limit_status: RateLimitStatus
}

// ─── Table Access Rules ─────────────────────────────────────────────────────

export interface TableAccessRuleCreate {
  connection_id?: string | null
  table_pattern: string
  list_type: 'allow' | 'block'
  reason?: string | null
  is_active?: boolean
  priority?: number
}

export interface TableAccessRuleUpdate {
  connection_id?: string | null
  table_pattern?: string
  list_type?: 'allow' | 'block'
  reason?: string | null
  is_active?: boolean
  priority?: number
}

export interface TableAccessRuleResponse {
  id: string
  connection_id: string | null
  table_pattern: string
  list_type: string
  reason: string | null
  is_active: boolean
  priority: number
  created_by: string | null
  updated_by: string | null
  created_at: string
  updated_at: string
}

export interface TableAccessRuleListResponse {
  items: TableAccessRuleResponse[]
  total: number
  skip: number
  limit: number
}

// ─── Data Masking Rules ─────────────────────────────────────────────────────

export interface DataMaskingRuleCreate {
  connection_id?: string | null
  table_pattern: string
  column_pattern: string
  masking_type: 'full' | 'partial' | 'hash' | 'null' | 'redact'
  masking_config?: Record<string, unknown> | null
  reason?: string | null
  is_active?: boolean
  priority?: number
}

export interface DataMaskingRuleUpdate {
  connection_id?: string | null
  table_pattern?: string
  column_pattern?: string
  masking_type?: 'full' | 'partial' | 'hash' | 'null' | 'redact'
  masking_config?: Record<string, unknown> | null
  reason?: string | null
  is_active?: boolean
  priority?: number
}

export interface DataMaskingRuleResponse {
  id: string
  connection_id: string | null
  table_pattern: string
  column_pattern: string
  masking_type: string
  masking_config: Record<string, unknown> | null
  reason: string | null
  is_active: boolean
  priority: number
  created_by: string | null
  updated_by: string | null
  created_at: string
  updated_at: string
}

export interface DataMaskingRuleListResponse {
  items: DataMaskingRuleResponse[]
  total: number
  skip: number
  limit: number
}

// ─── Audit Log ──────────────────────────────────────────────────────────────

export interface AuditLogItem {
  id: string
  user_id: string
  action: string
  resource_type: string
  resource_id: string | null
  details: Record<string, unknown> | null
  ip_address: string | null
  connection_id: string | null
  status: string
  error_message: string | null
  created_at: string
}

export interface AuditLogListResponse {
  items: AuditLogItem[]
  total: number
  skip: number
  limit: number
}

export interface AuditLogStats {
  total_actions: number
  total_queries: number
  total_connections: number
  total_exports: number
  actions_by_type: Record<string, number>
  actions_today: number
}

// ─── AI Query Engine (Week 17-19) ──────────────────────────────────────

export interface AIQueryHistoryItem {
  id: string
  user_id: string
  connection_id: string | null
  question: string
  generated_sql: string | null
  executed_sql: string | null
  explanation: string | null
  tables_used: string[] | null
  confidence: string
  correctness_score: number | null
  status: string
  rows_returned: number | null
  execution_time_ms: number | null
  created_at: string
  feedbacks: AIFeedbackItem[]
}

export interface AIQueryHistoryListResponse {
  items: AIQueryHistoryItem[]
  total: number
  skip: number
  limit: number
}

export interface AIFeedbackItem {
  id: string
  ai_query_id: string
  user_id: string
  rating: number
  comment: string | null
  corrected_sql: string | null
  created_at: string
}

export interface AIFeedbackSubmit {
  ai_query_id: string
  rating: number
  comment?: string | null
  corrected_sql?: string | null
}

export interface AIFeedbackStats {
  total_feedback: number
  positive: number
  negative: number
  neutral: number
  with_corrections: number
  query_pairs_created: number
  query_pairs_approved: number
}

export interface AITrainingCorpusItem {
  id: string
  doc_type: string
  doc_id: string
  title: string | null
  text: string
  metadata: Record<string, unknown> | null
  source: string
  is_approved: boolean
  approved_by: string | null
  approved_at: string | null
  created_by: string | null
  created_at: string
  updated_at: string
}

export interface AITrainingStats {
  corpus: { total: number; by_type: { doc_type: string; count: number; approved: number }[] }
  embeddings: { total: number; by_type: { doc_type: string; count: number; with_vector: number }[] }
  queries: { total: number; rated: number }
}

export interface AIValidationResult {
  valid: boolean
  score: number
  blocked: boolean
  errors: string[]
  warnings: string[]
  suggestions: string[]
  tables_found: string[]
  tables_missing: string[]
  columns_found: string[]
  columns_missing: string[]
}

export interface AISQLStructure {
  tables: string[]
  columns: string[]
  joins: string[]
  filters: string[]
  group_by: string[]
  order_by: string[]
  has_subquery: boolean
  has_aggregation: boolean
  row_limit: number | null
}

export interface AIStructuredExplainResponse {
  structure: AISQLStructure
  explanation: string
  business_meaning: string
  tables_referenced: string[]
  operations: string[]
  validation: AIValidationResult | null
}

export interface AIQuerySuggestion {
  title: string
  description: string
  sql: string | null
  source: string
}

export interface AISuggestResponse {
  suggestions: AIQuerySuggestion[]
}

export interface AITrainingTaskResponse {
  task_id: string
  task_type: string
  status: string
  message: string
}

// ─── Git Integration ──────────────────────────────────────────────────────

export interface GitConfigCreate {
  repo_url: string
  branch?: string
  subfolder?: string
  pat: string
  git_author_name?: string
  git_author_email?: string
}

export interface GitConfigUpdate {
  repo_url?: string
  branch?: string
  subfolder?: string
  pat?: string
  git_author_name?: string
  git_author_email?: string
  is_active?: boolean
}

export interface GitConfigResponse {
  id: string
  user_id: string
  repo_url: string
  branch: string
  subfolder: string | null
  provider: string
  git_author_name: string
  git_author_email: string
  last_tested_at: string | null
  last_test_status: string | null
  last_test_message: string | null
  is_active: boolean
  has_pat: boolean
  created_at: string
  updated_at: string
}

export interface GitTestResponse {
  success: boolean
  message: string
  duration_ms: number | null
}

export interface GitCommitRequest {
  filename: string
  sql_text: string
  commit_message?: string
}

export interface GitCommitResponse {
  success: boolean
  commit_hash: string | null
  filename: string
  message: string
  pushed: boolean
}

export interface GitFileItem {
  filename: string
  path: string
  size_bytes: number
}

export interface GitFileListResponse {
  files: GitFileItem[]
  total: number
  branch: string
  subfolder: string | null
}

export interface GitFileContentResponse {
  filename: string
  path: string
  sql_text: string
  last_commit_hash: string | null
  last_commit_message: string | null
  last_commit_date: string | null
}

export interface GitCommitHistoryItem {
  commit_hash: string
  short_hash: string
  message: string
  author_name: string
  author_email: string
  date: string
}

export interface GitHistoryResponse {
  commits: GitCommitHistoryItem[]
  total: number
}

export interface GitPullResponse {
  success: boolean
  message: string
  new_commits: number
  files_changed: number
}

// ─── PGP Key Management ────────────────────────────────────────────────────

export interface PGPKeyUpload {
  key_label: string
  public_key_armor: string
  is_default?: boolean
}

export interface PGPKeyGenerate {
  key_label: string
  name: string
  email: string
  algorithm?: 'RSA' | 'ECDSA'
  key_size?: number
  passphrase?: string | null
  is_default?: boolean
}

export interface PGPKeyResponse {
  id: string
  key_label: string
  fingerprint: string
  key_id: string
  algorithm: string
  key_size: number
  uid_name: string | null
  uid_email: string | null
  expires_at: string | null
  is_default: boolean
  is_active: boolean
  created_at: string
}

export interface PGPKeyGenerateResponse extends PGPKeyResponse {
  private_key_armor: string
}

export interface PGPKeyListResponse {
  keys: PGPKeyResponse[]
  total: number
}

// ─── File Import ──────────────────────────────────────────────────────────

export interface FileImportResponse {
  id: string
  original_filename: string
  file_format: string
  file_size_bytes: number
  status: string
  row_count: number
  column_count: number
  columns: string[]
  sheet_name: string | null
  minio_object_key: string | null
  display_name: string | null
  message: string
}

export interface FileImportListItem {
  id: string
  original_filename: string
  file_format: string
  file_size_bytes: number
  status: string
  row_count: number
  column_count: number
  sheet_name: string | null
  display_name: string | null
  created_at: string
}

export interface FileImportListResponse {
  items: FileImportListItem[]
  total: number
  skip: number
  limit: number
}

export interface FileImportPreviewResponse {
  id: string
  original_filename: string
  columns: string[]
  rows: (string | null)[][]
  total_rows: number
  preview_rows: number
}

export interface CreateRefTableFromFileRequest {
  table_name: string
  project_id?: string | null
  display_name?: string | null
  description?: string | null
  key_columns?: string[] | null
  oracle_environment?: string | null
  wave_id?: string | null
  operating_company_id?: string | null
  batch_id?: string | null
  sub_entity_id?: string | null
  entity_type_id?: string | null
  erp_system_id?: string | null
  connector_type?: string | null
  source_system_name?: string | null
}

export interface CreateSourceTableFromFileRequest {
  project_id: string
  entity_code: string
  entity_type_id?: string | null
  table_name_override?: string | null
  display_name?: string | null
  description?: string | null
  wave_id?: string | null
  operating_company_id?: string | null
  batch_id?: string | null
  sub_entity_id?: string | null
  erp_system_id?: string | null
  connector_type?: string | null
  source_system_name?: string | null
}
