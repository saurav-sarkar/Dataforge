"""
User Service
Handles user management, authentication, and profile operations
"""
from typing import List, Optional, Dict, Any
from uuid import UUID
from datetime import datetime, timedelta
from sqlalchemy.orm import Session, joinedload, selectinload
from sqlalchemy import func, and_, or_
from fastapi import HTTPException, status
from passlib.context import CryptContext
import jwt
from datetime import timezone

from src.models.user_models import User, Role, UserRole
from schemas.user_schemas import (
    UserCreate, UserUpdate, UserPasswordChange,
    UserWithRoles, PermissionCheck, PermissionCheckResponse,
    UserStatistics
)

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# JWT settings — read from env, fallback to dev defaults
import os
SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key-change-in-production")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))


def get_token_ttl(db: Session) -> int:
    """Read token TTL from system_settings, fallback to env var."""
    from services.system_settings_service import get_setting_value
    val = get_setting_value(db, "authentication", "SESSION_TOKEN_TTL_MINUTES", "")
    if val and val.isdigit():
        ttl = int(val)
        return max(5, min(ttl, 1440))  # Clamp to 5min–24hr
    return ACCESS_TOKEN_EXPIRE_MINUTES


class UserService:
    """Service for user management operations"""
    
    def __init__(self, db: Session):
        self.db = db
    
    # ========================================================================
    # Password Operations
    # ========================================================================
    
    @staticmethod
    def hash_password(password: str) -> str:
        """Hash a password"""
        return pwd_context.hash(password)
    
    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        """Verify a password against its hash"""
        return pwd_context.verify(plain_password, hashed_password)
    
    @staticmethod
    def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
        """Create JWT access token"""
        to_encode = data.copy()
        if expires_delta:
            expire = datetime.now(timezone.utc) + expires_delta
        else:
            expire = datetime.now(timezone.utc) + timedelta(minutes=15)
        to_encode.update({"exp": expire})
        encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
        return encoded_jwt
    
    # ========================================================================
    # Authentication
    # ========================================================================
    
    def authenticate_user(self, username: str, password: str) -> Optional[User]:
        """Authenticate user by username and password"""
        user = self.db.query(User).options(
            joinedload(User.user_roles).joinedload(UserRole.role)
        ).filter(
            User.username == username,
            User.is_active == True
        ).first()
        
        if not user:
            return None
        
        if not self.verify_password(password, user.password_hash):
            return None
        
        # Update last login
        user.last_login_at = datetime.utcnow()
        self.db.commit()
        
        return user
    
    def get_user_by_username(self, username: str) -> Optional[User]:
        """Get user by username"""
        return self.db.query(User).filter(User.username == username).first()
    
    def get_user_by_email(self, email: str) -> Optional[User]:
        """Get user by email"""
        return self.db.query(User).filter(User.email == email).first()
    
    # ========================================================================
    # User CRUD Operations
    # ========================================================================
    
    def create_user(self, user_data: UserCreate, created_by: str = "system") -> User:
        """Create a new user"""
        # Check if username already exists
        if self.get_user_by_username(user_data.username):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Username '{user_data.username}' already exists"
            )
        
        # Check if email already exists
        if self.get_user_by_email(user_data.email):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Email '{user_data.email}' already exists"
            )
        
        # Create user
        user = User(
            username=user_data.username,
            email=user_data.email,
            full_name=user_data.full_name,
            password_hash=self.hash_password(user_data.password),
            department=user_data.department,
            phone=user_data.phone,
            location=user_data.location,
            timezone=user_data.timezone,
            is_active=user_data.is_active,
            is_superuser=user_data.is_superuser,
            created_by=created_by
        )
        
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        
        return user
    
    def get_user(self, user_id: UUID) -> Optional[User]:
        """Get user by ID"""
        return self.db.query(User).filter(User.id == user_id).first()
    
    def get_users(
        self,
        skip: int = 0,
        limit: int = 100,
        is_active: Optional[bool] = None,
        department: Optional[str] = None,
        search: Optional[str] = None
    ) -> tuple[List[User], int]:
        """Get list of users with filters"""
        query = self.db.query(User).options(
            selectinload(User.user_roles).joinedload(UserRole.role)
        )
        
        # Apply filters
        if is_active is not None:
            query = query.filter(User.is_active == is_active)
        
        if department:
            query = query.filter(User.department == department)
        
        if search:
            search_filter = f"%{search}%"
            query = query.filter(
                or_(
                    User.username.ilike(search_filter),
                    User.email.ilike(search_filter),
                    User.full_name.ilike(search_filter)
                )
            )
        
        total = query.count()
        users = query.order_by(User.created_at.desc()).offset(skip).limit(limit).all()
        
        return users, total
    
    def update_user(
        self,
        user_id: UUID,
        user_data: UserUpdate,
        updated_by: str = "system"
    ) -> User:
        """Update user"""
        user = self.get_user(user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"User {user_id} not found"
            )
        
        # Update fields
        update_data = user_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(user, field, value)
        
        user.updated_by = updated_by
        user.updated_at = datetime.utcnow()
        
        self.db.commit()
        self.db.refresh(user)
        
        return user
    
    def delete_user(self, user_id: UUID) -> bool:
        """Delete user (soft delete by deactivating)"""
        user = self.get_user(user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"User {user_id} not found"
            )
        
        user.is_active = False
        self.db.commit()
        
        return True
    
    def change_password(
        self,
        user_id: UUID,
        password_data: UserPasswordChange
    ) -> bool:
        """Change user password"""
        user = self.get_user(user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"User {user_id} not found"
            )
        
        # Verify current password
        if not self.verify_password(password_data.current_password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Current password is incorrect"
            )
        
        # Update password
        user.password_hash = self.hash_password(password_data.new_password)
        user.updated_at = datetime.utcnow()
        
        self.db.commit()
        
        return True
    
    # ========================================================================
    # User Roles & Permissions
    # ========================================================================
    
    def get_user_with_roles(self, user_id: UUID) -> Optional[UserWithRoles]:
        """Get user with all roles and permissions"""
        user = self.db.query(User).options(
            joinedload(User.user_roles).joinedload(UserRole.role)
        ).filter(User.id == user_id).first()
        
        if not user:
            return None
        
        # Get active roles
        active_roles = [
            ur for ur in user.user_roles
            if ur.is_valid()
        ]
        
        # Aggregate permissions from all roles
        all_permissions: Dict[str, List[str]] = {}
        sign_off_scopes = []
        
        for user_role in active_roles:
            role = user_role.role
            if role.is_active:
                # Merge permissions
                for resource, actions in role.permissions.items():
                    if resource not in all_permissions:
                        all_permissions[resource] = []
                    all_permissions[resource].extend(
                        [a for a in actions if a not in all_permissions[resource]]
                    )
                
                # Collect sign-off scopes
                if role.can_sign_off and role.sign_off_scope:
                    if role.sign_off_scope not in sign_off_scopes:
                        sign_off_scopes.append(role.sign_off_scope)
        
        return UserWithRoles(
            **{k: v for k, v in user.__dict__.items() if not k.startswith('_')},
            roles=[r for r in user.roles],
            role_count=user.role_count,
            active_roles=active_roles,
            all_permissions=all_permissions,
            sign_off_scopes=sign_off_scopes
        )
    
    def check_permission(self, check: PermissionCheck) -> PermissionCheckResponse:
        """Check if user has specific permission"""
        user_with_roles = self.get_user_with_roles(check.user_id)
        
        if not user_with_roles:
            return PermissionCheckResponse(
                has_permission=False,
                reason="User not found"
            )
        
        # Check if user is superuser
        user = self.get_user(check.user_id)
        if user and user.is_superuser:
            return PermissionCheckResponse(
                has_permission=True,
                granted_by_roles=["SUPERUSER"]
            )
        
        # Check permissions
        if check.resource in user_with_roles.all_permissions:
            if check.action in user_with_roles.all_permissions[check.resource]:
                # Find which roles grant this permission
                granted_by = []
                for user_role in user_with_roles.active_roles:
                    role = user_role.role
                    if role.permissions.get(check.resource) and \
                       check.action in role.permissions[check.resource]:
                        granted_by.append(role.role_code)
                
                return PermissionCheckResponse(
                    has_permission=True,
                    granted_by_roles=granted_by
                )
        
        return PermissionCheckResponse(
            has_permission=False,
            reason=f"User does not have '{check.action}' permission on '{check.resource}'"
        )
    
    # ========================================================================
    # Statistics
    # ========================================================================
    
    def get_user_statistics(self) -> UserStatistics:
        """Get user statistics"""
        total = self.db.query(func.count(User.id)).scalar()
        active = self.db.query(func.count(User.id)).filter(User.is_active == True).scalar()
        inactive = total - active
        superusers = self.db.query(func.count(User.id)).filter(User.is_superuser == True).scalar()
        
        # Users by department
        dept_counts = self.db.query(
            User.department,
            func.count(User.id)
        ).filter(
            User.department.isnot(None)
        ).group_by(User.department).all()
        
        users_by_department = {dept: count for dept, count in dept_counts}
        
        # Users by role
        role_counts = self.db.query(
            Role.role_name,
            func.count(UserRole.id)
        ).join(
            UserRole, UserRole.role_id == Role.id
        ).group_by(Role.role_name).all()
        
        users_by_role = {role: count for role, count in role_counts}
        
        return UserStatistics(
            total_users=total,
            active_users=active,
            inactive_users=inactive,
            superusers=superusers,
            users_by_department=users_by_department,
            users_by_role=users_by_role
        )
    
    # ========================================================================
    # SSO User Provisioning
    # ========================================================================

    def find_or_create_sso_user(
        self,
        email: str,
        full_name: str,
        auth_provider: str,
        auth0_sub: str,
        default_role_code: str = "TEAM_MEMBER",
        jit_enabled: bool = False,
    ) -> tuple:
        """
        Find existing user by email or JIT-provision a new one.
        Returns (user, was_created).
        Raises HTTPException(403) if user not found and JIT is disabled.
        """
        import secrets

        user = self.db.query(User).filter(User.email == email).first()

        if user:
            # Update auth provider and last login
            user.last_login_at = datetime.utcnow()
            self.db.commit()
            return user, False

        # User not found — check JIT provisioning
        if not jit_enabled:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="SSO login is not enabled for unregistered users. Contact your administrator.",
            )

        # Derive username from email prefix, ensure uniqueness
        base_username = email.split("@")[0].lower().replace(" ", ".")
        username = base_username
        counter = 1
        while self.get_user_by_username(username):
            username = f"{base_username}{counter}"
            counter += 1

        # Create with unusable random password hash
        random_password = secrets.token_urlsafe(64)
        user = User(
            username=username,
            email=email,
            full_name=full_name,
            password_hash=pwd_context.hash(random_password),
            is_active=True,
            is_superuser=False,
            created_by="sso_jit",
        )
        self.db.add(user)
        self.db.flush()

        # Assign default role if it exists
        default_role = self.db.query(Role).filter(
            Role.role_code == default_role_code,
            Role.is_active == True,
        ).first()
        if default_role:
            from src.models.user_models import UserRole as UserRoleModel
            user_role = UserRoleModel(
                user_id=user.id,
                role_id=default_role.id,
                is_primary=True,
            )
            self.db.add(user_role)

        self.db.commit()
        self.db.refresh(user)
        return user, True

    # ========================================================================
    # Bulk Operations
    # ========================================================================
    
    def activate_users(self, user_ids: List[UUID]) -> int:
        """Activate multiple users"""
        count = self.db.query(User).filter(
            User.id.in_(user_ids)
        ).update(
            {"is_active": True, "updated_at": datetime.utcnow()},
            synchronize_session=False
        )
        self.db.commit()
        return count
    
    def deactivate_users(self, user_ids: List[UUID]) -> int:
        """Deactivate multiple users"""
        count = self.db.query(User).filter(
            User.id.in_(user_ids)
        ).update(
            {"is_active": False, "updated_at": datetime.utcnow()},
            synchronize_session=False
        )
        self.db.commit()
        return count
