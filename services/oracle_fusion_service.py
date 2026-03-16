"""
Oracle Fusion Loader Service Layer

Business logic for Oracle Fusion Loader operations.
Handles CRUD operations, validation, and task orchestration.

Location: services/oracle_fusion_service.py
"""
import logging
from typing import List, Optional, Dict, Any
from uuid import UUID
from datetime import datetime

logger = logging.getLogger(__name__)

from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc, text

from src.models.oracle_fusion_models import (
    OracleFusionEndpoint,
    OracleFusionSchema,
    OracleFusionLoadExecution,
    OracleFusionLoadDetail,
    OracleFusionReferenceData,
    OracleFusionValidationIssue,
    OracleFusionEndpointTest,
)
from src.models.organization_models import ERPSystem, ERPModule, EntityType
from src.models.wave_entity_assignment import WaveEntityAssignment
from schemas.oracle_fusion_schemas import (
    OracleFusionEndpointCreate,
    OracleFusionEndpointUpdate,
    BulkLoadRequest,
    SchemaExtractionRequest,
    PromoteToReferenceRequest,
)


class OracleFusionService:
    """Service layer for Oracle Fusion Loader operations."""
    
    # ========================================
    # Endpoint Management (CRUD)
    # ========================================
    
    @staticmethod
    def create_endpoint(
        db: Session,
        endpoint_data: OracleFusionEndpointCreate,
        created_by: str = "system"
    ) -> OracleFusionEndpoint:
        """
        Create a new Oracle Fusion endpoint configuration.
        
        Args:
            db: Database session
            endpoint_data: Endpoint configuration data
            created_by: User creating the endpoint
            
        Returns:
            Created endpoint instance
            
        Raises:
            ValueError: If endpoint_code already exists
        """
        # Check if endpoint_code already exists
        existing = db.query(OracleFusionEndpoint).filter(
            OracleFusionEndpoint.endpoint_code == endpoint_data.endpoint_code
        ).first()
        
        if existing:
            raise ValueError(f"Endpoint with code '{endpoint_data.endpoint_code}' already exists")
        
        # Create endpoint
        endpoint = OracleFusionEndpoint(
            **endpoint_data.model_dump(exclude={'created_by'}),
            created_by=created_by
        )
        
        db.add(endpoint)
        db.commit()
        db.refresh(endpoint)
        
        return endpoint
    
    @staticmethod
    def get_endpoint_by_id(db: Session, endpoint_id: UUID) -> Optional[OracleFusionEndpoint]:
        """Get endpoint by ID."""
        return db.query(OracleFusionEndpoint).filter(
            OracleFusionEndpoint.id == endpoint_id
        ).first()
    
    @staticmethod
    def get_endpoint_by_code(db: Session, endpoint_code: str) -> Optional[OracleFusionEndpoint]:
        """Get endpoint by code."""
        return db.query(OracleFusionEndpoint).filter(
            OracleFusionEndpoint.endpoint_code == endpoint_code
        ).first()
    
    @staticmethod
    def list_endpoints(
        db: Session,
        skip: int = 0,
        limit: int = 100,
        protocol: Optional[str] = None,
        is_active: Optional[bool] = None,
        entity_type_id: Optional[UUID] = None,
        project_id: Optional[UUID] = None,
        erp_system_id: Optional[UUID] = None,
        erp_module_id: Optional[UUID] = None,
        wave_id: Optional[UUID] = None,
    ) -> List[OracleFusionEndpoint]:
        """
        List endpoints with optional filters.

        Args:
            db: Database session
            skip: Number of records to skip
            limit: Maximum number of records to return
            protocol: Filter by protocol (REST/SOAP)
            is_active: Filter by active status
            entity_type_id: Filter by entity type
            project_id: Filter by project
            erp_system_id: Filter by ERP system
            wave_id: Filter by wave (only entities assigned to this wave)

        Returns:
            List of endpoints
        """
        query = db.query(OracleFusionEndpoint)

        if protocol:
            query = query.filter(OracleFusionEndpoint.protocol == protocol)

        if is_active is not None:
            query = query.filter(OracleFusionEndpoint.is_active == is_active)

        if entity_type_id:
            query = query.filter(OracleFusionEndpoint.entity_type_id == entity_type_id)

        if project_id:
            query = query.filter(or_(
                OracleFusionEndpoint.project_id == project_id,
                OracleFusionEndpoint.project_id.is_(None),
            ))

        if erp_system_id:
            query = query.filter(OracleFusionEndpoint.erp_system_id == erp_system_id)

        if erp_module_id:
            query = query.filter(OracleFusionEndpoint.erp_module_id == erp_module_id)

        if wave_id:
            # Filter to only endpoints whose entity_type_id is assigned to this wave
            wave_entity_ids = db.query(WaveEntityAssignment.entity_type_id).filter(
                WaveEntityAssignment.wave_id == wave_id,
                WaveEntityAssignment.status == "active",
            ).scalar_subquery()
            query = query.filter(OracleFusionEndpoint.entity_type_id.in_(wave_entity_ids))

        return query.order_by(OracleFusionEndpoint.created_at.desc()).offset(skip).limit(limit).all()
    
    @staticmethod
    def update_endpoint(
        db: Session,
        endpoint_id: UUID,
        endpoint_data: OracleFusionEndpointUpdate
    ) -> Optional[OracleFusionEndpoint]:
        """
        Update endpoint configuration.
        
        Args:
            db: Database session
            endpoint_id: Endpoint ID to update
            endpoint_data: Update data
            
        Returns:
            Updated endpoint or None if not found
        """
        endpoint = db.query(OracleFusionEndpoint).filter(
            OracleFusionEndpoint.id == endpoint_id
        ).first()
        
        if not endpoint:
            return None
        
        # Update only provided fields
        update_data = endpoint_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(endpoint, field, value)
        
        db.commit()
        db.refresh(endpoint)
        
        return endpoint
    
    @staticmethod
    def delete_endpoint(db: Session, endpoint_id: UUID) -> bool:
        """
        Delete endpoint configuration.
        
        Args:
            db: Database session
            endpoint_id: Endpoint ID to delete
            
        Returns:
            True if deleted, False if not found
        """
        endpoint = db.query(OracleFusionEndpoint).filter(
            OracleFusionEndpoint.id == endpoint_id
        ).first()
        
        if not endpoint:
            return False
        
        db.delete(endpoint)
        db.commit()
        
        return True
    
    # ========================================
    # Endpoint Summary (Project Settings)
    # ========================================

    @staticmethod
    def get_endpoint_summary(
        db: Session,
        project_id: UUID,
        erp_system_id: Optional[UUID] = None,
        wave_id: Optional[UUID] = None,
    ) -> Dict[str, Any]:
        """
        Get hierarchical summary of configured endpoints for a project.

        Returns module → entity → sub-entity tree with endpoint counts.
        When wave_id is provided, only entities assigned to that wave are included.
        """
        from sqlalchemy import func

        # Determine which ERP system to summarise
        if not erp_system_id:
            # Default to first ERP system linked to project
            from src.models.platform_models import ProjectERPSystem
            pes = db.query(ProjectERPSystem).filter(
                ProjectERPSystem.project_id == project_id
            ).first()
            if not pes:
                return {
                    "project_id": str(project_id),
                    "erp_system": None,
                    "modules": [],
                    "total_endpoints": 0,
                }
            erp_system_id = pes.erp_system_id

        erp_system = db.query(ERPSystem).filter(ERPSystem.id == erp_system_id).first()
        if not erp_system:
            return {
                "project_id": str(project_id),
                "erp_system": None,
                "modules": [],
                "total_endpoints": 0,
            }

        # Build set of allowed entity_type_ids when wave filtering is active.
        # Auto-include sub-entities of assigned parent entities so the full
        # hierarchy is visible when a root entity is assigned to the wave.
        allowed_entity_ids: Optional[set] = None
        if wave_id:
            rows = db.query(WaveEntityAssignment.entity_type_id).filter(
                WaveEntityAssignment.wave_id == wave_id,
                WaveEntityAssignment.status == "active",
            ).all()
            allowed_entity_ids = {str(r[0]) for r in rows}

            # Also include children of assigned parent entities
            if allowed_entity_ids:
                child_rows = db.query(EntityType.id).filter(
                    EntityType.parent_entity_type_id.in_(allowed_entity_ids),
                    EntityType.is_active == True,
                ).all()
                for cr in child_rows:
                    allowed_entity_ids.add(str(cr[0]))

        # Get all endpoints for this project + ERP system
        # Include both project-specific AND global (seeded) endpoints
        endpoint_query = db.query(OracleFusionEndpoint).filter(
            or_(
                OracleFusionEndpoint.project_id == project_id,
                OracleFusionEndpoint.project_id.is_(None),
            ),
            OracleFusionEndpoint.erp_system_id == erp_system_id,
        )
        if allowed_entity_ids is not None:
            endpoint_query = endpoint_query.filter(
                OracleFusionEndpoint.entity_type_id.in_(allowed_entity_ids)
            )
        endpoints = endpoint_query.all()

        # Build entity_type_id → endpoints lookup
        entity_endpoints: Dict[str, list] = {}
        for ep in endpoints:
            key = str(ep.entity_type_id) if ep.entity_type_id else "__none__"
            entity_endpoints.setdefault(key, []).append(ep)

        # Get all modules for this ERP system that have at least one entity type
        # (leaf modules like FIN, PROC, PPM, SCM, HCM — not abstract parents)
        all_modules = db.query(ERPModule).filter(
            ERPModule.erp_system_id == erp_system_id,
        ).order_by(ERPModule.module_code).all()

        module_ids_with_entities = set()
        all_entity_types = db.query(EntityType).filter(
            EntityType.erp_module_id.in_([m.id for m in all_modules])
        ).all()

        # When wave filtering, restrict entity types to the allowed set
        if allowed_entity_ids is not None:
            all_entity_types = [et for et in all_entity_types if str(et.id) in allowed_entity_ids]

        for et in all_entity_types:
            module_ids_with_entities.add(et.erp_module_id)

        modules = [m for m in all_modules if m.id in module_ids_with_entities]

        total_endpoints = len(endpoints)
        module_summaries = []

        for mod in modules:
            # Get root entities for this module
            root_entities = db.query(EntityType).filter(
                EntityType.erp_module_id == mod.id,
                EntityType.parent_entity_type_id.is_(None),
            ).order_by(EntityType.entity_code).all()

            # Filter by wave when active
            if allowed_entity_ids is not None:
                root_entities = [e for e in root_entities if str(e.id) in allowed_entity_ids]

            module_endpoint_count = 0
            entity_summaries = []

            for ent in root_entities:
                ent_eps = entity_endpoints.get(str(ent.id), [])
                # Get sub-entities
                sub_entities = db.query(EntityType).filter(
                    EntityType.parent_entity_type_id == ent.id,
                ).order_by(EntityType.entity_code).all()

                # Filter sub-entities by wave when active
                if allowed_entity_ids is not None:
                    sub_entities = [s for s in sub_entities if str(s.id) in allowed_entity_ids]

                sub_summaries = []
                for sub in sub_entities:
                    sub_eps = entity_endpoints.get(str(sub.id), [])
                    sub_summaries.append({
                        "entity_type_id": str(sub.id),
                        "entity_name": sub.entity_name,
                        "entity_code": sub.entity_code,
                        "level": sub.level or 2,
                        "endpoint_count": len(sub_eps),
                        "endpoints": sub_eps,
                        "sub_entities": [],
                    })
                    module_endpoint_count += len(sub_eps)

                entity_summaries.append({
                    "entity_type_id": str(ent.id),
                    "entity_name": ent.entity_name,
                    "entity_code": ent.entity_code,
                    "level": ent.level or 1,
                    "endpoint_count": len(ent_eps),
                    "endpoints": ent_eps,
                    "sub_entities": sub_summaries,
                })
                module_endpoint_count += len(ent_eps)

            module_summaries.append({
                "module_id": str(mod.id),
                "module_name": mod.module_name,
                "module_code": mod.module_code,
                "total_endpoints": module_endpoint_count,
                "entities": entity_summaries,
            })

        return {
            "project_id": str(project_id),
            "erp_system": {
                "id": str(erp_system.id),
                "name": erp_system.system_name,
                "system_code": erp_system.system_code,
            },
            "modules": module_summaries,
            "total_endpoints": total_endpoints,
        }

    # ========================================
    # Response Capture Configuration
    # ========================================

    @staticmethod
    def suggest_capture_config(
        db: Session,
        endpoint_id: UUID,
    ) -> Dict[str, Any]:
        """
        Auto-suggest a response capture configuration for an endpoint.

        Uses read_only_fields / writable_fields when available. If those
        columns are NULL (schemas extracted before the classification fix),
        falls back to classifying from schema.fields using the 'updatable'
        flag that the /describe parser already stores.

        Returns a ResponseCaptureSuggestResponse-shaped dict.
        """
        import re

        endpoint = db.query(OracleFusionEndpoint).filter(
            OracleFusionEndpoint.id == endpoint_id
        ).first()
        if not endpoint:
            raise ValueError(f"Endpoint {endpoint_id} not found")

        schema = db.query(OracleFusionSchema).filter(
            OracleFusionSchema.endpoint_code == endpoint.endpoint_code,
            OracleFusionSchema.is_latest == True,
            OracleFusionSchema.extraction_success == True,
        ).order_by(OracleFusionSchema.extraction_timestamp.desc()).first()

        if not schema:
            raise ValueError(
                f"No extracted schema for endpoint '{endpoint.endpoint_code}'. "
                "Run schema extraction first."
            )

        read_only = schema.read_only_fields or []
        writable = schema.writable_fields or []

        # ── Fallback: classify from schema.fields when read_only is empty ──
        if not read_only and schema.fields:
            fields_source = schema.fields
            # schema.fields is a dict keyed by field_name → field_info
            if isinstance(fields_source, dict):
                for fname, finfo in fields_source.items():
                    if not isinstance(finfo, dict):
                        continue
                    field_entry = {
                        'name': fname,
                        'type': finfo.get('data_type', finfo.get('type', 'string')),
                        'required': finfo.get('required', False),
                        'max_length': finfo.get('max_length') or finfo.get('maxLength'),
                        'description': finfo.get('description', finfo.get('title', '')),
                    }
                    updatable = finfo.get('updatable')
                    if updatable is False:
                        read_only.append(field_entry)
                    elif updatable is True:
                        writable.append(field_entry)
                    else:
                        # No updatable flag — use heuristic: fields with
                        # source='describe' that look like IDs are likely read-only
                        writable.append(field_entry)
            elif isinstance(fields_source, list):
                for finfo in fields_source:
                    if not isinstance(finfo, dict):
                        continue
                    fname = finfo.get('field_name', finfo.get('name', ''))
                    field_entry = {
                        'name': fname,
                        'type': finfo.get('data_type', finfo.get('type', 'string')),
                        'required': finfo.get('required', False),
                        'max_length': finfo.get('max_length') or finfo.get('maxLength'),
                        'description': finfo.get('description', finfo.get('title', '')),
                    }
                    updatable = finfo.get('updatable')
                    if updatable is False:
                        read_only.append(field_entry)
                    elif updatable is True:
                        writable.append(field_entry)
                    else:
                        writable.append(field_entry)

            # If still empty (no updatable flags at all — sample-only schema),
            # use ALL fields as potential capture targets so the user sees
            # something rather than 0.
            if not read_only and not writable:
                all_fields = schema.fields
                if isinstance(all_fields, dict):
                    for fname, finfo in all_fields.items():
                        if not isinstance(finfo, dict):
                            finfo = {}
                        read_only.append({
                            'name': fname,
                            'type': finfo.get('data_type', finfo.get('type', 'string')),
                            'required': finfo.get('required', False),
                            'description': finfo.get('description', ''),
                        })

        # Build capture_from_post: read-only ID fields that Oracle generates
        # Heuristic: fields ending in "Id", "Number", "Date" or named "Status"
        id_patterns = re.compile(r'(Id|Number|Code|Status|Name|Date)$', re.IGNORECASE)
        capture_fields = []
        key_field = None
        for field in read_only:
            fname = field.get('name', '')
            if id_patterns.search(fname):
                col_name = re.sub(r'[^a-zA-Z0-9_]', '_', fname).lower()
                is_key = fname.lower().endswith('id') and key_field is None
                capture_fields.append({
                    'response_path': fname,
                    'column_name': col_name,
                    'data_type': 'varchar',
                    'is_key': is_key,
                })
                if is_key:
                    key_field = col_name

        # GET enrichment: suggest fields that are read-only but not IDs
        # (descriptive fields like names, dates, computed values)
        get_enrichment_fields = []
        for field in read_only:
            fname = field.get('name', '')
            col_name = re.sub(r'[^a-zA-Z0-9_]', '_', fname).lower()
            # Skip fields already captured from POST
            already_captured = any(c['response_path'] == fname for c in capture_fields)
            if not already_captured:
                get_enrichment_fields.append({
                    'response_path': fname,
                    'column_name': col_name,
                    'data_type': 'varchar',
                    'is_key': False,
                })

        # Auto-generate reference table name
        code_snake = re.sub(r'[^a-z0-9]+', '_', endpoint.endpoint_code.lower()).strip('_')
        ref_table_name = f"ref_{code_snake}_response"

        # Determine the primary ID field for GET enrichment
        enrichment_id_field = None
        for cf in capture_fields:
            if cf['is_key']:
                enrichment_id_field = cf['response_path']
                break

        suggested_config = {
            'capture_from_post': capture_fields,
            'enrich_via_get': {
                'enabled': len(get_enrichment_fields) > 0,
                'id_field': enrichment_id_field,
                'additional_fields': get_enrichment_fields[:20],  # cap at 20
            },
            'reference_table_name': ref_table_name,
            'key_column': key_field,
            'source_record_link_column': '_src_id',
        }

        return {
            'endpoint_code': endpoint.endpoint_code,
            'endpoint_id': str(endpoint.id),
            'suggested_config': suggested_config,
            'post_response_fields': read_only,
            'get_only_fields': get_enrichment_fields,
            'writable_field_count': len(writable),
            'read_only_field_count': len(read_only),
        }

    # ========================================
    # Schema Extraction
    # ========================================
    
    @staticmethod
    def _resolve_oracle_credentials(
        db: Session,
        extraction_request: SchemaExtractionRequest,
    ) -> tuple:
        """
        Resolve Oracle credentials from stored oracle_api_configs.

        Priority:
        1. Explicit credentials in the request (oracle_username/oracle_password)
        2. Look up active OracleAPIConfig for the project_id
        3. Look up active OracleAPIConfig for the endpoint's project_id
        """
        username = extraction_request.oracle_username
        password = extraction_request.oracle_password

        if username and password:
            return username, password, None

        from src.models.oracle_models import OracleAPIConfig
        from services.oracle_config_service import OracleConfigService

        # Determine project_id from request or from the endpoint record
        project_id = extraction_request.project_id
        if not project_id:
            endpoint = db.query(OracleFusionEndpoint).filter(
                OracleFusionEndpoint.endpoint_code == extraction_request.endpoint_code
            ).first()
            if endpoint:
                project_id = endpoint.project_id

        if not project_id:
            raise ValueError(
                "Cannot resolve Oracle credentials: no project_id provided and "
                "endpoint has no project association. Provide oracle_username/oracle_password explicitly."
            )

        # Find config for the project, filtering by environment if specified
        query = db.query(OracleAPIConfig).filter(
            OracleAPIConfig.project_id == project_id,
        )

        env = extraction_request.oracle_environment
        if env:
            query_env = query.filter(OracleAPIConfig.environment == env.upper())
            config = query_env.filter(OracleAPIConfig.is_active == True).first()
            if not config:
                config = query_env.first()
        else:
            config = query.filter(OracleAPIConfig.is_active == True).first()
            if not config:
                config = query.first()

        if not config:
            raise ValueError(
                f"No Oracle API config found for project {project_id}. "
                "Create one in Project Settings → Oracle Config."
            )

        if not config.username or not config.password_encrypted:
            raise ValueError(
                f"Oracle config '{config.config_name}' has no stored credentials. "
                "Update the config with username and password."
            )

        resolved_username = config.username
        resolved_password = OracleConfigService._decrypt_credential(config.password_encrypted)

        return resolved_username, resolved_password, config

    @staticmethod
    def trigger_schema_extraction(
        db: Session,
        extraction_request: SchemaExtractionRequest,
        user: str = "system"
    ) -> Dict[str, Any]:
        """
        Trigger asynchronous schema extraction task.

        Credentials are resolved from the project's oracle_api_configs table
        unless explicitly provided in the request.

        Args:
            db: Database session
            extraction_request: Schema extraction parameters
            user: User triggering extraction

        Returns:
            Task information
        """
        # Resolve credentials from stored config
        username, password, oracle_config = OracleFusionService._resolve_oracle_credentials(
            db, extraction_request
        )

        # Resolve template URL placeholders using the Oracle config
        endpoint_url = extraction_request.endpoint_url
        if oracle_config:
            pod_url = (oracle_config.instance_url or '').rstrip('/')
            rest_ver = getattr(oracle_config, 'rest_api_version', None) or getattr(oracle_config, 'api_version_path', None) or 'latest'
            endpoint_url = endpoint_url.replace('{pod_base_url}', pod_url).replace('{rest_version}', rest_ver)
            # If URL is still a relative path (no scheme), prepend the pod base URL
            if pod_url and endpoint_url.startswith('/'):
                endpoint_url = pod_url + endpoint_url
        # Also resolve from request-level oracle_pod_url if provided
        if extraction_request.oracle_pod_url:
            req_pod = extraction_request.oracle_pod_url.rstrip('/')
            if '{pod_base_url}' in endpoint_url:
                endpoint_url = endpoint_url.replace('{pod_base_url}', req_pod)
            elif endpoint_url.startswith('/'):
                endpoint_url = req_pod + endpoint_url

        logger.info(f"Resolved endpoint URL: {endpoint_url}")

        # Import actual task based on protocol
        if extraction_request.protocol == 'REST':
            from src.workers.tasks.oracle_fusion.schema_tasks import extract_rest_schema

            task = extract_rest_schema.delay(
                endpoint_url=endpoint_url,
                endpoint_code=extraction_request.endpoint_code,
                username=username,
                password=password
            )
        else:  # SOAP
            from src.workers.tasks.oracle_fusion.schema_tasks import extract_soap_schema

            task = extract_soap_schema.delay(
                wsdl_url=endpoint_url,
                endpoint_code=extraction_request.endpoint_code,
                operation=extraction_request.soap_operation or '',
                username=username,
                password=password
            )

        return {
            'task_id': task.id,
            'status': 'pending',
            'endpoint_code': extraction_request.endpoint_code,
            'message': 'Schema extraction task queued',
            'created_by': user
        }
    
    @staticmethod
    def get_latest_schema(db: Session, endpoint_code: str) -> Optional[OracleFusionSchema]:
        """Get latest schema for endpoint."""
        return db.query(OracleFusionSchema).filter(
            and_(
                OracleFusionSchema.endpoint_code == endpoint_code,
                OracleFusionSchema.is_latest == True
            )
        ).first()
    
    @staticmethod
    def list_schemas(
        db: Session,
        endpoint_code: Optional[str] = None,
        skip: int = 0,
        limit: int = 100
    ) -> List[OracleFusionSchema]:
        """List schemas with optional endpoint filter."""
        query = db.query(OracleFusionSchema)
        
        if endpoint_code:
            query = query.filter(OracleFusionSchema.endpoint_code == endpoint_code)
        
        return query.order_by(desc(OracleFusionSchema.extraction_timestamp)).offset(skip).limit(limit).all()
    
    # ========================================
    # Data Fetch (Preview Records from Oracle)
    # ========================================

    @staticmethod
    def fetch_oracle_data(
        db: Session,
        fetch_request,
    ) -> Dict[str, Any]:
        """
        Fetch data from Oracle Fusion REST endpoint.

        Uses the same credential resolution as schema extraction.
        Returns actual records from the endpoint for preview purposes.
        """
        import requests as http_requests
        from requests.auth import HTTPBasicAuth
        from schemas.oracle_fusion_schemas import SchemaExtractionRequest

        # Build a SchemaExtractionRequest-like object for credential resolution
        cred_request = SchemaExtractionRequest(
            endpoint_url=fetch_request.endpoint_url,
            protocol='REST',
            endpoint_code=fetch_request.endpoint_code,
            project_id=fetch_request.project_id,
            oracle_environment=fetch_request.oracle_environment,
            oracle_pod_url=fetch_request.oracle_pod_url,
        )
        username, password, oracle_config = OracleFusionService._resolve_oracle_credentials(
            db, cred_request
        )

        # Resolve template URL
        endpoint_url = fetch_request.endpoint_url
        if oracle_config:
            pod_url = oracle_config.instance_url or ''
            rest_ver = (
                getattr(oracle_config, 'rest_api_version', None)
                or getattr(oracle_config, 'api_version_path', None)
                or 'latest'
            )
            endpoint_url = endpoint_url.replace('{pod_base_url}', pod_url).replace('{rest_version}', rest_ver)
        if fetch_request.oracle_pod_url and '{pod_base_url}' in endpoint_url:
            endpoint_url = endpoint_url.replace('{pod_base_url}', fetch_request.oracle_pod_url)

        logger.info(f"Fetching Oracle data from {endpoint_url} (limit={fetch_request.limit}, offset={fetch_request.offset})")

        # If only_count, use limit=0 — single request
        if fetch_request.only_count:
            try:
                resp = http_requests.get(
                    endpoint_url,
                    auth=HTTPBasicAuth(username, password),
                    params={'limit': 0, 'offset': 0, 'totalResults': 'true'},
                    timeout=60,
                    headers={'Accept': 'application/json'},
                )
                resp.raise_for_status()
                data = resp.json()
                from datetime import datetime
                return {
                    'endpoint_code': fetch_request.endpoint_code,
                    'total_results': data.get('totalResults'),
                    'count': 0,
                    'has_more': False,
                    'items': [],
                    'fetched_at': datetime.utcnow().isoformat(),
                }
            except Exception as e:
                logger.error(f"Oracle data count fetch failed: {e}")
                return {'endpoint_code': fetch_request.endpoint_code, 'error': str(e), 'items': []}

        # Oracle REST APIs cap responses at ~500 records per page.
        # Loop through pages to accumulate up to the requested limit.
        ORACLE_PAGE_SIZE = 500
        requested_limit = fetch_request.limit
        current_offset = fetch_request.offset
        all_items: list = []
        total_results = None
        has_more = True

        try:
            while has_more and len(all_items) < requested_limit:
                page_limit = min(ORACLE_PAGE_SIZE, requested_limit - len(all_items))
                params: Dict[str, Any] = {
                    'limit': page_limit,
                    'offset': current_offset,
                    'totalResults': 'true',
                }

                resp = http_requests.get(
                    endpoint_url,
                    auth=HTTPBasicAuth(username, password),
                    params=params,
                    timeout=120,
                    headers={'Accept': 'application/json'},
                )
                resp.raise_for_status()
                data = resp.json()

                page_items = data.get('items', [])
                all_items.extend(page_items)

                # Capture total from first page
                if total_results is None:
                    total_results = data.get('totalResults')

                has_more = bool(data.get('hasMore', False))
                current_offset += len(page_items)

                logger.info(
                    f"Oracle fetch page: got {len(page_items)} items "
                    f"(accumulated {len(all_items)}/{requested_limit}, "
                    f"total={total_results}, hasMore={has_more})"
                )

                # Safety: if Oracle returned 0 items, stop to prevent infinite loop
                if len(page_items) == 0:
                    break

            from datetime import datetime
            return {
                'endpoint_code': fetch_request.endpoint_code,
                'total_results': total_results,
                'count': len(all_items),
                'has_more': has_more and len(all_items) < (total_results or 0),
                'items': all_items,
                'fetched_at': datetime.utcnow().isoformat(),
            }
        except Exception as e:
            logger.error(f"Oracle data fetch failed: {e}")
            # Return partial results if we have any
            if all_items:
                from datetime import datetime
                return {
                    'endpoint_code': fetch_request.endpoint_code,
                    'total_results': total_results,
                    'count': len(all_items),
                    'has_more': True,
                    'items': all_items,
                    'fetched_at': datetime.utcnow().isoformat(),
                    'error': f"Partial fetch ({len(all_items)} records): {str(e)}",
                }
            return {
                'endpoint_code': fetch_request.endpoint_code,
                'error': str(e),
                'items': [],
            }

    # ========================================
    # Load Orchestration
    # ========================================

    @staticmethod
    def trigger_bulk_load(
        db: Session,
        load_request: BulkLoadRequest,
        user: str = "system"
    ) -> Dict[str, Any]:
        """
        Trigger asynchronous bulk load task.
        
        Args:
            db: Database session
            load_request: Load parameters
            user: User triggering load
            
        Returns:
            Execution information
        """
        # Verify endpoint exists
        endpoint = db.query(OracleFusionEndpoint).filter(
            OracleFusionEndpoint.endpoint_code == load_request.endpoint_code
        ).first()
        
        if not endpoint:
            raise ValueError(f"Endpoint '{load_request.endpoint_code}' not found")
        
        # Create load execution record
        execution = OracleFusionLoadExecution(
            endpoint_id=endpoint.id,
            dataset_version_id=load_request.dataset_version_id,
            project_id=load_request.project_id,
            batch_id=load_request.batch_id,
            execution_mode=load_request.execution_mode,
            thread_count=load_request.thread_count,
            oracle_environment=load_request.oracle_environment,
            oracle_pod_url=load_request.oracle_pod_url,
            oracle_username=load_request.oracle_username,
            status='pending',
            initiated_by=user
        )
        
        db.add(execution)
        db.commit()
        db.refresh(execution)
        
        # Trigger actual load task (modern execution path)
        from src.workers.tasks.oracle_fusion.load_execution_task import execute_oracle_load_task

        task = execute_oracle_load_task.delay(execution_id=str(execution.id))
        
        # Update execution with task ID
        execution.celery_task_id = task.id
        db.commit()
        
        return {
            'execution_id': str(execution.id),
            'task_id': task.id,
            'status': execution.status,
            'endpoint_code': load_request.endpoint_code,
            'message': 'Load task queued successfully'
        }
    
    @staticmethod
    def get_load_execution(db: Session, execution_id: UUID) -> Optional[OracleFusionLoadExecution]:
        """Get load execution by ID."""
        return db.query(OracleFusionLoadExecution).filter(
            OracleFusionLoadExecution.id == execution_id
        ).first()
    
    @staticmethod
    def list_load_executions(
        db: Session,
        endpoint_id: Optional[UUID] = None,
        project_id: Optional[UUID] = None,
        status: Optional[str] = None,
        skip: int = 0,
        limit: int = 100
    ) -> List[OracleFusionLoadExecution]:
        """List load executions with optional filters."""
        query = db.query(OracleFusionLoadExecution)
        
        if endpoint_id:
            query = query.filter(OracleFusionLoadExecution.endpoint_id == endpoint_id)
        
        if project_id:
            query = query.filter(OracleFusionLoadExecution.project_id == project_id)
        
        if status:
            query = query.filter(OracleFusionLoadExecution.status == status)
        
        return query.order_by(desc(OracleFusionLoadExecution.created_at)).offset(skip).limit(limit).all()
    
    @staticmethod
    def get_load_details(
        db: Session,
        execution_id: UUID,
        skip: int = 0,
        limit: int = 100
    ) -> List[OracleFusionLoadDetail]:
        """Get detailed load records for an execution."""
        return db.query(OracleFusionLoadDetail).filter(
            OracleFusionLoadDetail.execution_id == execution_id
        ).order_by(OracleFusionLoadDetail.created_at).offset(skip).limit(limit).all()
    
    # ========================================
    # Validation
    # ========================================
    
    @staticmethod
    def validate_endpoint_configuration(
        db: Session,
        endpoint_id: UUID
    ) -> Dict[str, Any]:
        """
        Validate endpoint configuration.
        
        Args:
            db: Database session
            endpoint_id: Endpoint ID to validate
            
        Returns:
            Validation results
        """
        endpoint = db.query(OracleFusionEndpoint).filter(
            OracleFusionEndpoint.id == endpoint_id
        ).first()
        
        if not endpoint:
            raise ValueError(f"Endpoint with ID '{endpoint_id}' not found")
        
        validation_issues = []
        
        # Validate protocol-specific fields
        if endpoint.protocol == 'REST':
            if not endpoint.rest_endpoint_url:
                validation_issues.append("REST endpoint URL is required")
            if not endpoint.rest_method:
                validation_issues.append("REST method is required")
        elif endpoint.protocol == 'SOAP':
            if not endpoint.soap_service_url:
                validation_issues.append("SOAP service URL is required")
            if not endpoint.soap_operation:
                validation_issues.append("SOAP operation is required")
        
        # Validate field mappings
        if not endpoint.field_mappings:
            validation_issues.append("Field mappings are required")
        
        # Validate clientdata table
        if not endpoint.clientdata_table_name:
            validation_issues.append("Client data table name is required")
        
        is_valid = len(validation_issues) == 0
        
        return {
            'endpoint_id': str(endpoint_id),
            'endpoint_code': endpoint.endpoint_code,
            'is_valid': is_valid,
            'validation_issues': validation_issues,
            'validated_at': datetime.utcnow().isoformat()
        }
    
    @staticmethod
    def trigger_endpoint_test(
        db: Session,
        endpoint_id: UUID,
        test_payload: Dict[str, Any],
        user: str = "system"
    ) -> Dict[str, Any]:
        """
        Trigger endpoint connectivity test.
        
        Args:
            db: Database session
            endpoint_id: Endpoint to test
            test_payload: Test payload
            user: User triggering test
            
        Returns:
            Test task information
        """
        endpoint = db.query(OracleFusionEndpoint).filter(
            OracleFusionEndpoint.id == endpoint_id
        ).first()
        
        if not endpoint:
            raise ValueError(f"Endpoint with ID '{endpoint_id}' not found")
        
        # Trigger actual validation task
        from src.workers.tasks.oracle_fusion.validation_tasks import test_endpoint_connectivity
        
        task = test_endpoint_connectivity.delay(
            endpoint_id=str(endpoint_id),
            test_payload=test_payload
        )
        
        return {
            'task_id': task.id,
            'status': 'pending',
            'endpoint_code': endpoint.endpoint_code,
            'message': 'Endpoint test task queued'
        }
    
    @staticmethod
    def list_validation_issues(
        db: Session,
        endpoint_id: Optional[UUID] = None,
        severity: Optional[str] = None,
        status: Optional[str] = None,
        skip: int = 0,
        limit: int = 100
    ) -> List[OracleFusionValidationIssue]:
        """List validation issues with optional filters."""
        query = db.query(OracleFusionValidationIssue)
        
        if endpoint_id:
            query = query.filter(OracleFusionValidationIssue.endpoint_id == endpoint_id)
        
        if severity:
            query = query.filter(OracleFusionValidationIssue.severity == severity)
        
        if status:
            query = query.filter(OracleFusionValidationIssue.issue_status == status)
        
        return query.order_by(desc(OracleFusionValidationIssue.detected_at)).offset(skip).limit(limit).all()
    
    # ========================================
    # Reference Data
    # ========================================
    
    @staticmethod
    def get_reference_data(
        db: Session,
        endpoint_code: str,
        source_record_id: str
    ) -> Optional[OracleFusionReferenceData]:
        """Get Oracle reference data for a source record."""
        return db.query(OracleFusionReferenceData).filter(
            and_(
                OracleFusionReferenceData.endpoint_code == endpoint_code,
                OracleFusionReferenceData.source_record_id == source_record_id,
                OracleFusionReferenceData.is_active == True
            )
        ).first()
    
    @staticmethod
    def list_reference_data(
        db: Session,
        endpoint_code: Optional[str] = None,
        entity_type: Optional[str] = None,
        project_id: Optional[UUID] = None,
        skip: int = 0,
        limit: int = 100
    ) -> List[OracleFusionReferenceData]:
        """List reference data with optional filters."""
        query = db.query(OracleFusionReferenceData).filter(
            OracleFusionReferenceData.is_active == True
        )
        
        if endpoint_code:
            query = query.filter(OracleFusionReferenceData.endpoint_code == endpoint_code)
        
        if entity_type:
            query = query.filter(OracleFusionReferenceData.entity_type == entity_type)
        
        if project_id:
            query = query.filter(OracleFusionReferenceData.project_id == project_id)
        
        return query.order_by(desc(OracleFusionReferenceData.created_at)).offset(skip).limit(limit).all()

    # ========================================
    # Promote Oracle Data to Reference Table
    # ========================================

    @staticmethod
    def promote_data_to_reference_table(
        db: Session,
        clientdata_db: Session,
        promote_request: PromoteToReferenceRequest,
    ) -> Dict[str, Any]:
        """
        Promote fetched Oracle data to a permanent reference table in Client Data DB.

        1. Generate sanitized table name
        2. CREATE TABLE with all TEXT columns
        3. Bulk INSERT rows
        4. Register in reference_table_definitions
        5. Return reference_table_id + stats
        """
        import re
        import uuid

        # Generate table name
        code_snake = re.sub(r'[^a-z0-9]+', '_', promote_request.endpoint_code.lower()).strip('_')
        date_suffix = datetime.utcnow().strftime('%Y%m%d')
        table_name = promote_request.table_name_override or f"ref_{code_snake}_{date_suffix}"
        # Sanitize table name
        table_name = re.sub(r'[^a-z0-9_]', '', table_name.lower())[:100]

        column_names = promote_request.column_names
        items = promote_request.items

        if not column_names or not items:
            return {
                'success': False,
                'reference_table_id': None,
                'table_name': table_name,
                'row_count': 0,
                'column_count': 0,
                'error_message': 'No data to promote',
            }

        try:
            # Build column definitions — all TEXT NULL (raw data preserved)
            col_defs_sql = ', '.join([f'"{c}" TEXT NULL' for c in column_names])
            create_sql = f'CREATE TABLE IF NOT EXISTS "{table_name}" (_ref_row_num SERIAL PRIMARY KEY, {col_defs_sql})'
            clientdata_db.execute(text(create_sql))
            clientdata_db.flush()

            # Bulk INSERT
            if items:
                placeholders = ', '.join([f':col_{i}' for i in range(len(column_names))])
                col_list = ', '.join([f'"{c}"' for c in column_names])
                insert_sql = f'INSERT INTO "{table_name}" ({col_list}) VALUES ({placeholders})'

                for row in items:
                    params = {}
                    for i, col in enumerate(column_names):
                        val = row.get(col)
                        if val is not None and not isinstance(val, str):
                            # Nested objects → JSON string
                            if isinstance(val, (dict, list)):
                                import json
                                val = json.dumps(val)
                            else:
                                val = str(val)
                        params[f'col_{i}'] = val
                    clientdata_db.execute(text(insert_sql), params)

            # Build column definitions JSONB for the registry
            col_defs_json = [
                {
                    'name': col,
                    'data_type': 'TEXT',
                    'is_nullable': True,
                    'ordinal_position': i + 1,
                }
                for i, col in enumerate(column_names)
            ]

            # Register in reference_table_definitions
            ref_id = str(uuid.uuid4())
            import json
            register_sql = text("""
                INSERT INTO reference_table_definitions (
                    id, table_name, display_name, description,
                    reference_type, source_object_name,
                    column_definitions, key_columns,
                    column_count, row_count,
                    extraction_status, last_extracted_at,
                    table_version, project_id,
                    is_active, created_at, updated_at
                ) VALUES (
                    :id, :table_name, :display_name, :description,
                    'oracle_data', :source_object_name,
                    :column_definitions, '[]'::jsonb,
                    :column_count, :row_count,
                    'completed', NOW(),
                    'v1', :project_id,
                    true, NOW(), NOW()
                )
            """)
            clientdata_db.execute(register_sql, {
                'id': ref_id,
                'table_name': table_name,
                'display_name': promote_request.display_name or promote_request.endpoint_code,
                'description': promote_request.description or f'Reference data from {promote_request.endpoint_url}',
                'source_object_name': promote_request.endpoint_code,
                'column_definitions': json.dumps(col_defs_json),
                'column_count': len(column_names),
                'row_count': len(items),
                'project_id': str(promote_request.project_id) if promote_request.project_id else None,
            })

            clientdata_db.commit()

            return {
                'success': True,
                'reference_table_id': ref_id,
                'table_name': table_name,
                'row_count': len(items),
                'column_count': len(column_names),
                'error_message': None,
            }

        except Exception as e:
            clientdata_db.rollback()
            logger.error(f"Failed to promote data to reference table: {e}")
            return {
                'success': False,
                'reference_table_id': None,
                'table_name': table_name,
                'row_count': 0,
                'column_count': 0,
                'error_message': str(e),
            }
