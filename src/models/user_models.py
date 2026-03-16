"""
User, Role, and UserRole Models
Implements RBAC (Role-Based Access Control) with 15 RACI roles

FIXED: Added explicit foreign_keys to User.user_roles relationship
to resolve AmbiguousForeignKeysError
"""
from datetime import datetime
from typing import Optional
from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey, UniqueConstraint, Text, Index
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship, Mapped, mapped_column
import uuid

from src.models.base import Base


# ============================================================================
# User Model
# ============================================================================

class User(Base):
    """
    User table - System users with authentication and profile
    Stored in Platform DB
    """
    __tablename__ = "users"
    
    # Primary Key
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    
    # Authentication
    username: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    email: Mapped[str] = mapped_column(String(200), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    
    # Profile
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    department: Mapped[str | None] = mapped_column(String(100))
    phone: Mapped[str | None] = mapped_column(String(50))
    location: Mapped[str | None] = mapped_column(String(100))
    
    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    is_superuser: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow
    )
    created_by: Mapped[str | None] = mapped_column(String(100))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow
    )
    updated_by: Mapped[str | None] = mapped_column(String(100))
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    
    # Additional Info
    avatar_url: Mapped[str | None] = mapped_column(String(500))
    timezone: Mapped[str | None] = mapped_column(String(50), default='UTC')
    preferences: Mapped[dict | None] = mapped_column(JSONB)

    # Microsoft Entra ID / Teams Identity
    ms_entra_oid: Mapped[str | None] = mapped_column(
        String(36), unique=True, index=True,
        comment="Entra ID Object ID")
    ms_teams_user_id: Mapped[str | None] = mapped_column(
        String(255), comment="Teams-specific user ID")
    ms_tenant_id: Mapped[str | None] = mapped_column(String(36))
    ms_display_name: Mapped[str | None] = mapped_column(String(200))
    ms_job_title: Mapped[str | None] = mapped_column(String(200))
    ms_department: Mapped[str | None] = mapped_column(String(200))
    ms_office_location: Mapped[str | None] = mapped_column(String(200))
    ms_presence_status: Mapped[str | None] = mapped_column(
        String(20), comment="Last known Teams presence")
    ms_last_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    auth_provider: Mapped[str | None] = mapped_column(
        String(20), default='local',
        comment="local, auth0, or microsoft")
    ms_refresh_token_enc: Mapped[str | None] = mapped_column(
        Text, comment="Fernet-encrypted refresh token")
    mention_handle: Mapped[str | None] = mapped_column(
        String(100), unique=True, index=True,
        comment="Preferred @mention handle")
    
    # Relationships
    # CRITICAL FIX: Explicitly specify foreign_keys to resolve ambiguity
    # user_roles table has multiple FKs to users:
    # - user_id (the user who has the role)
    # - assigned_by (who assigned the role)
    # - created_by (audit field)
    # - updated_by (audit field)
    user_roles = relationship(
        "UserRole", 
        back_populates="user", 
        cascade="all, delete-orphan",
        foreign_keys="[UserRole.user_id]"  # ✅ FIXED: Explicitly specify which FK to use
    )
    
    # FileCatalog relationships (3 different contexts)
    uploaded_files = relationship(
        "FileCatalog",
        back_populates="uploader",
        foreign_keys="[FileCatalog.uploaded_by]"
    )
    validated_files = relationship(
        "FileCatalog",
        back_populates="validator",
        foreign_keys="[FileCatalog.validated_by]"
    )
    created_files = relationship(
        "FileCatalog",
        back_populates="creator",
        foreign_keys="[FileCatalog.created_by]"
    )
    
    __table_args__ = (
        Index('idx_users_email', 'email'),
        Index('idx_users_username', 'username'),
        Index('idx_users_is_active', 'is_active'),
        Index('idx_users_created_at', 'created_at'),
    )
    
    @property
    def roles(self):
        """Active Role objects for this user (used by UserResponse schema)."""
        return [ur.role for ur in self.user_roles if ur.role and ur.role.is_active]

    @property
    def role_count(self):
        """Count of active roles (used by UserResponse schema)."""
        return len(self.roles)

    def __repr__(self):
        return f"<User(username='{self.username}', email='{self.email}', active={self.is_active})>"


# ============================================================================
# Role Model - 15 RACI Roles
# ============================================================================

class Role(Base):
    """
    Role table - RACI-based roles with permissions
    Implements 15 roles from Data Conversion RACI matrix
    Stored in Platform DB
    """
    __tablename__ = "roles"
    
    # Primary Key
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    
    # Role Identity
    role_code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    role_name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    
    # Permissions (JSONB for flexibility)
    permissions: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    
    # Sign-off Authority
    can_sign_off: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    sign_off_scope: Mapped[str | None] = mapped_column(String(100))
    
    # Hierarchy
    parent_role_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("roles.id")
    )
    
    # RACI Responsibilities
    raci_responsibilities: Mapped[dict | None] = mapped_column(JSONB)
    
    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    is_system_role: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow
    )
    created_by: Mapped[str | None] = mapped_column(String(100))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow
    )
    
    # Relationships
    parent_role = relationship("Role", remote_side=[id], foreign_keys=[parent_role_id])
    user_roles = relationship("UserRole", back_populates="role", cascade="all, delete-orphan")
    
    __table_args__ = (
        Index('idx_roles_role_code', 'role_code'),
        Index('idx_roles_is_active', 'is_active'),
        Index('idx_roles_can_sign_off', 'can_sign_off'),
    )
    
    def __repr__(self):
        return f"<Role(code='{self.role_code}', name='{self.role_name}', sign_off={self.can_sign_off})>"


# ============================================================================
# UserRole Model - User-Role Assignments
# ============================================================================

class UserRole(Base):
    """
    UserRole table - Many-to-many relationship between Users and Roles
    Supports context-based roles (per project, per wave)
    Stored in Platform DB
    """
    __tablename__ = "user_roles"
    
    # Primary Key
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    
    # Foreign Keys
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    role_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("roles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    
    # Context (optional - for scoped roles)
    project_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    wave_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("waves.id", ondelete="CASCADE"), index=True
    )
    
    # Validity Period
    valid_from: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow
    )
    valid_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    
    # Audit
    assigned_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id")
    )
    assigned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow
    )
    
    # Additional Info
    notes: Mapped[str | None] = mapped_column(Text)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False)
    
    # Relationships
    user = relationship("User", foreign_keys=[user_id], back_populates="user_roles")
    role = relationship("Role", back_populates="user_roles")
    assigner = relationship("User", foreign_keys=[assigned_by])
    project = relationship("Project", foreign_keys=[project_id])
    wave = relationship("Wave", foreign_keys=[wave_id])
    
    __table_args__ = (
        UniqueConstraint('user_id', 'role_id', 'project_id', 'wave_id', 
                        name='uq_user_role_project_wave'),
        Index('idx_user_roles_user_id', 'user_id'),
        Index('idx_user_roles_role_id', 'role_id'),
        Index('idx_user_roles_project_id', 'project_id'),
        Index('idx_user_roles_wave_id', 'wave_id'),
        Index('idx_user_roles_valid_from', 'valid_from'),
        Index('idx_user_roles_valid_until', 'valid_until'),
    )
    
    # ── Properties for UserRoleResponse schema (from_attributes) ──

    @property
    def user_username(self):
        return self.user.username if self.user else None

    @property
    def user_full_name(self):
        return self.user.full_name if self.user else None

    @property
    def role_code(self):
        return self.role.role_code if self.role else None

    @property
    def role_name(self):
        return self.role.role_name if self.role else None

    @property
    def project_name(self):
        return self.project.project_name if self.project else None

    @property
    def wave_name(self):
        return self.wave.wave_name if self.wave else None

    @property
    def is_currently_valid(self):
        return self.is_valid()

    def __repr__(self):
        context = f"project={self.project_id}" if self.project_id else "global"
        return f"<UserRole(user={self.user_id}, role={self.role_id}, {context})>"

    def is_valid(self, check_date: datetime = None) -> bool:
        """Check if role assignment is currently valid"""
        if check_date is None:
            check_date = datetime.utcnow()
        
        if check_date < self.valid_from:
            return False
        
        if self.valid_until and check_date > self.valid_until:
            return False
        
        return True
