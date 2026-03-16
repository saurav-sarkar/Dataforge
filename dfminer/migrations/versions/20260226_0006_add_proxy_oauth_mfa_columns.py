"""Add proxy, OAuth, and MFA columns to dfminer_connections

Revision ID: 20260226_0006_add_proxy_oauth_mfa_columns
Revises: 20260226_0005_add_is_shared_to_saved_queries
Create Date: 2026-02-26 00:00:00
"""
from alembic import op
import sqlalchemy as sa

revision = '20260226_0006_add_proxy_oauth_mfa_columns'
down_revision = '20260226_0005_add_is_shared_to_saved_queries'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── HTTP Proxy columns ────────────────────────────────────────────
    op.add_column(
        'dfminer_connections',
        sa.Column('proxy_url', sa.String(500), nullable=True,
                  comment='HTTP/HTTPS proxy URL (e.g. http://proxy.corp:8080)'),
    )
    op.add_column(
        'dfminer_connections',
        sa.Column('proxy_username_encrypted', sa.String(500), nullable=True,
                  comment='Proxy username (Fernet encrypted)'),
    )
    op.add_column(
        'dfminer_connections',
        sa.Column('proxy_password_encrypted', sa.String(500), nullable=True,
                  comment='Proxy password (Fernet encrypted)'),
    )
    op.add_column(
        'dfminer_connections',
        sa.Column('proxy_no_verify_ssl', sa.Boolean(), nullable=False,
                  server_default='false',
                  comment='Skip SSL verification when using proxy'),
    )

    # ── OAuth2 Client Credentials columns ─────────────────────────────
    op.add_column(
        'dfminer_connections',
        sa.Column('oauth_client_id_encrypted', sa.String(500), nullable=True,
                  comment='OAuth2 client ID (Fernet encrypted)'),
    )
    op.add_column(
        'dfminer_connections',
        sa.Column('oauth_client_secret_encrypted', sa.String(500), nullable=True,
                  comment='OAuth2 client secret (Fernet encrypted)'),
    )
    op.add_column(
        'dfminer_connections',
        sa.Column('oauth_token_url', sa.String(500), nullable=True,
                  comment='OAuth2 token endpoint URL'),
    )
    op.add_column(
        'dfminer_connections',
        sa.Column('oauth_scope', sa.String(200), nullable=True,
                  comment='OAuth2 scope (space-separated)'),
    )

    # ── MFA / TOTP columns ────────────────────────────────────────────
    op.add_column(
        'dfminer_connections',
        sa.Column('mfa_enabled', sa.Boolean(), nullable=False,
                  server_default='false',
                  comment='Require TOTP MFA when authenticating'),
    )
    op.add_column(
        'dfminer_connections',
        sa.Column('mfa_secret_encrypted', sa.String(500), nullable=True,
                  comment='TOTP shared secret (Fernet encrypted, base32)'),
    )


def downgrade() -> None:
    op.drop_column('dfminer_connections', 'mfa_secret_encrypted')
    op.drop_column('dfminer_connections', 'mfa_enabled')
    op.drop_column('dfminer_connections', 'oauth_scope')
    op.drop_column('dfminer_connections', 'oauth_token_url')
    op.drop_column('dfminer_connections', 'oauth_client_secret_encrypted')
    op.drop_column('dfminer_connections', 'oauth_client_id_encrypted')
    op.drop_column('dfminer_connections', 'proxy_no_verify_ssl')
    op.drop_column('dfminer_connections', 'proxy_password_encrypted')
    op.drop_column('dfminer_connections', 'proxy_username_encrypted')
    op.drop_column('dfminer_connections', 'proxy_url')
