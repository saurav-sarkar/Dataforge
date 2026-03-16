"""
DFMiner — Connection Service
CRUD operations for universal connections (all source types).
Auto-detects auth_type and API paths from oracle_api_configs for Oracle Fusion.
Uses adapter registry for testing non-Oracle connections.
"""
import logging
import time
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from src.core.encryption import encrypt_value, decrypt_value
from src.models.connection import DFMinerConnection
from src.schemas.connection import (
    ConnectionCreate,
    ConnectionUpdate,
    ConnectionResponse,
    ConnectionTestResponse,
    ConnectionFromConfig,
    OracleConfigSummary,
)
from src.services.bip_adapter import (
    authenticate,
    BIPAuthError,
    BIPAdapterError,
)
from src.services.bip_session import session_manager
from src.services.proxy_handler import resolve_proxy_config
from src.services.oauth_handler import (
    exchange_client_credentials,
    build_oauth_auth_header,
)
from src.services.mfa_handler import verify_totp_code

logger = logging.getLogger(__name__)

# Connector types that use Oracle Fusion BIP flow
_ORACLE_FUSION_TYPES = {"ORACLE_FUSION"}

# Default adapter_type mappings for connector types
_CONNECTOR_ADAPTER_DEFAULTS: dict[str, str] = {
    "ORACLE_FUSION": "BIP_SOAP",
    "ORACLE_DB": "JDBC",
    "MSSQL": "JDBC",
    "POSTGRESQL": "JDBC",
    "MYSQL": "JDBC",
    "DB2": "JDBC",
    "ORACLE_EBS": "JDBC",
    "SAP_ECC": "RFC_BAPI",
    "SALESFORCE": "SOQL",
    "WORKDAY": "REST_API",
    "DYNAMICS365": "ODATA",
    "QUICKBOOKS": "REST_API",
    "GOLDMINE": "ODBC",
}


def _detect_oracle_config(db: Session, pod_url: str, environment: str) -> dict | None:
    """
    Look up oracle_api_configs in Platform DB to detect auth_type,
    api_base_path, rest_api_version for the given pod URL + environment.
    """
    row = db.execute(
        text("""
            SELECT id, auth_type, api_base_path, rest_api_version,
                   timeout_seconds, instance_url, environment
            FROM oracle_api_configs
            WHERE is_active = true
              AND (instance_url = :pod_url OR environment = :env)
            ORDER BY
                CASE WHEN instance_url = :pod_url THEN 0 ELSE 1 END,
                updated_at DESC
            LIMIT 1
        """),
        {"pod_url": pod_url, "env": environment},
    ).mappings().first()

    if not row:
        return None

    logger.info(
        "Detected Oracle config %s: auth_type=%s, api_base=%s, version=%s",
        row["id"], row["auth_type"], row["api_base_path"], row["rest_api_version"],
    )
    return {
        "oracle_config_id": str(row["id"]),
        "auth_type": row["auth_type"] or "BASIC",
        "api_base_path": row["api_base_path"] or "/fscmRestApi/resources",
        "rest_api_version": row["rest_api_version"],
        "timeout_seconds": row["timeout_seconds"] or 300,
    }


def list_oracle_configs(db: Session) -> list[OracleConfigSummary]:
    """List all active oracle_api_configs from Platform DB."""
    rows = db.execute(
        text("""
            SELECT id, config_name, instance_url, environment, auth_type,
                   username, api_base_path, rest_api_version, project_id,
                   is_active, last_test_status
            FROM oracle_api_configs
            WHERE is_active = true
            ORDER BY config_name
        """)
    ).mappings().all()

    return [
        OracleConfigSummary(
            id=str(r["id"]),
            config_name=r["config_name"],
            instance_url=r["instance_url"] or "",
            environment=r["environment"] or "",
            auth_type=r["auth_type"] or "BASIC",
            username=r["username"],
            api_base_path=r["api_base_path"],
            rest_api_version=r["rest_api_version"],
            project_id=str(r["project_id"]) if r["project_id"] else None,
            is_active=r["is_active"],
            last_test_status=r["last_test_status"],
        )
        for r in rows
    ]


class ConnectionService:
    def __init__(self, db: Session):
        self.db = db

    def create_from_config(
        self, data: ConnectionFromConfig, user_id: str
    ) -> DFMinerConnection:
        """Create a DFMiner connection from an existing oracle_api_configs entry."""
        row = self.db.execute(
            text("""
                SELECT id, config_name, instance_url, environment, auth_type,
                       username, password_encrypted, api_base_path,
                       rest_api_version, timeout_seconds, project_id
                FROM oracle_api_configs
                WHERE id = :config_id AND is_active = true
            """),
            {"config_id": data.oracle_config_id},
        ).mappings().first()

        if not row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Oracle API config not found or inactive",
            )

        conn_name = data.name or row["config_name"]
        pod_url = (row["instance_url"] or "").rstrip("/")

        conn = DFMinerConnection(
            name=conn_name,
            description=f"Auto-created from Oracle config: {row['config_name']}",
            connector_type="ORACLE_FUSION",
            adapter_type="BIP_SOAP",
            pod_url=pod_url,
            hostname=pod_url.replace("https://", "").replace("http://", ""),
            environment=row["environment"] or "DEV",
            username=row["username"] or "",
            password_encrypted=row["password_encrypted"] or "",
            auth_type=row["auth_type"] or "BASIC",
            api_base_path=row["api_base_path"] or "/fscmRestApi/resources",
            rest_api_version=row["rest_api_version"],
            oracle_config_id=str(row["id"]),
            query_timeout_seconds=data.query_timeout_seconds,
            max_rows=data.max_rows,
            project_id=str(row["project_id"]) if row["project_id"] else None,
            created_by=user_id,
            updated_by=user_id,
        )
        self.db.add(conn)
        self.db.flush()
        logger.info(
            "Created connection %s from oracle_config %s (%s)",
            conn.id, data.oracle_config_id, conn_name,
        )
        return conn

    def create(self, data: ConnectionCreate, user_id: str) -> DFMinerConnection:
        connector_type = data.connector_type.upper()
        is_oracle = connector_type in _ORACLE_FUSION_TYPES

        # Determine pod_url: Oracle Fusion uses pod_url directly, others construct from hostname
        if is_oracle:
            pod_url = (data.pod_url or "").rstrip("/")
            if not pod_url:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="pod_url is required for Oracle Fusion connections",
                )
        else:
            pod_url = data.pod_url or data.hostname or ""

        # Determine adapter_type
        adapter_type = data.adapter_type
        if adapter_type == "BIP_SOAP" and not is_oracle:
            adapter_type = _CONNECTOR_ADAPTER_DEFAULTS.get(connector_type, "JDBC")

        # Auto-detect Oracle config from Platform DB (Oracle Fusion only)
        detected = None
        if is_oracle and pod_url:
            detected = _detect_oracle_config(self.db, pod_url, data.environment)

        conn = DFMinerConnection(
            name=data.name,
            description=data.description,
            connector_type=connector_type,
            adapter_type=adapter_type,
            pod_url=pod_url,
            hostname=data.hostname or (pod_url.replace("https://", "").replace("http://", "") if is_oracle else None),
            port=data.port,
            database_name=data.database_name,
            schema_name=data.schema_name,
            api_key_header=data.api_key_header,
            adapter_config=data.adapter_config or {},
            batch_size=data.batch_size,
            erp_system_id=data.erp_system_id,
            environment=data.environment,
            username=data.username,
            password_encrypted=encrypt_value(data.password),
            auth_type=detected["auth_type"] if detected else "BASIC",
            api_base_path=detected["api_base_path"] if detected else ("/fscmRestApi/resources" if is_oracle else None),
            rest_api_version=detected["rest_api_version"] if detected else None,
            oracle_config_id=detected["oracle_config_id"] if detected else None,
            query_timeout_seconds=data.query_timeout_seconds,
            max_rows=data.max_rows,
            project_id=data.project_id,
            created_by=user_id,
            updated_by=user_id,
        )

        # Encrypt connection string if provided
        if data.connection_string:
            conn.connection_string_encrypted = encrypt_value(data.connection_string)

        # Encrypt API key if provided
        if data.api_key:
            conn.api_key_encrypted = encrypt_value(data.api_key)

        # Apply proxy config if provided
        if data.proxy:
            conn.proxy_url = data.proxy.proxy_url
            conn.proxy_no_verify_ssl = data.proxy.proxy_no_verify_ssl
            if data.proxy.proxy_username:
                conn.proxy_username_encrypted = encrypt_value(data.proxy.proxy_username)
            if data.proxy.proxy_password:
                conn.proxy_password_encrypted = encrypt_value(data.proxy.proxy_password)

        # Apply OAuth config if provided (overrides auto-detected auth_type)
        if data.oauth and data.oauth.oauth_token_url:
            conn.auth_type = "OAUTH"
            conn.oauth_token_url = data.oauth.oauth_token_url
            conn.oauth_scope = data.oauth.oauth_scope
            if data.oauth.oauth_client_id:
                conn.oauth_client_id_encrypted = encrypt_value(data.oauth.oauth_client_id)
            if data.oauth.oauth_client_secret:
                conn.oauth_client_secret_encrypted = encrypt_value(data.oauth.oauth_client_secret)

        self.db.add(conn)
        self.db.flush()

        logger.info(
            "Created connection %s (%s) — type=%s, adapter=%s",
            conn.id, conn.name, connector_type, adapter_type,
        )
        return conn

    def list(
        self,
        user_id: str,
        project_id: str | None = None,
        connector_type: str | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> list[DFMinerConnection]:
        q = (
            self.db.query(DFMinerConnection)
            .filter(DFMinerConnection.created_by == user_id)
            .filter(DFMinerConnection.is_active.is_(True))
        )
        if project_id:
            q = q.filter(DFMinerConnection.project_id == project_id)
        if connector_type:
            q = q.filter(DFMinerConnection.connector_type == connector_type.upper())
        return q.order_by(DFMinerConnection.updated_at.desc()).offset(skip).limit(limit).all()

    def get(self, connection_id: str, user_id: str) -> DFMinerConnection:
        conn = (
            self.db.query(DFMinerConnection)
            .filter(DFMinerConnection.id == connection_id)
            .filter(DFMinerConnection.created_by == user_id)
            .first()
        )
        if not conn:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Connection not found",
            )
        return conn

    def update(
        self, connection_id: str, data: ConnectionUpdate, user_id: str
    ) -> DFMinerConnection:
        conn = self.get(connection_id, user_id)
        update_data = data.model_dump(exclude_unset=True)

        if "password" in update_data:
            password = update_data.pop("password")
            if password:
                conn.password_encrypted = encrypt_value(password)
                session_manager.invalidate(connection_id)

        # Handle connection_string
        if "connection_string" in update_data:
            cs = update_data.pop("connection_string")
            conn.connection_string_encrypted = encrypt_value(cs) if cs else None

        # Handle api_key
        if "api_key" in update_data:
            ak = update_data.pop("api_key")
            conn.api_key_encrypted = encrypt_value(ak) if ak else None

        # Handle proxy config (nested object)
        proxy_data = update_data.pop("proxy", None)
        if proxy_data is not None:
            conn.proxy_url = proxy_data.get("proxy_url")
            conn.proxy_no_verify_ssl = proxy_data.get("proxy_no_verify_ssl", False)
            proxy_user = proxy_data.get("proxy_username")
            proxy_pass = proxy_data.get("proxy_password")
            conn.proxy_username_encrypted = encrypt_value(proxy_user) if proxy_user else None
            conn.proxy_password_encrypted = encrypt_value(proxy_pass) if proxy_pass else None
            session_manager.invalidate(connection_id)

        # Handle OAuth config (nested object)
        oauth_data = update_data.pop("oauth", None)
        if oauth_data is not None:
            conn.oauth_token_url = oauth_data.get("oauth_token_url")
            conn.oauth_scope = oauth_data.get("oauth_scope")
            client_id = oauth_data.get("oauth_client_id")
            client_secret = oauth_data.get("oauth_client_secret")
            if client_id:
                conn.oauth_client_id_encrypted = encrypt_value(client_id)
            if client_secret:
                conn.oauth_client_secret_encrypted = encrypt_value(client_secret)
            if oauth_data.get("oauth_token_url"):
                conn.auth_type = "OAUTH"
            session_manager.invalidate(connection_id)

        # Handle MFA toggle
        if "mfa_enabled" in update_data:
            conn.mfa_enabled = update_data.pop("mfa_enabled")
            if not conn.mfa_enabled:
                conn.mfa_secret_encrypted = None  # Clear secret when disabling

        # If pod_url or environment changes, re-detect oracle config
        is_oracle = conn.connector_type in _ORACLE_FUSION_TYPES
        pod_changed = "pod_url" in update_data
        env_changed = "environment" in update_data
        if is_oracle and (pod_changed or env_changed):
            new_pod = update_data.get("pod_url", conn.pod_url).rstrip("/")
            new_env = update_data.get("environment", conn.environment)
            detected = _detect_oracle_config(self.db, new_pod, new_env)
            if detected:
                conn.auth_type = detected["auth_type"]
                conn.api_base_path = detected["api_base_path"]
                conn.rest_api_version = detected["rest_api_version"]
                conn.oracle_config_id = detected["oracle_config_id"]
                logger.info("Re-detected oracle config for connection %s", connection_id)

        for key, value in update_data.items():
            setattr(conn, key, value)

        conn.updated_by = user_id
        self.db.flush()
        logger.info("Updated connection %s", connection_id)
        return conn

    def delete(self, connection_id: str, user_id: str) -> None:
        conn = self.get(connection_id, user_id)
        self.db.delete(conn)
        session_manager.invalidate(connection_id)
        logger.info("Deleted connection %s", connection_id)

    def test(
        self, connection_id: str, user_id: str, mfa_code: str | None = None,
    ) -> ConnectionTestResponse:
        conn = self.get(connection_id, user_id)

        # Route to appropriate test method based on connector type
        if conn.connector_type in _ORACLE_FUSION_TYPES:
            return self._test_oracle_fusion(conn, mfa_code)
        else:
            return self._test_via_adapter(conn)

    def _test_oracle_fusion(
        self, conn: DFMinerConnection, mfa_code: str | None = None,
    ) -> ConnectionTestResponse:
        """Test Oracle Fusion connection via BIP."""
        # MFA verification (if enabled on connection)
        if conn.mfa_enabled and conn.mfa_secret_encrypted:
            if not mfa_code:
                return ConnectionTestResponse(
                    success=False,
                    message="MFA code required — enter the 6-digit code from your authenticator app",
                    duration_ms=0,
                )
            if not verify_totp_code(conn.mfa_secret_encrypted, mfa_code):
                return ConnectionTestResponse(
                    success=False,
                    message="Invalid MFA code — check your authenticator app and try again",
                    duration_ms=0,
                )

        # Resolve proxy config (per-connection → global fallback)
        proxy = resolve_proxy_config(
            proxy_url=conn.proxy_url,
            proxy_username_encrypted=conn.proxy_username_encrypted,
            proxy_password_encrypted=conn.proxy_password_encrypted,
            proxy_no_verify_ssl=conn.proxy_no_verify_ssl,
        )

        start = time.time()
        try:
            # OAuth2 Client Credentials flow
            if conn.auth_type == "OAUTH" and conn.oauth_token_url and conn.oauth_client_id_encrypted:
                oauth_token = exchange_client_credentials(
                    token_url=conn.oauth_token_url,
                    client_id_encrypted=conn.oauth_client_id_encrypted,
                    client_secret_encrypted=conn.oauth_client_secret_encrypted or "",
                    scope=conn.oauth_scope,
                    proxy=proxy,
                )
                token = build_oauth_auth_header(oauth_token)
                session_manager.put(
                    conn.id, token, conn.pod_url, conn.username,
                    token_type="bearer", expires_at=oauth_token.expires_at,
                )
            else:
                # Basic Auth (default)
                password = decrypt_value(conn.password_encrypted)
                token = authenticate(conn.pod_url, conn.username, password, proxy=proxy)
                session_manager.put(conn.id, token, conn.pod_url, conn.username)

            duration_ms = int((time.time() - start) * 1000)

            # Update test status
            conn.last_tested_at = datetime.now(timezone.utc)
            conn.last_test_status = "success"
            conn.last_test_message = f"Connected in {duration_ms}ms (auth_type={conn.auth_type})"
            self.db.flush()

            return ConnectionTestResponse(
                success=True,
                message=f"Connected successfully in {duration_ms}ms (auth_type={conn.auth_type})",
                duration_ms=duration_ms,
            )

        except BIPAuthError as e:
            duration_ms = int((time.time() - start) * 1000)
            conn.last_tested_at = datetime.now(timezone.utc)
            conn.last_test_status = "failed"
            conn.last_test_message = str(e)
            self.db.flush()
            return ConnectionTestResponse(
                success=False, message=str(e), duration_ms=duration_ms
            )

        except BIPAdapterError as e:
            duration_ms = int((time.time() - start) * 1000)
            conn.last_tested_at = datetime.now(timezone.utc)
            conn.last_test_status = "error"
            conn.last_test_message = str(e)
            self.db.flush()
            return ConnectionTestResponse(
                success=False, message=str(e), duration_ms=duration_ms
            )

    def _test_via_adapter(self, conn: DFMinerConnection) -> ConnectionTestResponse:
        """Test non-Oracle connection via adapter registry."""
        start = time.time()
        try:
            params = self.build_adapter_params(conn)
            from src.adapters import get_adapter
            adapter = get_adapter(conn.connector_type, params)
            result = adapter.test_connection()
            adapter.close()

            duration_ms = int((time.time() - start) * 1000)

            conn.last_tested_at = datetime.now(timezone.utc)
            conn.last_test_status = "success" if result.success else "failed"
            conn.last_test_message = result.message
            self.db.flush()

            return ConnectionTestResponse(
                success=result.success,
                message=result.message,
                duration_ms=result.latency_ms or duration_ms,
                server_version=result.server_version,
            )

        except KeyError as e:
            duration_ms = int((time.time() - start) * 1000)
            conn.last_tested_at = datetime.now(timezone.utc)
            conn.last_test_status = "error"
            conn.last_test_message = str(e)
            self.db.flush()
            return ConnectionTestResponse(
                success=False, message=str(e), duration_ms=duration_ms
            )

        except Exception as e:
            duration_ms = int((time.time() - start) * 1000)
            conn.last_tested_at = datetime.now(timezone.utc)
            conn.last_test_status = "error"
            conn.last_test_message = str(e)
            self.db.flush()
            return ConnectionTestResponse(
                success=False, message=str(e), duration_ms=duration_ms
            )

    def build_adapter_params(self, conn: DFMinerConnection):
        """Build AdapterConnectionParams from a DFMinerConnection model."""
        from src.adapters.base_adapter import AdapterConnectionParams

        password = decrypt_value(conn.password_encrypted) if conn.password_encrypted else None

        # Decrypt optional fields
        connection_string = None
        if conn.connection_string_encrypted:
            connection_string = decrypt_value(conn.connection_string_encrypted)

        api_key = None
        if conn.api_key_encrypted:
            api_key = decrypt_value(conn.api_key_encrypted)

        oauth_client_id = None
        if conn.oauth_client_id_encrypted:
            oauth_client_id = decrypt_value(conn.oauth_client_id_encrypted)

        oauth_client_secret = None
        if conn.oauth_client_secret_encrypted:
            oauth_client_secret = decrypt_value(conn.oauth_client_secret_encrypted)

        proxy_username = None
        if conn.proxy_username_encrypted:
            proxy_username = decrypt_value(conn.proxy_username_encrypted)

        proxy_password = None
        if conn.proxy_password_encrypted:
            proxy_password = decrypt_value(conn.proxy_password_encrypted)

        return AdapterConnectionParams(
            connector_type=conn.connector_type,
            adapter_type=conn.adapter_type,
            hostname=conn.hostname or conn.pod_url or "",
            port=conn.port,
            database_name=conn.database_name,
            schema_name=conn.schema_name,
            auth_type=conn.auth_type,
            username=conn.username,
            password=password,
            oauth_client_id=oauth_client_id,
            oauth_client_secret=oauth_client_secret,
            oauth_token_url=conn.oauth_token_url,
            oauth_scope=conn.oauth_scope,
            api_key=api_key,
            api_key_header=conn.api_key_header,
            connection_string=connection_string,
            adapter_config=conn.adapter_config or {},
            proxy_url=conn.proxy_url,
            proxy_username=proxy_username,
            proxy_password=proxy_password,
            proxy_no_verify_ssl=conn.proxy_no_verify_ssl,
            query_timeout_seconds=conn.query_timeout_seconds,
            max_rows=conn.max_rows,
            batch_size=conn.batch_size,
        )

    def get_decrypted_password(self, connection_id: str, user_id: str) -> str:
        """Get decrypted password for a connection (internal use only)."""
        conn = self.get(connection_id, user_id)
        return decrypt_value(conn.password_encrypted)

    def setup_mfa(self, connection_id: str, user_id: str) -> dict:
        """Generate a new TOTP secret for MFA and return provisioning URI."""
        from src.services.mfa_handler import generate_mfa_secret, encrypt_mfa_secret, get_provisioning_uri

        conn = self.get(connection_id, user_id)
        secret = generate_mfa_secret()
        conn.mfa_secret_encrypted = encrypt_mfa_secret(secret)
        conn.mfa_enabled = True
        conn.updated_by = user_id
        self.db.flush()

        uri = get_provisioning_uri(secret, conn.username, conn.name)
        logger.info("MFA setup for connection %s", connection_id)
        return {
            "mfa_enabled": True,
            "provisioning_uri": uri,
            "message": "Scan the QR code with your authenticator app, then verify with a code",
        }

    def verify_mfa(self, connection_id: str, user_id: str, code: str) -> dict:
        """Verify a TOTP code against the connection's MFA secret."""
        conn = self.get(connection_id, user_id)
        if not conn.mfa_secret_encrypted:
            return {"success": False, "message": "MFA not configured for this connection"}

        is_valid = verify_totp_code(conn.mfa_secret_encrypted, code)
        return {
            "success": is_valid,
            "message": "MFA verified successfully" if is_valid else "Invalid code — try again",
        }

    def disable_mfa(self, connection_id: str, user_id: str) -> dict:
        """Disable MFA for a connection."""
        conn = self.get(connection_id, user_id)
        conn.mfa_enabled = False
        conn.mfa_secret_encrypted = None
        conn.updated_by = user_id
        self.db.flush()
        logger.info("MFA disabled for connection %s", connection_id)
        return {"mfa_enabled": False, "message": "MFA disabled"}

    @staticmethod
    def to_response(conn: DFMinerConnection) -> ConnectionResponse:
        """Convert model to response, adding computed fields."""
        return ConnectionResponse(
            id=str(conn.id),
            name=conn.name,
            description=conn.description,
            connector_type=conn.connector_type,
            adapter_type=conn.adapter_type,
            hostname=conn.hostname,
            port=conn.port,
            database_name=conn.database_name,
            schema_name=conn.schema_name,
            api_key_header=conn.api_key_header,
            adapter_config=conn.adapter_config,
            batch_size=conn.batch_size,
            erp_system_id=str(conn.erp_system_id) if conn.erp_system_id else None,
            has_connection_string=bool(conn.connection_string_encrypted),
            has_api_key=bool(conn.api_key_encrypted),
            pod_url=conn.pod_url,
            environment=conn.environment,
            username=conn.username,
            auth_type=conn.auth_type,
            api_base_path=conn.api_base_path,
            rest_api_version=conn.rest_api_version,
            oracle_config_id=str(conn.oracle_config_id) if conn.oracle_config_id else None,
            query_timeout_seconds=conn.query_timeout_seconds,
            max_rows=conn.max_rows,
            project_id=str(conn.project_id) if conn.project_id else None,
            is_active=conn.is_active,
            last_tested_at=conn.last_tested_at,
            last_test_status=conn.last_test_status,
            last_test_message=conn.last_test_message,
            bip_setup_status=conn.bip_setup_status,
            bip_report_path=conn.bip_report_path,
            bip_data_source=conn.bip_data_source,
            bip_last_setup_at=conn.bip_last_setup_at,
            bip_last_setup_message=conn.bip_last_setup_message,
            proxy_url=conn.proxy_url,
            proxy_no_verify_ssl=conn.proxy_no_verify_ssl,
            has_proxy_auth=bool(conn.proxy_username_encrypted),
            oauth_token_url=conn.oauth_token_url,
            oauth_scope=conn.oauth_scope,
            has_oauth_credentials=bool(conn.oauth_client_id_encrypted),
            mfa_enabled=conn.mfa_enabled,
            created_at=conn.created_at,
            updated_at=conn.updated_at,
            created_by=str(conn.created_by) if conn.created_by else None,
        )
