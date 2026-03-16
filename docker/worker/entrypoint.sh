#!/bin/bash
set -e

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🚀 DataForge AI - Celery Worker Starting..."
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "ℹ️  Container: Celery Worker"
echo "ℹ️  Date: $(date -u '+%Y-%m-%d %H:%M:%S UTC')"
echo "ℹ️  Python: $(python --version)"
echo ""

# Wait for Redis
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "⏳ Waiting for Redis..."
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

REDIS_HOST="${REDIS_HOST:-redis}"
REDIS_PORT="${REDIS_PORT:-6379}"

if [ -n "$REDIS_PASSWORD" ]; then
    until redis-cli -h "$REDIS_HOST" -p "$REDIS_PORT" -a "$REDIS_PASSWORD" ping > /dev/null 2>&1; do
        echo "⏳ Redis is unavailable - waiting..."
        sleep 2
    done
else
    until redis-cli -h "$REDIS_HOST" -p "$REDIS_PORT" ping > /dev/null 2>&1; do
        echo "⏳ Redis is unavailable - waiting..."
        sleep 2
    done
fi

echo "✅ Redis is ready!"
echo ""

# Wait for PostgreSQL Platform DB
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "⏳ Waiting for PostgreSQL Platform DB..."
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

POSTGRES_HOST="${POSTGRES_HOST:-postgres}"
POSTGRES_PORT="${POSTGRES_PORT:-5432}"

until pg_isready -h "$POSTGRES_HOST" -p "$POSTGRES_PORT" > /dev/null 2>&1; do
    echo "⏳ Platform DB is unavailable - waiting..."
    sleep 2
done

echo "✅ Platform DB is ready!"
echo ""

# Verify critical files exist
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "📂 Verifying Critical Files..."
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

if [ -f "/app/celeryconfig.py" ]; then
    echo "✅ Found: /app/celeryconfig.py"
else
    echo "❌ ERROR: /app/celeryconfig.py not found!"
    echo "   This file is required for Celery configuration"
    echo "   Check Dockerfile copies it or docker-compose mounts it"
    exit 1
fi

if [ -f "/app/src/workers/celery_app.py" ]; then
    echo "✅ Found: /app/src/workers/celery_app.py"
else
    echo "❌ ERROR: /app/src/workers/celery_app.py not found!"
    exit 1
fi

echo ""

# ════════════════════════════════════════════════════════════════
# 🔧 FIX: Define ALL queues the worker should listen to
# ════════════════════════════════════════════════════════════════
CELERY_QUEUES="${CELERY_QUEUES:-default,data_cleaning,osm_validation,transformation,profiling,schema_extraction,validation,data_load,discovery,teams,mentions}"

# Display configuration
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "⚙️  Celery Worker Configuration"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "   Worker Name: ${CELERY_WORKER_NAME:-dasm-worker-1}"
echo "   Concurrency: ${CELERY_CONCURRENCY:-4}"
echo "   Max Tasks Per Child: ${CELERY_MAX_TASKS_PER_CHILD:-100}"
echo "   Task Time Limit: ${CELERY_TASK_TIME_LIMIT:-600}s"
echo "   Log Level: ${LOG_LEVEL:-INFO}"
echo "   🔧 Queues: ${CELERY_QUEUES}"
echo ""

# Test Celery app import
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🧪 Testing Celery App Import..."
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

python -c "from src.workers.celery_app import celery_app; print('✅ Celery app imported successfully')" || {
    echo "❌ Failed to import Celery app"
    echo "   Check src/workers/celery_app.py exists"
    exit 1
}

echo ""

# Start Celery worker
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🎯 Starting Celery Worker..."
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# ════════════════════════════════════════════════════════════════
# 🔧 FIX: Added -Q flag to specify which queues to consume from
# ════════════════════════════════════════════════════════════════
exec celery -A src.workers.celery_app worker \
    -Q "${CELERY_QUEUES}" \
    --loglevel="${LOG_LEVEL:-INFO}" \
    --concurrency="${CELERY_CONCURRENCY:-4}" \
    --hostname="${CELERY_WORKER_NAME:-dasm-worker-1}@%h" \
    --max-tasks-per-child="${CELERY_MAX_TASKS_PER_CHILD:-100}" \
    --time-limit="${CELERY_TASK_TIME_LIMIT:-600}" \
    --soft-time-limit="${CELERY_TASK_SOFT_TIME_LIMIT:-540}"
