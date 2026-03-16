"""
DFMiner — Connection model.
Universal connection model for all source systems.
Supports Oracle Fusion Cloud (BIP), direct databases (PostgreSQL, MSSQL, MySQL, etc.),
ERP systems (SAP ECC, Oracle EBS), and cloud services (Salesforce, etc.).
Auth type and API paths are auto-detected from oracle_api_configs
in the Platform DB when the connection is Oracle Fusion.
"""
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, UUIDMixin, TimestampMixin, AuditMixin


class DFMinerConnection(UUIDMixin, TimestampMixin, AuditMixin, Base):
    __tablename__ = "dfminer_connections"

    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    pod_url: Mapped[str] = mapped_column(String(500), nullable=False)
    environment: Mapped[str] = mapped_column(
        String(50), nullable=False, default="DEV"
    )
    username: Mapped[str] = mapped_column(String(200), nullable=False)
    password_encrypted: Mapped[str] = mapped_column(String(500), nullable=False)

    # ── Universal Connection Fields ────────────────────────────────────
    connector_type: Mapped[str] = mapped_column(
        String(50), nullable=False, default="ORACLE_FUSION",
        comment="ORACLE_FUSION, ORACLE_DB, MSSQL, POSTGRESQL, MYSQL, DB2, ORACLE_EBS, SAP_ECC, SALESFORCE, etc.",
    )
    adapter_type: Mapped[str] = mapped_column(
        String(50), nullable=False, default="BIP_SOAP",
        comment="BIP_SOAP, REST_API, JDBC, ODBC, SOQL, ODATA, RFC_BAPI",
    )
    hostname: Mapped[str | None] = mapped_column(
        String(500), nullable=True,
        comment="Server hostname (for non-Oracle Fusion connections)",
    )
    port: Mapped[int | None] = mapped_column(Integer, nullable=True)
    database_name: Mapped[str | None] = mapped_column(
        String(200), nullable=True,
        comment="Database or service name",
    )
    schema_name: Mapped[str | None] = mapped_column(
        String(200), nullable=True,
        comment="Default schema to use",
    )
    connection_string_encrypted: Mapped[str | None] = mapped_column(
        String(1000), nullable=True,
        comment="Full connection string override (Fernet encrypted)",
    )
    api_key_encrypted: Mapped[str | None] = mapped_column(
        String(500), nullable=True,
        comment="API key (Fernet encrypted)",
    )
    api_key_header: Mapped[str] = mapped_column(
        String(100), nullable=False, default="X-API-Key",
        comment="Header name for API key auth",
    )
    adapter_config: Mapped[dict | None] = mapped_column(
        JSONB, nullable=True, default=dict,
        comment="Adapter-specific config: driver, dialect, SSL, SAP client, etc.",
    )
    batch_size: Mapped[int] = mapped_column(
        Integer, nullable=False, default=5000,
        comment="Default batch size for data extraction",
    )
    erp_system_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), nullable=True, index=True,
        comment="Link to Platform DB erp_systems table",
    )

    # Auth & API config (auto-detected from oracle_api_configs)
    auth_type: Mapped[str] = mapped_column(
        String(50), nullable=False, default="BASIC",
        comment="BASIC, OAUTH, TOKEN — detected from oracle_api_configs",
    )
    api_base_path: Mapped[str | None] = mapped_column(
        String(500), nullable=True, default="/fscmRestApi/resources",
        comment="REST API base path from oracle_api_configs",
    )
    rest_api_version: Mapped[str | None] = mapped_column(
        String(50), nullable=True,
        comment="REST API version e.g. 11.13.18.05",
    )
    # Reference back to the oracle_api_configs row (plain UUID, no FK)
    oracle_config_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), nullable=True, index=True,
        comment="Link to oracle_api_configs.id in Platform DB",
    )

    query_timeout_seconds: Mapped[int] = mapped_column(
        Integer, nullable=False, default=300
    )
    max_rows: Mapped[int] = mapped_column(Integer, nullable=False, default=100000)

    # Optional link to a DASM project (plain UUID — no FK across services)
    project_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), nullable=True, index=True
    )

    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    last_tested_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_test_status: Mapped[str | None] = mapped_column(String(50), nullable=True)
    last_test_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    # BIP Setup status — tracks whether DFMiner_SQL report is deployed
    bip_setup_status: Mapped[str | None] = mapped_column(
        String(50), nullable=True, default="pending",
        comment="BIP report status: pending, available, unavailable, setup_failed",
    )
    bip_report_path: Mapped[str | None] = mapped_column(
        String(500), nullable=True,
        comment="Path to deployed BIP report (e.g. /Custom/DFMiner/DFMiner_SQL.xdo)",
    )
    bip_data_source: Mapped[str | None] = mapped_column(
        String(100), nullable=True,
        comment="BIP data source used (e.g. ApplicationDB_FSCM)",
    )
    bip_last_setup_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True,
    )
    bip_last_setup_message: Mapped[str | None] = mapped_column(
        Text, nullable=True,
    )

    # ── HTTP Proxy ────────────────────────────────────────────────────
    proxy_url: Mapped[str | None] = mapped_column(
        String(500), nullable=True,
        comment="HTTP/HTTPS proxy URL (e.g. http://proxy.corp:8080)",
    )
    proxy_username_encrypted: Mapped[str | None] = mapped_column(
        String(500), nullable=True,
        comment="Proxy username (Fernet encrypted)",
    )
    proxy_password_encrypted: Mapped[str | None] = mapped_column(
        String(500), nullable=True,
        comment="Proxy password (Fernet encrypted)",
    )
    proxy_no_verify_ssl: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False,
        comment="Skip SSL verification when using proxy",
    )

    # ── OAuth2 Client Credentials ─────────────────────────────────────
    oauth_client_id_encrypted: Mapped[str | None] = mapped_column(
        String(500), nullable=True,
        comment="OAuth2 client ID (Fernet encrypted)",
    )
    oauth_client_secret_encrypted: Mapped[str | None] = mapped_column(
        String(500), nullable=True,
        comment="OAuth2 client secret (Fernet encrypted)",
    )
    oauth_token_url: Mapped[str | None] = mapped_column(
        String(500), nullable=True,
        comment="OAuth2 token endpoint URL",
    )
    oauth_scope: Mapped[str | None] = mapped_column(
        String(200), nullable=True,
        comment="OAuth2 scope (space-separated)",
    )

    # ── MFA / TOTP ────────────────────────────────────────────────────
    mfa_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False,
        comment="Require TOTP MFA when authenticating",
    )
    mfa_secret_encrypted: Mapped[str | None] = mapped_column(
        String(500), nullable=True,
        comment="TOTP shared secret (Fernet encrypted, base32)",
    )
