---
name: react-page
description: Create React TypeScript pages and components for DataForge AI frontend. Use when building UI pages, React components, hooks, or frontend features. Triggers on "create page", "build UI", "frontend component", "React page", "add form", "create dashboard", or "build table view".
---

# React Page Builder — DataForge AI Frontend

## Project Structure
```
frontend/
├── src/
│   ├── api/
│   │   └── api.ts              # Axios instance with auth interceptor
│   ├── components/
│   │   ├── common/             # Shared: DataGrid, ProgressBar, FileUploader
│   │   └── layout/             # Sidebar, Header, ProtectedRoute
│   ├── contexts/
│   │   ├── AuthContext.tsx      # JWT token, login/logout, user state
│   │   └── AppContext.tsx       # Current project, sidebar state
│   ├── hooks/
│   │   ├── useProjects.ts      # Project CRUD operations
│   │   ├── useFiles.ts         # File upload/list/download
│   │   └── useAsyncTask.ts     # Generic Celery task poller
│   ├── pages/
│   │   ├── LoginPage.tsx
│   │   ├── ProjectsPage.tsx
│   │   ├── FilesPage.tsx
│   │   ├── CleansingPage.tsx
│   │   └── DashboardPage.tsx
│   ├── types/
│   │   └── index.ts            # TypeScript interfaces
│   └── App.tsx                 # Routes
```

## API Client Pattern
```typescript
// src/api/api.ts
import axios from 'axios';

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1',
  headers: { 'Content-Type': 'application/json' },
});

// Auth interceptor — injects JWT from localStorage
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token');
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// 401 handler — auto-logout
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('access_token');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

export default api;
```

## Page Component Pattern
```tsx
import { useState, useEffect } from 'react';
import api from '../api/api';

interface MyEntity {
  id: string;
  name: string;
  description?: string;
  is_active: boolean;
  created_at: string;
}

interface ListResponse {
  items: MyEntity[];
  total: number;
  page: number;
  size: number;
}

export default function MyEntityPage() {
  const [items, setItems] = useState<MyEntity[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchItems();
  }, []);

  const fetchItems = async () => {
    try {
      setLoading(true);
      const { data } = await api.get<ListResponse>('/my-entities/');
      setItems(data.items);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to load');
    } finally {
      setLoading(false);
    }
  };

  if (loading) return <div className="p-6">Loading...</div>;
  if (error) return <div className="p-6 text-red-500">{error}</div>;

  return (
    <div className="p-6">
      <div className="flex justify-between items-center mb-6">
        <h1 className="text-2xl font-bold">My Entities</h1>
        <button className="btn-primary" onClick={() => setShowCreate(true)}>
          + Create
        </button>
      </div>
      {/* Table/Grid/Cards here */}
    </div>
  );
}
```

## Custom Hook Pattern (useAsyncTask)
```typescript
import { useState, useRef, useCallback } from 'react';
import api from '../api/api';

interface TaskStatus {
  task_id: string;
  status: 'PENDING' | 'STARTED' | 'PROGRESS' | 'COMPLETED' | 'FAILED';
  progress_percentage?: number;
  result?: any;
  error?: string;
}

export function useAsyncTask(statusUrl: string) {
  const [status, setStatus] = useState<TaskStatus | null>(null);
  const [isPolling, setIsPolling] = useState(false);
  const intervalRef = useRef<ReturnType<typeof setInterval>>();

  const startPolling = useCallback((taskId: string) => {
    setIsPolling(true);
    intervalRef.current = setInterval(async () => {
      try {
        const { data } = await api.get<TaskStatus>(`${statusUrl}/${taskId}`);
        setStatus(data);
        if (data.status === 'COMPLETED' || data.status === 'FAILED') {
          clearInterval(intervalRef.current);
          setIsPolling(false);
        }
      } catch {
        clearInterval(intervalRef.current);
        setIsPolling(false);
      }
    }, 5000); // Poll every 5 seconds
  }, [statusUrl]);

  const stopPolling = useCallback(() => {
    clearInterval(intervalRef.current);
    setIsPolling(false);
  }, []);

  return { status, isPolling, startPolling, stopPolling };
}
```

## Key Conventions
- Use functional components with hooks only
- TypeScript strict mode — define interfaces for all API responses
- Use Axios instance from `api/api.ts` — never raw fetch
- Current project comes from AppContext — `const { currentProject } = useApp()`
- Filter data by `project_id` from context wherever applicable
- File uploads use `multipart/form-data` with `Content-Type: undefined` (let browser set boundary)
- Async tasks (cleaning, validation, loads) use `useAsyncTask` hook with 5s polling interval
- Toast notifications for success/error feedback
- Confirmation dialogs before delete operations

## E2E Golden Path Pages (Build Order)
1. LoginPage → POST /users/login
2. ProjectsPage → CRUD /projects/
3. FilesPage → /files/upload + /files/
4. CleansingPage → /data-cleaning/ + /validations/osm/
5. DashboardPage → /reports/dashboard
