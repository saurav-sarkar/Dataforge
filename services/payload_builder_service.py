"""
PayloadBuilderService — Dynamic Nested JSON Payload Builder
═══════════════════════════════════════════════════════════════════════════

Entity-agnostic: works for Suppliers, Customers, Items, Invoices, etc.
All structure comes from OracleFusionEndpoint + OracleFusionSchema config.

Builds nested Oracle Fusion REST payloads by:
1. Mapping load-table columns → Oracle API field names (column_definitions.api_field_name)
2. Filtering to only writable/insertable fields (OracleFusionSchema.writable_fields)
3. Trimming empty/whitespace-only non-mandatory fields (payload trim service)
4. Discovering child endpoints via rest_parent_endpoint_id
5. Querying child load tables for matching rows (linked by _src_id)
6. Nesting child arrays under the parent payload using the child resource name

Example output (Supplier with nested Sites — trimmed):
{
  "Supplier": "Acme Corp",
  "SupplierType": "SPEND_AUTHORIZED",
  "sites": [
    { "SupplierSite": "HQ", "addresses": [{ "AddressLine1": "123 Main St" }] }
  ]
}
"""

import re
import logging
from typing import Dict, Any, Optional, List, Set
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.orm import Session

from src.models.oracle_fusion_models import OracleFusionEndpoint, OracleFusionSchema
from src.models.table_registry_clientdata_models import LoadTableDefinition

logger = logging.getLogger(__name__)

# Standard load-table tracking columns — never include in POST payload
_STANDARD_PREFIXES = (
    '_load_', '_src_', '_oracle_', '_error_', '_retry_',
    '_created_', '_updated_', '_validation_', '_execution_',
    '_parent_',
)

# Safe SQL identifier
_IDENT_RE = re.compile(r'^[a-zA-Z_][a-zA-Z0-9_]{0,62}$')


class PayloadBuilderService:
    """
    Builds Oracle Fusion REST JSON payloads dynamically.

    All entity-specific logic comes from configuration, not code:
    - OracleFusionEndpoint defines the REST hierarchy (parent-child)
    - OracleFusionSchema.writable_fields defines which fields are insertable
    - LoadTableDefinition.column_definitions maps DB columns → API field names
    """

    def __init__(self, platform_db: Session, clientdata_db: Session):
        self.platform_db = platform_db
        self.clientdata_db = clientdata_db
        # Caches (cleared per execution)
        self._schema_cache: Dict[str, Optional[OracleFusionSchema]] = {}
        self._child_endpoints_cache: Dict[str, List[OracleFusionEndpoint]] = {}
        self._load_table_cache: Dict[str, Optional[LoadTableDefinition]] = {}
        self._required_fields_cache: Dict[str, Set[str]] = {}

    # ═══════════════════════════════════════════════════════════════════════
    # Public API
    # ═══════════════════════════════════════════════════════════════════════

    def build_payload(
        self,
        endpoint: OracleFusionEndpoint,
        row_data: Dict[str, Any],
        col_to_api: Dict[str, str],
        include_children: bool = True,
        writable_only: bool = True,
        trim: bool = True,
    ) -> Dict[str, Any]:
        """
        Build a POST payload for a single parent row, optionally nesting children.

        Args:
            endpoint: The OracleFusionEndpoint to POST to
            row_data: Dict of column→value from the load table row
            col_to_api: Mapping of load table column name → Oracle API field name
            include_children: Whether to recursively add child endpoint arrays
            writable_only: Filter fields to only those in writable_fields schema
            trim: Strip empty non-mandatory fields and trim whitespace

        Returns:
            Nested JSON dict ready for Oracle Fusion REST POST
        """
        # Step 1: Build the flat parent payload
        writable_set = self._get_writable_fields(endpoint) if writable_only else None
        payload = self._map_row_to_payload(row_data, col_to_api, writable_set)

        # Step 2: Nest child endpoint data if requested
        if include_children:
            src_id = row_data.get('_src_id')
            if src_id:
                children = self._get_child_endpoints(endpoint)
                for child_ep in children:
                    child_resource_name = self._get_child_resource_name(child_ep)
                    child_rows = self._fetch_child_rows(child_ep, str(src_id))

                    if child_rows:
                        child_col_to_api = self._build_column_api_map(child_ep)
                        child_writable = self._get_writable_fields(child_ep) if writable_only else None
                        child_payloads = []

                        for child_row in child_rows:
                            child_payload = self._map_row_to_payload(
                                child_row, child_col_to_api, child_writable
                            )
                            # Recurse: children of children (e.g., Sites → Addresses)
                            child_src_id = child_row.get('_src_id')
                            if child_src_id:
                                grandchildren = self._get_child_endpoints(child_ep)
                                for gc_ep in grandchildren:
                                    gc_name = self._get_child_resource_name(gc_ep)
                                    gc_rows = self._fetch_child_rows(gc_ep, str(child_src_id))
                                    if gc_rows:
                                        gc_col_to_api = self._build_column_api_map(gc_ep)
                                        gc_writable = self._get_writable_fields(gc_ep) if writable_only else None
                                        gc_payloads = [
                                            self._map_row_to_payload(r, gc_col_to_api, gc_writable)
                                            for r in gc_rows
                                        ]
                                        # Trim grandchild payloads
                                        if trim:
                                            gc_required = self._get_required_fields(gc_ep)
                                            gc_payloads = [
                                                self._trim_payload(p, gc_required) for p in gc_payloads
                                            ]
                                        gc_payloads = [p for p in gc_payloads if p]
                                        if gc_payloads:
                                            child_payload[gc_name] = gc_payloads

                            # Trim child payload (after grandchildren are nested)
                            if trim:
                                child_required = self._get_required_fields(child_ep)
                                child_payload = self._trim_payload(child_payload, child_required)

                            if child_payload:
                                child_payloads.append(child_payload)

                        if child_payloads:
                            payload[child_resource_name] = child_payloads

        # Step 3: Trim the parent payload
        if trim:
            required_set = self._get_required_fields(endpoint)
            payload = self._trim_payload(payload, required_set)

        return payload

    def build_payload_preview(
        self,
        endpoint: OracleFusionEndpoint,
        row_data: Dict[str, Any],
        col_to_api: Dict[str, str],
    ) -> Dict[str, Any]:
        """
        Build a full nested payload for preview/dry-run purposes.
        Always includes children and writable-only filtering.
        Returns a dict with the payload and metadata.
        """
        payload = self.build_payload(
            endpoint, row_data, col_to_api,
            include_children=True, writable_only=True,
        )

        children = self._get_child_endpoints(endpoint)
        child_info = [
            {
                "endpoint_code": c.endpoint_code,
                "endpoint_name": c.endpoint_name,
                "resource_name": self._get_child_resource_name(c),
                "count": len(payload.get(self._get_child_resource_name(c), [])),
            }
            for c in children
        ]

        return {
            "payload": payload,
            "endpoint_code": endpoint.endpoint_code,
            "endpoint_name": endpoint.endpoint_name,
            "post_url": endpoint.rest_endpoint_url,
            "field_count": len(payload),
            "children": child_info,
        }

    # ═══════════════════════════════════════════════════════════════════════
    # Internal: Field Mapping
    # ═══════════════════════════════════════════════════════════════════════

    def _map_row_to_payload(
        self,
        row_data: Dict[str, Any],
        col_to_api: Dict[str, str],
        writable_fields: Optional[Set[str]] = None,
    ) -> Dict[str, Any]:
        """
        Map a load-table row dict → Oracle API field dict.
        Skips None values and filters to writable fields if provided.
        """
        payload: Dict[str, Any] = {}
        for col_name, api_field in col_to_api.items():
            # Skip if writable filter is active and field not writable
            if writable_fields and api_field not in writable_fields:
                continue
            value = row_data.get(col_name)
            if value is not None:
                payload[api_field] = value
        return payload

    def _build_column_api_map(self, endpoint: OracleFusionEndpoint) -> Dict[str, str]:
        """
        Build column→api_field_name map from the endpoint's load table
        column_definitions.
        """
        load_table = self._get_load_table_for_endpoint(endpoint)
        if not load_table or not load_table.column_definitions:
            # Fall back to endpoint's own field_mappings if available
            if endpoint.field_mappings and isinstance(endpoint.field_mappings, dict):
                return {k: v for k, v in endpoint.field_mappings.items()
                        if not any(k.startswith(p) for p in _STANDARD_PREFIXES)}
            return {}

        col_map: Dict[str, str] = {}
        col_defs = load_table.column_definitions

        if isinstance(col_defs, list):
            for col_def in col_defs:
                col_name = col_def.get("name", "")
                api_name = col_def.get("api_field_name")
                if api_name and not any(col_name.startswith(p) for p in _STANDARD_PREFIXES):
                    col_map[col_name] = api_name
        elif isinstance(col_defs, dict):
            for col_name, col_def in col_defs.items():
                if isinstance(col_def, dict):
                    api_name = col_def.get("api_field_name")
                    if api_name and not any(col_name.startswith(p) for p in _STANDARD_PREFIXES):
                        col_map[col_name] = api_name

        return col_map

    # ═══════════════════════════════════════════════════════════════════════
    # Trim Service — Strip empty non-mandatory fields, trim whitespace
    # ═══════════════════════════════════════════════════════════════════════

    def _trim_payload(
        self,
        payload: Dict[str, Any],
        required_fields: Set[str],
    ) -> Dict[str, Any]:
        """
        Trim a payload dict:
        1. Trim whitespace from string values
        2. Remove empty strings / whitespace-only strings for non-required fields
        3. Remove None values for non-required fields
        4. Keep required fields even if empty (Oracle validates them server-side)
        5. Preserve child arrays (lists) — they are already trimmed at their level

        This reduces payload size and avoids Oracle validation errors for
        optional fields that have no meaningful data.
        """
        trimmed: Dict[str, Any] = {}
        for field_name, value in payload.items():
            # Child arrays — always keep (already trimmed at their level)
            if isinstance(value, list):
                if value:  # Non-empty array
                    trimmed[field_name] = value
                continue

            # Required field — always keep, but still trim whitespace
            if field_name in required_fields:
                if isinstance(value, str):
                    trimmed[field_name] = value.strip()
                else:
                    trimmed[field_name] = value
                continue

            # Optional field — apply full trim logic
            if value is None:
                continue  # Drop null optional fields

            if isinstance(value, str):
                stripped = value.strip()
                if not stripped:
                    continue  # Drop empty/whitespace-only optional strings
                trimmed[field_name] = stripped
            else:
                trimmed[field_name] = value

        return trimmed

    def _get_required_fields(self, endpoint: OracleFusionEndpoint) -> Set[str]:
        """
        Get the set of required (mandatory) field names from OracleFusionSchema.
        Reads the 'required' flag from writable_fields metadata.
        Returns empty set if no schema exists (= nothing mandatory known).
        """
        code = endpoint.endpoint_code
        if code in self._required_fields_cache:
            return self._required_fields_cache[code]

        # Ensure schema is loaded
        schema = self._get_schema(endpoint)
        required: Set[str] = set()

        if schema and schema.writable_fields:
            wf = schema.writable_fields
            if isinstance(wf, list):
                for field_def in wf:
                    if isinstance(field_def, dict) and field_def.get("required"):
                        name = field_def.get("name") or field_def.get("title")
                        if name:
                            required.add(name)
            elif isinstance(wf, dict):
                for field_name, field_meta in wf.items():
                    if isinstance(field_meta, dict) and field_meta.get("required"):
                        required.add(field_name)

        # Also check the dedicated required_fields column
        if schema and schema.required_fields:
            rf = schema.required_fields
            if isinstance(rf, list):
                for item in rf:
                    if isinstance(item, str):
                        required.add(item)
                    elif isinstance(item, dict):
                        name = item.get("name") or item.get("title")
                        if name:
                            required.add(name)
            elif isinstance(rf, dict):
                required.update(rf.keys())

        self._required_fields_cache[code] = required
        return required

    # ═══════════════════════════════════════════════════════════════════════
    # Internal: Schema & Writable Fields
    # ═══════════════════════════════════════════════════════════════════════

    def _get_schema(self, endpoint: OracleFusionEndpoint) -> Optional[OracleFusionSchema]:
        """Get the latest OracleFusionSchema for an endpoint (cached)."""
        code = endpoint.endpoint_code
        if code not in self._schema_cache:
            self._schema_cache[code] = (
                self.platform_db.query(OracleFusionSchema)
                .filter(
                    OracleFusionSchema.endpoint_code == code,
                    OracleFusionSchema.is_latest == True,  # noqa: E712
                )
                .first()
            )
        return self._schema_cache[code]

    def _get_writable_fields(self, endpoint: OracleFusionEndpoint) -> Optional[Set[str]]:
        """
        Get the set of writable (insertable) field names from OracleFusionSchema.
        Returns None if no schema exists (= allow all fields).
        """
        schema = self._get_schema(endpoint)
        if not schema or not schema.writable_fields:
            return None  # No schema → don't filter

        # writable_fields can be a list of field names or a dict of field_name→metadata
        wf = schema.writable_fields
        if isinstance(wf, list):
            return set(wf)
        elif isinstance(wf, dict):
            return set(wf.keys())
        return None

    # ═══════════════════════════════════════════════════════════════════════
    # Internal: Child Endpoint Discovery
    # ═══════════════════════════════════════════════════════════════════════

    def _get_child_endpoints(self, parent: OracleFusionEndpoint) -> List[OracleFusionEndpoint]:
        """
        Find all active child endpoints whose rest_parent_endpoint_id = parent.id.
        Ordered by load_sequence for deterministic nesting order.
        """
        key = str(parent.id)
        if key not in self._child_endpoints_cache:
            self._child_endpoints_cache[key] = (
                self.platform_db.query(OracleFusionEndpoint)
                .filter(
                    OracleFusionEndpoint.rest_parent_endpoint_id == parent.id,
                    OracleFusionEndpoint.is_active == True,  # noqa: E712
                )
                .order_by(OracleFusionEndpoint.load_sequence.asc().nullslast())
                .all()
            )
        return self._child_endpoints_cache[key]

    def _get_child_resource_name(self, child_endpoint: OracleFusionEndpoint) -> str:
        """
        Derive the JSON key name for nesting a child array.

        Oracle Fusion REST convention:
          /suppliers/{SupplierId}/child/sites → "sites"
          /suppliers/{SupplierId}/child/contacts → "contacts"

        Falls back to endpoint_code in lowercase if URL parsing fails.
        """
        url = child_endpoint.rest_endpoint_url or ""

        # Try to extract from /child/{resource_name} pattern
        match = re.search(r'/child/([^/?]+)', url)
        if match:
            return match.group(1)

        # Try last path segment
        segments = [s for s in url.rstrip('/').split('/') if s and not s.startswith('{')]
        if segments:
            return segments[-1]

        # Fallback: use endpoint_code, lower-cased, pluralized
        code = child_endpoint.endpoint_code or "children"
        # Convert PascalCase to camelCase
        name = code[0].lower() + code[1:] if code else "children"
        return name

    # ═══════════════════════════════════════════════════════════════════════
    # Internal: Child Row Fetching
    # ═══════════════════════════════════════════════════════════════════════

    def _fetch_child_rows(
        self,
        child_endpoint: OracleFusionEndpoint,
        parent_src_id: str,
    ) -> List[Dict[str, Any]]:
        """
        Fetch rows from a child endpoint's load table that belong to a parent record.

        Linking strategy (tried in order):
        1. _parent_oracle_id column (set during orchestration after parent POST)
        2. _src_id column (shared lineage from source table — same source record)

        Only returns rows with _load_status = 'pending'.
        """
        load_table = self._get_load_table_for_endpoint(child_endpoint)
        if not load_table:
            return []

        table_name = load_table.table_name
        if not _IDENT_RE.match(table_name):
            logger.error(f"Invalid child table name: {table_name}")
            return []

        # Query child rows linked by _src_id (common lineage)
        query = text(f'''
            SELECT * FROM "{table_name}"
            WHERE "_src_id" = :parent_src_id
            AND "_load_status" = 'pending'
            ORDER BY "_created_at"
        ''')

        try:
            result = self.clientdata_db.execute(query, {"parent_src_id": parent_src_id})
            return [dict(row) for row in result.mappings().all()]
        except Exception as e:
            logger.warning(
                f"Failed to fetch child rows from {table_name}: {e}",
                extra={"parent_src_id": parent_src_id},
            )
            return []

    def _get_load_table_for_endpoint(
        self, endpoint: OracleFusionEndpoint,
    ) -> Optional[LoadTableDefinition]:
        """Get the active load table for an endpoint (cached)."""
        key = str(endpoint.id)
        if key not in self._load_table_cache:
            self._load_table_cache[key] = (
                self.clientdata_db.query(LoadTableDefinition)
                .filter(
                    LoadTableDefinition.endpoint_id == endpoint.id,
                    LoadTableDefinition.is_active == True,  # noqa: E712
                )
                .first()
            )
        return self._load_table_cache[key]

    # ═══════════════════════════════════════════════════════════════════════
    # Cache Management
    # ═══════════════════════════════════════════════════════════════════════

    def clear_caches(self):
        """Clear all internal caches. Call between executions if needed."""
        self._schema_cache.clear()
        self._child_endpoints_cache.clear()
        self._load_table_cache.clear()
        self._required_fields_cache.clear()
