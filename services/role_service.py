"""
Role Service
Handles role management, user-role assignments, and RACI matrix
"""
from typing import List, Optional, Dict, Any
from uuid import UUID
from datetime import datetime
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func, and_, or_
from fastapi import HTTPException, status

from src.models.user_models import User, Role, UserRole
from src.models import Project, Wave
from schemas.user_schemas import (
    RoleCreate, RoleUpdate,
    UserRoleCreate, UserRoleUpdate,
    BulkUserRoleAssign, BulkUserRoleRevoke,
    RoleStatistics, ActivityRACIMatrix
)


class RoleService:
    """Service for role management operations"""
    
    def __init__(self, db: Session):
        self.db = db
    
    # ========================================================================
    # Role CRUD Operations
    # ========================================================================
    
    def create_role(self, role_data: RoleCreate, created_by: str = "system") -> Role:
        """Create a new role"""
        # Check if role code already exists
        existing = self.db.query(Role).filter(
            Role.role_code == role_data.role_code
        ).first()
        
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Role code '{role_data.role_code}' already exists"
            )
        
        # Validate parent role if specified
        if role_data.parent_role_id:
            parent = self.get_role(role_data.parent_role_id)
            if not parent:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Parent role {role_data.parent_role_id} not found"
                )
        
        # Create role
        role = Role(
            role_code=role_data.role_code,
            role_name=role_data.role_name,
            description=role_data.description,
            permissions=role_data.permissions,
            can_sign_off=role_data.can_sign_off,
            sign_off_scope=role_data.sign_off_scope,
            parent_role_id=role_data.parent_role_id,
            raci_responsibilities=role_data.raci_responsibilities,
            is_active=role_data.is_active,
            is_system_role=role_data.is_system_role,
            created_by=created_by
        )
        
        self.db.add(role)
        self.db.commit()
        self.db.refresh(role)
        
        return role
    
    def get_role(self, role_id: UUID) -> Optional[Role]:
        """Get role by ID"""
        return self.db.query(Role).filter(Role.id == role_id).first()
    
    def get_role_by_code(self, role_code: str) -> Optional[Role]:
        """Get role by code"""
        return self.db.query(Role).filter(Role.role_code == role_code).first()
    
    def get_roles(
        self,
        skip: int = 0,
        limit: int = 100,
        is_active: Optional[bool] = None,
        can_sign_off: Optional[bool] = None,
        search: Optional[str] = None
    ) -> tuple[List[Role], int]:
        """Get list of roles with filters"""
        query = self.db.query(Role)
        
        # Apply filters
        if is_active is not None:
            query = query.filter(Role.is_active == is_active)
        
        if can_sign_off is not None:
            query = query.filter(Role.can_sign_off == can_sign_off)
        
        if search:
            search_filter = f"%{search}%"
            query = query.filter(
                or_(
                    Role.role_code.ilike(search_filter),
                    Role.role_name.ilike(search_filter),
                    Role.description.ilike(search_filter)
                )
            )
        
        total = query.count()
        roles = query.order_by(Role.role_name).offset(skip).limit(limit).all()
        
        return roles, total
    
    def update_role(
        self,
        role_id: UUID,
        role_data: RoleUpdate,
        updated_by: str = "system"
    ) -> Role:
        """Update role"""
        role = self.get_role(role_id)
        if not role:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Role {role_id} not found"
            )
        
        # Check if it's a system role
        if role.is_system_role:
            # Only allow updating certain fields for system roles
            allowed_fields = ["description", "permissions", "raci_responsibilities"]
            update_data = {
                k: v for k, v in role_data.model_dump(exclude_unset=True).items()
                if k in allowed_fields
            }
        else:
            update_data = role_data.model_dump(exclude_unset=True)
        
        # Update fields
        for field, value in update_data.items():
            setattr(role, field, value)
        
        role.updated_at = datetime.utcnow()
        
        self.db.commit()
        self.db.refresh(role)
        
        return role
    
    def delete_role(self, role_id: UUID) -> bool:
        """Delete role (system roles cannot be deleted)"""
        role = self.get_role(role_id)
        if not role:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Role {role_id} not found"
            )
        
        if role.is_system_role:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot delete system role"
            )
        
        # Check if role is assigned to any users
        assigned_count = self.db.query(func.count(UserRole.id)).filter(
            UserRole.role_id == role_id
        ).scalar()
        
        if assigned_count > 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot delete role: assigned to {assigned_count} users"
            )
        
        self.db.delete(role)
        self.db.commit()
        
        return True
    
    # ========================================================================
    # User-Role Assignment Operations
    # ========================================================================
    
    def assign_role_to_user(
        self,
        assignment: UserRoleCreate,
        assigned_by_id: UUID
    ) -> UserRole:
        """Assign a role to a user"""
        # Validate user exists
        user = self.db.query(User).filter(User.id == assignment.user_id).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"User {assignment.user_id} not found"
            )
        
        # Validate role exists
        role = self.get_role(assignment.role_id)
        if not role:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Role {assignment.role_id} not found"
            )
        
        # Check if assignment already exists
        existing = self.db.query(UserRole).filter(
            UserRole.user_id == assignment.user_id,
            UserRole.role_id == assignment.role_id,
            UserRole.project_id == assignment.project_id,
            UserRole.wave_id == assignment.wave_id
        ).first()
        
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User already has this role in this context"
            )
        
        # Create assignment
        user_role = UserRole(
            user_id=assignment.user_id,
            role_id=assignment.role_id,
            project_id=assignment.project_id,
            wave_id=assignment.wave_id,
            valid_from=assignment.valid_from or datetime.utcnow(),
            valid_until=assignment.valid_until,
            notes=assignment.notes,
            is_primary=assignment.is_primary,
            assigned_by=assigned_by_id,
            assigned_at=datetime.utcnow()
        )
        
        self.db.add(user_role)
        self.db.commit()

        # Re-query with relationships for response serialization
        return self.db.query(UserRole).options(
            joinedload(UserRole.user),
            joinedload(UserRole.role),
            joinedload(UserRole.project),
            joinedload(UserRole.wave),
        ).filter(UserRole.id == user_role.id).first()
    
    def get_user_role(self, user_role_id: UUID) -> Optional[UserRole]:
        """Get user-role assignment by ID"""
        return self.db.query(UserRole).filter(UserRole.id == user_role_id).first()
    
    def get_user_roles(
        self,
        user_id: Optional[UUID] = None,
        role_id: Optional[UUID] = None,
        project_id: Optional[UUID] = None,
        wave_id: Optional[UUID] = None,
        is_valid_now: bool = False,
        skip: int = 0,
        limit: int = 100
    ) -> tuple[List[UserRole], int]:
        """Get user-role assignments with filters"""
        query = self.db.query(UserRole).options(
            joinedload(UserRole.user),
            joinedload(UserRole.role),
            joinedload(UserRole.project),
            joinedload(UserRole.wave)
        )
        
        # Apply filters
        if user_id:
            query = query.filter(UserRole.user_id == user_id)
        
        if role_id:
            query = query.filter(UserRole.role_id == role_id)
        
        if project_id:
            query = query.filter(UserRole.project_id == project_id)
        
        if wave_id:
            query = query.filter(UserRole.wave_id == wave_id)
        
        if is_valid_now:
            now = datetime.utcnow()
            query = query.filter(
                and_(
                    UserRole.valid_from <= now,
                    or_(
                        UserRole.valid_until.is_(None),
                        UserRole.valid_until >= now
                    )
                )
            )
        
        total = query.count()
        assignments = query.order_by(UserRole.assigned_at.desc()).offset(skip).limit(limit).all()
        
        return assignments, total
    
    def update_user_role(
        self,
        user_role_id: UUID,
        update_data: UserRoleUpdate
    ) -> UserRole:
        """Update user-role assignment"""
        user_role = self.get_user_role(user_role_id)
        if not user_role:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"User-role assignment {user_role_id} not found"
            )
        
        # Update fields
        update_dict = update_data.model_dump(exclude_unset=True)
        for field, value in update_dict.items():
            setattr(user_role, field, value)
        
        self.db.commit()
        self.db.refresh(user_role)
        
        return user_role
    
    def revoke_role_from_user(self, user_role_id: UUID) -> bool:
        """Revoke role from user (delete assignment)"""
        user_role = self.get_user_role(user_role_id)
        if not user_role:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"User-role assignment {user_role_id} not found"
            )
        
        self.db.delete(user_role)
        self.db.commit()
        
        return True
    
    # ========================================================================
    # Bulk Operations
    # ========================================================================
    
    def bulk_assign_role(
        self,
        bulk_assign: BulkUserRoleAssign,
        assigned_by_id: UUID
    ) -> List[UserRole]:
        """Assign role to multiple users"""
        # Validate role exists
        role = self.get_role(bulk_assign.role_id)
        if not role:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Role {bulk_assign.role_id} not found"
            )
        
        assignments = []
        for user_id in bulk_assign.user_ids:
            # Check if user exists
            user = self.db.query(User).filter(User.id == user_id).first()
            if not user:
                continue  # Skip non-existent users
            
            # Check if assignment already exists
            existing = self.db.query(UserRole).filter(
                UserRole.user_id == user_id,
                UserRole.role_id == bulk_assign.role_id,
                UserRole.project_id == bulk_assign.project_id,
                UserRole.wave_id == bulk_assign.wave_id
            ).first()
            
            if existing:
                continue  # Skip existing assignments
            
            # Create assignment
            user_role = UserRole(
                user_id=user_id,
                role_id=bulk_assign.role_id,
                project_id=bulk_assign.project_id,
                wave_id=bulk_assign.wave_id,
                valid_from=bulk_assign.valid_from or datetime.utcnow(),
                valid_until=bulk_assign.valid_until,
                assigned_by=assigned_by_id,
                assigned_at=datetime.utcnow()
            )
            
            self.db.add(user_role)
            assignments.append(user_role)
        
        self.db.commit()
        
        return assignments
    
    def bulk_revoke_role(self, bulk_revoke: BulkUserRoleRevoke) -> int:
        """Revoke role from multiple users"""
        count = self.db.query(UserRole).filter(
            and_(
                UserRole.user_id.in_(bulk_revoke.user_ids),
                UserRole.role_id == bulk_revoke.role_id,
                UserRole.project_id == bulk_revoke.project_id if bulk_revoke.project_id else True,
                UserRole.wave_id == bulk_revoke.wave_id if bulk_revoke.wave_id else True
            )
        ).delete(synchronize_session=False)
        
        self.db.commit()
        
        return count
    
    # ========================================================================
    # RACI Matrix Operations
    # ========================================================================
    
    def get_activity_raci_matrix(self, activity_id: str) -> ActivityRACIMatrix:
        """Get RACI matrix for a specific activity"""
        # Query all roles with this activity in their RACI responsibilities
        roles = self.db.query(Role).filter(
            Role.is_active == True,
            Role.raci_responsibilities.has_key(activity_id)
        ).all()
        
        # Organize by RACI type
        raci_matrix = ActivityRACIMatrix(
            activity_id=activity_id,
            activity_name=f"Activity {activity_id}",  # Could be enhanced with lookup
            responsible=[],
            accountable=[],
            consulted=[],
            informed=[],
            sign_off=[]
        )
        
        for role in roles:
            raci_type = role.raci_responsibilities.get(activity_id)
            if raci_type == "R":
                raci_matrix.responsible.append(role)
            elif raci_type == "A":
                raci_matrix.accountable.append(role)
            elif raci_type == "C":
                raci_matrix.consulted.append(role)
            elif raci_type == "I":
                raci_matrix.informed.append(role)
            elif raci_type == "S":
                raci_matrix.sign_off.append(role)
        
        return raci_matrix
    
    def get_role_activities(self, role_id: UUID) -> Dict[str, List[str]]:
        """Get all activities for a role, grouped by RACI type"""
        role = self.get_role(role_id)
        if not role or not role.raci_responsibilities:
            return {}
        
        activities: Dict[str, List[str]] = {
            "R": [], "A": [], "C": [], "I": [], "S": []
        }
        
        for activity_id, raci_type in role.raci_responsibilities.items():
            if raci_type in activities:
                activities[raci_type].append(activity_id)
        
        return activities
    
    # ========================================================================
    # Statistics
    # ========================================================================
    
    def get_role_statistics(self) -> RoleStatistics:
        """Get role statistics"""
        total = self.db.query(func.count(Role.id)).scalar()
        active = self.db.query(func.count(Role.id)).filter(Role.is_active == True).scalar()
        system_roles = self.db.query(func.count(Role.id)).filter(Role.is_system_role == True).scalar()
        roles_with_sign_off = self.db.query(func.count(Role.id)).filter(Role.can_sign_off == True).scalar()
        
        # Most assigned roles
        most_assigned = self.db.query(
            Role.role_name,
            Role.role_code,
            func.count(UserRole.id).label('count')
        ).join(
            UserRole, UserRole.role_id == Role.id
        ).group_by(
            Role.id, Role.role_name, Role.role_code
        ).order_by(
            func.count(UserRole.id).desc()
        ).limit(10).all()
        
        most_assigned_roles = [
            {"role_name": name, "role_code": code, "user_count": count}
            for name, code, count in most_assigned
        ]
        
        return RoleStatistics(
            total_roles=total,
            active_roles=active,
            system_roles=system_roles,
            roles_with_sign_off=roles_with_sign_off,
            most_assigned_roles=most_assigned_roles
        )
