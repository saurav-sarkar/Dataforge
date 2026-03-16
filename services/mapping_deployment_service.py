"""
Mapping Deployment Service (Phase 3 Enhanced)

Service for managing mapping deployments to environments:
- Deploy versions to environments
- Activate/deactivate deployments
- Track deployment history
- Rollback deployments

Location: services/mapping_deployment_service.py
"""
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID

from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func, desc, update

from src.models.mapping_governance_models import (
    MappingVersion,
    MappingEnvironmentDeployment,
    DeploymentEnvironment,
    MappingChangelog,
)
from src.models.table_registry_clientdata_models import SourceToLoadMapping
from schemas.mapping_governance_schemas import (
    DeployToEnvironmentRequest,
    MappingEnvironmentDeploymentResponse,
    ActivateDeploymentRequest,
    RollbackDeploymentRequest,
)

import structlog

logger = structlog.get_logger(__name__)


class MappingDeploymentService:
    """
    Service for managing mapping deployments to environments.
    
    Features:
    - Deploy baselined versions to environments
    - Track deployment status (pending, deploying, active, inactive, failed, rolled_back)
    - Activate/deactivate deployments
    - Rollback to previous versions
    - Deployment history tracking
    """
    
    def __init__(self, db: Session, clientdata_db: Session = None):
        self.db = db
        self.clientdata_db = clientdata_db or db
    
    # =========================================================================
    # DEPLOYMENT OPERATIONS
    # =========================================================================
    
    def deploy_to_environment(
        self,
        request: DeployToEnvironmentRequest,
        deployed_by: str,
    ) -> MappingEnvironmentDeployment:
        """
        Deploy a version to an environment.
        """
        # Get version
        version = self._get_version(request.version_id)
        if not version:
            raise ValueError(f"Version {request.version_id} not found")
        
        # Validate version is baselined
        if version.baseline_status != 'baselined':
            raise ValueError(
                f"Cannot deploy: version status is '{version.baseline_status}', "
                "must be 'baselined'"
            )
        
        # Get environment
        environment = self._get_environment(request.environment_id)
        if not environment:
            raise ValueError(f"Environment {request.environment_id} not found")
        
        if not environment.is_active:
            raise ValueError(f"Environment '{environment.environment_code}' is not active")
        
        # Check for existing active deployment
        existing = self._get_active_deployment(
            version.mapping_id,
            request.environment_id,
        )
        
        previous_version_id = None
        if existing:
            # Deactivate existing deployment
            existing.is_active = False
            existing.deactivated_at = datetime.utcnow()
            self.db.add(existing)
            previous_version_id = existing.version_id
        
        # Create new deployment
        deployment = MappingEnvironmentDeployment(
            mapping_id=version.mapping_id,
            version_id=request.version_id,
            environment_id=request.environment_id,
            deployment_status='pending',
            deployment_notes=request.deployment_notes,
            deployed_by=deployed_by,
            is_active=False,  # Will be activated separately
            previous_version_id=previous_version_id,
        )
        
        self.db.add(deployment)
        self.db.flush()
        
        # Log changelog
        self._log_changelog(
            mapping_id=version.mapping_id,
            version_id=version.id,
            change_type='deployment',
            change_description=f"Deployed v{version.version_number} to {environment.environment_code}",
            changed_by=deployed_by,
        )
        
        self.db.commit()
        self.db.refresh(deployment)
        
        logger.info(
            "deployment_created",
            deployment_id=str(deployment.id),
            version=version.version_number,
            environment=environment.environment_code,
            deployed_by=deployed_by,
        )
        
        return deployment
    
    def activate_deployment(
        self,
        deployment_id: UUID,
        activated_by: str,
    ) -> MappingEnvironmentDeployment:
        """
        Activate a deployment.
        """
        deployment = self._get_deployment(deployment_id)
        if not deployment:
            raise ValueError(f"Deployment {deployment_id} not found")
        
        if deployment.is_active:
            raise ValueError("Deployment is already active")
        
        if deployment.deployment_status not in ['pending', 'inactive']:
            raise ValueError(
                f"Cannot activate: deployment status is '{deployment.deployment_status}'"
            )
        
        # Deactivate other active deployments for same mapping/environment
        self.db.query(MappingEnvironmentDeployment).filter(
            and_(
                MappingEnvironmentDeployment.mapping_id == deployment.mapping_id,
                MappingEnvironmentDeployment.environment_id == deployment.environment_id,
                MappingEnvironmentDeployment.is_active == True,
                MappingEnvironmentDeployment.id != deployment_id,
            )
        ).update({
            'is_active': False,
            'deactivated_at': datetime.utcnow(),
        })
        
        # Activate this deployment
        deployment.is_active = True
        deployment.deployment_status = 'active'
        deployment.activated_at = datetime.utcnow()
        
        self.db.add(deployment)
        
        # Log changelog
        version = self._get_version(deployment.version_id)
        environment = self._get_environment(deployment.environment_id)
        
        self._log_changelog(
            mapping_id=deployment.mapping_id,
            version_id=deployment.version_id,
            change_type='deployment',
            change_description=f"Activated v{version.version_number if version else '?'} in {environment.environment_code if environment else '?'}",
            changed_by=activated_by,
        )
        
        self.db.commit()
        self.db.refresh(deployment)
        
        logger.info(
            "deployment_activated",
            deployment_id=str(deployment_id),
            activated_by=activated_by,
        )
        
        return deployment
    
    def deactivate_deployment(
        self,
        deployment_id: UUID,
        deactivated_by: str,
        reason: Optional[str] = None,
    ) -> MappingEnvironmentDeployment:
        """Deactivate an active deployment."""
        deployment = self._get_deployment(deployment_id)
        if not deployment:
            raise ValueError(f"Deployment {deployment_id} not found")
        
        if not deployment.is_active:
            raise ValueError("Deployment is not active")
        
        deployment.is_active = False
        deployment.deployment_status = 'inactive'
        deployment.deactivated_at = datetime.utcnow()
        
        self.db.add(deployment)
        
        # Log changelog
        self._log_changelog(
            mapping_id=deployment.mapping_id,
            version_id=deployment.version_id,
            change_type='deployment',
            change_description=f"Deactivated deployment: {reason or 'No reason provided'}",
            changed_by=deactivated_by,
        )
        
        self.db.commit()
        self.db.refresh(deployment)
        
        logger.info(
            "deployment_deactivated",
            deployment_id=str(deployment_id),
            deactivated_by=deactivated_by,
        )
        
        return deployment
    
    def rollback_deployment(
        self,
        deployment_id: UUID,
        request: RollbackDeploymentRequest,
        rolled_back_by: str,
    ) -> MappingEnvironmentDeployment:
        """
        Rollback a deployment to a previous version.
        """
        deployment = self._get_deployment(deployment_id)
        if not deployment:
            raise ValueError(f"Deployment {deployment_id} not found")
        
        # Determine target version
        target_version_id = request.target_version_id
        if not target_version_id:
            if not deployment.previous_version_id:
                raise ValueError("No previous version to rollback to")
            target_version_id = deployment.previous_version_id
        
        # Validate target version
        target_version = self._get_version(target_version_id)
        if not target_version:
            raise ValueError(f"Target version {target_version_id} not found")
        
        # Mark current deployment as rolled back
        deployment.is_active = False
        deployment.deployment_status = 'rolled_back'
        deployment.deactivated_at = datetime.utcnow()
        deployment.rollback_reason = request.rollback_reason
        
        self.db.add(deployment)
        
        # Create new deployment with target version
        new_deployment = MappingEnvironmentDeployment(
            mapping_id=deployment.mapping_id,
            version_id=target_version_id,
            environment_id=deployment.environment_id,
            deployment_status='active',
            deployment_notes=f"Rollback from v{deployment.version_id}: {request.rollback_reason}",
            deployed_by=rolled_back_by,
            deployed_at=datetime.utcnow(),
            is_active=True,
            activated_at=datetime.utcnow(),
            previous_version_id=deployment.version_id,
        )
        
        self.db.add(new_deployment)
        self.db.flush()
        
        # Log changelog
        environment = self._get_environment(deployment.environment_id)
        self._log_changelog(
            mapping_id=deployment.mapping_id,
            version_id=target_version_id,
            change_type='rollback',
            change_description=f"Rolled back to v{target_version.version_number} in {environment.environment_code if environment else '?'}",
            changed_by=rolled_back_by,
            is_breaking=True,
            change_reason=request.rollback_reason,
        )
        
        self.db.commit()
        self.db.refresh(new_deployment)
        
        logger.info(
            "deployment_rolled_back",
            old_deployment_id=str(deployment_id),
            new_deployment_id=str(new_deployment.id),
            target_version=target_version.version_number,
            rolled_back_by=rolled_back_by,
        )
        
        return new_deployment
    
    # =========================================================================
    # QUERIES
    # =========================================================================
    
    def get_deployment(self, deployment_id: UUID) -> Optional[MappingEnvironmentDeployment]:
        """Get a deployment by ID."""
        return self._get_deployment(deployment_id)
    
    def get_active_deployment(
        self,
        mapping_id: UUID,
        environment_id: UUID,
    ) -> Optional[MappingEnvironmentDeployment]:
        """Get the active deployment for a mapping in an environment."""
        return self._get_active_deployment(mapping_id, environment_id)
    
    def list_deployments_for_mapping(
        self,
        mapping_id: UUID,
        active_only: bool = False,
        limit: int = 50,
        offset: int = 0,
    ) -> Tuple[List[MappingEnvironmentDeployment], int]:
        """List all deployments for a mapping."""
        query = self.db.query(MappingEnvironmentDeployment).filter(
            MappingEnvironmentDeployment.mapping_id == mapping_id
        )
        
        if active_only:
            query = query.filter(MappingEnvironmentDeployment.is_active == True)
        
        total = query.count()
        
        deployments = query.order_by(
            desc(MappingEnvironmentDeployment.created_at)
        ).limit(limit).offset(offset).all()
        
        return deployments, total
    
    def list_deployments_for_environment(
        self,
        environment_id: UUID,
        active_only: bool = False,
        limit: int = 50,
    ) -> List[MappingEnvironmentDeployment]:
        """List all deployments for an environment."""
        query = self.db.query(MappingEnvironmentDeployment).filter(
            MappingEnvironmentDeployment.environment_id == environment_id
        )
        
        if active_only:
            query = query.filter(MappingEnvironmentDeployment.is_active == True)
        
        return query.order_by(
            desc(MappingEnvironmentDeployment.created_at)
        ).limit(limit).all()
    
    def get_deployment_matrix(
        self,
        project_id: UUID,
    ) -> Dict[str, Dict[str, Any]]:
        """
        Get a matrix of mappings vs environments showing active versions.
        """
        # Get all mappings for project (Client Data DB)
        mappings = self.clientdata_db.query(SourceToLoadMapping).filter(
            SourceToLoadMapping.project_id == project_id
        ).all()
        
        # Get all environments for project
        environments = self.db.query(DeploymentEnvironment).filter(
            and_(
                DeploymentEnvironment.project_id == project_id,
                DeploymentEnvironment.is_active == True,
            )
        ).order_by(DeploymentEnvironment.sequence_order).all()
        
        # Build matrix
        matrix = {}
        
        for mapping in mappings:
            matrix[str(mapping.id)] = {
                'mapping_name': mapping.mapping_name,
                'environments': {},
            }
            
            for env in environments:
                deployment = self._get_active_deployment(mapping.id, env.id)
                
                if deployment:
                    version = self._get_version(deployment.version_id)
                    matrix[str(mapping.id)]['environments'][env.environment_code] = {
                        'version_number': version.version_number if version else None,
                        'version_label': version.version_label if version else None,
                        'deployment_status': deployment.deployment_status,
                        'activated_at': deployment.activated_at.isoformat() if deployment.activated_at else None,
                    }
                else:
                    matrix[str(mapping.id)]['environments'][env.environment_code] = None
        
        return matrix
    
    # =========================================================================
    # HELPER METHODS
    # =========================================================================
    
    def _get_version(self, version_id: UUID) -> Optional[MappingVersion]:
        """Get a version by ID."""
        return self.db.query(MappingVersion).filter(
            MappingVersion.id == version_id
        ).first()
    
    def _get_environment(self, environment_id: UUID) -> Optional[DeploymentEnvironment]:
        """Get an environment by ID."""
        return self.db.query(DeploymentEnvironment).filter(
            DeploymentEnvironment.id == environment_id
        ).first()
    
    def _get_deployment(self, deployment_id: UUID) -> Optional[MappingEnvironmentDeployment]:
        """Get a deployment by ID."""
        return self.db.query(MappingEnvironmentDeployment).filter(
            MappingEnvironmentDeployment.id == deployment_id
        ).first()
    
    def _get_active_deployment(
        self,
        mapping_id: UUID,
        environment_id: UUID,
    ) -> Optional[MappingEnvironmentDeployment]:
        """Get the active deployment for a mapping in an environment."""
        return self.db.query(MappingEnvironmentDeployment).filter(
            and_(
                MappingEnvironmentDeployment.mapping_id == mapping_id,
                MappingEnvironmentDeployment.environment_id == environment_id,
                MappingEnvironmentDeployment.is_active == True,
            )
        ).first()
    
    def _log_changelog(
        self,
        mapping_id: UUID,
        version_id: UUID,
        change_type: str,
        change_description: str,
        changed_by: Optional[str] = None,
        is_breaking: bool = False,
        change_reason: Optional[str] = None,
    ) -> None:
        """Log a changelog entry."""
        changelog = MappingChangelog(
            mapping_id=mapping_id,
            version_id=version_id,
            change_type=change_type,
            change_description=change_description,
            is_breaking_change=is_breaking,
            changed_by=changed_by,
            changed_at=datetime.utcnow(),
            change_reason=change_reason,
        )
        self.db.add(changelog)
