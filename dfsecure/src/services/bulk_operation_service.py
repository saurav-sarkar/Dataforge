"""
DFSecure — Bulk Operation Service
Parse XLSX uploads, validate, create bulk operations, and generate assignment templates.
"""
import io
import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from src.models.bulk_operation import DFSecureBulkOperation, DFSecureBulkOperationItem
from src.models.fusion_user import DFSecureFusionUser
from src.models.role_catalog import DFSecureRoleCatalog

logger = logging.getLogger(__name__)

REQUIRED_COLUMNS = {"username", "role_code", "action"}
VALID_ACTIONS = {"ASSIGN", "REMOVE"}


class BulkOperationService:
    def __init__(self, db: Session):
        self.db = db

    # ── Queries ─────────────────────────────────────

    def list_operations(
        self,
        connection_id: str | None = None,
        status: str | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> tuple[list[DFSecureBulkOperation], int]:
        q = self.db.query(DFSecureBulkOperation)
        if connection_id:
            q = q.filter(DFSecureBulkOperation.connection_id == connection_id)
        if status:
            q = q.filter(DFSecureBulkOperation.status == status)
        total = q.count()
        items = q.order_by(DFSecureBulkOperation.created_at.desc()).offset(skip).limit(limit).all()
        return items, total

    def get(self, operation_id: str) -> DFSecureBulkOperation | None:
        return self.db.query(DFSecureBulkOperation).filter_by(id=operation_id).first()

    def get_items(self, operation_id: str) -> list[DFSecureBulkOperationItem]:
        return (
            self.db.query(DFSecureBulkOperationItem)
            .filter_by(bulk_operation_id=operation_id)
            .order_by(DFSecureBulkOperationItem.created_at)
            .all()
        )

    # ── XLSX Parsing & Validation ───────────────────

    def parse_xlsx(self, file_bytes: bytes, file_name: str) -> list[dict]:
        """Parse an XLSX file and return rows as dicts. Validates columns."""
        try:
            import openpyxl
        except ImportError:
            raise ValueError("openpyxl is required for XLSX parsing. Install with: pip install openpyxl")

        wb = openpyxl.load_workbook(io.BytesIO(file_bytes), read_only=True, data_only=True)
        ws = wb.active
        if not ws:
            raise ValueError("XLSX file has no active worksheet")

        rows_iter = ws.iter_rows(values_only=True)
        header_row = next(rows_iter, None)
        if not header_row:
            raise ValueError("XLSX file is empty")

        headers = [str(h).strip().lower() if h else "" for h in header_row]
        missing = REQUIRED_COLUMNS - set(headers)
        if missing:
            raise ValueError(f"Missing required columns: {', '.join(sorted(missing))}. Expected: username, role_code, action")

        col_idx = {col: headers.index(col) for col in REQUIRED_COLUMNS}

        parsed = []
        for row_num, row in enumerate(rows_iter, start=2):
            username = str(row[col_idx["username"]] or "").strip()
            role_code = str(row[col_idx["role_code"]] or "").strip()
            action = str(row[col_idx["action"]] or "").strip().upper()

            if not username and not role_code:
                continue  # skip blank rows

            parsed.append({
                "row_number": row_num,
                "username": username,
                "role_code": role_code,
                "action": action,
            })

        wb.close()
        return parsed

    def validate_rows(self, rows: list[dict], connection_id: str) -> list[dict]:
        """Validate parsed rows: check usernames exist, role codes exist, actions valid."""
        # Build lookup caches
        usernames_in_db = {
            u.username: u.id
            for u in self.db.query(DFSecureFusionUser.username, DFSecureFusionUser.id)
            .filter(DFSecureFusionUser.connection_id == connection_id)
            .all()
        }
        role_codes_in_db = {
            r.role_code
            for r in self.db.query(DFSecureRoleCatalog.role_code).all()
        }

        validated = []
        for row in rows:
            errors = []
            if not row["username"]:
                errors.append("Username is empty")
            elif row["username"] not in usernames_in_db:
                errors.append(f"User '{row['username']}' not found")
            if not row["role_code"]:
                errors.append("Role code is empty")
            elif row["role_code"] not in role_codes_in_db:
                errors.append(f"Role '{row['role_code']}' not in catalog")
            if row["action"] not in VALID_ACTIONS:
                errors.append(f"Invalid action '{row['action']}'. Must be ASSIGN or REMOVE")

            validated.append({
                **row,
                "fusion_user_id": usernames_in_db.get(row["username"]),
                "valid": len(errors) == 0,
                "error": "; ".join(errors) if errors else None,
            })

        return validated

    # ── Create Bulk Operation ───────────────────────

    def create_from_validated_rows(
        self,
        connection_id: str,
        file_name: str,
        validated_rows: list[dict],
        user_id: str,
    ) -> DFSecureBulkOperation:
        """Create a bulk operation with items from validated rows (only valid rows are included)."""
        valid_rows = [r for r in validated_rows if r.get("valid")]
        if not valid_rows:
            raise ValueError("No valid rows to process")

        op = DFSecureBulkOperation(
            connection_id=connection_id,
            operation_type="XLSX_UPLOAD",
            status="PENDING",
            total_items=len(valid_rows),
            source_file_name=file_name,
            created_by=user_id,
        )
        self.db.add(op)
        self.db.flush()

        for row in valid_rows:
            item = DFSecureBulkOperationItem(
                bulk_operation_id=op.id,
                fusion_user_id=row.get("fusion_user_id"),
                username=row["username"],
                role_code=row["role_code"],
                action=row["action"],
                status="PENDING",
            )
            self.db.add(item)

        self.db.flush()
        return op

    # ── Process Items (called by Celery) ────────────

    def process_items(self, operation_id: str, user_id: str) -> dict:
        """Process all pending items in a bulk operation through Railguard."""
        from src.services.role_assignment_service import RoleAssignmentService

        op = self.get(operation_id)
        if not op:
            return {"error": "Operation not found"}

        op.status = "IN_PROGRESS"
        op.started_at = datetime.now(timezone.utc)
        self.db.commit()

        ra_svc = RoleAssignmentService(self.db)
        items = (
            self.db.query(DFSecureBulkOperationItem)
            .filter_by(bulk_operation_id=operation_id, status="PENDING")
            .all()
        )

        for item in items:
            try:
                if item.action == "ASSIGN":
                    result = ra_svc.request_assign(
                        connection_id=op.connection_id,
                        fusion_user_id=item.fusion_user_id or "",
                        role_code=item.role_code,
                        user_id=user_id,
                        justification=f"Bulk operation {op.source_file_name or op.id}",
                    )
                elif item.action == "REMOVE":
                    # Find existing assignment to remove
                    from src.models.role_assignment import DFSecureRoleAssignment
                    assignment = (
                        self.db.query(DFSecureRoleAssignment)
                        .filter_by(
                            connection_id=op.connection_id,
                            fusion_user_id=item.fusion_user_id,
                            role_code=item.role_code,
                            assignment_status="ASSIGNED",
                        )
                        .first()
                    )
                    if not assignment:
                        result = {"status": "ERROR", "message": f"No active assignment found for {item.username}/{item.role_code}"}
                    else:
                        result = ra_svc.request_remove(
                            assignment_id=assignment.id,
                            user_id=user_id,
                            justification=f"Bulk operation {op.source_file_name or op.id}",
                        )
                else:
                    result = {"status": "ERROR", "message": f"Unknown action: {item.action}"}

                status = result.get("status", "ERROR")
                if status in ("AUTO_APPROVE", "APPROVED", "PENDING_APPROVAL"):
                    item.status = "SUBMITTED"
                    item.approval_request_id = result.get("approval_request_id")
                    op.items_succeeded += 1
                elif status == "BLOCKED":
                    item.status = "BLOCKED"
                    item.error_message = result.get("message", "Blocked by policy")
                    op.items_failed += 1
                else:
                    item.status = "FAILED"
                    item.error_message = result.get("message", str(result))
                    op.items_failed += 1

            except Exception as e:
                item.status = "FAILED"
                item.error_message = str(e)
                op.items_failed += 1
                logger.exception("Bulk item processing failed: %s", e)

            item.processed_at = datetime.now(timezone.utc)
            op.items_processed += 1

            # Checkpoint every 10 items
            if op.items_processed % 10 == 0:
                self.db.commit()

        op.status = "COMPLETED"
        op.completed_at = datetime.now(timezone.utc)
        op.result_summary = {
            "total": op.total_items,
            "processed": op.items_processed,
            "succeeded": op.items_succeeded,
            "failed": op.items_failed,
        }
        self.db.commit()

        return op.result_summary

    # ── XLSX Template Generator ─────────────────────

    @staticmethod
    def generate_template() -> bytes:
        """Generate a blank XLSX template for bulk role assignments."""
        try:
            import openpyxl
        except ImportError:
            raise ValueError("openpyxl is required")

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Role Assignments"

        # Headers
        headers = ["username", "role_code", "action"]
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = openpyxl.styles.Font(bold=True)
            cell.fill = openpyxl.styles.PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
            cell.font = openpyxl.styles.Font(bold=True, color="FFFFFF")

        # Example rows
        ws.cell(row=2, column=1, value="john.smith")
        ws.cell(row=2, column=2, value="ORA_AP_INVOICES_MANAGER")
        ws.cell(row=2, column=3, value="ASSIGN")

        ws.cell(row=3, column=1, value="jane.doe")
        ws.cell(row=3, column=2, value="ORA_GL_JOURNAL_APPROVAL")
        ws.cell(row=3, column=3, value="REMOVE")

        # Column widths
        ws.column_dimensions["A"].width = 25
        ws.column_dimensions["B"].width = 40
        ws.column_dimensions["C"].width = 12

        # Instructions sheet
        ws2 = wb.create_sheet("Instructions")
        instructions = [
            ("Column", "Description", "Valid Values"),
            ("username", "Oracle Fusion username (must exist in discovered users)", ""),
            ("role_code", "Oracle role code (must exist in role catalog)", ""),
            ("action", "What to do with this role", "ASSIGN or REMOVE"),
        ]
        for row_num, (a, b, c) in enumerate(instructions, 1):
            ws2.cell(row=row_num, column=1, value=a)
            ws2.cell(row=row_num, column=2, value=b)
            ws2.cell(row=row_num, column=3, value=c)
            if row_num == 1:
                for col in range(1, 4):
                    ws2.cell(row=1, column=col).font = openpyxl.styles.Font(bold=True)
        ws2.column_dimensions["A"].width = 15
        ws2.column_dimensions["B"].width = 55
        ws2.column_dimensions["C"].width = 20

        buf = io.BytesIO()
        wb.save(buf)
        return buf.getvalue()
