"""
Project Service
Business logic for project management.

UPDATED: Added project cancellation governance with auto-decision creation,
24-hour cooling-off period, and notification integration.
"""

from typing import List, Optional
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import func, select
from fastapi import HTTPException, status

from src.models.platform_models import Project, ProjectERPSystem, ProjectStatus, Wave
from src.models.organization_models import ERPSystem
from src.models.dataset_models import Dataset
from schemas.project import ProjectCreate, ProjectUpdate, ProjectERPSystemCreate, ProjectERPSystemResponse


# Cancellable statuses - only these can transition to 'cancelled'
CANCELLABLE_STATUSES = {'draft', 'active', 'on_hold'}

# Cooling-off period before deletion is allowed
DELETION_COOLOFF_HOURS = 24


class ProjectService:
    """Service for managing projects."""
    
    @staticmethod
    def create_project(db: Session, project: ProjectCreate, user_id: str) -> Project:
        """
        Create a new project.
        
        Args:
            db: Database session
            project: Project creation data
            user_id: ID of user creating the project
            
        Returns:
            Created project
            
        Raises:
            HTTPException: If project code already exists
        """
        # Check if project code already exists
        existing = db.query(Project).filter(
            Project.project_code == project.project_code
        ).first()
        
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Project with code '{project.project_code}' already exists"
            )
        
        # Create project
        db_project = Project(
            **project.model_dump(exclude_unset=True),
            created_by=user_id,
            updated_by=user_id
        )
        
        db.add(db_project)
        db.commit()
        db.refresh(db_project)

        # Resolve UUID to username for notification recipients
        from services.notification_helpers import notify_project_created, resolve_username
        username = resolve_username(db, user_id)
        notify_project_created(db, db_project, user_id=username)

        return db_project
    
    @staticmethod
    def get_project(db: Session, project_id: str) -> Optional[Project]:
        """
        Get project by ID.
        
        Args:
            db: Database session
            project_id: Project ID
            
        Returns:
            Project or None if not found
        """
        return db.query(Project).filter(Project.id == project_id).first()
    
    @staticmethod
    def get_project_or_404(db: Session, project_id: str) -> Project:
        """
        Get project by ID or raise 404.
        
        Args:
            db: Database session
            project_id: Project ID
            
        Returns:
            Project
            
        Raises:
            HTTPException: 404 if project not found
        """
        project = ProjectService.get_project(db, project_id)
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Project with ID '{project_id}' not found"
            )
        return project
    
    @staticmethod
    def get_project_by_code(db: Session, project_code: str) -> Optional[Project]:
        """
        Get project by code.
        
        Args:
            db: Database session
            project_code: Project code
            
        Returns:
            Project or None if not found
        """
        return db.query(Project).filter(Project.project_code == project_code).first()
    
    @staticmethod
    def list_projects(
        db: Session,
        skip: int = 0,
        limit: int = 100,
        status_filter: Optional[str] = None,
        client_name: Optional[str] = None
    ) -> tuple[List[Project], int]:
        """
        List projects with optional filtering.
        
        Args:
            db: Database session
            skip: Number of records to skip
            limit: Maximum number of records to return
            status_filter: Filter by status
            client_name: Filter by client name (partial match)
            
        Returns:
            Tuple of (projects list, total count)
        """
        query = db.query(Project)
        
        # Apply filters
        if status_filter:
            query = query.filter(Project.status == status_filter)
        
        if client_name:
            query = query.filter(Project.client_name.ilike(f"%{client_name}%"))
        
        # Get total count
        total = query.count()
        
        # Get paginated results
        projects = query.order_by(Project.created_at.desc()).offset(skip).limit(limit).all()
        
        return projects, total
    
    @staticmethod
    def update_project(
        db: Session,
        project_id: str,
        project_update: ProjectUpdate,
        user_id: str
    ) -> Project:
        """
        Update an existing project.
        
        Args:
            db: Database session
            project_id: Project ID
            project_update: Update data
            user_id: ID of user updating the project
            
        Returns:
            Updated project
            
        Raises:
            HTTPException: 404 if project not found
        """
        project = ProjectService.get_project_or_404(db, project_id)
        
        # Update fields
        update_data = project_update.model_dump(exclude_unset=True, exclude_none=True)
        for field, value in update_data.items():
            setattr(project, field, value)
        
        project.updated_by = user_id

        db.commit()
        db.refresh(project)

        from services.notification_helpers import notify_project_updated, resolve_username
        username = resolve_username(db, user_id)
        notify_project_updated(db, project, user_id=username, changed_fields=list(update_data.keys()))

        return project

    # ========================================================================
    # Project Cancellation Governance (NEW)
    # ========================================================================
    
    @staticmethod
    def cancel_project(
        db: Session,
        project_id: str,
        reason: str,
        cancelled_by: str,
    ) -> dict:
        """
        Cancel a project and trigger governance workflow.
        
        Orchestrates:
        1. Validate current status allows cancellation
        2. Set status='cancelled', cancelled_at=now(), cancelled_by=user
        3. Auto-create a PROJECT_DELETION decision for Super User
        4. Create in-app notification
        5. Return ProjectCancelResponse data
        
        Args:
            db: Database session
            project_id: Project ID
            reason: Cancellation reason
            cancelled_by: User performing cancellation
            
        Returns:
            Dict with cancellation details
            
        Raises:
            HTTPException: 400 if project not in cancellable state, 404 if not found
        """
        project = ProjectService.get_project_or_404(db, project_id)
        
        # Get current status as string
        current_status = project.status
        if hasattr(current_status, 'value'):
            current_status = current_status.value
        
        # Validate status transition
        if current_status not in CANCELLABLE_STATUSES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "message": f"Cannot cancel project in status '{current_status}'. Only projects in {list(CANCELLABLE_STATUSES)} can be cancelled.",
                    "error_code": "INVALID_STATUS_TRANSITION",
                    "current_status": current_status,
                    "allowed_statuses": list(CANCELLABLE_STATUSES),
                }
            )
        
        now = datetime.utcnow()
        delete_eligible_at = now + timedelta(hours=DELETION_COOLOFF_HOURS)
        
        # Update project
        project.status = 'cancelled'
        project.cancelled_at = now
        project.cancelled_by = cancelled_by
        project.cancellation_reason = reason
        project.updated_by = cancelled_by
        
        db.flush()  # Flush to get project state updated before creating decision
        
        # Auto-create Decision for PROJECT_DELETION
        decision_id = None
        try:
            from services.decision_service import DecisionService
            decision_service = DecisionService(db)
            
            decision = decision_service.create_decision(
                project_id=str(project.id),
                title=f"Delete Project: {project.project_name} ({project.project_code})",
                description=(
                    f"Project '{project.project_name}' has been cancelled. "
                    f"Deletion eligible after {delete_eligible_at.isoformat()}. "
                    f"Review and approve to permanently delete all project data."
                ),
                decision_type="PROJECT_DELETION",
                proposed_by=cancelled_by,
                impact="high",
                metadata={
                    "cancelled_at": now.isoformat(),
                    "cancelled_by": cancelled_by,
                    "delete_eligible_at": delete_eligible_at.isoformat(),
                    "cancellation_reason": reason,
                },
            )
            decision_id = str(decision.id)
        except Exception as e:
            # Log but don't fail the cancellation if decision creation fails
            import logging
            logging.getLogger(__name__).warning(
                f"Failed to create deletion decision for project {project_id}: {e}"
            )
        
        # Create notification
        notification_sent = False
        try:
            from services.notification_service import NotificationService
            NotificationService.create_notification(
                db=db,
                notification_type="in_app",
                event_type="PROJECT_CANCELLED",
                subject=f"Project Cancelled: {project.project_name}",
                message=(
                    f"Project '{project.project_name}' ({project.project_code}) "
                    f"has been cancelled by {cancelled_by}. "
                    f"Reason: {reason}. "
                    f"A deletion decision has been created for Super User approval."
                ),
                priority="high",
                icon="warning",
                action_url=f"/governance?tab=decisions",
                project_id=str(project.id),
                recipients={"to": ["super_user"]},
                created_by=cancelled_by,
            )
            notification_sent = True
        except Exception as e:
            import logging
            logging.getLogger(__name__).warning(
                f"Failed to create cancellation notification for project {project_id}: {e}"
            )
        
        db.commit()
        db.refresh(project)
        
        return {
            "project_id": str(project.id),
            "project_name": project.project_name,
            "project_code": project.project_code,
            "cancelled_at": now,
            "cancelled_by": cancelled_by,
            "cancellation_reason": reason,
            "decision_id": decision_id,
            "notification_sent": notification_sent,
            "delete_eligible_at": delete_eligible_at,
            "message": "Project cancelled successfully. A deletion decision has been created for Super User approval.",
        }
    
    @staticmethod
    def can_delete_project(db: Session, project_id: str) -> dict:
        """
        Check if a cancelled project can be deleted.
        
        Validates:
        1. Project status is 'cancelled'
        2. 24-hour cooling-off period has passed
        3. Associated deletion decision is approved
        
        Args:
            db: Database session
            project_id: Project ID
            
        Returns:
            Dict with eligibility details
        """
        project = ProjectService.get_project_or_404(db, project_id)
        
        reasons = []
        can_delete = True
        
        # Check status
        current_status = project.status
        if hasattr(current_status, 'value'):
            current_status = current_status.value
        
        if current_status != 'cancelled':
            can_delete = False
            reasons.append(f"Project status is '{current_status}', must be 'cancelled'")
        
        # Check cooling-off period
        now = datetime.utcnow()
        delete_eligible_at = None
        time_remaining_seconds = None
        
        if project.cancelled_at:
            delete_eligible_at = project.cancelled_at + timedelta(hours=DELETION_COOLOFF_HOURS)
            if now < delete_eligible_at:
                can_delete = False
                time_remaining_seconds = int((delete_eligible_at - now).total_seconds())
                reasons.append(
                    f"Cooling-off period not yet elapsed. "
                    f"Deletion eligible at {delete_eligible_at.isoformat()}, "
                    f"{time_remaining_seconds} seconds remaining."
                )
        else:
            can_delete = False
            reasons.append("Project has no cancelled_at timestamp")
        
        # Check associated decision
        decision_id = None
        decision_status = None
        try:
            from src.models.governance_models import Decision
            decision = db.query(Decision).filter(
                Decision.project_id == project_id,
                Decision.decision_type == "PROJECT_DELETION",
            ).order_by(Decision.created_at.desc()).first()
            
            if decision:
                decision_id = str(decision.id)
                decision_status = decision.status
                if hasattr(decision_status, 'value'):
                    decision_status = decision_status.value
                
                if decision_status != 'approved':
                    can_delete = False
                    reasons.append(
                        f"Deletion decision is '{decision_status}', must be 'approved'"
                    )
            else:
                can_delete = False
                reasons.append("No PROJECT_DELETION decision found for this project")
        except Exception as e:
            import logging
            logging.getLogger(__name__).warning(
                f"Error checking deletion decision for project {project_id}: {e}"
            )
            can_delete = False
            reasons.append("Unable to verify deletion decision status")
        
        return {
            "project_id": str(project.id),
            "can_delete": can_delete,
            "cancelled_at": project.cancelled_at,
            "delete_eligible_at": delete_eligible_at,
            "time_remaining_seconds": time_remaining_seconds,
            "decision_status": decision_status,
            "decision_id": decision_id,
            "reasons": reasons,
        }
    
    @staticmethod
    def delete_project(db: Session, project_id: str) -> bool:
        """
        Delete a project and all its associated data (cascading delete).
        
        SECURITY: Only projects with status 'cancelled' can be deleted.
        This enforces the governance workflow:
          1. PM changes project status to 'cancelled'
          2. Decision created in Issues & Decisions module
          3. Decision approved by Super User
          4. 24-hour cooling-off period passes (enforced in can_delete_project)
          5. Super User executes deletion
        
        Args:
            db: Database session
            project_id: Project ID
            
        Returns:
            True if deleted successfully
            
        Raises:
            HTTPException: 404 if not found, 409 if not cancelled,
                          403 if cooling-off or decision not approved
        """
        from src.models.organization_models import OperatingCompany, Wave
        from src.models.dataset_models import Dataset
        from src.models.job_models import Job
        
        # Get the project
        project = db.query(Project).filter(Project.id == project_id).first()
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Project with ID '{project_id}' not found"
            )
        
        # ── SECURITY: Only cancelled projects can be deleted ──
        project_status = project.status
        if hasattr(project_status, 'value'):
            project_status = project_status.value
        
        if project_status != 'cancelled':
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "message": (
                        f"Only cancelled projects can be deleted. "
                        f"Current status: '{project_status}'. "
                        f"Change the project status to 'cancelled' first, then create "
                        f"and approve a deletion decision in Issues & Decisions."
                    ),
                    "error_code": "PROJECT_NOT_CANCELLED",
                    "current_status": project_status
                }
            )
        
        # ── GOVERNANCE: Check cooling-off period and decision status ──
        eligibility = ProjectService.can_delete_project(db, project_id)
        if not eligibility["can_delete"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "message": "Project deletion is not yet permitted.",
                    "error_code": "DELETION_NOT_ELIGIBLE",
                    "reasons": eligibility["reasons"],
                    "delete_eligible_at": eligibility["delete_eligible_at"].isoformat() if eligibility["delete_eligible_at"] else None,
                    "time_remaining_seconds": eligibility["time_remaining_seconds"],
                    "decision_status": eligibility["decision_status"],
                    "decision_id": eligibility["decision_id"],
                }
            )
        
        # Delete child records in correct order (most dependent first)
        
        # 1. Delete jobs (if they reference datasets)
        db.query(Job).filter(Job.project_id == project_id).delete(synchronize_session=False)
        
        # 2. Delete datasets
        db.query(Dataset).filter(Dataset.project_id == project_id).delete(synchronize_session=False)
        
        # 3. Delete operating companies
        db.query(OperatingCompany).filter(OperatingCompany.project_id == project_id).delete(synchronize_session=False)
        
        # 4. Delete waves
        db.query(Wave).filter(Wave.project_id == project_id).delete(synchronize_session=False)
        
        # 5. Finally delete the project
        db.delete(project)
        
        # Create notification about project deletion
        try:
            from services.notification_service import NotificationService
            NotificationService.create_notification(
                db=db,
                notification_type="in_app",
                event_type="PROJECT_DELETED",
                subject=f"Project Deleted: {project.project_name}",
                message=(
                    f"Project '{project.project_name}' ({project.project_code}) "
                    f"has been permanently deleted."
                ),
                priority="normal",
                icon="delete",
                action_url="/projects",
                recipients={"to": ["all"]},
                created_by="system",
            )
        except Exception:
            pass  # Don't fail deletion if notification fails
        
        db.commit()
        
        return True
    
    @staticmethod
    def get_project_statistics(db: Session, project_id: str) -> dict:
        """
        Get project statistics.
        
        Args:
            db: Database session
            project_id: Project ID
            
        Returns:
            Dictionary with project statistics
        """
        project = ProjectService.get_project_or_404(db, project_id)
        
        # Count waves
        wave_count = db.query(func.count(Wave.id)).filter(
            Wave.project_id == project_id
        ).scalar() or 0
        
        # Count datasets
        dataset_count = db.query(func.count(Dataset.id)).filter(
            Dataset.project_id == project_id
        ).scalar() or 0
        
        return {
            "wave_count": wave_count,
            "dataset_count": dataset_count
        }

    # ═══════════════════════════════════════════════════════════════════════
    # PROJECT ERP SYSTEMS (Multi-Target-System)
    # ═══════════════════════════════════════════════════════════════════════

    @staticmethod
    def list_project_erp_systems(db: Session, project_id: str) -> List[ProjectERPSystemResponse]:
        """List all ERP systems assigned to a project."""
        rows = (
            db.query(ProjectERPSystem, ERPSystem)
            .join(ERPSystem, ProjectERPSystem.erp_system_id == ERPSystem.id)
            .filter(ProjectERPSystem.project_id == project_id)
            .order_by(ProjectERPSystem.created_at)
            .all()
        )
        result = []
        for pes, erp in rows:
            result.append(ProjectERPSystemResponse(
                id=pes.id,
                project_id=pes.project_id,
                erp_system_id=pes.erp_system_id,
                is_primary=pes.is_primary,
                notes=pes.notes,
                created_at=pes.created_at,
                created_by=pes.created_by,
                system_code=erp.system_code,
                system_name=erp.system_name,
                vendor=erp.vendor,
            ))
        return result

    @staticmethod
    def add_project_erp_system(
        db: Session,
        project_id: str,
        payload: ProjectERPSystemCreate,
        user_id: str
    ) -> ProjectERPSystemResponse:
        """Assign an ERP system to a project."""
        # Verify ERP system exists
        erp = db.query(ERPSystem).filter(ERPSystem.id == payload.erp_system_id).first()
        if not erp:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"ERP system with ID '{payload.erp_system_id}' not found"
            )

        # Check for duplicate
        existing = db.query(ProjectERPSystem).filter(
            ProjectERPSystem.project_id == project_id,
            ProjectERPSystem.erp_system_id == payload.erp_system_id
        ).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"ERP system '{erp.system_name}' is already assigned to this project"
            )

        pes = ProjectERPSystem(
            project_id=project_id,
            erp_system_id=payload.erp_system_id,
            is_primary=payload.is_primary,
            notes=payload.notes,
            created_by=user_id,
        )
        db.add(pes)
        db.commit()
        db.refresh(pes)

        return ProjectERPSystemResponse(
            id=pes.id,
            project_id=pes.project_id,
            erp_system_id=pes.erp_system_id,
            is_primary=pes.is_primary,
            notes=pes.notes,
            created_at=pes.created_at,
            created_by=pes.created_by,
            system_code=erp.system_code,
            system_name=erp.system_name,
            vendor=erp.vendor,
        )

    @staticmethod
    def remove_project_erp_system(db: Session, project_id: str, erp_system_id: str) -> bool:
        """Remove an ERP system from a project."""
        pes = db.query(ProjectERPSystem).filter(
            ProjectERPSystem.project_id == project_id,
            ProjectERPSystem.erp_system_id == erp_system_id
        ).first()
        if not pes:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="ERP system is not assigned to this project"
            )
        db.delete(pes)
        db.commit()
        return True
