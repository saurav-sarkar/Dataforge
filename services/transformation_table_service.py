"""
Transformation Table Service
=============================

Dual-DB service for managing transformation table iterations.

Responsibilities:
  - Copy source table (or previous iteration) to a new trn_* table
  - Add _trn_* metadata columns for audit traceability
  - Register each iteration in transformation_table_definitions
  - Manage is_latest flag (only one per source table)
  - Serve paginated data previews from physical trn_* tables

Traceability: _trn_src_id always points back to the original _src_id
from the source table, regardless of which iteration was copied.
This preserves an unbroken audit chain from file acquisition through
to Oracle load and reconciliation.

Location: services/transformation_table_service.py
"""
import re
import time
import logging
from typing import Dict, List, Any, Optional
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.orm import Session

from src.models.transformation_table_model import TransformationTableDefinition
from src.models.table_registry_clientdata_models import SourceTableDefinition

logger = logging.getLogger(__name__)

# Valid SQL identifier pattern (prevents injection in table names)
_IDENTIFIER_RE = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_]{0,62}$")

# Client Data DB schema — always public
CLIENT_DATA_SCHEMA = "public"

# Standard metadata columns added to every trn_* physical table
TRN_METADATA_COLUMNS_DDL = """
    "_trn_id"             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    "_trn_src_id"         UUID,
    "_trn_iteration"      INTEGER NOT NULL,
    "_trn_modified"       BOOLEAN NOT NULL DEFAULT FALSE,
    "_trn_rules_applied"  INTEGER NOT NULL DEFAULT 0,
    "_trn_quality_flag"   VARCHAR(20) NOT NULL DEFAULT 'pending',
    "_trn_created_at"     TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "_trn_updated_at"     TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
"""


class TransformationTableService:
    """
    Manages transformation table iterations in the Client Data DB.

    Constructor:
        platform_db  — Platform DB session (for cross-DB queries if needed)
        clientdata_db — Client Data DB session (physical tables live here)
    """

    def __init__(self, platform_db: Session, clientdata_db: Session):
        self.platform_db = platform_db
        self.clientdata_db = clientdata_db

    # ════════════════════════════════════════════════════════════════════════
    #  Public API
    # ════════════════════════════════════════════════════════════════════════

    def create_iteration(
        self,
        source_table_id: str,
        project_id: str,
        created_by: Optional[str] = None,
        entity_type_id: Optional[str] = None,
    ) -> TransformationTableDefinition:
        """
        Create the next transformation iteration for a source table.

        - Iteration 1: copies data from src_* table
        - Iteration N: copies data from previous trn_*_v(N-1)
        - Adds _trn_* metadata columns
        - Registers in transformation_table_definitions
        - Sets is_latest=True (clears previous)

        Returns the new TransformationTableDefinition record.
        """
        start = time.time()

        # 1. Get source table info
        src_def = self._get_source_table_def(source_table_id)
        if not src_def:
            raise ValueError(f"Source table not found or inactive: {source_table_id}")

        # 2. Determine iteration number and copy-from table
        latest = self.get_latest(source_table_id)
        if latest:
            iteration_number = latest.iteration_number + 1
            copy_from_table = latest.table_name
            previous_iteration_id = latest.id
        else:
            iteration_number = 1
            copy_from_table = src_def.table_name
            previous_iteration_id = None

        # 3. Generate table name: strip src_ prefix → prepend trn_ → append _vN
        base_name = src_def.table_name
        if base_name.startswith("src_"):
            base_name = base_name[4:]
        trn_table_name = f"trn_{base_name}_v{iteration_number}"
        self._validate_table_name(trn_table_name)

        # 4. Build display name
        display_name = (
            f"{src_def.display_name or src_def.table_name} "
            f"— Transformation v{iteration_number}"
        )

        logger.info(
            f"Creating transformation iteration {iteration_number}: "
            f"{trn_table_name} (copying from {copy_from_table})"
        )

        # 5. Register the definition (status=copying)
        trn_def = TransformationTableDefinition(
            project_id=project_id,
            source_table_id=source_table_id,
            table_name=trn_table_name,
            display_name=display_name,
            iteration_number=iteration_number,
            previous_iteration_id=previous_iteration_id,
            column_definitions=src_def.column_definitions,
            status="copying",
            entity_type_id=entity_type_id or getattr(src_def, "entity_type_id", None),
            created_by=created_by,
            is_active=True,
            is_latest=False,  # set to True after copy succeeds
        )
        self.clientdata_db.add(trn_def)
        self.clientdata_db.flush()

        try:
            # 6. Create physical table with data + metadata columns
            row_count = self._copy_table_with_metadata(
                copy_from_table=copy_from_table,
                target_table=trn_table_name,
                iteration_number=iteration_number,
                is_first_iteration=(iteration_number == 1),
            )

            # 7. Update definition with row count, mark as pending (ready for rules)
            trn_def.row_count = row_count
            trn_def.status = "pending"

            # 8. Clear is_latest on all previous iterations for this source table
            self.clientdata_db.execute(
                text("""
                    UPDATE transformation_table_definitions
                    SET is_latest = false
                    WHERE source_table_id = :src_id AND is_latest = true
                """),
                {"src_id": source_table_id},
            )
            trn_def.is_latest = True

            self.clientdata_db.commit()

            duration = time.time() - start
            trn_def.duration_seconds = duration
            self.clientdata_db.commit()

            logger.info(
                f"Transformation table {trn_table_name} created: "
                f"{row_count} rows copied in {duration:.2f}s"
            )
            return trn_def

        except Exception as e:
            self.clientdata_db.rollback()
            # Try to mark definition as failed
            try:
                trn_def.status = "failed"
                trn_def.error_message = str(e)[:2000]
                self.clientdata_db.commit()
            except Exception:
                self.clientdata_db.rollback()
            raise

    def get_iterations(self, source_table_id: str) -> List[TransformationTableDefinition]:
        """List all iterations for a source table, ordered by iteration_number."""
        return (
            self.clientdata_db.query(TransformationTableDefinition)
            .filter(
                TransformationTableDefinition.source_table_id == source_table_id,
                TransformationTableDefinition.is_active == True,
            )
            .order_by(TransformationTableDefinition.iteration_number)
            .all()
        )

    def get_latest(self, source_table_id: str) -> Optional[TransformationTableDefinition]:
        """Get the latest (is_latest=True) iteration for a source table."""
        return (
            self.clientdata_db.query(TransformationTableDefinition)
            .filter(
                TransformationTableDefinition.source_table_id == source_table_id,
                TransformationTableDefinition.is_latest == True,
                TransformationTableDefinition.is_active == True,
            )
            .first()
        )

    def get_iteration(self, iteration_id: str) -> Optional[TransformationTableDefinition]:
        """Get a single iteration by its ID."""
        return (
            self.clientdata_db.query(TransformationTableDefinition)
            .filter(
                TransformationTableDefinition.id == iteration_id,
                TransformationTableDefinition.is_active == True,
            )
            .first()
        )

    def get_iteration_data(
        self,
        iteration_id: str,
        skip: int = 0,
        limit: int = 100,
    ) -> Dict[str, Any]:
        """
        Paginated SELECT from the physical trn_* table.

        Returns dict with columns, rows, total_rows, skip, limit.
        """
        trn_def = self.get_iteration(iteration_id)
        if not trn_def:
            raise ValueError(f"Transformation iteration not found: {iteration_id}")

        self._validate_table_name(trn_def.table_name)
        table_name = trn_def.table_name

        # Count total rows
        count_result = self.clientdata_db.execute(
            text(f'SELECT COUNT(*) FROM "{table_name}"')
        )
        total_rows = count_result.scalar() or 0

        # Fetch paginated rows
        query = text(
            f'SELECT * FROM "{table_name}" '
            f'ORDER BY "_trn_id" '
            f'LIMIT :limit OFFSET :offset'
        )
        result = self.clientdata_db.execute(query, {"limit": limit, "offset": skip})
        rows_raw = result.mappings().all()

        # Get column names
        columns = list(rows_raw[0].keys()) if rows_raw else []

        # Convert to serializable dicts
        rows = [
            {k: _serialize_value(v) for k, v in dict(row).items()}
            for row in rows_raw
        ]

        return {
            "iteration_id": iteration_id,
            "table_name": table_name,
            "columns": columns,
            "rows": rows,
            "total_rows": total_rows,
            "skip": skip,
            "limit": limit,
        }

    def update_iteration_status(
        self,
        iteration_id: str,
        status: str,
        error_message: Optional[str] = None,
        quality_score_before: Optional[float] = None,
        quality_score_after: Optional[float] = None,
        records_modified: Optional[int] = None,
        rules_applied: Optional[int] = None,
        rule_execution_run_id: Optional[str] = None,
        transformation_result_id: Optional[str] = None,
        duration_seconds: Optional[float] = None,
    ) -> Optional[TransformationTableDefinition]:
        """Update iteration status and metrics after rule execution."""
        trn_def = self.clientdata_db.query(TransformationTableDefinition).filter(
            TransformationTableDefinition.id == iteration_id
        ).first()
        if not trn_def:
            return None

        trn_def.status = status
        if error_message is not None:
            trn_def.error_message = error_message[:2000]
        if quality_score_before is not None:
            trn_def.quality_score_before = quality_score_before
        if quality_score_after is not None:
            trn_def.quality_score_after = quality_score_after
        if records_modified is not None:
            trn_def.records_modified = records_modified
        if rules_applied is not None:
            trn_def.rules_applied = rules_applied
        if rule_execution_run_id is not None:
            trn_def.rule_execution_run_id = rule_execution_run_id
        if transformation_result_id is not None:
            trn_def.transformation_result_id = transformation_result_id
        if duration_seconds is not None:
            trn_def.duration_seconds = duration_seconds

        self.clientdata_db.commit()
        return trn_def

    # ════════════════════════════════════════════════════════════════════════
    #  Ensure Staging (auto-create v1 if needed)
    # ════════════════════════════════════════════════════════════════════════

    def ensure_staging(
        self,
        source_table_id: str,
        project_id: str,
        created_by: Optional[str] = None,
        entity_type_id: Optional[str] = None,
    ) -> TransformationTableDefinition:
        """
        Ensure a transformation staging table exists for the source table.

        If a latest iteration already exists and is usable (status in
        pending/completed), return it. Otherwise create iteration v1.
        """
        latest = self.get_latest(source_table_id)
        if latest and latest.status in ("pending", "completed", "rules_applied"):
            logger.info(
                f"Staging table already exists: {latest.table_name} "
                f"(iteration {latest.iteration_number})"
            )
            return latest

        return self.create_iteration(
            source_table_id=source_table_id,
            project_id=project_id,
            created_by=created_by,
            entity_type_id=entity_type_id,
        )

    # ════════════════════════════════════════════════════════════════════════
    #  Data Modification (on transformation tables)
    # ════════════════════════════════════════════════════════════════════════

    # Supported SQL expressions for each format operation
    FORMAT_OPS = {
        'trim': 'TRIM("{col}")',
        'uppercase': 'UPPER("{col}")',
        'lowercase': 'LOWER("{col}")',
        'titlecase': 'INITCAP("{col}")',
        'snakecase': "LOWER(REGEXP_REPLACE(TRIM(\"{col}\"), '[\\s\\-]+', '_', 'g'))",
        'remove_linebreaks': "REGEXP_REPLACE(\"{col}\", '[\\r\\n]+', ' ', 'g')",
        'remove_special_chars': "REGEXP_REPLACE(\"{col}\", '[^a-zA-Z0-9\\s.,@#\\-_/]', '', 'g')",
    }

    def update_rows(
        self,
        iteration_id: str,
        updates: List[Dict[str, Any]],
    ) -> int:
        """
        Batch update individual cells in a transformation table.

        Each update is: { row_id, column, value }
        Uses _trn_id as the row identifier (not _src_id).
        Also sets _trn_modified=TRUE and refreshes _trn_updated_at.
        Returns the number of rows successfully updated.
        """
        trn_def = self.get_iteration(iteration_id)
        if not trn_def:
            raise ValueError(f"Transformation iteration not found: {iteration_id}")

        table_name = trn_def.table_name
        self._validate_table_name(table_name)

        # Whitelist columns from information_schema
        col_q = text("""
            SELECT column_name FROM information_schema.columns
            WHERE table_schema = 'public' AND table_name = :table_name
        """)
        valid_cols = {
            r['column_name']
            for r in self.clientdata_db.execute(col_q, {'table_name': table_name}).mappings().all()
        }

        updated = 0
        for upd in updates:
            row_id = upd.get('row_id')
            col = upd.get('column', '')
            value = upd.get('value')

            if not row_id or not col:
                continue

            # Block meta column edits
            if col.startswith('_trn_'):
                logger.warning("Attempted edit of meta column %s — skipped", col)
                continue

            if col not in valid_cols:
                logger.warning("Column %s not found in table %s — skipped", col, table_name)
                continue

            if not _IDENTIFIER_RE.match(col):
                continue

            update_sql = text(f"""
                UPDATE "{table_name}"
                SET "{col}" = :value,
                    "_trn_modified" = TRUE,
                    "_trn_updated_at" = CURRENT_TIMESTAMP
                WHERE "_trn_id" = :row_id
            """)
            result = self.clientdata_db.execute(update_sql, {
                'value': value,
                'row_id': row_id,
            })
            updated += result.rowcount

        self.clientdata_db.commit()
        logger.info("Updated %d cells in transformation table %s", updated, table_name)
        return updated

    def format_column(
        self,
        iteration_id: str,
        column: str,
        operation: str,
    ) -> int:
        """
        Apply a formatting operation to ALL rows of a column in a transformation table.

        Also marks affected rows as _trn_modified=TRUE.
        Returns number of rows affected.
        """
        if operation not in self.FORMAT_OPS:
            raise ValueError(f"Unsupported format operation: {operation}")

        trn_def = self.get_iteration(iteration_id)
        if not trn_def:
            raise ValueError(f"Transformation iteration not found: {iteration_id}")

        table_name = trn_def.table_name
        self._validate_table_name(table_name)

        if not _IDENTIFIER_RE.match(column):
            raise ValueError(f"Invalid column name: {column}")

        if column.startswith('_trn_'):
            raise ValueError(f"Cannot format meta column: {column}")

        # Validate column exists
        col_q = text("""
            SELECT column_name FROM information_schema.columns
            WHERE table_schema = 'public' AND table_name = :table_name AND column_name = :col
        """)
        exists = self.clientdata_db.execute(col_q, {
            'table_name': table_name, 'col': column,
        }).scalar()
        if not exists:
            raise ValueError(f"Column {column} not found in table {table_name}")

        expr = self.FORMAT_OPS[operation].replace('{col}', column)
        update_sql = text(f"""
            UPDATE "{table_name}"
            SET "{column}" = {expr},
                "_trn_modified" = TRUE,
                "_trn_updated_at" = CURRENT_TIMESTAMP
            WHERE "{column}" IS NOT NULL
        """)
        result = self.clientdata_db.execute(update_sql)
        self.clientdata_db.commit()

        affected = result.rowcount
        logger.info(
            "Formatted column %s in %s with %s — %d rows",
            column, table_name, operation, affected,
        )
        return affected

    # ════════════════════════════════════════════════════════════════════════
    #  Internal helpers
    # ════════════════════════════════════════════════════════════════════════

    def _get_source_table_def(self, source_table_id: str) -> Optional[SourceTableDefinition]:
        """Get source table definition from Client Data DB."""
        return (
            self.clientdata_db.query(SourceTableDefinition)
            .filter(
                SourceTableDefinition.id == source_table_id,
                SourceTableDefinition.is_active == True,
            )
            .first()
        )

    def _validate_table_name(self, name: str) -> None:
        """Validate table name is a safe SQL identifier."""
        if not _IDENTIFIER_RE.match(name):
            raise ValueError(
                f"Invalid table name '{name}': must match {_IDENTIFIER_RE.pattern}"
            )

    def _copy_table_with_metadata(
        self,
        copy_from_table: str,
        target_table: str,
        iteration_number: int,
        is_first_iteration: bool,
    ) -> int:
        """
        Copy data from source (or previous iteration) into a new trn_* table
        with _trn_* metadata columns.

        For iter1: copies from src_* table, maps _src_id → _trn_src_id
        For iterN: copies from trn_*_v(N-1), preserves original _trn_src_id

        Returns row count of new table.
        """
        self._validate_table_name(copy_from_table)
        self._validate_table_name(target_table)

        # Get data column names from source (exclude internal columns)
        col_query = text(f'SELECT * FROM "{copy_from_table}" LIMIT 0')
        result = self.clientdata_db.execute(col_query)
        all_columns = list(result.keys())

        if is_first_iteration:
            # Copying from src_* table: exclude _src_* internal columns
            data_columns = [c for c in all_columns if not c.startswith("_src_")]
            src_id_expr = '"_src_id"'
        else:
            # Copying from trn_* table: exclude _trn_* internal columns
            data_columns = [c for c in all_columns if not c.startswith("_trn_")]
            # Preserve the original _trn_src_id (which traces back to _src_id)
            src_id_expr = '"_trn_src_id"'

        if not data_columns:
            raise ValueError(f"No data columns found in {copy_from_table}")

        # Validate each column name
        for col in data_columns:
            if not _IDENTIFIER_RE.match(col):
                raise ValueError(f"Unsafe column name in source table: {col}")

        # Build column list for SELECT
        data_col_list = ", ".join(f'"{c}"' for c in data_columns)

        # Create the new table with metadata columns + data
        create_sql = text(f"""
            CREATE TABLE "{target_table}" (
                {TRN_METADATA_COLUMNS_DDL},
                {', '.join(f'"{c}" TEXT' for c in data_columns)}
            )
        """)
        self.clientdata_db.execute(create_sql)

        # Insert data from source with metadata
        insert_sql = text(f"""
            INSERT INTO "{target_table}" (
                "_trn_src_id", "_trn_iteration",
                {data_col_list}
            )
            SELECT
                {src_id_expr},
                :iteration,
                {data_col_list}
            FROM "{copy_from_table}"
        """)
        result = self.clientdata_db.execute(
            insert_sql, {"iteration": iteration_number}
        )
        row_count = result.rowcount

        # Create index on _trn_src_id for join performance
        idx_name = f"ix_{target_table}_trn_src_id"
        if len(idx_name) > 63:
            idx_name = idx_name[:63]
        self.clientdata_db.execute(
            text(f'CREATE INDEX "{idx_name}" ON "{target_table}" ("_trn_src_id")')
        )

        logger.info(
            f"Copied {row_count} rows from {copy_from_table} → {target_table} "
            f"(iteration {iteration_number})"
        )
        return row_count


def _serialize_value(v: Any) -> Any:
    """Convert non-JSON-serializable values for API responses."""
    if v is None:
        return None
    if isinstance(v, (str, int, float, bool)):
        return v
    # UUID, datetime, Decimal, etc.
    return str(v)
