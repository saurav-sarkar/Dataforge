"""
Deployment Environment Service (Phase 3 Enhanced)

Service for managing deployment environments:
- CRUD operations
- Environment ordering
- Production environment handling

Location: services/deployment_environment_service.py
"""
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID

from sqlalchemy.orm import Session
from sqlalchemy import and_, func, desc

from src.models.mapping_governance_models import DeploymentEnvironment
from schemas.mapping_governance_schemas import (
    DeploymentEnvironmentCreate,
    DeploymentEnvironmentUpdate,
    DeploymentEnvironmentResponse,
)

import structlog

logger = structlog.get_logger(__name__)


class DeploymentEnvironmentService:
    """
    Service for managing deployment environments.
    
    Features:
    - Create standard environments (DEV, SIT, UAT, PROD)
    - Custom environment creation
    - Environment ordering
    - Production flag management
    """
    
    # Standard environments template
    STANDARD_ENVIRONMENTS = [
        {
            'environment_code': 'DEV1',
            'environment_name': 'Development 1',
            'environment_type': 'development',
            'sequence_order': 10,
            'is_production': False,
            'requires_approval': False,
        },
        {
            'environment_code': 'DEV2',
            'environment_name': 'Development 2',
            'environment_type': 'development',
            'sequence_order': 20,
            'is_production': False,
            'requires_approval': False,
        },
        {
            'environment_code': 'SIT',
            'environment_name': 'System Integration Testing',
            'environment_type': 'testing',
            'sequence_order': 30,
            'is_production': False,
            'requires_approval': True,
        },
        {
            'environment_code': 'UAT',
            'environment_name': 'User Acceptance Testing',
            'environment_type': 'testing',
            'sequence_order': 40,
            'is_production': False,
            'requires_approval': True,
        },
        {
            'environment_code': 'PREPROD',
            'environment_name': 'Pre-Production',
            'environment_type': 'staging',
            'sequence_order': 50,
            'is_production': False,
            'requires_approval': True,
        },
        {
            'environment_code': 'PROD',
            'environment_name': 'Production',
            'environment_type': 'production',
            'sequence_order': 100,
            'is_production': True,
            'requires_approval': True,
        },
    ]
    
    def __init__(self, db: Session):
        self.db = db
    
    # =========================================================================
    # CRUD OPERATIONS
    # =========================================================================
    
    def create(
        self,
        data: DeploymentEnvironmentCreate,
        created_by: str,
    ) -> DeploymentEnvironment:
        """Create a new deployment environment."""
        # Check for duplicate code
        existing = self._get_by_code(data.project_id, data.environment_code)
        if existing:
            raise ValueError(
                f"Environment with code '{data.environment_code}' already exists"
            )
        
        environment = DeploymentEnvironment(
            project_id=data.project_id,
            environment_code=data.environment_code,
            environment_name=data.environment_name,
            environment_type=data.environment_type,
            description=data.description,
            oracle_pod_url=data.oracle_pod_url,
            oracle_instance_name=data.oracle_instance_name,
            connection_config=data.connection_config,
            sequence_order=data.sequence_order,
            is_production=data.is_production,
            requires_approval=data.requires_approval,
            is_active=data.is_active,
            created_by=created_by,
        )
        
        self.db.add(environment)
        self.db.commit()
        self.db.refresh(environment)
        
        logger.info(
            "deployment_environment_created",
            environment_id=str(environment.id),
            environment_code=environment.environment_code,
            created_by=created_by,
        )
        
        return environment
    
    def get(self, environment_id: UUID) -> Optional[DeploymentEnvironment]:
        """Get an environment by ID."""
        return self.db.query(DeploymentEnvironment).filter(
            DeploymentEnvironment.id == environment_id
        ).first()
    
    def get_by_code(
        self,
        project_id: UUID,
        environment_code: str,
    ) -> Optional[DeploymentEnvironment]:
        """Get an environment by project and code."""
        return self._get_by_code(project_id, environment_code)
    
    def list(
        self,
        project_id: UUID,
        active_only: bool = True,
        include_production: bool = True,
    ) -> List[DeploymentEnvironment]:
        """List all environments for a project."""
        query = self.db.query(DeploymentEnvironment).filter(
            DeploymentEnvironment.project_id == project_id
        )
        
        if active_only:
            query = query.filter(DeploymentEnvironment.is_active == True)
        
        if not include_production:
            query = query.filter(DeploymentEnvironment.is_production == False)
        
        return query.order_by(DeploymentEnvironment.sequence_order).all()
    
    def update(
        self,
        environment_id: UUID,
        data: DeploymentEnvironmentUpdate,
    ) -> Optional[DeploymentEnvironment]:
        """Update an environment."""
        environment = self.get(environment_id)
        if not environment:
            return None
        
        # Update fields
        update_data = data.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            if hasattr(environment, key):
                setattr(environment, key, value)
        
        self.db.add(environment)
        self.db.commit()
        self.db.refresh(environment)
        
        logger.info(
            "deployment_environment_updated",
            environment_id=str(environment_id),
        )
        
        return environment
    
    def delete(self, environment_id: UUID) -> bool:
        """Soft delete an environment."""
        environment = self.get(environment_id)
        if not environment:
            return False
        
        environment.is_active = False
        self.db.add(environment)
        self.db.commit()
        
        logger.info(
            "deployment_environment_deleted",
            environment_id=str(environment_id),
        )
        
        return True
    
    # =========================================================================
    # STANDARD ENVIRONMENTS
    # =========================================================================
    
    def create_standard_environments(
        self,
        project_id: UUID,
        created_by: str,
    ) -> List[DeploymentEnvironment]:
        """Create standard environments for a project."""
        created = []
        
        for env_data in self.STANDARD_ENVIRONMENTS:
            # Check if already exists
            existing = self._get_by_code(project_id, env_data['environment_code'])
            if existing:
                continue
            
            environment = DeploymentEnvironment(
                project_id=project_id,
                created_by=created_by,
                **env_data,
            )
            
            self.db.add(environment)
            self.db.flush()
            created.append(environment)
        
        self.db.commit()
        
        # Refresh all created environments
        for env in created:
            self.db.refresh(env)
        
        logger.info(
            "standard_environments_created",
            project_id=str(project_id),
            count=len(created),
            created_by=created_by,
        )
        
        return created
    
    # =========================================================================
    # ORDERING
    # =========================================================================
    
    def reorder_environments(
        self,
        project_id: UUID,
        environment_order: List[UUID],
    ) -> List[DeploymentEnvironment]:
        """
        Reorder environments.
        
        Args:
            project_id: Project ID
            environment_order: List of environment IDs in desired order
        
        Returns:
            List of updated environments
        """
        environments = self.list(project_id, active_only=False)
        env_map = {str(e.id): e for e in environments}
        
        updated = []
        for index, env_id in enumerate(environment_order):
            env_id_str = str(env_id)
            if env_id_str in env_map:
                env = env_map[env_id_str]
                env.sequence_order = (index + 1) * 10
                self.db.add(env)
                updated.append(env)
        
        self.db.commit()
        
        for env in updated:
            self.db.refresh(env)
        
        return updated
    
    # =========================================================================
    # HELPER METHODS
    # =========================================================================
    
    def _get_by_code(
        self,
        project_id: UUID,
        environment_code: str,
    ) -> Optional[DeploymentEnvironment]:
        """Get environment by project and code."""
        return self.db.query(DeploymentEnvironment).filter(
            and_(
                DeploymentEnvironment.project_id == project_id,
                DeploymentEnvironment.environment_code == environment_code,
            )
        ).first()
