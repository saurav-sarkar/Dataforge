# DataForge AI - API-UI Contract Definitions

## 📝 Purpose
This document defines the exact contract between backend APIs and frontend UI for all DataForge AI™ screens.

---

## 🔐 Authentication Endpoints

### POST /api/v1/auth/login
**Request:**
```typescript
interface LoginRequest {
  username: string;
  password: string;
  environment?: 'DEV' | 'SIT' | 'UAT' | 'PROD'; // Optional, can be inferred
}
```

**Response (Success):**
```typescript
interface LoginResponse {
  access_token: string;
  refresh_token: string;
  token_type: 'Bearer';
  expires_in: number; // seconds
  user: {
    id: number;
    username: string;
    email: string;
    full_name: string;
    roles: string[];
    permissions: string[];
  };
}
```

**Response (Error):**
```typescript
interface ErrorResponse {
  detail: string;
  error_code?: 'INVALID_CREDENTIALS' | 'ACCOUNT_LOCKED' | 'ACCOUNT_DISABLED';
}
```

### POST /api/v1/auth/refresh
**Request:**
```typescript
interface RefreshTokenRequest {
  refresh_token: string;
}
```

**Response:**
```typescript
interface RefreshTokenResponse {
  access_token: string;
  token_type: 'Bearer';
  expires_in: number;
}
```

### POST /api/v1/auth/logout
**Request:**
```typescript
// Bearer token in header
```

**Response:**
```typescript
interface LogoutResponse {
  message: string; // "Successfully logged out"
}
```

---

## 📊 Projects API

### GET /api/v1/projects
**Query Parameters:**
```typescript
interface ProjectsQueryParams {
  page?: number; // default: 1
  size?: number; // default: 20, max: 100
  sort_by?: 'name' | 'created_at' | 'updated_at' | 'status';
  sort_order?: 'asc' | 'desc';
  status?: 'DRAFT' | 'ACTIVE' | 'COMPLETED' | 'ARCHIVED';
  environment?: 'DEV' | 'SIT' | 'UAT' | 'PROD';
  search?: string; // searches name, description
}
```

**Response:**
```typescript
interface PaginatedProjectsResponse {
  items: ProjectResponse[];
  total: number;
  page: number;
  size: number;
  pages: number;
}

interface ProjectResponse {
  id: number;
  name: string;
  description: string | null;
  environment: 'DEV' | 'SIT' | 'UAT' | 'PROD';
  status: 'DRAFT' | 'ACTIVE' | 'COMPLETED' | 'ARCHIVED';
  operating_company_id: number;
  operating_company_name: string; // Joined data
  wave_count: number;
  dataset_count: number;
  issue_count: number;
  pending_sign_offs: number;
  created_at: string; // ISO 8601
  updated_at: string;
  created_by: number;
  metadata: Record<string, any> | null;
}
```

### POST /api/v1/projects
**Request:**
```typescript
interface CreateProjectRequest {
  name: string; // max 100 chars, unique
  description?: string;
  environment: 'DEV' | 'SIT' | 'UAT' | 'PROD';
  operating_company_id: number;
  metadata?: Record<string, any>;
}
```

**Response:** `ProjectResponse`

### GET /api/v1/projects/{project_id}
**Response:** `ProjectResponse`

### PUT /api/v1/projects/{project_id}
**Request:** Partial `CreateProjectRequest`
**Response:** `ProjectResponse`

### GET /api/v1/projects/{project_id}/health
**Response:**
```typescript
interface ProjectHealthResponse {
  project_id: number;
  overall_status: 'HEALTHY' | 'WARNING' | 'CRITICAL';
  lifecycle_stage: 'PLANNING' | 'MAPPING' | 'PREPARATION' | 'EXECUTION' | 'RECONCILIATION' | 'COMPLETED';
  gates: {
    name: string;
    status: 'OPEN' | 'CLOSED' | 'CONDITIONAL';
    blocked_by: string[] | null;
  }[];
  metrics: {
    dataset_count: number;
    mapped_datasets: number;
    unmapped_datasets: number;
    total_records: number;
    quality_score: number; // 0-100
    failed_jobs: number;
    pending_approvals: number;
  };
  risk_indicators: {
    level: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
    reason: string;
  }[];
}
```

---

## 📁 Datasets API

### GET /api/v1/datasets
**Query Parameters:**
```typescript
interface DatasetsQueryParams {
  page?: number;
  size?: number;
  sort_by?: 'name' | 'created_at' | 'record_count' | 'quality_status';
  sort_order?: 'asc' | 'desc';
  project_id?: number; // Filter by project
  wave_id?: number;
  batch_id?: number;
  quality_status?: 'UNKNOWN' | 'POOR' | 'FAIR' | 'GOOD' | 'EXCELLENT';
  search?: string;
}
```

**Response:**
```typescript
interface PaginatedDatasetsResponse {
  items: DatasetResponse[];
  total: number;
  page: number;
  size: number;
  pages: number;
}

interface DatasetResponse {
  id: number;
  name: string;
  description: string | null;
  project_id: number;
  wave_id: number | null;
  batch_id: number | null;
  source_system: string;
  domain: string; // e.g., 'CUSTOMER', 'VENDOR', 'ITEM'
  file_path: string;
  file_format: 'CSV' | 'XLSX' | 'JSON' | 'XML';
  file_size: number; // bytes
  record_count: number | null;
  column_count: number | null;
  quality_status: 'UNKNOWN' | 'POOR' | 'FAIR' | 'GOOD' | 'EXCELLENT';
  quality_score: number | null; // 0-100
  version: number;
  is_latest: boolean;
  created_at: string;
  updated_at: string;
  created_by: number;
  metadata: Record<string, any> | null;
}
```

### POST /api/v1/datasets
**Request (Multipart Form):**
```typescript
interface CreateDatasetRequest {
  file: File; // The actual file
  name: string;
  description?: string;
  project_id: number;
  wave_id?: number;
  batch_id?: number;
  source_system: string;
  domain: string;
  metadata?: string; // JSON string
}
```

**Response:** `DatasetResponse`

### GET /api/v1/datasets/{dataset_id}/preview
**Query Parameters:**
```typescript
interface DatasetPreviewParams {
  limit?: number; // default: 100, max: 1000
  offset?: number;
}
```

**Response:**
```typescript
interface DatasetPreviewResponse {
  dataset_id: number;
  columns: {
    name: string;
    data_type: string;
    nullable: boolean;
    sample_values: any[];
  }[];
  rows: Record<string, any>[];
  total_rows: number;
  preview_rows: number;
}
```

---

## ⚙️ Jobs API (NEW - NEEDS IMPLEMENTATION)

### POST /api/v1/jobs
**Request:**
```typescript
interface CreateJobRequest {
  job_type: 'SAMPLE_LOAD' | 'FULL_LOAD' | 'VALIDATION' | 'RECONCILIATION';
  dataset_id?: number;
  batch_id?: number;
  wave_id?: number;
  project_id: number;
  parameters: Record<string, any>; // Job-specific parameters
  metadata?: Record<string, any>;
}
```

**Response:**
```typescript
interface JobResponse {
  id: number;
  job_type: string;
  status: 'PENDING' | 'RUNNING' | 'COMPLETED' | 'FAILED' | 'CANCELLED';
  progress: number; // 0-100
  started_at: string | null;
  completed_at: string | null;
  error_message: string | null;
  result_summary: Record<string, any> | null;
  metadata: Record<string, any> | null;
  created_at: string;
  created_by: number;
}
```

### GET /api/v1/jobs
**Query Parameters:**
```typescript
interface JobsQueryParams {
  page?: number;
  size?: number;
  project_id?: number;
  status?: 'PENDING' | 'RUNNING' | 'COMPLETED' | 'FAILED' | 'CANCELLED';
  job_type?: string;
  sort_by?: 'created_at' | 'started_at' | 'completed_at';
  sort_order?: 'asc' | 'desc';
}
```

**Response:** Paginated `JobResponse[]`

### GET /api/v1/jobs/{job_id}
**Response:** `JobResponse`

---

## 📡 Server-Sent Events (SSE) (NEW - NEEDS IMPLEMENTATION)

### GET /sse/jobs/{job_id}
**Event Stream:**
```typescript
// Event: job_progress
interface JobProgressEvent {
  event: 'job_progress';
  data: {
    job_id: number;
    progress: number; // 0-100
    status: 'PENDING' | 'RUNNING' | 'COMPLETED' | 'FAILED' | 'CANCELLED';
    current_step: string;
    records_processed: number;
    total_records: number;
    timestamp: string;
  };
}

// Event: job_completed
interface JobCompletedEvent {
  event: 'job_completed';
  data: {
    job_id: number;
    status: 'COMPLETED' | 'FAILED';
    duration_seconds: number;
    result_summary: Record<string, any>;
    timestamp: string;
  };
}

// Event: job_error
interface JobErrorEvent {
  event: 'job_error';
  data: {
    job_id: number;
    error_message: string;
    error_code: string;
    timestamp: string;
  };
}
```

**Usage in React:**
```typescript
const useJobProgress = (jobId: number) => {
  const [progress, setProgress] = useState(0);
  const [status, setStatus] = useState('PENDING');
  
  useEffect(() => {
    const eventSource = new EventSource(`/sse/jobs/${jobId}`);
    
    eventSource.addEventListener('job_progress', (event) => {
      const data = JSON.parse(event.data);
      setProgress(data.progress);
      setStatus(data.status);
    });
    
    eventSource.addEventListener('job_completed', (event) => {
      const data = JSON.parse(event.data);
      setStatus(data.status);
      eventSource.close();
    });
    
    return () => eventSource.close();
  }, [jobId]);
  
  return { progress, status };
};
```

---

## 🔌 WebSocket (NEW - NEEDS IMPLEMENTATION)

### WS /ws/logs/{job_id}
**Message Format:**
```typescript
interface LogMessage {
  timestamp: string; // ISO 8601
  level: 'DEBUG' | 'INFO' | 'WARNING' | 'ERROR' | 'CRITICAL';
  message: string;
  context: Record<string, any> | null;
}
```

**Usage in React:**
```typescript
const useJobLogs = (jobId: number) => {
  const [logs, setLogs] = useState<LogMessage[]>([]);
  
  useEffect(() => {
    const ws = new WebSocket(`ws://localhost:8000/ws/logs/${jobId}`);
    
    ws.onmessage = (event) => {
      const log: LogMessage = JSON.parse(event.data);
      setLogs(prev => [...prev, log]);
    };
    
    ws.onerror = (error) => {
      console.error('WebSocket error:', error);
    };
    
    return () => ws.close();
  }, [jobId]);
  
  return logs;
};
```

---

## 🔄 Data Mappings API (NEW - NEEDS IMPLEMENTATION)

### GET /api/v1/mappings
**Query Parameters:**
```typescript
interface MappingsQueryParams {
  dataset_id?: number;
  project_id?: number;
  status?: 'DRAFT' | 'VALIDATED' | 'APPROVED';
}
```

**Response:**
```typescript
interface MappingResponse {
  id: number;
  dataset_id: number;
  source_field: string;
  target_field: string;
  transformation_rule: string | null;
  validation_status: 'VALID' | 'INVALID' | 'WARNING';
  validation_message: string | null;
  created_at: string;
  updated_at: string;
}
```

---

## ✅ Sign-offs API (NEW - NEEDS IMPLEMENTATION)

### GET /api/v1/sign-offs
**Query Parameters:**
```typescript
interface SignOffsQueryParams {
  project_id?: number;
  status?: 'PENDING' | 'APPROVED' | 'REJECTED';
  gate?: string;
}
```

**Response:**
```typescript
interface SignOffResponse {
  id: number;
  project_id: number;
  gate: string; // e.g., 'MAPPING_APPROVAL', 'LOAD_APPROVAL'
  status: 'PENDING' | 'APPROVED' | 'REJECTED';
  approver_id: number | null;
  approver_name: string | null;
  approved_at: string | null;
  rejection_reason: string | null;
  evidence_references: string[];
  metadata: Record<string, any> | null;
  created_at: string;
}
```

### POST /api/v1/sign-offs/{sign_off_id}/approve
**Request:**
```typescript
interface ApproveSignOffRequest {
  comments?: string;
  evidence_attachments?: string[]; // File paths or URLs
}
```

**Response:** `SignOffResponse`

### POST /api/v1/sign-offs/{sign_off_id}/reject
**Request:**
```typescript
interface RejectSignOffRequest {
  reason: string; // Required
  comments?: string;
}
```

**Response:** `SignOffResponse`

---

## 📊 Standard Response Formats

### Pagination
```typescript
interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  size: number;
  pages: number;
}
```

### Error Responses
```typescript
interface ErrorResponse {
  detail: string; // Human-readable message
  error_code?: string; // Machine-readable code
  field_errors?: Record<string, string[]>; // Validation errors
  timestamp: string;
}
```

### Success Messages
```typescript
interface SuccessResponse {
  message: string;
  data?: any;
}
```

---

## 🔧 TypeScript Type Generation

**Recommendation:** Use `openapi-typescript` to auto-generate TypeScript types from OpenAPI spec.

```bash
npx openapi-typescript http://localhost:8000/openapi.json -o src/api/types/api-schema.ts
```

This ensures:
- ✅ Type safety
- ✅ Auto-completion
- ✅ Compile-time validation
- ✅ Single source of truth

---

**Document Status:** 🟡 DRAFT - Needs Backend Implementation
