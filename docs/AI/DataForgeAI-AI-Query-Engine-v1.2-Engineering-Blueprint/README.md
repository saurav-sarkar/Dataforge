# DataForge AI Query Engine™ — Engineering Blueprint (v1.2)

This package is a **starter engineering blueprint** for the final-phase module:
**DataForge AI Query Engine™** (DFMiner add-on).

It includes:
- FastAPI service skeleton
- Docker Compose (PostgreSQL + PGVector + API)
- PGVector schema (SQL init + optional Alembic placeholder)
- Vanna integration (pluggable provider)
- Initial API endpoints (generate / validate / execute / explain / train / feedback)

> Notes:
> - This blueprint runs as an **independent microservice** (`df-ai-query`).
> - For production, wire `execute` to your existing DFMiner executor or enforce strict DB roles (read-only).

## Quick start

1) Update `.env` (copy from `.env.example`)
2) Start stack:
```bash
docker compose up -d --build
```
3) Open docs:
- http://localhost:8091/docs

## Services

- `df-ai-query` (FastAPI)
- `postgres` (PostgreSQL with pgvector)
- `redis` (optional; enabled in compose; used for caching/rate-limits later)

## Key endpoints (v1.2)

- `GET /health`
- `POST /api/ai/generate-sql`
- `POST /api/ai/validate-sql`
- `POST /api/ai/execute`
- `POST /api/ai/explain`
- `POST /api/ai/train` (admin/steward)
- `POST /api/ai/feedback`

## Security expectations

- Enforce SELECT-only at validator gate.
- Enforce LIMIT and timeout.
- Filter schema context docs by RBAC (hook provided).
- Use a DB user with **read-only** privileges.

## Folder structure

```text
.
├─ docker-compose.yml
├─ df-ai-query/
│  ├─ Dockerfile
│  ├─ requirements.txt
│  └─ app/
│     ├─ main.py
│     ├─ api/
│     │  ├─ routes_ai.py
│     │  └─ schemas.py
│     ├─ core/
│     │  ├─ config.py
│     │  └─ logging.py
│     ├─ db/
│     │  ├─ session.py
│     │  └─ pgvector_schema.sql
│     ├─ models/
│     │  └─ embeddings.py
│     └─ services/
│        ├─ schema_context.py
│        ├─ sql_validator.py
│        ├─ executor.py
│        └─ vanna_engine.py
└─ .env.example
```
