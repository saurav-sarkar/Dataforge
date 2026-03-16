"""
DFMiner -- Source Connector model.
Universal connection model supporting all source systems:
Oracle Fusion, Oracle DB, SQL Server, PostgreSQL, MySQL, Db2,
Oracle EBS, SAP ECC, Salesforce, Workday, Dynamics 365, etc.
"""
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, UUIDMixin, TimestampMixin, AuditMixin


class DFMinerSourceConnector(UUIDMixin, TimestampMixin, AuditMixin, Base):
    __tablename__ = "dfminer_source_connectors"

    # -- Identity -----------------------------------------------------------
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    # -- Connector & Adapter ------------------------------------------------
    connector_type: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True,
        comment="ORACLE_FUSION, ORACLE_DB, MSSQL, POSTGRESQL, MYSQL, DB2, "
                "ORACLE_EBS, SAP_ECC, SALESFORCE, WORKDAY, DYNAMICS365, "
                "QUICKBOOKS, GOLDMINE",
    )
    adapter_type: Mapped[str] = mapped_column(
        String(50), nullable=False,
        comment="BIP_SOAP, REST_API, JDBC, ODBC, SOQL, ODATA, RFC_BAPI",
    )

    # -- Connection Details -------------------------------------------------
    hostname: Mapped[str] = mapped_column(String(500), nullable=False)
    port: Mapped[int | None] = mapped_column(Integer, nullable=True)
    database_name: Mapped[str | None] = mapped_column(
        String(200), nullable=True, comment="Database / service name",
    )
    schema_name: Mapped[str | None] = mapped_column(
        String(200), nullable=True, comment="Schema name",
    )

    # -- Basic Auth ---------------------------------------------------------
    auth_type: Mapped[str] = mapped_column(
        String(50), nullable=False, default="BASIC",
        comment="BASIC, OAUTH, TOKEN, API_KEY, NTLM, KERBEROS, CERTIFICATE",
    )
    username: Mapped[str | None] = mapped_column(String(200), nullable=True)
    password_encrypted: Mapped[str | None] = mapped_column(String(500), nullable=True)

    # -- OAuth2 Client Credentials ------------------------------------------
    oauth_client_id_encrypted: Mapped[str | None] = mapped_column(
        String(500), nullable=True, comment="OAuth2 client ID (Fernet encrypted)",
    )
    oauth_client_secret_encrypted: Mapped[str | None] = mapped_column(
        String(500), nullable=True, comment="OAuth2 client secret (Fernet encrypted)",
    )
    oauth_token_url: Mapped[str | None] = mapped_column(
        String(500), nullable=True, comment="OAuth2 token endpoint URL",
    )
    oauth_scope: Mapped[str | None] = mapped_column(
        String(200), nullable=True, comment="OAuth2 scope (space-separated)",
    )

    # -- API Key Auth -------------------------------------------------------
    api_key_encrypted: Mapped[str | None] = mapped_column(
        String(500), nullable=True, comment="API key (Fernet encrypted)",
    )
    api_key_header: Mapped[str | None] = mapped_column(
        String(100), nullable=True, default="X-API-Key",
        comment="HTTP header name for API key",
    )

    # -- Connection String Override -----------------------------------------
    connection_string_encrypted: Mapped[str | None] = mapped_column(
        String(1000), nullable=True,
        comment="Full connection string override (Fernet encrypted)",
    )

    # -- Adapter-Specific Config (JSONB) ------------------------------------
    adapter_config: Mapped[dict | None] = mapped_column(
        JSONB, nullable=True,
        comment="Adapter-specific settings: driver, dialect, SSL, SAP client, etc.",
    )

    # -- HTTP Proxy ---------------------------------------------------------
    proxy_url: Mapped[str | None] = mapped_column(
        String(500), nullable=True,
        comment="HTTP/HTTPS proxy URL (e.g. http://proxy.corp:8080)",
    )
    proxy_username_encrypted: Mapped[str | None] = mapped_column(
        String(500), nullable=True, comment="Proxy username (Fernet encrypted)",
    )
    proxy_password_encrypted: Mapped[str | None] = mapped_column(
        String(500), nullable=True, comment="Proxy password (Fernet encrypted)",
    )
    proxy_no_verify_ssl: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False,
        comment="Skip SSL verification when using proxy",
    )

    # -- Query Defaults -----------------------------------------------------
    query_timeout_seconds: Mapped[int] = mapped_column(
        Integer, nullable=False, default=300,
    )
    max_rows: Mapped[int] = mapped_column(
        Integer, nullable=False, default=100000,
    )
    batch_size: Mapped[int] = mapped_column(
        Integer, nullable=False, default=5000,
    )

    # -- DASM Linking (cross-DB UUIDs, no FK) -------------------------------
    project_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), nullable=True, index=True,
        comment="Link to DASM project",
    )
    erp_system_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), nullable=True, index=True,
        comment="Link to erp_systems in Platform DB",
    )

    # -- Environment --------------------------------------------------------
    environment: Mapped[str] = mapped_column(
        String(50), nullable=False, default="DEV",
        comment="DEV, TEST, PROD",
    )

    # -- Status -------------------------------------------------------------
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    last_tested_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True,
    )
    last_test_status: Mapped[str | None] = mapped_column(
        String(50), nullable=True,
        comment="success, failed, timeout",
    )
    last_test_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    # -- MFA / TOTP ---------------------------------------------------------
    mfa_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False,
        comment="Require TOTP MFA when authenticating",
    )
    mfa_secret_encrypted: Mapped[str | None] = mapped_column(
        String(500), nullable=True,
        comment="TOTP shared secret (Fernet encrypted, base32)",
    )
