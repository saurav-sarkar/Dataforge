#!/usr/bin/env bash
#
# DataForge AI - DASM Module — Deployment Script (Linux / macOS)
#
# Builds, deploys, and announces the DataForge AI stack via Docker Compose.
# After deployment it:
#   - Prints all service URLs and default credentials
#   - Generates an HTML deployment report (Announce-DataForgeAI-Deployment.html)
#   - Sends the report via email to configured recipients
#
# Host detection:
#   Windows (Git Bash / MSYS)  → localhost
#   Linux / macOS              → server IP (for remote access)
#   Override                   → set DEPLOY_HOST in .env or environment
#
# Usage:
#   ./deploy.sh                                            # Default dev deploy
#   ./deploy.sh --build-type Staging --version 1.2.0
#   ./deploy.sh --recipients "team@example.com,lead@example.com"
#   ./deploy.sh --no-email
#   ./deploy.sh --skip-build
#   ./deploy.sh --clean --no-cache
#
set -euo pipefail

# =============================================================================
#  PATHS & CONSTANTS
# =============================================================================
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ENV_FILE="$PROJECT_ROOT/.env"
COMPOSE_FILE="$PROJECT_ROOT/docker-compose.yml"
HTML_OUTPUT="$PROJECT_ROOT/Announce-DataForgeAI-Deployment.html"

# =============================================================================
#  DEFAULTS
# =============================================================================
BUILD_TYPE="Development"
VERSION=""
SKIP_BUILD=false
INFRA_ONLY=false
GENERATE_HTML_ONLY=false
CLEAN=false
NO_CACHE=false
NO_EMAIL=false
RECIPIENTS_CSV=""

# =============================================================================
#  PARSE ARGUMENTS
# =============================================================================
while [[ $# -gt 0 ]]; do
    case "$1" in
        --build-type|-b)    BUILD_TYPE="$2"; shift 2 ;;
        --version|-v)       VERSION="$2"; shift 2 ;;
        --skip-build|-s)    SKIP_BUILD=true; shift ;;
        --infra-only|-i)    INFRA_ONLY=true; shift ;;
        --generate-html-only|-g) GENERATE_HTML_ONLY=true; shift ;;
        --clean|-c)         CLEAN=true; shift ;;
        --no-cache|-n)      NO_CACHE=true; shift ;;
        --recipients|-r)    RECIPIENTS_CSV="$2"; shift 2 ;;
        --no-email)         NO_EMAIL=true; shift ;;
        --help|-h)
            cat <<HELPEOF
Usage: $0 [OPTIONS]

Options:
  --build-type, -b TYPE        Development | Staging | Production  (default: Development)
  --version, -v VER            Semantic version (default: from .env APP_VERSION or 1.0.0)
  --skip-build, -s             Skip docker compose build
  --infra-only, -i             Start infra only (postgres, redis, minio)
  --generate-html-only, -g     Generate HTML report without starting containers
  --clean, -c                  Stop + remove volumes before building
  --no-cache, -n               docker compose build --no-cache
  --recipients, -r EMAILS      Comma-separated email recipients
  --no-email                   Skip deployment email
  --help, -h                   Show this help

Email / Host Config (.env):
  DEPLOY_HOST                  Override auto-detected host address
  DEPLOY_EMAIL_SENDER          Sender address  (default: dataforgeai.workbench@gmail.com)
  DEPLOY_EMAIL_APP_PASSWORD    Gmail app password
  DEPLOY_EMAIL_RECIPIENTS      Comma-separated recipient list
HELPEOF
            exit 0
            ;;
        *) echo "Unknown option: $1"; exit 1 ;;
    esac
done

# Validate build type
case "$BUILD_TYPE" in
    Development|Staging|Production) ;;
    *) echo "ERROR: Invalid --build-type '$BUILD_TYPE'. Must be Development, Staging, or Production."; exit 1 ;;
esac

# =============================================================================
#  LOAD .env
# =============================================================================
declare -A ENV_VARS
if [[ -f "$ENV_FILE" ]]; then
    while IFS= read -r line || [[ -n "$line" ]]; do
        line="$(echo "$line" | xargs)"  # trim whitespace
        [[ -z "$line" || "$line" == \#* ]] && continue
        if [[ "$line" == *"="* ]]; then
            key="${line%%=*}"
            value="${line#*=}"
            key="$(echo "$key" | xargs)"
            value="$(echo "$value" | xargs)"
            ENV_VARS["$key"]="$value"
        fi
    done < "$ENV_FILE"
fi

env_get() {
    local key="$1"
    local default="${2:-}"
    echo "${ENV_VARS[$key]:-$default}"
}

# =============================================================================
#  RESOLVE VERSION
# =============================================================================
if [[ -z "$VERSION" ]]; then
    VERSION="$(env_get APP_VERSION 1.0.0)"
fi

# =============================================================================
#  HOST ADDRESS DETECTION
# =============================================================================
resolve_host_address() {
    # 1. Explicit override from .env or environment
    local override
    override="$(env_get DEPLOY_HOST "")"
    if [[ -n "$override" ]]; then
        echo "$override"
        return
    fi

    # 2. Windows (Git Bash / MSYS / Cygwin) → localhost
    case "$(uname -s)" in
        MINGW*|MSYS*|CYGWIN*)
            echo "localhost"
            return
            ;;
    esac

    # 3. Linux → primary IP
    local ip
    ip=$(hostname -I 2>/dev/null | awk '{print $1}')
    if [[ -n "$ip" ]]; then
        echo "$ip"
        return
    fi

    # 4. macOS fallback
    ip=$(ipconfig getifaddr en0 2>/dev/null || ipconfig getifaddr en1 2>/dev/null || true)
    if [[ -n "$ip" ]]; then
        echo "$ip"
        return
    fi

    echo "localhost"
}

HOST_ADDR="$(resolve_host_address)"

# =============================================================================
#  PORT CONFIGURATION
# =============================================================================
PORT_API="$(env_get API_PORT 8000)"
PORT_FRONTEND="$(env_get FRONTEND_PORT 3001)"
PORT_DFMINER="$(env_get DFMINER_PORT 8001)"
PORT_FLOWER="$(env_get FLOWER_PORT 5555)"
PORT_GRAFANA="$(env_get GRAFANA_PORT 3000)"
PORT_PROMETHEUS="$(env_get PROMETHEUS_PORT 9091)"
PORT_MINIO_API="$(env_get MINIO_API_PORT 9000)"
PORT_MINIO_CONSOLE="$(env_get MINIO_CONSOLE_PORT 9001)"
PORT_AI_GATEWAY="$(env_get AI_GATEWAY_PORT 8090)"
PORT_ELASTICSEARCH="$(env_get ELASTICSEARCH_PORT 9200)"
PORT_KIBANA="$(env_get KIBANA_PORT 5601)"
PORT_POSTGRES="$(env_get POSTGRES_PORT 5432)"
PORT_POSTGRES_CLIENT="$(env_get CLIENTDATA_POSTGRES_PORT 5433)"
PORT_REDIS="$(env_get REDIS_PORT 6379)"
PORT_NGINX="$(env_get NGINX_HTTP_PORT 80)"
PORT_METRICS="$(env_get METRICS_PORT 9090)"

# =============================================================================
#  EMAIL CONFIGURATION
# =============================================================================
DEPLOY_EMAIL_SENDER="$(env_get DEPLOY_EMAIL_SENDER "dataforgeai.workbench@gmail.com")"
DEPLOY_EMAIL_APP_PASSWORD="$(env_get DEPLOY_EMAIL_APP_PASSWORD "hqca jxab bjqh ycvz")"

# Merge recipients: --recipients flag > DEPLOY_EMAIL_RECIPIENTS env > default
if [[ -z "$RECIPIENTS_CSV" ]]; then
    RECIPIENTS_CSV="$(env_get DEPLOY_EMAIL_RECIPIENTS "sivakumar.sakthibalan@ethxsoftcon.com,saurav.s@ethxsoftcon.com")"
fi

# =============================================================================
#  COLORS & HELPERS
# =============================================================================
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[0;33m'
CYAN='\033[0;36m'
MAGENTA='\033[0;35m'
GRAY='\033[0;90m'
WHITE='\033[0m'
NC='\033[0m'

write_header() {
    local line
    line="$(printf '=%.0s' {1..64})"
    echo ""
    echo -e "${CYAN}${line}${NC}"
    echo -e "${CYAN}  $1${NC}"
    echo -e "${CYAN}${line}${NC}"
}

write_section() {
    echo ""
    echo -e "${YELLOW}  --- $1 ---${NC}"
}

write_row() {
    local label="$1" value="$2" color="${3:-$WHITE}"
    printf "  %-24s %b%s%b\n" "$label" "$color" "$value" "$NC"
}

write_cred_row() {
    local app="$1" user="$2" pass="$3" url="$4"
    printf "  %-20s %-28s %-20s %s\n" "$app" "$user" "$pass" "$url"
}

# =============================================================================
#  BUILD & DEPLOY
# =============================================================================
CONTAINER_COUNT=0

if [[ "$GENERATE_HTML_ONLY" == false ]]; then
    write_header "DataForge AI - DASM Deployment ($BUILD_TYPE)"
    echo "  Version : $VERSION"
    echo "  Host    : $HOST_ADDR"
    echo "  Time    : $(date '+%Y-%m-%d %H:%M:%S')"

    # ── Clean ────────────────────────────────────────────────────────────────
    if [[ "$CLEAN" == true ]]; then
        write_section "Cleaning: stopping containers and removing project volumes"
        docker compose -f "$COMPOSE_FILE" down --volumes --remove-orphans
        echo -e "  ${YELLOW}Containers stopped and project volumes removed${NC}"
    fi

    # ── Start Containers ─────────────────────────────────────────────────────
    if [[ "$INFRA_ONLY" == true ]]; then
        write_section "Starting Infrastructure Only"
        docker compose -f "$COMPOSE_FILE" up -d postgres postgres-clientdata redis minio
    else
        if [[ "$SKIP_BUILD" == false ]]; then
            write_section "Building Images"

            # Base image must be built first — it uses profiles: ["build"]
            # so it is excluded from the default `docker compose build`.
            # API, Worker, and DFMiner all depend on dasm-base:latest.
            echo -e "  ${YELLOW}Building base image (dasm-base)...${NC}"
            if [[ "$NO_CACHE" == true ]]; then
                docker compose -f "$COMPOSE_FILE" --profile build build --no-cache base
            else
                docker compose -f "$COMPOSE_FILE" --profile build build base
            fi
            if [[ $? -ne 0 ]]; then
                echo -e "  ${RED}ERROR: Base image build failed${NC}"
                exit 1
            fi

            echo -e "  ${YELLOW}Building application images...${NC}"
            if [[ "$NO_CACHE" == true ]]; then
                docker compose -f "$COMPOSE_FILE" build --no-cache
            else
                docker compose -f "$COMPOSE_FILE" build
            fi
            if [[ $? -ne 0 ]]; then
                echo -e "  ${RED}ERROR: Application image build failed${NC}"
                exit 1
            fi
        fi
        write_section "Starting All Services"
        docker compose -f "$COMPOSE_FILE" up -d
        if [[ $? -ne 0 ]]; then
            echo -e "  ${RED}ERROR: docker compose up failed${NC}"
            exit 1
        fi
    fi

    # ── Post-Start Tasks (requires running app containers) ───────────────────
    if [[ "$INFRA_ONLY" == false ]]; then
        # Wait for API health (uses localhost — always correct from Docker host)
        write_section "Waiting for API health check"
        MAX_RETRIES=30
        HEALTHY=false
        for (( i=1; i<=MAX_RETRIES; i++ )); do
            if curl -sf --max-time 3 "http://localhost:${PORT_API}/health" > /dev/null 2>&1; then
                echo -e "  ${GREEN}API healthy after $i attempts${NC}"
                HEALTHY=true
                break
            fi
            echo -e "  ${GRAY}Attempt $i/$MAX_RETRIES ...${NC}"
            sleep 5
        done
        if [[ "$HEALTHY" == false ]]; then
            echo -e "  ${RED}WARNING: API did not become healthy within timeout${NC}"
        fi

        # Ensure Client Data Database exists
        write_section "Ensuring Client Data Database Exists"
        CD_USER_DB="$(env_get CLIENTDATA_POSTGRES_USER dataforge_client)"
        CD_DB_NAME="$(env_get CLIENTDATA_POSTGRES_DB dataforge_clientdata)"
        if ! docker exec df-dasm-postgres-clientdata psql -U "$CD_USER_DB" -d postgres -tAc \
            "SELECT 1 FROM pg_database WHERE datname = '$CD_DB_NAME'" 2>/dev/null | grep -q 1; then
            docker exec df-dasm-postgres-clientdata psql -U "$CD_USER_DB" -d postgres \
                -c "CREATE DATABASE $CD_DB_NAME;" 2>&1 || {
                echo -e "  ${YELLOW}WARNING: Could not create client data DB${NC}"
            }
            echo -e "  ${GREEN}Created database: $CD_DB_NAME${NC}"
        else
            echo -e "  ${GREEN}Client Data database already exists${NC}"
        fi

        # Platform DB migrations
        write_section "Running Platform DB Migrations"
        if docker exec df-dasm-api alembic upgrade head 2>&1; then
            echo -e "  ${GREEN}Platform DB migrations completed${NC}"
        else
            echo -e "  ${YELLOW}WARNING: Platform DB migration returned non-zero${NC}"
        fi

        # Client Data DB migrations
        write_section "Running Client Data DB Migrations"
        if docker exec df-dasm-api alembic -c migrations/clientdata/alembic.ini upgrade head 2>&1; then
            echo -e "  ${GREEN}Client Data DB migrations completed${NC}"
        else
            echo -e "  ${YELLOW}WARNING: Client Data DB migration returned non-zero${NC}"
        fi

        # Seed platform data
        SEED_DIR="$PROJECT_ROOT/migrations/seed_data"
        if [[ -d "$SEED_DIR" ]]; then
            SQL_FILES=("$SEED_DIR"/*.sql)
            if [[ -f "${SQL_FILES[0]:-}" ]]; then
                write_section "Seeding Platform Data"
                PG_USER="$(env_get POSTGRES_USER dataforge)"
                PG_DB="$(env_get POSTGRES_DB dataforge_platform)"
                for file in "${SQL_FILES[@]}"; do
                    if [[ -f "$file" ]]; then
                        echo -e "  Seeding $(basename "$file")"
                        docker exec -i df-dasm-postgres psql -U "$PG_USER" -d "$PG_DB" < "$file" 2>&1 || {
                            echo -e "  ${YELLOW}WARNING: Seed issue in $(basename "$file")${NC}"
                        }
                    fi
                done
                echo -e "  ${GREEN}Seed data applied${NC}"
            fi
        fi
    fi

    # Container count
    CONTAINER_COUNT=$(docker compose -f "$COMPOSE_FILE" ps --status running -q 2>/dev/null | wc -l | xargs)
    echo ""
    echo -e "  ${GREEN}Running containers: $CONTAINER_COUNT${NC}"
fi

# =============================================================================
#  RELEASE NOTES (last 15 commits since last tag)
# =============================================================================
RELEASE_NOTES=""
LAST_TAG=$(git -C "$PROJECT_ROOT" describe --tags --abbrev=0 2>/dev/null || true)
if [[ -n "$LAST_TAG" ]]; then
    RELEASE_NOTES=$(git -C "$PROJECT_ROOT" log "$LAST_TAG..HEAD" --oneline --no-merges -15 2>/dev/null || true)
else
    RELEASE_NOTES=$(git -C "$PROJECT_ROOT" log --oneline --no-merges -15 2>/dev/null || true)
fi

# =============================================================================
#  PRINT SERVICE URLs
# =============================================================================
write_header "Service URLs  [$HOST_ADDR]"

write_section "Application"
write_row "Frontend (React)"      "http://${HOST_ADDR}:${PORT_FRONTEND}"         "$GREEN"
write_row "Backend API"           "http://${HOST_ADDR}:${PORT_API}"              "$GREEN"
write_row "Swagger / OpenAPI"     "http://${HOST_ADDR}:${PORT_API}/docs"         "$GREEN"
write_row "ReDoc"                 "http://${HOST_ADDR}:${PORT_API}/redoc"        "$GREEN"
write_row "Health Check"          "http://${HOST_ADDR}:${PORT_API}/health"       "$GREEN"
write_row "DFMiner"               "http://${HOST_ADDR}:${PORT_DFMINER}"          "$GREEN"

write_section "AI & Task Processing"
write_row "AI Gateway (Bifrost)"  "http://${HOST_ADDR}:${PORT_AI_GATEWAY}"        "$MAGENTA"
write_row "AI Gateway Health"     "http://${HOST_ADDR}:${PORT_AI_GATEWAY}/health" "$MAGENTA"
write_row "Celery Flower"         "http://${HOST_ADDR}:${PORT_FLOWER}"            "$MAGENTA"

write_section "Storage & Databases"
write_row "MinIO Console"         "http://${HOST_ADDR}:${PORT_MINIO_CONSOLE}"     "$YELLOW"
write_row "MinIO API"             "http://${HOST_ADDR}:${PORT_MINIO_API}"         "$YELLOW"
write_row "Platform DB (PG)"      "${HOST_ADDR}:${PORT_POSTGRES}"                 "$YELLOW"
write_row "Client Data DB (PG)"   "${HOST_ADDR}:${PORT_POSTGRES_CLIENT}"          "$YELLOW"
write_row "Redis"                 "${HOST_ADDR}:${PORT_REDIS}"                    "$YELLOW"

write_section "Monitoring & Logging"
write_row "Grafana"               "http://${HOST_ADDR}:${PORT_GRAFANA}"           "$CYAN"
write_row "Prometheus"            "http://${HOST_ADDR}:${PORT_PROMETHEUS}"        "$CYAN"
write_row "Kibana"                "http://${HOST_ADDR}:${PORT_KIBANA}"            "$CYAN"
write_row "Elasticsearch"         "http://${HOST_ADDR}:${PORT_ELASTICSEARCH}"     "$CYAN"
write_row "App Metrics"           "http://${HOST_ADDR}:${PORT_METRICS}/metrics"   "$CYAN"

write_section "Reverse Proxy"
write_row "Nginx"                 "http://${HOST_ADDR}:${PORT_NGINX}"             "$GRAY"

# =============================================================================
#  PRINT DEFAULT CREDENTIALS
# =============================================================================
write_header "Default Login Credentials (DEV)"
echo ""
printf "  ${CYAN}%-20s %-28s %-20s %s${NC}\n" "APPLICATION" "USERNAME" "PASSWORD" "URL"
echo -e "  ${GRAY}$(printf -- '-%.0s' {1..96})${NC}"

FLOWER_USER="$(env_get FLOWER_USER admin)"
FLOWER_PASSWORD="$(env_get FLOWER_PASSWORD change_me)"
GRAFANA_USER="$(env_get GRAFANA_ADMIN_USER admin)"
GRAFANA_PASSWORD="$(env_get GRAFANA_ADMIN_PASSWORD change_me)"
MINIO_USER="$(env_get MINIO_ROOT_USER minioadmin)"
MINIO_PASSWORD="$(env_get MINIO_ROOT_PASSWORD minioadmin)"

write_cred_row "DataForge AI"    "Admin"          "Admin"             "http://${HOST_ADDR}:${PORT_FRONTEND}"
write_cred_row "Swagger API"     "-"              "-"                 "http://${HOST_ADDR}:${PORT_API}/docs"
write_cred_row "Celery Flower"   "$FLOWER_USER"   "$FLOWER_PASSWORD"  "http://${HOST_ADDR}:${PORT_FLOWER}"
write_cred_row "Grafana"         "$GRAFANA_USER"  "$GRAFANA_PASSWORD" "http://${HOST_ADDR}:${PORT_GRAFANA}"
write_cred_row "MinIO Console"   "$MINIO_USER"    "$MINIO_PASSWORD"   "http://${HOST_ADDR}:${PORT_MINIO_CONSOLE}"

PG_USER="$(env_get POSTGRES_USER dataforge)"
PG_DB="$(env_get POSTGRES_DB dataforge_platform)"
PG_PASS="$(env_get POSTGRES_PASSWORD change_me)"
CD_USER="$(env_get CLIENTDATA_POSTGRES_USER dataforge_client)"
CD_DB="$(env_get CLIENTDATA_POSTGRES_DB dataforge_clientdata)"
CD_PASS="$(env_get CLIENTDATA_POSTGRES_PASSWORD change_me)"
REDIS_PASS="$(env_get REDIS_PASSWORD change_me)"

write_cred_row "Platform DB"    "$PG_USER"       "$PG_PASS"          "${HOST_ADDR}:${PORT_POSTGRES}"
write_cred_row "Client Data DB" "$CD_USER"        "$CD_PASS"          "${HOST_ADDR}:${PORT_POSTGRES_CLIENT}"
write_cred_row "Redis"          "-"               "$REDIS_PASS"       "${HOST_ADDR}:${PORT_REDIS}"

echo ""
write_section "Database Connection Strings"
write_row "Platform DB"    "postgresql://${PG_USER}:***@${HOST_ADDR}:${PORT_POSTGRES}/${PG_DB}"
write_row "Client Data DB" "postgresql://${CD_USER}:***@${HOST_ADDR}:${PORT_POSTGRES_CLIENT}/${CD_DB}"

# =============================================================================
#  QUICK COMMANDS
# =============================================================================
write_header "Quick Commands"
echo ""
echo -e "  ${GRAY}# Tail API logs${NC}"
echo "  docker compose logs -f api"
echo ""
echo -e "  ${GRAY}# Run migrations${NC}"
echo "  docker exec -it df-dasm-api alembic upgrade head"
echo ""
echo -e "  ${GRAY}# Run tests${NC}"
echo "  docker exec -it df-dasm-api python -m pytest tests/ -v"
echo ""
echo -e "  ${GRAY}# Open psql (Platform DB)${NC}"
echo "  docker exec -it df-dasm-postgres psql -U ${PG_USER} -d ${PG_DB}"
echo ""
echo -e "  ${GRAY}# Celery worker status${NC}"
echo "  docker exec -it df-dasm-worker celery -A src.workers.celery_app inspect active"
echo ""

# =============================================================================
#  GENERATE HTML DEPLOYMENT REPORT
# =============================================================================
TIMESTAMP="$(date '+%Y-%m-%d %H:%M:%S')"

build_type_color() {
    case "$1" in
        Production)  echo "#16a34a" ;;
        Staging)     echo "#0d9488" ;;
        Development) echo "#d97706" ;;
        *)           echo "#6b7280" ;;
    esac
}

release_notes_html() {
    local notes="$1"
    if [[ -z "$notes" || -z "$(echo "$notes" | xargs)" ]]; then
        echo '<li style="margin-bottom:4px;color:#6b7280;font-style:italic;">No release notes for this build</li>'
        return
    fi
    local result=""
    local count=0
    while IFS= read -r line; do
        line="$(echo "$line" | xargs)"
        [[ -z "$line" ]] && continue
        (( count++ ))
        [[ $count -gt 20 ]] && break
        local hash msg
        hash="$(echo "$line" | cut -d' ' -f1)"
        msg="$(echo "$line" | cut -d' ' -f2-)"
        if [[ ${#hash} -ge 7 && "$hash" =~ ^[a-f0-9]+$ ]]; then
            hash="${hash:0:7}"
            result="${result}<li style=\"margin-bottom:4px;color:#374151;\"><code style=\"background:#f3f4f6;padding:1px 6px;border-radius:3px;font-size:12px;color:#6b7280;\">${hash}</code> ${msg}</li>
        "
        else
            result="${result}<li style=\"margin-bottom:4px;color:#374151;\">${line}</li>
        "
        fi
    done <<< "$notes"
    echo "$result"
}

BT_COLOR="$(build_type_color "$BUILD_TYPE")"
RN_HTML="$(release_notes_html "$RELEASE_NOTES")"

# Encode logo for email embedding (read at runtime, not hardcoded)
LOGO_PATH="$PROJECT_ROOT/frontend/public/logos/DataForge-logo2-email.jpg"
if [[ -f "$LOGO_PATH" ]]; then
    LOGO_B64="$(base64 -w0 "$LOGO_PATH" 2>/dev/null || base64 "$LOGO_PATH" 2>/dev/null)"
    LOGO_HTML="<img src=\"data:image/jpeg;base64,${LOGO_B64}\" alt=\"DataForge AI\" style=\"max-width:320px;height:auto;\" />"
else
    LOGO_HTML='<h1 style="margin:0;color:#ffffff;font-size:24px;font-weight:700;letter-spacing:-0.5px;">DataForge AI</h1>'
fi

# Read DB credentials for HTML template
PG_PASSWORD="$(env_get POSTGRES_PASSWORD change_me)"
CD_PASSWORD="$(env_get CLIENTDATA_POSTGRES_PASSWORD change_me)"
REDIS_PASSWORD="$(env_get REDIS_PASSWORD change_me)"

cat > "$HTML_OUTPUT" << HTMLEOF
<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <title>DataForge AI - Deployment Report (${VERSION}) - ${TIMESTAMP}</title>
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <style>
    @media screen and (max-width: 600px) {
      .report-wrapper { padding: 8px !important; }
      .report-card { border-radius: 8px !important; }
      .report-section { padding: 20px 16px 0 !important; }
      .report-header { padding: 24px 16px !important; }
      .report-footer { padding: 24px 16px !important; }
    }
  </style>
</head>
<body style="margin:0;padding:0;background:#f3f4f6;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;">
<table width="100%" cellpadding="0" cellspacing="0" style="background:#f3f4f6;padding:24px 0;" class="report-wrapper">
<tr><td align="center">
<table width="100%" cellpadding="0" cellspacing="0" style="max-width:1100px;background:#ffffff;border-radius:12px;overflow:hidden;box-shadow:0 1px 3px rgba(0,0,0,0.1);" class="report-card">

  <!-- Header -->
  <tr>
    <td style="background:linear-gradient(135deg,#0f172a 0%,#1d4ed8 100%);padding:32px 40px;text-align:center;" class="report-header">
      ${LOGO_HTML}
      <p style="margin:8px 0 0;color:#93c5fd;font-size:14px;">Intelligent Data Conversion &amp; Governance Workbench</p>
      <p style="margin:4px 0 0;color:#64748b;font-size:12px;">DASM Module</p>
      <div style="margin-top:16px;">
        <span style="background:${BT_COLOR};color:#ffffff;padding:4px 16px;border-radius:20px;font-size:13px;font-weight:600;">
          ${BUILD_TYPE}
        </span>
      </div>
    </td>
  </tr>

  <!-- Deployment Summary -->
  <tr>
    <td style="padding:32px 40px 0;" class="report-section">
      <h2 style="margin:0 0 16px;color:#111827;font-size:18px;border-bottom:2px solid #e5e7eb;padding-bottom:8px;">
        Deployment Summary
      </h2>
      <table width="100%" cellpadding="6" cellspacing="0" style="font-size:14px;">
        <tr><td style="color:#6b7280;width:140px;">Version</td><td style="color:#111827;font-weight:600;">${VERSION}</td></tr>
        <tr><td style="color:#6b7280;">Build Type</td><td style="color:#111827;">${BUILD_TYPE}</td></tr>
        <tr><td style="color:#6b7280;">Host</td><td style="color:#111827;font-family:monospace;">${HOST_ADDR}</td></tr>
        <tr><td style="color:#6b7280;">Timestamp</td><td style="color:#111827;">${TIMESTAMP}</td></tr>
        <tr><td style="color:#6b7280;">Containers</td><td style="color:#111827;">${CONTAINER_COUNT} running</td></tr>
      </table>
    </td>
  </tr>

  <!-- Release Notes -->
  <tr>
    <td style="padding:24px 40px 0;" class="report-section">
      <h2 style="margin:0 0 12px;color:#111827;font-size:18px;border-bottom:2px solid #e5e7eb;padding-bottom:8px;">
        Release Notes
      </h2>
      <ul style="margin:0;padding-left:20px;font-size:14px;line-height:1.6;">
        ${RN_HTML}
      </ul>
    </td>
  </tr>

  <!-- Login Credentials -->
  <tr>
    <td style="padding:24px 40px 0;" class="report-section">
      <h2 style="margin:0 0 12px;color:#111827;font-size:18px;border-bottom:2px solid #e5e7eb;padding-bottom:8px;">
        Login Credentials
      </h2>
      <table width="100%" cellpadding="6" cellspacing="0" style="font-size:13px;border:1px solid #e5e7eb;border-radius:8px;overflow:hidden;">
        <tr style="background:#f3f4f6;">
          <th style="text-align:left;color:#374151;padding:8px 12px;">Application</th>
          <th style="text-align:left;color:#374151;padding:8px 12px;">Username</th>
          <th style="text-align:left;color:#374151;padding:8px 12px;">Password</th>
        </tr>
        <tr><td style="padding:6px 12px;">DataForge AI</td><td style="padding:6px 12px;font-family:monospace;">Admin</td><td style="padding:6px 12px;font-family:monospace;">Admin</td></tr>
        <tr style="background:#f9fafb;"><td style="padding:6px 12px;">Celery Flower</td><td style="padding:6px 12px;font-family:monospace;">${FLOWER_USER}</td><td style="padding:6px 12px;font-family:monospace;">${FLOWER_PASSWORD}</td></tr>
        <tr><td style="padding:6px 12px;">Grafana</td><td style="padding:6px 12px;font-family:monospace;">${GRAFANA_USER}</td><td style="padding:6px 12px;font-family:monospace;">${GRAFANA_PASSWORD}</td></tr>
        <tr style="background:#f9fafb;"><td style="padding:6px 12px;">MinIO Console</td><td style="padding:6px 12px;font-family:monospace;">${MINIO_USER}</td><td style="padding:6px 12px;font-family:monospace;">${MINIO_PASSWORD}</td></tr>
        <tr><td style="padding:6px 12px;">Platform DB</td><td style="padding:6px 12px;font-family:monospace;">${PG_USER}</td><td style="padding:6px 12px;font-family:monospace;">${PG_PASSWORD}</td></tr>
        <tr style="background:#f9fafb;"><td style="padding:6px 12px;">Client Data DB</td><td style="padding:6px 12px;font-family:monospace;">${CD_USER}</td><td style="padding:6px 12px;font-family:monospace;">${CD_PASSWORD}</td></tr>
        <tr><td style="padding:6px 12px;">Redis</td><td style="padding:6px 12px;font-family:monospace;">&mdash;</td><td style="padding:6px 12px;font-family:monospace;">${REDIS_PASSWORD}</td></tr>
      </table>
    </td>
  </tr>

  <!-- Infrastructure URLs -->
  <tr>
    <td style="padding:24px 40px 0;" class="report-section">
      <h2 style="margin:0 0 12px;color:#111827;font-size:18px;border-bottom:2px solid #e5e7eb;padding-bottom:8px;">
        Infrastructure
      </h2>
      <table width="100%" cellpadding="6" cellspacing="0" style="font-size:14px;">
        <tr><td style="color:#6b7280;width:160px;">Frontend (React)</td><td><a href="http://${HOST_ADDR}:${PORT_FRONTEND}" style="color:#2563eb;">http://${HOST_ADDR}:${PORT_FRONTEND}</a></td></tr>
        <tr><td style="color:#6b7280;">Backend API</td><td><a href="http://${HOST_ADDR}:${PORT_API}" style="color:#2563eb;">http://${HOST_ADDR}:${PORT_API}</a></td></tr>
        <tr><td style="color:#6b7280;">Swagger / OpenAPI</td><td><a href="http://${HOST_ADDR}:${PORT_API}/docs" style="color:#2563eb;">http://${HOST_ADDR}:${PORT_API}/docs</a></td></tr>
        <tr><td style="color:#6b7280;">DFMiner</td><td><a href="http://${HOST_ADDR}:${PORT_DFMINER}" style="color:#2563eb;">http://${HOST_ADDR}:${PORT_DFMINER}</a></td></tr>
        <tr><td style="color:#6b7280;">AI Gateway</td><td><a href="http://${HOST_ADDR}:${PORT_AI_GATEWAY}" style="color:#2563eb;">http://${HOST_ADDR}:${PORT_AI_GATEWAY}</a></td></tr>
        <tr><td style="color:#6b7280;">Celery Flower</td><td><a href="http://${HOST_ADDR}:${PORT_FLOWER}" style="color:#2563eb;">http://${HOST_ADDR}:${PORT_FLOWER}</a></td></tr>
        <tr><td style="color:#6b7280;">MinIO Console</td><td><a href="http://${HOST_ADDR}:${PORT_MINIO_CONSOLE}" style="color:#2563eb;">http://${HOST_ADDR}:${PORT_MINIO_CONSOLE}</a></td></tr>
        <tr><td style="color:#6b7280;">Grafana</td><td><a href="http://${HOST_ADDR}:${PORT_GRAFANA}" style="color:#2563eb;">http://${HOST_ADDR}:${PORT_GRAFANA}</a></td></tr>
        <tr><td style="color:#6b7280;">Prometheus</td><td><a href="http://${HOST_ADDR}:${PORT_PROMETHEUS}" style="color:#2563eb;">http://${HOST_ADDR}:${PORT_PROMETHEUS}</a></td></tr>
        <tr><td style="color:#6b7280;">Kibana</td><td><a href="http://${HOST_ADDR}:${PORT_KIBANA}" style="color:#2563eb;">http://${HOST_ADDR}:${PORT_KIBANA}</a></td></tr>
      </table>
    </td>
  </tr>

  <!-- Database Connection Strings -->
  <tr>
    <td style="padding:24px 40px 0;" class="report-section">
      <h2 style="margin:0 0 12px;color:#111827;font-size:18px;border-bottom:2px solid #e5e7eb;padding-bottom:8px;">
        Database Connections
      </h2>
      <table width="100%" cellpadding="6" cellspacing="0" style="font-size:13px;">
        <tr><td style="color:#6b7280;width:140px;">Platform DB</td><td style="font-family:monospace;color:#111827;">postgresql://${PG_USER}:***@${HOST_ADDR}:${PORT_POSTGRES}/${PG_DB}</td></tr>
        <tr><td style="color:#6b7280;">Client Data DB</td><td style="font-family:monospace;color:#111827;">postgresql://${CD_USER}:***@${HOST_ADDR}:${PORT_POSTGRES_CLIENT}/${CD_DB}</td></tr>
        <tr><td style="color:#6b7280;">Redis</td><td style="font-family:monospace;color:#111827;">redis://:***@${HOST_ADDR}:${PORT_REDIS}/0</td></tr>
      </table>
    </td>
  </tr>

  <!-- For Dev Teams -->
  <tr>
    <td style="padding:24px 40px 0;" class="report-section">
      <h2 style="margin:0 0 12px;color:#7c3aed;font-size:16px;border-bottom:2px solid #ede9fe;padding-bottom:8px;">
        For Dev Teams
      </h2>
      <table width="100%" cellpadding="4" cellspacing="0" style="font-size:13px;">
        <tr><td style="color:#6b7280;width:160px;">API Base URL</td><td style="color:#111827;font-family:monospace;">http://${HOST_ADDR}:${PORT_API}/api/v1/</td></tr>
        <tr><td style="color:#6b7280;">DFMiner API</td><td style="color:#111827;font-family:monospace;">http://${HOST_ADDR}:${PORT_DFMINER}/api/dfminer/</td></tr>
        <tr><td style="color:#6b7280;">Tech Stack</td><td style="color:#111827;">FastAPI + SQLAlchemy 2.0 + React 18 + TypeScript</td></tr>
        <tr><td style="color:#6b7280;">Task Queue</td><td style="color:#111827;">Celery + Redis</td></tr>
        <tr><td style="color:#6b7280;">Object Storage</td><td style="color:#111827;">MinIO (S3-compatible)</td></tr>
        <tr><td style="color:#6b7280;">AI Gateway</td><td style="color:#111827;">Bifrost (Claude, GPT-4, Gemini, Bedrock, Ollama)</td></tr>
      </table>
      <p style="font-size:12px;color:#6b7280;margin:8px 0 0;">
        Useful: <code>docker exec -it df-dasm-api alembic upgrade head</code>
      </p>
    </td>
  </tr>

  <!-- For Testing Teams -->
  <tr>
    <td style="padding:24px 40px 0;" class="report-section">
      <h2 style="margin:0 0 12px;color:#0891b2;font-size:16px;border-bottom:2px solid #e0f2fe;padding-bottom:8px;">
        For Testing Teams
      </h2>
      <ul style="margin:0;padding-left:20px;font-size:13px;color:#374151;line-height:1.8;">
        <li><strong>Frontend:</strong> <a href="http://${HOST_ADDR}:${PORT_FRONTEND}" style="color:#2563eb;">http://${HOST_ADDR}:${PORT_FRONTEND}</a></li>
        <li><strong>API Docs:</strong> <a href="http://${HOST_ADDR}:${PORT_API}/docs" style="color:#2563eb;">http://${HOST_ADDR}:${PORT_API}/docs</a> (interactive Swagger UI)</li>
        <li><strong>DFMiner:</strong> <a href="http://${HOST_ADDR}:${PORT_DFMINER}" style="color:#2563eb;">http://${HOST_ADDR}:${PORT_DFMINER}</a></li>
        <li><strong>Key Flows:</strong> File Upload, Data Profiling, Column Mapping, Qualification Scoring, Wave Management</li>
        <li><strong>Health Check:</strong> <code>GET http://${HOST_ADDR}:${PORT_API}/health</code></li>
      </ul>
    </td>
  </tr>

  <!-- Footer -->
  <tr>
    <td style="padding:32px 40px;text-align:center;border-top:1px solid #e5e7eb;margin-top:24px;" class="report-footer">
      <p style="margin:0;font-size:12px;color:#9ca3af;">
        Automated deployment notification from DataForge AI
      </p>
      <p style="margin:4px 0 0;font-size:12px;color:#9ca3af;">
        ETHX Softcon Pvt Ltd &middot; ${TIMESTAMP}
      </p>
    </td>
  </tr>

</table>
</td></tr>
</table>
</body>
</html>
HTMLEOF

echo ""
echo -e "  ${GREEN}HTML report saved: $HTML_OUTPUT${NC}"

# =============================================================================
#  SEND DEPLOYMENT EMAIL
# =============================================================================
if [[ "$NO_EMAIL" == false && -n "$RECIPIENTS_CSV" ]]; then
    write_section "Sending Deployment Email"
    echo "  From : $DEPLOY_EMAIL_SENDER"
    echo "  To   : $RECIPIENTS_CSV"

    EMAIL_SUBJECT="DataForge AI - Deployment Report - ${VERSION} (${BUILD_TYPE}) - ${TIMESTAMP}"

    SMTP_SENDER="$DEPLOY_EMAIL_SENDER" \
    SMTP_PASSWORD="$DEPLOY_EMAIL_APP_PASSWORD" \
    SMTP_RECIPIENTS="$RECIPIENTS_CSV" \
    SMTP_SUBJECT="$EMAIL_SUBJECT" \
    SMTP_HTML_FILE="$HTML_OUTPUT" \
    python3 << 'PYEOF' && echo -e "  ${GREEN}Email sent successfully${NC}" || echo -e "  ${RED}WARNING: Failed to send email. HTML report is available at: $HTML_OUTPUT${NC}"
import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

sender   = os.environ["SMTP_SENDER"]
password = os.environ["SMTP_PASSWORD"]
recipients = [r.strip() for r in os.environ["SMTP_RECIPIENTS"].split(",") if r.strip()]
subject  = os.environ["SMTP_SUBJECT"]

with open(os.environ["SMTP_HTML_FILE"], "r", encoding="utf-8") as f:
    html_body = f.read()

msg = MIMEMultipart("alternative")
msg["From"]    = f"DataForge AI <{sender}>"
msg["To"]      = ", ".join(recipients)
msg["Subject"] = subject
msg.attach(MIMEText(html_body, "html", "utf-8"))

with smtplib.SMTP("smtp.gmail.com", 587) as server:
    server.starttls()
    server.login(sender, password)
    server.sendmail(sender, recipients, msg.as_string())

print(f"  Delivered to: {', '.join(recipients)}")
PYEOF

elif [[ "$NO_EMAIL" == false ]]; then
    echo ""
    echo -e "  ${GRAY}Email skipped: no recipients configured.${NC}"
    echo -e "  ${GRAY}Set DEPLOY_EMAIL_RECIPIENTS in .env or use --recipients flag.${NC}"
fi

# =============================================================================
#  DONE
# =============================================================================
write_header "Deployment Complete"
echo ""
echo -e "  ${GREEN}Open the frontend : http://${HOST_ADDR}:${PORT_FRONTEND}${NC}"
echo -e "  ${GREEN}Open Swagger docs : http://${HOST_ADDR}:${PORT_API}/docs${NC}"
echo -e "  ${GREEN}HTML report       : $HTML_OUTPUT${NC}"
echo ""

