# DFSecure — Administration Guide

**Version:** 1.0 | **Date:** March 2026 | **Audience:** DevOps, Platform Administrators

---

## 1. Architecture

DFSecure runs as a separate container within the DataForgeAI Docker Compose stack.

```
┌─────────────────┐  ┌──────────────────┐  ┌──────────────────────┐
│ df-dasm-dfsecure │  │ dfsecure-worker  │  │ Shared Infrastructure│
│ (FastAPI :8002)  │──│ (Celery)         │──│ PostgreSQL, Redis    │
└─────────────────┘  └──────────────────┘  └──────────────────────┘
```

| Component | Container | Port | Description |
|-----------|-----------|------|-------------|
| API | `df-dasm-dfsecure` | 8002 | FastAPI app serving `/api/dfsecure/*` |
| Worker | `df-dasm-dfsecure-worker` | — | Celery worker processing background tasks |
| Database | `df-dasm-postgres` | 5432 | Shared Platform DB (`dfsecure_` table prefix) |
| Cache | `df-dasm-redis` | 6379 | Redis DB 6 (broker), DB 7 (backend), DB 8 (cache) |

---

## 2. Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `PLATFORM_DATABASE_URL` | `postgresql://...` | Platform DB connection string |
| `SECRET_KEY` | — | JWT signing key (shared with DASM) |
| `ALGORITHM` | `HS256` | JWT algorithm |
| `DATAFORGE_ENCRYPTION_KEY` | — | Fernet key for credential encryption |
| `DATAFORGE_ENCRYPTION_PASSWORD` | — | Fallback password-based encryption |
| `DATAFORGE_ENCRYPTION_SALT` | — | Encryption salt |
| `REDIS_HOST` | `redis` | Redis hostname |
| `REDIS_PORT` | `6379` | Redis port |
| `REDIS_PASSWORD` | — | Redis auth password |
| `DFSECURE_REDIS_DB_CACHE` | `8` | Redis DB for response cache |
| `DFSECURE_DB_POOL_SIZE` | `5` | SQLAlchemy pool size |
| `DFSECURE_DB_MAX_OVERFLOW` | `10` | SQLAlchemy max overflow |
| `DFSECURE_DB_POOL_TIMEOUT` | `30` | Pool checkout timeout (seconds) |
| `DFSECURE_HTTP_TIMEOUT` | `60` | Oracle REST API default timeout |
| `DFSECURE_HTTP_MAX_RETRIES` | `3` | Oracle REST API max retries |
| `DFSECURE_UVICORN_WORKERS` | `2` | Uvicorn worker count |
| `DFSECURE_GZIP_MIN_SIZE` | `1000` | GZip compression threshold (bytes) |
| `APP_ENV` | `development` | `production` enables JSON logging |
| `LOG_LEVEL` | `INFO` | Logging level |
| `SQL_ECHO` | `false` | Enable SQLAlchemy query logging |
| `CORS_ORIGINS` | `localhost:3001,...` | Allowed CORS origins |

---

## 3. Database

### Tables (21 total, `dfsecure_` prefix)
Core: `connections`, `fusion_users`, `role_catalog`, `entity_role_requirements`
Assignments: `role_assignments`, `data_access_assignments`
Scans: `security_scans`, `security_scan_results`
Governance: `railguard_policies`, `approval_requests`, `approval_comments`, `audit_log`
ESS: `ess_jobs`
Profiles: `role_profiles`, `role_profile_items`, `role_profile_data_access`
SoD: `sod_rules`, `sod_violations`
Bulk: `bulk_operations`, `bulk_operation_items`
Reviews: `access_reviews`

### Migrations
```bash
# Run migrations
docker exec -it df-dasm-dfsecure alembic upgrade head

# Create new migration
docker exec -it df-dasm-dfsecure alembic revision --autogenerate -m "description"

# Check current revision
docker exec -it df-dasm-dfsecure alembic current
```

Migration chain: `20260310_0001` → `20260311_0002` → `20260311_0003`

### Indexes
Phase 7 added 9 composite indexes for hot query patterns:
- `(scan_id, fusion_user_id)` on scan_results and sod_violations
- `(connection_id, status)` on approvals, bulk_operations, scans
- `(user_id, created_at)` on audit_log
- `(connection_id, fusion_user_id)` on role_assignments and data_access
- `(bulk_operation_id, status)` on bulk_operation_items

---

## 4. Redis Configuration

| DB | Purpose | Key Prefix |
|----|---------|------------|
| 6 | Celery broker | — |
| 7 | Celery result backend | — |
| 8 | Response cache | `dfs:` |

### Cache Keys
- `dfs:roles:{module}:{is_seeded}:{skip}:{limit}` — Role catalog (TTL: 5 min)
- Cache is automatically invalidated on seed/discover operations
- All cache operations are fail-safe (Redis down = cache miss, no errors)

---

## 5. Celery Configuration

### Workers
```bash
# Start worker
celery -A src.workers.celery_app worker --loglevel=info -Q dfsecure -B

# The -B flag enables Celery Beat (embedded scheduler)
```

### Scheduled Tasks (Celery Beat)
| Task | Schedule | Description |
|------|----------|-------------|
| `poll_ess_jobs` | Every 60s | Check ESS job statuses |
| `expire_approvals` | Hourly | Expire approval requests past deadline |
| `scheduled_compliance_scans` | Daily 02:00 UTC | Run compliance scans for configured connections |

### Task Queue
Queue name: `dfsecure` (isolated from DASM and DFMiner queues)

---

## 6. Resilience Features (Phase 7)

### Circuit Breaker
- **Threshold**: 5 consecutive failures → circuit opens
- **Cooldown**: 60 seconds → half-open (allows retry)
- **Recovery**: First success → circuit closes
- Per-client instance (each Oracle connection has its own circuit breaker)

### Rate Limiter
- **Token Bucket**: 10 requests/second, burst of 20
- Per-client instance
- Fails with 429 if bucket exhausted (5s timeout)

### Retry with Exponential Backoff
- **Retryable codes**: 429, 500, 502, 503, 504
- **Backoff factor**: 2.0 (1s, 2s, 4s)
- **Max retries**: 3 (configurable via `DFSECURE_HTTP_MAX_RETRIES`)
- Respects `Retry-After` header for 429 responses

### Connection Pooling
- httpx: 20 max connections, 10 keepalive
- PostgreSQL: configurable pool size (default 5 + 10 overflow)

---

## 7. Observability

### Health Endpoints
```bash
# Basic liveness
curl http://localhost:8002/api/dfsecure/health

# Detailed readiness (DB, Redis, Celery)
curl http://localhost:8002/api/dfsecure/health/detailed
```

Detailed response includes: database status, Redis status, Celery worker count, uptime.

### Metrics
```bash
curl http://localhost:8002/api/dfsecure/metrics
```
Returns: `request_count`, `error_count`, `status_counts`, `avg_duration_ms`, `uptime_seconds`.

### Logging
- **Development**: Human-readable format (`%(asctime)s [%(levelname)s] %(name)s: %(message)s`)
- **Production** (`APP_ENV=production`): Single-line JSON with structured fields:
  ```json
  {"timestamp":"...","level":"INFO","logger":"...","message":"request","method":"GET","path":"/api/dfsecure/roles","status":200,"duration_ms":42.5,"request_id":"abc-123","client_ip":"10.0.0.1"}
  ```

### Correlation IDs
Every request gets an `X-Request-ID` header (UUID4). Pass your own via the request header to trace across services.

---

## 8. API Documentation

- **Swagger UI**: `http://localhost:8002/api/dfsecure/docs`
- **ReDoc**: `http://localhost:8002/api/dfsecure/redoc`
- **OpenAPI JSON**: `http://localhost:8002/api/dfsecure/openapi.json`

All endpoints require JWT Bearer authentication (shared with DASM platform).

---

## 9. Seed Data

```bash
# Seed role catalog (23 roles)
curl -X POST http://localhost:8002/api/dfsecure/roles/seed -H "Authorization: Bearer $TOKEN"

# Seed entity-role requirements (41 requirements)
curl -X POST http://localhost:8002/api/dfsecure/requirements/seed -H "Authorization: Bearer $TOKEN"

# Seed role profiles (13 profiles)
curl -X POST http://localhost:8002/api/dfsecure/role-profiles/seed -H "Authorization: Bearer $TOKEN"

# Seed SoD rules (10 rules)
curl -X POST http://localhost:8002/api/dfsecure/sod/rules/seed -H "Authorization: Bearer $TOKEN"
```

Data security templates are loaded from `dfsecure/seed_data/data_security_templates.json` (no API call needed — auto-loaded on startup).

---

## 10. Load Testing

```bash
pip install locust
locust -f dfsecure/tests/load/locustfile.py --host=http://localhost:8002

# Headless (CI)
locust -f dfsecure/tests/load/locustfile.py --host=http://localhost:8002 \
    --headless -u 50 -r 5 --run-time 2m
```

Set `DFSECURE_TEST_TOKEN` env var for authenticated endpoints.

---

## 11. Troubleshooting

| Symptom | Cause | Fix |
|---------|-------|-----|
| `503 Circuit breaker open` | Oracle connection failing repeatedly | Wait 60s for auto-recovery, or check Oracle pod URL |
| `429 Rate limited` | Too many requests to Oracle | Reduce concurrency or increase rate limit setting |
| Redis `disconnected` in health | Redis unreachable | Check `REDIS_HOST`, `REDIS_PASSWORD` |
| `degraded` health status | DB or Redis not connected | Check PostgreSQL and Redis containers |
| Celery worker `offline` | Worker container not running | `docker compose up -d dfsecure-worker` |
| Migration fails | Stale revision | Run `alembic current`, then `alembic upgrade head` |
