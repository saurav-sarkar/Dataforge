#!/bin/bash
# ============================================================================
# DFSecure Worker — Container Entrypoint
# Wait for Redis + Platform DB → Start Celery worker
# ============================================================================

set -e
set -o pipefail

export TERM=${TERM:-xterm}

# Colors
if [ -n "$TERM" ] && [ "$TERM" != "dumb" ]; then
    GREEN='\033[0;32m'
    YELLOW='\033[1;33m'
    BLUE='\033[0;34m'
    CYAN='\033[0;36m'
    RED='\033[0;31m'
    NC='\033[0m'
else
    GREEN='' YELLOW='' BLUE='' CYAN='' RED='' NC=''
fi

log_info()    { echo -e "${CYAN}[DFSecure-Worker] ${1}${NC}"; }
log_success() { echo -e "${GREEN}[DFSecure-Worker] ${1}${NC}"; }
log_warning() { echo -e "${YELLOW}[DFSecure-Worker] ${1}${NC}"; }
log_error()   { echo -e "${RED}[DFSecure-Worker] ${1}${NC}"; }

# ============================================================================
# 1. WAIT FOR REDIS
# ============================================================================
log_info "Waiting for Redis..."

REDIS_HOST=${REDIS_HOST:-redis}
REDIS_PORT=${REDIS_PORT:-6379}
REDIS_PASSWORD=${REDIS_PASSWORD:-}
MAX_RETRIES=30
RETRY_COUNT=0

while true; do
    if [ -n "$REDIS_PASSWORD" ]; then
        if redis-cli -h "$REDIS_HOST" -p "$REDIS_PORT" -a "$REDIS_PASSWORD" --no-auth-warning ping 2>/dev/null | grep -q PONG; then
            break
        fi
    else
        if redis-cli -h "$REDIS_HOST" -p "$REDIS_PORT" ping 2>/dev/null | grep -q PONG; then
            break
        fi
    fi

    RETRY_COUNT=$((RETRY_COUNT + 1))
    if [ $RETRY_COUNT -ge $MAX_RETRIES ]; then
        log_error "Redis not ready after ${MAX_RETRIES} attempts"
        exit 1
    fi
    log_info "Waiting for Redis... (${RETRY_COUNT}/${MAX_RETRIES})"
    sleep 2
done

log_success "Redis is ready!"

# ============================================================================
# 2. WAIT FOR PLATFORM DB
# ============================================================================
log_info "Waiting for Platform DB..."

RETRY_COUNT=0
while ! pg_isready -h postgres -p 5432 -U dataforge -d dataforge_platform > /dev/null 2>&1; do
    RETRY_COUNT=$((RETRY_COUNT + 1))
    if [ $RETRY_COUNT -ge $MAX_RETRIES ]; then
        log_error "Platform DB not ready after ${MAX_RETRIES} attempts"
        exit 1
    fi
    log_info "Waiting for Platform DB... (${RETRY_COUNT}/${MAX_RETRIES})"
    sleep 2
done

log_success "Platform DB is ready!"

# ============================================================================
# 3. VERIFY CRITICAL FILES
# ============================================================================
cd /app/dfsecure

if [ ! -f "celeryconfig.py" ]; then
    log_error "celeryconfig.py not found!"
    exit 1
fi

if [ ! -f "src/workers/celery_app.py" ]; then
    log_error "src/workers/celery_app.py not found!"
    exit 1
fi

log_success "All critical files verified"

# ============================================================================
# 4. START CELERY WORKER
# ============================================================================
CELERY_QUEUES=${CELERY_QUEUES:-dfsecure}
CELERY_CONCURRENCY=${CELERY_CONCURRENCY:-2}
CELERY_WORKER_NAME=${CELERY_WORKER_NAME:-dfsecure-worker-1}
LOG_LEVEL=${LOG_LEVEL:-INFO}

log_success "Starting DFSecure Celery worker..."
log_info "  Queues: ${CELERY_QUEUES}"
log_info "  Concurrency: ${CELERY_CONCURRENCY}"
log_info "  Worker name: ${CELERY_WORKER_NAME}"
log_info "  Log level: ${LOG_LEVEL}"

CELERY_BEAT=${CELERY_BEAT:-true}
BEAT_FLAG=""
if [ "$CELERY_BEAT" = "true" ]; then
    BEAT_FLAG="-B"
    log_info "  Beat scheduler: ENABLED (embedded)"
fi

exec celery -A src.workers.celery_app worker \
    -Q "${CELERY_QUEUES}" \
    --loglevel="${LOG_LEVEL}" \
    --concurrency="${CELERY_CONCURRENCY}" \
    --hostname="${CELERY_WORKER_NAME}@%h" \
    --max-tasks-per-child="${CELERY_MAX_TASKS_PER_CHILD:-200}" \
    --time-limit="${DFSECURE_TASK_TIME_LIMIT:-600}" \
    --soft-time-limit="${DFSECURE_TASK_SOFT_TIME_LIMIT:-540}" \
    $BEAT_FLAG
