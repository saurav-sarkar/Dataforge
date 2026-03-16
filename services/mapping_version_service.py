"""
Mapping Version Service (Phase 3 Enhanced)

Service for managing mapping versions:
- Create new versions from current mapping state
- Compare versions
- Baseline versions
- Rollback to previous versions
- Track changes between versions

Location: services/mapping_version_service.py
"""
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID
import json

from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func, desc, update

from src.models.table_registry_clientdata_models import SourceToLoadMapping
from src.models.mapping_governance_models import (
    MappingVersion,
    MappingApproval,
    MappingChangelog,
    MappingEnvironmentDeployment,
)
from schemas.mapping_governance_schemas import (
    MappingVersionCreate,
    MappingVersionResponse,
    MappingVersionDetailResponse,
    VersionCompareResponse,
    BaselineRequest,
    RollbackRequest,
)

import structlog

logger = structlog.get_logger(__name__)


class MappingVersionService:
    """
    Service for managing mapping versions.
    
    Features:
    - Create version snapshots from current mapping state
    - Compare any two versions with detailed diff
    - Baseline versions (auto or forced)
    - Rollback to previous versions
    - Track change history
    """
    
    def __init__(self, db: Session, clientdata_db: Session = None):
        self.db = db
        self.clientdata_db = clientdata_db or db
    
    # =========================================================================
    # VERSION CREATION
    # =========================================================================
    
    def create_version(
        self,
        mapping_id: UUID,
        version_label: Optional[str] = None,
        version_description: Optional[str] = None,
        created_by: Optional[str] = None,
    ) -> MappingVersion:
        """
        Create a new version from the current mapping state.
        
        Steps:
        1. Get current mapping with field_mappings
        2. Calculate next version number
        3. Create snapshot of current state
        4. Compare with previous version to get changes
        5. Mark previous version as not latest
        6. Create new version record
        """
        # Get mapping with current state
        mapping = self._get_mapping(mapping_id)
        if not mapping:
            raise ValueError(f"Mapping {mapping_id} not found")
        
        # Get current version number
        next_version = self._get_next_version_number(mapping_id)
        
        # Get previous version for comparison
        previous_version = self._get_latest_version(mapping_id)
        
        # Create snapshot of current mapping state
        snapshot = self._create_mapping_snapshot(mapping)
        
        # Calculate changes from previous version
        changes = None
        change_summary = None
        breaking_changes = False
        if previous_version:
            changes, change_summary, breaking_changes = self._calculate_changes(
                previous_version.field_mappings_snapshot,
                snapshot['field_mappings']
            )
        
        # Calculate statistics
        stats = self._calculate_mapping_stats(snapshot['field_mappings'])
        
        # Mark previous version as not latest
        if previous_version:
            previous_version.is_latest = False
            self.db.add(previous_version)
        
        # Create new version
        version = MappingVersion(
            mapping_id=mapping_id,
            version_number=next_version,
            version_label=version_label or f"v{next_version}",
            version_description=version_description,
            field_mappings_snapshot=snapshot['field_mappings'],
            transform_rules_snapshot=snapshot.get('transform_rules'),
            validation_rules_snapshot=snapshot.get('validation_rules'),
            mapping_config_snapshot=snapshot.get('config'),
            baseline_status='draft',
            changes_from_previous=changes,
            change_summary=change_summary,
            breaking_changes=breaking_changes,
            mapped_field_count=stats['mapped'],
            total_field_count=stats['total'],
            mapping_percentage=stats['percentage'],
            is_latest=True,
            created_by=created_by,
        )
        
        self.db.add(version)
        self.db.flush()
        
        # Log changelog entry
        self._log_changelog(
            mapping_id=mapping_id,
            version_id=version.id,
            change_type='version_created',
            change_description=f"Created version {next_version}",
            from_version=previous_version.version_number if previous_version else None,
            to_version=next_version,
            changed_by=created_by,
        )
        
        self.db.commit()
        self.db.refresh(version)
        
        logger.info(
            "mapping_version_created",
            mapping_id=str(mapping_id),
            version_number=next_version,
            created_by=created_by,
        )
        
        return version
    
    def get_version(self, version_id: UUID) -> Optional[MappingVersion]:
        """Get a specific version by ID."""
        return self.db.query(MappingVersion).filter(
            MappingVersion.id == version_id
        ).first()
    
    def get_version_by_number(
        self,
        mapping_id: UUID,
        version_number: int,
    ) -> Optional[MappingVersion]:
        """Get a specific version by mapping and version number."""
        return self.db.query(MappingVersion).filter(
            and_(
                MappingVersion.mapping_id == mapping_id,
                MappingVersion.version_number == version_number,
            )
        ).first()
    
    def list_versions(
        self,
        mapping_id: UUID,
        include_superseded: bool = True,
        limit: int = 50,
        offset: int = 0,
    ) -> Tuple[List[MappingVersion], int]:
        """
        List all versions for a mapping.
        
        Returns:
            Tuple of (versions list, total count)
        """
        query = self.db.query(MappingVersion).filter(
            MappingVersion.mapping_id == mapping_id
        )
        
        if not include_superseded:
            query = query.filter(MappingVersion.baseline_status != 'superseded')
        
        # Count total
        total = query.count()
        
        # Get paginated results
        versions = query.order_by(
            desc(MappingVersion.version_number)
        ).limit(limit).offset(offset).all()
        
        return versions, total
    
    # =========================================================================
    # VERSION COMPARISON
    # =========================================================================
    
    def compare_versions(
        self,
        version_id_1: UUID,
        version_id_2: UUID,
    ) -> VersionCompareResponse:
        """
        Compare two versions and return detailed diff.
        
        Returns:
            VersionCompareResponse with:
            - version_1: Summary of version 1
            - version_2: Summary of version 2
            - diff: Detailed differences
            - summary: Human-readable summary
            - statistics: Change counts
        """
        v1 = self.get_version(version_id_1)
        v2 = self.get_version(version_id_2)
        
        if not v1 or not v2:
            raise ValueError("One or both versions not found")
        
        # Ensure v1 is the older version
        if v1.version_number > v2.version_number:
            v1, v2 = v2, v1
        
        # Calculate detailed diff
        diff, summary, _ = self._calculate_changes(
            v1.field_mappings_snapshot,
            v2.field_mappings_snapshot,
        )
        
        # Calculate statistics
        stats = self._calculate_diff_statistics(diff)
        
        return VersionCompareResponse(
            success=True,
            version_1={
                'id': str(v1.id),
                'version_number': v1.version_number,
                'version_label': v1.version_label,
                'baseline_status': v1.baseline_status,
                'created_at': v1.created_at.isoformat(),
                'mapped_fields': v1.mapped_field_count,
            },
            version_2={
                'id': str(v2.id),
                'version_number': v2.version_number,
                'version_label': v2.version_label,
                'baseline_status': v2.baseline_status,
                'created_at': v2.created_at.isoformat(),
                'mapped_fields': v2.mapped_field_count,
            },
            diff=diff or {},
            summary=summary or "No changes detected",
            statistics=stats,
        )
    
    # =========================================================================
    # BASELINING
    # =========================================================================
    
    def baseline_version(
        self,
        version_id: UUID,
        request: BaselineRequest,
        baselined_by: str,
    ) -> MappingVersion:
        """
        Baseline a version.
        
        If is_forced=True, bypasses approval workflow.
        Otherwise, requires all approvals to be complete.
        """
        version = self.get_version(version_id)
        if not version:
            raise ValueError(f"Version {version_id} not found")
        
        # Validate current status
        valid_statuses = ['draft', 'pending_approval', 'approved']
        if version.baseline_status not in valid_statuses:
            raise ValueError(
                f"Cannot baseline version in status '{version.baseline_status}'. "
                f"Valid statuses: {valid_statuses}"
            )
        
        # Check approvals if not forced
        if not request.is_forced:
            approval_complete = self._check_approvals_complete(version_id)
            if not approval_complete:
                raise ValueError(
                    "Cannot baseline: not all required approvals are complete. "
                    "Use is_forced=True to force baseline."
                )
        
        # Mark previous baselined versions as superseded
        self.db.query(MappingVersion).filter(
            and_(
                MappingVersion.mapping_id == version.mapping_id,
                MappingVersion.baseline_status == 'baselined',
                MappingVersion.id != version_id,
            )
        ).update({'baseline_status': 'superseded'})
        
        # Update version
        version.baseline_status = 'baselined'
        version.baselined_at = datetime.utcnow()
        version.baselined_by = baselined_by
        version.baseline_reason = request.baseline_reason
        version.is_forced_baseline = request.is_forced
        if request.is_forced:
            version.forced_baseline_approver = request.forced_approver
        
        self.db.add(version)
        
        # Update mapping's current version (Client Data DB)
        self.clientdata_db.query(SourceToLoadMapping).filter(
            SourceToLoadMapping.id == version.mapping_id
        ).update({
            'current_version_id': version.id,
            'current_version_number': version.version_number,
        })
        
        # Log changelog
        self._log_changelog(
            mapping_id=version.mapping_id,
            version_id=version.id,
            change_type='status_changed',
            change_description=f"Version {version.version_number} baselined" + 
                              (" (forced)" if request.is_forced else ""),
            to_version=version.version_number,
            changed_by=baselined_by,
            is_breaking=False,
        )
        
        self.db.commit()
        self.db.refresh(version)
        
        logger.info(
            "mapping_version_baselined",
            version_id=str(version_id),
            version_number=version.version_number,
            is_forced=request.is_forced,
            baselined_by=baselined_by,
        )
        
        return version
    
    # =========================================================================
    # ROLLBACK
    # =========================================================================
    
    def rollback_to_version(
        self,
        mapping_id: UUID,
        request: RollbackRequest,
        rolled_back_by: str,
    ) -> MappingVersion:
        """
        Rollback mapping to a previous version.
        
        Creates a NEW version with the content of the target version.
        Does not delete any existing versions.
        """
        target_version = self.get_version_by_number(
            mapping_id,
            request.target_version_number,
        )
        
        if not target_version:
            raise ValueError(
                f"Target version {request.target_version_number} not found"
            )
        
        # Get current latest version
        current_version = self._get_latest_version(mapping_id)
        
        if target_version.version_number >= current_version.version_number:
            raise ValueError(
                "Cannot rollback to a version >= current version"
            )
        
        # Calculate next version number
        next_version = self._get_next_version_number(mapping_id)
        
        # Mark current version as not latest
        current_version.is_latest = False
        self.db.add(current_version)
        
        # Create new version with target's content
        new_version = MappingVersion(
            mapping_id=mapping_id,
            version_number=next_version,
            version_label=f"v{next_version} (rollback from v{target_version.version_number})",
            version_description=f"Rollback to v{target_version.version_number}: {request.rollback_reason}",
            field_mappings_snapshot=target_version.field_mappings_snapshot,
            transform_rules_snapshot=target_version.transform_rules_snapshot,
            validation_rules_snapshot=target_version.validation_rules_snapshot,
            mapping_config_snapshot=target_version.mapping_config_snapshot,
            baseline_status='draft',  # Requires new approval
            changes_from_previous={
                'rollback': True,
                'from_version': current_version.version_number,
                'to_version': target_version.version_number,
            },
            change_summary=f"Rollback from v{current_version.version_number} to v{target_version.version_number}",
            breaking_changes=True,  # Rollbacks are always considered breaking
            mapped_field_count=target_version.mapped_field_count,
            total_field_count=target_version.total_field_count,
            mapping_percentage=target_version.mapping_percentage,
            is_latest=True,
            created_by=rolled_back_by,
        )
        
        self.db.add(new_version)
        self.db.flush()
        
        # Log changelog
        self._log_changelog(
            mapping_id=mapping_id,
            version_id=new_version.id,
            change_type='rollback',
            change_description=f"Rollback from v{current_version.version_number} to v{target_version.version_number}",
            from_version=current_version.version_number,
            to_version=next_version,
            changed_by=rolled_back_by,
            is_breaking=True,
            change_reason=request.rollback_reason,
        )
        
        self.db.commit()
        self.db.refresh(new_version)
        
        logger.info(
            "mapping_version_rollback",
            mapping_id=str(mapping_id),
            from_version=current_version.version_number,
            to_version=target_version.version_number,
            new_version=next_version,
            rolled_back_by=rolled_back_by,
        )
        
        return new_version
    
    # =========================================================================
    # HELPER METHODS
    # =========================================================================
    
    def _get_mapping(self, mapping_id: UUID) -> Optional[SourceToLoadMapping]:
        """Get mapping with related data (Client Data DB)."""
        return self.clientdata_db.query(SourceToLoadMapping).filter(
            SourceToLoadMapping.id == mapping_id
        ).first()
    
    def _get_next_version_number(self, mapping_id: UUID) -> int:
        """Get the next version number for a mapping."""
        result = self.db.query(
            func.coalesce(func.max(MappingVersion.version_number), 0)
        ).filter(
            MappingVersion.mapping_id == mapping_id
        ).scalar()
        return result + 1
    
    def _get_latest_version(self, mapping_id: UUID) -> Optional[MappingVersion]:
        """Get the latest version for a mapping."""
        return self.db.query(MappingVersion).filter(
            and_(
                MappingVersion.mapping_id == mapping_id,
                MappingVersion.is_latest == True,
            )
        ).first()
    
    def _check_approvals_complete(self, version_id: UUID) -> bool:
        """Check if all required approvals are complete."""
        pending = self.db.query(MappingApproval).filter(
            and_(
                MappingApproval.version_id == version_id,
                MappingApproval.approval_status.in_(['pending', 'waiting']),
            )
        ).all()
        return len(pending) == 0
    
    def _create_mapping_snapshot(self, mapping: SourceToLoadMapping) -> Dict[str, Any]:
        """Create a snapshot of the current mapping state."""
        return {
            'field_mappings': mapping.field_mappings or {},
            'transform_rules': getattr(mapping, 'transform_rules', None),
            'validation_rules': getattr(mapping, 'validation_rules', None),
            'config': {
                'mapping_name': mapping.mapping_name,
                'relationship_type': mapping.relationship_type,
                'status': mapping.status,
            },
        }
    
    def _calculate_changes(
        self,
        old_snapshot: Dict[str, Any],
        new_snapshot: Dict[str, Any],
    ) -> Tuple[Dict[str, Any], str, bool]:
        """
        Calculate changes between two snapshots.
        
        Returns:
            Tuple of (changes dict, summary string, breaking_changes bool)
        """
        changes = {
            'added': [],
            'removed': [],
            'modified': [],
        }
        
        old_fields = set(old_snapshot.keys()) if old_snapshot else set()
        new_fields = set(new_snapshot.keys()) if new_snapshot else set()
        
        # Added fields
        added = new_fields - old_fields
        for field in added:
            changes['added'].append({
                'field': field,
                'new_value': new_snapshot[field],
            })
        
        # Removed fields
        removed = old_fields - new_fields
        for field in removed:
            changes['removed'].append({
                'field': field,
                'old_value': old_snapshot[field],
            })
        
        # Modified fields
        common = old_fields & new_fields
        for field in common:
            if old_snapshot[field] != new_snapshot[field]:
                changes['modified'].append({
                    'field': field,
                    'old_value': old_snapshot[field],
                    'new_value': new_snapshot[field],
                })
        
        # Generate summary
        summary_parts = []
        if changes['added']:
            summary_parts.append(f"{len(changes['added'])} field(s) added")
        if changes['removed']:
            summary_parts.append(f"{len(changes['removed'])} field(s) removed")
        if changes['modified']:
            summary_parts.append(f"{len(changes['modified'])} field(s) modified")
        
        summary = ", ".join(summary_parts) if summary_parts else "No changes"
        
        # Breaking changes = any removals or significant modifications
        breaking = len(changes['removed']) > 0
        
        return changes, summary, breaking
    
    def _calculate_mapping_stats(self, field_mappings: Dict[str, Any]) -> Dict[str, int]:
        """Calculate mapping statistics."""
        if not field_mappings:
            return {'total': 0, 'mapped': 0, 'percentage': 0}
        
        total = len(field_mappings)
        mapped = sum(1 for v in field_mappings.values() if v and v.get('target_field'))
        percentage = int((mapped / total * 100) if total > 0 else 0)
        
        return {
            'total': total,
            'mapped': mapped,
            'percentage': percentage,
        }
    
    def _calculate_diff_statistics(self, diff: Dict[str, Any]) -> Dict[str, int]:
        """Calculate statistics from a diff."""
        return {
            'added': len(diff.get('added', [])),
            'removed': len(diff.get('removed', [])),
            'modified': len(diff.get('modified', [])),
            'total_changes': (
                len(diff.get('added', [])) +
                len(diff.get('removed', [])) +
                len(diff.get('modified', []))
            ),
        }
    
    def _log_changelog(
        self,
        mapping_id: UUID,
        version_id: UUID,
        change_type: str,
        change_description: str,
        from_version: Optional[int] = None,
        to_version: Optional[int] = None,
        changed_by: Optional[str] = None,
        is_breaking: bool = False,
        change_reason: Optional[str] = None,
        previous_value: Optional[Dict] = None,
        new_value: Optional[Dict] = None,
    ) -> None:
        """Log a changelog entry."""
        changelog = MappingChangelog(
            mapping_id=mapping_id,
            version_id=version_id,
            change_type=change_type,
            change_description=change_description,
            from_version_number=from_version,
            to_version_number=to_version,
            is_breaking_change=is_breaking,
            changed_by=changed_by,
            changed_at=datetime.utcnow(),
            change_reason=change_reason,
            previous_value=previous_value,
            new_value=new_value,
        )
        self.db.add(changelog)
