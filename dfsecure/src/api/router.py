"""
DFSecure — Central Router
All DFSecure endpoints are mounted under /api/dfsecure.
"""
from fastapi import APIRouter

from src.api.endpoints import (
    health, connections, users, roles, requirements, scans,
    railguard, role_assignments, data_access, ess_jobs, audit,
    role_profiles, sod, bulk_operations,
    environment_comparison, access_reviews, data_security_templates,
    notifications, events, remediation, monitoring,
    lifecycle, governance, compliance_tags, approval_stages,
    access_requests,
    elevated_access,
    ai_risk,
    analytics,
    webhooks,
    itsm,
    ebs,
)

router = APIRouter(prefix="/api/dfsecure")

router.include_router(health.router)
router.include_router(connections.router)
router.include_router(users.router)
router.include_router(roles.router)
router.include_router(requirements.router)
router.include_router(scans.router)
router.include_router(railguard.router)
router.include_router(role_assignments.router)
router.include_router(data_access.router)
router.include_router(ess_jobs.router)
router.include_router(audit.router)
router.include_router(role_profiles.router)
router.include_router(sod.router)
router.include_router(bulk_operations.router)
router.include_router(environment_comparison.router)
router.include_router(access_reviews.router)
router.include_router(data_security_templates.router)
router.include_router(notifications.router)
router.include_router(events.router)
router.include_router(remediation.router)
router.include_router(monitoring.router)
router.include_router(lifecycle.router)
router.include_router(governance.router)
router.include_router(compliance_tags.router)
router.include_router(approval_stages.router)
router.include_router(access_requests.router)
router.include_router(elevated_access.router)
router.include_router(ai_risk.router)
router.include_router(analytics.router)
router.include_router(webhooks.router)
router.include_router(itsm.router)
router.include_router(ebs.router)
