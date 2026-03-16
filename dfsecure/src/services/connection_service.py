"""
DFSecure — Connection Service
CRUD + test operations for Oracle Fusion connections.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone

from sqlalchemy import func
from sqlalchemy.orm import Session

from src.core.encryption import encrypt_value, decrypt_value
from src.models.connection import DFSecureConnection
from src.schemas.connection import ConnectionCreate, ConnectionUpdate
from src.services.fusion_http_client import FusionHTTPClient, FusionHTTPError

logger = logging.getLogger(__name__)


class ConnectionService:
    def __init__(self, db: Session):
        self.db = db

    def list(
        self,
        user_id: str | None = None,
        project_id: str | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> tuple[list[DFSecureConnection], int]:
        q = self.db.query(DFSecureConnection).filter(
            DFSecureConnection.is_active.is_(True)
        )
        if project_id:
            q = q.filter(DFSecureConnection.project_id == project_id)
        total = q.count()
        items = q.order_by(DFSecureConnection.created_at.desc()).offset(skip).limit(limit).all()
        return items, total

    def get(self, connection_id: str) -> DFSecureConnection | None:
        return self.db.query(DFSecureConnection).filter(
            DFSecureConnection.id == connection_id
        ).first()

    def create(self, data: ConnectionCreate, user_id: str) -> DFSecureConnection:
        conn = DFSecureConnection(
            name=data.name,
            pod_url=data.pod_url,
            environment=data.environment,
            username=data.username,
            password_encrypted=encrypt_value(data.password) if data.password else None,
            auth_type=data.auth_type,
            oauth_client_id_encrypted=encrypt_value(data.oauth_client_id) if data.oauth_client_id else None,
            oauth_client_secret_encrypted=encrypt_value(data.oauth_client_secret) if data.oauth_client_secret else None,
            oauth_token_url=data.oauth_token_url,
            proxy_url=data.proxy_url,
            project_id=data.project_id,
            created_by=user_id,
            updated_by=user_id,
        )
        self.db.add(conn)
        self.db.flush()
        return conn

    def update(self, connection_id: str, data: ConnectionUpdate, user_id: str) -> DFSecureConnection | None:
        conn = self.get(connection_id)
        if not conn:
            return None

        update_data = data.model_dump(exclude_unset=True)
        # Handle encrypted fields
        if "password" in update_data:
            pwd = update_data.pop("password")
            conn.password_encrypted = encrypt_value(pwd) if pwd else None
        if "oauth_client_id" in update_data:
            val = update_data.pop("oauth_client_id")
            conn.oauth_client_id_encrypted = encrypt_value(val) if val else None
        if "oauth_client_secret" in update_data:
            val = update_data.pop("oauth_client_secret")
            conn.oauth_client_secret_encrypted = encrypt_value(val) if val else None

        for key, value in update_data.items():
            if hasattr(conn, key):
                setattr(conn, key, value)

        conn.updated_by = user_id
        self.db.flush()
        return conn

    def delete(self, connection_id: str) -> bool:
        conn = self.get(connection_id)
        if not conn:
            return False
        self.db.delete(conn)
        self.db.flush()
        return True

    def create_from_dfminer(
        self,
        dfminer_connection_id: str,
        user_id: str,
        name_override: str | None = None,
        environment: str | None = None,
        project_id: str | None = None,
    ) -> DFSecureConnection:
        """
        Create a DFSecure connection by copying credentials from a DFMiner connection.
        Both live in the same Platform DB — we query dfminer_connections directly.
        """
        from sqlalchemy import text

        row = self.db.execute(
            text(
                "SELECT name, pod_url, username, password_encrypted, auth_type, "
                "oauth_client_id_encrypted, oauth_client_secret_encrypted, oauth_token_url, "
                "proxy_url FROM dfminer_connections WHERE id = :id"
            ),
            {"id": dfminer_connection_id},
        ).first()

        if not row:
            raise ValueError(f"DFMiner connection {dfminer_connection_id} not found")

        conn = DFSecureConnection(
            name=name_override or f"{row.name} (DFSecure)",
            dfminer_connection_id=dfminer_connection_id,
            pod_url=row.pod_url,
            environment=environment,
            username=row.username,
            password_encrypted=row.password_encrypted,
            auth_type=row.auth_type or "BASIC",
            oauth_client_id_encrypted=row.oauth_client_id_encrypted,
            oauth_client_secret_encrypted=row.oauth_client_secret_encrypted,
            oauth_token_url=row.oauth_token_url,
            proxy_url=row.proxy_url,
            project_id=project_id,
            created_by=user_id,
            updated_by=user_id,
        )
        self.db.add(conn)
        self.db.flush()
        return conn

    def build_http_client(self, conn: DFSecureConnection) -> FusionHTTPClient:
        """Build an authenticated FusionHTTPClient from a connection record."""
        password = decrypt_value(conn.password_encrypted) if conn.password_encrypted else None
        oauth_id = decrypt_value(conn.oauth_client_id_encrypted) if conn.oauth_client_id_encrypted else None
        oauth_secret = decrypt_value(conn.oauth_client_secret_encrypted) if conn.oauth_client_secret_encrypted else None

        return FusionHTTPClient(
            base_url=conn.pod_url or "",
            username=conn.username,
            password=password,
            auth_type=conn.auth_type,
            oauth_client_id=oauth_id,
            oauth_client_secret=oauth_secret,
            oauth_token_url=conn.oauth_token_url,
            proxy_url=conn.proxy_url,
        )

    async def test_connection(self, connection_id: str) -> dict:
        """Test connectivity to Oracle Fusion."""
        conn = self.get(connection_id)
        if not conn:
            return {"success": False, "message": "Connection not found"}

        client = self.build_http_client(conn)
        try:
            result = await client.test_connection()
            conn.last_tested_at = datetime.now(timezone.utc)
            conn.last_test_status = "SUCCESS"
            self.db.flush()
            return {
                "success": True,
                "message": "Connection successful",
                "duration_ms": result["duration_ms"],
                "server_info": result["server_info"],
            }
        except FusionHTTPError as e:
            conn.last_tested_at = datetime.now(timezone.utc)
            conn.last_test_status = "FAILED"
            self.db.flush()
            return {
                "success": False,
                "message": f"Connection failed: {e.detail}",
                "duration_ms": None,
            }
        except Exception as e:
            conn.last_tested_at = datetime.now(timezone.utc)
            conn.last_test_status = "FAILED"
            self.db.flush()
            return {
                "success": False,
                "message": f"Connection error: {str(e)}",
            }

    @staticmethod
    def to_response(conn: DFSecureConnection) -> dict:
        """Convert model to response dict with has_* flags."""
        return {
            "id": conn.id,
            "name": conn.name,
            "dfminer_connection_id": conn.dfminer_connection_id,
            "pod_url": conn.pod_url,
            "environment": conn.environment,
            "username": conn.username,
            "auth_type": conn.auth_type,
            "has_password": bool(conn.password_encrypted),
            "has_oauth": bool(conn.oauth_client_id_encrypted),
            "proxy_url": conn.proxy_url,
            "project_id": conn.project_id,
            "is_active": conn.is_active,
            "last_tested_at": conn.last_tested_at,
            "last_test_status": conn.last_test_status,
            "monitoring_enabled": conn.monitoring_enabled,
            "monitoring_interval_minutes": conn.monitoring_interval_minutes,
            "last_monitored_at": conn.last_monitored_at,
            "created_at": conn.created_at,
            "updated_at": conn.updated_at,
            "created_by": conn.created_by,
        }
