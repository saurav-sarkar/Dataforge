---
name: debug-logs
description: Debug and troubleshoot DataForge AI backend issues. Use when diagnosing errors, checking logs, debugging API failures, investigating database issues, or troubleshooting integration problems. Triggers on "error", "not working", "debug", "fix", "500 error", "failing", "check logs", or "why is X broken".
---

# Debug & Troubleshoot — DataForge AI

## Step 1: Identify the Layer
Ask: Where is the failure occurring?
- **API response error** → Check API logs
- **Task never completes** → Check worker logs + Redis
- **Database error** → Check DB connection + migration status
- **File upload fails** → Check MinIO + API logs
- **Frontend 401/403** → Check JWT token + auth config

## Step 2: Gather Logs
```bash
# API server logs (most common)
docker compose logs --tail=200 api 2>&1 | grep -i "error\|exception\|traceback"

# Worker logs (for Celery tasks)
docker compose logs --tail=200 worker 2>&1 | grep -i "error\|exception"

# Database logs
docker compose logs --tail=100 postgres

# All services at once
docker compose logs --tail=50

# Follow logs in real-time
docker compose logs -f api worker
```

## Step 3: Common Error Patterns

### SQLAlchemy / Database Errors
```
sqlalchemy.exc.OperationalError: could not connect to server
```
→ Database container not ready. Check: `docker compose ps postgres`
→ Fix: `docker compose restart postgres && sleep 5 && docker exec -it df-dasm-api alembic upgrade head`

```
sqlalchemy.exc.ProgrammingError: relation "xxx" does not exist
```
→ Missing migration. Fix: `docker exec -it df-dasm-api alembic upgrade head`

```
sqlalchemy.exc.IntegrityError: duplicate key value violates unique constraint
```
→ Data conflict. Check the unique constraint name for which columns conflict.

### Pydantic Validation Errors
```
pydantic_core._pydantic_core.ValidationError: X validation errors
```
→ Request body doesn't match schema. Check the field types and required fields in the schema.

### Redis / Celery Errors
```
redis.exceptions.AuthenticationError: Client sent AUTH, but no password is set
```
→ Redis password mismatch. Check `REDIS_PASSWORD` in .env matches Redis container config.

```
celery.exceptions.NotRegistered: 'src.workers.xxx'
```
→ Task not imported. Check `src/workers/__init__.py` imports the task module.

### MinIO / File Storage Errors
```
S3Error: NoSuchBucket
```
→ Bucket not created. Fix: Check API entrypoint.sh creates the bucket, or create manually.

### Import / Module Errors
```
ModuleNotFoundError: No module named 'xxx'
```
→ Missing from requirements.txt, or PYTHONPATH not set. In Docker, PYTHONPATH should be `/app`.

## Step 4: Test Specific Endpoints
```bash
# Health check
curl -s http://localhost:8000/health | python -m json.tool

# Login and get token
TOKEN=$(curl -s -X POST http://localhost:8000/api/v1/users/login \
  -H "Content-Type: application/json" \
  -d '{"username":"Admin","password":"Admin"}' | python -m json.tool | grep access_token | cut -d'"' -f4)

# Use token
curl -s -H "Authorization: Bearer $TOKEN" http://localhost:8000/api/v1/projects/ | python -m json.tool

# Test specific endpoint
curl -s -X POST http://localhost:8000/api/v1/my-endpoint/ \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"field": "value"}' | python -m json.tool
```

## Step 5: Database Inspection
```bash
# Connect to platform DB
docker exec -it df-dasm-postgres psql -U dataforge -d dataforge_platform

# Inside psql:
\dt                          -- list tables
\d table_name                -- describe table
SELECT count(*) FROM table_name;
SELECT * FROM table_name LIMIT 5;
SELECT * FROM alembic_version;  -- check migration version

# Connect to client data DB
docker exec -it df-dasm-postgres-clientdata psql -U dataforge_client -d dataforge_clientdata
```

## Step 6: Enable Verbose Logging
Set in .env temporarily:
```
SQL_ECHO=true    # Prints all SQL queries
LOG_LEVEL=DEBUG  # Verbose application logging
```
Then rebuild: `docker compose up -d --build api`

## Resolution Checklist
- [ ] Identified which service/layer has the error
- [ ] Read the full traceback (not just the last line)
- [ ] Checked if migration is up to date
- [ ] Verified .env values match what containers expect
- [ ] Tested the endpoint directly with curl
- [ ] Checked if the issue reproduces consistently
