"""
DFSecure — Celery Tasks
Background tasks for user discovery, role discovery, expiry sweep, etc.
"""
import asyncio
import logging
from datetime import datetime, timedelta, timezone

from src.workers.celery_app import celery_app
from src.core.database import SessionLocal
from src.services.connection_service import ConnectionService
from src.services.user_service import UserService
from src.services.role_service import RoleService
from src.services.security_scan_service import SecurityScanService
from src.services.audit_service import AuditService
from src.services.approval_service import ApprovalService
from src.services.role_assignment_service import RoleAssignmentService
from src.services.data_access_service import DataAccessService
from src.services.ess_job_service import ESSJobService

logger = logging.getLogger(__name__)


def _run_async(coro):
    """Run an async coroutine in a sync Celery task."""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@celery_app.task(name="dfsecure.discover_users", bind=True, max_retries=2)
def discover_users_task(self, connection_id: str, user_id: str | None = None, username_filter: str | None = None, max_users: int | None = None):
    """Discover Oracle Fusion users for a connection."""
    logger.info("Task discover_users: connection=%s filter=%s", connection_id, username_filter)
    db = SessionLocal()
    try:
        conn_svc = ConnectionService(db)
        conn = conn_svc.get(connection_id)
        if not conn:
            return {"error": f"Connection {connection_id} not found"}

        client = conn_svc.build_http_client(conn)
        user_svc = UserService(db)

        stats = _run_async(
            user_svc.discover_users(client, connection_id, username_filter, max_users)
        )

        AuditService(db).log(
            user_id=user_id,
            action="DISCOVER_USERS",
            resource_type="connection",
            resource_id=connection_id,
            detail=stats,
        )
        db.commit()
        return stats

    except Exception as e:
        db.rollback()
        logger.exception("discover_users_task failed: %s", e)
        raise self.retry(exc=e, countdown=30)
    finally:
        db.close()


@celery_app.task(name="dfsecure.discover_roles", bind=True, max_retries=2)
def discover_roles_task(self, connection_id: str, user_id: str | None = None):
    """Discover Oracle Fusion roles for a connection."""
    logger.info("Task discover_roles: connection=%s", connection_id)
    db = SessionLocal()
    try:
        conn_svc = ConnectionService(db)
        conn = conn_svc.get(connection_id)
        if not conn:
            return {"error": f"Connection {connection_id} not found"}

        client = conn_svc.build_http_client(conn)
        role_svc = RoleService(db)

        stats = _run_async(role_svc.discover_roles(client))

        AuditService(db).log(
            user_id=user_id,
            action="DISCOVER_ROLES",
            resource_type="connection",
            resource_id=connection_id,
            detail=stats,
        )
        db.commit()
        return stats

    except Exception as e:
        db.rollback()
        logger.exception("discover_roles_task failed: %s", e)
        raise self.retry(exc=e, countdown=30)
    finally:
        db.close()


@celery_app.task(name="dfsecure.run_security_scan", bind=True, max_retries=1)
def run_security_scan_task(self, scan_id: str, user_id: str | None = None):
    """Run a security compliance scan."""
    logger.info("Task run_security_scan: scan=%s", scan_id)
    db = SessionLocal()
    try:
        scan_svc = SecurityScanService(db)
        scan = scan_svc.get(scan_id)
        if not scan:
            return {"error": f"Scan {scan_id} not found"}

        conn_svc = ConnectionService(db)
        conn = conn_svc.get(scan.connection_id)
        if not conn:
            scan.status = "FAILED"
            scan.error_message = "Connection not found"
            db.commit()
            return {"error": "Connection not found"}

        client = conn_svc.build_http_client(conn)

        _run_async(scan_svc.run_scan(scan, client))

        AuditService(db).log(
            user_id=user_id,
            action="SECURITY_SCAN_COMPLETED",
            resource_type="security_scan",
            resource_id=scan_id,
            connection_id=scan.connection_id,
            detail={
                "total_users": scan.total_users,
                "compliant": scan.users_compliant,
                "non_compliant": scan.users_non_compliant,
            },
        )

        # Notify scan creator
        if user_id:
            try:
                from src.services.notification_service import NotificationService
                nsvc = NotificationService(db)
                nsvc.notify(
                    user_id=user_id,
                    notification_type="SCAN_COMPLETE",
                    title=f"Security Scan Complete",
                    message=f"Scan finished: {scan.total_users} users, {scan.users_compliant} compliant, {scan.users_non_compliant} non-compliant",
                    resource_type="security_scan",
                    resource_id=scan_id,
                )
            except Exception as ne:
                logger.warning("Failed to send scan complete notification: %s", ne)

        # v2: Create governance issue for non-compliant scan results
        try:
            from src.services.governance_bridge_service import GovernanceBridgeService
            gov_svc = GovernanceBridgeService(db)
            gov_svc.create_scan_issue(conn, scan)
        except Exception as ge:
            logger.warning("Failed to create scan governance issue: %s", ge)

        db.commit()
        return {
            "scan_id": scan_id,
            "status": scan.status,
            "total_users": scan.total_users,
            "compliant": scan.users_compliant,
            "non_compliant": scan.users_non_compliant,
        }

    except Exception as e:
        db.rollback()
        logger.exception("run_security_scan_task failed: %s", e)
        raise self.retry(exc=e, countdown=60)
    finally:
        db.close()


@celery_app.task(name="dfsecure.execute_approved_operation", bind=True, max_retries=2)
def execute_approved_operation_task(self, approval_request_id: str, user_id: str | None = None):
    """Execute an approved Railguard operation against Oracle Fusion REST."""
    logger.info("Task execute_approved_operation: request=%s", approval_request_id)
    db = SessionLocal()
    try:
        approval_svc = ApprovalService(db)
        req = approval_svc.get(approval_request_id)
        if not req:
            return {"error": f"Approval request {approval_request_id} not found"}

        if req.status not in ("APPROVED", "AUTO_APPROVED"):
            return {"error": f"Request status is {req.status}, not approved"}

        approval_svc.mark_executing(approval_request_id)

        conn_svc = ConnectionService(db)
        conn = conn_svc.get(req.connection_id)
        if not conn:
            approval_svc.mark_execution_failed(approval_request_id, "Connection not found")
            db.commit()
            return {"error": "Connection not found"}

        client = conn_svc.build_http_client(conn)
        payload = req.operation_payload or {}
        result = None

        if req.request_type in ("ASSIGN_ROLE", "BULK_ROLE_PROVISION"):
            ra_svc = RoleAssignmentService(db)
            # Find pending assignments for this user/role
            from src.models.role_assignment import DFSecureRoleAssignment
            assignments = (
                db.query(DFSecureRoleAssignment)
                .filter_by(
                    connection_id=req.connection_id,
                    fusion_user_id=payload.get("fusion_user_id") or str(req.target_fusion_user_id),
                    assignment_status="PENDING_APPROVAL",
                )
                .all()
            )
            # If bulk, filter to the role_codes in payload
            role_codes = payload.get("role_codes")
            if role_codes:
                assignments = [a for a in assignments if a.role_code in role_codes]
            elif payload.get("role_code"):
                assignments = [a for a in assignments if a.role_code == payload["role_code"]]

            results = []
            for a in assignments:
                r = _run_async(ra_svc.execute_assign(client, a))
                results.append(r)
            result = {"assignments": len(results), "results": results}

        elif req.request_type == "REMOVE_ROLE":
            ra_svc = RoleAssignmentService(db)
            assignment_id = payload.get("assignment_id")
            if assignment_id:
                a = ra_svc.get(assignment_id)
                if a:
                    result = _run_async(ra_svc.execute_remove(client, a))

        elif req.request_type in ("ASSIGN_DATA_ACCESS",):
            da_svc = DataAccessService(db)
            from src.models.data_access_assignment import DFSecureDataAccessAssignment
            assignments = (
                db.query(DFSecureDataAccessAssignment)
                .filter_by(
                    connection_id=req.connection_id,
                    fusion_user_id=payload.get("fusion_user_id") or str(req.target_fusion_user_id),
                    assignment_status="PENDING_APPROVAL",
                )
                .all()
            )
            results = []
            for a in assignments:
                r = _run_async(da_svc.execute_assign(client, a))
                results.append(r)
            result = {"assignments": len(results), "results": results}

        elif req.request_type == "SUBMIT_ESS_JOB":
            ess_svc = ESSJobService(db)
            from src.models.ess_job import DFSecureESSJob
            job = (
                db.query(DFSecureESSJob)
                .filter_by(connection_id=req.connection_id, status="READY")
                .order_by(DFSecureESSJob.created_at.desc())
                .first()
            )
            if job:
                result = _run_async(ess_svc.execute_submit(client, job, payload.get("parameters")))

        elif req.request_type == "CREATE_USER":
            from src.services.user_management_service import UserManagementService
            um_svc = UserManagementService(db)
            result = _run_async(um_svc.execute_create_user(client, payload))

        elif req.request_type == "UPDATE_USER":
            from src.services.user_management_service import UserManagementService
            from src.models.fusion_user import DFSecureFusionUser
            um_svc = UserManagementService(db)
            fusion_user_id = payload.get("fusion_user_id")
            user = db.query(DFSecureFusionUser).filter_by(id=fusion_user_id).first() if fusion_user_id else None
            oracle_user_id = user.fusion_user_id if user else None
            if oracle_user_id:
                result = _run_async(um_svc.execute_update_user(client, oracle_user_id, payload.get("updates", {})))
            else:
                result = {"error": "Oracle user ID not found for update"}

        elif req.request_type == "SUSPEND_USER":
            from src.services.user_management_service import UserManagementService
            from src.models.fusion_user import DFSecureFusionUser
            um_svc = UserManagementService(db)
            fusion_user_id = payload.get("fusion_user_id")
            user = db.query(DFSecureFusionUser).filter_by(id=fusion_user_id).first() if fusion_user_id else None
            oracle_user_id = user.fusion_user_id if user else None
            if oracle_user_id:
                result = _run_async(um_svc.execute_suspend_user(client, oracle_user_id))
            else:
                result = {"error": "Oracle user ID not found for suspension"}

        else:
            result = {"message": f"Unhandled request type: {req.request_type}"}

        approval_svc.mark_executed(approval_request_id, result)

        AuditService(db).log(
            user_id=user_id,
            action="APPROVED_OPERATION_EXECUTED",
            resource_type="approval_request",
            resource_id=approval_request_id,
            connection_id=req.connection_id,
            detail={"request_type": req.request_type, "result": result},
        )
        db.commit()
        return result or {"status": "executed"}

    except Exception as e:
        db.rollback()
        logger.exception("execute_approved_operation_task failed: %s", e)
        try:
            db2 = SessionLocal()
            ApprovalService(db2).mark_execution_failed(approval_request_id, str(e))
            db2.commit()
            db2.close()
        except Exception:
            pass
        raise self.retry(exc=e, countdown=30)
    finally:
        db.close()


@celery_app.task(name="dfsecure.process_bulk_operation", bind=True, max_retries=1)
def process_bulk_operation_task(self, operation_id: str, user_id: str):
    """Process a bulk role assignment operation (XLSX upload)."""
    logger.info("Task process_bulk_operation: operation=%s", operation_id)
    db = SessionLocal()
    try:
        from src.services.bulk_operation_service import BulkOperationService
        svc = BulkOperationService(db)
        result = svc.process_items(operation_id, user_id)

        AuditService(db).log(
            user_id=user_id,
            action="BULK_OPERATION_COMPLETED",
            resource_type="bulk_operation",
            resource_id=operation_id,
            detail=result,
        )
        db.commit()
        return result

    except Exception as e:
        db.rollback()
        logger.exception("process_bulk_operation_task failed: %s", e)
        # Mark operation as failed
        try:
            from src.models.bulk_operation import DFSecureBulkOperation
            op = db.query(DFSecureBulkOperation).filter_by(id=operation_id).first()
            if op:
                op.status = "FAILED"
                op.result_summary = {"error": str(e)}
                db.commit()
        except Exception:
            pass
        raise self.retry(exc=e, countdown=30)
    finally:
        db.close()


@celery_app.task(name="dfsecure.poll_ess_jobs")
def poll_ess_jobs_task():
    """Poll all running ESS jobs for status updates. Called by Celery Beat."""
    logger.info("Task poll_ess_jobs: checking running jobs")
    db = SessionLocal()
    try:
        ess_svc = ESSJobService(db)
        conn_svc = ConnectionService(db)
        jobs = ess_svc.get_running_jobs()

        if not jobs:
            return {"polled": 0}

        updated = 0
        for job in jobs:
            conn = conn_svc.get(job.connection_id)
            if not conn:
                continue
            client = conn_svc.build_http_client(conn)
            _run_async(ess_svc.poll_status(client, job))
            updated += 1

        db.commit()
        logger.info("Polled %d ESS jobs", updated)
        return {"polled": updated}

    except Exception as e:
        db.rollback()
        logger.exception("poll_ess_jobs_task failed: %s", e)
        return {"error": str(e)}
    finally:
        db.close()


@celery_app.task(name="dfsecure.run_scheduled_scans")
def run_scheduled_scans_task():
    """Run compliance scans for all connections with auto_scan enabled. Called by Celery Beat daily."""
    logger.info("Task run_scheduled_scans: checking for scheduled scans")
    db = SessionLocal()
    try:
        conn_svc = ConnectionService(db)
        scan_svc = SecurityScanService(db)

        # Get all active connections
        connections, _ = conn_svc.list()
        scans_created = 0

        for conn in connections:
            try:
                scan = scan_svc.create_scan(
                    connection_id=conn.id,
                    user_id=None,
                    scan_type="SCHEDULED",
                )
                db.commit()

                # Dispatch the actual scan task
                run_security_scan_task.delay(scan.id)
                scans_created += 1
                logger.info("Scheduled scan created for connection %s", conn.name)

            except Exception as e:
                db.rollback()
                logger.warning("Failed to create scheduled scan for %s: %s", conn.name, e)

        logger.info("Scheduled scans: %d created", scans_created)
        return {"scans_created": scans_created}

    except Exception as e:
        db.rollback()
        logger.exception("run_scheduled_scans_task failed: %s", e)
        return {"error": str(e)}
    finally:
        db.close()


@celery_app.task(name="dfsecure.expire_approvals")
def expire_approvals_task():
    """Auto-expire stale approval requests. Called by Celery Beat."""
    logger.info("Task expire_approvals: checking for expired requests")
    db = SessionLocal()
    try:
        svc = ApprovalService(db)
        count = svc.expire_stale()
        db.commit()
        logger.info("Expired %d approval requests", count)
        return {"expired": count}
    except Exception as e:
        db.rollback()
        logger.exception("expire_approvals_task failed: %s", e)
        return {"error": str(e)}
    finally:
        db.close()


# ── v2 Phase 1: Time-Bound Role Assignment Tasks ──────────────────────────


@celery_app.task(name="dfsecure.process_notification_emails")
def process_notification_emails_task():
    """
    Batch-send pending notification emails (every 60s via Beat).
    Checks each notification's user preferences before sending.
    """
    logger.info("Task process_notification_emails: checking for pending emails")
    db = SessionLocal()
    try:
        from src.services.notification_service import NotificationService
        from src.core.email import (
            send_email,
            render_approval_pending,
            render_approval_decided,
            render_expiry_warning,
            render_sod_violation,
            render_monitoring_alert,
        )

        svc = NotificationService(db)
        pending = svc.get_pending_emails(limit=50)

        sent = 0
        skipped = 0

        for notification in pending:
            # Check user's email preference for this type
            if not svc.should_email(notification.user_id, notification.notification_type):
                svc.mark_email_sent(notification.id)  # Mark as handled (skip)
                skipped += 1
                continue

            # Look up user email (from DASM users table — plain UUID, no FK)
            from sqlalchemy import text
            row = db.execute(
                text("SELECT email FROM users WHERE id = :uid"),
                {"uid": notification.user_id},
            ).first()

            if not row or not row.email:
                svc.mark_email_sent(notification.id)
                skipped += 1
                continue

            # Render email based on notification type
            subject = f"[DFSecure] {notification.title}"
            html_body = f"<p>{notification.message}</p>"

            # Type-specific templates are handled by the caller when creating
            # the notification — here we just send with the title/message
            ok = send_email(row.email, subject, html_body)
            if ok:
                svc.mark_email_sent(notification.id)
                sent += 1
            else:
                skipped += 1

        db.commit()
        logger.info("Notification emails: %d sent, %d skipped", sent, skipped)
        return {"sent": sent, "skipped": skipped}

    except Exception as e:
        db.rollback()
        logger.exception("process_notification_emails_task failed: %s", e)
        return {"error": str(e)}
    finally:
        db.close()


@celery_app.task(name="dfsecure.continuous_monitoring")
def continuous_monitoring_task():
    """
    Continuous monitoring: check for role changes on active connections.
    Runs on Beat schedule. Compares current user roles against Redis snapshots.
    """
    logger.info("Task continuous_monitoring: checking for role changes")
    db = SessionLocal()
    try:
        from src.models.connection import DFSecureConnection
        from src.models.role_assignment import DFSecureRoleAssignment
        from src.services.monitoring_service import MonitoringService

        now = datetime.now(timezone.utc)

        # Get connections with monitoring enabled
        connections = (
            db.query(DFSecureConnection)
            .filter(
                DFSecureConnection.monitoring_enabled.is_(True),
                DFSecureConnection.is_active.is_(True),
            )
            .all()
        )

        total_events = 0
        for conn in connections:
            # Check if enough time has passed since last monitor
            if conn.last_monitored_at:
                elapsed = (now - conn.last_monitored_at).total_seconds() / 60
                if elapsed < conn.monitoring_interval_minutes:
                    continue

            # Get current role assignments from DB (our known state)
            assignments = (
                db.query(DFSecureRoleAssignment)
                .filter(
                    DFSecureRoleAssignment.connection_id == conn.id,
                    DFSecureRoleAssignment.assignment_status == "ASSIGNED",
                )
                .all()
            )

            # Build user → roles map
            user_roles: dict[str, list[str]] = {}
            for a in assignments:
                user_roles.setdefault(a.fusion_user_id, []).append(a.role_code)

            # Detect changes against Redis snapshots
            mon_svc = MonitoringService(db)
            events = mon_svc.detect_changes(conn.id, user_roles)
            total_events += len(events)

            # Send notifications for unauthorized changes
            if events:
                unauthorized = [e for e in events if e.is_authorized is False]
                if unauthorized:
                    try:
                        from src.services.notification_service import NotificationService
                        nsvc = NotificationService(db)
                        # Notify connection creator/admins
                        if conn.created_by:
                            nsvc.notify(
                                user_id=conn.created_by,
                                notification_type="MONITORING_ALERT",
                                title=f"Unauthorized Changes Detected ({len(unauthorized)})",
                                message=f"{len(unauthorized)} unauthorized role change(s) detected on {conn.name}",
                                resource_type="connection",
                                resource_id=conn.id,
                            )
                    except Exception as ne:
                        logger.warning("Failed to send monitoring notification: %s", ne)

                    # v2: Create governance issues for unauthorized changes
                    try:
                        from src.services.governance_bridge_service import GovernanceBridgeService
                        gov_svc = GovernanceBridgeService(db)
                        for evt in unauthorized:
                            result_gov = gov_svc.create_monitoring_issue(conn, evt)
                            if result_gov:
                                evt.governance_issue_id = result_gov[0]
                                evt.governance_issue_number = result_gov[1]
                    except Exception as ge:
                        logger.warning("Failed to create monitoring governance issues: %s", ge)

                    # v2 Phase 3: Mover detection — flag users with unauthorized external role changes
                    try:
                        from src.services.lifecycle_service import LifecycleService
                        lc_svc = LifecycleService(db)
                        mover_user_ids = list({e.fusion_user_id for e in unauthorized if e.fusion_user_id})
                        if mover_user_ids:
                            movers = lc_svc.detect_movers(conn.id, mover_user_ids)
                            if movers:
                                logger.info("Mover detection: %d users flagged on connection %s", len(movers), conn.name)
                    except Exception as me:
                        logger.warning("Failed to detect movers: %s", me)

            # Update last monitored timestamp
            conn.last_monitored_at = now

            AuditService(db).log(
                user_id=None,
                action="CONTINUOUS_MONITORING",
                resource_type="connection",
                resource_id=conn.id,
                detail={"events_detected": len(events), "users_checked": len(user_roles)},
            )

        db.commit()
        logger.info("Continuous monitoring complete: %d events across %d connections", total_events, len(connections))
        return {"connections_checked": len(connections), "events_detected": total_events}

    except Exception as e:
        db.rollback()
        logger.exception("continuous_monitoring_task failed: %s", e)
        return {"error": str(e)}
    finally:
        db.close()


@celery_app.task(name="dfsecure.expire_role_assignments")
def expire_role_assignments_task():
    """
    Sweep expired role assignments (every 15 min via Beat).
    For each assignment past expires_at:
    - If expiry_action=REMOVE → mark EXPIRED, trigger removal via Railguard
    - If expiry_action=NOTIFY_ONLY → mark EXPIRED, log only
    """
    logger.info("Task expire_role_assignments: sweeping expired assignments")
    db = SessionLocal()
    try:
        from src.models.role_assignment import DFSecureRoleAssignment

        now = datetime.now(timezone.utc)
        expired = (
            db.query(DFSecureRoleAssignment)
            .filter(
                DFSecureRoleAssignment.expires_at.isnot(None),
                DFSecureRoleAssignment.expires_at <= now,
                DFSecureRoleAssignment.assignment_status == "ASSIGNED",
                DFSecureRoleAssignment.expired_by_system.is_(False),
            )
            .all()
        )

        removed = 0
        notified = 0

        for assignment in expired:
            assignment.expired_by_system = True

            if assignment.expiry_action == "REMOVE":
                # Trigger removal via the role assignment service
                ra_svc = RoleAssignmentService(db)
                result = ra_svc.request_remove(
                    assignment_id=assignment.id,
                    user_id="system",
                    justification=f"Auto-expired: assignment expired at {assignment.expires_at.isoformat()}",
                )
                logger.info(
                    "Auto-expired REMOVE: assignment=%s role=%s result=%s",
                    assignment.id, assignment.role_code, result.get("status"),
                )
                removed += 1
            else:
                # NOTIFY_ONLY — just mark expired, don't remove from Oracle
                assignment.assignment_status = "EXPIRED"
                logger.info(
                    "Auto-expired NOTIFY_ONLY: assignment=%s role=%s",
                    assignment.id, assignment.role_code,
                )
                notified += 1

            AuditService(db).log(
                user_id=None,
                action="ROLE_ASSIGNMENT_EXPIRED",
                resource_type="role_assignment",
                resource_id=assignment.id,
                connection_id=assignment.connection_id,
                detail={
                    "role_code": assignment.role_code,
                    "expiry_action": assignment.expiry_action,
                    "expires_at": assignment.expires_at.isoformat(),
                },
            )

            # Notify the user whose assignment expired
            try:
                from src.services.notification_service import NotificationService
                nsvc = NotificationService(db)
                nsvc.notify(
                    user_id=assignment.assigned_by or "system",
                    notification_type="ASSIGNMENT_EXPIRED",
                    title=f"Role Expired: {assignment.role_code}",
                    message=f"Assignment of {assignment.role_code} to user {assignment.fusion_user_id} has expired (action: {assignment.expiry_action})",
                    resource_type="role_assignment",
                    resource_id=assignment.id,
                )
            except Exception as ne:
                logger.warning("Failed to send expiry notification: %s", ne)

        db.commit()
        logger.info("Expired role assignments: %d removed, %d notify-only", removed, notified)
        return {"removed": removed, "notified": notified, "total": removed + notified}

    except Exception as e:
        db.rollback()
        logger.exception("expire_role_assignments_task failed: %s", e)
        return {"error": str(e)}
    finally:
        db.close()


# ── v2 Phase 1 Break 4: JML Leaver Check ──────────────────────────


@celery_app.task(name="dfsecure.jml_leaver_check")
def jml_leaver_check_task():
    """
    JML Leaver detection: for each active connection, re-check user statuses,
    detect newly suspended/inactive users, notify admins, and optionally auto-revoke.
    Runs on Beat schedule (every 6h).
    """
    logger.info("Task jml_leaver_check: scanning for leavers")
    db = SessionLocal()
    try:
        from src.models.connection import DFSecureConnection
        from src.services.lifecycle_service import LifecycleService

        connections = (
            db.query(DFSecureConnection)
            .filter(DFSecureConnection.is_active.is_(True))
            .all()
        )

        total_leavers = 0
        for conn in connections:
            lc_svc = LifecycleService(db)
            flagged = lc_svc.detect_leavers(conn.id)

            if not flagged:
                continue

            total_leavers += len(flagged)

            # Notify connection admins
            try:
                from src.services.notification_service import NotificationService
                nsvc = NotificationService(db)
                if conn.created_by:
                    nsvc.notify(
                        user_id=conn.created_by,
                        notification_type="MONITORING_ALERT",
                        title=f"Leavers Detected ({len(flagged)})",
                        message=f"{len(flagged)} terminated user(s) detected on {conn.name} with active roles",
                        resource_type="connection",
                        resource_id=conn.id,
                    )
            except Exception as ne:
                logger.warning("Failed to send leaver notification: %s", ne)

            # Create governance issues for each leaver
            try:
                from src.services.governance_bridge_service import GovernanceBridgeService
                gov_svc = GovernanceBridgeService(db)
                for user in flagged:
                    active_roles = lc_svc.get_active_role_count(user.id)
                    if active_roles > 0:
                        gov_svc.create_leaver_issue(conn, user, active_roles)
            except Exception as ge:
                logger.warning("Failed to create leaver governance issues: %s", ge)

            # Auto-revoke if connection is configured for it
            if conn.leaver_revocation_mode == "AUTO_REVOKE":
                grace_days = getattr(conn, 'leaver_grace_period_days', 0) or 0
                if grace_days == 0:
                    # Immediate revocation for newly detected leavers
                    for user in flagged:
                        try:
                            lc_svc.revoke_all_roles(user.id, user_id="system")
                        except Exception as re:
                            logger.warning("Failed to auto-revoke for user %s: %s", user.username, re)
                # Also check previously detected leavers past grace period
                grace_result = lc_svc.auto_revoke_past_grace(conn.id, grace_days)
                logger.info("Grace-period revoke: %s", grace_result)

            AuditService(db).log(
                user_id=None,
                action="JML_LEAVER_CHECK",
                resource_type="connection",
                resource_id=conn.id,
                detail={"leavers_detected": len(flagged), "revocation_mode": conn.leaver_revocation_mode},
            )

        db.commit()
        logger.info("JML leaver check complete: %d leavers across %d connections", total_leavers, len(connections))
        return {"connections_checked": len(connections), "leavers_detected": total_leavers}

    except Exception as e:
        db.rollback()
        logger.exception("jml_leaver_check_task failed: %s", e)
        return {"error": str(e)}
    finally:
        db.close()


@celery_app.task(name="dfsecure.warn_expiring_roles")
def warn_expiring_roles_task():
    """
    Warn about roles expiring within the next 7 days (daily at 06:00 UTC via Beat).
    Creates audit log entries for upcoming expirations so they appear in the dashboard.
    """
    logger.info("Task warn_expiring_roles: checking for upcoming expirations")
    db = SessionLocal()
    try:
        from src.models.role_assignment import DFSecureRoleAssignment

        now = datetime.now(timezone.utc)
        warn_horizon = now + timedelta(days=7)

        upcoming = (
            db.query(DFSecureRoleAssignment)
            .filter(
                DFSecureRoleAssignment.expires_at.isnot(None),
                DFSecureRoleAssignment.expires_at > now,
                DFSecureRoleAssignment.expires_at <= warn_horizon,
                DFSecureRoleAssignment.assignment_status == "ASSIGNED",
                DFSecureRoleAssignment.expiry_notified_at.is_(None),
            )
            .all()
        )

        warned = 0
        for assignment in upcoming:
            days_left = (assignment.expires_at - now).days
            assignment.expiry_notified_at = now

            AuditService(db).log(
                user_id=None,
                action="ROLE_EXPIRY_WARNING",
                resource_type="role_assignment",
                resource_id=assignment.id,
                connection_id=assignment.connection_id,
                detail={
                    "role_code": assignment.role_code,
                    "fusion_user_id": assignment.fusion_user_id,
                    "expires_at": assignment.expires_at.isoformat(),
                    "days_remaining": days_left,
                    "expiry_action": assignment.expiry_action,
                },
            )

            # Notify the assigner about upcoming expiry
            try:
                from src.services.notification_service import NotificationService
                nsvc = NotificationService(db)
                nsvc.notify(
                    user_id=assignment.assigned_by or "system",
                    notification_type="EXPIRY_WARNING",
                    title=f"Role Expiring: {assignment.role_code} ({days_left}d)",
                    message=f"Role {assignment.role_code} assigned to {assignment.fusion_user_id} expires in {days_left} day(s)",
                    resource_type="role_assignment",
                    resource_id=assignment.id,
                )
            except Exception as ne:
                logger.warning("Failed to send expiry warning notification: %s", ne)

            warned += 1

        db.commit()
        logger.info("Expiry warnings sent for %d role assignments", warned)
        return {"warned": warned}

    except Exception as e:
        db.rollback()
        logger.exception("warn_expiring_roles_task failed: %s", e)
        return {"error": str(e)}
    finally:
        db.close()


# ── v2 Phase 2 Break 3: Auto-Advance Stale Approval Stages ────────


@celery_app.task(name="dfsecure.auto_advance_stale_stages")
def auto_advance_stale_stages_task():
    """
    Auto-advance approval stages that have exceeded their timeout.
    Runs every 30 min via Beat. Checks each PENDING_APPROVAL multi-stage
    request; if the current stage has auto_approve_after_hours set and
    elapsed, records an AUTO_ADVANCED decision and moves to the next stage.
    """
    logger.info("Task auto_advance_stale_stages: checking for timed-out stages")
    db = SessionLocal()
    try:
        svc = ApprovalService(db)
        count = svc.auto_advance_stale_stages()
        db.commit()
        logger.info("Auto-advanced %d stale approval stages", count)
        return {"advanced": count}
    except Exception as e:
        db.rollback()
        logger.exception("auto_advance_stale_stages_task failed: %s", e)
        return {"error": str(e)}
    finally:
        db.close()


# ── v2 Phase 2 Break 2: Dormant Role Detection ────────────────────


@celery_app.task(name="dfsecure.expire_elevated_sessions")
def expire_elevated_sessions_task():
    """
    Expire elevated access sessions past their duration (every 5 min via Beat).
    Marks sessions as EXPIRED and the time-bound role assignments handle
    their own removal via the existing expire_role_assignments task.
    """
    logger.info("Task expire_elevated_sessions: checking for expired sessions")
    db = SessionLocal()
    try:
        from src.services.elevated_access_service import ElevatedAccessService
        svc = ElevatedAccessService(db)
        count = svc.expire_active_sessions()

        if count > 0:
            AuditService(db).log(
                user_id=None,
                action="ELEVATED_SESSIONS_EXPIRED",
                resource_type="elevated_access_session",
                detail={"expired_count": count},
            )

        db.commit()
        logger.info("Expired %d elevated access sessions", count)
        return {"expired": count}

    except Exception as e:
        db.rollback()
        logger.exception("expire_elevated_sessions_task failed: %s", e)
        return {"error": str(e)}
    finally:
        db.close()


@celery_app.task(name="dfsecure.batch_risk_assessment", bind=True, max_retries=1)
def batch_risk_assessment_task(self, connection_id: str):
    """
    Batch AI risk assessment: assess all users on a connection (Celery task).
    Processes users sequentially to respect AI Gateway rate limits.
    """
    logger.info("Task batch_risk_assessment: connection=%s", connection_id)
    db = SessionLocal()
    try:
        from src.models.fusion_user import DFSecureFusionUser
        from src.services.ai_risk_service import AIRiskService

        users = (
            db.query(DFSecureFusionUser)
            .filter(
                DFSecureFusionUser.connection_id == connection_id,
                DFSecureFusionUser.lifecycle_status.in_(["ACTIVE", "MOVER"]),
            )
            .all()
        )

        svc = AIRiskService(db)
        assessed = 0
        errors = 0

        for user in users:
            try:
                result = _run_async(svc.assess_user(user.id))
                if "error" in result:
                    errors += 1
                    logger.warning("Risk assessment failed for %s: %s", user.username, result["error"])
                else:
                    assessed += 1
                db.commit()
            except Exception as ue:
                db.rollback()
                errors += 1
                logger.warning("Risk assessment exception for %s: %s", user.username, ue)

        AuditService(db).log(
            user_id=None,
            action="AI_BATCH_RISK_COMPLETE",
            resource_type="connection",
            resource_id=connection_id,
            detail={"total_users": len(users), "assessed": assessed, "errors": errors},
        )
        db.commit()

        logger.info("Batch risk assessment: %d assessed, %d errors out of %d users", assessed, errors, len(users))
        return {"total_users": len(users), "assessed": assessed, "errors": errors}

    except Exception as e:
        db.rollback()
        logger.exception("batch_risk_assessment_task failed: %s", e)
        raise self.retry(exc=e, countdown=60)
    finally:
        db.close()


@celery_app.task(name="dfsecure.detect_dormant_roles")
def detect_dormant_roles_task():
    """
    Detect dormant role assignments across all active connections (daily at 04:00 UTC).
    Flags assignments older than threshold where role is not in entity requirements.
    Notifies connection admins about newly flagged dormant roles.
    """
    logger.info("Task detect_dormant_roles: scanning for dormant assignments")
    db = SessionLocal()
    try:
        from src.models.connection import DFSecureConnection
        from src.services.dormant_detection_service import DormantDetectionService

        connections = (
            db.query(DFSecureConnection)
            .filter(DFSecureConnection.is_active.is_(True))
            .all()
        )

        total_flagged = 0
        for conn in connections:
            svc = DormantDetectionService(db)
            stats = svc.detect_dormant(conn.id)

            if stats["flagged"] > 0:
                total_flagged += stats["flagged"]

                # Notify connection admins
                try:
                    from src.services.notification_service import NotificationService
                    nsvc = NotificationService(db)
                    if conn.created_by:
                        nsvc.notify(
                            user_id=conn.created_by,
                            notification_type="MONITORING_ALERT",
                            title=f"Dormant Roles Detected ({stats['flagged']})",
                            message=f"{stats['flagged']} role assignment(s) flagged as dormant on {conn.name}. Review and remove unused roles.",
                            resource_type="connection",
                            resource_id=conn.id,
                        )
                except Exception as ne:
                    logger.warning("Failed to send dormant notification: %s", ne)

            AuditService(db).log(
                user_id=None,
                action="DORMANT_ROLE_DETECTION",
                resource_type="connection",
                resource_id=conn.id,
                detail=stats,
            )

        db.commit()
        logger.info(
            "Dormant role detection complete: %d newly flagged across %d connections",
            total_flagged, len(connections),
        )
        return {"connections_checked": len(connections), "total_flagged": total_flagged}

    except Exception as e:
        db.rollback()
        logger.exception("detect_dormant_roles_task failed: %s", e)
        return {"error": str(e)}
    finally:
        db.close()
