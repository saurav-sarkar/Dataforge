# DataForge AI — df-DASM Module

## Project Overview
Intelligent Data Conversion & Governance Workbench for enterprise ERP migrations (Oracle Fusion).
Manages the full data conversion lifecycle: acquisition → profiling → cleansing → enrichment → load → reconciliation → sign-off.

## Architecture
- **Dual-database**: Platform DB (configs, users, audit) + Client Data DB (customer data, isolated)
- **Backend**: FastAPI + SQLAlchemy 2.0 + Alembic migrations + PostgreSQL 17
- **Task queue**: Celery workers + Redis broker
- **Storage**: MinIO (S3-compatible) for file objects
- **Frontend**: React + TypeScript (in `frontend/`)
- **Auth**: JWT (HS256) with Auth0 integration planned
- **Containerized**: Docker Compose orchestration

## Project Hierarchy (Critical)
Project → Wave → OpCos → Entities → Sub-Entities → Batches → Files
This hierarchy is enforced through junction tables: wave_opco_assignments, wave_entity_assignments.

## Directory Structure
```
src/models/          — SQLAlchemy models (one file per entity)
src/core/database.py — DB engine, session factories (platform + client)
src/core/            — Config, security, logging, MinIO client
src/workers/         — Celery tasks and app config
schemas/             — Pydantic request/response schemas
services/            — Business logic layer (one file per domain)
api/v1/endpoints/    — FastAPI route handlers
api/v1/router.py     — Central router that includes all endpoint routers
api/dependencies/    — Auth dependency injection
migrations/versions/ — Alembic migration scripts
migrations/seed_data/— JSON seed data files
config/              — Prometheus, Grafana, Logstash configs
docker/              — Dockerfiles for api, worker, nginx
tests/e2e/           — End-to-end tests (PowerShell scripts)
tests/unit/          — Unit tests
tests/integration/   — Integration tests
frontend/            — React TypeScript app
```

## Commands
- `docker compose up -d` — Start all services
- `docker compose up -d postgres postgres-clientdata redis minio` — Start infra only
- `docker compose logs -f api` — Tail API logs
- `docker exec -it df-dasm-api alembic upgrade head` — Run Platform DB migrations
- `docker exec -it df-dasm-api alembic -c migrations/clientdata/alembic.ini upgrade head` — Run Client Data DB migrations
- `docker exec -it df-dasm-api alembic revision --autogenerate -m "description"` — New Platform migration
- `docker exec -it df-dasm-api alembic -c migrations/clientdata/alembic.ini revision --autogenerate -m "description"` — New Client Data migration
- `docker exec -it df-dasm-api python -m pytest tests/ -v` — Run tests
- `curl http://localhost:8000/health` — Health check
- `curl http://localhost:8000/docs` — Swagger UI

## Code Patterns
- **Models**: Platform DB models inherit from `Base`, Client Data DB models inherit from `ClientDataBase` (both in `src/models/base.py`)
- **Schemas**: Pydantic v2 with `model_config = ConfigDict(from_attributes=True)`
- **Services**: Take `db` (platform) + optional `clientdata_db` session; raise HTTPException on errors
- **Endpoints**: Use `Depends(get_db)` for platform, `Depends(get_client_data_session)` for client data
- **Router pattern**: Each endpoint file defines `router = APIRouter(prefix="/...", tags=["..."])`, wired in `api/v1/router.py`
- **Cross-DB references**: No ForeignKey constraints across databases — use plain UUID columns + application-level validation (`services/cross_db_validation.py`)

## Database Connections
- Platform DB: `PLATFORM_DATABASE_URL` → configs, users, projects, waves, rules, audit, governance
- Client Data DB: `CLIENT_DATA_DATABASE_URL` → customer data tables + table registry (source/load/reference table definitions, mappings, field mapping details)
- Inside Docker: postgres:5432 (platform), postgres-clientdata:5432 (client)
- From host: localhost:5432 (platform), localhost:5433 (client)

## Dual-Database Model Separation
- **Platform DB** (`Base`): users, projects, waves, files, qualification, mapping governance (versions, approvals, tags, deployments), AI config
- **Client Data DB** (`ClientDataBase`): version_rows, cell_overrides, row_anomalies, column_profiles, source_table_definitions, load_table_definitions, reference_table_definitions, source_to_load_mappings, field_mapping_details
- **Alembic migrations**: `migrations/` for Platform DB, `migrations/clientdata/` for Client Data DB

## Important Notes
- NEVER commit `.env` — it contains real credentials
- Redis requires password authentication (`REDIS_PASSWORD` in .env)
- MinIO bucket `dataforge-files` is auto-created by entrypoint
- Entity types table is GLOBAL (no project_id) — managed under Global Settings
- Batch creation must validate wave→opco→entity assignment chain when wave_id is set
- All API endpoints are prefixed with `/api/v1/`
- Use `SQL_ECHO=true` in .env for query debugging (noisy — disable after)

## Design Documents (read on demand, don't embed)
- `docs/DataForgeAI_BRD.md` — Business Requirements Document
- `docs/DataForgeAI_Entity_Hierarchy_Refactoring_Design.md` — Entity hierarchy refactoring spec
- `docs/DataForgeAI_E2E_Frontend_Build_Plan_v2.md` — Frontend build plan with API mapping
- `docs/ClientData_DB_Separation_Plan.md` — Client Data DB separation plan (table registry migration)

## Testing
- E2E tests use PowerShell scripts against running Docker stack
- Unit tests use pytest with async fixtures
- Test database uses same schema, seeded with test data
- Golden path test file: DORSECustomers.xlsx (50 records, 23 columns)
