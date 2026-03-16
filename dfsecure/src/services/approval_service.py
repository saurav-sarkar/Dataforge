"""
DFSecure — Approval Service
CRUD + workflow actions for approval requests.
"""
import logging
from datetime import datetime, timezone, timedelta

from sqlalchemy import func, and_
from sqlalchemy.orm import Session

from src.models.approval_request import DFSecureApprovalRequest
from src.models.approval_comment import DFSecureApprovalComment
from src.models.approval_stage import DFSecureApprovalStage, DFSecureApprovalStageDecision
from src.services.notification_service import NotificationService

logger = logging.getLogger(__name__)


class ApprovalService:
    def __init__(self, db: Session):
        self.db = db

    # ── Queries ────────────────────────────────────

    def get(self, request_id: str) -> DFSecureApprovalRequest | None:
        return self.db.query(DFSecureApprovalRequest).filter_by(id=request_id).first()

    def list_requests(
        self,
        connection_id: str | None = None,
        status: str | None = None,
        requester_id: str | None = None,
        approver_id: str | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[list[DFSecureApprovalRequest], int]:
        q = self.db.query(DFSecureApprovalRequest)
        if connection_id:
            q = q.filter(DFSecureApprovalRequest.connection_id == connection_id)
        if status:
            q = q.filter(DFSecureApprovalRequest.status == status)
        if requester_id:
            q = q.filter(DFSecureApprovalRequest.requester_id == requester_id)
        if approver_id:
            q = q.filter(DFSecureApprovalRequest.approver_user_ids.any(approver_id))
        total = q.count()
        items = q.order_by(DFSecureApprovalRequest.created_at.desc()).offset(skip).limit(limit).all()
        return items, total

    def get_comments(self, request_id: str) -> list[DFSecureApprovalComment]:
        return (
            self.db.query(DFSecureApprovalComment)
            .filter_by(request_id=request_id)
            .order_by(DFSecureApprovalComment.created_at)
            .all()
        )

    # ── Actions ────────────────────────────────────

    def approve(self, request_id: str, approver_id: str, comment: str | None = None) -> DFSecureApprovalRequest | None:
        req = self.get(request_id)
        if not req or req.status not in ("PENDING_APPROVAL",):
            return None

        # --- Multi-stage approval routing ---
        if req.total_stages > 1:
            return self._approve_stage(req, approver_id, comment)

        # --- Legacy dual-approval (policies without explicit stages) ---
        policy_id = req.policy_id
        if policy_id:
            from src.models.railguard_policy import DFSecureRailguardPolicy
            policy = self.db.query(DFSecureRailguardPolicy).filter_by(id=policy_id).first()
            if policy and policy.policy == "REQUIRE_DUAL_APPROVAL":
                if not req.approved_by:
                    req.approved_by = approver_id
                    req.approved_at = datetime.now(timezone.utc)
                    self._add_comment(request_id, approver_id, comment or "First approval granted", "FIRST_APPROVAL")
                    self.db.flush()
                    return req
                elif req.approved_by != approver_id:
                    req.second_approver_id = approver_id
                    req.second_approved_at = datetime.now(timezone.utc)
                    req.status = "APPROVED"
                    self._add_comment(request_id, approver_id, comment or "Second approval granted", "APPROVE")
                    self.db.flush()
                    return req
                else:
                    return None

        req.status = "APPROVED"
        req.approved_by = approver_id
        req.approved_at = datetime.now(timezone.utc)
        self._add_comment(request_id, approver_id, comment or "Approved", "APPROVE")
        self.db.flush()

        self._notify_approval_decided(req, "APPROVED", approver_id)
        self._update_governance_issue(req, "APPROVED")
        return req

    def _approve_stage(
        self, req: DFSecureApprovalRequest, approver_id: str, comment: str | None = None,
    ) -> DFSecureApprovalRequest | None:
        """Handle approval within a multi-stage workflow."""
        current = req.current_stage
        stage = (
            self.db.query(DFSecureApprovalStage)
            .filter_by(policy_id=req.policy_id, stage_order=current)
            .first()
        )
        stage_name = stage.stage_name if stage else f"Stage {current}"

        # Check approval_mode for ALL — need every approver
        if stage and stage.approval_mode == "ALL":
            existing = (
                self.db.query(DFSecureApprovalStageDecision)
                .filter_by(request_id=req.id, stage_order=current, decision="APPROVED")
                .all()
            )
            already_approved_by = {d.decided_by for d in existing}
            if approver_id in already_approved_by:
                return None  # Already approved by this person
            # Record this approver's decision
            self._record_stage_decision(req.id, stage, current, stage_name, "APPROVED", approver_id, comment)
            already_approved_by.add(approver_id)
            # Check if all required approvers have decided
            required = set(stage.approver_user_ids or [])
            if not required.issubset(already_approved_by):
                self._add_comment(req.id, approver_id, comment or f"Stage '{stage_name}' partially approved", "STAGE_APPROVE")
                self.db.flush()
                return req
        else:
            # ANY_ONE mode — single approver suffices
            self._record_stage_decision(req.id, stage, current, stage_name, "APPROVED", approver_id, comment)

        # Stage fully approved — advance or finalise
        if current < req.total_stages:
            req.current_stage = current + 1
            self._add_comment(req.id, approver_id, comment or f"Stage '{stage_name}' approved — advancing to stage {current + 1}", "STAGE_APPROVE")
            self.db.flush()
            self._notify_stage_approvers(req, req.current_stage)
        else:
            # Final stage — mark request approved
            req.status = "APPROVED"
            req.approved_by = approver_id
            req.approved_at = datetime.now(timezone.utc)
            self._add_comment(req.id, approver_id, comment or f"Final stage '{stage_name}' approved", "APPROVE")
            self.db.flush()
            self._notify_approval_decided(req, "APPROVED", approver_id)
            self._update_governance_issue(req, "APPROVED")

        return req

    def reject(self, request_id: str, rejector_id: str, reason: str, comment: str | None = None) -> DFSecureApprovalRequest | None:
        req = self.get(request_id)
        if not req or req.status not in ("PENDING_APPROVAL",):
            return None

        # Record stage decision if multi-stage
        if req.total_stages > 1:
            stage = (
                self.db.query(DFSecureApprovalStage)
                .filter_by(policy_id=req.policy_id, stage_order=req.current_stage)
                .first()
            )
            stage_name = stage.stage_name if stage else f"Stage {req.current_stage}"
            self._record_stage_decision(req.id, stage, req.current_stage, stage_name, "REJECTED", rejector_id, comment or reason)

        req.status = "REJECTED"
        req.rejected_by = rejector_id
        req.rejected_at = datetime.now(timezone.utc)
        req.rejection_reason = reason
        self._add_comment(request_id, rejector_id, comment or reason, "REJECT")
        self.db.flush()

        self._notify_approval_decided(req, "REJECTED", rejector_id, reason)
        self._update_governance_issue(req, "REJECTED", reason)
        return req

    def request_changes(self, request_id: str, reviewer_id: str, comment: str) -> DFSecureApprovalRequest | None:
        req = self.get(request_id)
        if not req or req.status not in ("PENDING_APPROVAL",):
            return None
        req.status = "CHANGES_REQUESTED"
        self._add_comment(request_id, reviewer_id, comment, "REQUEST_CHANGES")
        self.db.flush()
        return req

    def cancel(self, request_id: str, user_id: str) -> DFSecureApprovalRequest | None:
        req = self.get(request_id)
        if not req or req.status not in ("PENDING_APPROVAL", "CHANGES_REQUESTED"):
            return None
        if req.requester_id != user_id:
            return None  # Only requester can cancel
        req.status = "CANCELLED"
        self._add_comment(request_id, user_id, "Cancelled by requester", "CANCEL")
        self.db.flush()
        return req

    def resubmit(self, request_id: str, user_id: str, updated_payload: dict | None = None, justification: str | None = None) -> DFSecureApprovalRequest | None:
        req = self.get(request_id)
        if not req or req.status != "CHANGES_REQUESTED":
            return None
        if req.requester_id != user_id:
            return None
        req.status = "PENDING_APPROVAL"
        if updated_payload:
            req.operation_payload = updated_payload
        if justification:
            req.justification = justification
        req.approved_by = None
        req.approved_at = None
        req.rejected_by = None
        req.rejected_at = None
        req.rejection_reason = None
        req.expires_at = datetime.now(timezone.utc) + timedelta(hours=72)
        self._add_comment(request_id, user_id, "Resubmitted after changes", "RESUBMIT")
        self.db.flush()
        return req

    def add_comment(self, request_id: str, user_id: str, comment: str) -> DFSecureApprovalComment:
        return self._add_comment(request_id, user_id, comment, "COMMENT")

    def mark_executing(self, request_id: str) -> DFSecureApprovalRequest | None:
        req = self.get(request_id)
        if not req or req.status not in ("APPROVED", "AUTO_APPROVED"):
            return None
        req.status = "EXECUTING"
        req.execution_started_at = datetime.now(timezone.utc)
        self.db.flush()
        return req

    def mark_executed(self, request_id: str, result: dict | None = None) -> DFSecureApprovalRequest | None:
        req = self.get(request_id)
        if not req or req.status != "EXECUTING":
            return None
        req.status = "EXECUTED"
        req.execution_completed_at = datetime.now(timezone.utc)
        req.execution_result = result
        self.db.flush()
        return req

    def mark_execution_failed(self, request_id: str, error: str) -> DFSecureApprovalRequest | None:
        req = self.get(request_id)
        if not req or req.status != "EXECUTING":
            return None
        req.status = "EXECUTION_FAILED"
        req.execution_completed_at = datetime.now(timezone.utc)
        req.execution_error = error
        self.db.flush()
        return req

    def expire_stale(self) -> int:
        """Auto-expire pending requests past their expiry time."""
        now = datetime.now(timezone.utc)
        count = (
            self.db.query(DFSecureApprovalRequest)
            .filter(
                DFSecureApprovalRequest.status == "PENDING_APPROVAL",
                DFSecureApprovalRequest.expires_at.isnot(None),
                DFSecureApprovalRequest.expires_at < now,
            )
            .update({"status": "EXPIRED"})
        )
        self.db.flush()
        return count

    # ── Dashboard ──────────────────────────────────

    def dashboard(self, user_id: str, connection_id: str | None = None) -> dict:
        today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)

        base = self.db.query(DFSecureApprovalRequest)
        if connection_id:
            base = base.filter(DFSecureApprovalRequest.connection_id == connection_id)

        pending_count = base.filter(DFSecureApprovalRequest.status == "PENDING_APPROVAL").count()

        approved_today = base.filter(
            DFSecureApprovalRequest.status.in_(["APPROVED", "AUTO_APPROVED", "EXECUTED"]),
            DFSecureApprovalRequest.approved_at >= today_start,
        ).count()

        rejected_today = base.filter(
            DFSecureApprovalRequest.status == "REJECTED",
            DFSecureApprovalRequest.rejected_at >= today_start,
        ).count()

        my_pending_approvals = base.filter(
            DFSecureApprovalRequest.status == "PENDING_APPROVAL",
            DFSecureApprovalRequest.approver_user_ids.any(user_id),
        ).count()

        my_pending_requests = base.filter(
            DFSecureApprovalRequest.status.in_(["PENDING_APPROVAL", "CHANGES_REQUESTED"]),
            DFSecureApprovalRequest.requester_id == user_id,
        ).count()

        recent = (
            base.order_by(DFSecureApprovalRequest.created_at.desc())
            .limit(10)
            .all()
        )

        return {
            "pending_count": pending_count,
            "approved_today": approved_today,
            "rejected_today": rejected_today,
            "my_pending_approvals": my_pending_approvals,
            "my_pending_requests": my_pending_requests,
            "recent_requests": recent,
        }

    # ── Internal ───────────────────────────────────

    def _add_comment(self, request_id: str, user_id: str, comment: str, action: str) -> DFSecureApprovalComment:
        c = DFSecureApprovalComment(
            request_id=request_id,
            user_id=user_id,
            comment=comment,
            action=action,
        )
        self.db.add(c)
        self.db.flush()
        return c

    # ── Multi-Stage Helpers ─────────────────────────────────────

    def _record_stage_decision(
        self,
        request_id: str,
        stage: DFSecureApprovalStage | None,
        stage_order: int,
        stage_name: str,
        decision: str,
        decided_by: str | None,
        comment: str | None = None,
    ) -> DFSecureApprovalStageDecision:
        import uuid
        d = DFSecureApprovalStageDecision(
            id=str(uuid.uuid4()),
            request_id=request_id,
            stage_id=stage.id if stage else None,
            stage_order=stage_order,
            stage_name=stage_name,
            decision=decision,
            decided_by=decided_by,
            decided_at=datetime.now(timezone.utc),
            comment=comment,
            created_at=datetime.now(timezone.utc),
        )
        self.db.add(d)
        self.db.flush()
        return d

    def _notify_stage_approvers(self, req: DFSecureApprovalRequest, stage_order: int) -> None:
        """Notify the approvers of a given stage that their action is needed."""
        try:
            stage = (
                self.db.query(DFSecureApprovalStage)
                .filter_by(policy_id=req.policy_id, stage_order=stage_order)
                .first()
            )
            if not stage:
                return
            nsvc = NotificationService(self.db)
            for approver_id in (stage.approver_user_ids or []):
                nsvc.notify(
                    user_id=approver_id,
                    notification_type="APPROVAL_PENDING",
                    title=f"Stage {stage_order} Approval: {stage.stage_name}",
                    message=f"Request {req.request_type.replace('_', ' ')} is awaiting your approval at stage '{stage.stage_name}'",
                    resource_type="approval_request",
                    resource_id=req.id,
                )
        except Exception as e:
            logger.warning("Failed to notify stage approvers: %s", e)

    def get_stage_decisions(self, request_id: str) -> list[DFSecureApprovalStageDecision]:
        return (
            self.db.query(DFSecureApprovalStageDecision)
            .filter_by(request_id=request_id)
            .order_by(DFSecureApprovalStageDecision.stage_order, DFSecureApprovalStageDecision.decided_at)
            .all()
        )

    def auto_advance_stale_stages(self) -> int:
        """Auto-advance stages past their timeout. Returns count of advances."""
        now = datetime.now(timezone.utc)
        count = 0
        pending = (
            self.db.query(DFSecureApprovalRequest)
            .filter(DFSecureApprovalRequest.status == "PENDING_APPROVAL")
            .filter(DFSecureApprovalRequest.total_stages > 1)
            .all()
        )
        for req in pending:
            stage = (
                self.db.query(DFSecureApprovalStage)
                .filter_by(policy_id=req.policy_id, stage_order=req.current_stage)
                .first()
            )
            if not stage or not stage.auto_approve_after_hours:
                continue

            # Check if current stage has been pending too long
            # Find when this stage became active (latest decision for previous stage, or request creation)
            stage_start = req.created_at
            if req.current_stage > 1:
                prev = (
                    self.db.query(DFSecureApprovalStageDecision)
                    .filter_by(request_id=req.id, stage_order=req.current_stage - 1)
                    .order_by(DFSecureApprovalStageDecision.decided_at.desc())
                    .first()
                )
                if prev:
                    stage_start = prev.decided_at

            deadline = stage_start + timedelta(hours=stage.auto_approve_after_hours)
            if now < deadline:
                continue

            # Auto-advance this stage
            self._record_stage_decision(
                req.id, stage, req.current_stage, stage.stage_name,
                "AUTO_ADVANCED", None, f"Auto-advanced after {stage.auto_approve_after_hours}h timeout",
            )

            if req.current_stage < req.total_stages:
                req.current_stage += 1
                self._add_comment(req.id, None, f"Stage '{stage.stage_name}' auto-advanced after timeout", "STAGE_AUTO_ADVANCE")
                self.db.flush()
                self._notify_stage_approvers(req, req.current_stage)
            else:
                req.status = "APPROVED"
                req.approved_at = now
                self._add_comment(req.id, None, f"Final stage '{stage.stage_name}' auto-advanced — request approved", "APPROVE")
                self.db.flush()
                self._notify_approval_decided(req, "APPROVED", "SYSTEM")
                self._update_governance_issue(req, "APPROVED")
            count += 1

        return count

    # ── Notification Helpers ──────────────────────────────────────

    def notify_approval_pending(self, req: DFSecureApprovalRequest) -> None:
        """Notify approvers that a new request needs their attention."""
        try:
            nsvc = NotificationService(self.db)
            approver_ids = req.approver_user_ids or []
            for approver_id in approver_ids:
                nsvc.notify(
                    user_id=approver_id,
                    notification_type="APPROVAL_PENDING",
                    title=f"Approval Required: {req.request_type.replace('_', ' ')}",
                    message=req.target_summary or "A new request requires your approval",
                    resource_type="approval_request",
                    resource_id=req.id,
                )
        except Exception as e:
            logger.warning("Failed to send approval pending notification: %s", e)

    def _update_governance_issue(self, req: DFSecureApprovalRequest, decision: str, reason: str | None = None) -> None:
        """Update linked DASM governance issue on approve/reject."""
        try:
            from src.services.governance_bridge_service import GovernanceBridgeService
            GovernanceBridgeService(self.db).update_approval_issue(req, decision, reason)
        except Exception as e:
            logger.warning("Failed to update governance issue: %s", e)

    def _notify_approval_decided(
        self, req: DFSecureApprovalRequest, decision: str, decided_by: str, reason: str | None = None,
    ) -> None:
        """Notify requester that their request was approved/rejected."""
        try:
            nsvc = NotificationService(self.db)
            nsvc.notify(
                user_id=req.requester_id,
                notification_type="APPROVAL_DECIDED",
                title=f"Request {decision}: {req.request_type.replace('_', ' ')}",
                message=reason or f"Your request has been {decision.lower()}",
                resource_type="approval_request",
                resource_id=req.id,
            )
        except Exception as e:
            logger.warning("Failed to send approval decided notification: %s", e)
