"""
DFMiner -- Source Connector Service
CRUD + test connection for DFMinerSourceConnector.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from src.core.encryption import decrypt_value, encrypt_value
from src.models.source_connector import DFMinerSourceConnector

logger = logging.getLogger(__name__)


class SourceConnectorService:
    """CRUD and connection testing for universal source connectors."""

    def __init__(self, db: Session):
        self.db = db  # Platform DB

    # -- CRUD ---------------------------------------------------------------

    def create(self, data: dict[str, Any], user_id: str) -> DFMinerSourceConnector:
        connector = DFMinerSourceConnector(
            id=str(uuid4()),
            name=data["name"],
            description=data.get("description"),
            connector_type=data["connector_type"],
            adapter_type=data["adapter_type"],
            hostname=data["hostname"],
            port=data.get("port"),
            database_name=data.get("database_name"),
            schema_name=data.get("schema_name"),
            auth_type=data.get("auth_type", "BASIC"),
            username=data.get("username"),
            password_encrypted=encrypt_value(data["password"]) if data.get("password") else None,
            oauth_client_id_encrypted=(
                encrypt_value(data["oauth_client_id"]) if data.get("oauth_client_id") else None
            ),
            oauth_client_secret_encrypted=(
                encrypt_value(data["oauth_client_secret"]) if data.get("oauth_client_secret") else None
            ),
            oauth_token_url=data.get("oauth_token_url"),
            oauth_scope=data.get("oauth_scope"),
            api_key_encrypted=encrypt_value(data["api_key"]) if data.get("api_key") else None,
            api_key_header=data.get("api_key_header", "X-API-Key"),
            connection_string_encrypted=(
                encrypt_value(data["connection_string"]) if data.get("connection_string") else None
            ),
            adapter_config=data.get("adapter_config"),
            proxy_url=data.get("proxy_url"),
            proxy_username_encrypted=(
                encrypt_value(data["proxy_username"]) if data.get("proxy_username") else None
            ),
            proxy_password_encrypted=(
                encrypt_value(data["proxy_password"]) if data.get("proxy_password") else None
            ),
            proxy_no_verify_ssl=data.get("proxy_no_verify_ssl", False),
            query_timeout_seconds=data.get("query_timeout_seconds", 300),
            max_rows=data.get("max_rows", 100000),
            batch_size=data.get("batch_size", 5000),
            project_id=data.get("project_id"),
            erp_system_id=data.get("erp_system_id"),
            environment=data.get("environment", "DEV"),
            is_active=True,
            mfa_enabled=data.get("mfa_enabled", False),
            mfa_secret_encrypted=(
                encrypt_value(data["mfa_secret"]) if data.get("mfa_secret") else None
            ),
            created_by=user_id,
            updated_by=user_id,
        )
        self.db.add(connector)
        self.db.flush()
        return connector

    def get(self, connector_id: str) -> DFMinerSourceConnector:
        conn = (
            self.db.query(DFMinerSourceConnector)
            .filter(DFMinerSourceConnector.id == connector_id)
            .first()
        )
        if not conn:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Source connector not found",
            )
        return conn

    def list(
        self,
        project_id: str | None = None,
        connector_type: str | None = None,
        is_active: bool | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> tuple[list[DFMinerSourceConnector], int]:
        q = self.db.query(DFMinerSourceConnector)
        if project_id:
            q = q.filter(DFMinerSourceConnector.project_id == project_id)
        if connector_type:
            q = q.filter(DFMinerSourceConnector.connector_type == connector_type.upper())
        if is_active is not None:
            q = q.filter(DFMinerSourceConnector.is_active == is_active)
        total = q.count()
        items = q.order_by(DFMinerSourceConnector.created_at.desc()).offset(skip).limit(limit).all()
        return items, total

    def update(
        self, connector_id: str, data: dict[str, Any], user_id: str,
    ) -> DFMinerSourceConnector:
        conn = self.get(connector_id)
        simple_fields = [
            "name", "description", "connector_type", "adapter_type",
            "hostname", "port", "database_name", "schema_name",
            "auth_type", "username", "oauth_token_url", "oauth_scope",
            "api_key_header", "adapter_config", "proxy_url",
            "proxy_no_verify_ssl", "query_timeout_seconds", "max_rows",
            "batch_size", "project_id", "erp_system_id", "environment",
            "is_active", "mfa_enabled",
        ]
        for f in simple_fields:
            if f in data:
                setattr(conn, f, data[f])

        # Encrypted fields
        encrypted_map = {
            "password": "password_encrypted",
            "oauth_client_id": "oauth_client_id_encrypted",
            "oauth_client_secret": "oauth_client_secret_encrypted",
            "api_key": "api_key_encrypted",
            "connection_string": "connection_string_encrypted",
            "proxy_username": "proxy_username_encrypted",
            "proxy_password": "proxy_password_encrypted",
            "mfa_secret": "mfa_secret_encrypted",
        }
        for plain, enc in encrypted_map.items():
            if plain in data:
                val = data[plain]
                setattr(conn, enc, encrypt_value(val) if val else None)

        conn.updated_by = user_id
        self.db.flush()
        return conn

    def delete(self, connector_id: str) -> None:
        conn = self.get(connector_id)
        self.db.delete(conn)
        self.db.flush()

    # -- Test Connection ----------------------------------------------------

    def test_connection(
        self, connector_id: str, user_id: str,
    ) -> dict[str, Any]:
        """Test connectivity using the adapter framework."""
        from src.adapters import get_adapter
        from src.adapters.base_adapter import AdapterConnectionParams

        conn = self.get(connector_id)
        params = self._build_adapter_params(conn)

        try:
            adapter = get_adapter(conn.connector_type, params)
            result = adapter.test_connection()
            adapter.close()
        except Exception as e:
            result_dict = {
                "success": False,
                "message": str(e),
                "latency_ms": None,
            }
            conn.last_tested_at = datetime.now(timezone.utc)
            conn.last_test_status = "failed"
            conn.last_test_message = str(e)[:500]
            self.db.flush()
            return result_dict

        conn.last_tested_at = datetime.now(timezone.utc)
        conn.last_test_status = "success" if result.success else "failed"
        conn.last_test_message = result.message[:500] if result.message else None
        self.db.flush()

        return {
            "success": result.success,
            "message": result.message,
            "server_version": result.server_version,
            "latency_ms": result.latency_ms,
            "details": result.details,
        }

    # -- Schema Browse ------------------------------------------------------

    def get_tables(
        self, connector_id: str, search: str | None = None,
    ) -> dict[str, Any]:
        from src.adapters import get_adapter

        conn = self.get(connector_id)
        params = self._build_adapter_params(conn)
        adapter = get_adapter(conn.connector_type, params)
        try:
            info = adapter.get_tables(search)
            return {"tables": info.tables, "total_count": info.total_count}
        finally:
            adapter.close()

    def get_columns(
        self, connector_id: str, table_name: str,
    ) -> dict[str, Any]:
        from src.adapters import get_adapter

        conn = self.get(connector_id)
        params = self._build_adapter_params(conn)
        adapter = get_adapter(conn.connector_type, params)
        try:
            info = adapter.get_columns(table_name)
            return {"table_name": info.table_name, "columns": info.columns}
        finally:
            adapter.close()

    # -- Internal -----------------------------------------------------------

    def _build_adapter_params(
        self, conn: DFMinerSourceConnector,
    ) -> "AdapterConnectionParams":
        from src.adapters.base_adapter import AdapterConnectionParams

        return AdapterConnectionParams(
            connector_type=conn.connector_type,
            adapter_type=conn.adapter_type,
            hostname=conn.hostname,
            port=conn.port,
            database_name=conn.database_name,
            schema_name=conn.schema_name,
            auth_type=conn.auth_type,
            username=conn.username,
            password=decrypt_value(conn.password_encrypted) if conn.password_encrypted else None,
            oauth_client_id=(
                decrypt_value(conn.oauth_client_id_encrypted)
                if conn.oauth_client_id_encrypted else None
            ),
            oauth_client_secret=(
                decrypt_value(conn.oauth_client_secret_encrypted)
                if conn.oauth_client_secret_encrypted else None
            ),
            oauth_token_url=conn.oauth_token_url,
            oauth_scope=conn.oauth_scope,
            api_key=decrypt_value(conn.api_key_encrypted) if conn.api_key_encrypted else None,
            api_key_header=conn.api_key_header or "X-API-Key",
            connection_string=(
                decrypt_value(conn.connection_string_encrypted)
                if conn.connection_string_encrypted else None
            ),
            adapter_config=conn.adapter_config or {},
            proxy_url=conn.proxy_url,
            proxy_username=(
                decrypt_value(conn.proxy_username_encrypted)
                if conn.proxy_username_encrypted else None
            ),
            proxy_password=(
                decrypt_value(conn.proxy_password_encrypted)
                if conn.proxy_password_encrypted else None
            ),
            proxy_no_verify_ssl=conn.proxy_no_verify_ssl,
            query_timeout_seconds=conn.query_timeout_seconds,
            max_rows=conn.max_rows,
            batch_size=conn.batch_size,
        )
