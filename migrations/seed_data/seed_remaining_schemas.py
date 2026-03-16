"""
Seed remaining schemas + response_capture_config for all POST endpoints.
Covers: Customer, Supplier, Worker, PO, Invoice, Items, Tasks, and all child resources.
"""
import json
import os
import sqlalchemy as sa

url = os.environ.get("PLATFORM_DATABASE_URL", "")
engine = sa.create_engine(url.replace("+asyncpg", "").replace("postgresql+psycopg", "postgresql"))

def _f(name, ftype="string", required=False, max_len=None, desc=None):
    d = {"name": name, "type": ftype, "required": required}
    if max_len: d["maxLength"] = max_len
    if desc: d["description"] = desc
    return d

# Schemas for entities that already had endpoints but no writable_fields
SCHEMAS = {
    "FIN_CUSTOMER": {
        "writable": [
            _f("OrganizationName", "string", True, 360),
            _f("PartyType", "string", True, 30),
            _f("CustomerType", "string", False, 30),
            _f("CustomerClassCode", "string", False, 30),
            _f("AccountNumber", "string", False, 30),
            _f("TaxpayerIdentificationNumber", "string", False, 60),
            _f("CustomerCategoryCode", "string", False, 30),
            _f("IBANNumber", "string", False, 100),
            _f("JgzzFiscalCode", "string", False, 60),
            _f("DUNSNumber", "string", False, 9),
            _f("EmailAddress", "string", False, 320),
            _f("PhoneCountryCode", "string", False, 10),
            _f("PhoneAreaCode", "string", False, 10),
            _f("PhoneNumber", "string", False, 40),
            _f("URL", "string", False, 2000),
        ],
        "response": [
            _f("PartyId", "integer", True),
            _f("PartyNumber", "string"),
            _f("OrganizationName", "string"),
            _f("PartyType", "string"),
            _f("CustomerType", "string"),
            _f("AccountNumber", "string"),
            _f("Status", "string"),
            _f("CreationDate", "datetime"),
            _f("LastUpdateDate", "datetime"),
        ],
    },
    "FIN_SUPPLIER": {
        "writable": [
            _f("Supplier", "string", True, 360),
            _f("SupplierType", "string", False, 30),
            _f("TaxOrganizationType", "string", False, 25),
            _f("TaxpayerCountryCode", "string", False, 2),
            _f("TaxpayerIdentificationNumber", "string", False, 60),
            _f("AlternateName", "string", False, 320),
            _f("DUNSNumber", "string", False, 9),
            _f("OneTimeSupplierFlag", "boolean", False),
            _f("BusinessRelationship", "string", False, 30),
            _f("PaymentTerms", "string", False, 50),
            _f("InvoiceCurrencyCode", "string", False, 15),
            _f("PaymentCurrencyCode", "string", False, 15),
        ],
        "response": [
            _f("SupplierId", "integer", True),
            _f("SupplierNumber", "string"),
            _f("Supplier", "string"),
            _f("SupplierType", "string"),
            _f("Status", "string"),
            _f("SupplierPartyId", "integer"),
            _f("CreationDate", "datetime"),
        ],
    },
    "FIN_SUPPLIER_SITE": {
        "writable": [
            _f("SupplierSite", "string", True, 15),
            _f("ProcurementBusinessUnit", "string", True, 240),
            _f("AddressName", "string", True, 240),
            _f("Country", "string", True, 60),
            _f("AddressLine1", "string", True, 240),
            _f("AddressLine2", "string", False, 240),
            _f("City", "string", False, 60),
            _f("State", "string", False, 60),
            _f("PostalCode", "string", False, 60),
            _f("EmailAddress", "string", False, 320),
            _f("PhoneNumber", "string", False, 40),
        ],
        "response": [
            _f("SupplierSiteId", "integer", True),
            _f("SupplierSite", "string"),
            _f("ProcurementBusinessUnit", "string"),
            _f("Status", "string"),
        ],
    },
    "HCM_WORKER": {
        "writable": [
            _f("DateOfBirth", "date", True),
            _f("LastName", "string", True, 150),
            _f("FirstName", "string", True, 150),
            _f("MiddleName", "string", False, 80),
            _f("Title", "string", False, 30),
            _f("Gender", "string", False, 30),
            _f("NationalIdNumber", "string", False, 60),
            _f("NationalIdType", "string", False, 30),
            _f("NationalIdCountry", "string", False, 30),
            _f("CitizenshipLegislationCode", "string", False, 30),
            _f("HireDate", "date", True),
            _f("LegalEmployerName", "string", True, 240),
            _f("BusinessUnitName", "string", True, 240),
            _f("ActionCode", "string", True, 30),
            _f("PersonEmail", "string", False, 240),
            _f("WorkPhoneNumber", "string", False, 60),
            _f("assignments", "array", False),
        ],
        "response": [
            _f("PersonId", "integer", True),
            _f("PersonNumber", "string"),
            _f("DisplayName", "string"),
            _f("DateOfBirth", "date"),
            _f("HireDate", "date"),
            _f("CreationDate", "datetime"),
        ],
    },
    "HCM_ASSIGNMENT": {
        "writable": [
            _f("AssignmentName", "string", False, 80),
            _f("AssignmentType", "string", True, 30),
            _f("BusinessUnitName", "string", True, 240),
            _f("DepartmentName", "string", False, 240),
            _f("JobName", "string", False, 240),
            _f("LocationName", "string", False, 240),
            _f("GradeName", "string", False, 240),
            _f("PositionName", "string", False, 240),
            _f("ManagerPersonNumber", "string", False, 30),
            _f("ActionCode", "string", True, 30),
            _f("EffectiveStartDate", "date", True),
        ],
        "response": [
            _f("AssignmentId", "integer", True),
            _f("AssignmentNumber", "string"),
            _f("AssignmentName", "string"),
            _f("AssignmentType", "string"),
            _f("CreationDate", "datetime"),
        ],
    },
    "PPM_PROJECT": {
        "writable": [
            _f("ProjectName", "string", True, 240),
            _f("ProjectNumber", "string", False, 25),
            _f("Description", "string", False, 2000),
            _f("ProjectOrganizationName", "string", True, 240),
            _f("ProjectTypeClassName", "string", True, 30),
            _f("ProjectTypeName", "string", True, 120),
            _f("ProjectStatusName", "string", False, 80),
            _f("ProjectStartDate", "date", True),
            _f("ProjectFinishDate", "date", False),
            _f("ProjectCurrencyCode", "string", True, 15),
            _f("LegalEntityName", "string", False, 240),
            _f("ProjectManagerNumber", "string", False, 30),
        ],
        "response": [
            _f("ProjectId", "integer", True),
            _f("ProjectNumber", "string"),
            _f("ProjectName", "string"),
            _f("ProjectStatusName", "string"),
            _f("CreationDate", "datetime"),
        ],
    },
    "PPM_TASK": {
        "writable": [
            _f("TaskName", "string", True, 240),
            _f("TaskNumber", "string", False, 100),
            _f("Description", "string", False, 2000),
            _f("TaskStartDate", "date", False),
            _f("TaskFinishDate", "date", False),
            _f("TaskManagerPersonNumber", "string", False, 30),
            _f("ChargeableFlag", "boolean", False),
            _f("BillableFlag", "boolean", False),
        ],
        "response": [
            _f("TaskId", "integer", True),
            _f("TaskNumber", "string"),
            _f("TaskName", "string"),
            _f("CreationDate", "datetime"),
        ],
    },
    "PROC_PO": {
        "writable": [
            _f("OrderNumber", "string", False, 30),
            _f("ProcurementBusinessUnit", "string", True, 240),
            _f("Supplier", "string", True, 360),
            _f("SupplierSite", "string", False, 15),
            _f("BuyerEmailAddress", "string", False, 320),
            _f("CurrencyCode", "string", True, 15),
            _f("Description", "string", False, 240),
            _f("lines", "array", False),
        ],
        "response": [
            _f("POHeaderId", "integer", True),
            _f("OrderNumber", "string"),
            _f("ProcurementBusinessUnit", "string"),
            _f("Supplier", "string"),
            _f("Status", "string"),
            _f("TotalAmount", "number"),
            _f("CreationDate", "datetime"),
        ],
    },
    "PROC_PO_LINE": {
        "writable": [
            _f("LineNumber", "integer", True),
            _f("LineType", "string", True, 30),
            _f("ItemDescription", "string", True, 240),
            _f("Quantity", "number", True),
            _f("UOM", "string", True, 25),
            _f("Price", "number", True),
            _f("Amount", "number", False),
            _f("CategoryName", "string", False, 250),
        ],
        "response": [
            _f("POLineId", "integer", True),
            _f("LineNumber", "integer"),
            _f("ItemDescription", "string"),
            _f("Quantity", "number"),
            _f("Price", "number"),
        ],
    },
    "PROC_REQ": {
        "writable": [
            _f("RequisitioningBusinessUnit", "string", True, 240),
            _f("Description", "string", False, 240),
            _f("lines", "array", False),
        ],
        "response": [
            _f("RequisitionHeaderId", "integer", True),
            _f("Requisition", "string"),
            _f("Status", "string"),
            _f("CreationDate", "datetime"),
        ],
    },
    "FIN_INVOICE": {
        "writable": [
            _f("InvoiceNumber", "string", True, 50),
            _f("InvoiceDate", "date", True),
            _f("BusinessUnit", "string", True, 240),
            _f("Supplier", "string", True, 360),
            _f("SupplierSite", "string", False, 15),
            _f("InvoiceAmount", "number", True),
            _f("InvoiceCurrencyCode", "string", True, 15),
            _f("Description", "string", False, 240),
            _f("PaymentTerms", "string", False, 50),
            _f("InvoiceType", "string", False, 25),
            _f("invoiceLines", "array", False),
        ],
        "response": [
            _f("InvoiceId", "integer", True),
            _f("InvoiceNumber", "string"),
            _f("InvoiceDate", "date"),
            _f("InvoiceAmount", "number"),
            _f("AmountPaid", "number"),
            _f("ValidationStatus", "string"),
            _f("ApprovalStatus", "string"),
            _f("CreationDate", "datetime"),
        ],
    },
    "FIN_INVOICE_LINE": {
        "writable": [
            _f("LineNumber", "integer", True),
            _f("LineType", "string", True, 25),
            _f("Amount", "number", True),
            _f("Description", "string", False, 240),
            _f("Quantity", "number", False),
            _f("UnitPrice", "number", False),
        ],
        "response": [
            _f("InvoiceLineId", "integer", True),
            _f("LineNumber", "integer"),
            _f("Amount", "number"),
        ],
    },
    "SCM_ITEM": {
        "writable": [
            _f("ItemNumber", "string", True, 300),
            _f("ItemDescription", "string", True, 240),
            _f("OrganizationCode", "string", True, 18),
            _f("ItemType", "string", False, 30),
            _f("PrimaryUOMCode", "string", True, 3),
            _f("ItemStatusCode", "string", False, 10),
            _f("LongDescription", "string", False, 4000),
            _f("UserItemType", "string", False, 80),
        ],
        "response": [
            _f("ItemId", "integer", True),
            _f("ItemNumber", "string"),
            _f("ItemDescription", "string"),
            _f("OrganizationCode", "string"),
            _f("ItemStatusCode", "string"),
            _f("CreationDate", "datetime"),
        ],
    },
}

def build_rcc(schema_key, endpoint_code):
    schema = SCHEMAS.get(schema_key, {})
    resp_fields = schema.get("response", [])
    if not resp_fields:
        return None
    capture = []
    key_field = None
    for f in resp_fields:
        c = {"response_path": f["name"], "column_name": f["name"], "data_type": f.get("type", "string")}
        if f.get("required") and f.get("type") in ("integer", "number"):
            c["is_key"] = True
            if not key_field: key_field = f["name"]
        capture.append(c)
    return {
        "reference_table_name": f"ref_{endpoint_code.lower()}_responses",
        "capture_from_post": capture,
        "key_column": key_field,
        "enrich_via_get": {"enabled": True, "endpoint_method": "GET", "additional_fields": []},
    }

with engine.begin() as conn:
    # 1. Update/create schemas for existing endpoints
    for sk, sd in SCHEMAS.items():
        existing = conn.execute(sa.text(
            "SELECT id FROM oracle_fusion_schemas WHERE endpoint_code = :code AND is_latest = true"
        ), {"code": sk}).fetchone()

        if existing:
            conn.execute(sa.text("""
                UPDATE oracle_fusion_schemas SET
                    writable_fields = :wf, read_only_fields = :rof,
                    fields = :fields, required_fields = :rf, optional_fields = :of,
                    sample_request_payload = :srp, sample_response_payload = :srsp,
                    extraction_success = true, extraction_method = 'doc_seed',
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = :id
            """), {
                "id": str(existing[0]),
                "wf": json.dumps(sd["writable"]),
                "rof": json.dumps(sd["response"]),
                "fields": json.dumps(sd["writable"] + sd["response"]),
                "rf": json.dumps([f for f in sd["writable"] if f.get("required")]),
                "of": json.dumps([f for f in sd["writable"] if not f.get("required")]),
                "srp": json.dumps({f["name"]: f"<{f['type']}>" for f in sd["writable"]}),
                "srsp": json.dumps({f["name"]: f"<{f['type']}>" for f in sd["response"]}),
            })
            print(f"Updated schema: {sk}")
        else:
            # Find POST endpoint URL
            ep_row = conn.execute(sa.text(
                "SELECT rest_endpoint_url FROM oracle_fusion_endpoints WHERE endpoint_code = :code"
            ), {"code": f"{sk}_REST_CREATE"}).fetchone()
            ep_url = ep_row[0] if ep_row else ""

            conn.execute(sa.text("""
                INSERT INTO oracle_fusion_schemas (
                    endpoint_code, endpoint_url, protocol, extraction_method,
                    raw_schema, fields, required_fields, optional_fields,
                    writable_fields, updatable_fields, read_only_fields,
                    sample_request_payload, sample_response_payload,
                    extraction_success, is_latest, schema_version, created_by
                ) VALUES (
                    :ec, :eu, 'REST', 'doc_seed',
                    :rs, :fields, :rf, :of,
                    :wf, :wf, :rof,
                    :srp, :srsp,
                    true, true, 'v1', 'seed_script'
                )
            """), {
                "ec": sk, "eu": ep_url,
                "rs": json.dumps({"source": "docs/Endpoints", "seeded": True}),
                "fields": json.dumps(sd["writable"] + sd["response"]),
                "rf": json.dumps([f for f in sd["writable"] if f.get("required")]),
                "of": json.dumps([f for f in sd["writable"] if not f.get("required")]),
                "wf": json.dumps(sd["writable"]),
                "rof": json.dumps(sd["response"]),
                "srp": json.dumps({f["name"]: f"<{f['type']}>" for f in sd["writable"]}),
                "srsp": json.dumps({f["name"]: f"<{f['type']}>" for f in sd["response"]}),
            })
            print(f"Created schema: {sk}")

    # 2. Set response_capture_config on ALL POST endpoints
    rows = conn.execute(sa.text("""
        SELECT id, endpoint_code FROM oracle_fusion_endpoints
        WHERE rest_method = 'POST' AND response_capture_config IS NULL
    """)).fetchall()

    rcc_count = 0
    for row in rows:
        ep_id, ep_code = row
        # Try to match schema key
        matched = None
        for sk in SCHEMAS:
            if ep_code == f"{sk}_REST_CREATE" or ep_code.startswith(sk):
                matched = sk
                break
        if not matched:
            # Try stripping _REST_CREATE
            base = ep_code.replace("_REST_CREATE", "")
            if base in SCHEMAS:
                matched = base

        if matched:
            rcc = build_rcc(matched, ep_code)
            if rcc:
                conn.execute(sa.text("""
                    UPDATE oracle_fusion_endpoints
                    SET response_capture_config = :rcc, updated_at = CURRENT_TIMESTAMP
                    WHERE id = :id
                """), {"id": str(ep_id), "rcc": json.dumps(rcc)})
                rcc_count += 1
        else:
            # Generic RCC for child/sub-entity endpoints not in SCHEMAS dict
            parts = ep_code.replace("_REST_CREATE", "").split("_")
            entity_label = " ".join(p.capitalize() for p in parts[1:])
            generic_rcc = {
                "enabled": True,
                "capture_mode": "full_response",
                "store_as_reference": True,
                "reference_table_prefix": "resp_",
                "capture_fields": "auto",
                "description": f"Auto-capture POST response for {entity_label}",
            }
            conn.execute(sa.text("""
                UPDATE oracle_fusion_endpoints
                SET response_capture_config = :rcc, updated_at = CURRENT_TIMESTAMP
                WHERE id = :id
            """), {"id": str(ep_id), "rcc": json.dumps(generic_rcc)})
            rcc_count += 1

    print(f"\nResponse capture configs updated: {rcc_count}")

# Final summary
with engine.connect() as conn:
    total = conn.execute(sa.text("SELECT COUNT(*) FROM oracle_fusion_endpoints")).scalar()
    post = conn.execute(sa.text("SELECT COUNT(*) FROM oracle_fusion_endpoints WHERE rest_method = 'POST'")).scalar()
    rcc = conn.execute(sa.text("SELECT COUNT(*) FROM oracle_fusion_endpoints WHERE response_capture_config IS NOT NULL")).scalar()
    schemas = conn.execute(sa.text("SELECT COUNT(*) FROM oracle_fusion_schemas WHERE is_latest = true AND extraction_success = true")).scalar()

print(f"\n=== FINAL STATE ===")
print(f"Total endpoints:      {total}")
print(f"  POST endpoints:     {post}")
print(f"  With resp capture:  {rcc}")
print(f"Schemas (success):    {schemas}")
