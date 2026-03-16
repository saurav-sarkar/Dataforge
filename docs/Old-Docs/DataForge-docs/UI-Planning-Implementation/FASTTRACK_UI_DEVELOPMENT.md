# DataForge AI - FAST-TRACK UI Development Plan

**Date:** January 3, 2026  
**Status:** ✅ IMMEDIATE START  
**Approach:** Build UI NOW, validate in parallel

---

## 🎯 Key Understanding

### **Backend Status:**
- ✅ **292 endpoints** ready to use
- ✅ **60 tables** with data
- ✅ **Oracle Fusion Loader** = primary loading API (REST + SOAP)
- ✅ **Oracle Loads** = generic REST-only version (both available)
- ✅ Authentication, RBAC, Issues, Decisions, Sign-offs all exist

### **Approach:**
- **Build UI immediately** against existing APIs
- **Validate endpoints in parallel** (not blocking)
- **Fix/enhance as we discover** gaps
- **Pragmatic and iterative**

---

## 🚀 WEEK 1: React Project Setup & Authentication (NOW!)

### **Day 1 (TODAY): Project Initialization**

**Morning: Create React Project**

```bash
cd C:\MyWorkspace\DataForgeAI\dataforgeAI-repos

# Create Vite + React + TypeScript project
npm create vite@latest dataforgeai-ui -- --template react-ts

cd dataforgeai-ui

# Install core dependencies
npm install

# Install UI library
npm install @mui/material @emotion/react @emotion/styled @mui/icons-material

# Install state management
npm install @tanstack/react-query @tanstack/react-query-devtools

# Install routing
npm install react-router-dom

# Install HTTP client
npm install axios

# Install form handling
npm install react-hook-form @hookform/resolvers zod

# Install date handling
npm install date-fns

# Install dev dependencies
npm install -D @types/node

# Start dev server to verify
npm run dev
```

**Afternoon: Folder Structure Setup**

```bash
# Create folder structure
mkdir -p src/features/{auth,projects,datasets,jobs,workbench}
mkdir -p src/shared/{components,hooks,utils,constants,types}
mkdir -p src/design-system/{theme,components}
mkdir -p src/api/{services,types}
mkdir -p src/routes
mkdir -p src/layouts
mkdir -p src/config
```

**Create Base Files:**

```typescript
// src/config/env.ts
export const config = {
  apiBaseUrl: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000',
  environment: import.meta.env.VITE_ENVIRONMENT || 'DEV',
};

// .env.development
VITE_API_BASE_URL=http://localhost:8000
VITE_ENVIRONMENT=DEV

// .env.production
VITE_API_BASE_URL=https://api.dataforgeai.com
VITE_ENVIRONMENT=PROD
```

**End of Day 1:** ✅ React project running, folder structure ready

---

### **Day 2: Design System Foundation**

**Create MUI Theme (DF-UI-04 compliant)**

```typescript
// src/design-system/theme/colors.ts
export const colors = {
  // Semantic status colors (from DF-UI-04)
  success: {
    main: '#2e7d32',      // APPROVED / COMPLETED / PASSED
    light: '#4caf50',
    dark: '#1b5e20',
  },
  warning: {
    main: '#ed6c02',      // WARNING / PARTIAL / IN_PROGRESS
    light: '#ff9800',
    dark: '#e65100',
  },
  error: {
    main: '#d32f2f',      // BLOCKED / FAILED / REJECTED
    light: '#f44336',
    dark: '#c62828',
  },
  info: {
    main: '#0288d1',      // PENDING / IN_REVIEW
    light: '#03a9f4',
    dark: '#01579b',
  },
  neutral: {
    main: '#757575',      // INACTIVE / NOT_APPLICABLE
    light: '#9e9e9e',
    dark: '#616161',
  },
  // Environment colors
  environment: {
    DEV: '#2e7d32',
    SIT: '#ed6c02',
    UAT: '#0288d1',
    PROD: '#d32f2f',
  },
};

// src/design-system/theme/theme.ts
import { createTheme } from '@mui/material/styles';
import { colors } from './colors';

export const theme = createTheme({
  palette: {
    primary: {
      main: '#1976d2',
    },
    success: colors.success,
    warning: colors.warning,
    error: colors.error,
    info: colors.info,
  },
  typography: {
    fontFamily: 'Inter, system-ui, -apple-system, sans-serif',
    h1: { fontSize: '2rem', fontWeight: 600 },
    h2: { fontSize: '1.5rem', fontWeight: 600 },
    h3: { fontSize: '1.25rem', fontWeight: 600 },
    h4: { fontSize: '1.125rem', fontWeight: 600 },
    body1: { fontSize: '1rem' },
    body2: { fontSize: '0.875rem' },
  },
  spacing: 8, // 8px base unit
});

// src/App.tsx
import { ThemeProvider } from '@mui/material/styles';
import CssBaseline from '@mui/material/CssBaseline';
import { theme } from './design-system/theme/theme';

function App() {
  return (
    <ThemeProvider theme={theme}>
      <CssBaseline />
      <div>DataForge AI</div>
    </ThemeProvider>
  );
}

export default App;
```

**Create Environment Banner Component**

```typescript
// src/shared/components/EnvironmentBanner/EnvironmentBanner.tsx
import { Box, Typography } from '@mui/material';
import { colors } from '@/design-system/theme/colors';
import { config } from '@/config/env';

export const EnvironmentBanner = () => {
  const env = config.environment as 'DEV' | 'SIT' | 'UAT' | 'PROD';
  const bgColor = colors.environment[env];

  return (
    <Box
      sx={{
        backgroundColor: bgColor,
        color: 'white',
        py: 0.5,
        px: 2,
        textAlign: 'center',
      }}
    >
      <Typography variant="caption" fontWeight="bold">
        Environment: {env}
      </Typography>
    </Box>
  );
};
```

**End of Day 2:** ✅ Design system theme working, environment banner ready

---

### **Day 3: API Client & Authentication**

**Setup Axios Client with Interceptors**

```typescript
// src/api/client.ts
import axios, { AxiosError, InternalAxiosRequestConfig } from 'axios';
import { config } from '@/config/env';

export const apiClient = axios.create({
  baseURL: config.apiBaseUrl,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor - add auth token
apiClient.interceptors.request.use(
  (config: InternalAxiosRequestConfig) => {
    const token = localStorage.getItem('access_token');
    if (token && config.headers) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Response interceptor - handle errors
apiClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    if (error.response?.status === 401) {
      // Token expired - clear and redirect to login
      localStorage.removeItem('access_token');
      localStorage.removeItem('refresh_token');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

// src/api/types/auth.types.ts
export interface LoginRequest {
  username: string;
  password: string;
}

export interface LoginResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  user: {
    id: string;
    username: string;
    email: string;
    full_name: string;
    roles: string[];
    permissions: string[];
  };
}

export interface User {
  id: string;
  username: string;
  email: string;
  full_name: string;
  roles: string[];
  permissions: string[];
}

// src/api/services/auth.service.ts
import { apiClient } from '../client';
import { LoginRequest, LoginResponse, User } from '../types/auth.types';

export const authService = {
  login: async (credentials: LoginRequest): Promise<LoginResponse> => {
    const { data } = await apiClient.post<LoginResponse>(
      '/api/v1/users/login',
      credentials
    );
    
    // Store tokens
    localStorage.setItem('access_token', data.access_token);
    localStorage.setItem('refresh_token', data.refresh_token);
    
    return data;
  },

  logout: async (): Promise<void> => {
    try {
      await apiClient.post('/api/v1/users/logout');
    } finally {
      localStorage.removeItem('access_token');
      localStorage.removeItem('refresh_token');
    }
  },

  getCurrentUser: async (): Promise<User> => {
    const { data } = await apiClient.get<User>('/api/v1/users/me');
    return data;
  },

  isAuthenticated: (): boolean => {
    return !!localStorage.getItem('access_token');
  },
};
```

**Setup TanStack Query**

```typescript
// src/main.tsx
import React from 'react';
import ReactDOM from 'react-dom/client';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ReactQueryDevtools } from '@tanstack/react-query-devtools';
import App from './App';
import './index.css';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: 1,
      staleTime: 5 * 60 * 1000, // 5 minutes
    },
  },
});

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <QueryClientProvider client={queryClient}>
      <App />
      <ReactQueryDevtools initialIsOpen={false} />
    </QueryClientProvider>
  </React.StrictMode>
);
```

**End of Day 3:** ✅ API client ready, auth service working

---

### **Day 4-5: Login Screen & Routing**

**Login Screen (DF-UI-03 compliant)**

```typescript
// src/features/auth/components/LoginForm.tsx
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Box,
  Button,
  TextField,
  Typography,
  Alert,
  Paper,
} from '@mui/material';
import { useMutation } from '@tanstack/react-query';
import { authService } from '@/api/services/auth.service';

export const LoginForm = () => {
  const navigate = useNavigate();
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');

  const loginMutation = useMutation({
    mutationFn: authService.login,
    onSuccess: () => {
      navigate('/workbench');
    },
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    loginMutation.mutate({ username, password });
  };

  return (
    <Box
      component="form"
      onSubmit={handleSubmit}
      sx={{
        display: 'flex',
        flexDirection: 'column',
        gap: 2,
        width: '100%',
        maxWidth: 400,
      }}
    >
      {loginMutation.isError && (
        <Alert severity="error">
          Invalid credentials. Please try again.
        </Alert>
      )}

      <TextField
        label="Username"
        value={username}
        onChange={(e) => setUsername(e.target.value)}
        required
        autoFocus
        disabled={loginMutation.isPending}
      />

      <TextField
        label="Password"
        type="password"
        value={password}
        onChange={(e) => setPassword(e.target.value)}
        required
        disabled={loginMutation.isPending}
      />

      <Button
        type="submit"
        variant="contained"
        size="large"
        disabled={loginMutation.isPending}
      >
        {loginMutation.isPending ? 'Logging in...' : 'Login'}
      </Button>
    </Box>
  );
};

// src/features/auth/pages/LoginPage.tsx
import { Box, Typography, Paper } from '@mui/material';
import { LoginForm } from '../components/LoginForm';

export const LoginPage = () => {
  return (
    <Box
      sx={{
        minHeight: '100vh',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        bgcolor: 'grey.100',
      }}
    >
      <Box
        sx={{
          display: 'flex',
          width: '100%',
          maxWidth: 1200,
          boxShadow: 3,
        }}
      >
        {/* Left 2/3 - Product Info */}
        <Box
          sx={{
            flex: 2,
            bgcolor: 'primary.main',
            color: 'white',
            p: 6,
            display: 'flex',
            flexDirection: 'column',
            justifyContent: 'center',
          }}
        >
          <Typography variant="h2" gutterBottom fontWeight="bold">
            DataForge AI™
          </Typography>
          <Typography variant="h5" paragraph>
            Intelligent Data Conversion & Governance Workbench
          </Typography>
          <Box component="ul" sx={{ pl: 2 }}>
            <Typography component="li" variant="body1" paragraph>
              Governed Data Conversion
            </Typography>
            <Typography component="li" variant="body1" paragraph>
              Audit-Ready Migration
            </Typography>
            <Typography component="li" variant="body1">
              AI-Assisted Assurance
            </Typography>
          </Box>
        </Box>

        {/* Right 1/3 - Login Form */}
        <Paper
          sx={{
            flex: 1,
            p: 6,
            display: 'flex',
            flexDirection: 'column',
            justifyContent: 'center',
            alignItems: 'center',
          }}
        >
          <Typography variant="h4" gutterBottom>
            Sign In
          </Typography>
          <LoginForm />
        </Paper>
      </Box>
    </Box>
  );
};
```

**Setup Routing**

```typescript
// src/routes/ProtectedRoute.tsx
import { Navigate } from 'react-router-dom';
import { authService } from '@/api/services/auth.service';

interface ProtectedRouteProps {
  children: React.ReactNode;
}

export const ProtectedRoute = ({ children }: ProtectedRouteProps) => {
  if (!authService.isAuthenticated()) {
    return <Navigate to="/login" replace />;
  }

  return <>{children}</>;
};

// src/routes/index.tsx
import { createBrowserRouter } from 'react-router-dom';
import { LoginPage } from '@/features/auth/pages/LoginPage';
import { WorkbenchPage } from '@/features/workbench/pages/WorkbenchPage';
import { ProtectedRoute } from './ProtectedRoute';

export const router = createBrowserRouter([
  {
    path: '/login',
    element: <LoginPage />,
  },
  {
    path: '/workbench',
    element: (
      <ProtectedRoute>
        <WorkbenchPage />
      </ProtectedRoute>
    ),
  },
  {
    path: '/',
    element: <Navigate to="/workbench" replace />,
  },
]);

// src/App.tsx
import { ThemeProvider } from '@mui/material/styles';
import CssBaseline from '@mui/material/CssBaseline';
import { RouterProvider } from 'react-router-dom';
import { theme } from './design-system/theme/theme';
import { router } from './routes';

function App() {
  return (
    <ThemeProvider theme={theme}>
      <CssBaseline />
      <RouterProvider router={router} />
    </ThemeProvider>
  );
}

export default App;
```

**Temporary Workbench Page**

```typescript
// src/features/workbench/pages/WorkbenchPage.tsx
import { Box, Typography, Button } from '@mui/material';
import { useNavigate } from 'react-router-dom';
import { authService } from '@/api/services/auth.service';
import { EnvironmentBanner } from '@/shared/components/EnvironmentBanner/EnvironmentBanner';

export const WorkbenchPage = () => {
  const navigate = useNavigate();

  const handleLogout = async () => {
    await authService.logout();
    navigate('/login');
  };

  return (
    <Box>
      <EnvironmentBanner />
      <Box sx={{ p: 4 }}>
        <Typography variant="h3" gutterBottom>
          DataForge AI Workbench
        </Typography>
        <Typography variant="body1" paragraph>
          Welcome! You're successfully authenticated.
        </Typography>
        <Button variant="contained" onClick={handleLogout}>
          Logout
        </Button>
      </Box>
    </Box>
  );
};
```

**End of Week 1:** ✅ Login working, authentication flow complete, routing functional

---

## 🚀 WEEK 2: Core Layouts & First Screens

### **Day 6-7: Main Layout & Navigation**

**Create Main Layout**

```typescript
// src/layouts/MainLayout.tsx
import { useState } from 'react';
import {
  Box,
  AppBar,
  Toolbar,
  Typography,
  IconButton,
  Drawer,
  List,
  ListItem,
  ListItemButton,
  ListItemIcon,
  ListItemText,
  Avatar,
  Menu,
  MenuItem,
} from '@mui/material';
import {
  Menu as MenuIcon,
  Dashboard,
  Folder,
  PlayArrow,
  Assessment,
  AdminPanelSettings,
  AccountCircle,
} from '@mui/icons-material';
import { useNavigate } from 'react-router-dom';
import { EnvironmentBanner } from '@/shared/components/EnvironmentBanner/EnvironmentBanner';
import { authService } from '@/api/services/auth.service';

const drawerWidth = 240;

const navigationItems = [
  { text: 'Workbench', icon: <Dashboard />, path: '/workbench' },
  { text: 'Projects', icon: <Folder />, path: '/projects' },
  { text: 'Jobs', icon: <PlayArrow />, path: '/jobs' },
  { text: 'Reports', icon: <Assessment />, path: '/reports' },
  { text: 'Admin', icon: <AdminPanelSettings />, path: '/admin' },
];

export const MainLayout = ({ children }: { children: React.ReactNode }) => {
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [anchorEl, setAnchorEl] = useState<null | HTMLElement>(null);

  const handleDrawerToggle = () => {
    setMobileOpen(!mobileOpen);
  };

  const handleProfileMenuOpen = (event: React.MouseEvent<HTMLElement>) => {
    setAnchorEl(event.currentTarget);
  };

  const handleProfileMenuClose = () => {
    setAnchorEl(null);
  };

  const handleLogout = async () => {
    await authService.logout();
    navigate('/login');
  };

  const drawer = (
    <Box>
      <Toolbar>
        <Typography variant="h6" noWrap>
          DataForge AI
        </Typography>
      </Toolbar>
      <List>
        {navigationItems.map((item) => (
          <ListItem key={item.text} disablePadding>
            <ListItemButton onClick={() => navigate(item.path)}>
              <ListItemIcon>{item.icon}</ListItemIcon>
              <ListItemText primary={item.text} />
            </ListItemButton>
          </ListItem>
        ))}
      </List>
    </Box>
  );

  return (
    <Box sx={{ display: 'flex' }}>
      <AppBar
        position="fixed"
        sx={{ zIndex: (theme) => theme.zIndex.drawer + 1 }}
      >
        <EnvironmentBanner />
        <Toolbar>
          <IconButton
            color="inherit"
            edge="start"
            onClick={handleDrawerToggle}
            sx={{ mr: 2, display: { sm: 'none' } }}
          >
            <MenuIcon />
          </IconButton>
          <Typography variant="h6" noWrap sx={{ flexGrow: 1 }}>
            DataForge AI™
          </Typography>
          <IconButton color="inherit" onClick={handleProfileMenuOpen}>
            <AccountCircle />
          </IconButton>
          <Menu
            anchorEl={anchorEl}
            open={Boolean(anchorEl)}
            onClose={handleProfileMenuClose}
          >
            <MenuItem onClick={handleProfileMenuClose}>Profile</MenuItem>
            <MenuItem onClick={handleLogout}>Logout</MenuItem>
          </Menu>
        </Toolbar>
      </AppBar>

      <Drawer
        variant="temporary"
        open={mobileOpen}
        onClose={handleDrawerToggle}
        sx={{
          display: { xs: 'block', sm: 'none' },
          '& .MuiDrawer-paper': { width: drawerWidth },
        }}
      >
        {drawer}
      </Drawer>

      <Drawer
        variant="permanent"
        sx={{
          display: { xs: 'none', sm: 'block' },
          '& .MuiDrawer-paper': { width: drawerWidth, boxSizing: 'border-box' },
        }}
      >
        {drawer}
      </Drawer>

      <Box component="main" sx={{ flexGrow: 1, p: 3 }}>
        <Toolbar /> {/* Spacer for AppBar */}
        <Box sx={{ mt: 1 }}> {/* Spacer for EnvironmentBanner */}
          {children}
        </Box>
      </Box>
    </Box>
  );
};
```

**End of Day 7:** ✅ Main layout with navigation working

---

### **Day 8-10: Projects List Screen**

**Projects Service**

```typescript
// src/api/types/project.types.ts
export interface Project {
  id: string;
  name: string;
  description: string | null;
  environment: 'DEV' | 'SIT' | 'UAT' | 'PROD';
  status: 'DRAFT' | 'ACTIVE' | 'COMPLETED' | 'ARCHIVED';
  operating_company_id: string;
  operating_company_name: string;
  wave_count: number;
  dataset_count: number;
  issue_count: number;
  pending_sign_offs: number;
  created_at: string;
  updated_at: string;
}

export interface ProjectsResponse {
  items: Project[];
  total: number;
  page: number;
  size: number;
  pages: number;
}

// src/api/services/projects.service.ts
import { apiClient } from '../client';
import { Project, ProjectsResponse } from '../types/project.types';

export const projectsService = {
  getProjects: async (params?: {
    page?: number;
    size?: number;
    status?: string;
    environment?: string;
  }): Promise<ProjectsResponse> => {
    const { data } = await apiClient.get<ProjectsResponse>(
      '/api/v1/projects',
      { params }
    );
    return data;
  },

  getProject: async (projectId: string): Promise<Project> => {
    const { data } = await apiClient.get<Project>(
      `/api/v1/projects/${projectId}`
    );
    return data;
  },
};
```

**Projects List Screen**

```typescript
// src/features/projects/pages/ProjectsListPage.tsx
import { useState } from 'react';
import {
  Box,
  Typography,
  Button,
  Paper,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Chip,
  CircularProgress,
} from '@mui/material';
import { Add } from '@mui/icons-material';
import { useQuery } from '@tanstack/react-query';
import { projectsService } from '@/api/services/projects.service';
import { MainLayout } from '@/layouts/MainLayout';

export const ProjectsListPage = () => {
  const [page, setPage] = useState(1);
  const [size, setSize] = useState(20);

  const { data, isLoading, isError } = useQuery({
    queryKey: ['projects', page, size],
    queryFn: () => projectsService.getProjects({ page, size }),
  });

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'ACTIVE':
        return 'success';
      case 'COMPLETED':
        return 'info';
      case 'DRAFT':
        return 'warning';
      case 'ARCHIVED':
        return 'default';
      default:
        return 'default';
    }
  };

  return (
    <MainLayout>
      <Box>
        <Box
          sx={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            mb: 3,
          }}
        >
          <Typography variant="h4">Projects</Typography>
          <Button variant="contained" startIcon={<Add />}>
            New Project
          </Button>
        </Box>

        {isLoading && (
          <Box sx={{ display: 'flex', justifyContent: 'center', py: 8 }}>
            <CircularProgress />
          </Box>
        )}

        {isError && (
          <Typography color="error">
            Error loading projects. Please try again.
          </Typography>
        )}

        {data && (
          <TableContainer component={Paper}>
            <Table>
              <TableHead>
                <TableRow>
                  <TableCell>Name</TableCell>
                  <TableCell>Environment</TableCell>
                  <TableCell>Status</TableCell>
                  <TableCell align="right">Waves</TableCell>
                  <TableCell align="right">Datasets</TableCell>
                  <TableCell align="right">Issues</TableCell>
                  <TableCell align="right">Pending Sign-offs</TableCell>
                  <TableCell>Created</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {data.items.map((project) => (
                  <TableRow
                    key={project.id}
                    hover
                    sx={{ cursor: 'pointer' }}
                  >
                    <TableCell>
                      <Typography variant="body2" fontWeight="medium">
                        {project.name}
                      </Typography>
                      {project.description && (
                        <Typography variant="caption" color="text.secondary">
                          {project.description}
                        </Typography>
                      )}
                    </TableCell>
                    <TableCell>
                      <Chip label={project.environment} size="small" />
                    </TableCell>
                    <TableCell>
                      <Chip
                        label={project.status}
                        size="small"
                        color={getStatusColor(project.status)}
                      />
                    </TableCell>
                    <TableCell align="right">{project.wave_count}</TableCell>
                    <TableCell align="right">{project.dataset_count}</TableCell>
                    <TableCell align="right">{project.issue_count}</TableCell>
                    <TableCell align="right">
                      {project.pending_sign_offs}
                    </TableCell>
                    <TableCell>
                      {new Date(project.created_at).toLocaleDateString()}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
        )}

        {data && (
          <Box sx={{ mt: 2, display: 'flex', justifyContent: 'space-between' }}>
            <Typography variant="body2" color="text.secondary">
              Showing {data.items.length} of {data.total} projects
            </Typography>
          </Box>
        )}
      </Box>
    </MainLayout>
  );
};
```

**Update Routes**

```typescript
// src/routes/index.tsx - add projects route
{
  path: '/projects',
  element: (
    <ProtectedRoute>
      <ProjectsListPage />
    </ProtectedRoute>
  ),
}
```

**End of Week 2:** ✅ Projects list screen working with real API data

---

## 📅 WEEK 3-4: Rapid Screen Development

Continue building screens following the same pattern:
- Week 3: Workbench Home, Project Overview, Datasets
- Week 4: Jobs (Oracle Fusion Loader), Sign-offs, Issues

---

## 🔧 Package.json Final Configuration

```json
{
  "name": "dataforgeai-ui",
  "private": true,
  "version": "0.1.0",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "tsc && vite build",
    "preview": "vite preview",
    "lint": "eslint . --ext ts,tsx --report-unused-disable-directives --max-warnings 0"
  },
  "dependencies": {
    "@emotion/react": "^11.11.1",
    "@emotion/styled": "^11.11.0",
    "@hookform/resolvers": "^3.3.2",
    "@mui/icons-material": "^5.14.19",
    "@mui/material": "^5.14.19",
    "@tanstack/react-query": "^5.8.4",
    "@tanstack/react-query-devtools": "^5.8.4",
    "axios": "^1.6.2",
    "date-fns": "^2.30.0",
    "react": "^18.2.0",
    "react-dom": "^18.2.0",
    "react-hook-form": "^7.48.2",
    "react-router-dom": "^6.20.0",
    "zod": "^3.22.4"
  },
  "devDependencies": {
    "@types/node": "^20.10.4",
    "@types/react": "^18.2.42",
    "@types/react-dom": "^18.2.17",
    "@typescript-eslint/eslint-plugin": "^6.13.1",
    "@typescript-eslint/parser": "^6.13.1",
    "@vitejs/plugin-react": "^4.2.0",
    "eslint": "^8.54.0",
    "eslint-plugin-react-hooks": "^4.6.0",
    "eslint-plugin-react-refresh": "^0.4.4",
    "typescript": "^5.3.2",
    "vite": "^5.0.4"
  }
}
```

---

## ⏱️ Timeline Summary

| Week | Focus | Deliverables |
|------|-------|--------------|
| **Week 1** | Auth & Foundation | Login working, routing, design system |
| **Week 2** | Core Screens | Projects list, main layout |
| **Week 3** | More Screens | Workbench, datasets, jobs |
| **Week 4** | Governance | Sign-offs, issues, decisions |

---

## 🎯 Parallel Activities (Not Blocking UI)

### **Backend Team:**
- Validate all 292 endpoints
- Document actual response formats
- Add SSE for Oracle Fusion Loader job progress
- Add WebSocket for job logs
- Enhance any aggregation APIs

### **Documentation Team:**
- Update api_ui_contracts.md with actual endpoints
- Map all 292 endpoints to UI screens
- Document integration patterns

### **Your Focus:**
- **Build UI fast**
- **Integrate with existing APIs**
- **Fix/enhance as needed**

---

## ✅ Success Criteria

**Week 1 Done When:**
- [ ] React project running
- [ ] Login screen working with REAL backend
- [ ] Can authenticate and see workbench
- [ ] Environment banner showing

**Week 2 Done When:**
- [ ] Main layout with navigation working
- [ ] Projects list showing REAL data
- [ ] Can navigate between screens
- [ ] Design system applied

**Week 4 Done When:**
- [ ] 5+ core screens functional
- [ ] All using REAL backend APIs
- [ ] Basic CRUD operations working
- [ ] Ready for iterative enhancement

---

**Status:** ✅ START NOW  
**Next Action:** Run the Day 1 commands and create React project!

