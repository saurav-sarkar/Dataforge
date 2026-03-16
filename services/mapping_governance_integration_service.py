"""
Mapping Governance Integration Service (Phase 5B — Week 22)

Thin bridge between AI suggestion acceptance and the existing
mapping governance workflow (versions + approvals).

- Tags accepted mappings as AI-generated
- Auto-triggers approval workflow when quality thresholds are met

Location: services/mapping_governance_integration_service.py
"""
import logging
from typing import Any, Dict, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from src.models.mapping_governance_models import MappingTag, MappingVersion
from services.mapping_quality_service import MappingQualityService
from services.mapping_version_service import MappingVersionService
from services.mapping_approval_service import MappingApprovalService

logger = logging.getLogger(__name__)


class MappingGovernanceIntegrationService:
    """
    Dual-DB bridge: AI suggestions → governance workflow.

    Platform DB  → MappingTag, MappingVersion, MappingApproval
    Client Data DB → SourceToLoadMapping (read-only here)
    """

    def __init__(self, db: Session, clientdata_db: Session):
        self.db = db
        self.clientdata_db = clientdata_db

    # ─────────────────────────────────────────────────────────────────────────
    # TAG MAPPING AS AI-GENERATED
    # ─────────────────────────────────────────────────────────────────────────

    def tag_mapping_as_ai_generated(
        self,
        mapping_id: UUID,
        user_id: str,
    ) -> bool:
        """
        Add a system tag ``ai_generated=true`` to the mapping.

        Returns True if the tag was created, False if it already exists.
        The ``uq_mapping_tag`` constraint on (mapping_id, tag_key, tag_value)
        prevents duplicates at the DB level, but we check first to avoid
        IntegrityError noise.
        """
        existing = (
            self.db.query(MappingTag)
            .filter(
                MappingTag.mapping_id == mapping_id,
                MappingTag.tag_key == "ai_generated",
                MappingTag.tag_type == "system",
            )
            .first()
        )

        if existing:
            return False

        tag = MappingTag(
            mapping_id=mapping_id,
            tag_key="ai_generated",
            tag_value="true",
            tag_type="system",
            created_by=user_id,
        )
        self.db.add(tag)
        self.db.flush()

        logger.info(
            "mapping_tagged_ai_generated",
            extra={"mapping_id": str(mapping_id), "user_id": user_id},
        )
        return True

    # ─────────────────────────────────────────────────────────────────────────
    # CHECK & TRIGGER APPROVAL
    # ─────────────────────────────────────────────────────────────────────────

    def check_and_trigger_approval(
        self,
        mapping_id: UUID,
        user_id: str,
    ) -> Optional[Dict[str, Any]]:
        """
        Compute quality score; if thresholds are met and no pending
        version exists, create a version and initiate the approval workflow.

        Returns None if thresholds are not met or a version already exists.
        Returns a dict with version_id, quality_score, approval_triggered on success.
        """
        # Compute quality
        quality_svc = MappingQualityService(self.db, self.clientdata_db)
        score_data = quality_svc.compute_quality_score(mapping_id)

        overall = score_data["overall_score"]
        mq2 = score_data["dimensions"]["MQ2"]["score"]

        # Gate: both thresholds must be met
        if overall < 70.0 or mq2 < 80.0:
            logger.debug(
                "governance_gate_not_met",
                extra={
                    "mapping_id": str(mapping_id),
                    "overall": overall,
                    "mq2": mq2,
                },
            )
            return None

        # Check for existing pending/approved version
        existing_version = (
            self.db.query(MappingVersion)
            .filter(
                MappingVersion.mapping_id == mapping_id,
                MappingVersion.baseline_status.in_(
                    ["draft", "pending_approval", "approved"]
                ),
            )
            .first()
        )

        if existing_version:
            logger.debug(
                "governance_version_exists",
                extra={
                    "mapping_id": str(mapping_id),
                    "version_id": str(existing_version.id),
                    "status": existing_version.baseline_status,
                },
            )
            return None

        # Create version
        version_svc = MappingVersionService(self.db, self.clientdata_db)
        version = version_svc.create_version(
            mapping_id=mapping_id,
            version_label=f"AI-assisted (score {overall:.0f})",
            version_description=(
                f"Auto-created after AI suggestion acceptance. "
                f"Quality score: {overall:.1f} (grade {score_data['grade']})"
            ),
            created_by=user_id,
        )

        # Initiate approval
        approval_svc = MappingApprovalService(self.db, self.clientdata_db)
        approval_svc.initiate_approval_workflow(
            version_id=version.id,
            initiated_by=user_id,
        )

        logger.info(
            "governance_approval_triggered",
            extra={
                "mapping_id": str(mapping_id),
                "version_id": str(version.id),
                "overall_score": overall,
            },
        )

        return {
            "version_id": version.id,
            "quality_score": overall,
            "approval_triggered": True,
        }
