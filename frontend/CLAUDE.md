# DataForge AI — Frontend

## Stack
- React 18 + TypeScript (strict mode)
- Vite for bundling
- Axios for API calls (base instance in `src/api/api.ts`)
- React Router v6 for navigation

## Key Patterns
- **Auth**: AuthContext stores JWT, axios interceptor injects Bearer token, 401 → auto-logout
- **Project context**: AppContext holds current selected project, used across all pages
- **Async tasks**: `useAsyncTask()` hook for polling Celery task status (cleaning, validation, loads)
- **API base URL**: `http://localhost:8000/api/v1` (configurable via env)

## Pages (Build Order per E2E Golden Path)
1. LoginPage → /login
2. ProjectsPage → /projects
3. FilesPage → /files
4. CleansingPage → /cleansing (includes cleaning, OSM validation, download, results)
5. DashboardPage → /dashboard
6. UsersPage → /users
7. ProfilingPage → /profiling
8. MappingPage → /mapping
9. OraclePage → /oracle
10. GovernancePage → /governance
11. ReportsPage → /reports

## Component Conventions
- Functional components with hooks only (no class components)
- Named exports preferred
- Shared components in `src/components/`
- Page-specific components co-located with page files
