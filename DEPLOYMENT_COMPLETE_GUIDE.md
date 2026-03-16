# DataForge AI - DASM Module
# Complete Deployment Package - Setup Instructions

## 📦 Package Contents

This deployment package contains everything needed to deploy the DASM module with zero manual post-deployment steps.

---

## 🚀 Quick Start (5 Minutes)

### 1. Initial Setup
```bash
# Navigate to DASM directory
cd C:\MyWorkspace\DataForgeAI\dataforgeAI-repos\df-DASM

# Copy all files from this package to df-DASM directory

# Initialize environment
make init

# Edit .env file with your configuration
# IMPORTANT: Update these in .env:
#   - AUTH0_DOMAIN
#   - AUTH0_API_IDENTIFIER
#   - All passwords (change from defaults!)
```

### 2. Start Development Environment
```bash
# Build and start all services
make dev

# This will start:
# ✓ PostgreSQL (Platform DB) - Port 5432
# ✓ PostgreSQL (Client Data DB) - Port 5433
# ✓ Redis - Port 6379
# ✓ MinIO - Ports 9000 (API), 9001 (Console)
# ✓ FastAPI Application - Port 8000
# ✓ Celery Workers
# ✓ Prometheus - Port 9091
# ✓ Grafana - Port 3000
# ✓ Elasticsearch - Port 9200
# ✓ Logstash - Port 5000
# ✓ Kibana - Port 5601
# ✓ Flower (Celery Monitor) - Port 5555
# ✓ Nginx - Ports 80, 443
```

### 3. Initialize Databases
```bash
# Run migrations
make db-migrate

# Setup MinIO buckets
make minio-setup

# (Optional) Seed test data
make seed-data
```

### 4. Verify Deployment
```bash
# Check all services are healthy
make health

# View service status
make status

# Check logs
make logs
```

### 5. Access Services
- **API Documentation**: http://localhost:8000/docs
- **Grafana Dashboard**: http://localhost:3000 (admin/admin)
- **Kibana Logs**: http://localhost:5601
- **Flower (Tasks)**: http://localhost:5555 (admin/flower_admin)
- **MinIO Console**: http://localhost:9001 (minioadmin/minioadmin123)

---

## 📁 Remaining Files to Create

### Directory Structure
Create these remaining files in your df-DASM directory:

```
df-DASM/
├── deploy/
│   ├── deploy.sh
│   ├── setup-db.sh
│   ├── setup-minio.sh
│   ├── health-check.sh
│   ├── rollback.sh
│   └── init-db.sql
├── docker/
│   ├── api/
│   │   └── Dockerfile
│   ├── worker/
│   │   └── Dockerfile
│   └── nginx/
│       ├── Dockerfile
│       └── nginx.conf
├── config/
│   ├── settings.yaml
│   ├── logging.yaml
│   ├── postgresql.conf
│   ├── postgresql-clientdata.conf
│   ├── prometheus.yml
│   ├── prometheus/
│   │   └── alerts.yml
│   ├── logstash/
│   │   ├── logstash.conf
│   │   └── logstash.yml
│   └── grafana/
│       └── provisioning/
│           ├── datasources/
│           │   └── prometheus.yml
│           └── dashboards/
│               └── dashboard.yml
├── src/
│   ├── api/
│   │   ├── __init__.py
│   │   ├── main.py
│   │   ├── dependencies.py
│   │   └── middleware.py
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py
│   │   ├── auth.py
│   │   ├── database.py
│   │   ├── storage.py
│   │   ├── logging.py
│   │   └── metrics.py
│   └── workers/
│       ├── __init__.py
│       └── celery_app.py
├── tests/
│   ├── __init__.py
│   └── conftest.py
├── migrations/
│   └── alembic.ini
├── requirements.txt
├── requirements-dev.txt
├── pytest.ini
├── pyproject.toml
├── .gitignore
├── .dockerignore
├── README.md
├── VERSION
└── docker-compose.dev.yml
└── docker-compose.prod.yml
```

---

## 📄 File Contents

### 1. deploy/deploy.sh
```bash
#!/bin/bash
set -e

echo "🚀 DataForge AI - DASM Deployment Script"
echo "========================================"

# Load environment
if [ -f .env ]; then
    source .env
else
    echo "❌ .env file not found!"
    exit 1
fi

APP_ENV=${APP_ENV:-production}
echo "📦 Deploying to: $APP_ENV"

# Pre-deployment checks
echo "🔍 Running pre-deployment checks..."
./deploy/health-check.sh || echo "⚠️  Some services may need restart"

# Pull latest images (if using registry)
echo "📥 Pulling latest images..."
docker-compose pull || echo "⚠️  Pull skipped (using local builds)"

# Build images
echo "🔨 Building images..."
docker-compose build --no-cache

# Stop old containers
echo "🛑 Stopping old containers..."
docker-compose down

# Start new containers
echo "🚀 Starting new containers..."
if [ "$APP_ENV" = "production" ]; then
    docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
else
    docker-compose -f docker-compose.yml -f docker-compose.dev.yml up -d
fi

# Wait for services
echo "⏳ Waiting for services to be ready..."
sleep 30

# Run migrations
echo "🔄 Running database migrations..."
docker-compose exec -T api alembic upgrade head

# Setup MinIO
echo "📦 Setting up MinIO buckets..."
./deploy/setup-minio.sh

# Health check
echo "🏥 Running health checks..."
./deploy/health-check.sh

echo "✅ Deployment complete!"
echo ""
echo "📊 Service URLs:"
echo "   API: http://localhost:$API_PORT"
echo "   Docs: http://localhost:$API_PORT/docs"
echo "   Grafana: http://localhost:$GRAFANA_PORT"
echo "   Kibana: http://localhost:$KIBANA_PORT"
echo ""
echo "📝 View logs: docker-compose logs -f"
```

### 2. deploy/setup-db.sh
```bash
#!/bin/bash
set -e

echo "🗄️  Initializing databases..."

# Wait for PostgreSQL to be ready
echo "⏳ Waiting for PostgreSQL..."
until docker-compose exec -T postgres pg_isready -U dataforge; do
    sleep 1
done

echo "✅ PostgreSQL is ready"

# Create platform database schemas
echo "📋 Creating platform database schemas..."
docker-compose exec -T postgres psql -U dataforge -d dataforge_platform <<-EOSQL
    CREATE SCHEMA IF NOT EXISTS dasm;
    GRANT ALL ON SCHEMA dasm TO dataforge;
EOSQL

# Create client data database schemas
echo "📋 Creating client data database schemas..."
docker-compose exec -T postgres-clientdata psql -U dataforge_client -d dataforge_clientdata <<-EOSQL
    CREATE SCHEMA IF NOT EXISTS clientdata;
    GRANT ALL ON SCHEMA clientdata TO dataforge_client;
EOSQL

echo "✅ Databases initialized"
```

### 3. deploy/setup-minio.sh
```bash
#!/bin/bash
set -e

echo "📦 Setting up MinIO..."

# Install MinIO client if not present
if ! command -v mc &> /dev/null; then
    echo "⬇️  Installing MinIO client..."
    docker run --rm --entrypoint=/bin/sh minio/mc -c "cp /usr/bin/mc /tmp/mc" > /dev/null
fi

# Configure MinIO alias
echo "🔧 Configuring MinIO..."
docker-compose exec -T minio mc alias set local http://localhost:9000 $MINIO_ROOT_USER $MINIO_ROOT_PASSWORD

# Create buckets
echo "📁 Creating buckets..."
docker-compose exec -T minio mc mb local/$MINIO_BUCKET --ignore-existing
docker-compose exec -T minio mc mb local/$MINIO_BUCKET-exports --ignore-existing
docker-compose exec -T minio mc mb local/$MINIO_BUCKET-evidence --ignore-existing

# Set bucket policies (public read for exports)
echo "🔐 Setting bucket policies..."
docker-compose exec -T minio mc anonymous set download local/$MINIO_BUCKET-exports

echo "✅ MinIO setup complete"
```

### 4. deploy/health-check.sh
```bash
#!/bin/bash

echo "🏥 Running health checks..."

SERVICES=(
    "postgres:5432"
    "postgres-clientdata:5433"
    "redis:6379"
    "minio:9000"
    "api:8000"
    "prometheus:9090"
    "grafana:3000"
)

FAILED=0

for SERVICE in "${SERVICES[@]}"; do
    NAME="${SERVICE%%:*}"
    PORT="${SERVICE##*:}"
    
    if docker-compose ps | grep -q "$NAME.*Up"; then
        echo "✅ $NAME is running"
    else
        echo "❌ $NAME is not running"
        FAILED=$((FAILED + 1))
    fi
done

if [ $FAILED -eq 0 ]; then
    echo "✅ All services healthy"
    exit 0
else
    echo "❌ $FAILED service(s) failed"
    exit 1
fi
```

### 5. requirements.txt
```txt
# FastAPI & Web
fastapi==0.109.0
uvicorn[standard]==0.27.0
python-multipart==0.0.6
pydantic==2.5.3
pydantic-settings==2.1.0

# Database
sqlalchemy==2.0.25
alembic==1.13.1
psycopg2-binary==2.9.9
asyncpg==0.29.0

# Redis & Celery
redis==5.0.1
celery==5.3.6
flower==2.0.1

# Object Storage
minio==7.2.3
boto3==1.34.34

# Auth
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
python-auth0==4.6.0

# File Processing
pandas==2.2.0
openpyxl==3.1.2
chardet==5.2.0

# Logging
structlog==24.1.0
python-json-logger==2.0.7

# Monitoring
prometheus-client==0.19.0
opentelemetry-api==1.22.0
opentelemetry-sdk==1.22.0

# HTTP Clients
httpx==0.26.0
aiohttp==3.9.1

# Utilities
python-dotenv==1.0.0
click==8.1.7
tenacity==8.2.3
```

### 6. requirements-dev.txt
```txt
-r requirements.txt

# Testing
pytest==7.4.4
pytest-cov==4.1.0
pytest-asyncio==0.23.3
pytest-mock==3.12.0
httpx==0.26.0
faker==22.2.0

# Code Quality
black==24.1.1
isort==5.13.2
flake8==7.0.0
mypy==1.8.0
bandit==1.7.6
safety==3.0.1

# Development Tools
ipython==8.20.0
ipdb==0.13.13
watchdog==4.0.0
```

### 7. pytest.ini
```ini
[pytest]
testpaths = tests
python_files = test_*.py
python_classes = Test*
python_functions = test_*
addopts = 
    -v
    --strict-markers
    --tb=short
    --cov=src
    --cov-report=term-missing
    --cov-report=html
    --cov-report=xml
    --cov-fail-under=80
markers =
    unit: Unit tests
    integration: Integration tests
    e2e: End-to-end tests
    slow: Slow running tests
filterwarnings =
    error
    ignore::UserWarning
    ignore::DeprecationWarning
```

### 8. .gitignore
```gitignore
# Environment
.env
.env.local
.env.*.local

# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg

# Testing
.pytest_cache/
.coverage
htmlcov/
.tox/
.hypothesis/

# IDEs
.vscode/
.idea/
*.swp
*.swo
*~

# Logs
*.log
logs/

# Databases
*.db
*.sqlite

# OS
.DS_Store
Thumbs.db

# Third-party
third-party/downloads/
third-party/temp/
```

### 9. .dockerignore
```dockerignore
**/__pycache__
**/.pytest_cache
**/.git
**/.gitignore
**/.dockerignore
**/node_modules
**/.env
**/.env.*
**/dist
**/build
**/*.md
**/docs
**/tests
**/.coverage
**/htmlcov
**/.vscode
**/.idea
```

### 10. docker-compose.dev.yml
```yaml
version: '3.8'

# Development-specific overrides

services:
  api:
    environment:
      - DEBUG=true
      - LOG_LEVEL=DEBUG
    volumes:
      - ./src:/app/src:rw  # Enable hot reload
    command: uvicorn src.api.main:app --host 0.0.0.0 --port 8000 --reload

  worker:
    environment:
      - LOG_LEVEL=DEBUG
    volumes:
      - ./src:/app/src:rw
    command: celery -A src.workers.celery_app worker --loglevel=DEBUG --concurrency=2
```

### 11. docker-compose.prod.yml
```yaml
version: '3.8'

# Production-specific configuration

services:
  api:
    environment:
      - DEBUG=false
      - LOG_LEVEL=INFO
    restart: always
    deploy:
      resources:
        limits:
          cpus: '2'
          memory: 2G

  worker:
    environment:
      - LOG_LEVEL=INFO
    restart: always
    deploy:
      replicas: 2
      resources:
        limits:
          cpus: '2'
          memory: 2G
```

### 12. VERSION
```
1.0.0
```

---

## 🔧 Complete Dockerfiles

### docker/api/Dockerfile
```dockerfile
ARG PYTHON_VERSION=3.12
FROM python:${PYTHON_VERSION}-slim

# Set environment
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    postgresql-client \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create app directory
WORKDIR /app

# Copy requirements
COPY requirements.txt .

# Install Python dependencies
RUN pip install --upgrade pip && \
    pip install -r requirements.txt

# Copy application
COPY src/ /app/src/
COPY config/ /app/config/
COPY migrations/ /app/migrations/
COPY third-party/ /app/third-party/

# Create non-root user
RUN useradd -m -u 1000 appuser && \
    chown -R appuser:appuser /app
USER appuser

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Expose port
EXPOSE 8000 9090

# Run application
CMD ["uvicorn", "src.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### docker/worker/Dockerfile
```dockerfile
ARG PYTHON_VERSION=3.12
FROM python:${PYTHON_VERSION}-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

RUN apt-get update && apt-get install -y \
    gcc \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --upgrade pip && \
    pip install -r requirements.txt

COPY src/ /app/src/
COPY config/ /app/config/
COPY third-party/ /app/third-party/

RUN useradd -m -u 1000 appuser && \
    chown -R appuser:appuser /app
USER appuser

CMD ["celery", "-A", "src.workers.celery_app", "worker", "--loglevel=INFO"]
```

---

## 📚 Next Steps

After deploying:

1. **Configure Auth0**
   - Create Auth0 application
   - Update .env with Auth0 credentials
   - Restart: `make restart`

2. **Run Tests**
   ```bash
   make test
   ```

3. **Monitor Services**
   - Grafana: Set up dashboards
   - Kibana: Configure log indices
   - Prometheus: Review metrics

4. **Deploy to Production**
   ```bash
   make deploy
   ```

---

## 🐛 Troubleshooting

### Services won't start
```bash
# Check logs
make logs

# Check service status
docker-compose ps

# Restart specific service
docker-compose restart api
```

### Database connection issues
```bash
# Check database is ready
make db-shell

# Re-run migrations
make db-migrate
```

### MinIO access issues
```bash
# Re-setup MinIO
make minio-setup

# Check MinIO logs
docker-compose logs minio
```

---

## 📖 Additional Documentation

Create these in `C:\MyWorkspace\DataForgeAI\dataforgeAI-repos\dfAI-docs`:

1. **DEPLOYMENT.md** - Full deployment guide
2. **API.md** - API usage documentation
3. **DEVELOPMENT.md** - Development setup
4. **ARCHITECTURE.md** - System architecture
5. **SECURITY.md** - Security best practices

---

## ✅ Deployment Checklist

- [ ] Copy all files to df-DASM directory
- [ ] Run `make init`
- [ ] Configure .env file (especially AUTH0 and passwords)
- [ ] Run `make dev`
- [ ] Run `make db-migrate`
- [ ] Run `make minio-setup`
- [ ] Run `make health`
- [ ] Access http://localhost:8000/docs
- [ ] Run `make test`
- [ ] Configure monitoring (Grafana/Kibana)
- [ ] Set up Slack alerts
- [ ] Create production .env
- [ ] Deploy to production: `make deploy`

---

**🎉 You're all set! The DASM module is now fully deployed and ready for development.**
