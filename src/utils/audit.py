"""
DataForge AI - Audit Logging Utility
Tracks user actions and system events for compliance and security

UPDATED to work with existing audit_logs table from rules_governance_v1 migration.

This module provides:
- User action tracking
- Data change logging
- Security event logging
- Compliance audit trails
"""
import json
from datetime import datetime
from typing import Any, Dict, Optional
from uuid import UUID, uuid4

from sqlalchemy.orm import Session
from sqlalchemy import text

from src.core.logging import get_logger

logger = get_logger(__name__)


def log_audit_event(
    db: Session,
    event_type: str,
    entity_type: str,
    entity_id: UUID,
    user_id: UUID,
    user_name: str,
    action: str,
    description: str,
    before_state: Optional[Dict[str, Any]] = None,
    after_state: Optional[Dict[str, Any]] = None,
    changes: Optional[Dict[str, Any]] = None,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
    session_id: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None
) -> Optional[UUID]:
    """
    Log an audit event to the database.
    
    Args:
        db: Database session
        event_type: Type of event (e.g., "FILE_UPLOAD", "DATA_TRANSFORM", "USER_LOGIN")
        entity_type: Type of entity affected (e.g., "FILE", "DATASET", "USER")
        entity_id: UUID of the affected entity
        user_id: UUID of the user performing the action
        user_name: Username of the user
        action: Action performed (e.g., "CREATE", "UPDATE", "DELETE", "VIEW")
        description: Human-readable description
        before_state: State before the change (for UPDATE actions)
        after_state: State after the change (for CREATE/UPDATE actions)
        changes: Specific changes made (dictionary of field: {old, new})
        ip_address: IP address of the user
        user_agent: User agent string
        session_id: Session identifier
        metadata: Additional metadata as dictionary
    
    Returns:
        UUID of the audit log entry, or None if audit table doesn't exist
    
    Example:
        log_audit_event(
            db=db,
            event_type="FILE_UPLOAD",
            entity_type="FILE",
            entity_id=file.id,
            user_id=current_user.id,
            user_name=current_user.username,
            action="CREATE",
            description=f"Uploaded file: {file.filename}",
            after_state={"filename": file.filename, "size": file.size},
            ip_address=request.client.host,
            session_id=request.session_id
        )
    """
    try:
        # Check if audit_logs table exists
        result = db.execute(
            text("SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_name = 'audit_logs')")
        )
        table_exists = result.scalar()
        
        if not table_exists:
            logger.warning("audit_logs table does not exist - audit event not persisted to database")
            # Still log to application logs
            _log_to_application_logs(
                event_type, entity_type, entity_id, user_id, user_name, 
                action, description, before_state, after_state
            )
            return None
        
        # Generate audit log ID
        audit_id = uuid4()
        
        # Prepare JSON fields
        before_state_json = json.dumps(before_state) if before_state else None
        after_state_json = json.dumps(after_state) if after_state else None
        changes_json = json.dumps(changes) if changes else None
        metadata_json = json.dumps(metadata) if metadata else None
        
        # Insert audit log - UPDATED for existing table structure
        insert_query = text("""
            INSERT INTO audit_logs (
                id,
                event_type,
                entity_type,
                entity_id,
                user_id,
                user_name,
                action,
                description,
                before_state,
                after_state,
                changes,
                ip_address,
                user_agent,
                session_id,
                meta_data,
                created_at,
                updated_at
            ) VALUES (
                :id,
                :event_type,
                :entity_type,
                :entity_id,
                :user_id,
                :user_name,
                :action,
                :description,
                CAST(:before_state AS jsonb),
                CAST(:after_state AS jsonb),
                CAST(:changes AS jsonb),
                :ip_address,
                :user_agent,
                :session_id,
                CAST(:meta_data AS jsonb),
                :created_at,
                :updated_at
            )
        """)
        
        current_time = datetime.utcnow()
        
        db.execute(insert_query, {
            "id": str(audit_id),
            "event_type": event_type,
            "entity_type": entity_type,
            "entity_id": str(entity_id),
            "user_id": str(user_id),
            "user_name": user_name,
            "action": action,
            "description": description,
            "before_state": before_state_json,
            "after_state": after_state_json,
            "changes": changes_json,
            "ip_address": ip_address,
            "user_agent": user_agent,
            "session_id": session_id,
            "meta_data": metadata_json,
            "created_at": current_time,
            "updated_at": current_time
        })
        
        # Also log to application logs for immediate visibility
        _log_to_application_logs(
            event_type, entity_type, entity_id, user_id, user_name, 
            action, description, before_state, after_state
        )
        
        logger.debug(
            f"Audit event logged: {event_type} - {action} on {entity_type}",
            extra={'extra_fields': {
                'audit_id': str(audit_id),
                'event_type': event_type,
                'entity_type': entity_type,
                'entity_id': str(entity_id),
                'user_id': str(user_id),
                'action': action
            }}
        )
        
        return audit_id
        
    except Exception as e:
        # Don't fail the main operation if audit logging fails
        logger.error(
            f"Failed to log audit event: {str(e)}",
            exc_info=True,
            extra={'extra_fields': {
                'event_type': event_type,
                'entity_type': entity_type,
                'entity_id': str(entity_id)
            }}
        )
        
        # Still try to log to application logs
        try:
            _log_to_application_logs(
                event_type, entity_type, entity_id, user_id, user_name, 
                action, description, before_state, after_state
            )
        except:
            pass
        
        return None


def _log_to_application_logs(
    event_type: str,
    entity_type: str,
    entity_id: UUID,
    user_id: UUID,
    user_name: str,
    action: str,
    description: str,
    before_state: Optional[Dict[str, Any]] = None,
    after_state: Optional[Dict[str, Any]] = None
):
    """
    Log audit event to application logs (ELK stack).
    This ensures audit trail even if database logging fails.
    """
    audit_data = {
        'event_type': event_type,
        'entity_type': entity_type,
        'entity_id': str(entity_id),
        'user_id': str(user_id),
        'user_name': user_name,
        'action': action,
        'description': description
    }
    
    if before_state:
        audit_data['before_state'] = before_state
    
    if after_state:
        audit_data['after_state'] = after_state
    
    logger.info(
        f"AUDIT: {event_type} - {description}",
        extra={'extra_fields': audit_data}
    )


def log_security_event(
    db: Session,
    event_type: str,
    user_id: Optional[UUID],
    user_name: Optional[str],
    description: str,
    severity: str = "INFO",
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
    session_id: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None
):
    """
    Log a security-related event.
    
    Args:
        db: Database session
        event_type: Type of security event (e.g., "LOGIN_SUCCESS", "LOGIN_FAILURE", "UNAUTHORIZED_ACCESS")
        user_id: UUID of the user (if authenticated)
        user_name: Username (if authenticated)
        description: Description of the security event
        severity: Severity level (INFO, WARNING, ERROR, CRITICAL)
        ip_address: IP address of the user
        user_agent: User agent string
        session_id: Session identifier
        metadata: Additional metadata
    
    Example:
        log_security_event(
            db=db,
            event_type="LOGIN_FAILURE",
            user_id=None,
            user_name="admin",
            description="Failed login attempt - invalid password",
            severity="WARNING",
            ip_address=request.client.host,
            session_id=request.session_id,
            metadata={"attempts": 3}
        )
    """
    # Use system user ID for security events without a user
    if not user_id:
        user_id = UUID('00000000-0000-0000-0000-000000000000')
    if not user_name:
        user_name = "SYSTEM"
    
    # Log as audit event with SECURITY entity type
    log_audit_event(
        db=db,
        event_type=event_type,
        entity_type="SECURITY",
        entity_id=uuid4(),  # Generate a unique ID for this security event
        user_id=user_id,
        user_name=user_name,
        action="SECURITY_EVENT",
        description=description,
        after_state={"severity": severity},
        ip_address=ip_address,
        user_agent=user_agent,
        session_id=session_id,
        metadata=metadata
    )
    
    # Also log with appropriate level
    log_message = f"SECURITY: {event_type} - {description}"
    log_extra = {
        'extra_fields': {
            'security_event': True,
            'event_type': event_type,
            'severity': severity,
            'user_name': user_name,
            'ip_address': ip_address,
            'session_id': session_id
        }
    }
    
    if severity == "CRITICAL":
        logger.critical(log_message, extra=log_extra)
    elif severity == "ERROR":
        logger.error(log_message, extra=log_extra)
    elif severity == "WARNING":
        logger.warning(log_message, extra=log_extra)
    else:
        logger.info(log_message, extra=log_extra)


def log_data_access(
    db: Session,
    user_id: UUID,
    user_name: str,
    entity_type: str,
    entity_id: UUID,
    access_type: str,
    description: str,
    ip_address: Optional[str] = None,
    session_id: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None
):
    """
    Log data access for compliance tracking.
    
    Args:
        db: Database session
        user_id: UUID of the user
        user_name: Username
        entity_type: Type of entity accessed
        entity_id: UUID of the entity
        access_type: Type of access (READ, EXPORT, DOWNLOAD)
        description: Description of the access
        ip_address: IP address of the user
        session_id: Session identifier
        metadata: Additional metadata
    
    Example:
        log_data_access(
            db=db,
            user_id=current_user.id,
            user_name=current_user.username,
            entity_type="FILE",
            entity_id=file.id,
            access_type="DOWNLOAD",
            description=f"Downloaded file: {file.filename}",
            ip_address=request.client.host,
            session_id=request.session_id
        )
    """
    log_audit_event(
        db=db,
        event_type="DATA_ACCESS",
        entity_type=entity_type,
        entity_id=entity_id,
        user_id=user_id,
        user_name=user_name,
        action=access_type,
        description=description,
        ip_address=ip_address,
        session_id=session_id,
        metadata=metadata
    )


def log_system_event(
    db: Session,
    event_type: str,
    description: str,
    metadata: Optional[Dict[str, Any]] = None
):
    """
    Log a system-level event (not user-initiated).
    
    Args:
        db: Database session
        event_type: Type of system event
        description: Description of the event
        metadata: Additional metadata
    
    Example:
        log_system_event(
            db=db,
            event_type="SCHEDULED_JOB",
            description="Data profiling job completed",
            metadata={"job_id": "prof-123", "records_processed": 5000}
        )
    """
    system_user_id = UUID('00000000-0000-0000-0000-000000000000')
    
    log_audit_event(
        db=db,
        event_type=event_type,
        entity_type="SYSTEM",
        entity_id=uuid4(),
        user_id=system_user_id,
        user_name="SYSTEM",
        action="SYSTEM_EVENT",
        description=description,
        metadata=metadata
    )


# Audit event type constants for consistency
class AuditEventType:
    """Standard audit event types"""
    # File operations
    FILE_UPLOAD = "FILE_UPLOAD"
    FILE_DOWNLOAD = "FILE_DOWNLOAD"
    FILE_DELETE = "FILE_DELETE"
    FILE_UPDATE = "FILE_UPDATE"
    
    # Data operations
    DATA_IMPORT = "DATA_IMPORT"
    DATA_EXPORT = "DATA_EXPORT"
    DATA_TRANSFORM = "DATA_TRANSFORM"
    DATA_VALIDATE = "DATA_VALIDATE"
    DATA_LOAD = "DATA_LOAD"
    
    # User operations
    USER_LOGIN = "USER_LOGIN"
    USER_LOGOUT = "USER_LOGOUT"
    USER_CREATE = "USER_CREATE"
    USER_UPDATE = "USER_UPDATE"
    USER_DELETE = "USER_DELETE"
    
    # Security events
    UNAUTHORIZED_ACCESS = "UNAUTHORIZED_ACCESS"
    PERMISSION_DENIED = "PERMISSION_DENIED"
    PASSWORD_CHANGE = "PASSWORD_CHANGE"
    
    # System events
    SYSTEM_START = "SYSTEM_START"
    SYSTEM_STOP = "SYSTEM_STOP"
    SCHEDULED_JOB = "SCHEDULED_JOB"
    ERROR_OCCURRED = "ERROR_OCCURRED"


class AuditAction:
    """Standard audit actions"""
    CREATE = "CREATE"
    READ = "READ"
    UPDATE = "UPDATE"
    DELETE = "DELETE"
    EXECUTE = "EXECUTE"
    EXPORT = "EXPORT"
    IMPORT = "IMPORT"
    VIEW = "VIEW"
