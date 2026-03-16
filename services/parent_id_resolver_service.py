"""
ParentIdResolverService — Real-time Parent Oracle ID Resolution
═══════════════════════════════════════════════════════════════════════════

When loading child resources (e.g., Supplier Sites, Addresses), the Oracle
REST URL requires the parent's Oracle ID:

    POST /suppliers/{SupplierId}/child/sites

This service resolves {SupplierId} at runtime by looking up:
1. The response capture table (ref_{endpoint_code}_responses) — populated
   immediately after the parent POST succeeds
2. Fallback to any reference table linked to the parent endpoint

Flow:
    Parent POST (Supplier) → 201 → Response captured to ref_suppliers_responses
         ↓
    ParentIdResolverService.resolve(parent_endpoint, src_id)
         ↓
    Queries ref table: WHERE _src_id = :src_id → returns SupplierId
         ↓
    Injects into child load table: UPDATE _parent_oracle_id = SupplierId
         ↓
    Builds child URL: /suppliers/{SupplierId}/child/sites
"""

import re
import logging
from typing import Dict, Any, Optional, List
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.orm import Session

from src.models.oracle_fusion_models import OracleFusionEndpoint
from src.models.table_registry_clientdata_models import ReferenceTableDefinition

logger = logging.getLogger(__name__)

# Safe SQL identifier
_IDENT_RE = re.compile(r'^[a-zA-Z_][a-zA-Z0-9_]{0,62}$')


class ParentIdResolverService:
    """
    Resolves parent Oracle IDs from response/reference tables
    for child URL construction and load table injection.
    """

    def __init__(self, platform_db: Session, clientdata_db: Session):
        self.platform_db = platform_db
        self.clientdata_db = clientdata_db

    # ═══════════════════════════════════════════════════════════════════════
    # Public API
    # ═══════════════════════════════════════════════════════════════════════

    def resolve_parent_oracle_id(
        self,
        parent_endpoint: OracleFusionEndpoint,
        src_id: str,
    ) -> Optional[str]:
        """
        Resolve the parent Oracle ID for a given source record.

        Lookup order:
        1. Response capture table (ref_{endpoint_code}_responses)
           → reads the key column (from response_capture_config.key_column
             or response_id_field)
        2. Any reference table linked to the parent endpoint

        Args:
            parent_endpoint: The parent OracleFusionEndpoint (e.g., Suppliers)
            src_id: The _src_id of the source record

        Returns:
            The parent Oracle ID string, or None if not found
        """
        # Strategy 1: Response capture table
        oracle_id = self._lookup_from_response_table(parent_endpoint, src_id)
        if oracle_id:
            return oracle_id

        # Strategy 2: Any reference table for this endpoint
        oracle_id = self._lookup_from_reference_tables(parent_endpoint, src_id)
        if oracle_id:
            return oracle_id

        logger.warning(
            f"Could not resolve parent Oracle ID for endpoint "
            f"{parent_endpoint.endpoint_code}, src_id={src_id}"
        )
        return None

    def inject_parent_ids_into_child_table(
        self,
        parent_endpoint: OracleFusionEndpoint,
        child_load_table_name: str,
        parent_oracle_id_map: Dict[str, str],
    ) -> int:
        """
        Bulk-update child load table rows with their resolved parent Oracle IDs.

        Args:
            parent_endpoint: The parent endpoint (for logging)
            child_load_table_name: Physical table name of the child load table
            parent_oracle_id_map: Dict of {src_id: parent_oracle_id}

        Returns:
            Number of rows updated
        """
        if not parent_oracle_id_map:
            return 0

        if not _IDENT_RE.match(child_load_table_name):
            logger.error(f"Invalid child table name: {child_load_table_name}")
            return 0

        updated = 0
        for src_id, parent_oracle_id in parent_oracle_id_map.items():
            update_sql = text(
                f'UPDATE "public"."{child_load_table_name}" '
                f'SET "_parent_oracle_id" = :parent_oracle_id, '
                f'    "_updated_at" = NOW() '
                f'WHERE "_src_id" = :src_id '
                f'AND "_load_status" = \'pending\''
            )
            result = self.clientdata_db.execute(update_sql, {
                "parent_oracle_id": parent_oracle_id,
                "src_id": src_id,
            })
            updated += result.rowcount

        if updated > 0:
            self.clientdata_db.commit()
            logger.info(
                f"Injected {updated} parent Oracle IDs into {child_load_table_name} "
                f"(parent: {parent_endpoint.endpoint_code})"
            )

        return updated

    def build_child_url(
        self,
        child_endpoint: OracleFusionEndpoint,
        parent_oracle_id: str,
    ) -> str:
        """
        Build the child POST URL by injecting the parent Oracle ID into
        the URL template.

        Example:
            Template: /fscmRestApi/resources/11.13.18.05/suppliers/{SupplierId}/child/sites
            Parent ID: 300000012345678
            Result:   /fscmRestApi/resources/11.13.18.05/suppliers/300000012345678/child/sites
        """
        url = child_endpoint.rest_endpoint_url or ""

        # Replace {ParamName} placeholders with the parent Oracle ID
        # Oracle REST URLs use {SupplierId}, {CustomerId}, etc.
        resolved_url = re.sub(r'\{[^}]+\}', parent_oracle_id, url, count=1)

        return resolved_url

    # ═══════════════════════════════════════════════════════════════════════
    # Internal: Response Table Lookup
    # ═══════════════════════════════════════════════════════════════════════

    def _lookup_from_response_table(
        self,
        parent_endpoint: OracleFusionEndpoint,
        src_id: str,
    ) -> Optional[str]:
        """
        Look up the parent Oracle ID from the response capture table.
        Table name: ref_{endpoint_code}_responses (or from config).
        """
        config = parent_endpoint.response_capture_config or {}
        ref_table_name = config.get("reference_table_name")
        if not ref_table_name:
            ref_table_name = f"ref_{parent_endpoint.endpoint_code}_responses"

        if not _IDENT_RE.match(ref_table_name):
            return None

        # Determine the key column (the Oracle ID column)
        key_column = self._get_key_column(parent_endpoint, config)
        if not key_column or not _IDENT_RE.match(key_column):
            return None

        # Check if the table exists
        check_sql = text(
            "SELECT EXISTS ("
            "  SELECT 1 FROM information_schema.tables "
            "  WHERE table_schema = 'public' AND table_name = :table_name"
            ")"
        )
        exists = self.clientdata_db.execute(
            check_sql, {"table_name": ref_table_name}
        ).scalar()

        if not exists:
            return None

        # Query for the Oracle ID
        query = text(
            f'SELECT "{key_column}" FROM "public"."{ref_table_name}" '
            f'WHERE "_src_id" = :src_id '
            f'AND "_is_active" = true '
            f'ORDER BY "_extracted_at" DESC '
            f'LIMIT 1'
        )

        try:
            result = self.clientdata_db.execute(query, {"src_id": src_id}).scalar()
            if result is not None:
                return str(result)
        except Exception as e:
            logger.warning(
                f"Response table lookup failed for {ref_table_name}: {e}",
                extra={"src_id": src_id},
            )

        return None

    def _lookup_from_reference_tables(
        self,
        parent_endpoint: OracleFusionEndpoint,
        src_id: str,
    ) -> Optional[str]:
        """
        Fallback: search any reference table linked to this endpoint
        for a matching _src_id → Oracle ID.
        """
        # Find reference tables for this endpoint
        ref_tables = (
            self.clientdata_db.query(ReferenceTableDefinition)
            .filter(
                ReferenceTableDefinition.source_object_name == parent_endpoint.endpoint_code,
                ReferenceTableDefinition.is_active == True,  # noqa: E712
            )
            .order_by(ReferenceTableDefinition.created_at.desc())
            .limit(5)
            .all()
        )

        for ref_def in ref_tables:
            table_name = ref_def.table_name
            if not _IDENT_RE.match(table_name):
                continue

            # Try to find the key column from the reference table definition
            key_columns = ref_def.key_columns or []
            if not key_columns:
                continue

            key_col = key_columns[0] if isinstance(key_columns, list) else None
            if not key_col or not _IDENT_RE.match(key_col):
                continue

            query = text(
                f'SELECT "{key_col}" FROM "public"."{table_name}" '
                f'WHERE "_src_id" = :src_id '
                f'AND "_is_active" = true '
                f'ORDER BY "_extracted_at" DESC '
                f'LIMIT 1'
            )

            try:
                result = self.clientdata_db.execute(query, {"src_id": src_id}).scalar()
                if result is not None:
                    return str(result)
            except Exception:
                continue

        return None

    # ═══════════════════════════════════════════════════════════════════════
    # Internal: Key Column Resolution
    # ═══════════════════════════════════════════════════════════════════════

    def _get_key_column(
        self,
        endpoint: OracleFusionEndpoint,
        capture_config: Dict[str, Any],
    ) -> Optional[str]:
        """
        Determine which column in the response table holds the Oracle ID.

        Priority:
        1. capture_config.key_column (explicitly configured)
        2. endpoint.response_id_field (e.g., 'SupplierId')
        3. First field marked is_key=true in capture_from_post
        4. First column in capture_from_post (last resort)
        """
        # 1. Explicit key_column in config
        key_col = capture_config.get("key_column")
        if key_col:
            return key_col

        # 2. Endpoint's response_id_field
        if endpoint.response_id_field:
            # The response_id_field is the Oracle JSON field name (e.g., "SupplierId")
            # but in the response table it may be mapped to a different column name.
            # Check capture_from_post for a matching response_path
            for field_def in capture_config.get("capture_from_post", []):
                if field_def.get("response_path") == endpoint.response_id_field:
                    return field_def.get("column_name", endpoint.response_id_field)
            # Fallback: use response_id_field directly as column name
            return endpoint.response_id_field

        # 3. First field marked is_key=true
        for field_def in capture_config.get("capture_from_post", []):
            if field_def.get("is_key"):
                return field_def.get("column_name")

        # 4. First column in capture_from_post
        fields = capture_config.get("capture_from_post", [])
        if fields:
            return fields[0].get("column_name")

        return None
