# DataForge AI - UI Development Next Steps Roadmap

## 🎯 Immediate Actions (This Week)

### Day 1-2: Foundation Setup

#### Backend Preparation
1. **Review & Validate Current API Documentation**
   ```bash
   # Access Swagger UI
   http://localhost:8000/docs
   
   # Export OpenAPI spec
   curl http://localhost:8000/openapi.json > openapi.json
   ```

2. **Identify API Gaps**
   - Compare current endpoints against `api_ui_contracts.md`
   - Document missing endpoints
   - Create GitHub issues for each missing API

3. **Plan Backend Sprints**
   - Sprint 1: Authentication + SSE infrastructure
   - Sprint 2: Jobs API + WebSocket
   - Sprint 3: Mappings + Reconciliation
   - Sprint 4: Sign-offs + Gates

#### Database Preparation
1. **Review Database Schema Updates**
   - Read `db_schema_updates.md`
   - Create Alembic migrations for:
     - `jobs` table
     - `job_logs` table
     - `data_mappings` table
     - `reconciliation_results` table
     - `sign_off_evidence` table
     - `gate_definitions` table
     - `project_gates` table

2. **Test Migrations**
   ```bash
   # Create migration
   docker exec -it df-dasm-api alembic revision --autogenerate -m "Add UI support tables"
   
   # Review migration
   docker exec -it df-dasm-api alembic history
   
   # Apply migration
   docker exec -it df-dasm-api alembic upgrade head
   
   # Test rollback
   docker exec -it df-dasm-api alembic downgrade -1
   docker exec -it df-dasm-api alembic upgrade head
   ```

#### Frontend Project Setup
1. **Initialize React Project**
   ```bash
   cd C:\MyWorkspace\DataForgeAI\dataforgeAI-repos
   
   # Create new Vite + React + TypeScript project
   npm create vite@latest dataforgeai-ui -- --template react-ts
   
   cd dataforgeai-ui
   
   # Install core dependencies
   npm install
   
   # Install UI dependencies
   npm install @mui/material @emotion/react @emotion/styled
   npm install @tanstack/react-query @tanstack/react-table
   npm install react-router-dom
   npm install axios
   npm install recharts echarts echarts-for-react d3
   
   # Install dev dependencies
   npm install -D @types/d3 eslint prettier
   ```

2. **Configure TypeScript Strict Mode**
   ```json
   // tsconfig.json
   {
     "compilerOptions": {
       "strict": true,
       "noImplicitAny": true,
       "strictNullChecks": true,
       "strictFunctionTypes": true,
       "noUnusedLocals": true,
       "noUnusedParameters": true
     }
   }
   ```

3. **Setup Folder Structure**
   ```bash
   mkdir -p src/features/{auth,projects,datasets,jobs,sign-offs,audit,workbench}
   mkdir -p src/shared/{components,hooks,utils,constants,types}
   mkdir -p src/design-system/{theme,components,tokens}
   mkdir -p src/visualizations/{d3,echarts,recharts}
   mkdir -p src/api/{services}
   mkdir -p src/realtime/{sse,websocket}
   mkdir -p src/{routes,layouts,store,config}
   ```

4. **Generate TypeScript Types from OpenAPI**
   ```bash
   # Install generator
   npm install -D openapi-typescript
   
   # Generate types (once backend API is ready)
   npx openapi-typescript http://localhost:8000/openapi.json -o src/api/types/api-schema.ts
   ```

### Day 3-4: Design System Setup

1. **Create MUI Theme**
   ```typescript
   // src/design-system/theme/theme.ts
   import { createTheme } from '@mui/material';
   import { colors } from './colors';
   import { typography } from './typography';
   
   export const theme = createTheme({
     palette: {
       primary: colors.primary,
       success: colors.success,
       warning: colors.warning,
       error: colors.error,
       info: colors.info,
     },
     typography,
     // ... spacing, breakpoints, etc.
   });
   ```

2. **Define Color System (from DF-UI-04)**
   ```typescript
   // src/design-system/theme/colors.ts
   export const colors = {
     primary: {
       main: '#1976d2', // Adjust based on exact requirements
       light: '#42a5f5',
       dark: '#1565c0',
     },
     success: {
       main: '#2e7d32', // APPROVED / COMPLETED
     },
     warning: {
       main: '#ed6c02', // WARNING / PARTIAL
     },
     error: {
       main: '#d32f2f', // BLOCKED / FAILED
     },
     info: {
       main: '#0288d1', // PENDING / IN PROGRESS
     },
     neutral: {
       main: '#757575', // INACTIVE / NOT APPLICABLE
     },
   };
   ```

3. **Create Base Components**
   - Button variants (Primary, Secondary, Tertiary, Destructive)
   - StatusBadge
   - Table wrapper (TanStack Table + MUI)
   - Modal/Dialog
   - Form components (Input, Select, Checkbox, etc.)

4. **Environment Awareness Banner**
   ```typescript
   // src/shared/components/EnvironmentBanner/EnvironmentBanner.tsx
   const EnvironmentBanner = () => {
     const env = import.meta.env.VITE_ENVIRONMENT; // 'DEV' | 'SIT' | 'UAT' | 'PROD'
     
     const colors = {
       DEV: '#2e7d32',
       SIT: '#ed6c02',
       UAT: '#0288d1',
       PROD: '#d32f2f',
     };
     
     return (
       <Box sx={{ backgroundColor: colors[env], color: 'white', p: 0.5 }}>
         <Typography variant="caption">Environment: {env}</Typography>
       </Box>
     );
   };
   ```

### Day 5: Authentication Shell

1. **Create Login Screen**
   - Follow DF-UI-03 spec exactly
   - Left 2/3: Product value statements
   - Right 1/3: Login form

2. **Implement Auth Service**
   ```typescript
   // src/features/auth/services/auth.service.ts
   export const authService = {
     login: async (credentials) => {
       const response = await api.post('/api/v1/auth/login', credentials);
       // Store tokens securely
       localStorage.setItem('access_token', response.data.access_token);
       localStorage.setItem('refresh_token', response.data.refresh_token);
       return response.data;
     },
     
     logout: async () => {
       await api.post('/api/v1/auth/logout');
       localStorage.removeItem('access_token');
       localStorage.removeItem('refresh_token');
     },
     
     refreshToken: async () => {
       // Implement token refresh
     },
   };
   ```

3. **Setup Protected Routes**
   ```typescript
   // src/routes/ProtectedRoute.tsx
   const ProtectedRoute = ({ children }) => {
     const token = localStorage.getItem('access_token');
     
     if (!token) {
       return <Navigate to="/login" replace />;
     }
     
     return children;
   };
   ```

---

## 📅 Week 2: Backend Infrastructure

### Backend Sprint 1: Authentication + SSE

**Goals:**
- JWT authentication working
- SSE infrastructure for job updates
- User RBAC enforcement

**Tasks:**
1. **Implement JWT Authentication**
   ```python
   # src/auth/jwt.py
   from fastapi import Depends, HTTPException, status
   from fastapi.security import HTTPBearer, HTTPAuthCredentials
   import jwt
   
   security = HTTPBearer()
   
   async def get_current_user(credentials: HTTPAuthCredentials = Depends(security)):
       try:
           payload = jwt.decode(
               credentials.credentials,
               SECRET_KEY,
               algorithms=["HS256"]
           )
           user_id = payload.get("sub")
           # Fetch user from database
           return user
       except jwt.PyJWTError:
           raise HTTPException(status_code=401, detail="Invalid token")
   ```

2. **Create Auth Endpoints**
   - POST /api/v1/auth/login
   - POST /api/v1/auth/refresh
   - POST /api/v1/auth/logout

3. **Implement SSE**
   ```python
   # src/sse/job_progress.py
   from fastapi import Request
   from sse_starlette.sse import EventSourceResponse
   
   @router.get("/sse/jobs/{job_id}")
   async def job_progress_sse(job_id: int, request: Request):
       async def event_generator():
           while True:
               if await request.is_disconnected():
                   break
               
               # Get job status from database or Redis
               job = await get_job_status(job_id)
               
               yield {
                   "event": "job_progress",
                   "data": json.dumps({
                       "job_id": job_id,
                       "progress": job.progress,
                       "status": job.status,
                   })
               }
               
               if job.status in ["COMPLETED", "FAILED"]:
                   break
               
               await asyncio.sleep(1)
       
       return EventSourceResponse(event_generator())
   ```

4. **Install Dependencies**
   ```bash
   pip install python-jose[cryptography] passlib[bcrypt] sse-starlette
   ```

### Backend Sprint 2: Jobs API + WebSocket

**Goals:**
- Jobs submission and tracking working
- WebSocket for live logs
- Integration with Celery

**Tasks:**
1. **Create Jobs API**
   - POST /api/v1/jobs (submit job)
   - GET /api/v1/jobs (list jobs with pagination)
   - GET /api/v1/jobs/{job_id} (job details)

2. **Implement WebSocket for Logs**
   ```python
   # src/websocket/job_logs.py
   from fastapi import WebSocket, WebSocketDisconnect
   
   @router.websocket("/ws/logs/{job_id}")
   async def job_logs_websocket(websocket: WebSocket, job_id: int):
       await websocket.accept()
       
       try:
           # Subscribe to Redis pub/sub for this job's logs
           pubsub = redis_client.pubsub()
           pubsub.subscribe(f"job_logs:{job_id}")
           
           for message in pubsub.listen():
               if message['type'] == 'message':
                   await websocket.send_json(json.loads(message['data']))
       except WebSocketDisconnect:
           pubsub.unsubscribe()
   ```

3. **Integrate with Celery**
   ```python
   # src/workers/job_worker.py
   @celery_app.task
   def execute_sample_load(job_id: int, dataset_id: int):
       # Update job status
       update_job_status(job_id, 'RUNNING', 0)
       
       # Publish logs via Redis
       publish_log(job_id, 'INFO', 'Starting sample load...')
       
       # Emit SSE progress updates
       emit_progress(job_id, 10, 'Loading dataset...')
       
       # Execute load
       # ...
       
       # Complete job
       update_job_status(job_id, 'COMPLETED', 100)
   ```

---

## 📅 Week 3-4: MVP Phase 1 Features

### Sprint 1.1: Workbench & Projects

**Frontend:**
- [ ] Workbench Home screen
- [ ] Project list screen
- [ ] Project creation form
- [ ] Project Overview screen

**Backend:**
- [ ] Enhance project API responses with aggregated data
- [ ] Add health endpoint for project

### Sprint 1.2: Datasets

**Frontend:**
- [ ] Dataset list view
- [ ] Dataset upload with drag & drop
- [ ] Dataset preview modal
- [ ] Dataset metadata form

**Backend:**
- [ ] MinIO integration for file storage
- [ ] Dataset preview API
- [ ] File format validation

---

## 🛠️ Development Workflow

### Daily Routine
1. **Morning:**
   - Pull latest changes
   - Review GitHub issues
   - Plan day's tasks

2. **Development:**
   - Write code following strict TypeScript rules
   - Follow design system guidelines
   - Test locally

3. **End of Day:**
   - Commit changes with meaningful messages
   - Update sprint board
   - Document any blockers

### Code Review Checklist
- [ ] TypeScript strict mode compliance
- [ ] Design system adherence (DF-UI-04)
- [ ] Accessibility checks (WCAG 2.1 AA)
- [ ] No console.log in production code
- [ ] Error handling implemented
- [ ] Loading states implemented
- [ ] Empty states implemented

### Testing Strategy
1. **Unit Tests:** Jest + React Testing Library
2. **Integration Tests:** Cypress or Playwright
3. **Visual Regression:** Storybook + Chromatic
4. **Accessibility:** axe-core
5. **Performance:** Lighthouse

---

## 📊 Success Metrics

### Phase 0 Success Criteria
- [ ] React project builds without errors
- [ ] TypeScript strict mode enabled
- [ ] Design system theme working
- [ ] Login screen renders correctly
- [ ] Navigation skeleton functional

### Phase 1 Success Criteria
- [ ] User can login and logout
- [ ] User can create a project
- [ ] User can upload a dataset
- [ ] User can view dataset preview
- [ ] User can submit a sample load job
- [ ] User can see job progress in real-time
- [ ] User can approve/reject sign-offs

---

## 🚨 Blockers & Risks

### Identified Blockers
1. **Backend API Gaps** - Mitigation: Prioritize authentication and jobs API
2. **SSE/WebSocket Infrastructure** - Mitigation: Implement in Week 2 Sprint 1
3. **MinIO Setup** - Mitigation: Use local filesystem initially, migrate later

### Risk Register
| Risk | Impact | Probability | Mitigation |
|------|--------|-------------|------------|
| Auth integration delays | High | Medium | Start with mock auth, integrate later |
| SSE connection issues | Medium | Low | Fallback to polling |
| D3 learning curve | Medium | Medium | Start with simple visualizations |
| Performance issues | High | Low | Profile early, optimize incrementally |

---

## 📚 Resources & References

### Documentation
- [DF-UI-01: Vision & Principles](../DF-UI-01-Design-UI_Vision__Design_Principles.docx)
- [DF-UI-02: Information Architecture](../DF-UI-02_UI_Information_Architecture.docx)
- [DF-UI-03: Screen-by-Screen UX](../DF-UI-03_Screen-by-Screen_UX_Definitions.docx)
- [DF-UI-04: Design System](../DF-UI-04_Design_System__UI_Elements.docx)
- [DF-UI-05: Visualization Guidelines](../DF-UI-05_Visualization__D3_Guidelines.docx)
- [DF-UI-06: Roadmap](../DF-UI-06_UI_Roadmap__Phased_Delivery.docx)
- [DF-UI-07: NFRs](../DF-UI-07_Non-Functional_UI_Requirements.docx)
- [DF-UI-08: Tech Stack](../DF-UI-08_UI_Tech_Stack.docx)

### External Resources
- [React 18 Documentation](https://react.dev)
- [Material UI Documentation](https://mui.com)
- [TanStack Query](https://tanstack.com/query)
- [TanStack Table](https://tanstack.com/table)
- [D3.js Documentation](https://d3js.org)
- [ECharts Documentation](https://echarts.apache.org)

---

## ✅ Next Immediate Action

**Start here:**

1. Review this roadmap with team
2. Setup development environment (Node.js, VS Code)
3. Initialize React project following exact folder structure
4. Create first GitHub issue for authentication implementation
5. Begin backend API gap analysis
6. Schedule Sprint 0 kickoff meeting

**Questions to Answer:**
- Who will own frontend development?
- Who will own backend API implementation?
- What is the target date for Phase 0 completion?
- Which CI/CD pipeline will be used?
- How will we handle environment configurations (DEV/SIT/UAT/PROD)?

---

**Document Status:** ✅ READY FOR EXECUTION
**Last Updated:** January 3, 2026
**Version:** 1.0
