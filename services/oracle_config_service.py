"""
Oracle Config Service
Business logic for Oracle API configuration management
"""
from typing import List, Optional, Dict, Any
from uuid import UUID
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import or_
from fastapi import HTTPException, status
import logging

from src.models.oracle_models import OracleAPIConfig
from schemas.oracle_config_schemas import (
    OracleAPIConfigCreate,
    OracleAPIConfigUpdate,
    TestConnectionResponse,
    AuthenticateResponse,
    OracleMetadataResponse
)

logger = logging.getLogger(__name__)


class OracleConfigService:
    """Service for managing Oracle API configurations"""
    
    def __init__(self, db: Session):
        self.db = db
    
    # ========================================================================
    # CRUD Operations
    # ========================================================================
    
    @staticmethod
    def create_config(
        db: Session,
        config: OracleAPIConfigCreate,
        user_id: str
    ) -> OracleAPIConfig:
        """
        Create a new Oracle API configuration
        
        Args:
            db: Database session
            config: Configuration data
            user_id: User creating the config
            
        Returns:
            Created OracleAPIConfig
            
        Raises:
            HTTPException: If config already exists or validation fails
        """
        # Check for duplicate
        existing = db.query(OracleAPIConfig).filter(
            OracleAPIConfig.entity_type == config.entity_type,
            OracleAPIConfig.environment == config.environment,
            OracleAPIConfig.oracle_cloud_version == config.oracle_cloud_version,
            OracleAPIConfig.rest_api_version == config.rest_api_version
        ).first()
        
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Oracle config for {config.entity_type} in {config.environment} "
                       f"(versions: {config.oracle_cloud_version}/{config.rest_api_version}) already exists"
            )
        
        # Encrypt credentials before saving
        config_data = config.model_dump(exclude_unset=True)

        # Always pop schema-only fields (ORM uses _encrypted columns)
        raw_secret = config_data.pop('client_secret', None)
        raw_password = config_data.pop('password', None)

        if raw_secret:
            config_data['client_secret_encrypted'] = OracleConfigService._encrypt_credential(raw_secret)

        if raw_password:
            config_data['password_encrypted'] = OracleConfigService._encrypt_credential(raw_password)
        
        # Set api_version_path from rest_api_version if not provided
        if not config_data.get('api_version_path'):
            config_data['api_version_path'] = config.rest_api_version
        
        # Create config
        db_config = OracleAPIConfig(
            **config_data,
            created_by=user_id,
            updated_by=user_id
        )
        
        db.add(db_config)
        db.commit()
        db.refresh(db_config)
        
        logger.info(f"Created Oracle config: {db_config.config_name} (ID: {db_config.id})")
        
        return db_config
    
    @staticmethod
    def get_config(db: Session, config_id: UUID) -> Optional[OracleAPIConfig]:
        """Get Oracle config by ID"""
        return db.query(OracleAPIConfig).filter(
            OracleAPIConfig.id == config_id
        ).first()
    
    @staticmethod
    def get_config_or_404(db: Session, config_id: UUID) -> OracleAPIConfig:
        """Get Oracle config by ID or raise 404"""
        config = OracleConfigService.get_config(db, config_id)
        if not config:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Oracle config with ID '{config_id}' not found"
            )
        return config
    
    @staticmethod
    def list_configs(
        db: Session,
        skip: int = 0,
        limit: int = 100,
        entity_type: Optional[str] = None,
        environment: Optional[str] = None,
        is_active: Optional[bool] = None,
        search: Optional[str] = None,
        project_id: Optional[UUID] = None
    ) -> tuple[List[OracleAPIConfig], int]:
        """
        List Oracle configs with filtering

        Args:
            db: Database session
            skip: Pagination offset
            limit: Pagination limit
            entity_type: Filter by entity type
            environment: Filter by environment
            is_active: Filter by active status
            search: Search in config_name or instance_url
            project_id: Filter by project

        Returns:
            Tuple of (configs list, total count)
        """
        query = db.query(OracleAPIConfig)

        # Apply filters
        if entity_type:
            query = query.filter(OracleAPIConfig.entity_type == entity_type.upper())

        if environment:
            query = query.filter(OracleAPIConfig.environment == environment.upper())

        if is_active is not None:
            query = query.filter(OracleAPIConfig.is_active == is_active)

        if project_id:
            query = query.filter(OracleAPIConfig.project_id == project_id)

        if search:
            search_filter = or_(
                OracleAPIConfig.config_name.ilike(f"%{search}%"),
                OracleAPIConfig.instance_url.ilike(f"%{search}%")
            )
            query = query.filter(search_filter)

        # Get total count
        total = query.count()

        # Get paginated results
        configs = query.order_by(
            OracleAPIConfig.created_at.desc()
        ).offset(skip).limit(limit).all()

        return configs, total
    
    @staticmethod
    def update_config(
        db: Session,
        config_id: UUID,
        config_update: OracleAPIConfigUpdate,
        user_id: str
    ) -> OracleAPIConfig:
        """Update an Oracle config"""
        config = OracleConfigService.get_config_or_404(db, config_id)
        
        # Get update data
        update_data = config_update.model_dump(exclude_unset=True, exclude_none=True)
        
        # Handle credential encryption
        if 'client_secret' in update_data:
            update_data['client_secret_encrypted'] = OracleConfigService._encrypt_credential(
                update_data.pop('client_secret')
            )
        
        if 'password' in update_data:
            update_data['password_encrypted'] = OracleConfigService._encrypt_credential(
                update_data.pop('password')
            )
        
        # Update fields
        for field, value in update_data.items():
            setattr(config, field, value)
        
        config.updated_by = user_id
        
        db.commit()
        db.refresh(config)
        
        logger.info(f"Updated Oracle config: {config.config_name} (ID: {config.id})")
        
        return config
    
    @staticmethod
    def delete_config(db: Session, config_id: UUID) -> bool:
        """
        Delete an Oracle config
        
        Note: This will cascade delete related templates and jobs
        """
        config = OracleConfigService.get_config_or_404(db, config_id)
        
        db.delete(config)
        db.commit()
        
        logger.info(f"Deleted Oracle config: {config.config_name} (ID: {config.id})")
        
        return True
    
    # ========================================================================
    # Connection Testing
    # ========================================================================
    
    @staticmethod
    def test_connection(
        db: Session,
        config_id: UUID,
        timeout_seconds: int = 30
    ) -> TestConnectionResponse:
        """
        Test connection to Oracle API
        
        Args:
            db: Database session
            config_id: Config ID to test
            timeout_seconds: Request timeout
            
        Returns:
            TestConnectionResponse with results
        """
        config = OracleConfigService.get_config_or_404(db, config_id)
        
        from services.oracle_auth_handler import OracleAuthHandler
        
        start_time = datetime.utcnow()
        
        try:
            # Initialize auth handler
            auth_handler = OracleAuthHandler(config)
            
            # Get authentication token
            auth_result = auth_handler.authenticate()
            
            if not auth_result['success']:
                return TestConnectionResponse(
                    success=False,
                    message="Authentication failed",
                    error_details=auth_result.get('error'),
                    tested_at=datetime.utcnow()
                )
            
            import requests as req

            # Build test URL — use the instance base URL for connectivity check
            test_endpoint = config.instance_url.rstrip('/')

            # Make a lightweight request directly (bypass HTTP client's raise_for_status)
            auth_header = auth_handler.get_auth_header()
            resp = req.get(
                test_endpoint,
                headers={**auth_header, 'Accept': 'application/json'},
                timeout=timeout_seconds,
                allow_redirects=True,
            )

            # Calculate response time
            response_time_ms = int((datetime.utcnow() - start_time).total_seconds() * 1000)

            # Any HTTP response (even 3xx/4xx) proves connectivity + auth handshake
            # Only 401/403 indicate bad credentials
            if resp.status_code in (401, 403):
                config.last_tested_at = datetime.utcnow()
                config.last_test_status = "FAILED"
                config.last_test_message = f"Authentication failed ({resp.status_code})"
                db.commit()
                return TestConnectionResponse(
                    success=False,
                    message=f"Authentication failed (HTTP {resp.status_code}). Check your credentials.",
                    response_time_ms=response_time_ms,
                    endpoint_tested=test_endpoint,
                    tested_at=datetime.utcnow(),
                )

            # Probe REST API version after successful connectivity
            detected_version = None
            try:
                # Strip "login-" prefix — REST APIs use the non-login URL
                import re
                api_base = re.sub(r'^(https?://)login-', r'\1', test_endpoint)
                for family in ('/fscmRestApi/resources', '/hcmRestApi/resources', '/crmRestApi/resources'):
                    probe_url = f"{api_base}{family}"
                    probe_resp = req.get(
                        probe_url,
                        headers={**auth_header, 'Accept': 'application/json'},
                        timeout=min(timeout_seconds, 15),
                        allow_redirects=True,
                    )
                    if probe_resp.status_code == 200:
                        try:
                            data = probe_resp.json()
                            # Oracle catalog: {"items": [{"version": "11.13.18.05", ...}]}
                            if isinstance(data, dict) and 'items' in data:
                                for item in data['items']:
                                    v = item.get('version')
                                    if v and isinstance(v, str) and '.' in v:
                                        detected_version = v
                                        break
                            # Fallback: version in links/hrefs
                            if not detected_version:
                                text = probe_resp.text
                                import re as re2
                                m = re2.search(r'/resources/(\d+\.\d+\.\d+\.\d+)/', text)
                                if m:
                                    detected_version = m.group(1)
                        except Exception:
                            pass
                    if detected_version:
                        break
            except Exception as probe_err:
                logger.debug(f"REST version probe failed (non-critical): {probe_err}")

            # Save detected version to config
            if detected_version and detected_version != config.rest_api_version:
                config.rest_api_version = detected_version
                logger.info(f"Auto-detected REST API version: {detected_version} for config {config_id}")

            # Update last tested timestamp — success
            config.last_tested_at = datetime.utcnow()
            config.last_test_status = "SUCCESS"
            config.last_test_message = f"Connected (HTTP {resp.status_code})"
            db.commit()

            return TestConnectionResponse(
                success=True,
                message=f"Successfully connected to Oracle instance (HTTP {resp.status_code})",
                response_time_ms=response_time_ms,
                oracle_version=config.oracle_cloud_version,
                api_version=config.rest_api_version,
                endpoint_tested=test_endpoint,
                tested_at=datetime.utcnow()
            )

        except req.exceptions.ConnectionError as e:
            logger.error(f"Connection test failed for config {config_id}: {str(e)}")
            config.last_tested_at = datetime.utcnow()
            config.last_test_status = "FAILED"
            config.last_test_message = "Cannot reach server"
            db.commit()
            return TestConnectionResponse(
                success=False,
                message="Connection failed — cannot reach the Oracle instance. Check the URL.",
                error_details={"exception": "ConnectionError", "message": str(e)[:300]},
                tested_at=datetime.utcnow()
            )

        except req.exceptions.Timeout:
            config.last_tested_at = datetime.utcnow()
            config.last_test_status = "FAILED"
            config.last_test_message = f"Timed out after {timeout_seconds}s"
            db.commit()
            return TestConnectionResponse(
                success=False,
                message=f"Connection timed out after {timeout_seconds}s",
                tested_at=datetime.utcnow()
            )

        except Exception as e:
            logger.error(f"Connection test failed for config {config_id}: {str(e)}")
            config.last_tested_at = datetime.utcnow()
            config.last_test_status = "FAILED"
            config.last_test_message = str(e)[:500]
            db.commit()
            return TestConnectionResponse(
                success=False,
                message=f"Connection test failed: {str(e)}",
                error_details={"exception": type(e).__name__, "message": str(e)},
                tested_at=datetime.utcnow()
            )
    
    # ========================================================================
    # Authentication
    # ========================================================================
    
    @staticmethod
    def authenticate(
        db: Session,
        config_id: UUID,
        force_refresh: bool = False
    ) -> AuthenticateResponse:
        """Authenticate with Oracle API and get token"""
        config = OracleConfigService.get_config_or_404(db, config_id)
        
        from services.oracle_auth_handler import OracleAuthHandler
        
        try:
            auth_handler = OracleAuthHandler(config)
            auth_result = auth_handler.authenticate(force_refresh=force_refresh)
            
            token_expires_at = None
            if auth_result.get('expires_in'):
                token_expires_at = datetime.utcnow().timestamp() + auth_result['expires_in']
                token_expires_at = datetime.fromtimestamp(token_expires_at)
            
            return AuthenticateResponse(
                success=auth_result['success'],
                auth_type=config.auth_type,
                token_obtained=auth_result.get('token') is not None,
                token_expires_at=token_expires_at,
                message=auth_result.get('message', 'Authentication successful'),
                error_details=auth_result.get('error')
            )
            
        except Exception as e:
            logger.error(f"Authentication failed for config {config_id}: {str(e)}")
            
            return AuthenticateResponse(
                success=False,
                auth_type=config.auth_type,
                token_obtained=False,
                message=f"Authentication failed: {str(e)}",
                error_details={"exception": type(e).__name__, "message": str(e)}
            )
    
    # ========================================================================
    # Metadata Operations
    # ========================================================================
    
    @staticmethod
    def get_metadata(
        db: Session,
        config_id: UUID
    ) -> OracleMetadataResponse:
        """
        Get Oracle API metadata (available endpoints, fields, etc.)
        
        This would call Oracle's metadata/describe endpoints
        """
        config = OracleConfigService.get_config_or_404(db, config_id)
        
        # This is a placeholder - actual implementation would call Oracle's
        # metadata endpoints to get entity structure
        
        return OracleMetadataResponse(
            entity_type=config.entity_type,
            available_endpoints=[
                f"{config.api_entity_path or ''}",
                f"{config.api_entity_path or ''}/{{id}}",
            ],
            available_operations=["GET", "POST", "PATCH", "DELETE"],
            required_fields=["Supplier", "TaxpayerId"],  # Example for suppliers
            optional_fields=["SupplierType", "TaxOrganizationType"],
            api_documentation=config.api_documentation_url,
            version_info={
                "oracle_cloud_version": config.oracle_cloud_version,
                "rest_api_version": config.rest_api_version,
                "endpoint": f"{config.api_base_path or '/fscmRestApi/resources'}/{config.api_version_path or config.rest_api_version}{config.api_entity_path or ''}"
            }
        )
    
    @staticmethod
    def get_configs_by_entity(
        db: Session,
        entity_type: str,
        environment: Optional[str] = None
    ) -> List[OracleAPIConfig]:
        """Get all configs for a specific entity type"""
        query = db.query(OracleAPIConfig).filter(
            OracleAPIConfig.entity_type == entity_type.upper(),
            OracleAPIConfig.is_active == True
        )
        
        if environment:
            query = query.filter(OracleAPIConfig.environment == environment.upper())
        
        return query.order_by(OracleAPIConfig.created_at.desc()).all()
    
    # ========================================================================
    # Helper Methods
    # ========================================================================
    
    @staticmethod
    def _encrypt_credential(credential: str) -> str:
        """
        Encrypt a credential (password, client_secret)
        
        This is a placeholder - implement with proper encryption
        """
        from services.oracle_encryption_utils import encrypt_value
        return encrypt_value(credential)
    
    @staticmethod
    def _decrypt_credential(encrypted: str) -> str:
        """
        Decrypt a credential
        
        This is a placeholder - implement with proper decryption
        """
        from services.oracle_encryption_utils import decrypt_value
        return decrypt_value(encrypted)
    
    @staticmethod
    def compute_full_api_url(config: OracleAPIConfig) -> str:
        """Compute the full API URL from config parts"""
        base = config.instance_url.rstrip('/')
        api_path = (config.api_base_path or "/fscmRestApi/resources").strip('/')
        version = config.api_version_path or config.rest_api_version
        entity = (config.api_entity_path or "").strip('/')

        url = f"{base}/{api_path}"
        if version:
            url += f"/{version.strip('/')}"
        if entity:
            url += f"/{entity}"
        return url
