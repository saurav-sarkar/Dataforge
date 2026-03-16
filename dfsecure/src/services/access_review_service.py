"""
DFSecure — Access Review (Recertification) Service
Create review campaigns, export worksheets, import sign-off results, apply revocations.
"""
import io
import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from src.models.access_review import DFSecureAccessReview
from src.models.role_assignment import DFSecureRoleAssignment
from src.models.fusion_user import DFSecureFusionUser

logger = logging.getLogger(__name__)


class AccessReviewService:
    def __init__(self, db: Session):
        self.db = db

    # ── Queries ─────────────────────────────────────

    def list_reviews(
        self,
        connection_id: str | None = None,
        status: str | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> tuple[list[DFSecureAccessReview], int]:
        q = self.db.query(DFSecureAccessReview)
        if connection_id:
            q = q.filter(DFSecureAccessReview.connection_id == connection_id)
        if status:
            q = q.filter(DFSecureAccessReview.status == status)
        total = q.count()
        items = q.order_by(DFSecureAccessReview.created_at.desc()).offset(skip).limit(limit).all()
        return items, total

    def get(self, review_id: str) -> DFSecureAccessReview | None:
        return self.db.query(DFSecureAccessReview).filter_by(id=review_id).first()

    # ── Create ──────────────────────────────────────

    def create(
        self,
        connection_id: str,
        name: str,
        user_id: str,
        review_type: str = "FULL",
        target_modules: list[str] | None = None,
        target_user_ids: list[str] | None = None,
        due_date: str | None = None,
        notes: str | None = None,
    ) -> DFSecureAccessReview:
        review = DFSecureAccessReview(
            connection_id=connection_id,
            name=name,
            status="DRAFT",
            review_type=review_type,
            target_modules=target_modules,
            target_user_ids=target_user_ids,
            due_date=due_date,
            created_by=user_id,
            notes=notes,
        )
        self.db.add(review)
        self.db.flush()
        return review

    # ── Export Worksheet ────────────────────────────

    def export_worksheet(self, review_id: str) -> bytes:
        """Generate an XLSX recertification worksheet with current assignments."""
        try:
            import openpyxl
        except ImportError:
            raise ValueError("openpyxl is required")

        review = self.get(review_id)
        if not review:
            raise ValueError("Review not found")

        # Query assignments for this connection
        q = (
            self.db.query(
                DFSecureFusionUser.username,
                DFSecureFusionUser.display_name,
                DFSecureRoleAssignment.role_code,
                DFSecureRoleAssignment.assigned_at,
                DFSecureRoleAssignment.id.label("assignment_id"),
            )
            .join(DFSecureRoleAssignment, DFSecureRoleAssignment.fusion_user_id == DFSecureFusionUser.id)
            .filter(
                DFSecureRoleAssignment.connection_id == review.connection_id,
                DFSecureRoleAssignment.assignment_status.in_(["ASSIGNED", "APPROVED"]),
            )
        )

        # Apply filters
        if review.target_user_ids:
            q = q.filter(DFSecureFusionUser.id.in_(review.target_user_ids))

        assignments = q.order_by(DFSecureFusionUser.username, DFSecureRoleAssignment.role_code).all()

        # Build XLSX
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Access Review"

        headers = ["assignment_id", "username", "display_name", "role_code", "assigned_at", "decision", "reviewer_notes"]
        for col, h in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=h)
            cell.font = openpyxl.styles.Font(bold=True, color="FFFFFF")
            cell.fill = openpyxl.styles.PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")

        for row_num, a in enumerate(assignments, 2):
            ws.cell(row=row_num, column=1, value=a.assignment_id)
            ws.cell(row=row_num, column=2, value=a.username)
            ws.cell(row=row_num, column=3, value=a.display_name)
            ws.cell(row=row_num, column=4, value=a.role_code)
            ws.cell(row=row_num, column=5, value=str(a.assigned_at) if a.assigned_at else "")
            ws.cell(row=row_num, column=6, value="CERTIFY")  # default decision
            ws.cell(row=row_num, column=7, value="")

        # Column widths
        widths = [38, 25, 30, 40, 22, 12, 30]
        for i, w in enumerate(widths):
            ws.column_dimensions[openpyxl.utils.get_column_letter(i + 1)].width = w

        # Add data validation for decision column
        dv = openpyxl.worksheet.datavalidation.DataValidation(
            type="list", formula1='"CERTIFY,REVOKE"', allow_blank=False,
        )
        dv.error = "Decision must be CERTIFY or REVOKE"
        dv.errorTitle = "Invalid Decision"
        ws.add_data_validation(dv)
        if len(assignments) > 0:
            dv.add(f"F2:F{len(assignments) + 1}")

        # Instructions sheet
        ws2 = wb.create_sheet("Instructions")
        instructions = [
            "Access Recertification Worksheet",
            f"Review: {review.name}",
            f"Due: {review.due_date or 'N/A'}",
            "",
            "Instructions:",
            "1. Review each role assignment in the 'Access Review' sheet",
            "2. Set 'decision' to CERTIFY (keep) or REVOKE (remove)",
            "3. Optionally add notes in 'reviewer_notes'",
            "4. Do NOT modify assignment_id, username, or role_code columns",
            "5. Upload the completed worksheet back to DFSecure",
        ]
        for i, line in enumerate(instructions, 1):
            ws2.cell(row=i, column=1, value=line)
        ws2.column_dimensions["A"].width = 60

        # Update review
        review.status = "IN_PROGRESS"
        review.total_items = len(assignments)
        review.items_pending = len(assignments)
        self.db.flush()

        buf = io.BytesIO()
        wb.save(buf)
        return buf.getvalue()

    # ── Import Sign-Off ─────────────────────────────

    def import_signoff(self, review_id: str, file_bytes: bytes) -> dict:
        """Import completed recertification worksheet. Parse decisions and apply."""
        try:
            import openpyxl
        except ImportError:
            raise ValueError("openpyxl is required")

        review = self.get(review_id)
        if not review:
            raise ValueError("Review not found")

        wb = openpyxl.load_workbook(io.BytesIO(file_bytes), read_only=True, data_only=True)
        ws = wb.active
        if not ws:
            raise ValueError("No active worksheet")

        rows_iter = ws.iter_rows(values_only=True)
        header = next(rows_iter, None)
        if not header:
            raise ValueError("Empty worksheet")

        headers = [str(h).strip().lower() if h else "" for h in header]
        required = {"assignment_id", "decision"}
        if not required.issubset(set(headers)):
            raise ValueError(f"Missing columns: {required - set(headers)}")

        aid_idx = headers.index("assignment_id")
        dec_idx = headers.index("decision")
        notes_idx = headers.index("reviewer_notes") if "reviewer_notes" in headers else None

        certified = 0
        revoked = 0
        errors = []

        for row_num, row in enumerate(rows_iter, start=2):
            assignment_id = str(row[aid_idx] or "").strip()
            decision = str(row[dec_idx] or "").strip().upper()
            notes = str(row[notes_idx] or "").strip() if notes_idx is not None else ""

            if not assignment_id:
                continue

            if decision not in ("CERTIFY", "REVOKE"):
                errors.append({"row": row_num, "error": f"Invalid decision: {decision}"})
                continue

            assignment = self.db.query(DFSecureRoleAssignment).filter_by(id=assignment_id).first()
            if not assignment:
                errors.append({"row": row_num, "error": f"Assignment {assignment_id} not found"})
                continue

            if decision == "CERTIFY":
                certified += 1
            elif decision == "REVOKE":
                # Mark for revocation — will need Railguard processing
                assignment.assignment_status = "REVOCATION_PENDING"
                revoked += 1

        wb.close()

        review.items_certified = certified
        review.items_revoked = revoked
        review.items_pending = max(0, review.total_items - certified - revoked)
        if review.items_pending == 0:
            review.status = "COMPLETED"
            review.completed_at = datetime.now(timezone.utc)
        self.db.flush()

        return {
            "review_id": review_id,
            "certified": certified,
            "revoked": revoked,
            "errors": errors,
            "status": review.status,
        }
