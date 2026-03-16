#!/usr/bin/env bash
# DFSecure — Smoke Test (7.22)
# Verifies all critical endpoints respond correctly after deployment.
#
# Usage:
#   chmod +x dfsecure/tests/smoke_test.sh
#   ./dfsecure/tests/smoke_test.sh [BASE_URL]
#
# Defaults to http://localhost:8002

set -euo pipefail

BASE_URL="${1:-http://localhost:8002}"
API="${BASE_URL}/api/dfsecure"
PASS=0
FAIL=0
TOTAL=0

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

check() {
    local name="$1"
    local url="$2"
    local expected_status="${3:-200}"
    local method="${4:-GET}"
    TOTAL=$((TOTAL + 1))

    local status
    status=$(curl -s -o /dev/null -w "%{http_code}" -X "$method" "$url" \
        -H "Content-Type: application/json" \
        ${TOKEN:+-H "Authorization: Bearer $TOKEN"} \
        2>/dev/null || echo "000")

    if [ "$status" = "$expected_status" ]; then
        echo -e "  ${GREEN}✓${NC} $name (HTTP $status)"
        PASS=$((PASS + 1))
    else
        echo -e "  ${RED}✗${NC} $name (HTTP $status, expected $expected_status)"
        FAIL=$((FAIL + 1))
    fi
}

check_json_field() {
    local name="$1"
    local url="$2"
    local field="$3"
    local expected="$4"
    TOTAL=$((TOTAL + 1))

    local value
    value=$(curl -s "$url" \
        ${TOKEN:+-H "Authorization: Bearer $TOKEN"} \
        2>/dev/null | python3 -c "import sys,json; print(json.load(sys.stdin).get('$field',''))" 2>/dev/null || echo "")

    if [ "$value" = "$expected" ]; then
        echo -e "  ${GREEN}✓${NC} $name ($field=$value)"
        PASS=$((PASS + 1))
    else
        echo -e "  ${RED}✗${NC} $name ($field=$value, expected $expected)"
        FAIL=$((FAIL + 1))
    fi
}

echo ""
echo -e "${YELLOW}═══════════════════════════════════════════════${NC}"
echo -e "${YELLOW} DFSecure Smoke Test${NC}"
echo -e "${YELLOW} Target: ${BASE_URL}${NC}"
echo -e "${YELLOW}═══════════════════════════════════════════════${NC}"
echo ""

# ── 1. Health Endpoints ──────────────────────────
echo -e "${YELLOW}▸ Health Endpoints${NC}"
check "Basic health" "$API/health"
check_json_field "Health status=ok" "$API/health" "status" "ok"
check_json_field "Health service=dfsecure" "$API/health" "service" "dfsecure"
check "Detailed health" "$API/health/detailed"
echo ""

# ── 2. Metrics ───────────────────────────────────
echo -e "${YELLOW}▸ Metrics${NC}"
check "Metrics endpoint" "$API/metrics"
echo ""

# ── 3. OpenAPI ───────────────────────────────────
echo -e "${YELLOW}▸ API Documentation${NC}"
check "Swagger UI" "$API/docs"
check "OpenAPI spec" "$API/openapi.json"
echo ""

# ── 4. Authenticated Endpoints (require JWT) ─────
TOKEN="${DFSECURE_TEST_TOKEN:-}"
if [ -n "$TOKEN" ]; then
    echo -e "${YELLOW}▸ Authenticated Endpoints${NC}"
    check "List roles" "$API/roles"
    check "Search roles" "$API/roles/search?q=AP"
    check "List connections" "$API/connections"
    check "List requirements" "$API/requirements"
    check "List audit logs" "$API/audit"
    check "Distinct audit actions" "$API/audit/actions"
    check "List role profiles" "$API/role-profiles"
    check "List SoD rules" "$API/sod/rules"
    check "List bulk operations" "$API/bulk-operations"
    check "Bulk template download" "$API/bulk-operations/template"
    check "Data security templates" "$API/data-security-templates"
    check "Security contexts" "$API/data-security-templates/contexts"
    check "List scans" "$API/scans"
    check "List approvals" "$API/approvals"
    check "List access reviews" "$API/access-reviews"
    check "List ESS jobs" "$API/ess-jobs"
    echo ""
else
    echo -e "${YELLOW}▸ Authenticated Endpoints${NC}"
    echo -e "  ${YELLOW}⊘${NC} Skipped (set DFSECURE_TEST_TOKEN to test authenticated endpoints)"
    echo ""
fi

# ── 5. Correlation ID ────────────────────────────
echo -e "${YELLOW}▸ Middleware${NC}"
RID=$(curl -s -D - "$API/health" 2>/dev/null | grep -i "x-request-id" | tr -d '\r' | cut -d: -f2- | xargs)
TOTAL=$((TOTAL + 1))
if [ -n "$RID" ]; then
    echo -e "  ${GREEN}✓${NC} X-Request-ID header present ($RID)"
    PASS=$((PASS + 1))
else
    echo -e "  ${RED}✗${NC} X-Request-ID header missing"
    FAIL=$((FAIL + 1))
fi
echo ""

# ── Summary ──────────────────────────────────────
echo -e "${YELLOW}═══════════════════════════════════════════════${NC}"
if [ "$FAIL" -eq 0 ]; then
    echo -e "  ${GREEN}All $TOTAL checks passed!${NC}"
else
    echo -e "  ${GREEN}$PASS passed${NC}, ${RED}$FAIL failed${NC} (of $TOTAL)"
fi
echo -e "${YELLOW}═══════════════════════════════════════════════${NC}"
echo ""

exit "$FAIL"
