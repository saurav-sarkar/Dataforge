# DFMiner — BI Publisher SQL Passthrough Setup Guide

## Purpose

DFMiner can execute SQL queries against Oracle Fusion Cloud in two modes:

| Mode | Setup Required | Capabilities |
|------|---------------|--------------|
| **REST API** (default fallback) | None | Simple SELECT from known Fusion tables (70+ mapped) |
| **BIP SQL Passthrough** | This guide | Arbitrary SQL — JOINs, subqueries, CTEs, aggregations |

This guide walks through deploying a BI Publisher report on your Oracle Fusion pod that enables full SQL passthrough for DFMiner.

---

## Prerequisites

- Oracle Fusion Cloud instance (ERP, SCM, or HCM)
- User account with one of these roles:
  - **BI Administrator** (preferred)
  - **BI Publisher Administrator**
  - Or a custom role with the privilege: **Manage BI Publisher Reports**
- Access to **BI Publisher** (aka Oracle Analytics Publisher) within your Fusion instance

---

## Step 1 — Access BI Publisher

1. Log in to your Oracle Fusion Cloud instance
2. Navigate to **Tools > Reports and Analytics**
   - Or go directly to: `https://<your-pod>/analytics/saw.dll?bipublisher`
   - Or: **Navigator > Tools > BI Publisher**
3. You should see the BI Publisher Home page

> **Tip:** If you don't see the Reports and Analytics menu, your user role may not have BI Publisher access. Contact your Fusion admin to assign the **BI Consumer** or **BI Administrator** role.

---

## Step 2 — Create the Folder Structure

1. In BI Publisher, go to **Catalog** (left sidebar or top menu)
2. Navigate to **Shared Folders > Custom**
3. If a `Custom` folder doesn't exist, create it:
   - Click **New > Folder**
   - Name: `Custom`
4. Inside the `Custom` folder, create a `DFMiner` subfolder:
   - Click **New > Folder**
   - Name: `DFMiner`

The final path will be: `/Custom/DFMiner/`

---

## Step 3 — Create the Data Model

The Data Model defines a SQL query that wraps the user's SQL inside `DBMS_XMLGEN.GETXML()`, which executes it and returns the results as XML.

1. In the **Catalog**, navigate to `/Custom/DFMiner/`
2. Click **New > Data Model**
3. Set the **Data Model Name**: `DFMiner_SQL`
4. On the Data Model editor page:

### 3a — Add the SQL Data Set

1. Click **New Data Set > SQL Query**
2. Configure:
   - **Name**: `DS1`
   - **Data Source**: `ApplicationDB_FSCM` (the default Fusion transactional database)
     - If you need HCM data: use `ApplicationDB_HCM`
     - If you need CRM data: use `ApplicationDB_CRM`
   - **Type**: Standard SQL
   - **SQL Query**: Enter this exact query:

```sql
SELECT DBMS_XMLGEN.GETXML(:p_sql) AS XML_DATA FROM DUAL
```

> **How this works:** `DBMS_XMLGEN.GETXML()` is an Oracle built-in function that takes a SQL string, executes it, and returns the results as XML. The `:p_sql` is a standard bind parameter — BIP passes the user's SQL query as the parameter value. This approach is more reliable than lexical substitution (`&p_sql`) which does not work via SOAP on Fusion Cloud.

3. Click **OK** to save the data set

### 3b — Add the Parameter

1. In the Data Model editor, click the **Parameters** section (left panel)
2. Click **New Parameter** and configure:

| Property | Value |
|----------|-------|
| **Name** | `p_sql` |
| **Data Type** | String |
| **Default Value** | `SELECT 1 AS TEST_OK FROM DUAL` |
| **Parameter Type** | Text |
| **Display Label** | `SQL Query` |
| **Text Field Size** | 4000 |

> **Note:** Only one parameter is needed. DFMiner handles row limiting by wrapping the SQL with `SELECT * FROM (user_sql) WHERE ROWNUM <= N` before sending it.

### 3c — Test the Data Model (View Data)

1. Click **View Data** (top toolbar)
2. You should see the default query result:
   - Column: `XML_DATA`
   - Value: XML containing `<ROWSET><ROW><TEST_OK>1</TEST_OK></ROW></ROWSET>`
3. Try changing the `p_sql` parameter to: `SELECT SYSDATE AS TODAY FROM DUAL`
4. Click **View Data** again — you should see today's date in the XML output

If this works, your data model is configured correctly.

### 3d — Save Sample Data

1. After a successful **View Data**, click **Save as Sample Data** (in the View Data results area)
2. This saves the sample data for the report layout creation

### 3e — Save the Data Model

1. Click **Save** (or **Save As**)
2. Save to path: `/Custom/DFMiner/DFMiner_SQL`
3. Click **Save**

---

## Step 4 — Create the Report

1. Navigate to `/Custom/DFMiner/` in the Catalog
2. Click **New > Report**
3. Set:
   - **Report Name**: `DFMiner_SQL`
   - **Data Model**: Browse and select the `DFMiner_SQL` data model you just created
4. Click **Create Report**
5. A default layout will be generated — DFMiner reads the raw XML data, not the formatted layout
6. Save the report

> **Report Path:** The final report path should be `/Custom/DFMiner/DFMiner_SQL.xdo`. DFMiner uses this path in its SOAP requests.

---

## Step 5 — Verify in DFMiner

1. Open DFMiner in DataForge AI (sidebar > Tools > DFMiner)
2. Select your Oracle Fusion connection
3. Click **Verify BIP** in the connection dialog
4. If configured correctly, you should see: **"BIP report verified — query returned in Xms"**
5. The connection status changes to **Available**

### Test with a real query

Run a test query in the SQL editor:

```sql
SELECT * FROM POZ_SUPPLIERS WHERE ROWNUM <= 10
```

You should see supplier records in the results grid.

### Test a JOIN query

```sql
SELECT
    ps.VENDOR_ID,
    ps.SEGMENT1 AS SUPPLIER_CODE,
    hp.PARTY_NAME AS SUPPLIER_NAME,
    hl.ADDRESS1,
    hl.CITY,
    hl.COUNTRY,
    psc.FIRST_NAME || ' ' || psc.LAST_NAME AS CONTACT_NAME
FROM POZ_SUPPLIERS ps
JOIN HZ_PARTIES hp ON ps.PARTY_ID = hp.PARTY_ID
LEFT JOIN HZ_PARTY_SITES hps ON ps.PARTY_ID = hps.PARTY_ID
LEFT JOIN HZ_LOCATIONS hl ON hps.LOCATION_ID = hl.LOCATION_ID
LEFT JOIN POZ_SUPPLIER_CONTACTS psc ON hps.PARTY_SITE_ID = psc.PARTY_SITE_ID
WHERE ROWNUM <= 100
```

---

## Troubleshooting

### "BIP report test failed: Invalid SOAP XML: ..."

**Cause:** The SOAP response from Oracle contains characters that break XML parsing.

**Fix:**
1. This was a known issue — DFMiner now sanitizes SOAP responses automatically
2. Ensure you are running the latest DFMiner container image
3. If the issue persists, check DFMiner container logs: `docker compose logs dfminer`

### "BIP SOAP fault: ORA-00942: table or view does not exist"

**Cause:** The table name doesn't exist in the Fusion Cloud database.

**Fix:**
1. Fusion Cloud uses different table names than Oracle EBS:
   - Use `POZ_SUPPLIERS` (not `AP_SUPPLIERS`)
   - Use `POZ_SUPPLIER_SITES_ALL_M` (not `AP_SUPPLIER_SITES_ALL`)
2. Use DFMiner's Schema Browser to see available tables
3. Test the query in BIP's View Data first

### "BIP SOAP fault: ORA-19202: Error occurred in XML processing"

**Cause:** The SQL query itself has errors (syntax, wrong column names, etc.) or the table is not accessible.

**Fix:**
1. Check for trailing semicolons — DFMiner strips them automatically, but older versions may not
2. Single quotes in SQL should work (e.g., `WHERE status = 'ACTIVE'`)
3. Test the exact SQL in BIP's View Data feature
4. `DBMS_XMLGEN` can access application tables but NOT Oracle data dictionary views (`USER_TABLES`, `ALL_TABLES`, etc.) in Fusion Cloud SaaS

### "BIP report test failed: Session expired"

**Cause:** The authentication token has expired.

**Fix:**
1. DFMiner auto-retries with fresh credentials
2. If persistent, check that the credentials in the connection settings are still valid
3. Password changes in Fusion Security invalidate all cached sessions

### Schema Browser shows 0 tables

**Cause:** DFMiner uses a curated catalog of ~150 known Fusion Cloud tables. The Schema Browser doesn't query `USER_TABLES` (inaccessible via `DBMS_XMLGEN` in Fusion Cloud SaaS).

**Fix:**
1. The curated catalog covers the most common tables across all Fusion modules
2. You can query any accessible table by typing its name directly in the SQL editor
3. Click on any table in the Schema Browser to discover its columns via BIP

---

## Security Considerations

- The SQL passthrough report allows any SELECT query against the Fusion database
- DFMiner's **DML Guard** blocks INSERT, UPDATE, DELETE, DROP, and 21 other modification statements at the application level
- The `DBMS_XMLGEN` approach runs queries in a PL/SQL context — it can access application tables but NOT data dictionary views
- Consider restricting the BI Publisher report's permissions to specific users/roles
- The `ApplicationDB_FSCM` data source connects as the application schema user — it has read access to all FSCM tables
- For production environments, consider creating a restricted data source with a read-only database user

---

## Data Source Reference

| Data Source Name | Module | Common Tables |
|-----------------|--------|--------------|
| `ApplicationDB_FSCM` | Financials, SCM, Procurement | POZ_*, PO_*, AP_*, GL_*, FA_*, INV_*, AR_*, HZ_*, FND_* |
| `ApplicationDB_HCM` | Human Capital Management | PER_*, PAY_*, BEN_*, ABS_*, HR_* |
| `ApplicationDB_CRM` | CRM / Trading Community | HZ_*, ZX_* |

---

## Technical Reference — DFMiner BIP SOAP Request

For reference, this is the SOAP request DFMiner sends:

```xml
<soap:Envelope xmlns:soap="http://www.w3.org/2003/05/soap-envelope"
               xmlns:pub="http://xmlns.oracle.com/oxp/service/PublicReportService">
  <soap:Body>
    <pub:runReport>
      <pub:reportRequest>
        <pub:reportAbsolutePath>/Custom/DFMiner/DFMiner_SQL.xdo</pub:reportAbsolutePath>
        <pub:flattenXML>true</pub:flattenXML>
        <pub:attributeFormat>xml</pub:attributeFormat>
        <pub:byPassCache>true</pub:byPassCache>
        <pub:parameterNameValues>
          <pub:item>
            <pub:name>p_sql</pub:name>
            <pub:values>
              <pub:item>SELECT * FROM POZ_SUPPLIERS WHERE ROWNUM &lt;= 10</pub:item>
            </pub:values>
          </pub:item>
        </pub:parameterNameValues>
      </pub:reportRequest>
    </pub:runReport>
  </soap:Body>
</soap:Envelope>
```

**Endpoint:** `POST https://<pod>/xmlpserver/services/ExternalReportWSSService`
**Auth:** Basic Authentication (same credentials as REST API)
**Format:** XML (decoded from base64 `<reportBytes>` element in SOAP response)

### Response Processing Pipeline

1. BIP returns SOAP response with base64-encoded XML in `<reportBytes>`
2. DFMiner decodes base64 → BIP XML (`<DATA_DS><G_1><XML_DATA>...</XML_DATA></G_1></DATA_DS>`)
3. Deep search finds `XML_DATA` element containing DBMS_XMLGEN output
4. Sanitize XML (handle bare `&` chars, control characters in data)
5. Parse DBMS_XMLGEN XML: `<ROWSET><ROW><COL>val</COL></ROW></ROWSET>`
6. Extract columns from ALL rows (NULL columns omitted per-row by DBMS_XMLGEN)
7. Return structured (columns, rows) to the frontend

---

## Version History

| Date | Change |
|------|--------|
| 2026-02-25 | Initial version — lexical `&p_sql` approach |
| 2026-02-25 | **Major rewrite** — Switched to `DBMS_XMLGEN.GETXML(:p_sql)` bind parameter approach. Lexical approach broken via SOAP on Fusion Cloud. Removed `p_max_rows` parameter. Changed output from CSV to XML. Added XML sanitization, deep XML_DATA detection, SQL escaping fixes. |
