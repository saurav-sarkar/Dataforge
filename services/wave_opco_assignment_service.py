"""
Wave-OpCo Assignment Service
Business logic for assigning Operating Companies to Waves.
"""

from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func, and_
from fastapi import HTTPException, status

from src.models.wave_opco_assignment import WaveOpCoAssignment
from src.models.platform_models import Wave, Batch
from src.models.organization_models import OperatingCompany
from schemas.wave_opco_assignment import (
    WaveOpCoAssignmentCreate,
    WaveOpCoAssignmentUpdate,
    WaveOpCoAssignmentResponse,
    AvailableOpCoResponse,
)


class WaveOpCoAssignmentService:
    """Service for managing Wave-OpCo assignments."""

    @staticmethod
    def _validate_wave_exists(db: Session, wave_id: str) -> Wave:
        """Validate wave exists and return it."""
        wave = db.query(Wave).filter(Wave.id == wave_id).first()
        if not wave:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Wave '{wave_id}' not found"
            )
        return wave

    @staticmethod
    def _validate_opco_belongs_to_project(db: Session, opco_id: str, project_id: str) -> OperatingCompany:
        """Validate OpCo exists and belongs to the same project as the wave."""
        opco = db.query(OperatingCompany).filter(
            OperatingCompany.id == opco_id,
            OperatingCompany.project_id == project_id
        ).first()
        if not opco:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Operating Company '{opco_id}' not found or does not belong to the wave's project"
            )
        return opco

    @staticmethod
    def _enrich_response(assignment: WaveOpCoAssignment) -> dict:
        """Enrich assignment with OpCo details for response."""
        data = {
            "id": assignment.id,
            "wave_id": assignment.wave_id,
            "operating_company_id": assignment.operating_company_id,
            "is_active": assignment.is_active,
            "assigned_by": assignment.assigned_by,
            "notes": assignment.notes,
            "created_at": assignment.created_at,
            "updated_at": assignment.updated_at,
            "opco_code": None,
            "opco_name": None,
            "country": None,
            "region": None,
        }
        if assignment.operating_company:
            data["opco_code"] = assignment.operating_company.opco_code
            data["opco_name"] = assignment.operating_company.opco_name
            data["country"] = assignment.operating_company.country
            data["region"] = assignment.operating_company.region
        return data

    # ─── CRUD Operations ───────────────────────────────────────────────────────

    @staticmethod
    def list_wave_opcos(
        db: Session,
        wave_id: str,
        active_only: bool = False,
        skip: int = 0,
        limit: int = 100,
    ) -> dict:
        """List all OpCos assigned to a wave."""
        # Validate wave exists
        WaveOpCoAssignmentService._validate_wave_exists(db, wave_id)

        query = db.query(WaveOpCoAssignment).filter(
            WaveOpCoAssignment.wave_id == wave_id
        )
        if active_only:
            query = query.filter(WaveOpCoAssignment.is_active == True)

        total = query.count()
        assignments = query.offset(skip).limit(limit).all()

        items = [WaveOpCoAssignmentService._enrich_response(a) for a in assignments]
        return {"total": total, "items": items}

    @staticmethod
    def assign_opco(
        db: Session,
        wave_id: str,
        data: WaveOpCoAssignmentCreate,
        user_id: Optional[str] = None,
    ) -> WaveOpCoAssignment:
        """Assign an OpCo to a wave."""
        wave = WaveOpCoAssignmentService._validate_wave_exists(db, wave_id)

        # Validate OpCo belongs to same project
        WaveOpCoAssignmentService._validate_opco_belongs_to_project(
            db, data.operating_company_id, wave.project_id
        )

        # Check for existing assignment
        existing = db.query(WaveOpCoAssignment).filter(
            WaveOpCoAssignment.wave_id == wave_id,
            WaveOpCoAssignment.operating_company_id == data.operating_company_id
        ).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"OpCo '{data.operating_company_id}' is already assigned to wave '{wave_id}'"
            )

        assignment = WaveOpCoAssignment(
            wave_id=wave_id,
            operating_company_id=data.operating_company_id,
            is_active=data.is_active if data.is_active is not None else True,
            assigned_by=user_id,
            notes=data.notes,
        )
        db.add(assignment)
        db.commit()
        db.refresh(assignment)
        return assignment

    @staticmethod
    def bulk_assign_opcos(
        db: Session,
        wave_id: str,
        opco_ids: List[str],
        notes: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> List[WaveOpCoAssignment]:
        """Bulk assign multiple OpCos to a wave."""
        wave = WaveOpCoAssignmentService._validate_wave_exists(db, wave_id)

        # Get existing assignments to skip duplicates
        existing_opco_ids = set(
            row[0] for row in db.query(WaveOpCoAssignment.operating_company_id).filter(
                WaveOpCoAssignment.wave_id == wave_id
            ).all()
        )

        assignments = []
        skipped = []
        for opco_id in opco_ids:
            if opco_id in existing_opco_ids:
                skipped.append(opco_id)
                continue

            # Validate each OpCo
            WaveOpCoAssignmentService._validate_opco_belongs_to_project(
                db, opco_id, wave.project_id
            )

            assignment = WaveOpCoAssignment(
                wave_id=wave_id,
                operating_company_id=opco_id,
                is_active=True,
                assigned_by=user_id,
                notes=notes,
            )
            db.add(assignment)
            assignments.append(assignment)

        if assignments:
            db.commit()
            for a in assignments:
                db.refresh(a)

        return assignments

    @staticmethod
    def update_assignment(
        db: Session,
        wave_id: str,
        opco_id: str,
        data: WaveOpCoAssignmentUpdate,
    ) -> WaveOpCoAssignment:
        """Update a wave-opco assignment (toggle active, update notes)."""
        assignment = db.query(WaveOpCoAssignment).filter(
            WaveOpCoAssignment.wave_id == wave_id,
            WaveOpCoAssignment.operating_company_id == opco_id
        ).first()
        if not assignment:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No assignment found for OpCo '{opco_id}' in wave '{wave_id}'"
            )

        update_data = data.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(assignment, key, value)

        db.commit()
        db.refresh(assignment)
        return assignment

    @staticmethod
    def remove_opco(db: Session, wave_id: str, opco_id: str) -> dict:
        """Remove an OpCo from a wave. Blocks if batches exist."""
        assignment = db.query(WaveOpCoAssignment).filter(
            WaveOpCoAssignment.wave_id == wave_id,
            WaveOpCoAssignment.operating_company_id == opco_id
        ).first()
        if not assignment:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No assignment found for OpCo '{opco_id}' in wave '{wave_id}'"
            )

        # Guard: check for batches using this wave+opco combination
        batch_count = db.query(func.count(Batch.id)).filter(
            Batch.wave_id == wave_id,
            Batch.operating_company_id == opco_id
        ).scalar()
        if batch_count > 0:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    f"Cannot remove OpCo '{opco_id}' from wave '{wave_id}': "
                    f"{batch_count} batch(es) exist. Deactivate instead or reassign batches first."
                )
            )

        db.delete(assignment)
        db.commit()
        return {"detail": f"OpCo '{opco_id}' removed from wave '{wave_id}'"}

    @staticmethod
    def list_available_opcos(db: Session, wave_id: str) -> List[dict]:
        """List project OpCos not yet assigned to this wave."""
        wave = WaveOpCoAssignmentService._validate_wave_exists(db, wave_id)

        # Get already assigned OpCo IDs
        assigned_ids = set(
            row[0] for row in db.query(WaveOpCoAssignment.operating_company_id).filter(
                WaveOpCoAssignment.wave_id == wave_id
            ).all()
        )

        # Get all project OpCos not in assigned set
        query = db.query(OperatingCompany).filter(
            OperatingCompany.project_id == wave.project_id,
            OperatingCompany.is_active == True
        )
        if assigned_ids:
            query = query.filter(~OperatingCompany.id.in_(assigned_ids))

        opcos = query.all()
        return [
            {
                "id": o.id,
                "opco_code": o.opco_code,
                "opco_name": o.opco_name,
                "short_name": o.short_name,
                "country": o.country,
                "region": o.region,
                "is_active": o.is_active,
            }
            for o in opcos
        ]
