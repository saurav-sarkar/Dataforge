# DataForge AI - UI Tech Stack Validation

## 📊 Approved Tech Stack (from DF-UI-08)

### ✅ Core Framework
- **React 18** + **TypeScript** (strict mode)
- **Vite** (build tool)

### ✅ UI Components & Design System
- **Material UI (MUI)** - Enterprise-grade components

### ✅ State Management & Data Fetching
- **TanStack Query** (React Query) - Server state management
- **React State** (useState, useReducer) - Local state only

### ✅ Tabular Data
- **TanStack Table** - Headless table library (critical for DataForge)

### ✅ Visualization Stack
- **Recharts** - Simple dashboards (counts, percentages, health)
- **ECharts** - Advanced analytics (heatmaps, trends, explainability)
- **D3.js** - Core governance visualizations (workflows, lineage, mappings)

### ✅ Real-Time Communication
- **Server-Sent Events (SSE)** - Job progress, dashboard updates
- **WebSockets** - Live logs, AI chat/assistant

### ✅ Authentication
- **JWT/OAuth/IDCS/Auth0** compatible
- Token-based auth with secure storage

### ✅ Observability
- **UI Logging** - Structured, environment-aware
- **UI Metrics** - Page load, API latency, error rates
- Integration with **Prometheus/Grafana** and **ELK/Loki**

### ❌ Explicitly Excluded
- Redux (overkill)
- Zustand (not governance-friendly)
- MobX (implicit state)
- Three.js / WebGL / 3D charts
- Force-directed graphs without fixed layouts

---

## 🔍 Current Workspace Analysis

### Backend Status
- ✅ FastAPI + SQLAlchemy 2.0 + Pydantic
- ✅ Dual PostgreSQL databases (platform + client data)
- ✅ Celery + Redis for background jobs
- ✅ Docker Compose orchestration
- ✅ REST API endpoints (40+ implemented)
- ⚠️ SSE/WebSocket infrastructure - NOT YET IMPLEMENTED
- ⚠️ OpenAPI/Swagger documentation - EXISTS but needs UI contract review

### Frontend Status
- ❌ **NO UI IMPLEMENTATION EXISTS YET**
- ❌ No React project initialized
- ❌ No component architecture
- ❌ No state management setup

---

## ✅ Tech Stack Validation Against Current Setup

### 1. **Backend Compatibility**

| Component | Current Backend | UI Requirement | Status | Action Needed |
|-----------|----------------|----------------|--------|---------------|
| REST API | FastAPI ✅ | REST API | ✅ COMPATIBLE | Document contracts |
| Real-time Jobs | Celery ✅ | SSE for job updates | ⚠️ NEEDS SSE | Implement SSE endpoints |
| Live Logs | Logging exists ✅ | WebSocket for logs | ⚠️ NEEDS WS | Implement WebSocket |
| Authentication | Not implemented | JWT/OAuth | ⚠️ MISSING | Implement Auth0/IDCS |
| File Upload | MinIO planned | File upload UI | ⚠️ NEEDS IMPL | Integrate MinIO |
| Metrics | Not implemented | Prometheus/Grafana | ⚠️ NEEDS IMPL | Setup monitoring |

### 2. **Database Schema Readiness**

| UI Screen | DB Tables Required | Status | Action Needed |
|-----------|-------------------|--------|---------------|
| Projects | `projects` ✅ | ✅ READY | Validate fields |
| Waves | `waves` ✅ | ✅ READY | Validate fields |
| Operating Companies | `operating_companies` ✅ | ✅ READY | Validate fields |
| Batches | `batches` ✅ | ✅ READY | Validate fields |
| Datasets | `datasets` ✅ | ✅ READY | Validate fields |
| Data Mapping | `data_mappings` ✅ | ✅ READY | Add mapping tables if needed |
| Jobs | Jobs infrastructure | ⚠️ PARTIAL | Add job tracking tables |
| Sign-offs | `sign_offs` ✅ | ✅ READY | Validate workflow |
| Audit | `audit_logs` ✅ | ✅ READY | Validate fields |
| Issues | `issues`, `comments` ✅ | ✅ READY | Validate fields |
| Decisions | `decisions` ✅ | ✅ READY | Validate fields |

### 3. **API Contract Gaps**

**Current API Structure:**
```
/api/v1/projects/*          ✅ EXISTS
/api/v1/waves/*             ✅ EXISTS  
/api/v1/operating-companies/* ✅ EXISTS
/api/v1/batches/*           ✅ EXISTS
/api/v1/datasets/*          ✅ EXISTS
/api/v1/issues/*            ✅ EXISTS
/api/v1/decisions/*         ✅ EXISTS
/api/v1/comments/*          ✅ EXISTS
/api/v1/audit-logs/*        ✅ EXISTS
```

**Missing for UI:**
```
❌ /api/v1/auth/*           - Authentication endpoints
❌ /api/v1/jobs/*           - Job submission & monitoring
❌ /sse/jobs/{job_id}       - Server-Sent Events for job updates
❌ /ws/logs/{job_id}        - WebSocket for live logs
❌ /api/v1/reconciliation/* - Reconciliation endpoints
❌ /api/v1/sign-offs/*      - Sign-off workflow endpoints
❌ /api/v1/mappings/*       - Data mapping endpoints
❌ /api/v1/rules/*          - Rule engine endpoints
❌ /api/v1/reports/*        - Report generation
❌ /api/v1/health/*         - Health check endpoints
```

---

## 🚀 RECOMMENDED ACTION PLAN

### Phase 0: Foundation Setup (Week 1-2)

#### A. Frontend Project Initialization
1. Create React + TypeScript + Vite project
2. Setup folder structure aligned with IA
3. Install and configure:
   - Material UI
   - TanStack Query
   - TanStack Table
   - Recharts, ECharts, D3
4. Setup design system (colors, typography, components)
5. Create authentication shell (login screen)
6. Environment awareness banner

#### B. Backend Enhancements Required
1. **Implement Authentication**
   - JWT token generation/validation
   - Auth0/IDCS integration
   - Token refresh mechanism
   - RBAC middleware

2. **Implement SSE Infrastructure**
   - SSE endpoint: `/sse/jobs/{job_id}`
   - Job progress events
   - Lifecycle stage updates
   - Dashboard refresh triggers

3. **Implement WebSocket Infrastructure**
   - WebSocket endpoint: `/ws/logs/{job_id}`
   - Live log streaming
   - Connection management

4. **Create Missing API Endpoints**
   - Jobs API (submit, monitor, retry)
   - Reconciliation API
   - Sign-offs workflow API
   - Data mapping API
   - Rules API
   - Reports API
   - Health check API

#### C. Database Schema Updates
1. Add `jobs` table with full tracking
2. Add `job_logs` table for WebSocket streaming
3. Add `data_mappings` table (source ↔ target)
4. Add `reconciliation_results` table
5. Add `sign_off_evidence` table
6. Enhance `audit_logs` with UI action tracking

---

## 📁 Proposed React Folder Architecture

```
dataforgeai-ui/
├── public/
│   ├── favicon.ico
│   └── assets/
├── src/
│   ├── main.tsx                    # Entry point
│   ├── App.tsx                     # Root component
│   ├── vite-env.d.ts              # Vite types
│   │
│   ├── features/                   # Feature-based organization
│   │   ├── auth/
│   │   │   ├── components/
│   │   │   ├── hooks/
│   │   │   ├── services/
│   │   │   └── types/
│   │   ├── projects/
│   │   │   ├── components/
│   │   │   ├── hooks/
│   │   │   ├── services/
│   │   │   └── types/
│   │   ├── datasets/
│   │   ├── jobs/
│   │   ├── sign-offs/
│   │   ├── audit/
│   │   └── workbench/
│   │
│   ├── shared/                     # Shared across features
│   │   ├── components/            # Reusable UI components
│   │   │   ├── Button/
│   │   │   ├── Table/
│   │   │   ├── Modal/
│   │   │   ├── StatusBadge/
│   │   │   └── ...
│   │   ├── hooks/                 # Custom hooks
│   │   ├── utils/                 # Utility functions
│   │   ├── constants/             # Constants & enums
│   │   └── types/                 # Shared TypeScript types
│   │
│   ├── design-system/             # Design System (DF-UI-04)
│   │   ├── theme/
│   │   │   ├── colors.ts
│   │   │   ├── typography.ts
│   │   │   ├── spacing.ts
│   │   │   └── theme.ts
│   │   ├── components/            # Styled MUI components
│   │   └── tokens/                # Design tokens
│   │
│   ├── visualizations/            # D3/ECharts components
│   │   ├── d3/
│   │   │   ├── WorkflowFlow/
│   │   │   ├── DataLineage/
│   │   │   ├── MappingVisualization/
│   │   │   └── ReconciliationComparison/
│   │   ├── echarts/
│   │   │   ├── Heatmap/
│   │   │   └── TrendAnalysis/
│   │   └── recharts/
│   │       ├── HealthIndicator/
│   │       └── SimpleDashboard/
│   │
│   ├── api/                        # API layer
│   │   ├── client.ts              # Axios/Fetch config
│   │   ├── endpoints.ts           # API endpoint definitions
│   │   ├── queryKeys.ts           # TanStack Query keys
│   │   └── services/              # Service functions
│   │       ├── projects.service.ts
│   │       ├── datasets.service.ts
│   │       ├── jobs.service.ts
│   │       └── ...
│   │
│   ├── realtime/                   # SSE & WebSocket
│   │   ├── sse/
│   │   │   ├── useJobProgress.ts
│   │   │   └── useDashboardUpdates.ts
│   │   └── websocket/
│   │       ├── useJobLogs.ts
│   │       └── connection.ts
│   │
│   ├── routes/                     # Routing (React Router)
│   │   ├── index.tsx
│   │   ├── ProtectedRoute.tsx
│   │   └── routes.tsx
│   │
│   ├── layouts/                    # Layout components
│   │   ├── AuthLayout.tsx
│   │   ├── MainLayout.tsx
│   │   └── ProjectLayout.tsx
│   │
│   ├── store/                      # Global state (minimal)
│   │   └── auth.ts                # Auth state only
│   │
│   └── config/                     # App configuration
│       ├── env.ts
│       └── constants.ts
│
├── tests/
│   ├── unit/
│   ├── integration/
│   └── visual-regression/
│
├── .env.development
├── .env.production
├── .eslintrc.json
├── .prettierrc
├── tsconfig.json
├── vite.config.ts
└── package.json
```

---

## 🎯 Sprint-Wise UI Backlog (Aligned to DF-UI-06)

### **Phase 0: Foundation (Weeks 1-2)**

**Sprint 0.1: Project Setup**
- [ ] Initialize Vite + React + TypeScript project
- [ ] Install and configure all dependencies
- [ ] Setup folder structure
- [ ] Configure ESLint + Prettier + TypeScript strict mode
- [ ] Setup design system (theme, colors, typography)
- [ ] Create base components (Button, Input, Table, Modal)

**Sprint 0.2: Authentication & Layout**
- [ ] Create Login screen
- [ ] Implement authentication service
- [ ] Backend: Implement JWT auth endpoints
- [ ] Create main layout with navigation skeleton
- [ ] Environment awareness banner
- [ ] Protected routes setup

---

### **Phase 1: MVP/Beta (Weeks 3-8)**

**Sprint 1.1: Workbench & Projects**
- [ ] Workbench Home (basic dashboard)
- [ ] Project list screen
- [ ] Project creation form
- [ ] Project Overview screen (read-only)
- [ ] Backend: Complete project API contracts

**Sprint 1.2: Datasets**
- [ ] Dataset list view
- [ ] Dataset upload with metadata
- [ ] Dataset preview
- [ ] Dataset versioning UI
- [ ] Backend: Dataset storage (MinIO integration)
- [ ] Backend: Dataset API enhancements

**Sprint 1.3: Data Mapping (Basic)**
- [ ] Mapping overview screen
- [ ] Simple mapping editor (source → target)
- [ ] Basic mapping visualization (D3)
- [ ] Validation panel
- [ ] Backend: Mapping API endpoints
- [ ] Backend: Mapping storage tables

**Sprint 1.4: Load Preparation (Basic)**
- [ ] Rules applied view
- [ ] Transformation summary
- [ ] Readiness checks panel
- [ ] Backend: Rules engine API
- [ ] Backend: Transformation service

**Sprint 1.5: Jobs (Execution)**
- [ ] Job submission form
- [ ] Job list view (TanStack Table)
- [ ] Job detail view with tabs
- [ ] Job progress (SSE implementation)
- [ ] Job logs (WebSocket implementation)
- [ ] Backend: Jobs API + SSE + WebSocket

**Sprint 1.6: Sign-offs (Basic)**
- [ ] Pending sign-offs list
- [ ] Sign-off approval modal
- [ ] Evidence attachment
- [ ] Gate enforcement UI
- [ ] Backend: Sign-off workflow API
- [ ] Backend: Gate management

**Sprint 1.7: Integration & Testing**
- [ ] End-to-end testing (Auth → Project → Dataset → Job → Sign-off)
- [ ] Visual regression tests
- [ ] Accessibility audit
- [ ] Performance testing
- [ ] Bug fixes

---

### **Phase 2: Governance Hardening (Weeks 9-14)**

**Sprint 2.1: Full Sign-offs**
- [ ] Evidence repository
- [ ] Sign-off history
- [ ] Gate history visualization (D3)
- [ ] Decision audit trail

**Sprint 2.2: Reconciliation**
- [ ] Reconciliation summary
- [ ] Source vs Target comparison (D3)
- [ ] Variance metrics
- [ ] Exception drill-down
- [ ] Backend: Reconciliation API

**Sprint 2.3: Audit & Evidence**
- [ ] Activity logs (filterable)
- [ ] Decision history
- [ ] Evidence viewer
- [ ] Audit trail visualization
- [ ] Backend: Enhanced audit logging

**Sprint 2.4: Advanced Visualizations**
- [ ] D3 reconciliation visuals
- [ ] Rule impact summaries (ECharts)
- [ ] Basic lineage graphs (D3)

---

### **Phase 3: Intelligence Enablement (Weeks 15-18)**

**Sprint 3.1: AI Explainability**
- [ ] AI explanation overlays (D3 + ECharts)
- [ ] Rule failure explanations
- [ ] Data anomaly detection UI
- [ ] Backend: AI/MCP integration

**Sprint 3.2: Insights**
- [ ] Quality trend analysis
- [ ] Risk indicators
- [ ] "What changed" comparisons
- [ ] Backend: Analytics API

---

### **Phase 4: Scale & Enterprise (Weeks 19-24)**

**Sprint 4.1: Cross-Project Features**
- [ ] Portfolio dashboard
- [ ] Bulk operations UI
- [ ] Environment comparisons

**Sprint 4.2: Performance & Scale**
- [ ] Optimized D3 rendering
- [ ] Progressive loading
- [ ] Caching strategies

**Sprint 4.3: Enterprise Features**
- [ ] Role-based UI customization
- [ ] Advanced reporting
- [ ] Large-scale lineage graphs

---

## 📋 API-UI Contract Checklist

### **Must Define:**
1. **Request/Response Schemas** (Pydantic models ↔ TypeScript interfaces)
2. **Error Response Format** (standardized across all endpoints)
3. **Pagination Format** (consistent structure)
4. **Filter/Sort Query Parameters** (naming conventions)
5. **SSE Event Format** (job progress, dashboard updates)
6. **WebSocket Message Format** (logs, chat)
7. **File Upload/Download Format** (multipart, base64, etc.)
8. **Authentication Headers** (Bearer token, refresh token)

### **Contract Documentation Template:**
```typescript
// Example: Project API Contract
interface CreateProjectRequest {
  name: string;
  description?: string;
  environment: 'DEV' | 'SIT' | 'UAT' | 'PROD';
  operating_company_id: number;
}

interface ProjectResponse {
  id: number;
  name: string;
  description: string | null;
  environment: string;
  status: 'DRAFT' | 'ACTIVE' | 'COMPLETED' | 'ARCHIVED';
  created_at: string; // ISO 8601
  updated_at: string;
  // ... all fields
}

interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  size: number;
  pages: number;
}

interface ErrorResponse {
  detail: string;
  error_code?: string;
  field_errors?: Record<string, string[]>;
}
```

---

## 🔧 Tool Stack Updates Required

### **Development Tools:**
- [ ] Install **Node.js 20+** (if not already)
- [ ] Install **pnpm** or **npm** (package manager)
- [ ] Setup **VS Code** with extensions:
  - ESLint
  - Prettier
  - TypeScript
  - React snippets
  - Material UI snippets

### **Backend Updates:**
- [ ] Add **FastAPI-SSE** library
- [ ] Add **WebSocket** support (FastAPI built-in)
- [ ] Add **Auth0 SDK** or **IDCS integration**
- [ ] Add **Prometheus metrics** endpoints
- [ ] Add **OpenAPI documentation** enhancements

### **Infrastructure:**
- [ ] Setup **Nginx** for frontend serving
- [ ] Configure **CORS** properly
- [ ] Setup **SSL/TLS** certificates
- [ ] Configure **WebSocket proxy** in Nginx
- [ ] Setup **Monitoring** (Grafana dashboard)

---

## ✅ Validation Result

### **Tech Stack: APPROVED ✅**

The proposed UI tech stack is:
- ✅ **Governance-friendly**
- ✅ **Enterprise-grade**
- ✅ **Audit-ready**
- ✅ **Scalable**
- ✅ **Well-aligned with backend (FastAPI)**
- ✅ **Deterministic** (no magical frameworks)

### **Critical Gaps Identified:**
1. ⚠️ SSE infrastructure (backend)
2. ⚠️ WebSocket infrastructure (backend)
3. ⚠️ Authentication service (backend)
4. ⚠️ Job tracking system (backend + DB)
5. ⚠️ Reconciliation API (backend)
6. ⚠️ Monitoring integration (infrastructure)

### **Next Immediate Actions:**
1. Initialize React project with approved tech stack
2. Implement backend SSE/WebSocket infrastructure
3. Implement authentication service
4. Document API-UI contracts
5. Begin Sprint 0.1 (Project Setup)

---

**Document Status:** ✅ READY FOR IMPLEMENTATION
