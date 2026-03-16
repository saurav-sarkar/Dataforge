"""
Wave-Entity Assignment Service
Business logic for assigning Entity Types to Waves.
"""

from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, or_
from fastapi import HTTPException, status

from src.models.wave_entity_assignment import WaveEntityAssignment
from src.models.wave_opco_assignment import WaveOpCoAssignment
from src.models.platform_models import Wave, Batch
from src.models.organization_models import EntityType, OperatingCompany, ERPModule
from schemas.wave_entity_assignment import (
    WaveEntityAssignmentCreate,
    WaveEntityAssignmentUpdate,
    WaveEntityAssignmentResponse,
    AvailableEntityTypeResponse,
    WaveEntityTreeNode,
    WaveScopeSummary,
)


class WaveEntityAssignmentService:
    """Service for managing Wave-Entity assignments."""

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
    def _validate_entity_type(db: Session, entity_type_id: str) -> EntityType:
        """Validate entity type exists and is active."""
        entity = db.query(EntityType).filter(EntityType.id == entity_type_id).first()
        if not entity:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Entity type '{entity_type_id}' not found"
            )
        if not entity.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Entity type '{entity.entity_code}' is inactive and cannot be assigned"
            )
        return entity

    @staticmethod
    def _enrich_response(assignment: WaveEntityAssignment) -> dict:
        """Enrich assignment with entity type and opco details."""
        data = {
            "id": assignment.id,
            "wave_id": assignment.wave_id,
            "entity_type_id": assignment.entity_type_id,
            "operating_company_id": assignment.operating_company_id,
            "status": assignment.status,
            "priority": assignment.priority,
            "scope_notes": assignment.scope_notes,
            "target_record_count": assignment.target_record_count,
            "assigned_by": assignment.assigned_by,
            "assigned_at": assignment.assigned_at,
            "created_at": assignment.created_at,
            "updated_at": assignment.updated_at,
            # Entity type fields
            "entity_code": None,
            "entity_name": None,
            "domain": None,
            "category": None,
            "level": None,
            "parent_entity_type_id": None,
            # ERP module fields
            "erp_module_id": None,
            "erp_module_name": None,
            # OpCo fields
            "opco_code": None,
            "opco_name": None,
        }
        if assignment.entity_type:
            data["entity_code"] = assignment.entity_type.entity_code
            data["entity_name"] = assignment.entity_type.entity_name
            data["domain"] = assignment.entity_type.domain
            data["category"] = assignment.entity_type.category
            data["level"] = assignment.entity_type.level
            data["parent_entity_type_id"] = assignment.entity_type.parent_entity_type_id
            data["erp_module_id"] = assignment.entity_type.erp_module_id
            if assignment.entity_type.erp_module:
                data["erp_module_name"] = assignment.entity_type.erp_module.module_name
        if assignment.operating_company:
            data["opco_code"] = assignment.operating_company.opco_code
            data["opco_name"] = assignment.operating_company.opco_name
        return data

    # ─── CRUD Operations ───────────────────────────────────────────────────────

    @staticmethod
    def list_wave_entities(
        db: Session,
        wave_id: str,
        status_filter: Optional[str] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> dict:
        """List all entity types assigned to a wave."""
        WaveEntityAssignmentService._validate_wave_exists(db, wave_id)

        query = db.query(WaveEntityAssignment).filter(
            WaveEntityAssignment.wave_id == wave_id
        )
        if status_filter:
            query = query.filter(WaveEntityAssignment.status == status_filter)

        query = query.order_by(WaveEntityAssignment.priority.asc())
        total = query.count()
        assignments = query.offset(skip).limit(limit).all()

        items = [WaveEntityAssignmentService._enrich_response(a) for a in assignments]
        return {"total": total, "items": items}

    @staticmethod
    def assign_entity(
        db: Session,
        wave_id: str,
        data: WaveEntityAssignmentCreate,
        user_id: Optional[str] = None,
    ) -> WaveEntityAssignment:
        """Assign an entity type to a wave."""
        wave = WaveEntityAssignmentService._validate_wave_exists(db, wave_id)
        entity = WaveEntityAssignmentService._validate_entity_type(db, data.entity_type_id)

        # If OpCo scoped, validate OpCo is assigned to this wave
        if data.operating_company_id:
            opco_assigned = db.query(WaveOpCoAssignment).filter(
                WaveOpCoAssignment.wave_id == wave_id,
                WaveOpCoAssignment.operating_company_id == data.operating_company_id,
                WaveOpCoAssignment.is_active == True
            ).first()
            if not opco_assigned:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=(
                        f"OpCo '{data.operating_company_id}' is not assigned to wave '{wave_id}'. "
                        f"Assign the OpCo to the wave first."
                    )
                )

        # Check for existing assignment
        existing = db.query(WaveEntityAssignment).filter(
            WaveEntityAssignment.wave_id == wave_id,
            WaveEntityAssignment.entity_type_id == data.entity_type_id,
            WaveEntityAssignment.operating_company_id == data.operating_company_id
        ).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Entity '{entity.entity_code}' is already assigned to wave '{wave_id}'"
            )

        assignment = WaveEntityAssignment(
            wave_id=wave_id,
            entity_type_id=data.entity_type_id,
            operating_company_id=data.operating_company_id,
            status=data.status or "active",
            priority=data.priority or 0,
            scope_notes=data.scope_notes,
            target_record_count=data.target_record_count,
            assigned_by=user_id,
        )
        db.add(assignment)
        db.commit()
        db.refresh(assignment)

        # Auto-generate standard tasks for the assigned entity
        try:
            from services.governance_auto_generation import GovernanceAutoGenerator
            GovernanceAutoGenerator(db).auto_tasks_from_wave_assignment(
                wave_id=assignment.wave_id,
                entity_type_id=assignment.entity_type_id,
                created_by=user_id or "system",
            )
        except Exception:
            import logging
            logging.getLogger(__name__).error(
                f"Auto-task generation failed for wave entity assignment "
                f"wave={wave_id}, entity={data.entity_type_id}",
                exc_info=True,
            )

        return assignment

    @staticmethod
    def bulk_assign_entities(
        db: Session,
        wave_id: str,
        entity_type_ids: List[str],
        operating_company_id: Optional[str] = None,
        scope_notes: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> List[WaveEntityAssignment]:
        """Bulk assign multiple entity types to a wave."""
        wave = WaveEntityAssignmentService._validate_wave_exists(db, wave_id)

        # Get existing assignments to skip duplicates
        existing_entity_ids = set(
            row[0] for row in db.query(WaveEntityAssignment.entity_type_id).filter(
                WaveEntityAssignment.wave_id == wave_id,
                WaveEntityAssignment.operating_company_id == operating_company_id
            ).all()
        )

        assignments = []
        priority = 0
        for entity_type_id in entity_type_ids:
            if entity_type_id in existing_entity_ids:
                continue

            # Validate each entity
            WaveEntityAssignmentService._validate_entity_type(db, entity_type_id)

            assignment = WaveEntityAssignment(
                wave_id=wave_id,
                entity_type_id=entity_type_id,
                operating_company_id=operating_company_id,
                status="active",
                priority=priority,
                scope_notes=scope_notes,
                assigned_by=user_id,
            )
            db.add(assignment)
            assignments.append(assignment)
            priority += 10  # Increment priority by 10 for ordering flexibility

        if assignments:
            db.commit()
            for a in assignments:
                db.refresh(a)

        return assignments

    @staticmethod
    def update_assignment(
        db: Session,
        wave_id: str,
        entity_type_id: str,
        data: WaveEntityAssignmentUpdate,
    ) -> WaveEntityAssignment:
        """Update a wave-entity assignment."""
        assignment = db.query(WaveEntityAssignment).filter(
            WaveEntityAssignment.wave_id == wave_id,
            WaveEntityAssignment.entity_type_id == entity_type_id
        ).first()
        if not assignment:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No assignment found for entity '{entity_type_id}' in wave '{wave_id}'"
            )

        # Validate status value if provided
        valid_statuses = {"active", "inactive", "completed"}
        if data.status and data.status not in valid_statuses:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid status '{data.status}'. Must be one of: {valid_statuses}"
            )

        update_data = data.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(assignment, key, value)

        db.commit()
        db.refresh(assignment)
        return assignment

    @staticmethod
    def remove_entity(db: Session, wave_id: str, entity_type_id: str) -> dict:
        """Remove an entity from a wave. Blocks if batches exist."""
        assignment = db.query(WaveEntityAssignment).filter(
            WaveEntityAssignment.wave_id == wave_id,
            WaveEntityAssignment.entity_type_id == entity_type_id
        ).first()
        if not assignment:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No assignment found for entity '{entity_type_id}' in wave '{wave_id}'"
            )

        # Guard: check for batches using this wave+entity combination
        batch_count = db.query(func.count(Batch.id)).filter(
            Batch.wave_id == wave_id,
            Batch.entity_type_id == entity_type_id
        ).scalar()
        if batch_count > 0:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    f"Cannot remove entity '{entity_type_id}' from wave '{wave_id}': "
                    f"{batch_count} batch(es) exist. Set status to 'inactive' or reassign batches first."
                )
            )

        db.delete(assignment)
        db.commit()
        return {"detail": f"Entity '{entity_type_id}' removed from wave '{wave_id}'"}

    # ─── Query Operations ──────────────────────────────────────────────────────

    @staticmethod
    def list_available_entities(
        db: Session,
        wave_id: str,
        erp_system_ids: Optional[List[str]] = None
    ) -> List[dict]:
        """List global entity types not yet assigned to this wave."""
        WaveEntityAssignmentService._validate_wave_exists(db, wave_id)

        # Get already assigned entity IDs (where opco_id is NULL = global assignment)
        assigned_ids = set(
            row[0] for row in db.query(WaveEntityAssignment.entity_type_id).filter(
                WaveEntityAssignment.wave_id == wave_id,
                WaveEntityAssignment.operating_company_id.is_(None)
            ).all()
        )

        # Get all active entity types not in assigned set
        query = db.query(EntityType).filter(EntityType.is_active == True)
        if assigned_ids:
            query = query.filter(~EntityType.id.in_(assigned_ids))

        # Filter by ERP systems (join through erp_modules)
        if erp_system_ids:
            query = query.join(ERPModule, EntityType.erp_module_id == ERPModule.id).filter(
                ERPModule.erp_system_id.in_(erp_system_ids)
            )

        entities = query.order_by(EntityType.domain, EntityType.level, EntityType.entity_code).all()
        return [
            {
                "id": e.id,
                "entity_code": e.entity_code,
                "entity_name": e.entity_name,
                "domain": e.domain,
                "category": e.category,
                "level": e.level,
                "is_standalone": e.is_standalone,
                "parent_entity_type_id": e.parent_entity_type_id,
                "erp_module_id": e.erp_module_id,
                "description": e.description,
            }
            for e in entities
        ]

    @staticmethod
    def get_wave_entity_tree(db: Session, wave_id: str) -> List[dict]:
        """
        Build hierarchical tree of assigned entities with sub-entities.
        Parent entities are at the top level; their sub-entities auto-appear
        as children even if not explicitly assigned.
        """
        WaveEntityAssignmentService._validate_wave_exists(db, wave_id)

        # Get all assignments for this wave
        assignments = db.query(WaveEntityAssignment).filter(
            WaveEntityAssignment.wave_id == wave_id
        ).all()

        # Get assigned entity IDs
        assigned_entity_ids = {a.entity_type_id for a in assignments}
        assignment_map = {a.entity_type_id: a for a in assignments}

        # Get all entity types that are assigned or are children of assigned parents
        all_relevant_ids = set(assigned_entity_ids)

        # Find children of assigned parents
        if assigned_entity_ids:
            children = db.query(EntityType).filter(
                EntityType.parent_entity_type_id.in_(assigned_entity_ids),
                EntityType.is_active == True
            ).all()
            for child in children:
                all_relevant_ids.add(child.id)

        # Get all relevant entity types
        entities = db.query(EntityType).filter(
            EntityType.id.in_(all_relevant_ids)
        ).order_by(EntityType.level, EntityType.entity_code).all()

        entity_map = {e.id: e for e in entities}

        # Build tree
        tree = []
        for entity in entities:
            if entity.level == 1 or entity.parent_entity_type_id not in entity_map:
                # Top-level entity
                assignment = assignment_map.get(entity.id)
                node = {
                    "id": entity.id,
                    "entity_code": entity.entity_code,
                    "entity_name": entity.entity_name,
                    "domain": entity.domain,
                    "category": entity.category,
                    "level": entity.level,
                    "assignment_id": assignment.id if assignment else None,
                    "assignment_status": assignment.status if assignment else None,
                    "priority": assignment.priority if assignment else None,
                    "scope_notes": assignment.scope_notes if assignment else None,
                    "target_record_count": assignment.target_record_count if assignment else None,
                    "children": [],
                }
                # Add children
                for child_entity in entities:
                    if child_entity.parent_entity_type_id == entity.id:
                        child_assignment = assignment_map.get(child_entity.id)
                        node["children"].append({
                            "id": child_entity.id,
                            "entity_code": child_entity.entity_code,
                            "entity_name": child_entity.entity_name,
                            "domain": child_entity.domain,
                            "category": child_entity.category,
                            "level": child_entity.level,
                            "assignment_id": child_assignment.id if child_assignment else None,
                            "assignment_status": child_assignment.status if child_assignment else "auto-included",
                            "priority": child_assignment.priority if child_assignment else None,
                            "scope_notes": child_assignment.scope_notes if child_assignment else None,
                            "target_record_count": child_assignment.target_record_count if child_assignment else None,
                            "children": [],
                        })
                tree.append(node)

        return tree

    @staticmethod
    def get_wave_scope_summary(db: Session, wave_id: str) -> dict:
        """Get full scope summary for a wave: OpCo counts, entity counts, batch counts."""
        wave = WaveEntityAssignmentService._validate_wave_exists(db, wave_id)

        # OpCo count
        opco_count = db.query(func.count(WaveOpCoAssignment.id)).filter(
            WaveOpCoAssignment.wave_id == wave_id,
            WaveOpCoAssignment.is_active == True
        ).scalar() or 0

        # Assigned entity count (directly assigned)
        assigned_entities = db.query(WaveEntityAssignment).filter(
            WaveEntityAssignment.wave_id == wave_id,
            WaveEntityAssignment.status == "active"
        ).all()
        entity_count = len(assigned_entities)

        # Sub-entity count (children of assigned parents)
        assigned_entity_ids = [a.entity_type_id for a in assigned_entities]
        sub_entity_count = 0
        if assigned_entity_ids:
            sub_entity_count = db.query(func.count(EntityType.id)).filter(
                EntityType.parent_entity_type_id.in_(assigned_entity_ids),
                EntityType.is_active == True
            ).scalar() or 0

        # Batch count for this wave
        batch_count = db.query(func.count(Batch.id)).filter(
            Batch.wave_id == wave_id
        ).scalar() or 0

        # File and record counts via batches
        batch_stats = db.query(
            func.sum(Batch.file_count),
            func.sum(Batch.total_record_count)
        ).filter(Batch.wave_id == wave_id).first()

        return {
            "wave_id": wave_id,
            "wave_code": wave.wave_code,
            "wave_name": wave.wave_name,
            "opco_count": opco_count,
            "entity_count": entity_count,
            "sub_entity_count": sub_entity_count,
            "batch_count": batch_count,
            "file_count": batch_stats[0] or 0 if batch_stats else 0,
            "total_record_count": batch_stats[1] or 0 if batch_stats else 0,
        }
