// ═══════════════════════════════════════════════════════════════════════════
// DataForge AI — File Management TypeScript Types
// Derived from backend: schemas/file_schemas.py + schemas/file.py
// Used by: files-api.ts, useFiles.ts, FilesPage, FileUploader, FileDetailDrawer
// ═══════════════════════════════════════════════════════════════════════════

// ─── Status Unions ───────────────────────────────────────────────────────────

export type ProcessingStatus =
  | 'uploaded'
  | 'profiling'
  | 'profiled'
  | 'cleaning'
  | 'cleaned'
  | 'transforming'
  | 'transformed'
  | 'validating'
  | 'validated'
  | 'failed';

export type CleaningStatus = 'pending' | 'processing' | 'completed' | 'failed';
export type ValidationStatus = 'pending' | 'processing' | 'completed' | 'failed';
export type OsmValidationStatus = 'pending' | 'queued' | 'processing' | 'completed' | 'failed';
export type TransformationStatus = 'pending' | 'processing' | 'completed' | 'failed';

export type FilePurpose = 'source_data' | 'template' | 'report' | 'migration' | 'validation' | 'test' | 'reference';
export type FileCategory = 'master_data' | 'transactions' | 'reference' | 'config';
export type SortOrder = 'asc' | 'desc';

// ─── Status Display Config ──────────────────────────────────────────────────

export const PROCESSING_STATUS_CONFIG: Record<string, { label: string; color: string }> = {
  uploaded:     { label: 'Uploaded',     color: '#2196f3' },
  profiling:    { label: 'Profiling',    color: '#9c27b0' },
  profiled:     { label: 'Profiled',     color: '#7c4dff' },
  cleaning:     { label: 'Cleaning',     color: '#ff9800' },
  cleaned:      { label: 'Cleaned',      color: '#4caf50' },
  transforming: { label: 'Transforming', color: '#ff9800' },
  transformed:  { label: 'Transformed',  color: '#e65100' },
  validating:   { label: 'Validating',   color: '#00bcd4' },
  validated:    { label: 'Validated',     color: '#00c853' },
  failed:       { label: 'Failed',        color: '#f44336' },
};

// ═══════════════════════════════════════════════════════════════════════════
// Upload
// ═══════════════════════════════════════════════════════════════════════════

export interface FileUploadRequest {
  file: File;
  project_id: string;
  // Hierarchy cascade
  wave_id?: string;
  operating_company_id?: string;
  batch_id?: string;
  batch_name?: string;
  entity_type_id?: string;
  erp_module_id?: string;
  dataset_id?: string;
  // Classification
  file_purpose?: string;
  file_category?: string;
  file_description?: string;
  file_tags?: Record<string, unknown>;
  // Security
  is_confidential?: boolean;
  is_pii?: boolean;
  access_level?: string;
  // ERP target
  target_erp_system_id?: string;
  target_module?: string;
  target_object?: string;
  load_method?: string;
  // Metadata
  custom_attributes?: Record<string, unknown>;
  auto_profile?: boolean;
}

export interface FileUploadResponse {
  file_id: string;
  file_path: string;
  minio_object_key: string;
  minio_object_url: string;
  file_size_bytes: number;
  file_size_mb: string | null;
  sha256_hash: string;
  mime_type: string | null;
  upload_timestamp: string;
  processing_status: string;
}

// ═══════════════════════════════════════════════════════════════════════════
// File Detail (comprehensive — matches FileDetailResponse in file_schemas.py)
// ═══════════════════════════════════════════════════════════════════════════

export interface FileDetail {
  // Identity
  file_id: string;
  original_filename: string;
  stored_filename: string;
  file_path: string;

  // Organizational hierarchy
  project_id: string;
  project_code: string;
  project_name: string | null;
  wave_id: string | null;
  wave_name: string | null;
  operating_company_id: string | null;
  operating_company_code: string | null;
  batch_id: string | null;
  batch_name: string | null;
  dataset_id: string | null;
  dataset_name: string | null;
  entity_type_id: string | null;
  entity_type_name: string | null;
  erp_module_id: string | null;
  erp_module_name: string | null;

  // File metadata
  file_size_bytes: number;
  file_size_mb: string | null;
  mime_type: string | null;
  file_extension: string | null;
  file_type: string | null;
  sha256_hash: string;

  // Classification
  file_purpose: string | null;
  file_category: string | null;
  file_source: string | null;
  file_description: string | null;
  file_tags: Record<string, unknown> | null;

  // Data profile
  record_count: number | null;
  column_count: number | null;
  has_header: boolean | null;

  // Processing
  processing_status: string;
  processing_stage: string | null;
  processing_started_at: string | null;
  processing_completed_at: string | null;
  processing_duration_seconds: number | null;

  // Cleaning
  cleaning_status: string | null;
  cleaning_execution_id: string | null;
  cleaning_started_at: string | null;
  cleaning_completed_at: string | null;
  cleaning_duration_seconds: number | null;
  cleaning_records_processed: number | null;
  cleaning_records_modified: number | null;
  cleaning_error_message: string | null;
  quality_score: number | null;

  // Transformation
  transformation_status: string | null;
  transformation_execution_id: string | null;
  transformation_started_at: string | null;
  transformation_completed_at: string | null;

  // OSM Validation
  osm_validation_status: string | null;
  osm_validation_execution_id: string | null;
  osm_validation_started_at: string | null;
  osm_validation_completed_at: string | null;
  osm_enriched_file_path: string | null;

  // Validation
  is_validated: boolean;
  validation_status: string | null;
  validation_score: number | null;
  validation_timestamp: string | null;
  validated_by: string | null;

  // Quality metrics
  completeness_score: number | null;
  accuracy_score: number | null;
  consistency_score: number | null;
  duplicate_count: number | null;
  error_record_count: number | null;

  // Upload context
  uploaded_by: string;
  uploaded_by_username: string | null;
  upload_timestamp: string;

  // Security
  is_confidential: boolean;
  is_pii: boolean;
  access_level: string | null;

  // Versioning
  version_number: number;
  is_latest_version: boolean;
  parent_file_id: string | null;

  // ERP context
  target_erp_name: string | null;
  target_module: string | null;
  target_object: string | null;
  load_method: string | null;

  // Audit
  created_at: string;
  updated_at: string | null;
  is_deleted: boolean;
}

// ─── Lightweight list item (matches FileListItemResponse) ────────────────

export interface FileListItem {
  file_id: string;
  original_filename: string;
  file_size_bytes: number;
  file_size_mb: string | null;
  mime_type: string | null;
  file_type: string | null;
  project_code: string;
  wave_name: string | null;
  batch_name: string | null;
  entity_type_id: string | null;
  entity_type_name: string | null;
  processing_status: string;
  is_validated: boolean;
  validation_status: string | null;
  uploaded_by_username: string | null;
  upload_timestamp: string;
  version_number: number;
  is_latest_version: boolean;
}

// ═══════════════════════════════════════════════════════════════════════════
// Search (matches FileSearchRequest / FileSearchResponse in file_schemas.py)
// ═══════════════════════════════════════════════════════════════════════════

export interface FileSearchRequest {
  // Organizational filters
  project_ids?: string[];
  wave_ids?: string[];
  batch_ids?: string[];
  entity_type_ids?: string[];
  erp_module_ids?: string[];

  // File type filters
  mime_types?: string[];
  file_extensions?: string[];
  file_purposes?: string[];
  file_categories?: string[];

  // Status filters
  processing_statuses?: string[];
  validation_statuses?: string[];
  is_validated?: boolean;

  // Size filters
  min_size_bytes?: number;
  max_size_bytes?: number;

  // Date filters
  uploaded_after?: string;
  uploaded_before?: string;

  // User filters
  uploaded_by?: string[];

  // Security filters
  is_confidential?: boolean;
  is_pii?: boolean;
  access_levels?: string[];

  // Versioning
  is_latest_version?: boolean;

  // Text search
  search_query?: string;

  // Include deleted
  include_deleted?: boolean;

  // Pagination
  page?: number;
  page_size?: number;

  // Sorting
  sort_by?: string;
  sort_order?: SortOrder;
}

export interface FileSearchResponse {
  files: FileListItem[];
  total_count: number;
  page: number;
  page_size: number;
  total_pages: number;
  has_next: boolean;
  has_previous: boolean;
}

// ═══════════════════════════════════════════════════════════════════════════
// Update (matches FileUpdateRequest / FileUpdateResponse in file_schemas.py)
// ═══════════════════════════════════════════════════════════════════════════

export interface FileUpdateRequest {
  file_description?: string;
  file_tags?: Record<string, unknown>;
  file_purpose?: string;
  file_category?: string;
  entity_type_id?: string;
  entity_type_name?: string;
  erp_module_id?: string;
  processing_status?: string;
  processing_stage?: string;
  is_validated?: boolean;
  validation_status?: string;
  validation_score?: number;
  is_confidential?: boolean;
  is_pii?: boolean;
  access_level?: string;
  business_owner?: string;
  technical_owner?: string;
  data_steward?: string;
  custom_attributes?: Record<string, unknown>;
}

export interface FileUpdateResponse {
  file_id: string;
  updated_at: string;
  updated_by: string;
  message: string;
}

// ═══════════════════════════════════════════════════════════════════════════
// Statistics (matches FileStatisticsResponse in file_schemas.py)
// ═══════════════════════════════════════════════════════════════════════════

export interface FileStatistics {
  total_files: number;
  total_size_bytes: number;
  total_size_mb: number;
  total_size_gb: number;
  by_status: Record<string, number>;
  by_type: Record<string, number>;
  by_validation: Record<string, number>;
  average_file_size_mb: number;
  largest_file_mb: number;
  smallest_file_mb: number;
  validated_count: number;
  pending_validation_count: number;
  error_count: number;
  upload_trend: Record<string, unknown> | null;
}

/** Safe defaults when stats partially loaded */
export const EMPTY_FILE_STATS: FileStatistics = {
  total_files: 0,
  total_size_bytes: 0,
  total_size_mb: 0,
  total_size_gb: 0,
  by_status: {},
  by_type: {},
  by_validation: {},
  average_file_size_mb: 0,
  largest_file_mb: 0,
  smallest_file_mb: 0,
  validated_count: 0,
  pending_validation_count: 0,
  error_count: 0,
  upload_trend: null,
};

// ═══════════════════════════════════════════════════════════════════════════
// Content Preview (for GET /files/{id}/content)
// ═══════════════════════════════════════════════════════════════════════════

export interface FileContentResponse {
  file_id: string;
  filename: string;
  content_type: string;
  row_count: number;
  column_count: number;
  columns: string[];
  rows: Record<string, unknown>[];
  preview_limited: boolean;
}

// ═══════════════════════════════════════════════════════════════════════════
// Save Content (Editor → MinIO)
// ═══════════════════════════════════════════════════════════════════════════

export interface FileSaveContentRequest {
  columns: string[];
  rows: Record<string, unknown>[];
  version: string;
}

export interface FileSaveContentResponse {
  file_id: string;
  version: string;
  object_key: string;
  row_count: number;
  column_count: number;
  saved_at: string;
  message: string;
}

// ═══════════════════════════════════════════════════════════════════════════
// Download (matches FileDownloadResponse in file_schemas.py)
// ═══════════════════════════════════════════════════════════════════════════

export interface FilePresignedUrlResponse {
  file_id: string;
  download_url: string;
  expires_in_hours: number;
  expires_at: string;
}

// ═══════════════════════════════════════════════════════════════════════════
// Versioning (matches FileVersionResponse / FileVersionHistoryResponse)
// ═══════════════════════════════════════════════════════════════════════════

export interface FileVersion {
  file_id: string;
  original_filename: string;
  version_number: number;
  is_latest_version: boolean;
  parent_file_id: string | null;
  upload_timestamp: string;
  uploaded_by_username: string | null;
  file_size_bytes: number;
}

export interface FileVersionHistory {
  file_id: string;
  original_filename: string;
  versions: FileVersion[];
  total_versions: number;
}

// ═══════════════════════════════════════════════════════════════════════════
// MinIO Storage Status (for GET /files/{id}/minio-status)
// ═══════════════════════════════════════════════════════════════════════════

export interface MinioVersionStatus {
  exists: boolean;
  path: string | null;
  size_bytes?: number | null;
  last_modified?: string | null;
  download_url?: string | null;
  cleaning_status?: string | null;
  transformation_status?: string | null;
  validation_status?: string | null;
  records_modified?: number | null;
  addresses_enriched?: number | null;
}

export interface MinioStatusResponse {
  file_id: string;
  original_filename: string;
  versions: {
    raw: MinioVersionStatus;
    cleaned: MinioVersionStatus;
    transformed: MinioVersionStatus;
    enriched: MinioVersionStatus;
  };
  summary: {
    total_versions: number;
    workflow_stage: string;
    ready_for_download: boolean;
  };
}
