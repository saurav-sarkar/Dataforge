---
name: docker-ops
description: Docker Compose operations for DataForge AI services. Use when starting, stopping, debugging, or managing Docker containers, checking service health, viewing logs, or troubleshooting container issues. Triggers on "docker", "container", "start services", "check logs", "service down", or "rebuild".
---

# Docker Operations — DataForge AI

## Service Map
| Service | Container | Port(s) | Health Check |
|---------|-----------|---------|--------------|
| Platform DB | df-dasm-postgres | 5432 | pg_isready |
| Client Data DB | df-dasm-postgres-clientdata | 5433→5432 | pg_isready |
| Redis | df-dasm-redis | 6379 | redis-cli ping |
| MinIO | df-dasm-minio | 9000, 9001 | curl /minio/health/live |
| API | df-dasm-api | 8000 | curl /health |
| Worker | df-dasm-worker | — | celery inspect ping |
| Flower | df-dasm-flower | 5555 | — |
| Prometheus | df-dasm-prometheus | 9091→9090 | — |
| Grafana | df-dasm-grafana | 3000 | — |
| Elasticsearch | df-dasm-elasticsearch | 9200 | curl /_cluster/health |
| Nginx | df-dasm-nginx | 80, 443 | — |

## Common Commands
```bash
# Start everything
docker compose up -d

# Start core services only (for development)
docker compose up -d postgres postgres-clientdata redis minio api

# Rebuild API after code changes
docker compose up -d --build api

# Rebuild worker after code changes  
docker compose up -d --build worker

# View logs
docker compose logs -f api
docker compose logs -f worker
docker compose logs --tail=50 api

# Check service status
docker compose ps

# Execute command in container
docker exec -it df-dasm-api bash
docker exec -it df-dasm-api alembic upgrade head
docker exec -it df-dasm-api python -c "from src.core.database import engine; print('DB OK')"

# Stop everything
docker compose down

# Nuclear reset (removes volumes — DATA LOSS)
docker compose down -v
```

## Debugging Checklist
When a service is unhealthy or not starting:

1. **Check container status**: `docker compose ps`
2. **Check logs**: `docker compose logs --tail=100 <service>`
3. **Check health**: `docker inspect --format='{{.State.Health.Status}}' <container>`
4. **Check network**: `docker network inspect dataforgeai-net`
5. **Check env vars**: `docker exec <container> env | grep -i <var>`

## Common Issues & Fixes

### Redis AUTH error
```
NOAUTH Authentication required
```
Fix: Ensure REDIS_PASSWORD in .env matches and Redis URL includes password:
`redis://:${REDIS_PASSWORD}@redis:6379/0`

### PostgreSQL connection refused
Check: Is the container healthy? `docker compose ps postgres`
Fix: Wait for healthcheck, then retry. Or: `docker compose restart postgres`

### MinIO bucket not found
Fix: Bucket is auto-created by API entrypoint. If missing:
```bash
docker exec -it df-dasm-minio mc alias set local http://localhost:9000 minioadmin minioadmin
docker exec -it df-dasm-minio mc mb local/dataforge-files
```

### API can't reach DB inside Docker
Inside Docker, use service names: `postgres:5432` not `localhost:5432`
From host machine, use: `localhost:5432`

### Worker not picking up tasks
```bash
docker compose logs -f worker
docker exec -it df-dasm-worker celery -A src.workers.celery_app inspect active
docker exec -it df-dasm-worker celery -A src.workers.celery_app inspect ping
```

## Development Workflow
1. Edit code locally (mounted via volumes in docker-compose.yml)
2. API uses `./src:/app/src:ro` mount — code changes visible without rebuild
3. For dependency changes (requirements.txt), rebuild: `docker compose up -d --build api worker`
4. Run migrations after model changes: `docker exec -it df-dasm-api alembic upgrade head`
5. Check API health: `curl http://localhost:8000/health`
6. View Swagger docs: `http://localhost:8000/docs`
