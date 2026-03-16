# DFMiner User Guide

**Version 1.0.0** | DataForge AI

> *Unearth Your Fusion Data* — Secure, audited SQL access to Oracle Fusion Cloud.

---

## Table of Contents

1. [Overview](#1-overview)
2. [Getting Started](#2-getting-started)
3. [Connections](#3-connections)
4. [Query Execution](#4-query-execution)
5. [Schema Browser](#5-schema-browser)
6. [Saved Queries & Templates](#6-saved-queries--templates)
7. [Exporting Data](#7-exporting-data)
8. [AI SQL Assistant](#8-ai-sql-assistant)
9. [Admin Dashboard](#9-admin-dashboard)
10. [Performance Tuning](#10-performance-tuning)
11. [Troubleshooting](#11-troubleshooting)

---

## 1. Overview

DFMiner is a secure SQL query tool for Oracle Fusion Cloud, designed for enterprise data migration teams. It provides:

- **Dual execution modes**: BIP SOAP passthrough (arbitrary SQL) and REST API translation (simple SELECT)
- **Connection management**: Multiple Oracle pods with Basic, OAuth2, or MFA authentication
- **Schema browsing**: Live introspection of Fusion table metadata
- **AI-assisted SQL**: Natural language to SQL generation
- **Data masking**: Column-level redaction for sensitive data (PII, financial)
- **Table access control**: Allow/block lists with SQL LIKE patterns
- **Full audit trail**: Every query, export, and mutation is logged
- **Export to DASM**: Send results to DataForge AI pipeline via MinIO

### Architecture

```
Browser → Nginx (/api/dfminer/) → DFMiner API (FastAPI, port 8001)
                                       │
                                       ├── BIP SOAP → Oracle Fusion Cloud
                                       ├── REST API → Oracle Fusion Cloud
                                       ├── Platform DB (PostgreSQL)
                                       ├── Client Data DB (PostgreSQL)
                                       ├── Redis (cache, rate limiting)
                                       └── Celery Worker (async queries)
```

---

## 2. Getting Started

### Prerequisites

- DataForge AI platform running (Docker Compose)
- Valid DASM user account (Admin or Power User role)
- Oracle Fusion Cloud pod URL and credentials

### Accessing DFMiner

1. Log in to DataForge AI at `http://localhost:3001`
2. Click **DFMiner** in the sidebar navigation
3. The DFMiner workspace opens with the SQL editor

### First-Time Setup

1. **Create a connection**: Click the connection dropdown → "New Connection"
2. **Enter pod details**: Pod URL, username, password
3. **Test the connection**: Click "Test" to verify credentials
4. **Select the connection**: Choose it from the dropdown to start querying

---

## 3. Connections

### Connection Types

| Auth Type | Description | Use Case |
|-----------|-------------|----------|
| **Basic** | Username + password (base64 encoded) | Standard Fusion access |
| **OAuth2** | Client credentials flow | Service-to-service integrations |
| **MFA** | Basic + TOTP verification | High-security environments |

### Creating a Connection

**Option A — From Oracle API Config:**
If an Oracle API configuration already exists in DASM (Settings → Oracle API Config), you can import it:

1. Click "Import from Config"
2. Select the Oracle config from the dropdown
3. The pod URL and credentials are auto-populated
4. Click "Create"

**Option B — Manual:**

1. Click "New Connection"
2. Fill in:
   - **Name**: Descriptive name (e.g., "Production US Pod")
   - **Pod URL**: `https://xxxx-fa-ext.oraclecloud.com`
   - **Username**: Fusion integration user
   - **Password**: Encrypted at rest (Fernet + PBKDF2)
   - **Environment**: production / test / development
3. Click "Create"

### Testing Connections

Click "Test" on any connection to verify:
- Network connectivity to the Fusion pod
- Credential validity (Basic auth test against REST API)
- BIP SOAP availability (auto-detected)

The test result shows duration (ms) and the execution mode (BIP or REST).

### Proxy Configuration

For pods behind a corporate proxy:

1. Edit the connection → "Proxy" tab
2. Enter proxy URL: `http://proxy.corp.com:8080`
3. Optional: proxy username/password
4. Optional: disable SSL verification (not recommended for production)

---

## 4. Query Execution

### SQL Editor

The Monaco-based SQL editor provides:
- **Syntax highlighting** for Oracle SQL
- **Auto-complete** for table names, column names, and SQL keywords
- **Drag-and-drop** from Schema Browser

### Execution Modes

| Mode | Max Rows | When to Use |
|------|----------|-------------|
| **10 rows** | 10 | Quick preview / syntax check |
| **100 rows** | 100 | Data sampling |
| **1,000 rows** | 1,000 | Standard analysis |
| **10,000 rows** | 10,000 | Large extracts |
| **All Records** | 100,000 | Full table export (use with caution) |

### BIP SOAP vs REST API

DFMiner automatically selects the best execution method:

1. **BIP SOAP** (preferred): Supports any valid Oracle SQL — JOINs, subqueries, functions, aggregations. Requires the DFMiner_SQL BIP report deployed on the Fusion pod.

2. **REST API** (fallback): Converts simple `SELECT` statements to Fusion REST API calls. Supports 70+ standard Fusion tables. No BIP report required.

The status bar shows which mode was used after execution.

### Background Execution

For long-running queries:

1. Toggle "Background" mode in the editor toolbar
2. Click "Execute" — returns immediately with a query ID
3. The status indicator shows progress (queued → running → completed)
4. Results appear automatically when done
5. Cancel running queries via the "Cancel" button

### Rate Limiting

Queries are rate-limited to **120 per user per hour** (configurable). The remaining quota is shown in the status bar. When exceeded, wait for the retry-after period.

---

## 5. Schema Browser

The Schema Browser panel (right side) shows live Oracle Fusion metadata:

- **Tables**: Searchable list of available tables
- **Columns**: Click a table to see its columns with data types
- **Drag to editor**: Drag a table or column name into the SQL editor

### Table Browser

The Table Browser tab shows 70+ pre-mapped Fusion tables organized by module:

| Module | Example Tables |
|--------|---------------|
| Financials (AP/AR/GL) | AP_SUPPLIERS, AR_CUSTOMERS, GL_CODE_COMBINATIONS |
| Procurement | PO_HEADERS_ALL, PO_LINES_ALL |
| HCM | PER_ALL_PEOPLE_F, PER_ALL_ASSIGNMENTS_M |
| SCM / Inventory | EGP_SYSTEM_ITEMS_B, INV_ORG_PARAMETERS |
| Projects | PJF_PROJECTS_ALL_B, PJF_PROJ_ELEMENTS_B |

---

## 6. Saved Queries & Templates

### Saving Queries

1. Write your SQL in the editor
2. Click "Save" (bookmark icon)
3. Enter a name and optional description
4. Toggle "Shared" to make it visible to all users

### Query Templates

DFMiner ships with 45+ pre-built templates in 12 categories:

- General Ledger, Accounts Payable/Receivable
- Procurement, Inventory, Manufacturing
- HCM, Projects, Fixed Assets
- Setup & Configuration queries

Click a template to load it into the editor, then customize as needed.

---

## 7. Exporting Data

### Export Formats

| Format | Description |
|--------|-------------|
| **Excel (.xlsx)** | Formatted spreadsheet with auto-width columns |
| **CSV** | Comma-separated values for data pipelines |

Click the export icon after query execution to download results.

### Send to DASM

Export query results to the DataForge AI data pipeline:

1. Execute a query
2. Click "Send to DASM"
3. Select the target project
4. The file is uploaded to MinIO and registered in the File Catalog

### Save as Reference Table

Create a reference table in the Client Data DB from query results:

1. Execute a query
2. Click "Save as Reference Table"
3. Enter a table name (auto-prefixed with `ref_`)
4. The table is created with appropriate column types
5. Data is bulk-inserted into the Client Data DB

---

## 8. AI SQL Assistant

### Natural Language to SQL

1. Click the AI icon (sparkle) in the editor toolbar
2. Type a natural language question:
   - *"Show all active suppliers with their bank accounts"*
   - *"Count purchase orders by status for the last 30 days"*
3. The AI generates the SQL and inserts it into the editor
4. Review and execute

### Fix SQL Errors

When a query fails with an Oracle error:

1. The error message appears in the results panel
2. Click "Fix with AI" (if available)
3. The AI analyzes the error and suggests a corrected query

### Requirements

- AI Gateway must be running (separate container)
- Configured via `AI_GATEWAY_BASE_URL` environment variable

---

## 9. Admin Dashboard

Accessible via the gear icon → "Admin" tab. Requires admin role.

### Query Analytics

- **Total queries**: Count by status (completed/failed/cancelled)
- **Average duration**: Mean and P95 query execution time
- **Error rate**: Percentage of failed queries
- **Busiest users**: Top users by query count
- **Hourly distribution**: Query volume heat map

### Connection Health

- **Active/inactive connections**: Status overview
- **BIP availability**: Per-connection BIP SOAP status
- **Last test result**: Connectivity status and latency

### Table Access Rules

Control which tables users can query:

| Rule Type | Effect |
|-----------|--------|
| **allow** | Only matching tables can be queried |
| **block** | Matching tables are blocked (all others allowed) |

Rules use SQL LIKE patterns: `%SALARY%` blocks any table containing "SALARY".

**Priority**: Higher priority rules override lower ones. Global rules (no connection) apply everywhere.

### Data Masking Rules

Mask sensitive columns in query results:

| Masking Type | Example Input | Output |
|-------------|---------------|--------|
| **full** | `John Smith` | `***` |
| **partial** (show_first=2, show_last=2) | `123456789` | `12*****89` |
| **hash** | `SSN-123` | `a1b2c3d4e5f6` |
| **null** | `Salary: 50000` | `null` |
| **redact** | `Credit Card` | `[REDACTED]` |

Rules match on table + column patterns (SQL LIKE). Applied post-query, not via SQL rewriting.

---

## 10. Performance Tuning

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DFMINER_UVICORN_WORKERS` | 2 | API server worker processes |
| `DFMINER_DB_POOL_SIZE` | 5 | Platform DB connection pool size |
| `DFMINER_DB_MAX_OVERFLOW` | 10 | Max overflow connections above pool size |
| `DFMINER_DB_POOL_TIMEOUT` | 30 | Seconds to wait for a pool connection |
| `DFMINER_CLIENTDATA_DB_POOL_SIZE` | 3 | Client Data DB pool size |
| `DFMINER_HTTP_POOL_CONNECTIONS` | 10 | HTTP connection pool (to Oracle pods) |
| `DFMINER_HTTP_POOL_MAXSIZE` | 20 | Max HTTP connections per pool |
| `DFMINER_QUERY_TIMEOUT` | 300 | Query timeout in seconds |
| `DFMINER_MAX_ROWS` | 100000 | Default max rows per query |
| `DFMINER_RATE_LIMIT_PER_HOUR` | 120 | Max queries per user per hour |
| `DFMINER_GZIP_MIN_SIZE` | 1000 | GZip compression threshold (bytes) |
| `DFMINER_WORKER_CONCURRENCY` | 2 | Celery worker concurrency |

### Scaling Recommendations

| Concurrent Users | Workers | DB Pool | HTTP Pool | Celery Concurrency |
|-----------------|---------|---------|-----------|-------------------|
| 1–5 | 2 | 5 | 10 | 2 |
| 5–15 | 4 | 10 | 20 | 4 |
| 15–30 | 6 | 15 | 30 | 6 |
| 30+ | 8 | 20 | 40 | 8 |

### BIP Data Size Limit

Oracle BIP enforces a **500 MB** limit on online report data (`XDODataSizeLimitException`). For large tables:

- Use the **Max Rows** selector (100, 1000, 10000)
- Add a `WHERE` clause to filter data
- An Oracle Cloud admin can increase the limit via BI Publisher → Administration → Runtime Configuration

---

## 11. Troubleshooting

### Common Issues

| Issue | Cause | Solution |
|-------|-------|----------|
| "Invalid credentials" | Wrong username/password | Verify credentials in Fusion UI |
| "BIP report not found" | DFMiner_SQL report not deployed | See [BIP Setup Guide](DFMiner_BIP_Setup_Guide.md) or use REST mode |
| "Rate limit exceeded" | Too many queries | Wait for retry-after period |
| "Query timed out" | SQL too complex or large result | Add WHERE clause, reduce max rows |
| "Data size limit exceeded" | BIP 500 MB limit | Reduce rows or ask admin to increase limit |
| "Table access denied" | Admin block rule active | Contact admin to review table access rules |
| "REST resource not found" | Table not in REST mapping | Deploy BIP report for arbitrary SQL |

### Checking Service Health

```bash
# Quick health check
curl http://localhost:8001/api/dfminer/health

# Detailed health (DB, Celery, Redis)
curl http://localhost:8001/api/dfminer/health/detailed

# API documentation
open http://localhost:8001/api/dfminer/docs
```

### Viewing Logs

```bash
# DFMiner API logs
docker logs df-dasm-dfminer -f

# DFMiner worker logs
docker logs df-dasm-dfminer-worker -f

# All DFMiner logs
docker compose logs -f dfminer dfminer-worker
```

### Audit Trail

All operations are logged in the audit trail:
- Connection create/update/delete/test
- Query execute/cancel/export
- Admin rule changes

View via Admin Dashboard → Audit tab, or API: `GET /api/dfminer/audit`

---

*DFMiner v1.0.0 — Part of the DataForge AI Platform*
