"""
Response Capture Service — Phase 5C: Reference Table Auto-Creation + Data Capture

Handles:
1. Extract fields from Oracle POST response per endpoint.response_capture_config
2. Auto-create reference table in Client Data DB if it doesn't exist
3. Insert captured data into reference table
4. (Future) Queue GET enrichment for minimal POST responses
"""
import json
import logging
from datetime import datetime
from typing import Dict, Any, Optional, List
from uuid import UUID, uuid4

from sqlalchemy import text
from sqlalchemy.orm import Session

from src.models.oracle_fusion_models import OracleFusionEndpoint
from src.models.table_registry_clientdata_models import ReferenceTableDefinition

logger = logging.getLogger(__name__)

# Standard columns every response-capture reference table gets
REFERENCE_STANDARD_COLUMNS = [
    {"name": "_ref_id", "type": "UUID PRIMARY KEY DEFAULT gen_random_uuid()"},
    {"name": "_src_id", "type": "UUID"},
    {"name": "_load_id", "type": "UUID"},
    {"name": "_extracted_at", "type": "TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP"},
    {"name": "_oracle_environment", "type": "VARCHAR(50)"},
    {"name": "_is_active", "type": "BOOLEAN NOT NULL DEFAULT true"},
]


class ResponseCaptureService:
    """Extract and persist Oracle POST response data into reference tables."""

    def __init__(self, platform_db: Session, clientdata_db: Session):
        self.platform_db = platform_db
        self.clientdata_db = clientdata_db

    # ─── Main Entry Point ────────────────────────────────────────────────

    def capture_post_response(
        self,
        endpoint: OracleFusionEndpoint,
        response_data: Dict[str, Any],
        src_id: Optional[str] = None,
        load_id: Optional[str] = None,
        oracle_environment: Optional[str] = None,
    ):
        """
        Capture fields from a POST response and insert into the reference table.

        Args:
            endpoint: The OracleFusionEndpoint (contains response_capture_config)
            response_data: Full JSON response from Oracle POST
            src_id: Source record UUID (link to source table)
            load_id: Load record UUID (link to load table)
            oracle_environment: Oracle environment name (e.g., 'TEST', 'PROD')
        """
        config = endpoint.response_capture_config
        if not config:
            return

        capture_fields = config.get("capture_from_post", [])
        if not capture_fields:
            return

        ref_table_name = config.get("reference_table_name")
        if not ref_table_name:
            ref_table_name = f"ref_{endpoint.endpoint_code}_responses"

        # Ensure reference table exists (auto-create if needed)
        self._ensure_reference_table(endpoint, config, ref_table_name)

        # Extract values from POST response
        row_data = self._extract_fields(response_data, capture_fields)

        # Add standard linking columns
        row_data["_src_id"] = src_id
        row_data["_load_id"] = load_id
        row_data["_oracle_environment"] = oracle_environment

        # Insert into reference table
        self._insert_reference_row(ref_table_name, row_data)

    # ─── Reference Table Auto-Creation ───────────────────────────────────

    def _ensure_reference_table(
        self,
        endpoint: OracleFusionEndpoint,
        config: Dict[str, Any],
        table_name: str,
    ):
        """Create the reference table if it doesn't exist yet."""
        # Check if physical table exists
        check_sql = text(
            "SELECT EXISTS ("
            "  SELECT 1 FROM information_schema.tables "
            "  WHERE table_schema = 'public' AND table_name = :table_name"
            ")"
        )
        exists = self.clientdata_db.execute(check_sql, {"table_name": table_name}).scalar()
        if exists:
            return

        logger.info(f"Auto-creating reference table: {table_name}")

        # Build DDL from capture config
        ddl = self._generate_reference_ddl(config, table_name)
        self.clientdata_db.execute(text(ddl))
        self.clientdata_db.commit()

        # Register in reference_table_definitions
        self._register_reference_table(endpoint, config, table_name)

    def _generate_reference_ddl(
        self, config: Dict[str, Any], table_name: str
    ) -> str:
        """Generate CREATE TABLE DDL from response_capture_config."""
        columns = []

        # Standard columns
        for std_col in REFERENCE_STANDARD_COLUMNS:
            columns.append(f'    "{std_col["name"]}" {std_col["type"]}')

        # Capture-from-POST columns
        for field in config.get("capture_from_post", []):
            col_name = field.get("column_name")
            data_type = field.get("data_type", "VARCHAR(255)")
            pg_type = self._map_data_type(data_type)
            columns.append(f'    "{col_name}" {pg_type}')

        # Enrich-via-GET additional columns
        enrich = config.get("enrich_via_get", {})
        if enrich.get("enabled"):
            for field in enrich.get("additional_fields", []):
                col_name = field.get("column_name")
                data_type = field.get("data_type", "VARCHAR(255)")
                pg_type = self._map_data_type(data_type)
                columns.append(f'    "{col_name}" {pg_type}')

        col_str = ",\n".join(columns)
        return f'CREATE TABLE IF NOT EXISTS "public"."{table_name}" (\n{col_str}\n);'

    def _register_reference_table(
        self,
        endpoint: OracleFusionEndpoint,
        config: Dict[str, Any],
        table_name: str,
    ):
        """Register the auto-created reference table in reference_table_definitions."""
        # Build column definitions for the registry
        col_defs = {}
        for field in config.get("capture_from_post", []):
            col_name = field.get("column_name")
            col_defs[col_name] = {
                "name": col_name,
                "data_type": self._map_data_type(field.get("data_type", "VARCHAR(255)")),
                "api_field_path": field.get("response_path"),
                "is_key": field.get("is_key", False),
            }

        enrich = config.get("enrich_via_get", {})
        if enrich.get("enabled"):
            for field in enrich.get("additional_fields", []):
                col_name = field.get("column_name")
                col_defs[col_name] = {
                    "name": col_name,
                    "data_type": self._map_data_type(field.get("data_type", "VARCHAR(255)")),
                    "api_field_path": field.get("response_path"),
                    "is_enriched": True,
                }

        key_column = config.get("key_column")
        key_columns = [key_column] if key_column else []

        # Dedup guard: skip registration if already exists
        existing = self.clientdata_db.query(ReferenceTableDefinition).filter(
            ReferenceTableDefinition.table_name == table_name,
        ).first()
        if existing:
            logger.info(f"Reference table definition already registered: {table_name}")
            return

        ref_def = ReferenceTableDefinition(
            id=uuid4(),
            table_name=table_name,
            display_name=f"Response Capture: {endpoint.endpoint_name}",
            description=f"Auto-created from response_capture_config for {endpoint.endpoint_code}",
            reference_type="response_capture",
            source_object_name=endpoint.endpoint_code,
            project_id=endpoint.project_id,
            column_definitions=col_defs,
            key_columns=key_columns,
            column_count=len(col_defs),
            extraction_status="active",
            is_active=True,
            is_system=True,
            created_by="system",
        )
        self.clientdata_db.add(ref_def)
        self.clientdata_db.commit()
        logger.info(f"Registered reference table definition: {table_name}")

    # ─── Field Extraction ────────────────────────────────────────────────

    def _extract_fields(
        self,
        response_data: Dict[str, Any],
        capture_fields: List[Dict[str, str]],
    ) -> Dict[str, Any]:
        """Extract specified fields from response JSON."""
        row = {}
        for field in capture_fields:
            response_path = field.get("response_path", "")
            column_name = field.get("column_name", "")

            # Support dotted path (e.g. "links.0.href")
            value = self._get_nested_value(response_data, response_path)
            row[column_name] = value
        return row

    def _get_nested_value(self, data: Dict[str, Any], path: str) -> Any:
        """Traverse nested dict/list by dotted path."""
        parts = path.split(".")
        current = data
        for part in parts:
            if current is None:
                return None
            if isinstance(current, dict):
                current = current.get(part)
            elif isinstance(current, list):
                try:
                    current = current[int(part)]
                except (ValueError, IndexError):
                    return None
            else:
                return None
        return current

    # ─── Insert ──────────────────────────────────────────────────────────

    def _insert_reference_row(self, table_name: str, row_data: Dict[str, Any]):
        """Insert a row into the reference table."""
        # Filter out None keys and standard cols that are auto-generated
        cols = []
        params = {}
        for col, val in row_data.items():
            if col == "_ref_id" or col == "_extracted_at":
                continue  # auto-generated
            if val is not None:
                safe_param = col.replace("-", "_")
                cols.append(col)
                if isinstance(val, (dict, list)):
                    params[safe_param] = json.dumps(val, default=str)
                else:
                    params[safe_param] = val

        if not cols:
            return

        col_str = ", ".join([f'"{c}"' for c in cols])
        val_str = ", ".join([f":{c.replace('-', '_')}" for c in cols])

        sql = text(
            f'INSERT INTO "public"."{table_name}" ({col_str}) VALUES ({val_str})'
        )
        self.clientdata_db.execute(sql, params)
        self.clientdata_db.commit()

    # ─── Type Mapping ────────────────────────────────────────────────────

    def _map_data_type(self, dtype: str) -> str:
        """Map config data type strings to PostgreSQL types."""
        mapping = {
            "bigint": "BIGINT",
            "integer": "INTEGER",
            "int": "INTEGER",
            "varchar": "VARCHAR(255)",
            "string": "VARCHAR(255)",
            "text": "TEXT",
            "boolean": "BOOLEAN",
            "timestamp": "TIMESTAMP",
            "date": "DATE",
            "numeric": "NUMERIC",
            "jsonb": "JSONB",
            "uuid": "UUID",
        }
        return mapping.get(dtype.lower(), "VARCHAR(255)")
