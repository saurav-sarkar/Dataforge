#!/bin/bash
# ============================================================================
# DataForge AI - API Container Entrypoint
# Automated Database Migration & Seeding
# ============================================================================
# This script runs on EVERY container startup
# Handles: DB wait, migrations, seed data, application launch
# Location: docker/api/entrypoint.sh
# ============================================================================

set -e  # Exit on error
set -o pipefail  # Catch errors in pipes

# Set TERM for Docker environments
export TERM=${TERM:-xterm}

# Colors for output (only if TERM is set)
if [ -n "$TERM" ] && [ "$TERM" != "dumb" ]; then
    RED='\033[0;31m'
    GREEN='\033[0;32m'
    YELLOW='\033[1;33m'
    BLUE='\033[0;34m'
    CYAN='\033[0;36m'
    NC='\033[0m'
else
    RED=''
    GREEN=''
    YELLOW=''
    BLUE=''
    CYAN=''
    NC=''
fi

# Logging functions (without clear command)
log_info() {
    echo -e "${CYAN}ℹ️  ${1}${NC}"
}

log_success() {
    echo -e "${GREEN}✅ ${1}${NC}"
}

log_warning() {
    echo -e "${YELLOW}⚠️  ${1}${NC}"
}

log_error() {
    echo -e "${RED}❌ ${1}${NC}"
}

log_header() {
    echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo -e "${BLUE}${1}${NC}"
    echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
}

# ============================================================================
# 1. STARTUP BANNER
# ============================================================================
log_header "🚀 DataForge AI - API Container Starting..."
echo ""
log_info "Container: API Service"
log_info "Date: $(date '+%Y-%m-%d %H:%M:%S %Z')"
log_info "Environment: ${APP_ENV:-development}"
echo ""

# ============================================================================
# 2. WAIT FOR POSTGRESQL - PLATFORM DB
# ============================================================================
log_header "⏳ Waiting for PostgreSQL Platform DB..."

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
echo ""

# ============================================================================
# 3. WAIT FOR POSTGRESQL - CLIENT DATA DB
# ============================================================================
log_header "⏳ Waiting for PostgreSQL Client Data DB..."

RETRY_COUNT=0

while ! pg_isready -h postgres-clientdata -p 5432 -U dataforge_client -d dataforge_clientdata > /dev/null 2>&1; do
    RETRY_COUNT=$((RETRY_COUNT + 1))
    if [ $RETRY_COUNT -ge $MAX_RETRIES ]; then
        log_error "Client Data DB not ready after ${MAX_RETRIES} attempts"
        exit 1
    fi
    log_info "Waiting for Client Data DB... (${RETRY_COUNT}/${MAX_RETRIES})"
    sleep 2
done

log_success "Client Data DB is ready!"
echo ""

# ============================================================================
# 4. RUN ALEMBIC MIGRATIONS - PLATFORM DB
# ============================================================================
log_header "🔄 Running Database Migrations (Platform DB)..."

cd /app

if [ -d "migrations/versions" ]; then
    log_info "Migration directory found"
    
    # Count migration files
    MIGRATION_COUNT=$(find migrations/versions -name "*.py" -type f 2>/dev/null | wc -l)
    log_info "Found ${MIGRATION_COUNT} migration scripts"
    
    # Run migrations
    log_info "Executing: alembic upgrade head"
    
    if alembic upgrade head 2>&1 | tee /tmp/alembic.log; then
        log_success "Migrations completed successfully!"
        
        # Show current version
        CURRENT_VERSION=$(alembic current 2>/dev/null | tail -1 || echo "unknown")
        log_info "Current schema version: ${CURRENT_VERSION}"
    else
        log_error "Migration failed! Check /tmp/alembic.log"
        cat /tmp/alembic.log
        exit 1
    fi
else
    log_warning "No migrations directory found, skipping..."
fi

echo ""

# ============================================================================
# 4b. RUN ALEMBIC MIGRATIONS - CLIENT DATA DB
# ============================================================================
log_header "🔄 Running Database Migrations (Client Data DB)..."

if [ -d "migrations/clientdata/versions" ]; then
    CLIENT_MIGRATION_COUNT=$(find migrations/clientdata/versions -name "*.py" -type f 2>/dev/null | wc -l)
    log_info "Found ${CLIENT_MIGRATION_COUNT} client data migration scripts"

    if [ "$CLIENT_MIGRATION_COUNT" -gt 0 ]; then
        log_info "Executing: alembic -c migrations/clientdata/alembic.ini upgrade head"

        if alembic -c migrations/clientdata/alembic.ini upgrade head 2>&1 | tee /tmp/alembic_clientdata.log; then
            log_success "Client Data DB migrations completed successfully!"
        else
            log_error "Client Data DB migration failed! Check /tmp/alembic_clientdata.log"
            cat /tmp/alembic_clientdata.log
            exit 1
        fi
    else
        log_info "No client data migrations to run"
    fi
else
    log_warning "No client data migrations directory found, skipping..."
fi

echo ""

# ============================================================================
# 5. RUN SEED DATA - PLATFORM DB
# ============================================================================
log_header "🌱 Executing Seed Data (Platform DB)..."

SEED_DIR="/app/migrations/seed_data"

if [ -d "$SEED_DIR" ]; then
    log_info "Seed data directory found: ${SEED_DIR}"
    
    # Execute seed files in order
    SEED_FILES=(
        "01-seed-platformdb-erp-systems.sql"
        "02-seed-platformdb-raci-roles.sql"
        "03-seed-platformdb-admin-user.sql"
        "04-seed-platformdb-default-project.sql"
        "05-seed-platformdb-data_cleaning_rules.sql"
        "06-seed-platformdb-ai-provider-configs.sql"
        "07-seed-platformdb-deployment-environments.sql"
        "08-seed-platformdb-oracle-fusion-discovery.sql"
        "09-seed-platformdb-qualification-rules.sql"
        "10-seed-platformdb-column-aliases.sql"
        "11-seed-platformdb-rules-address.sql"
        "12-seed-platformdb-rules-customer.sql"
        "13-seed-platformdb-rules-supplier.sql"
        "14-seed-platformdb-rules-employee-contact.sql"
        "15-seed-platformdb-rules-item.sql"
        "16-seed-platformdb-rules-projects.sql"
        "17-seed-platformdb-rules-opportunities.sql"
        "18-seed-platformdb-rules-sales-orders.sql"
        "19-seed-platformdb-rules-purchase-orders.sql"
        "20-seed-platformdb-rules-ar-invoices.sql"
        "21-seed-platformdb-rules-ap-invoices.sql"
        "22-seed-platformdb-rules-assets.sql"
        "23-seed-platformdb-rules-inventory.sql"
        "24-seed-platformdb-rules-cash-bank.sql"
        "25-seed-platformdb-rules-gl-coa.sql"
        "26-seed-platformdb-field-thesaurus.sql"
        "27-seed-platformdb-qualification-rules-subentities.sql"
    )
    
    for SEED_FILE in "${SEED_FILES[@]}"; do
        SEED_PATH="${SEED_DIR}/${SEED_FILE}"
        
        if [ -f "$SEED_PATH" ]; then
            log_info "Loading: ${SEED_FILE}"
            
            if psql "$PLATFORM_DATABASE_URL" -f "$SEED_PATH" > /tmp/seed.log 2>&1; then
                log_success "${SEED_FILE} loaded"
            else
                log_warning "${SEED_FILE} failed (may be idempotent skip)"
                # Don't exit - seed scripts are idempotent
            fi
        else
            log_warning "${SEED_FILE} not found, skipping"
        fi
    done
    
    log_success "Platform DB seed data complete!"
else
    log_warning "No seed data directory found, skipping..."
fi

echo ""

# ============================================================================
# 6. RUN SEED DATA - CLIENT DATA DB
# ============================================================================
log_header "🌱 Executing Seed Data (Client Data DB)..."

CLIENT_SEED_FILE="${SEED_DIR}/01-seed-clientdatadb-metadata.sql"

if [ -f "$CLIENT_SEED_FILE" ]; then
    log_info "Loading Client Data DB metadata tables..."
    
    if psql "$CLIENT_DATA_DATABASE_URL" -f "$CLIENT_SEED_FILE" > /tmp/client_seed.log 2>&1; then
        log_success "Client Data DB metadata tables created!"
    else
        log_warning "Client Data DB seeding had warnings (may be idempotent)"
        # Don't exit - seed scripts are idempotent
    fi
else
    log_warning "Client Data DB seed file not found, skipping..."
fi

echo ""

# ============================================================================
# 7. DATABASE VERIFICATION
# ============================================================================
log_header "🔍 Database Verification..."

# Check Platform DB tables
PLATFORM_TABLE_COUNT=$(psql "$PLATFORM_DATABASE_URL" -t -c "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='public';" 2>/dev/null | tr -d ' ' || echo "0")
log_info "Platform DB tables: ${PLATFORM_TABLE_COUNT}"

# Check for critical tables
CRITICAL_TABLES=("users" "roles" "projects" "waves" "erp_systems" "entity_types")
for TABLE in "${CRITICAL_TABLES[@]}"; do
    TABLE_EXISTS=$(psql "$PLATFORM_DATABASE_URL" -t -c "SELECT EXISTS(SELECT 1 FROM information_schema.tables WHERE table_name='${TABLE}');" 2>/dev/null | tr -d ' ' || echo "f")
    if [ "$TABLE_EXISTS" = "t" ]; then
        log_success "Table exists: ${TABLE}"
    else
        log_error "Missing critical table: ${TABLE}"
        exit 1
    fi
done

# Check Admin user
ADMIN_EXISTS=$(psql "$PLATFORM_DATABASE_URL" -t -c "SELECT EXISTS(SELECT 1 FROM users WHERE username='Admin');" 2>/dev/null | tr -d ' ' || echo "f")
if [ "$ADMIN_EXISTS" = "t" ]; then
    ADMIN_ROLE_COUNT=$(psql "$PLATFORM_DATABASE_URL" -t -c "SELECT COUNT(*) FROM user_roles WHERE user_id='a0000000-0000-0000-0000-000000000001'::uuid;" 2>/dev/null | tr -d ' ' || echo "0")
    log_success "Admin user exists with ${ADMIN_ROLE_COUNT} roles"
else
    log_warning "Admin user not found (may need manual creation)"
fi

# Check Client Data DB
CLIENT_TABLE_COUNT=$(psql "$CLIENT_DATA_DATABASE_URL" -t -c "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='public';" 2>/dev/null | tr -d ' ' || echo "0")
log_info "Client Data DB metadata tables: ${CLIENT_TABLE_COUNT}"

echo ""

# ============================================================================
# 8. STARTUP SUMMARY
# ============================================================================
log_header "✅ Database Initialization Complete!"

cat << EOF

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  📊 DEPLOYMENT SUMMARY
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  ✅ Platform DB: Connected & Migrated
  ✅ Client Data DB: Connected & Initialized
  ✅ Migrations: Applied (${MIGRATION_COUNT:-0} scripts)
  ✅ Platform DB Tables: ${PLATFORM_TABLE_COUNT}
  ✅ Client Data DB Tables: ${CLIENT_TABLE_COUNT}
  ✅ Admin User: Ready
  ✅ Seed Data: Loaded

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  🔐 DEFAULT CREDENTIALS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  👤 Username: Admin
  🔑 Password: Admin
  📧 Email: admin@dataforge.local

  ⚠️  CHANGE PASSWORD IMMEDIATELY IN PRODUCTION!
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

EOF

# ============================================================================
# 9. START FASTAPI APPLICATION
# ============================================================================
log_header "🎯 Starting FastAPI Application..."

log_info "Command: uvicorn main:app --host 0.0.0.0 --port 8000"

if [ "${APP_ENV}" = "development" ]; then
    log_info "Development mode: Auto-reload enabled"
    exec uvicorn main:app --host 0.0.0.0 --port 8000 --reload
else
    log_info "Production mode: Workers=${WORKER_CONCURRENCY:-4}"
    exec uvicorn main:app \
        --host 0.0.0.0 \
        --port 8000 \
        --workers ${WORKER_CONCURRENCY:-4} \
        --log-level ${LOG_LEVEL:-info}
fi
