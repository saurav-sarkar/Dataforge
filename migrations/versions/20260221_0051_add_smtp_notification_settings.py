"""Add SMTP email notification settings to system_settings

Revision ID: 20260221_0051_add_smtp_settings
Revises: 20260220_0050_add_d8_business_rule
Create Date: 2026-02-21

Adds 12 SMTP-related rows to system_settings for email notification delivery.
Idempotent: uses INSERT ... WHERE NOT EXISTS to skip already-present rows.
"""

from alembic import op
import sqlalchemy as sa

revision = '20260221_0051_add_smtp_settings'
down_revision = '20260220_0050_add_d8_business_rule'
branch_labels = None
depends_on = None

SMTP_SETTINGS = [
    ("SMTP_ENABLED",              "false",                        "boolean",  "Email Notifications",          "Enable SMTP email delivery for notifications",                    False, False, None,           10),
    ("SMTP_HOST",                 "smtp.office365.com",           "string",   "SMTP Host",                    "SMTP server hostname",                                            False, False, None,           11),
    ("SMTP_PORT",                 "587",                          "number",   "SMTP Port",                    "SMTP server port (587 for STARTTLS, 465 for SSL)",                False, False, None,           12),
    ("SMTP_USE_TLS",              "true",                         "boolean",  "Use STARTTLS",                 "Enable STARTTLS encryption for SMTP connection",                  False, False, None,           13),
    ("SMTP_AUTH_METHOD",          "oauth2",                       "select",   "Authentication Method",        "SMTP authentication method",                                      False, False, "basic,oauth2", 14),
    ("SMTP_USERNAME",             "DataForgeAI@ethxsoftcon.com",  "string",   "SMTP Username",                "SMTP login username (usually the sender email address)",           False, False, None,           15),
    ("SMTP_PASSWORD",             "",                             "password", "SMTP Password / App Password", "SMTP password or App Password (for basic auth method)",           True,  False, None,           16),
    ("SMTP_OAUTH2_TENANT_ID",    "",                             "string",   "OAuth2 Tenant ID",             "Azure AD tenant ID for OAuth2 SMTP auth (reuse Teams tenant)",    False, False, None,           17),
    ("SMTP_OAUTH2_CLIENT_ID",    "",                             "string",   "OAuth2 Client ID",             "Azure AD app registration client ID for SMTP OAuth2",             False, False, None,           18),
    ("SMTP_OAUTH2_CLIENT_SECRET","",                             "password", "OAuth2 Client Secret",         "Azure AD app registration client secret for SMTP OAuth2",         True,  False, None,           19),
    ("SMTP_FROM_EMAIL",           "DataForgeAI@ethxsoftcon.com",  "string",   "From Email",                   "Sender email address for outgoing notifications",                 False, False, None,           20),
    ("SMTP_FROM_NAME",            "DataForge AI",                 "string",   "From Name",                    "Display name for the sender in email clients",                    False, False, None,           21),
]


def upgrade() -> None:
    for (key, val, vtype, dname, desc, secret, readonly, sel_opts, order) in SMTP_SETTINGS:
        sel_clause = f"'{sel_opts}'" if sel_opts else "NULL"
        op.execute(sa.text(f"""
            INSERT INTO system_settings
                (id, category, setting_key, setting_value, value_type,
                 display_name, description, is_secret, is_readonly,
                 select_options, display_order, created_at)
            SELECT
                gen_random_uuid(), 'notifications', :key, :val, :vtype,
                :dname, :desc, :secret, :readonly,
                {sel_clause}, :display_order, NOW()
            WHERE NOT EXISTS (
                SELECT 1 FROM system_settings
                WHERE category = 'notifications' AND setting_key = :key
            )
        """).bindparams(
            key=key, val=val, vtype=vtype,
            dname=dname, desc=desc,
            secret=secret, readonly=readonly,
            display_order=order,
        ))


def downgrade() -> None:
    for (key, *_rest) in SMTP_SETTINGS:
        op.execute(sa.text(
            "DELETE FROM system_settings WHERE category = 'notifications' AND setting_key = :key"
        ).bindparams(key=key))
