#!/bin/bash
# ============================================================================
# DFMiner — Container Entrypoint
# Wait for Platform DB → Run Alembic migrations → Start Uvicorn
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

log_info()    { echo -e "${CYAN}[DFMiner] ${1}${NC}"; }
log_success() { echo -e "${GREEN}[DFMiner] ${1}${NC}"; }
log_warning() { echo -e "${YELLOW}[DFMiner] ${1}${NC}"; }
log_error()   { echo -e "${RED}[DFMiner] ${1}${NC}"; }

# ============================================================================
# 1. WAIT FOR PLATFORM DB
# ============================================================================
log_info "Waiting for Platform DB..."

MAX_RETRIES=30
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
# 2. ENSURE VERSION TABLE HAS CORRECT COLUMN SIZE
# ============================================================================
# Alembic's version_num_length=255 only works on CREATE, not existing tables.
# Pre-create or alter the version table to avoid VARCHAR(32) truncation errors.
log_info "Ensuring dfminer_alembic_version table is ready..."

python -c "
import os, sqlalchemy as sa
url = os.environ.get('PLATFORM_DATABASE_URL', 'postgresql://dataforge:dataforge_secure_password_change_me@postgres:5432/dataforge_platform')
engine = sa.create_engine(url)
with engine.connect() as conn:
    # Check if table exists
    exists = conn.execute(sa.text(
        \"SELECT 1 FROM information_schema.tables WHERE table_name = 'dfminer_alembic_version'\"
    )).scalar()
    if exists:
        # Alter column to VARCHAR(255) if it's smaller
        conn.execute(sa.text('ALTER TABLE dfminer_alembic_version ALTER COLUMN version_num TYPE VARCHAR(255)'))
        conn.commit()
        print('Altered dfminer_alembic_version.version_num to VARCHAR(255)')
    else:
        # Pre-create with correct size so Alembic finds it ready
        conn.execute(sa.text('CREATE TABLE dfminer_alembic_version (version_num VARCHAR(255) NOT NULL)'))
        conn.commit()
        print('Created dfminer_alembic_version with VARCHAR(255)')
engine.dispose()
" 2>&1 && log_success "Version table ready!" || log_warning "Version table check skipped (non-fatal)"

# ============================================================================
# 3. RUN ALEMBIC MIGRATIONS
# ============================================================================
log_info "Running DFMiner migrations..."

cd /app/dfminer

if [ -d "migrations/versions" ]; then
    MIGRATION_COUNT=$(find migrations/versions -name "*.py" -type f 2>/dev/null | wc -l)
    log_info "Found ${MIGRATION_COUNT} migration scripts"

    if alembic upgrade head 2>&1 | tee /tmp/dfminer_alembic.log; then
        log_success "Migrations completed successfully!"
    else
        log_error "Migration failed! Check /tmp/dfminer_alembic.log"
        cat /tmp/dfminer_alembic.log
        exit 1
    fi
else
    log_warning "No migrations directory found, skipping..."
fi

# ============================================================================
# 4. START UVICORN
# ============================================================================
log_success "Starting DFMiner API on port 8001..."

WORKERS=${DFMINER_UVICORN_WORKERS:-2}

if [ "${APP_ENV}" = "development" ]; then
    log_info "Development mode: Auto-reload enabled"
    exec uvicorn main:app --host 0.0.0.0 --port 8001 --reload
else
    log_info "Production mode (${WORKERS} workers)"
    exec uvicorn main:app --host 0.0.0.0 --port 8001 --workers "${WORKERS}"
fi
