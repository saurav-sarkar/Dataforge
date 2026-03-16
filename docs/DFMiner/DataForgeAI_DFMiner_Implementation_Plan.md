# DFMiner — Unearth Your Fusion Data

## DataForgeAI — Complete Implementation & Feature Plan

**Version:** 4.0
**Date:** February 26, 2026
**Author:** DataForgeAI Product Team
**Status:** Phases 1-2 Complete — Phase 3 Ready to Start
**Architecture:** Single Container within DataForgeAI Shared Infrastructure

---

## Branding Reference

| Element | Value |
|---|---|
| **Full Name** | DataForge Miner |
| **Short Name** | DFMiner |
| **Tagline** | Unearth Your Fusion Data |
| **Sidebar Label** | ⛏️ DFMiner |
| **Container** | `df-dasm-dfminer` (API), `df-dasm-dfminer-worker` (Celery) |
| **API Route** | `/api/dfminer/*` (port 8001) |
| **DB Tables** | `dfminer_*` prefix in `public` schema (Platform DB) |
| **Redis Prefix** | `dfm:` (cache: DB 5, Celery broker: DB 3, Celery backend: DB 4) |
| **Celery Queue** | `dfminer` (separate from DASM queues) |
| **CSS Theme Class** | `.dfminer-*` |
| **Permissions Prefix** | `dfminer:*` |

---

## Table of Contents

1. Executive Summary
2. Architecture — Shared Infrastructure Model
3. DataForgeAI Platform Docker Compose
4. DFMiner Container Specification
5. UI Integration — Left Sidebar Under Tools
6. Shared Database Schema
7. Inter-Module Communication
8. BI Publisher API Integration
9. Feature Specification — All Modules
10. REST API Design
11. Migration Query Templates
12. Security Architecture
13. Implementation Phases & Timeline
14. Performance Requirements
15. Resource & Budget Estimates
16. Risk Register
17. Success Metrics & Go-To-Market
18. Appendix — Fusion Schema Reference

---

## 1. Executive Summary

### 1.1 Vision

**DFMiner** is the DataForgeAI platform's built-in Oracle Fusion Cloud query tool. Deployed as a single Docker container within DataForgeAI's shared infrastructure, DFMiner enables consultants, developers, and data analysts to write and execute SQL queries directly against Oracle Fusion Cloud Applications (ERP, HCM, SCM) using only their application credentials — no SQL*Net, no separate database tools, no context-switching.

> **DFMiner — Unearth Your Fusion Data**
>
> Just as a miner extracts valuable resources from deep within the earth, DFMiner extracts valuable data from deep within Oracle Fusion Cloud — surfacing insights that drive successful migrations.

### 1.2 Shared Infrastructure Principle

DFMiner creates **zero new infrastructure**. It connects to everything DataForgeAI already runs:

| Shared Service | How DFMiner Uses It |
|---|---|
| PostgreSQL | `dfminer_` table prefix in `public` schema (Platform DB) |
| Redis | Cache: DB 5 (`dfm:` prefix), Celery broker: DB 3, Celery backend: DB 4 |
| Celery | Own worker (`dfminer_worker`), own queue (`dfminer`), shared Redis |
| Nginx | Proxy `/api/dfminer/` → `dfminer:8001` (existing frontend nginx.conf) |
| JWT Auth | Same JWT secret, same tokens — zero re-authentication |
| MinIO | DFMiner exports → `dataforge-files/dfminer-exports/` bucket path |
| Logging | Same log pipeline, container label `service=dfminer` |
| Monitoring | Same Prometheus/Grafana, own dashboard panel |
| Docker Network | Same `dataforgeai-network` |

### 1.3 What Stays Separate (and Why)

Only the **application container** (`dataforgeai-dfminer`) is separate:

| Separate | Reason |
|---|---|
| Application code & Docker image | Deploy/update DFMiner independently of DASM API |
| Celery worker container (`df-dasm-dfminer-worker`) | Separate container for async query execution |
| BI Publisher API adapter | Oracle-specific BIP SOAP/REST logic isolated from DASM |
| Frontend pages (`frontend/src/pages/dfminer/`) | DFMiner UI as native React pages in existing app |

### 1.4 Benefits

- **$0 incremental infrastructure** — no new servers, databases, or caches
- **Unified operations** — one PostgreSQL, one Redis, one RabbitMQ to manage
- **Seamless auth** — user clicks DFMiner in sidebar, already authenticated
- **Data locality** — query results in same DB as matching/recon, enabling direct JOINs
- **Single docker-compose** — `docker compose up` starts everything including DFMiner
- **Unified monitoring** — all containers in one Grafana dashboard

### 1.5 Competitive Differentiation

DFMiner competes with third-party Oracle SaaS query tools by offering unique advantages:

| Feature | Third-Party Tools | **DFMiner** |
|---|---|---|
| SQL via BI Publisher | ✅ | ✅ |
| REST API Fallback (no BIP setup required) | ❌ | ✅ |
| Automated BIP Provisioning | ❌ | ✅ |
| Schema Browser & Auto-Complete | ✅ | ✅ |
| Export to Excel/CSV/JSON | ✅ | ✅ |
| SSO Support | ✅ | ✅ (planned) |
| Cloud-Native / Dockerized | ❌ | ✅ |
| Shared Platform Infrastructure | ❌ | ✅ |
| Embedded in Migration Platform | ❌ | ✅ |
| Migration Query Templates (45+) | ❌ | ✅ |
| Direct Feed to Matching Engine | ❌ | ✅ |
| AI-Assisted SQL | Varies | ✅ (planned) |
| Audit Logging (enterprise compliance) | Varies | ✅ |
| Pricing | $545+/yr per tool | **Bundled with DataForgeAI** |

**DFMiner's unique advantages:**
- **Zero-setup mode**: REST API fallback works immediately — no BIP report deployment required
- **One-click BIP setup**: Auto-provisions the BI Publisher report via SOAP CatalogService API
- **Migration-first**: 45+ pre-built templates for Oracle Fusion ERP/HCM/SCM modules
- **Platform integration**: Results flow directly into DataForgeAI matching & reconciliation
- **Enterprise audit trail**: Every query, export, and connection action logged

---

## 1.6 Architectural Decisions — Adapted for DataForgeAI

> **Added:** February 24, 2026
> **Context:** The original spec was written technology-agnostic. After analyzing the existing DataForgeAI codebase, these decisions adapt DFMiner to fit the established patterns.

| # | Decision Area | Original Spec | Actual Implementation | Rationale |
|---|---------------|---------------|----------------------|-----------|
| 1 | **Backend** | Node.js/Fastify or Python/FastAPI | **Python/FastAPI** | Matches existing stack. Reuse patterns, encryption, auth. |
| 2 | **Container** | Separate container | **Separate container** (`dfminer/` at repo root) | Self-contained. Own Dockerfile, own `main.py`, own port (8001). |
| 3 | **Database** | `dfminer` schema in shared DB | **Platform DB, `public` schema, `dfminer_` table prefix** | Simpler — no schema management overhead. |
| 4 | **Migrations** | Raw SQL files (`001_create_schema.sql`) | **Own Alembic** (`dfminer/alembic.ini`, `version_table=dfminer_alembic_version`) | Self-contained. No conflicts with main migration chain (currently at 0052). |
| 5 | **Frontend** | Separate React app + iframe/Module Federation | **Pages in existing React frontend** (`frontend/src/pages/dfminer/`) | Existing app uses Vite (not Webpack), so Module Federation is complex. Direct pages give best UX. |
| 6 | **Task Queue** | BullMQ on Redis | **Celery on existing Redis broker** (Phase 3) | Platform already runs Celery + Redis. DFMiner gets own queue `dfminer`. |
| 7 | **Message Queue** | RabbitMQ | **Celery tasks** (Phase 3) | No RabbitMQ in stack. Celery handles async communication. |
| 8 | **SQL Editor** | Monaco Editor | **Monaco Editor** (`@monaco-editor/react`) | New frontend dependency to install. |
| 9 | **Data Grid** | AG-Grid Enterprise | **AG-Grid Community** (already installed) | Enterprise not in frontend deps. Community covers basic needs. |
| 10 | **Encryption** | AES-256-GCM | **Fernet** (existing `oracle_encryption_utils.py` pattern) | Reuse proven encryption. Same keys. |
| 11 | **Auth** | Shared JWT | **Shared JWT** (copy `auth.py` decode logic) | Same `SECRET_KEY`, same HS256 algorithm. |
| 12 | **Redis Cache** | `dfm:*` prefix keys | **Redis DB 5** (`dfm:schema:*` keys, Phase 3) | In-memory cache built in Phase 2. Redis migration in Phase 3 for multi-user support. |
| 13 | **Sidebar** | "Tools" section with Pickaxe icon | **New "Tools" section** in existing `Sidebar.tsx` | Between "Collaboration" and "Intelligence" sections. |
| 14 | **Reverse Proxy** | Traefik | **Nginx + Vite proxy** (existing pattern) | Traefik not in stack. Nginx already serves frontend. |

### Key Files Reused (Copy + Adapt)

| Source File | Copied To | Adaptations |
|-------------|-----------|-------------|
| `services/oracle_encryption_utils.py` | `dfminer/src/core/encryption.py` | Renamed class to `EncryptionUtils` |
| `api/dependencies/auth.py` (JWT decode) | `dfminer/src/core/auth.py` | Same JWT decode, same `get_current_user_id` |
| `src/models/base.py` (Base, mixins) | `dfminer/src/models/base.py` | Independent copy for decoupling |
| `services/oracle_http_client.py` (retry logic) | `dfminer/src/services/bip_adapter.py` | Adapted for BIP SOAP/REST calls |
| `frontend/src/lib/project-api.ts` (`request<T>()`) | `frontend/src/lib/dfminer-api.ts` | Same fetch wrapper, different base path |

### DFMiner Directory Structure

```
df-DASM/
├── dfminer/                           # Self-contained DFMiner backend
│   ├── Dockerfile                     # FROM dasm-base:latest
│   ├── entrypoint.sh                  # Wait DB → run migrations → start uvicorn
│   ├── requirements.txt               # Extra deps beyond base
│   ├── alembic.ini                    # version_table = dfminer_alembic_version
│   ├── main.py                        # FastAPI app (port 8001)
│   ├── src/
│   │   ├── core/                      # Config, DB, encryption, auth
│   │   ├── models/                    # SQLAlchemy models (dfminer_ prefix)
│   │   ├── schemas/                   # Pydantic request/response schemas
│   │   ├── services/                  # BIP adapter, connection, query services
│   │   └── api/                       # FastAPI routers + endpoints
│   ├── migrations/versions/           # Alembic migrations
│   └── tests/                         # pytest tests
├── frontend/src/pages/dfminer/        # DFMiner UI (in existing frontend)
├── frontend/src/lib/dfminer-api.ts    # API client
└── frontend/src/lib/dfminer-types.ts  # TypeScript types
```

---

## 2. Architecture — Shared Infrastructure Model

### 2.1 Platform Container Layout

```
┌──────────────────────────────────────────────────────────────────────────┐
│                                                                          │
│              DataForgeAI Platform  (single docker-compose.yml)            │
│                                                                          │
│  ╔═══════════════════════════════════════════════════════════════════╗    │
│  ║                   SHARED INFRASTRUCTURE LAYER                    ║    │
│  ║                                                                   ║    │
│  ║  ┌────────────┐ ┌──────────┐ ┌───────────┐ ┌──────────────────┐  ║    │
│  ║  │ PostgreSQL │ │  Redis   │ │ RabbitMQ  │ │    Traefik       │  ║    │
│  ║  │            │ │          │ │           │ │  Reverse Proxy   │  ║    │
│  ║  │ Database:  │ │ Prefixes:│ │ Exchanges:│ │                  │  ║    │
│  ║  │ dataforgeai│ │ core:*   │ │ core.*    │ │  /           →core║  ║    │
│  ║  │            │ │ dfm:*    │ │ dfminer.* │ │  /api        →core║  ║    │
│  ║  │ Schemas:   │ │          │ │           │ │  /api/dfminer→dfm ║  ║    │
│  ║  │ • public   │ │          │ │           │ │  /tools/dfm  →dfm ║  ║    │
│  ║  │ • dfminer  │ │          │ │           │ │                  │  ║    │
│  ║  └─────┬──────┘ └────┬─────┘ └─────┬─────┘ └────────┬─────────┘  ║    │
│  ║        │              │             │                │            ║    │
│  ╚════════╪══════════════╪═════════════╪════════════════╪════════════╝    │
│           │              │             │                │                 │
│    ┌──────┴──────────────┴─────────────┴────────────────┴──────┐         │
│    │              dataforgeai-network (shared Docker network)   │         │
│    └──────┬──────────────────────────────────────┬─────────────┘         │
│           │                                      │                       │
│  ┌────────┴─────────────────┐  ┌─────────────────┴────────────────────┐  │
│  │                          │  │                                      │  │
│  │  dataforgeai-core        │  │  dataforgeai-dfminer                 │  │
│  │  (existing container)    │  │  (NEW — app code only)               │  │
│  │                          │  │                                      │  │
│  │  ┌────────────────────┐  │  │  ┌────────────┐  ┌───────────────┐  │  │
│  │  │ React Frontend     │  │  │  │ Nginx      │  │ Backend API   │  │  │
│  │  │ (Shell + Sidebar)  │  │  │  │ (serves    │  │ (Fastify /    │  │  │
│  │  │                    │  │  │  │  frontend   │  │  FastAPI)     │  │  │
│  │  │ 🔧 Tools ▼         │  │  │  │  assets +  │  │               │  │  │
│  │  │  ⛏️ DFMiner  ──────┼──┼──┼─►│  proxies   │  │ • BIP Adapter │  │  │
│  │  │  📦 Data Loader    │  │  │  │  API)      │  │ • Query Exec  │  │  │
│  │  │  🔄 ConvertRite    │  │  │  └────────────┘  │ • Schema Svc  │  │  │
│  │  │                    │  │  │                   │ • Export Svc   │  │  │
│  │  ├────────────────────┤  │  │                   │ • Template Svc │  │  │
│  │  │ Core Backend       │  │  │                   └───────┬───────┘  │  │
│  │  │                    │  │  │                           │          │  │
│  │  │ • Auth / Users     │  │  │  ┌───────────────────────┴───────┐  │  │
│  │  │ • Projects / BUs   │  │  │  │ Background Worker (BullMQ)   │  │  │
│  │  │ • Matching Engine  │  │  │  │ (child process in container)  │  │  │
│  │  │ • Recon Engine     │  │  │  │                               │  │  │
│  │  │ • Dashboard        │  │  │  │ • Long-running queries        │  │  │
│  │  └────────────────────┘  │  │  │ • Schema cache refresh        │  │  │
│  │                          │  │  │ • Scheduled exports            │  │  │
│  └──────────────────────────┘  │  └───────────────────────────────┘  │  │
│                                │                                      │  │
│                                └──────────────────┬───────────────────┘  │
│                                                   │                      │
└───────────────────────────────────────────────────┼──────────────────────┘
                                                    │  HTTPS (outbound)
                                                    ▼
                                 ┌───────────────────────────────┐
                                 │  Oracle Fusion Cloud POD      │
                                 │  BI Publisher → Fusion DB     │
                                 └───────────────────────────────┘
```

### 2.2 Network & Service Discovery

| Container | Docker Hostname | Ports |
|---|---|---|
| PostgreSQL (Platform) | `postgres` | 5432 |
| PostgreSQL (Client Data) | `postgres-clientdata` | 5432 (internal), 5433 (host) |
| Redis | `redis` | 6379 |
| MinIO | `minio` | 9000, 9001 |
| DASM API | `df-dasm-api` | 8000 |
| DASM Worker | `df-dasm-worker` | — |
| Frontend/Nginx | `df-dasm-frontend` | 3001 |
| **DFMiner API** | `df-dasm-dfminer` | 8001 |
| **DFMiner Worker** | `df-dasm-dfminer-worker` | — |

### 2.3 Technology Stack

| Layer | Technology | Shared/Own |
|---|---|---|
| Container Runtime | Docker Compose | Shared |
| Reverse Proxy | Nginx (existing frontend nginx.conf) | Shared |
| Frontend | React 18 + TypeScript (pages in existing app) | Shared app |
| SQL Editor | Monaco Editor (`@monaco-editor/react`) | Own |
| Data Grid | AG-Grid Community (existing install) | Shared |
| Backend | Python 3.12 + FastAPI + Uvicorn (port 8001) | Own |
| Database | PostgreSQL 17 (`public` schema, `dfminer_` prefix) | Shared instance |
| Cache | Redis 7 (DB 5, `dfm:` prefix) | Shared instance |
| Task Queue | Celery + Redis (DB 3 broker, DB 4 backend, queue: `dfminer`) | Shared infra |
| Encryption | Fernet (`cryptography` library, shared keys) | Shared |
| Authentication | JWT HS256 (shared `SECRET_KEY`) | Shared |
| Storage | MinIO (dfminer-exports in `dataforge-files` bucket) | Shared |
| Monitoring | Prometheus + Grafana | Shared |

---

## 3. DataForgeAI Platform Docker Compose

DFMiner is added as **one new service** in the existing `docker-compose.yml`. Zero new infrastructure.

```yaml
# docker-compose.yml — DataForgeAI Platform
# Only showing the NEW dfminer service.
# All infrastructure (db, redis, rabbitmq, traefik) and core remain unchanged.

services:

  # ════════════════════════════════════════════
  #  EXISTING — unchanged
  # ════════════════════════════════════════════
  # dataforgeai-db:          PostgreSQL 16
  # dataforgeai-redis:       Redis 7
  # dataforgeai-rabbitmq:    RabbitMQ 3
  # dataforgeai-traefik:     Traefik v3
  # dataforgeai-core:        Core application
  # ════════════════════════════════════════════

  # ════════════════════════════════════════════
  #  NEW — DFMiner (app container only)
  # ════════════════════════════════════════════
  dataforgeai-dfminer:
    image: dataforgeai/dfminer:${DFMINER_VERSION:-latest}
    build:
      context: ./dfminer
      dockerfile: Dockerfile
    container_name: dataforgeai-dfminer
    restart: unless-stopped
    environment:
      # ── Shared Infrastructure ──
      DATABASE_URL: postgresql://dataforgeai:${DB_PASSWORD}@dataforgeai-db:5432/dataforgeai
      DB_SCHEMA: dfminer
      REDIS_URL: redis://dataforgeai-redis:6379
      REDIS_PREFIX: "dfm:"
      RABBITMQ_URL: amqp://${RABBITMQ_USER}:${RABBITMQ_PASS}@dataforgeai-rabbitmq:5672
      RABBITMQ_EXCHANGE: dfminer

      # ── Shared Auth ──
      JWT_SECRET: ${JWT_SECRET}

      # ── Core Integration ──
      DATAFORGEAI_CORE_URL: http://dataforgeai-core:3000
      DATAFORGEAI_INTERNAL_API_KEY: ${INTERNAL_API_KEY}

      # ── DFMiner Config ──
      NODE_ENV: production
      LOG_LEVEL: info
      MAX_QUERY_ROWS: 100000
      QUERY_TIMEOUT_SECONDS: 300
      RATE_LIMIT_PER_HOUR: 120
      WORKER_CONCURRENCY: 5
      ENCRYPTION_KEY: ${ENCRYPTION_KEY}
    networks:
      - dataforgeai-network
    depends_on:
      dataforgeai-db:
        condition: service_healthy
      dataforgeai-redis:
        condition: service_healthy
      dataforgeai-core:
        condition: service_started
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:4201/api/dfminer/health"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 40s
    labels:
      - "traefik.enable=true"
      - "traefik.http.routers.dfminer.rule=PathPrefix(`/tools/dfminer`)"
      - "traefik.http.routers.dfminer.priority=10"
      - "traefik.http.services.dfminer.loadbalancer.server.port=4200"
      - "traefik.http.routers.dfminer-api.rule=PathPrefix(`/api/dfminer`)"
      - "traefik.http.routers.dfminer-api.priority=10"
      - "traefik.http.services.dfminer-api.loadbalancer.server.port=4201"
    deploy:
      resources:
        limits:
          cpus: "2.0"
          memory: 2G
        reservations:
          cpus: "0.5"
          memory: 512M
```

### 3.1 Added to Existing .env

```bash
# Append to DataForgeAI .env
DFMINER_VERSION=latest
ENCRYPTION_KEY=<32-byte-hex>     # For encrypting Fusion POD credentials
```

All other variables (`DB_PASSWORD`, `JWT_SECRET`, `RABBITMQ_USER`, etc.) already exist.

---

## 4. DFMiner Container Specification

### 4.1 Dockerfile

```dockerfile
# dfminer/Dockerfile

# ── Stage 1: Build Frontend ──
FROM node:20-alpine AS frontend-build
WORKDIR /build
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# ── Stage 2: Build Backend ──
FROM node:20-alpine AS backend-build
WORKDIR /build
COPY backend/package*.json ./
RUN npm ci
COPY backend/ ./
RUN npm run build

# ── Stage 3: Production ──
FROM node:20-alpine
RUN apk add --no-cache nginx curl tini
WORKDIR /app

COPY --from=backend-build /build/dist ./backend/dist
COPY --from=backend-build /build/node_modules ./backend/node_modules
COPY --from=backend-build /build/package.json ./backend/
COPY --from=frontend-build /build/dist ./frontend/dist
COPY nginx/nginx.conf /etc/nginx/nginx.conf
COPY templates/ ./templates/
COPY backend/migrations/ ./backend/migrations/
COPY scripts/start.sh ./start.sh
RUN chmod +x start.sh

EXPOSE 4200 4201
HEALTHCHECK --interval=30s --timeout=10s --retries=3 \
  CMD curl -f http://localhost:4201/api/dfminer/health || exit 1

ENTRYPOINT ["/sbin/tini", "--"]
CMD ["./start.sh"]
```

### 4.2 Startup Script

```bash
#!/bin/sh
# dfminer/scripts/start.sh

echo "=== DFMiner — Unearth Your Fusion Data ==="
echo "Shared PostgreSQL: $DATABASE_URL (schema: $DB_SCHEMA)"
echo "Shared Redis:      $REDIS_URL (prefix: $REDIS_PREFIX)"
echo "Shared RabbitMQ:   $RABBITMQ_URL (exchange: $RABBITMQ_EXCHANGE)"

echo "[1/4] Running migrations (dfminer schema)..."
cd /app/backend && node dist/migrations/run.js

echo "[2/4] Seeding SQL templates..."
node dist/scripts/seed-templates.js

echo "[3/4] Starting Nginx on :4200..."
nginx

echo "[4/4] Starting DFMiner API on :4201 + BullMQ worker..."
node dist/server.js
```

### 4.3 Nginx Configuration

```nginx
# dfminer/nginx/nginx.conf
worker_processes auto;
events { worker_connections 1024; }

http {
    include       /etc/nginx/mime.types;
    default_type  application/octet-stream;
    sendfile      on;
    gzip          on;
    gzip_types    text/plain text/css application/json application/javascript;

    server {
        listen 4200;

        root /app/frontend/dist;
        index index.html;
        location / { try_files $uri $uri/ /index.html; }

        location /api/ {
            proxy_pass http://127.0.0.1:4201;
            proxy_http_version 1.1;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_read_timeout 300s;
        }

        location /remoteEntry.js {
            add_header Access-Control-Allow-Origin *;
            try_files $uri =404;
        }

        location ~* \.(js|css|png|jpg|svg|woff2)$ {
            expires 30d;
            add_header Cache-Control "public, immutable";
        }
    }
}
```

### 4.4 Container Directory Structure

```
dfminer/
├── Dockerfile
├── nginx/
│   └── nginx.conf
├── scripts/
│   └── start.sh
│
├── frontend/
│   ├── package.json
│   ├── webpack.config.js              # Module Federation: name='dfminer'
│   └── src/
│       ├── App.tsx                     # DFMiner main shell
│       ├── bootstrap.tsx
│       ├── components/
│       │   ├── ConnectionManager/
│       │   │   ├── ConnectionList.tsx
│       │   │   ├── ConnectionForm.tsx
│       │   │   └── ConnectionSwitcher.tsx
│       │   ├── SqlEditor/
│       │   │   ├── EditorPane.tsx      # Monaco wrapper
│       │   │   ├── EditorTabs.tsx
│       │   │   ├── ParameterPanel.tsx
│       │   │   └── ExecutionToolbar.tsx
│       │   ├── SchemaExplorer/
│       │   │   ├── SchemaTree.tsx
│       │   │   ├── SearchBar.tsx
│       │   │   ├── ObjectDetails.tsx
│       │   │   └── ModuleGrouping.tsx
│       │   ├── ResultsPanel/
│       │   │   ├── DataGrid.tsx        # AG-Grid
│       │   │   ├── ResultTabs.tsx
│       │   │   ├── TransposeView.tsx
│       │   │   └── MessagesLog.tsx
│       │   ├── TemplateLibrary/
│       │   │   ├── TemplateList.tsx
│       │   │   ├── TemplateDetail.tsx
│       │   │   └── TemplateCategories.tsx
│       │   ├── ExportPanel/
│       │   │   ├── ExportDialog.tsx
│       │   │   ├── SendToMatching.tsx
│       │   │   └── SendToRecon.tsx
│       │   ├── BackgroundJobs/
│       │   │   └── JobQueue.tsx
│       │   └── Layout/
│       │       ├── MainLayout.tsx
│       │       ├── Toolbar.tsx
│       │       └── StatusBar.tsx
│       ├── hooks/
│       │   ├── useConnection.ts
│       │   ├── useQueryExecution.ts
│       │   └── useSchemaCache.ts
│       ├── services/
│       │   └── api.ts
│       └── stores/
│           ├── connectionStore.ts
│           ├── editorStore.ts
│           └── resultsStore.ts
│
├── backend/
│   ├── package.json
│   └── src/
│       ├── server.ts                   # Fastify + spawns BullMQ worker
│       ├── routes/
│       │   ├── health.ts              # /api/dfminer/health
│       │   ├── connections.ts         # /api/dfminer/connections
│       │   ├── queries.ts            # /api/dfminer/execute
│       │   ├── schema.ts             # /api/dfminer/schema
│       │   ├── export.ts             # /api/dfminer/export
│       │   ├── templates.ts          # /api/dfminer/templates
│       │   └── jobs.ts               # /api/dfminer/jobs
│       ├── services/
│       │   ├── bipublisher/
│       │   │   ├── adapter.ts
│       │   │   ├── session.ts
│       │   │   ├── executor.ts
│       │   │   └── parser.ts
│       │   ├── schema/
│       │   │   ├── cache.ts           # Shared Redis (dfm:schema:*)
│       │   │   └── metadata.ts
│       │   ├── security/
│       │   │   ├── encryption.ts
│       │   │   ├── dml-guard.ts
│       │   │   └── rate-limiter.ts    # Shared Redis (dfm:ratelimit:*)
│       │   └── integration/
│       │       └── dataforgeai.ts
│       ├── worker/
│       │   ├── index.ts               # BullMQ (shared Redis: bull:dfm:*)
│       │   └── jobs/
│       │       ├── executeQuery.ts
│       │       ├── refreshSchema.ts
│       │       └── scheduledExport.ts
│       ├── middleware/
│       │   ├── auth.ts                # Validates shared JWT
│       │   └── audit.ts
│       ├── migrations/
│       │   ├── 001_create_schema.sql
│       │   ├── 002_connections.sql
│       │   ├── 003_query_history.sql
│       │   ├── 004_saved_queries.sql
│       │   ├── 005_templates.sql
│       │   ├── 006_background_jobs.sql
│       │   └── run.ts
│       └── config/
│           └── index.ts
│
├── templates/                          # .sql files
│   ├── customers/
│   ├── suppliers/
│   ├── general-ledger/
│   ├── accounts-payable/
│   ├── accounts-receivable/
│   ├── fixed-assets/
│   ├── projects/
│   ├── security-setup/
│   └── data-quality/
│
└── tests/
    ├── unit/
    ├── integration/
    └── e2e/
```

---

## 5. UI Integration — Left Sidebar Under Tools

### 5.1 Sidebar Menu

```
DataForgeAI
├── 🏠 Dashboard
├── 📊 Projects
│   ├── EP HVAC
│   ├── EBS Mechanical
│   ├── DORSE / CJBS / ATS / Etairos
├── 👥 Customers
│   ├── Matching
│   ├── Deduplication
│   └── Reports
├── 🏢 Suppliers
│   ├── Matching
│   ├── Deduplication
│   └── Reports
├── 📋 Reports
│   ├── Migration Readiness
│   ├── Data Quality
│   └── Reconciliation
├── 🔧 Tools ▼
│   ├── ⛏️ DFMiner 🟢                    ◄── THIS MODULE
│   ├── 📦 Data Loader (FBDI)
│   ├── 🔄 ConvertRite Bridge
│   ├── 📊 Data Profiler
│   └── 🔗 API Explorer
├── 📚 Knowledge Base
└── ⚙️ Settings
```

The ⛏️ pickaxe icon reinforces the "mining" metaphor. The 🟢 dot polls `/api/dfminer/health`.

### 5.2 Tool Registry

```typescript
// dataforgeai-core/src/config/toolRegistry.ts

export const tools: ToolRegistration[] = [
  {
    id: 'dfminer',
    name: 'DFMiner',
    tagline: 'Unearth Your Fusion Data',
    icon: 'Pickaxe',                    // Lucide pickaxe icon
    containerHost: 'dataforgeai-dfminer',
    frontendPort: 4200,
    apiPort: 4201,
    healthPath: '/api/dfminer/health',
    loadMethod: 'module-federation',
    remoteName: 'dfminer',
    exposedModule: './DFMiner',
    requiredPermissions: ['dfminer:access'],
    menuSection: 'tools',
    sortOrder: 1,
    enabled: true,
  },
];
```

### 5.3 Module Federation

**DFMiner (remote):**

```javascript
// dfminer/frontend/webpack.config.js
new ModuleFederationPlugin({
  name: 'dfminer',
  filename: 'remoteEntry.js',
  exposes: {
    './DFMiner': './src/App',
    './SqlEditorWidget': './src/components/SqlEditor',
  },
  shared: {
    react: { singleton: true, requiredVersion: '^18.0.0' },
    'react-dom': { singleton: true, requiredVersion: '^18.0.0' },
  },
});
```

**DataForgeAI Core (host):**

```javascript
// dataforgeai-core/webpack.config.js
new ModuleFederationPlugin({
  name: 'dataforgeai_core',
  remotes: {
    dfminer: 'dfminer@http://dataforgeai-dfminer:4200/remoteEntry.js',
  },
  shared: { react: { singleton: true }, 'react-dom': { singleton: true } },
});
```

### 5.4 Sidebar Component

```tsx
// dataforgeai-core/src/components/Sidebar/Sidebar.tsx
import { Pickaxe, Wrench } from 'lucide-react';

const Sidebar: React.FC = () => {
  const tools = useToolRegistry();
  const permissions = useUserPermissions();

  return (
    <nav className="sidebar">
      {/* Dashboard, Projects, Customers, Suppliers, Reports... */}

      <SidebarSection title="Tools" icon={<Wrench />}>
        {tools
          .filter(t => t.enabled && hasPermission(permissions, t.requiredPermissions))
          .map(tool => (
            <SidebarItem key={tool.id}
              icon={tool.id === 'dfminer' ? <Pickaxe size={18} /> : <DynamicIcon name={tool.icon} />}
              label={tool.name}
              path={`/tools/${tool.id}`}
              trailing={<HealthDot tool={tool} />}
            />
          ))}
      </SidebarSection>
    </nav>
  );
};
```

### 5.5 Tool Loader

```tsx
// dataforgeai-core/src/pages/ToolLoader.tsx
const DFMiner = React.lazy(() => import('dfminer/DFMiner'));

const ToolLoader: React.FC = () => {
  const { toolId } = useParams();
  const { token, user } = useAuth();
  const { project } = useProject();

  if (toolId === 'dfminer') {
    return (
      <Suspense fallback={<ToolLoadingSkeleton label="Loading DFMiner..." />}>
        <DFMiner
          authToken={token}
          user={user}
          projectId={project?.id}
          theme={useTheme()}
          onSendToMatching={(data) => navigate('/customers/matching', { state: data })}
          onSendToRecon={(data) => navigate('/reports/reconciliation', { state: data })}
        />
      </Suspense>
    );
  }
  return <ToolNotFound />;
};
```

### 5.6 Phase 1 MVP — iframe Fallback

```tsx
// Simpler iframe approach for Phase 1
<iframe
  src={`http://dataforgeai-dfminer:4200?token=${token}`}
  style={{ width: '100%', height: 'calc(100vh - 64px)', border: 'none' }}
  title="DFMiner — Unearth Your Fusion Data"
/>
```

Start iframe → upgrade to Module Federation in Phase 2.

### 5.7 Health Indicator

```tsx
const HealthDot: React.FC<{ tool: ToolRegistration }> = ({ tool }) => {
  const [up, setUp] = useState<boolean | null>(null);

  useEffect(() => {
    const url = `http://${tool.containerHost}:${tool.apiPort}${tool.healthPath}`;
    const check = () => fetch(url, { signal: AbortSignal.timeout(5000) })
      .then(r => setUp(r.ok)).catch(() => setUp(false));
    check();
    const i = setInterval(check, 60_000);
    return () => clearInterval(i);
  }, [tool]);

  return <span className={`dot ${up ? 'green' : up === false ? 'red' : 'gray'}`} />;
};
```

---

## 6. Shared Database Schema

DFMiner creates its own schema (`dfminer`) inside DataForgeAI's existing PostgreSQL.

### 6.1 Schema Creation

```sql
-- migrations/001_create_schema.sql
CREATE SCHEMA IF NOT EXISTS dfminer;
```

### 6.2 Tables

```sql
-- 002_connections.sql
CREATE TABLE dfminer.connections (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID NOT NULL REFERENCES public.users(id),
    project_id      UUID REFERENCES public.projects(id),
    name            VARCHAR(100) NOT NULL,
    pod_url         VARCHAR(500) NOT NULL,
    environment     VARCHAR(20) NOT NULL DEFAULT 'DEV',
    username        VARCHAR(100) NOT NULL,
    password_enc    BYTEA NOT NULL,              -- AES-256-GCM
    proxy_config    JSONB,
    is_shared       BOOLEAN DEFAULT FALSE,
    created_by      UUID NOT NULL REFERENCES public.users(id),
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW(),
    last_tested_at  TIMESTAMPTZ,
    last_test_ok    BOOLEAN
);
CREATE INDEX idx_dfm_conn_user ON dfminer.connections(user_id);
CREATE INDEX idx_dfm_conn_project ON dfminer.connections(project_id);

-- 003_query_history.sql
CREATE TABLE dfminer.query_history (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID NOT NULL REFERENCES public.users(id),
    connection_id   UUID NOT NULL REFERENCES dfminer.connections(id),
    project_id      UUID REFERENCES public.projects(id),
    sql_text        TEXT NOT NULL,
    status          VARCHAR(20) NOT NULL,
    row_count       INTEGER,
    execution_ms    INTEGER,
    error_message   TEXT,
    executed_at     TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX idx_dfm_qh_user ON dfminer.query_history(user_id, executed_at DESC);

-- 004_saved_queries.sql
CREATE TABLE dfminer.saved_queries (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID NOT NULL REFERENCES public.users(id),
    project_id      UUID REFERENCES public.projects(id),
    name            VARCHAR(200) NOT NULL,
    description     TEXT,
    sql_text        TEXT NOT NULL,
    category        VARCHAR(50),
    tags            TEXT[],
    is_shared       BOOLEAN DEFAULT FALSE,
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX idx_dfm_sq_user ON dfminer.saved_queries(user_id);

-- 005_templates.sql
CREATE TABLE dfminer.templates (
    id              VARCHAR(20) PRIMARY KEY,
    name            VARCHAR(200) NOT NULL,
    description     TEXT,
    category        VARCHAR(50) NOT NULL,
    module          VARCHAR(20),
    sql_text        TEXT NOT NULL,
    parameters      JSONB,
    sort_order      INTEGER DEFAULT 0,
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

-- 006_background_jobs.sql
CREATE TABLE dfminer.background_jobs (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID NOT NULL REFERENCES public.users(id),
    connection_id   UUID NOT NULL REFERENCES dfminer.connections(id),
    sql_text        TEXT NOT NULL,
    status          VARCHAR(20) NOT NULL DEFAULT 'queued',
    row_count       INTEGER,
    execution_ms    INTEGER,
    result_file     VARCHAR(500),
    error_message   TEXT,
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    started_at      TIMESTAMPTZ,
    completed_at    TIMESTAMPTZ,
    expires_at      TIMESTAMPTZ
);
CREATE INDEX idx_dfm_bj_user ON dfminer.background_jobs(user_id, created_at DESC);
```

### 6.3 Cross-Schema Foreign Keys

```
dfminer.connections.user_id       → public.users.id
dfminer.connections.project_id    → public.projects.id
dfminer.query_history.user_id     → public.users.id
dfminer.saved_queries.user_id     → public.users.id
dfminer.saved_queries.project_id  → public.projects.id
dfminer.background_jobs.user_id   → public.users.id
```

### 6.4 Redis Keys (dfm: prefix) — Redis DB 5

| Key Pattern | Purpose | TTL |
|---|---|---|
| `dfm:schema:{connectionId}:tables` | Cached table list (JSON) | 30 min |
| `dfm:schema:{connectionId}:columns:{table}` | Cached columns (JSON) | 60 min |
| `dfm:schema:{connectionId}:autocomplete` | Autocomplete index (JSON) | 30 min |
| `dfm:ratelimit:{userId}` | Rate limit counter (Phase 3) | 1 hour |

### 6.5 Celery (Redis DB 3/4, queue: dfminer)

| Task | Purpose |
|---|---|
| `dfminer.execute_query` | Background query execution (async mode) |
| `dfminer.export_to_dasm` | Export query results → MinIO → FileCatalog (Phase 3) |
| `dfminer.refresh_schema_cache` | Scheduled schema cache refresh (Phase 3, Celery Beat) |

> **Note:** BIP session caching remains in-memory (BIPSessionManager) with 25-min TTL.
> This is acceptable because sessions are per-process and BIP re-auth is fast (~200ms).

---

## 7. Inter-Module Communication

### 7.1 Authentication — Zero Re-Auth

Same `JWT_SECRET` → same token → zero login wall:

```typescript
// dfminer/backend/src/middleware/auth.ts
export const authMiddleware = async (req, res, next) => {
  const token = req.headers.authorization?.replace('Bearer ', '');
  const decoded = jwt.verify(token, process.env.JWT_SECRET); // Same secret as core
  req.user = decoded;
  next();
};
```

### 7.2 "Send to DASM" Flow (Phase 3)

```
DFMiner UI → POST /api/dfminer/export/to-dasm
           → Celery task: dfminer.export_to_dasm
               → Read query results from dfminer_query_history
               → Write CSV to MinIO (dataforge-files/dfminer-exports/{uuid}.csv)
               → Create FileCatalog entry in Platform DB (source_type='dfminer')
               → DASM picks up via existing file processing pipeline
```

This approach uses **existing infrastructure only** — Celery (already running), MinIO (already running), FileCatalog (existing model). No RabbitMQ needed.

### 7.3 Direct DB Reads

DFMiner can read Platform DB tables directly for project/BU context:

```sql
SELECT p.name FROM public.projects p WHERE p.id = $1;
```

---

## 8. BI Publisher API Integration

### 8.1 How It Works

```
DFMiner → HTTPS → Fusion POD BI Publisher → Fusion Database → Results
```

### 8.2 Authentication

```http
POST https://{pod_url}/xmlpserver/services/rest/v1/session
{ "username": "fusion_user", "password": "fusion_pass" }
→ { "sessionToken": "abc123..." }
```

Cached in shared Redis: `dfm:session:{connectionId}` (25-min TTL).

### 8.3 SQL Execution (Managed Data Model)

Pre-deploy `/Custom/DataForgeAI/DFMinerProxy.xdo` in BI Publisher:

```http
POST https://{pod_url}/xmlpserver/services/rest/v1/reports
{
  "reportAbsolutePath": "/Custom/DataForgeAI/DFMinerProxy/DFMinerProxy.xdo",
  "parameterNameValues": {
    "listOfParamNameValues": {
      "item": [{
        "name": "p_sql",
        "values": { "item": ["SELECT party_name FROM hz_parties WHERE ROWNUM<=100"] }
      }]
    }
  },
  "attributeFormat": "csv"
}
```

### 8.4 Schema Metadata

```sql
SELECT table_name, owner FROM all_tables WHERE owner='FUSION' ORDER BY table_name;
SELECT column_name, data_type, data_length, nullable
  FROM all_tab_columns WHERE table_name=:t AND owner='FUSION' ORDER BY column_id;
```

Cached in shared Redis under `dfm:schema:*`.

### 8.5 BIP Auto-Setup (Automated Report Provisioning)

> **Added:** February 25, 2026
> **Status:** Designed — Implementation in Phase 1.5

DFMiner can **automatically provision** the required BI Publisher report on the Fusion pod, eliminating manual setup. This uses the BIP SOAP CatalogService API.

#### 8.5.1 SOAP CatalogService Endpoint

```
POST https://{pod_url}/xmlpserver/services/v2/CatalogService
```

**Auth:** Same Basic Auth credentials used for report execution. User needs **BI Administrator** or **BI Publisher Administrator** role with Write access to `/Custom/` folder.

#### 8.5.2 Available Methods

| Method | Purpose |
|---|---|
| `objectExist(path, user, pass)` | Check if folder/report/data model exists |
| `createFolder(path, user, pass)` | Create catalog folder |
| `createObject(folder, name, type, desc, bytes, user, pass)` | Create data model (.xdm) or report (.xdo) |
| `downloadObject(path, user, pass)` | Download object as binary (for template extraction) |
| `getObjectInfo(path, user, pass)` | Get metadata (owner, permissions, etc.) |
| `deleteObject(path, user, pass)` | Delete an object |

#### 8.5.3 Auto-Setup Flow

```
User clicks "Setup BIP" in Connection Dialog
    │
    ▼
1. objectExist("/Custom/DFMiner") ──→ false → createFolder("/Custom/DFMiner")
    │
    ▼
2. objectExist("/Custom/DFMiner/DFMiner_SQL.xdm") ──→ false → createObject(xdm_bytes)
    │                                                           type="xdm"
    │                                                           Data model with &p_sql lexical param
    ▼
3. objectExist("/Custom/DFMiner/DFMiner_SQL.xdo") ──→ false → createObject(xdo_bytes)
    │                                                           type="xdo"
    │                                                           Report with CSV output
    ▼
4. Verify: runReport("/Custom/DFMiner/DFMiner_SQL.xdo", p_sql="SELECT 1 FROM DUAL")
    │
    ▼
5. Mark connection as bip_setup_status = "available"
```

#### 8.5.4 Data Model XML Template

```xml
<?xml version="1.0" encoding="UTF-8"?>
<dataModel xmlns="http://xmlns.oracle.com/oxp/xmlp" version="2.0">
  <description>DFMiner SQL Passthrough — Auto-provisioned by DataForgeAI</description>
  <dataSets>
    <dataSet name="DS1" type="complex">
      <sql dataSourceRef="ApplicationDB_FSCM" type="SELECT" nsQuery="true">
        <![CDATA[&p_sql]]>
      </sql>
    </dataSet>
  </dataSets>
  <parameters>
    <parameter name="p_sql" dataType="xsd:string" defaultValue="SELECT 1 FROM DUAL"/>
    <parameter name="p_max_rows" dataType="xsd:integer" defaultValue="100000"/>
  </parameters>
</dataModel>
```

#### 8.5.5 Multiple Data Sources

| Data Source | Module Coverage |
|---|---|
| `ApplicationDB_FSCM` | Financials, SCM, Procurement (AP_, PO_, GL_, FA_, INV_, AR_) |
| `ApplicationDB_HCM` | Human Capital Management (PER_, PAY_, BEN_, ABS_) |
| `ApplicationDB_CRM` | CRM / Trading Community (HZ_, ZX_) |

DFMiner creates separate data models per data source, or auto-detects the correct one based on table prefix.

#### 8.5.6 Permission Requirements

- User must have **Write** permission on `/Custom/` folder
- **BI Administrator** role (preferred) or **BI Publisher Administrator**
- If user lacks permissions → DFMiner shows link to manual setup guide (`DFMiner_BIP_Setup_Guide.md`)
- REST API fallback still works without any BIP setup

#### 8.5.7 Dual-Mode Execution (Post Auto-Setup)

```
Query arrives
    │
    ├─ bip_setup_status == "available" → BIP SOAP (arbitrary SQL: JOINs, CTEs, aggregations)
    │
    └─ bip_setup_status != "available" → REST API fallback (simple SELECT only)
```

### 8.6 REST API Fallback (Zero-Setup Mode)

> **Added:** February 25, 2026 — Implemented in Phase 1

DFMiner works **immediately** without any BIP setup via the Oracle Fusion REST API:

- Parses simple SQL (SELECT FROM WHERE ORDER BY LIMIT)
- Maps 70+ Fusion table names to REST resource endpoints
- Auto-paginates (500 rows per page, fetches all up to max_rows)
- Limitations: no JOINs, no subqueries, no CTEs, no aggregations
- Sufficient for most ad-hoc data extraction needs

**Table coverage:** AP, PO, AR, GL, FA, INV, HCM, TCA, OM, PPM, Setup (70+ tables mapped)

---

## 9. Feature Specification — All Modules

### 9.1 Connection Manager

| ID | Feature | Priority | Description |
|---|---|---|---|
| CM-01 | Add Connection | P0 | POD URL + username + password (AES-256 encrypted in shared PostgreSQL `dfminer` schema) |
| CM-02 | Test Connection | P0 | Validate credentials and POD reachability before saving |
| CM-03 | Multi-Environment | P0 | DEV/TEST/UAT/PROD with color-coded badges |
| CM-04 | Quick Switch Dropdown | P0 | Top-bar dropdown to switch active POD |
| CM-05 | Session Auto-Refresh | P0 | Re-authenticate BIP session on expiry (cached in shared Redis `dfm:session:*`) |
| CM-06 | Connection per Project | P0 | FK to `public.projects` — scoped to active DataForgeAI project |
| CM-07 | SSO / SAML Login | P1 | Enterprise SSO via OAuth 2.0 / SAML |
| CM-08 | MFA Support | P1 | Handle MFA challenges |
| CM-09 | Shared Connections | P2 | Admin-created, team-visible (masked credentials) |
| CM-10 | Proxy Support | P1 | Corporate HTTP/HTTPS proxy config per connection |
| CM-11 | Health Monitor | P2 | Periodic connectivity checks |

### 9.2 SQL Editor

| ID | Feature | Priority | Description |
|---|---|---|---|
| SE-01 | Monaco Editor | P0 | Full Monaco with Oracle SQL language mode |
| SE-02 | Syntax Highlighting | P0 | Oracle SQL + Fusion-specific keywords |
| SE-03 | Keyword Auto-Complete | P0 | SELECT, FROM, WHERE, JOIN, etc. |
| SE-04 | Schema Auto-Complete | P0 | Table/column suggestions from shared Redis (`dfm:autocomplete:*`) |
| SE-05 | Multi-Tab Worksheets | P0 | Tabbed SQL editing (like browser tabs) |
| SE-06 | Execute (F5/Ctrl+Enter) | P0 | Run full query or selected text |
| SE-07 | Execute Selection | P0 | Highlight and run partial SQL |
| SE-08 | SQL Formatter | P1 | One-click beautify |
| SE-09 | Query History | P0 | Auto-saved to `dfminer.query_history` in shared PostgreSQL |
| SE-10 | Saved Queries (Personal) | P0 | Save/name/organize in `dfminer.saved_queries` |
| SE-11 | Saved Queries (Team) | P1 | Shared within project (`is_shared=true`) |
| SE-12 | Snippet Library | P1 | Shortcut-triggered SQL snippets |
| SE-13 | Explain Plan | P2 | Execution plan display |
| SE-14 | Error Highlighting | P0 | BIP errors shown inline with line markers |
| SE-15 | Find & Replace | P0 | Regex-capable (Monaco built-in) |
| SE-16 | Parameter Binding | P1 | Panel for `:param` bind variables |
| SE-17 | Timeout Config | P0 | Per-query timeout (default 60s, max 300s) |
| SE-18 | Dark/Light Theme | P1 | Synced with DataForgeAI core theme |
| SE-19 | Split Editor | P1 | Side-by-side query editing |
| AI-01 | Natural Language → SQL | P1 | English → SQL generation |
| AI-02 | Error Fix Suggestions | P1 | AI suggests corrections on failure |
| AI-03 | Migration Query Gen | P1 | "Find customers without TRN in BU X" → SQL |

### 9.3 Schema Explorer

| ID | Feature | Priority | Description |
|---|---|---|---|
| SB-01 | Table Tree | P0 | Schema → Tables → Columns hierarchy |
| SB-02 | View Tree | P0 | Schema → Views → Columns |
| SB-03 | Search/Filter | P0 | Type-ahead with wildcard support |
| SB-04 | Column Details | P0 | Data type, length, nullable on click |
| SB-05 | Quick Describe | P0 | Right-click → full column listing |
| SB-06 | View SQL Definition | P1 | Show SQL behind any Fusion view |
| SB-07 | Generate SELECT * | P0 | Right-click → insert into editor |
| SB-08 | Drag to Editor | P0 | Drag table/column name into Monaco |
| SB-09 | Module Grouping | P1 | Group by Fusion module (AR, AP, GL, FA, HZ, POZ, etc.) |
| SB-10 | Favorites | P1 | Star frequently used tables |
| SB-11 | PL/SQL Packages | P2 | Browse package specs and signatures |
| SB-12 | Cache Refresh | P0 | Manual + auto (24h TTL in shared Redis `dfm:schema:*`) |

### 9.4 Results Panel

| ID | Feature | Priority | Description |
|---|---|---|---|
| RP-01 | AG-Grid Display | P0 | High-performance tabular results |
| RP-02 | Virtual Scrolling | P0 | Handle 100K+ rows |
| RP-03 | Sort & Filter | P0 | Column-level sort and filter |
| RP-04 | Resize & Reorder | P0 | Drag column headers |
| RP-05 | Hide/Show Columns | P1 | Toggle visibility, hide blank columns |
| RP-06 | In-Results Search | P0 | Global text search across all cells |
| RP-07 | Row Count & Timing | P0 | "847 rows in 2.3s" status bar |
| RP-08 | Cell Copy | P0 | Click to copy, Ctrl+C for range |
| RP-09 | Transpose View | P1 | Vertical row-by-row for wide result sets |
| RP-10 | NULL Styling | P0 | Italic gray "(null)" |
| RP-11 | Result Tabs | P0 | Each execution → new results tab |
| RP-12 | Messages/Log Tab | P0 | Errors, warnings, timing details |
| RP-13 | Result Set Comparison | P2 | Diff two result sets side-by-side |

### 9.5 Export Engine

| ID | Feature | Priority | Description |
|---|---|---|---|
| EX-01 | Export to Excel (.xlsx) | P0 | Proper data types and formatting |
| EX-02 | Export to CSV | P0 | Configurable delimiter |
| EX-03 | Export to JSON | P1 | Array or JSON Lines format |
| EX-04 | Selective Export | P1 | Selected rows/columns only |
| EX-05 | Export All Pages | P0 | Full result set, not just visible |
| EX-06 | Send to DASM | P0 | Push via Celery task → MinIO → FileCatalog → DASM pipeline |
| EX-07 | ~~Send to Reconciliation~~ | — | Merged into EX-06 (Send to DASM handles all entity types) |
| EX-08 | Auto-Name Files | P1 | `dfminer_query_name_2026-02-24.xlsx` |
| EX-09 | Scheduled Export | P2 | Cron-style via Celery Beat |

### 9.6 Background Jobs

| ID | Feature | Priority | Description |
|---|---|---|---|
| BQ-01 | Background Mode | P0 | **DONE** — `background=true` flag → Celery task → polling → results |
| BQ-02 | Job Status Polling | P0 | **DONE** — `GET /execute/{id}/status` polls Celery task state |
| BQ-03 | Job Cancellation | P0 | **DONE** — `POST /execute/{id}/cancel` revokes Celery task |
| BQ-04 | WebSocket/SSE Notifications | P1 | Real-time completion alerts (Phase 3) |
| BQ-05 | Result Download | P1 | Download completed job results |
| BQ-06 | Auto-Background | P2 | Auto-switch if query exceeds 60s |
| BQ-07 | 7-Day Retention | P1 | Auto-cleanup expired query history via Celery Beat |

### 9.7 Admin & Security

| ID | Feature | Priority | Description |
|---|---|---|---|
| ADM-01 | RBAC via JWT | P0 | Permissions from shared JWT (`dfminer:access`, `dfminer:execute`, `dfminer:admin`) |
| ADM-02 | Audit Log | P0 | Dedicated `dfminer_audit_log` table — logs ALL actions (connection CRUD, query execute, export, BIP setup). DataForgeAI pillar — MUST NOT be deferred. |
| ADM-03 | Table Allow/Block Lists | P1 | Restrict queryable tables (stored in shared DB) |
| ADM-04 | Row Limit | P0 | `MAX_QUERY_ROWS` env var (default 100,000) |
| ADM-05 | Rate Limiting | P1 | Per-user via shared Redis (`dfm:ratelimit:*`) |
| ADM-06 | DML Prevention | P0 | Hard block INSERT/UPDATE/DELETE/DROP/ALTER/TRUNCATE/MERGE/GRANT/REVOKE |
| ADM-07 | Data Masking | P2 | Mask SSN, bank accounts in results |
| ADM-08 | Container Health | P1 | `/api/dfminer/health/detailed` for shared Grafana |

---

## 10. REST API Design

All endpoints routed via Traefik: `https://dataforgeai.com/api/dfminer/*`

### 10.1 Health

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/dfminer/health` | Health check (Docker + sidebar ⛏️ indicator) |
| GET | `/api/dfminer/health/detailed` | DB connectivity, Celery worker status, Redis status |

### 10.2 Connections

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/dfminer/connections` | Create connection |
| GET | `/api/dfminer/connections` | List user's connections (filtered by project) |
| GET | `/api/dfminer/connections/:id` | Get connection detail |
| PUT | `/api/dfminer/connections/:id` | Update connection |
| DELETE | `/api/dfminer/connections/:id` | Delete connection |
| POST | `/api/dfminer/connections/:id/test` | Test connectivity |
| POST | `/api/dfminer/connections/:id/connect` | Establish BIP session |
| POST | `/api/dfminer/connections/:id/disconnect` | Close session |

### 10.3 Query Execution

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/dfminer/execute` | Synchronous execution |
| POST | `/api/dfminer/execute/background` | Submit background job |
| GET | `/api/dfminer/jobs` | List background jobs |
| GET | `/api/dfminer/jobs/:id` | Job status + results |
| DELETE | `/api/dfminer/jobs/:id` | Cancel job |

### 10.4 Schema

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/dfminer/schema/tables` | List tables |
| GET | `/api/dfminer/schema/tables/:name/columns` | Table columns |
| GET | `/api/dfminer/schema/views` | List views |
| GET | `/api/dfminer/schema/views/:name/definition` | View SQL |
| POST | `/api/dfminer/schema/refresh` | Trigger cache refresh |
| GET | `/api/dfminer/schema/autocomplete?q=hz_par` | Autocomplete |

### 10.5 Query Management

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/dfminer/queries/history` | Query history |
| POST | `/api/dfminer/queries/saved` | Save query |
| GET | `/api/dfminer/queries/saved` | List saved |
| PUT | `/api/dfminer/queries/saved/:id` | Update |
| DELETE | `/api/dfminer/queries/saved/:id` | Delete |
| GET | `/api/dfminer/templates` | List migration templates |
| GET | `/api/dfminer/templates/:id` | Template with parameters |

### 10.6 Export & Integration

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/dfminer/export` | Export to file (xlsx/csv/json) |
| POST | `/api/dfminer/export/to-dasm` | Send to DASM (Celery → MinIO → FileCatalog) |
| GET | `/api/dfminer/export/:taskId/status` | Poll export task status |
| GET | `/api/dfminer/export/download/:fileId` | Download exported file |

### 10.7 Example Request/Response

```json
// POST /api/dfminer/execute
// Headers: Authorization: Bearer <DataForgeAI JWT>
{
  "connectionId": "conn_abc123",
  "sql": "SELECT party_name, party_number, party_type FROM hz_parties WHERE status='A' AND ROWNUM<=1000",
  "maxRows": 1000,
  "timeout": 60
}

// Response 200
{
  "queryId": "qry_xyz789",
  "status": "success",
  "executionTime": 2340,
  "rowCount": 847,
  "columns": [
    { "name": "PARTY_NAME", "type": "VARCHAR2", "length": 360 },
    { "name": "PARTY_NUMBER", "type": "VARCHAR2", "length": 30 },
    { "name": "PARTY_TYPE", "type": "VARCHAR2", "length": 30 }
  ],
  "rows": [
    ["Acme Corporation", "100001", "ORGANIZATION"],
    ["John Smith", "100002", "PERSON"]
  ],
  "truncated": false,
  "source": "dfminer"
}
```

---

## 11. Migration Query Templates

Pre-built, parameterized SQL shipped as `.sql` files and seeded into `dfminer.templates`.

### 11.1 Customers (HZ_)

| ID | Template | Description |
|---|---|---|
| DFM-CUS-01 | Customer Master List | Parties with number, name, status, creation date |
| DFM-CUS-02 | Customer Sites by BU | Account sites filtered by business unit |
| DFM-CUS-03 | Customer TRN Validation | Customers missing Tax Registration Numbers |
| DFM-CUS-04 | BILL_TO / SHIP_TO Analysis | Site uses by customer account |
| DFM-CUS-05 | Duplicate Customer Check | Potential duplicates by name or TRN |
| DFM-CUS-06 | Customer Contacts | Phone, email, fax by customer |
| DFM-CUS-07 | Address Parsing | Multi-line address breakdown |
| DFM-CUS-08 | Profile Classes | Payment terms, credit limits |
| DFM-CUS-09 | Classifications | Categories and classification codes |
| DFM-CUS-10 | Account Relationships | Related accounts |

### 11.2 Suppliers (POZ_)

| ID | Template | Description |
|---|---|---|
| DFM-SUP-01 | Supplier Master List | Number, name, status, type |
| DFM-SUP-02 | Supplier Sites by BU | Sites by procurement BU |
| DFM-SUP-03 | Bank Accounts | Bank details for payment validation |
| DFM-SUP-04 | Supplier TRN Validation | Missing Tax Registration Numbers |
| DFM-SUP-05 | Duplicate Supplier Check | Cross-BU duplicates |
| DFM-SUP-06 | Contacts | Contact info by site |
| DFM-SUP-07 | Payment Terms | Terms and methods by site |
| DFM-SUP-08 | 1099 Validation | US 1099 reporting requirements |
| DFM-SUP-09 | Address Validation | Completeness checks |
| DFM-SUP-10 | Classifications | Categories, products/services |

### 11.3 General Ledger (GL_)

| ID | Template | Description |
|---|---|---|
| DFM-GL-01 | COA Segments | Segment values and descriptions |
| DFM-GL-02 | Ledger Config | Calendar, currency, COA setup |
| DFM-GL-03 | Balances by Period | Trial balance by period and ledger |
| DFM-GL-04 | Journal Sources | Sources and categories |
| DFM-GL-05 | Cross-Validation Rules | Active CVR definitions |

### 11.4 Accounts Payable (AP_)

| ID | Template | Description |
|---|---|---|
| DFM-AP-01 | Open Invoices | Unpaid/partial for migration |
| DFM-AP-02 | Payment Terms | All terms with schedules |
| DFM-AP-03 | Distribution Accounts | Invoice distribution combos |
| DFM-AP-04 | Holds & Approvals | Invoices on hold with reasons |
| DFM-AP-05 | Prepayments | Outstanding prepayment balances |

### 11.5 Accounts Receivable (AR_)

| ID | Template | Description |
|---|---|---|
| DFM-AR-01 | Open Transactions | Outstanding receivables |
| DFM-AR-02 | Transaction Types | Types and accounting rules |
| DFM-AR-03 | Receipt Methods | Payment methods config |
| DFM-AR-04 | Aging Summary | Aged receivables by customer/BU |
| DFM-AR-05 | AutoInvoice Rules | Line ordering and grouping |

### 11.6 Fixed Assets (FA_)

| ID | Template | Description |
|---|---|---|
| DFM-FA-01 | Asset Master | Assets with book, category, cost |
| DFM-FA-02 | Categories | Asset category configuration |
| DFM-FA-03 | Depreciation Methods | Methods and rates by book |
| DFM-FA-04 | Locations | Location hierarchy |
| DFM-FA-05 | Retirements | Retired assets, gain/loss |

### 11.7 Projects (PJF_)

| ID | Template | Description |
|---|---|---|
| DFM-PJ-01 | Project Master | All projects with status, dates, org |
| DFM-PJ-02 | Project Tasks | Task hierarchy per project |
| DFM-PJ-03 | Expenditure Types | Types and classifications |
| DFM-PJ-04 | Budgets | Budget amounts by project/task |
| DFM-PJ-05 | Team Members | Resource assignments and roles |

### 11.8 Security & Setup

| ID | Template | Description |
|---|---|---|
| DFM-SEC-01 | Users with Roles | All users and assigned roles |
| DFM-SEC-02 | Data Access by User | BU, ledger, book access per user |
| DFM-SEC-03 | Lookup Values | Lookup types/values any module |
| DFM-SEC-04 | Business Units | BU configurations |
| DFM-SEC-05 | Profile Options | System/user profile values |

### 11.9 Data Quality & Reconciliation

| ID | Template | Description |
|---|---|---|
| DFM-DQ-01 | EBS vs Fusion Customer Match | Side-by-side customer comparison |
| DFM-DQ-02 | EBS vs Fusion Supplier Match | Side-by-side supplier comparison |
| DFM-DQ-03 | Missing Party Numbers | Records without party assignment |
| DFM-DQ-04 | Orphan Sites | Sites not linked to valid accounts |
| DFM-DQ-05 | FBDI Load Error Summary | Errors by entity and type |

**Total: 60 templates** across 9 categories, all prefixed `DFM-`.

---

## 12. Security Architecture

### 12.1 Authentication

- **Shared JWT** — same `JWT_SECRET` as core, zero re-authentication
- Token passed from core frontend to DFMiner via Module Federation props or iframe query param
- User ID from JWT used for all database operations (audit, permissions, connections)
- Permissions: `dfminer:access`, `dfminer:execute`, `dfminer:export`, `dfminer:manage_connections`, `dfminer:admin`

### 12.2 Credential Encryption

- Fusion POD passwords encrypted with AES-256-GCM before storage in `dfminer.connections`
- `ENCRYPTION_KEY` env var (injected from platform secrets manager)
- Passwords never logged, never returned in API responses
- BIP session tokens cached in shared Redis (`dfm:session:*`) with 25-min TTL

### 12.3 Query Safety

| Control | Implementation |
|---|---|
| DML Guard | SQL parsed; block INSERT/UPDATE/DELETE/DROP/CREATE/ALTER/TRUNCATE/MERGE/GRANT/REVOKE |
| Row Limit | `MAX_QUERY_ROWS=100000` (configurable) |
| Timeout | `QUERY_TIMEOUT_SECONDS=300` (configurable) |
| Rate Limit | `RATE_LIMIT_PER_HOUR=120` per user via shared Redis (`dfm:ratelimit:*`) |
| Table Restrictions | Admin-configurable allow/block lists in `dfminer` schema |

### 12.4 Container Security

- Non-root user inside container
- No local volumes — all state in shared PostgreSQL/Redis
- Resource limits: 2 CPU, 2GB RAM max
- Health checks for auto-restart
- No ports exposed externally — Traefik handles all routing

### 12.5 Compliance

- Uses only Oracle's published BI Publisher REST/SOAP APIs — no ToS violations
- Full audit trail in `dfminer.query_history` (shared PostgreSQL)
- Accessible to DataForgeAI's existing compliance reporting
- SOC 2 aligned: encryption, RBAC, audit, retention policies

---

## 13. Implementation Phases & Timeline

### Phase 1 — Foundation (Weeks 1-4) — `COMPLETE`

**Goal:** DFMiner container in DataForgeAI stack with basic SQL execution and sidebar integration.

| Week | Deliverables | Status |
|---|---|---|
| 1 | `df-dasm-dfminer` in docker-compose.yml. Alembic migrations (`dfminer_` prefix in public schema). BIP SOAP adapter + REST API fallback. POC: SQL → results via REST. | **DONE** |
| 2 | Connection Manager (CRUD, Fernet encryption, test, oracle-config discovery). Connection Manager UI. In-memory session caching. | **DONE** |
| 3 | Monaco Editor. Ctrl+Enter execution. OracleDataGrid results. DML guard (21 keywords). Query history. SQL Formatter. 3-panel layout. | **DONE** |
| 4 | Native page integration (not iframe). Sidebar under Tools → DFMiner (Pickaxe). Health endpoint. Integration test vs live Fusion DEV2 POD. | **DONE** |

**Milestone:** ACHIEVED — User clicks DFMiner in sidebar → imports connection → tests → executes SQL → sees results in AG-Grid.

### Phase 1.5 — BIP Auto-Setup + IDE Feature Parity + Audit Logging — `COMPLETE`

> **Completed:** February 25, 2026

**Goal:** BIP provisioning workflow, audit logging (DataForgeAI pillar), and professional SQL IDE features.

| # | Deliverables | Status |
|---|---|---|
| 1 | BIP Setup (CatalogService auto-setup + manual Verify BIP workflow) | **DONE** |
| 2 | DBMS_XMLGEN bind parameter approach (replaced broken lexical &p_sql) | **DONE** |
| 3 | Audit logging (dfminer_audit_log table, all actions logged) | **DONE** |
| 4 | Multi-tab query editor (Ctrl+T, per-tab SQL + results) | **DONE** |
| 5 | Save/Load queries (Ctrl+S, named queries, backend CRUD) | **DONE** |
| 6 | Right-click context menu (Execute, Quick Describe, Save, Format, New Tab, Toggle Results) | **DONE** |
| 7 | Quick Describe (Ctrl+D → ALL_TAB_COLUMNS query in new tab) | **DONE** |
| 8 | Enhanced Export (CSV + JSON dropdown, prominent toolbar button) | **DONE** |
| 9 | Navigator sidebar redesign (Templates + Tables + Saved tabs) | **DONE** |
| 10 | Line:Column indicator, Toggle Results Panel (F8) | **DONE** |

**Milestone:** ACHIEVED — Professional SQL IDE with multi-tab editing, save/load, right-click context menu, audit logging, BIP verification.

### Phase 2 — Productivity (Weeks 5-8) — `COMPLETE`

**Goal:** Schema browser, auto-complete, async queries.

| Week | Deliverables | Status |
|---|---|---|
| 5 | Schema extraction (curated Fusion catalog ~150 tables + BIP column discovery). In-memory cache. Schema browser tree (SchemaBrowser.tsx). Module grouping (22 modules). | **DONE** |
| 6 | Monaco auto-complete (tables + columns + 80+ SQL keywords). Client-side cache (5-min TTL). | **DONE** |
| 7 | Export, multi-tab, saved queries — all pre-completed in Phase 1.5. | **DONE** (Phase 1.5) |
| 8 | Async query execution via Celery (background=true, polling, cancel). DFMiner Celery worker container. | **DONE** |

**Milestone:** ACHIEVED — Full SQL IDE with live schema browser, intelligent auto-complete, and async query execution via Celery.

**Deferred to Phase 3:** Redis schema cache, rate limiter, light/dark theme, Excel export, AG-Grid column features, Messages panel, HealthDot, timeout UI, drag-to-editor, query history search, accessibility.

### Phase 3 — Redis Cache + Polish + DASM Integration (Weeks 9-12) — `NOT STARTED`

**Goal:** Redis schema cache for multi-user support, UI polish (all deferred items), DASM integration, team features.

| Week | Deliverables |
|---|---|
| 9 | Redis schema cache (DB 5). Rate limiter. Light/dark theme. Excel export. Messages panel. |
| 10 | AG-Grid column features. HealthDot. Timeout UI. Drag-to-editor. History search. Accessibility. |
| 11 | "Send to DASM" integration (Celery → MinIO → FileCatalog). Project context. Team shared queries. |
| 12 | Celery Beat scheduled jobs (schema refresh). WebSocket/SSE notifications. Performance audit. E2E test. |

**Milestone:** Production-quality SQL IDE with Redis-backed caching, DASM integration, and all polish items complete.

### Phase 4 — Advanced (Weeks 13-16) — `IN PROGRESS (Weeks 13-15 COMPLETE)`

**Goal:** AI features, SSO, admin, hardening.

| Week | Deliverables | Status |
|---|---|---|
| 13 | Ref Table export (primary export to Client Data DB). AI SQL generation + error fix. | **COMPLETE** |
| 14 | OAuth2 Client Credentials. TOTP MFA. HTTP Proxy (per-connection + global). | **COMPLETE** |
| 15 | Admin Dashboard (analytics, health). Table allow/block lists. Data masking (5 types). 51 tests. | **COMPLETE** |
| 16 | Load testing. Performance tuning. Documentation. Final E2E. v1.0.0 release. | Pending |

**Milestone:** DFMiner v1.0 — production-ready.

---

## 14. Performance Requirements

| Metric | Target |
|---|---|
| Container startup | < 30 seconds |
| Query < 1K rows | < 5 seconds |
| Query 1K-10K rows | < 15 seconds |
| Query 10K-50K rows | < 60 seconds |
| Schema browser (cached) | < 3 seconds |
| Auto-complete response | < 200ms |
| Export 10K rows to Excel | < 5 seconds |
| Concurrent users | 20+ per container |
| Container memory (idle) | < 300MB |
| Container memory (peak) | < 2GB |
| Container CPU (idle) | < 5% |
| Shared DB additional load | < 5% |
| Shared Redis additional memory | < 100MB |

---

## 15. Resource & Budget Estimates

### 15.1 Team

| Role | Count | Allocation |
|---|---|---|
| Tech Lead / Architect | 1 | 100% |
| Senior Full-Stack Developer | 2 | 100% |
| Mid Full-Stack Developer | 1 | 100% |
| UI/UX Designer | 1 | 50% |
| QA Engineer | 1 | 75% |
| Oracle Fusion SME | 1 | 25% |
| DevOps Engineer | 1 | 25% |
| **Total** | **8** | **~5.75 FTE** |

### 15.2 Infrastructure Cost

| Component | Cost |
|---|---|
| Additional PostgreSQL storage (~5GB) | $0 (existing) |
| Additional Redis memory (~100MB for cache DB 5) | $0 (existing) |
| DFMiner container compute (API + Worker) | ~$50-100/month |
| **Total incremental** | **~$50-100/month** |

### 15.3 Development Budget

| Category | Phase 1-2 | Phase 3-4 | Total |
|---|---|---|---|
| Development | $80,000 | $80,000 | $160,000 |
| Infrastructure | $400 | $400 | $800 |
| Tooling & Licenses | $3,000 | $3,000 | $6,000 |
| Testing (Fusion POD access) | $2,000 | $2,000 | $4,000 |
| Contingency (15%) | $12,810 | $12,810 | $25,620 |
| **Total** | **$98,210** | **$98,210** | **$196,420** |

---

## 16. Risk Register

| ID | Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|---|
| R-01 | Oracle changes BIP API | Low | High | Abstraction layer; monitor release notes |
| R-02 | BIP API rate limits | Medium | Medium | Request queuing, caching, backoff |
| R-03 | Large results exceed BIP 500MB | Medium | Medium | Pagination, chunking, background jobs |
| R-04 | Client security concerns | Medium | High | Document: only published Oracle APIs used |
| R-05 | Schema cache staleness | Medium | Low | 24h auto-refresh + manual trigger |
| R-06 | Shared DB performance impact | Low | Medium | Own schema, own indexes, monitor load |
| R-07 | Shared Redis memory pressure | Low | Low | `dfm:` keys use LRU, ~100MB budget |
| ~~R-08~~ | ~~Module Federation version conflicts~~ | — | — | REMOVED — native React page, no Module Federation |
| R-09 | Container crash cascading | Low | Low | Resource limits; shared infra is isolated |
| R-10 | JWT secret rotation | Low | High | Dual-key support during rotation |

---

## 17. Success Metrics & Go-To-Market

### 17.1 KPIs

| Metric | 3 Months | 6 Months |
|---|---|---|
| Active DFMiner users | 50+ | 200+ |
| Queries/day | 500+ | 2,000+ |
| Connected Fusion PODs | 20+ | 75+ |
| Template usage (% of queries) | 30% | 40% |
| "Send to Matching" usage | 10+/week | 50+/week |
| Container uptime | 99.5% | 99.9% |

### 17.2 Efficiency Gains

| Task | Without DFMiner | With DFMiner |
|---|---|---|
| Ad-hoc validation query | 15-30 min (via BIP UI) | < 2 min |
| Lookup data extraction | 1-2 hours | < 15 min |
| Post-load reconciliation | 4-8 hours | < 1 hour |
| One-off BIP reports per project | 10-20 | 0 |
| Context switches between tools | 5-10 per day | 0 |

### 17.3 Packaging

- **Bundled** in DataForgeAI Enterprise tier
- **Add-On** at $49/user/month for Standard tier
- **14-day free trial** with full features

### 17.4 Launch Plan

| Phase | Timeline | Activities |
|---|---|---|
| Internal Beta | Week 14-15 | Test on active HVAC projects (EP, EBS, DORSE) |
| Closed Beta | Week 16-18 | 5-10 client teams; feedback collection |
| GA Release | Week 20 | Public launch: "DFMiner — Unearth Your Fusion Data" |

### 17.5 Marketing Positioning

> **Query, Access, Analyze Oracle SaaS Data Easily!**
>
> Extracting actionable data from Oracle SaaS is critical but not simple. Functional teams face scattered tables, cloud restrictions, and the need for specialized reporting skills, all of which slow down insights.
>
> DFMiner closes this gap with a secure, user-friendly IDE built for Oracle SaaS. Without heavy SQL expertise, teams can connect across multiple PODs, run ad-hoc queries, validate results, and export clean data in seconds. It simplifies the work in a way functional analysts and SQL developers expect from an ideal Oracle database query tool.
>
> The result? Ready-to-use data from ERP, HCM, SCM, and other Fusion Cloud modules, delivered faster, simpler, and more reliably.

#### Key Value Propositions

- **Best solution to extract data quickly from Oracle Cloud tables**
- **Perfect tool that replicates SQL Developer / TOAD experience for Oracle SaaS**
- **Oracle database query tool to connect with multiple cloud PODs**
- **Simplifies the process of managing and querying data in Oracle SaaS databases**

#### Productivity Features

| Feature | Description |
|---|---|
| In-results text search | Quickly find relevant data in query results |
| Quick column finder | Locate columns in query results |
| Results column manager | Hide/unhide specific columns |
| Hide all blank columns | Simplified view with no-data columns hidden |
| Transpose (row-by-row) view | Alternative view for easier wide-record analysis |
| Quick copy | Copy data or column name back into editor |
| Intellisense / DBSuggest | Auto-complete for table and column names |
| In-built SQL formatter | One-click SQL beautification |
| Bind variables | Support for parameterized queries |
| Quick table structure describe | Instant column listing (Ctrl+D) |
| Six months of SQL history | Full executed query archive |
| Export in multiple formats | Excel, CSV, JSON |
| Light & dark themes | User preference |
| No connection limits | Unlimited Oracle SaaS pod connections |

> ⛏️ **DFMiner — Unearth Your Fusion Data**

---

## 18. Appendix — Fusion Schema Reference

### 18.1 Key Table Prefixes by Module

| Module | Prefix | Key Tables |
|---|---|---|
| Customers | HZ_ | HZ_PARTIES, HZ_CUST_ACCOUNTS, HZ_CUST_ACCT_SITES_ALL |
| Suppliers | POZ_ | POZ_SUPPLIERS, POZ_SUPPLIER_SITES_ALL |
| Accounts Payable | AP_ | AP_INVOICES_ALL, AP_INVOICE_DISTRIBUTIONS_ALL |
| Accounts Receivable | AR_, RA_ | AR_CASH_RECEIPTS_ALL, RA_CUSTOMER_TRX_ALL |
| General Ledger | GL_ | GL_JE_HEADERS, GL_JE_LINES, GL_BALANCES |
| Fixed Assets | FA_ | FA_ADDITIONS, FA_BOOKS, FA_CATEGORIES |
| Inventory | INV_ | INV_ORG_PARAMETERS, INV_ITEM_MASTER |
| Purchasing | PO_ | PO_HEADERS_ALL, PO_LINES_ALL |
| Order Management | DOO_ | DOO_HEADERS_ALL, DOO_LINES_ALL |
| Projects | PJF_ | PJF_PROJECTS_ALL_B, PJF_TASKS |
| HCM | PER_ | PER_ALL_PEOPLE_F, PER_ALL_ASSIGNMENTS_M |
| Payroll | PAY_ | PAY_PAYROLL_ACTIONS, PAY_RUN_RESULTS |
| Foundation | FUN_, FND_ | FUN_ALL_BUSINESS_UNITS_V, FND_LOOKUP_VALUES |

### 18.2 BI Publisher API Endpoints

- REST: `https://{pod}/xmlpserver/services/rest/v1/`
- SOAP: `https://{pod}/xmlpserver/services/PublicReportService?wsdl`

### 18.3 DFMiner Integration Points with DataForgeAI Core

| Core Module | Integration | Mechanism |
|---|---|---|
| DASM File Pipeline | Receive query results as dataset | Celery task → MinIO CSV → FileCatalog entry |
| Migration Dashboard | Display readiness metrics | Direct DB read (`dfminer_` tables) |
| FBDI Generator | Populate upload templates | DFMiner export engine |
| Data Quality | Run quality rules vs live Fusion | DFMiner template execution |
| Projects | Scope queries to active project/BU | Plain UUID column to `public.projects` |
| Users & Auth | Permissions, audit | Shared JWT + shared PostgreSQL |

### 18.4 DFMiner Technical Quick Reference

| Item | Value |
|---|---|
| API Container | `df-dasm-dfminer` (port 8001) |
| Worker Container | `df-dasm-dfminer-worker` |
| Backend API | `http://dfminer:8001/api/dfminer/*` |
| Frontend Pages | `frontend/src/pages/dfminer/` (in existing React app) |
| DB Tables | `dfminer_*` prefix in `public` schema (Platform DB) |
| Redis Cache | DB 5, prefix `dfm:` |
| Redis Celery | DB 3 (broker), DB 4 (backend), queue: `dfminer` |
| Alembic | `dfminer/alembic.ini`, version_table: `dfminer_alembic_version` |
| Health Check | `GET /api/dfminer/health` |
| Sidebar Icon | ⛏️ Pickaxe (Lucide) |
| Sidebar Label | DFMiner |
| Sidebar Section | Tools |

---

## Document History

| Version | Date | Changes |
|---|---|---|
| 1.0 | Feb 24, 2026 | Initial draft — standalone Fusion SQL Explorer |
| 2.0 | Feb 24, 2026 | Docker container with separate infrastructure |
| 3.0 | Feb 24, 2026 | Shared infrastructure model, rebranded to **DFMiner — Unearth Your Fusion Data** |
| 4.0 | Feb 26, 2026 | **Phases 1-2 marked COMPLETE.** Removed RabbitMQ/BullMQ/Module Federation (replaced with Celery/native pages). Updated container names, ports, DB schema to match reality. Phase 3 rewritten: Redis schema cache, deferred items from Phases 1-2, DASM integration via Celery+MinIO. Phase 4 scope TBD after Phase 3. |

---

*Confidential — DataForgeAI. Distribution limited to authorized team members and stakeholders.*
