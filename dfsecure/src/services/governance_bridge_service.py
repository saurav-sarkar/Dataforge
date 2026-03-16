"""
DFSecure — Governance Bridge Service
Creates/updates DASM Issues in the Platform DB for DFSecure security events.
Direct ORM import — same database, zero HTTP overhead.
"""
import logging
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import func
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


def _get_issue_model():
    """Lazy import to avoid circular imports at module load time."""
    from src.models.governance_models import Issue, IssueComment
    return Issue, IssueComment


def _get_project_model():
    from src.models.platform_models import Project
    return Project


def _generate_issue_number(db: Session, project_id: str) -> str:
    """Generate next issue number scoped to project (mirrors IssueService logic)."""
    Issue, _ = _get_issue_model()
    Project = _get_project_model()

    project = db.query(Project).filter(Project.id == project_id).first()
    prefix = "ISS"
    if project and project.project_name:
        prefix = project.project_name[:3].upper()

    project_issues = db.query(Issue.issue_number).filter(
        Issue.project_id == project_id,
        Issue.issue_number.like(f"{prefix}-%"),
    ).all()

    max_num = 0
    for (num_str,) in project_issues:
        try:
            n = int(num_str.split("-")[1])
            if n > max_num:
                max_num = n
        except (IndexError, ValueError):
            pass

    return f"{prefix}-{max_num + 1:04d}"


class GovernanceBridgeService:
    """
    Creates DASM Issues from DFSecure events.
    Requires the DFSecure connection to have a project_id and create_governance_issues=True.
    """

    def __init__(self, db: Session):
        self.db = db

    def _should_create(self, connection) -> bool:
        """Check if governance issue creation is enabled for this connection."""
        return bool(connection and connection.project_id and connection.create_governance_issues)

    def _create_issue(
        self,
        project_id: str,
        title: str,
        description: str,
        severity: str,
        source: str,
        affected_data: dict | None = None,
        affected_records: int | None = None,
    ) -> tuple[str, str]:
        """
        Create a DASM Issue and return (issue_id, issue_number).
        Uses the DASM Issue model directly (same Platform DB).
        """
        Issue, _ = _get_issue_model()

        issue_number = _generate_issue_number(self.db, project_id)

        issue = Issue(
            id=uuid4(),
            issue_number=issue_number,
            project_id=project_id,
            title=title,
            description=description,
            issue_type="security",
            severity=severity,
            priority=_severity_to_priority(severity),
            source=source,
            is_auto_generated=True,
            status="open",
            raised_by="DFSecure",
            created_by="DFSecure",
            updated_by="DFSecure",
            affected_records=affected_records,
            affected_data=affected_data or {},
            tags=["dfsecure", "auto-generated"],
        )
        self.db.add(issue)
        self.db.flush()

        logger.info("Governance issue created: %s — %s", issue_number, title)
        return str(issue.id), issue_number

    def _add_comment(self, issue_id: str, comment_text: str) -> None:
        """Add a system comment to an existing DASM Issue."""
        _, IssueComment = _get_issue_model()
        comment = IssueComment(
            id=uuid4(),
            issue_id=issue_id,
            comment_type="system",
            comment_text=comment_text,
            created_by="DFSecure",
        )
        self.db.add(comment)
        self.db.flush()

    def _update_issue_status(self, issue_id: str, new_status: str, comment: str | None = None) -> None:
        """Update status of a DASM Issue."""
        Issue, _ = _get_issue_model()
        issue = self.db.query(Issue).filter(Issue.id == issue_id).first()
        if not issue:
            return
        old_status = issue.status
        issue.status = new_status
        issue.updated_by = "DFSecure"
        issue.updated_at = datetime.now(timezone.utc)
        if new_status in ("resolved", "closed"):
            issue.resolved_by = "DFSecure"
            issue.resolved_at = datetime.now(timezone.utc)
        self.db.flush()

        if comment:
            self._add_comment(str(issue.id), comment)

    # ── Event-Specific Issue Creators ──────────────────────

    def create_approval_issue(self, connection, approval_request) -> tuple[str, str] | None:
        """Create governance issue when Railguard routes to REQUIRE_APPROVAL."""
        if not self._should_create(connection):
            return None

        severity = _risk_to_severity(approval_request.risk_level)
        title = f"[DFSecure] Approval Required: {approval_request.request_type.replace('_', ' ')}"
        description = (
            f"A {approval_request.request_type} operation requires approval.\n\n"
            f"**Target:** {approval_request.target_summary or 'N/A'}\n"
            f"**Risk Level:** {approval_request.risk_level}\n"
            f"**Justification:** {approval_request.justification or 'None provided'}\n"
            f"**Connection:** {connection.name} ({connection.environment or 'N/A'})"
        )

        issue_id, issue_number = self._create_issue(
            project_id=connection.project_id,
            title=title,
            description=description,
            severity=severity,
            source="integration",
            affected_data={
                "dfsecure_type": "approval_request",
                "dfsecure_id": str(approval_request.id),
                "request_type": approval_request.request_type,
                "connection_id": str(connection.id),
            },
        )
        return issue_id, issue_number

    def update_approval_issue(self, approval_request, decision: str, reason: str | None = None) -> None:
        """Update governance issue when approval is approved/rejected."""
        if not approval_request.governance_issue_id:
            return

        if decision == "APPROVED":
            self._update_issue_status(
                approval_request.governance_issue_id,
                "resolved",
                f"Approval request APPROVED. Operation will be executed.",
            )
        elif decision == "REJECTED":
            self._update_issue_status(
                approval_request.governance_issue_id,
                "closed",
                f"Approval request REJECTED. Reason: {reason or 'No reason provided'}",
            )

    def create_sod_issue(self, connection, violation) -> tuple[str, str] | None:
        """Create governance issue for SoD violation detected during scan."""
        if not self._should_create(connection):
            return None

        severity = violation.severity.lower() if violation.severity else "medium"
        title = f"[DFSecure] SoD Violation: {violation.role_code_a} ↔ {violation.role_code_b}"
        description = (
            f"Segregation of Duties violation detected.\n\n"
            f"**Conflicting Roles:** {violation.role_code_a} and {violation.role_code_b}\n"
            f"**Severity:** {violation.severity}\n"
            f"**User:** {violation.fusion_user_id}\n"
            f"**Connection:** {connection.name}"
        )

        return self._create_issue(
            project_id=connection.project_id,
            title=title,
            description=description,
            severity=severity,
            source="auto_validation",
            affected_data={
                "dfsecure_type": "sod_violation",
                "dfsecure_id": str(violation.id),
                "role_code_a": violation.role_code_a,
                "role_code_b": violation.role_code_b,
                "connection_id": str(connection.id),
            },
        )

    def create_monitoring_issue(self, connection, event) -> tuple[str, str] | None:
        """Create governance issue for unauthorized monitoring change."""
        if not self._should_create(connection):
            return None

        title = f"[DFSecure] Unauthorized Change: {event.event_type} — {event.username}"
        description = (
            f"Unauthorized role change detected by continuous monitoring.\n\n"
            f"**Event Type:** {event.event_type}\n"
            f"**User:** {event.username}\n"
            f"**Detail:** {event.detail}\n"
            f"**Connection:** {connection.name}"
        )

        return self._create_issue(
            project_id=connection.project_id,
            title=title,
            description=description,
            severity="high",
            source="monitoring",
            affected_data={
                "dfsecure_type": "monitoring_event",
                "dfsecure_id": str(event.id),
                "event_type": event.event_type,
                "username": event.username,
                "connection_id": str(connection.id),
            },
        )

    def create_leaver_issue(self, connection, fusion_user, active_role_count: int) -> tuple[str, str] | None:
        """Create critical governance issue when leaver detected with active roles."""
        if not self._should_create(connection):
            return None

        title = f"[DFSecure] Leaver Detected: {fusion_user.username} ({active_role_count} active roles)"
        description = (
            f"Employee termination detected — user still has active role assignments.\n\n"
            f"**User:** {fusion_user.display_name or fusion_user.username}\n"
            f"**Username:** {fusion_user.username}\n"
            f"**Account Status:** {fusion_user.account_status}\n"
            f"**Active Roles:** {active_role_count}\n"
            f"**Connection:** {connection.name}\n\n"
            f"**Action Required:** Review and revoke role assignments for this terminated user."
        )

        return self._create_issue(
            project_id=connection.project_id,
            title=title,
            description=description,
            severity="critical",
            source="monitoring",
            affected_records=active_role_count,
            affected_data={
                "dfsecure_type": "leaver_detection",
                "dfsecure_id": str(fusion_user.id),
                "username": fusion_user.username,
                "account_status": fusion_user.account_status,
                "active_role_count": active_role_count,
                "connection_id": str(connection.id),
            },
        )

    def create_scan_issue(self, connection, scan) -> tuple[str, str] | None:
        """Create governance issue for scan with non-compliant users."""
        if not self._should_create(connection):
            return None
        if not scan.users_non_compliant or scan.users_non_compliant == 0:
            return None

        severity = "high" if scan.users_non_compliant > 5 else "medium"
        title = f"[DFSecure] Compliance Scan: {scan.users_non_compliant} non-compliant users"
        description = (
            f"Security compliance scan completed with non-compliant users.\n\n"
            f"**Total Users:** {scan.total_users}\n"
            f"**Compliant:** {scan.users_compliant}\n"
            f"**Non-Compliant:** {scan.users_non_compliant}\n"
            f"**Connection:** {connection.name}"
        )

        return self._create_issue(
            project_id=connection.project_id,
            title=title,
            description=description,
            severity=severity,
            source="auto_validation",
            affected_records=scan.users_non_compliant,
            affected_data={
                "dfsecure_type": "security_scan",
                "dfsecure_id": str(scan.id),
                "total_users": scan.total_users,
                "compliant": scan.users_compliant,
                "non_compliant": scan.users_non_compliant,
                "connection_id": str(connection.id),
            },
        )

    # ── Convenience Query ──────────────────────────────────

    def list_dfsecure_issues(
        self, project_id: str, skip: int = 0, limit: int = 50,
    ) -> tuple[list, int]:
        """List DASM Issues created by DFSecure for a project."""
        Issue, _ = _get_issue_model()
        q = self.db.query(Issue).filter(
            Issue.project_id == project_id,
            Issue.tags.contains(["dfsecure"]),
            Issue.is_deleted.is_(False),
        )
        total = q.count()
        items = q.order_by(Issue.created_at.desc()).offset(skip).limit(limit).all()
        return items, total

    def issue_stats(self, project_id: str) -> dict:
        """Get DFSecure issue stats for a project."""
        Issue, _ = _get_issue_model()
        base = self.db.query(Issue).filter(
            Issue.project_id == project_id,
            Issue.tags.contains(["dfsecure"]),
            Issue.is_deleted.is_(False),
        )
        total = base.count()
        open_count = base.filter(Issue.status.in_(["open", "in_progress", "reopened"])).count()
        resolved = base.filter(Issue.status.in_(["resolved", "closed"])).count()
        critical = base.filter(Issue.severity == "critical").count()

        return {
            "total": total,
            "open": open_count,
            "resolved": resolved,
            "critical": critical,
        }


# ── Helpers ───────────────────────────────────────────

def _risk_to_severity(risk_level: str) -> str:
    return {"HIGH": "high", "MEDIUM": "medium", "LOW": "low", "CRITICAL": "critical"}.get(
        risk_level, "medium"
    )


def _severity_to_priority(severity: str) -> int:
    return {"critical": 1, "high": 2, "medium": 3, "low": 4, "info": 5}.get(severity, 3)
