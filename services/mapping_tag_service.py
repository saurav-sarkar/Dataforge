"""
Mapping Tag Service (Phase 3 Enhanced)

Service for managing mapping tags:
- Add/remove tags
- Bulk operations
- Search by tags
- System vs custom tags

Location: services/mapping_tag_service.py
"""
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID

from sqlalchemy.orm import Session
from sqlalchemy import and_, func

from src.models.mapping_governance_models import MappingTag
from schemas.mapping_governance_schemas import (
    MappingTagCreate,
    MappingTagResponse,
    BulkTagRequest,
)

import structlog

logger = structlog.get_logger(__name__)


class MappingTagService:
    """
    Service for managing mapping tags.
    
    Features:
    - Add/remove tags
    - Bulk tag operations
    - Search mappings by tags
    - System vs custom tags
    """
    
    def __init__(self, db: Session, clientdata_db: Session = None):
        self.db = db
        self.clientdata_db = clientdata_db or db
    
    # =========================================================================
    # TAG OPERATIONS
    # =========================================================================
    
    def add_tag(
        self,
        data: MappingTagCreate,
        created_by: str,
    ) -> MappingTag:
        """Add a tag to a mapping."""
        # Check for duplicate
        existing = self._get_existing_tag(
            data.mapping_id,
            data.tag_key,
            data.tag_value,
        )
        if existing:
            return existing
        
        tag = MappingTag(
            mapping_id=data.mapping_id,
            tag_key=data.tag_key,
            tag_value=data.tag_value,
            tag_type=data.tag_type,
            reference_id=data.reference_id,
            reference_type=data.reference_type,
            created_by=created_by,
        )
        
        self.db.add(tag)
        self.db.commit()
        self.db.refresh(tag)
        
        logger.info(
            "mapping_tag_added",
            mapping_id=str(data.mapping_id),
            tag_key=data.tag_key,
        )
        
        return tag
    
    def add_bulk_tags(
        self,
        mapping_id: UUID,
        request: BulkTagRequest,
        created_by: str,
    ) -> List[MappingTag]:
        """Add multiple tags to a mapping."""
        created_tags = []
        
        for tag_data in request.tags:
            # Check for duplicate
            existing = self._get_existing_tag(
                mapping_id,
                tag_data.tag_key,
                tag_data.tag_value,
            )
            if existing:
                created_tags.append(existing)
                continue
            
            tag = MappingTag(
                mapping_id=mapping_id,
                tag_key=tag_data.tag_key,
                tag_value=tag_data.tag_value,
                tag_type=tag_data.tag_type,
                created_by=created_by,
            )
            
            self.db.add(tag)
            self.db.flush()
            created_tags.append(tag)
        
        self.db.commit()
        
        for tag in created_tags:
            self.db.refresh(tag)
        
        return created_tags
    
    def remove_tag(self, tag_id: UUID) -> bool:
        """Remove a tag."""
        tag = self._get_tag(tag_id)
        if not tag:
            return False
        
        self.db.delete(tag)
        self.db.commit()
        
        logger.info(
            "mapping_tag_removed",
            tag_id=str(tag_id),
        )
        
        return True
    
    def remove_tags_by_key(
        self,
        mapping_id: UUID,
        tag_key: str,
    ) -> int:
        """Remove all tags with a specific key from a mapping."""
        tags = self.db.query(MappingTag).filter(
            and_(
                MappingTag.mapping_id == mapping_id,
                MappingTag.tag_key == tag_key,
            )
        ).all()
        
        for tag in tags:
            self.db.delete(tag)
        
        self.db.commit()
        
        return len(tags)
    
    # =========================================================================
    # QUERIES
    # =========================================================================
    
    def get_tags_for_mapping(
        self,
        mapping_id: UUID,
        tag_type: Optional[str] = None,
    ) -> List[MappingTag]:
        """Get all tags for a mapping."""
        query = self.db.query(MappingTag).filter(
            MappingTag.mapping_id == mapping_id
        )
        
        if tag_type:
            query = query.filter(MappingTag.tag_type == tag_type)
        
        return query.order_by(MappingTag.tag_key).all()
    
    def find_mappings_by_tag(
        self,
        project_id: UUID,
        tag_key: str,
        tag_value: Optional[str] = None,
    ) -> List[UUID]:
        """Find mapping IDs that have a specific tag."""
        from src.models.table_registry_clientdata_models import SourceToLoadMapping

        # Cross-DB: get mapping IDs for this project from Client Data DB
        project_mapping_ids = [
            row[0] for row in self.clientdata_db.query(SourceToLoadMapping.id).filter(
                SourceToLoadMapping.project_id == project_id
            ).all()
        ]

        if not project_mapping_ids:
            return []

        query = self.db.query(MappingTag.mapping_id).filter(
            and_(
                MappingTag.mapping_id.in_(project_mapping_ids),
                MappingTag.tag_key == tag_key,
            )
        )

        if tag_value:
            query = query.filter(MappingTag.tag_value == tag_value)

        results = query.all()
        return [row[0] for row in results]
    
    def get_all_tag_keys(self, project_id: UUID) -> List[str]:
        """Get all unique tag keys used in a project."""
        from src.models.table_registry_clientdata_models import SourceToLoadMapping

        # Cross-DB: get mapping IDs for this project from Client Data DB
        project_mapping_ids = [
            row[0] for row in self.clientdata_db.query(SourceToLoadMapping.id).filter(
                SourceToLoadMapping.project_id == project_id
            ).all()
        ]

        if not project_mapping_ids:
            return []

        results = self.db.query(MappingTag.tag_key).distinct().filter(
            MappingTag.mapping_id.in_(project_mapping_ids)
        ).order_by(MappingTag.tag_key).all()

        return [row[0] for row in results]
    
    def get_tag_values_for_key(
        self,
        project_id: UUID,
        tag_key: str,
    ) -> List[str]:
        """Get all unique values for a tag key in a project."""
        from src.models.table_registry_clientdata_models import SourceToLoadMapping

        # Cross-DB: get mapping IDs for this project from Client Data DB
        project_mapping_ids = [
            row[0] for row in self.clientdata_db.query(SourceToLoadMapping.id).filter(
                SourceToLoadMapping.project_id == project_id
            ).all()
        ]

        if not project_mapping_ids:
            return []

        results = self.db.query(MappingTag.tag_value).distinct().filter(
            and_(
                MappingTag.mapping_id.in_(project_mapping_ids),
                MappingTag.tag_key == tag_key,
                MappingTag.tag_value.isnot(None),
            )
        ).order_by(MappingTag.tag_value).all()

        return [row[0] for row in results]
    
    # =========================================================================
    # SYSTEM TAGS
    # =========================================================================
    
    def set_entity_type_tag(
        self,
        mapping_id: UUID,
        entity_type_id: UUID,
        entity_type_name: str,
        created_by: str,
    ) -> MappingTag:
        """Set the entity_type system tag for a mapping."""
        # Remove existing entity_type tag
        self.remove_tags_by_key(mapping_id, 'entity_type')
        
        # Add new tag
        tag = MappingTag(
            mapping_id=mapping_id,
            tag_key='entity_type',
            tag_value=entity_type_name,
            tag_type='system',
            reference_id=entity_type_id,
            reference_type='entity_type',
            created_by=created_by,
        )
        
        self.db.add(tag)
        self.db.commit()
        self.db.refresh(tag)
        
        return tag
    
    def set_erp_module_tag(
        self,
        mapping_id: UUID,
        erp_module_id: UUID,
        erp_module_name: str,
        created_by: str,
    ) -> MappingTag:
        """Set the erp_module system tag for a mapping."""
        self.remove_tags_by_key(mapping_id, 'erp_module')
        
        tag = MappingTag(
            mapping_id=mapping_id,
            tag_key='erp_module',
            tag_value=erp_module_name,
            tag_type='system',
            reference_id=erp_module_id,
            reference_type='erp_module',
            created_by=created_by,
        )
        
        self.db.add(tag)
        self.db.commit()
        self.db.refresh(tag)
        
        return tag
    
    # =========================================================================
    # HELPER METHODS
    # =========================================================================
    
    def _get_tag(self, tag_id: UUID) -> Optional[MappingTag]:
        """Get a tag by ID."""
        return self.db.query(MappingTag).filter(
            MappingTag.id == tag_id
        ).first()
    
    def _get_existing_tag(
        self,
        mapping_id: UUID,
        tag_key: str,
        tag_value: Optional[str],
    ) -> Optional[MappingTag]:
        """Check if a tag already exists."""
        query = self.db.query(MappingTag).filter(
            and_(
                MappingTag.mapping_id == mapping_id,
                MappingTag.tag_key == tag_key,
            )
        )
        
        if tag_value:
            query = query.filter(MappingTag.tag_value == tag_value)
        else:
            query = query.filter(MappingTag.tag_value.is_(None))
        
        return query.first()
