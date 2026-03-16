"""
File Promotion Service

Manages the promotion of qualified files into Client Data DB source tables.

Design mantra: The tool recommends. The user decides. The tool executes.
- get_promotion_recommendation() → recommend only (no side effects)
- promote_file() → execute only after user approval
"""
import logging
import time
from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional, List, Dict, Any, Callable
from uuid import UUID, uuid4

from sqlalchemy import text
from sqlalchemy.orm import Session

from src.models.file_model import FileCatalog
from src.models.file_promotion_model import FilePromotion
from src.models.qualification_models import QualificationScore

logger = logging.getLogger(__name__)

DEFAULT_PROMOTION_THRESHOLD = 60.0


class FilePromotionService:
    """Service for file promotion recommendation and execution."""

    def __init__(self, platform_db: Session, clientdata_db: Session = None):
        self.db = platform_db
        self.clientdata_db = clientdata_db or platform_db

    # ──────────────────────────────────────────────────────────────────────
    # Recommend (read-only — no side effects)
    # ──────────────────────────────────────────────────────────────────────

    def get_promotion_recommendation(self, file_id: UUID) -> Dict[str, Any]:
        """
        Check if file qualifies for promotion.
        Returns recommendation dict — never mutates anything.
        """
        threshold = self.get_promotion_threshold()

        file_rec = self.db.query(FileCatalog).filter(
            FileCatalog.file_id == file_id,
            FileCatalog.is_deleted == False,
        ).first()
        if not file_rec:
            return {
                'file_id': str(file_id),
                'eligible': False,
                'reason': 'File not found',
                'threshold': threshold,
                'already_promoted': False,
            }

        # Already promoted?
        if file_rec.promotion_status in ('completed', 'in_progress'):
            return {
                'file_id': str(file_id),
                'eligible': False,
                'readiness_score': float(file_rec.qualification_score) if file_rec.qualification_score else None,
                'qualification_decision': file_rec.qualification_decision,
                'reason': f'File already {file_rec.promotion_status}',
                'threshold': threshold,
                'already_promoted': True,
                'promotion_status': file_rec.promotion_status,
            }

        # Get qualification score
        score = self.db.query(QualificationScore).filter(
            QualificationScore.file_id == str(file_id)
        ).first()

        if not score:
            return {
                'file_id': str(file_id),
                'eligible': False,
                'reason': 'No qualification score — run qualification first',
                'threshold': threshold,
                'already_promoted': False,
            }

        readiness = float(score.readiness_score) if score.readiness_score else 0
        decision = score.decision_override or score.decision

        overridden_ready = decision in ('READY_FOR_LOAD', 'READY_WITH_FIXES')
        eligible = (readiness >= threshold or overridden_ready) and decision != 'BLOCKED'
        reason = (
            f'Decision overridden to {decision} — eligible for promotion'
            if readiness < threshold and overridden_ready
            else f'Readiness {readiness:.1f}% meets {threshold}% threshold'
            if eligible
            else f'Readiness {readiness:.1f}% below {threshold}% threshold'
            if readiness < threshold
            else f'Decision is {decision} — blocked from promotion'
        )

        return {
            'file_id': str(file_id),
            'eligible': eligible,
            'readiness_score': readiness,
            'qualification_decision': decision,
            'reason': reason,
            'threshold': threshold,
            'already_promoted': False,
        }

    # ──────────────────────────────────────────────────────────────────────
    # Execute (user-approved)
    # ──────────────────────────────────────────────────────────────────────

    def promote_file(
        self,
        file_id: UUID,
        project_id: UUID,
        entity_name: str,
        table_name_override: Optional[str] = None,
        version: str = 'v1',
        promoted_by: str = 'admin',
    ) -> FilePromotion:
        """
        Execute file promotion — called after user approval.
        Creates source table in Client Data DB via SourceTableGenerationService.
        """
        start_time = time.time()

        # Get file info
        file_rec = self.db.query(FileCatalog).filter(
            FileCatalog.file_id == file_id,
            FileCatalog.is_deleted == False,
        ).first()
        if not file_rec:
            raise ValueError(f'File {file_id} not found')

        if file_rec.promotion_status == 'in_progress':
            raise ValueError('Promotion already in progress for this file')

        if file_rec.promotion_status == 'completed':
            raise ValueError('File already promoted')

        # Get qualification score
        score = self.db.query(QualificationScore).filter(
            QualificationScore.file_id == str(file_id)
        ).first()

        # Create promotion record
        promotion = FilePromotion(
            id=uuid4(),
            file_id=file_id,
            project_id=project_id,
            entity_type_id=file_rec.entity_type_id,
            qualification_score_id=UUID(str(score.id)) if score else None,
            readiness_score=score.readiness_score if score else None,
            qualification_decision=(score.decision_override or score.decision) if score else None,
            original_filename=file_rec.original_filename,
            file_size_bytes=file_rec.file_size_bytes,
            promotion_status='in_progress',
            promotion_trigger='manual',
            promoted_by=promoted_by,
        )
        self.db.add(promotion)

        # Update FileCatalog status
        file_rec.promotion_status = 'in_progress'
        self.db.commit()

        try:
            # Call existing SourceTableGenerationService
            from services.source_table_generation_service import SourceTableGenerationService
            from services.minio_service import MinIOService

            gen_svc = SourceTableGenerationService(
                platform_db=self.db,
                clientdata_db=self.clientdata_db,
                minio_service=MinIOService(),
            )

            result = gen_svc.generate_source_table_from_file(
                file_id=file_id,
                project_id=project_id,
                entity_name=entity_name,
                table_name_override=table_name_override,
                version=version,
                load_data=True,
                created_by=promoted_by,
                promotion_id=promotion.id,
                entity_type_id=file_rec.entity_type_id,
            )

            duration = int(time.time() - start_time)

            if result.get('success'):
                promotion.promotion_status = 'completed'
                promotion.source_table_id = UUID(result['source_table_id']) if result.get('source_table_id') else None
                promotion.source_table_name = result.get('table_name')
                promotion.schema_name = result.get('schema_name', 'public')
                promotion.row_count = result.get('row_count', 0)
                promotion.column_count = result.get('column_count', 0)
                promotion.promoted_at = datetime.now(timezone.utc)
                promotion.promotion_duration_secs = duration

                file_rec.promotion_status = 'completed'
                file_rec.promotion_source_table_name = result.get('table_name')
                file_rec.promoted_at = datetime.now(timezone.utc)
            else:
                promotion.promotion_status = 'failed'
                promotion.error_message = result.get('error_message', 'Unknown error')
                promotion.promotion_duration_secs = duration

                file_rec.promotion_status = 'failed'

            self.db.commit()
            self.db.refresh(promotion)

            logger.info(
                f"Promotion {promotion.promotion_status} for file {file_id}: "
                f"table={promotion.source_table_name}, rows={promotion.row_count}"
            )
            return promotion

        except Exception as e:
            duration = int(time.time() - start_time)
            try:
                self.db.rollback()
            except Exception:
                pass
            # Re-fetch records after rollback (session was reset)
            promotion = self.db.query(FilePromotion).filter(
                FilePromotion.file_id == file_id,
                FilePromotion.promotion_status == 'in_progress',
            ).first()
            file_rec = self.db.query(FileCatalog).filter(
                FileCatalog.file_id == file_id,
            ).first()
            if promotion:
                promotion.promotion_status = 'failed'
                promotion.error_message = str(e)
                promotion.promotion_duration_secs = duration
            if file_rec:
                file_rec.promotion_status = 'failed'
            self.db.commit()
            logger.error(f"Promotion failed for file {file_id}: {e}")
            raise

    # ──────────────────────────────────────────────────────────────────────
    # Execute on existing record (called by Celery task)
    # ──────────────────────────────────────────────────────────────────────

    def execute_promotion(
        self,
        promotion_id: UUID,
        entity_name: str,
        table_name_override: Optional[str] = None,
        version: str = 'v1',
        on_progress: Optional[Callable[[int, int], None]] = None,
    ) -> FilePromotion:
        """
        Execute source table generation for an existing FilePromotion record.
        Called by Celery task — the endpoint already created the record.
        """
        start_time = time.time()

        promotion = self.db.query(FilePromotion).filter(
            FilePromotion.id == promotion_id,
        ).first()
        if not promotion:
            raise ValueError(f'Promotion record {promotion_id} not found')

        file_rec = self.db.query(FileCatalog).filter(
            FileCatalog.file_id == promotion.file_id,
        ).first()
        if not file_rec:
            raise ValueError(f'File {promotion.file_id} not found')

        try:
            from services.source_table_generation_service import SourceTableGenerationService
            from services.minio_service import MinIOService

            gen_svc = SourceTableGenerationService(
                platform_db=self.db,
                clientdata_db=self.clientdata_db,
                minio_service=MinIOService(),
            )

            result = gen_svc.generate_source_table_from_file(
                file_id=promotion.file_id,
                project_id=promotion.project_id,
                entity_name=entity_name,
                table_name_override=table_name_override,
                version=version,
                load_data=True,
                created_by=promotion.promoted_by or 'admin',
                promotion_id=promotion.id,
                on_progress=on_progress,
                entity_type_id=file_rec.entity_type_id,
                batch_name=file_rec.batch_name,
            )

            duration = int(time.time() - start_time)

            if result.get('success'):
                promotion.promotion_status = 'completed'
                promotion.source_table_id = UUID(result['source_table_id']) if result.get('source_table_id') else None
                promotion.source_table_name = result.get('table_name')
                promotion.schema_name = result.get('schema_name', 'public')
                promotion.row_count = result.get('row_count', 0)
                promotion.column_count = result.get('column_count', 0)
                promotion.promoted_at = datetime.now(timezone.utc)
                promotion.promotion_duration_secs = duration

                file_rec.promotion_status = 'completed'
                file_rec.promotion_source_table_name = result.get('table_name')
                file_rec.promoted_at = datetime.now(timezone.utc)
            else:
                promotion.promotion_status = 'failed'
                promotion.error_message = result.get('error_message', 'Unknown error')
                promotion.promotion_duration_secs = duration
                file_rec.promotion_status = 'failed'

            self.db.commit()
            self.db.refresh(promotion)

            logger.info(
                f"Promotion {promotion.promotion_status} for file {promotion.file_id}: "
                f"table={promotion.source_table_name}, rows={promotion.row_count}"
            )
            return promotion

        except Exception as e:
            duration = int(time.time() - start_time)
            try:
                self.db.rollback()
            except Exception:
                pass
            # Re-fetch records after rollback
            promotion = self.db.query(FilePromotion).filter(
                FilePromotion.id == promotion_id,
            ).first()
            file_rec = self.db.query(FileCatalog).filter(
                FileCatalog.file_id == promotion.file_id if promotion else None,
            ).first()
            if promotion:
                promotion.promotion_status = 'failed'
                promotion.error_message = str(e)
                promotion.promotion_duration_secs = duration
            if file_rec:
                file_rec.promotion_status = 'failed'
            self.db.commit()
            logger.error(f"Promotion execution failed for {promotion_id}: {e}")
            raise

    # ──────────────────────────────────────────────────────────────────────
    # Status & Listing
    # ──────────────────────────────────────────────────────────────────────

    def get_promotion_status(self, file_id: UUID) -> Optional[FilePromotion]:
        """Get the latest promotion record for a file."""
        return (
            self.db.query(FilePromotion)
            .filter(FilePromotion.file_id == file_id)
            .order_by(FilePromotion.created_at.desc())
            .first()
        )

    def get_promotion(self, promotion_id: UUID) -> Optional[FilePromotion]:
        """Get a promotion by its ID."""
        return self.db.query(FilePromotion).filter(FilePromotion.id == promotion_id).first()

    def list_promotions(
        self,
        project_id: Optional[UUID] = None,
        status: Optional[str] = None,
        skip: int = 0,
        limit: int = 50,
    ) -> Dict[str, Any]:
        """List promotions with optional filters."""
        query = self.db.query(FilePromotion)

        if project_id:
            query = query.filter(FilePromotion.project_id == project_id)
        if status:
            query = query.filter(FilePromotion.promotion_status == status)

        total = query.count()
        items = (
            query
            .order_by(FilePromotion.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )
        return {'items': items, 'total': total, 'skip': skip, 'limit': limit}

    # ──────────────────────────────────────────────────────────────────────
    # Threshold
    # ──────────────────────────────────────────────────────────────────────

    def get_promotion_threshold(self) -> float:
        """Read threshold from system_settings. Default: 60.0"""
        try:
            from src.models.system_setting_models import SystemSetting
            setting = self.db.query(SystemSetting).filter(
                SystemSetting.setting_key == 'PROMOTION_THRESHOLD'
            ).first()
            if setting and setting.setting_value:
                return float(setting.setting_value)
        except Exception:
            pass
        return DEFAULT_PROMOTION_THRESHOLD

    def update_promotion_threshold(self, threshold: float, updated_by: str = None) -> float:
        """Update threshold in system_settings."""
        from src.models.system_setting_models import SystemSetting
        setting = self.db.query(SystemSetting).filter(
            SystemSetting.setting_key == 'PROMOTION_THRESHOLD'
        ).first()
        if setting:
            setting.setting_value = str(threshold)
            setting.updated_at = datetime.now(timezone.utc)
            setting.updated_by = updated_by
            self.db.commit()
            return threshold
        raise ValueError('PROMOTION_THRESHOLD setting not found')
