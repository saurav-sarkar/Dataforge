# Microsoft Teams Integration — Implementation Playbook

> **Project:** DataForge AI – DASM Module  
> **Feature:** Microsoft Teams Integration + @Mention System + Shoutouts  
> **Version:** 1.1 | February 2026  
> **Architecture Doc:** `DataForgeAI_MSTeams_Integration_Architecture.docx`  
> **Usage:** Execute phases sequentially with Claude Code. Each phase is self-contained and testable.

---

## Table of Contents

- [Pre-Implementation Analysis](#pre-implementation-analysis)
- [Phase 1: Environment Setup & Dependencies](#phase-1-environment-setup--dependencies)
- [Phase 2: Database Migrations — Teams Tables](#phase-2-database-migrations--teams-tables)
- [Phase 3: Database Migrations — Mentions & Shoutouts Tables](#phase-3-database-migrations--mentions--shoutouts-tables)
- [Phase 4: Database Migrations — User Table Extensions](#phase-4-database-migrations--user-table-extensions)
- [Phase 5: SQLAlchemy Models](#phase-5-sqlalchemy-models)
- [Phase 6: Pydantic Schemas](#phase-6-pydantic-schemas)
- [Phase 7: Microsoft Graph API Client Service](#phase-7-microsoft-graph-api-client-service)
- [Phase 8: Teams Notification Service](#phase-8-teams-notification-service)
- [Phase 9: User Sync Service (Entra ID)](#phase-9-user-sync-service-entra-id)
- [Phase 10: Role Mapping Service](#phase-10-role-mapping-service)
- [Phase 11: Mention Parser & Resolver Service](#phase-11-mention-parser--resolver-service)
- [Phase 12: Mention Deep Link Service](#phase-12-mention-deep-link-service)
- [Phase 13: Shoutout Service](#phase-13-shoutout-service)
- [Phase 14: Celery Worker Tasks](#phase-14-celery-worker-tasks)
- [Phase 15: API Endpoints — Teams](#phase-15-api-endpoints--teams)
- [Phase 16: API Endpoints — Mentions](#phase-16-api-endpoints--mentions)
- [Phase 17: API Endpoints — Shoutouts](#phase-17-api-endpoints--shoutouts)
- [Phase 18: Router Registration & Integration Wiring](#phase-18-router-registration--integration-wiring)
- [Phase 19: Unit Tests — Teams Services](#phase-19-unit-tests--teams-services)
- [Phase 20: Unit Tests — Mention Services](#phase-20-unit-tests--mention-services)
- [Phase 21: Unit Tests — Shoutout Service](#phase-21-unit-tests--shoutout-service)
- [Phase 22: Integration Tests](#phase-22-integration-tests)
- [Phase 23: End-to-End Tests](#phase-23-end-to-end-tests)
- [Appendix A: Fixture Data & Mock Responses](#appendix-a-fixture-data--mock-responses)
- [Appendix B: Docker & Deployment Notes](#appendix-b-docker--deployment-notes)
- [Appendix C: Frontend Components Checklist](#appendix-c-frontend-components-checklist)
- [Implementation Summary](#implementation-summary)

---

## Pre-Implementation Analysis

### 🔍 Learning Goal
Understand the existing codebase patterns, database schema, notification system, user management, and Celery worker infrastructure before writing any code. Every new file must follow these exact patterns.

### Claude Code: Pre-Read Commands

Run these commands to study the existing implementation before starting any phase:

```bash
# 1. Study the existing notification system (your primary integration point)
cat schemas/notification_schemas.py
cat services/notification_service.py
cat api/v1/endpoints/notification_endpoints.py
cat src/models/notification_models.py

# 2. Study user management (you're extending this for Entra ID)
cat schemas/user_schemas.py
cat services/user_service.py
cat api/v1/endpoints/user_endpoints.py
cat src/models/user_models.py

# 3. Study role management (you're mapping Entra groups to these roles)
cat schemas/role_schemas.py
cat services/role_service.py
cat api/v1/endpoints/role_endpoints.py

# 4. Study the router pattern (you'll register 3 new routers)
cat api/v1/router.py

# 5. Study existing Celery worker patterns
cat src/workers/celery_app.py
ls src/workers/tasks/
cat src/workers/tasks/notification_tasks.py  # if exists

# 6. Study database configuration
cat src/core/database.py

# 7. Study authentication dependency
cat api/dependencies/auth.py

# 8. Study existing test patterns
ls tests/unit/
ls tests/e2e/
ls tests/integration/
cat tests/conftest.py  # shared fixtures

# 9. Examine docker-compose for worker volumes and env vars
cat docker-compose.yml | grep -A 30 "worker:"

# 10. Check current .env for existing variables
cat .env | head -80
```

### What Already Exists (DO NOT recreate)

#### Database Tables (platform_db) — READ these to understand the schema

| Table | Rows | Role in Teams Integration |
|-------|------|---------------------------|
| `users` | 16+ | **READ/WRITE** — Add ms_entra_oid, ms_teams_user_id, ms_tenant_id, auth_provider, mention_handle columns |
| `user_roles` | 16 | **WRITE** — Auto-assign roles based on Entra group mappings |
| `roles` | 16 | **READ** — Map Entra groups to existing DataForge roles (PM, DC_LEAD, etc.) |
| `notifications` | varies | **WRITE** — Create notifications with delivery_channel=teams and event_type=mention |
| `notification_preferences` | varies | **WRITE** — Add teams_enabled, teams_mention_notify columns |
| `projects` | varies | **READ** — Link projects to Teams channels |
| `waves` | varies | **READ** — Scope role mappings and @mentions to waves |

#### Existing Services — STUDY these for patterns

| Service File | Pattern to Follow |
|-------------|-------------------|
| `services/notification_service.py` | How to create notifications, dispatch to channels, handle preferences |
| `services/user_service.py` | CRUD patterns for users, password hashing, activation/deactivation |
| `services/role_service.py` | Role assignment, bulk operations, sign-off scope queries |
| `services/file_service.py` | Example of a service with Celery task dispatch |

#### Existing API Patterns — FOLLOW exactly

| Pattern | Convention |
|---------|-----------|
| Router prefix | `/api/v1/{module}` — e.g., `/api/v1/teams`, `/api/v1/mentions`, `/api/v1/shoutouts` |
| Auth dependency | `Depends(get_current_user)` from `api/dependencies/auth.py` |
| Response models | Pydantic schemas in `schemas/` folder |
| Error handling | `HTTPException` with appropriate status codes |
| Pagination | `skip: int = 0, limit: int = 50` query params |
| UUID params | `{entity_id}: UUID` path params |

### Existing Notification Channels (Your Pattern to Extend)

The notification system currently supports these `NotificationTypeEnum` values:

```python
class NotificationTypeEnum(str, Enum):
    in_app = "in_app"
    email = "email"
    slack = "slack"
    webhook = "webhook"
    # You will add: teams = "teams"
```

The notification_preferences table has columns: `in_app_enabled`, `email_enabled`, `slack_enabled`. You will add: `teams_enabled`, `teams_personal_chat`, `teams_activity_feed`, `teams_mention_notify`.

### File Structure Overview

```
C:\MyWorkspace\DataForgeAI\dataforgeAI-repos\df-DASM\
├── api/v1/endpoints/
│   ├── teams_endpoints.py          ← NEW (Phase 15)
│   ├── mention_endpoints.py        ← NEW (Phase 16)
│   ├── shoutout_endpoints.py       ← NEW (Phase 17)
│   ├── notification_endpoints.py   ← EXISTS (study this)
│   └── user_endpoints.py           ← EXISTS (study this)
├── schemas/
│   ├── teams_schemas.py            ← NEW (Phase 6)
│   ├── mention_schemas.py          ← NEW (Phase 6)
│   ├── shoutout_schemas.py         ← NEW (Phase 6)
│   └── notification_schemas.py     ← EXISTS (study this)
├── services/
│   ├── teams_service.py            ← NEW (Phase 7) — Graph API client
│   ├── teams_notification_service.py  ← NEW (Phase 8) — Adaptive Cards
│   ├── teams_user_sync_service.py  ← NEW (Phase 9) — Entra ID sync
│   ├── teams_role_mapping_service.py  ← NEW (Phase 10) — Group→Role
│   ├── mention_service.py          ← NEW (Phase 11) — @mention parser
│   ├── mention_deeplink_service.py ← NEW (Phase 12) — Deep links
│   ├── shoutout_service.py         ← NEW (Phase 13) — Shoutouts
│   └── notification_service.py     ← EXISTS (extend for Teams channel)
├── src/models/
│   ├── teams_models.py             ← NEW (Phase 5)
│   ├── mention_models.py           ← NEW (Phase 5)
│   ├── shoutout_models.py          ← NEW (Phase 5)
│   └── user_models.py              ← EXISTS (add columns)
├── src/workers/tasks/
│   ├── teams_tasks.py              ← NEW (Phase 14)
│   └── mention_tasks.py            ← NEW (Phase 14)
├── migrations/versions/
│   ├── xxx_add_teams_integration.py    ← NEW (Phase 2)
│   ├── xxx_add_mentions_shoutouts.py   ← NEW (Phase 3)
│   └── xxx_extend_users_for_teams.py   ← NEW (Phase 4)
├── tests/
│   ├── unit/
│   │   ├── test_teams_service.py       ← NEW (Phase 19)
│   │   ├── test_mention_service.py     ← NEW (Phase 20)
│   │   └── test_shoutout_service.py    ← NEW (Phase 21)
│   ├── integration/
│   │   └── test_teams_integration.py   ← NEW (Phase 22)
│   └── e2e/
│       ├── test_teams_e2e.py           ← NEW (Phase 23)
│       └── test_mentions_e2e.py        ← NEW (Phase 23)
└── frontend/  (Phase covered in Appendix C)
```

---

## Phase 1: Environment Setup & Dependencies

### 🔍 Learning Goal
Install Microsoft-specific Python packages and configure Azure AD environment variables. Understand how MSAL and the Graph SDK authenticate with Microsoft services.

### Claude Code: Pre-Read

```bash
# Understand current dependencies
cat requirements.txt
cat .env | grep -i "auth\|secret\|jwt"
cat docker-compose.yml | grep -A 5 "MS_\|AUTH0_\|SECRET"
```

### Step 1.1: Add Python Dependencies

**File:** `requirements.txt`  
**Action:** Append these lines at the end of the existing file

```text
# Microsoft Teams Integration
msal>=1.28.0
msgraph-sdk>=1.2.0
botbuilder-core>=4.16.0
botbuilder-schema>=4.16.0
```

### Step 1.2: Add Environment Variables

**File:** `.env`  
**Action:** Add a new section at the end

```bash
# ========================================
# Microsoft Teams Integration
# ========================================
MS_TENANT_ID=your-azure-tenant-id
MS_CLIENT_ID=your-app-registration-client-id
MS_CLIENT_SECRET=your-app-registration-client-secret
MS_BOT_ID=your-bot-framework-bot-id
MS_BOT_SECRET=your-bot-framework-secret
MS_GRAPH_BASE_URL=https://graph.microsoft.com/v1.0
MS_REDIRECT_URI=http://localhost:3000/auth/microsoft/callback

# Teams Sync Configuration
TEAMS_SYNC_ENABLED=false
TEAMS_SYNC_SCHEDULE=*/15 * * * *
TEAMS_NOTIFICATION_ENABLED=false
TEAMS_DEFAULT_CHANNEL_ID=

# @Mention Configuration
MENTION_RATE_LIMIT=50
MENTION_AUTOCOMPLETE_CACHE_TTL=300
```

### Step 1.3: Update docker-compose.yml — API Service

**File:** `docker-compose.yml`  
**Action:** Add these environment variables to the `api:` service `environment:` block, after the existing Auth0 variables

```yaml
      # Microsoft Teams Integration
      MS_TENANT_ID: ${MS_TENANT_ID}
      MS_CLIENT_ID: ${MS_CLIENT_ID}
      MS_CLIENT_SECRET: ${MS_CLIENT_SECRET}
      MS_BOT_ID: ${MS_BOT_ID}
      MS_BOT_SECRET: ${MS_BOT_SECRET}
      MS_GRAPH_BASE_URL: ${MS_GRAPH_BASE_URL:-https://graph.microsoft.com/v1.0}
      MS_REDIRECT_URI: ${MS_REDIRECT_URI}
      TEAMS_SYNC_ENABLED: ${TEAMS_SYNC_ENABLED:-false}
      TEAMS_SYNC_SCHEDULE: ${TEAMS_SYNC_SCHEDULE:-*/15 * * * *}
      TEAMS_NOTIFICATION_ENABLED: ${TEAMS_NOTIFICATION_ENABLED:-false}
      TEAMS_DEFAULT_CHANNEL_ID: ${TEAMS_DEFAULT_CHANNEL_ID:-}
      MENTION_RATE_LIMIT: ${MENTION_RATE_LIMIT:-50}
      MENTION_AUTOCOMPLETE_CACHE_TTL: ${MENTION_AUTOCOMPLETE_CACHE_TTL:-300}
```

### Step 1.4: Update docker-compose.yml — Worker Service

**File:** `docker-compose.yml`  
**Action:** Add the same Teams environment variables to the `worker:` service (the worker needs them for Celery tasks that call Graph API)

```yaml
      # Microsoft Teams Integration (worker needs these for delivery tasks)
      MS_TENANT_ID: ${MS_TENANT_ID}
      MS_CLIENT_ID: ${MS_CLIENT_ID}
      MS_CLIENT_SECRET: ${MS_CLIENT_SECRET}
      MS_BOT_ID: ${MS_BOT_ID}
      MS_BOT_SECRET: ${MS_BOT_SECRET}
      MS_GRAPH_BASE_URL: ${MS_GRAPH_BASE_URL:-https://graph.microsoft.com/v1.0}
      TEAMS_NOTIFICATION_ENABLED: ${TEAMS_NOTIFICATION_ENABLED:-false}
      TEAMS_DEFAULT_CHANNEL_ID: ${TEAMS_DEFAULT_CHANNEL_ID:-}
      MENTION_RATE_LIMIT: ${MENTION_RATE_LIMIT:-50}
```

### Step 1.5: Create Config Module

**File:** `src/core/teams_config.py`  
**Action:** Create new file

```python
"""
Microsoft Teams integration configuration.
Reads from environment variables with sensible defaults.
"""
import os
from dataclasses import dataclass, field


@dataclass
class TeamsConfig:
    """Configuration for Microsoft Teams integration."""
    
    # Azure AD / Entra ID
    tenant_id: str = field(default_factory=lambda: os.getenv("MS_TENANT_ID", ""))
    client_id: str = field(default_factory=lambda: os.getenv("MS_CLIENT_ID", ""))
    client_secret: str = field(default_factory=lambda: os.getenv("MS_CLIENT_SECRET", ""))
    
    # Bot Framework
    bot_id: str = field(default_factory=lambda: os.getenv("MS_BOT_ID", ""))
    bot_secret: str = field(default_factory=lambda: os.getenv("MS_BOT_SECRET", ""))
    
    # Graph API
    graph_base_url: str = field(
        default_factory=lambda: os.getenv("MS_GRAPH_BASE_URL", "https://graph.microsoft.com/v1.0")
    )
    redirect_uri: str = field(default_factory=lambda: os.getenv("MS_REDIRECT_URI", ""))
    
    # Sync
    sync_enabled: bool = field(
        default_factory=lambda: os.getenv("TEAMS_SYNC_ENABLED", "false").lower() == "true"
    )
    sync_schedule: str = field(
        default_factory=lambda: os.getenv("TEAMS_SYNC_SCHEDULE", "*/15 * * * *")
    )
    
    # Notifications
    notification_enabled: bool = field(
        default_factory=lambda: os.getenv("TEAMS_NOTIFICATION_ENABLED", "false").lower() == "true"
    )
    default_channel_id: str = field(
        default_factory=lambda: os.getenv("TEAMS_DEFAULT_CHANNEL_ID", "")
    )
    
    # @Mentions
    mention_rate_limit: int = field(
        default_factory=lambda: int(os.getenv("MENTION_RATE_LIMIT", "50"))
    )
    autocomplete_cache_ttl: int = field(
        default_factory=lambda: int(os.getenv("MENTION_AUTOCOMPLETE_CACHE_TTL", "300"))
    )
    
    @property
    def authority(self) -> str:
        return f"https://login.microsoftonline.com/{self.tenant_id}"
    
    @property
    def graph_scopes(self) -> list[str]:
        return ["https://graph.microsoft.com/.default"]
    
    @property
    def is_configured(self) -> bool:
        return bool(self.tenant_id and self.client_id and self.client_secret)


def get_teams_config() -> TeamsConfig:
    """Factory function for dependency injection."""
    return TeamsConfig()
```

### ✅ Verification Checkpoint

```bash
# Rebuild containers with new dependencies
docker-compose down
docker-compose build api worker
docker-compose up -d

# Verify MSAL is installed
docker exec -it df-dasm-api python -c "import msal; print(f'MSAL {msal.__version__}')"

# Verify msgraph-sdk is installed
docker exec -it df-dasm-api python -c "from msgraph import GraphServiceClient; print('Graph SDK OK')"

# Verify config module loads
docker exec -it df-dasm-api python -c "from src.core.teams_config import get_teams_config; c = get_teams_config(); print(f'Configured: {c.is_configured}')"

# Verify worker also has the packages
docker exec -it df-dasm-worker python -c "import msal; print('Worker MSAL OK')"
```

---

## Phase 2: Database Migrations — Teams Tables

### 🔍 Learning Goal
Create the `teams_config` and `teams_role_mappings` tables using Alembic, following the exact patterns from existing migrations.

### Claude Code: Pre-Read

```bash
# Study existing migration patterns
ls migrations/versions/ | head -10
cat migrations/versions/$(ls migrations/versions/ | head -1)  # examine a recent migration
cat src/core/database.py  # understand Base, engine, session patterns
```

### Step 2.1: Create Alembic Migration

**File:** `migrations/versions/xxx_add_teams_integration.py`  
**Action:** Create via `alembic revision --autogenerate -m "add_teams_integration"` OR create manually

```python
"""add teams integration tables

Revision ID: teams_001
Revises: <previous_head>
Create Date: 2026-02-09
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers
revision = 'teams_001'
down_revision = '<FILL_IN_CURRENT_HEAD>'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ─── teams_config ────────────────────────────────────────
    op.create_table(
        'teams_config',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('tenant_id', sa.String(36), nullable=False, comment='Azure AD Tenant ID'),
        sa.Column('client_id', sa.String(100), nullable=False, comment='App Registration Client ID'),
        sa.Column('client_secret_enc', sa.Text(), nullable=False, comment='Encrypted client secret'),
        sa.Column('bot_id', sa.String(100), nullable=True, comment='Bot Framework Bot ID'),
        sa.Column('bot_secret_enc', sa.Text(), nullable=True, comment='Encrypted bot secret'),
        sa.Column('graph_base_url', sa.String(200), server_default='https://graph.microsoft.com/v1.0', nullable=False),
        sa.Column('redirect_uri', sa.String(500), nullable=True),
        sa.Column('sync_enabled', sa.Boolean(), server_default='false', nullable=False),
        sa.Column('sync_scope', sa.String(20), server_default='all', nullable=False, comment='all, groups, filter'),
        sa.Column('sync_scope_filter', postgresql.JSONB(), nullable=True, comment='Group IDs or attribute filter'),
        sa.Column('sync_schedule', sa.String(50), server_default='*/15 * * * *', nullable=False),
        sa.Column('auto_provision', sa.Boolean(), server_default='true', nullable=False),
        sa.Column('deactivation_policy', sa.String(20), server_default='flag', nullable=False, comment='auto or flag'),
        sa.Column('default_role_code', sa.String(50), server_default='VIEWER', nullable=False),
        sa.Column('mention_handle_strategy', sa.String(20), server_default='upn_prefix', nullable=False),
        sa.Column('delta_link', sa.Text(), nullable=True, comment='Microsoft Graph delta link for incremental sync'),
        sa.Column('last_full_sync_at', sa.DateTime(), nullable=True),
        sa.Column('last_delta_sync_at', sa.DateTime(), nullable=True),
        sa.Column('last_sync_user_count', sa.Integer(), nullable=True),
        sa.Column('last_sync_error', sa.Text(), nullable=True),
        sa.Column('notification_enabled', sa.Boolean(), server_default='false', nullable=False),
        sa.Column('default_channel_id', sa.String(255), nullable=True),
        sa.Column('is_active', sa.Boolean(), server_default='true', nullable=False),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('created_by', sa.String(100), nullable=True),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )

    # ─── teams_role_mappings ─────────────────────────────────
    op.create_table(
        'teams_role_mappings',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('teams_config_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('entra_group_id', sa.String(36), nullable=False, comment='Entra ID security group Object ID'),
        sa.Column('entra_group_name', sa.String(200), nullable=True, comment='Cached display name'),
        sa.Column('dataforge_role_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('project_scope', postgresql.UUID(as_uuid=True), nullable=True, comment='Limit to specific project'),
        sa.Column('wave_scope', postgresql.UUID(as_uuid=True), nullable=True, comment='Limit to specific wave'),
        sa.Column('priority', sa.Integer(), server_default='0', nullable=False, comment='Higher wins conflicts'),
        sa.Column('is_active', sa.Boolean(), server_default='true', nullable=False),
        sa.Column('auto_revoke', sa.Boolean(), server_default='true', nullable=False),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['teams_config_id'], ['teams_config.id'], name='fk_role_mappings_teams_config'),
        sa.ForeignKeyConstraint(['dataforge_role_id'], ['roles.id'], name='fk_role_mappings_role'),
        sa.ForeignKeyConstraint(['project_scope'], ['projects.id'], name='fk_role_mappings_project'),
        sa.ForeignKeyConstraint(['wave_scope'], ['waves.id'], name='fk_role_mappings_wave'),
        sa.ForeignKeyConstraint(['created_by'], ['users.id'], name='fk_role_mappings_created_by'),
    )
    op.create_index('idx_role_mappings_entra_group', 'teams_role_mappings', ['entra_group_id'])
    op.create_index('idx_role_mappings_role', 'teams_role_mappings', ['dataforge_role_id'])
    op.create_index('idx_role_mappings_active', 'teams_role_mappings', ['is_active'])

    # ─── teams_channel_mappings ──────────────────────────────
    op.create_table(
        'teams_channel_mappings',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('teams_config_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('project_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('channel_type', sa.String(20), nullable=False, comment='project, alert, general'),
        sa.Column('teams_team_id', sa.String(255), nullable=False),
        sa.Column('teams_channel_id', sa.String(255), nullable=False),
        sa.Column('teams_channel_name', sa.String(200), nullable=True),
        sa.Column('is_active', sa.Boolean(), server_default='true', nullable=False),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['teams_config_id'], ['teams_config.id']),
        sa.ForeignKeyConstraint(['project_id'], ['projects.id']),
    )
    op.create_index('idx_channel_mappings_project', 'teams_channel_mappings', ['project_id'])


def downgrade() -> None:
    op.drop_table('teams_channel_mappings')
    op.drop_table('teams_role_mappings')
    op.drop_table('teams_config')
```

### ✅ Verification Checkpoint

```bash
# Run migration
docker exec -it df-dasm-api alembic upgrade head

# Verify tables exist
docker exec -it df-dasm-api python -c "
from sqlalchemy import create_engine, inspect
import os
engine = create_engine(os.getenv('PLATFORM_DATABASE_URL'))
inspector = inspect(engine)
tables = [t for t in inspector.get_table_names() if 'teams' in t]
print(f'Teams tables: {tables}')
for t in tables:
    cols = [c['name'] for c in inspector.get_columns(t)]
    print(f'  {t}: {len(cols)} columns — {cols}')
"
```

---

## Phase 3: Database Migrations — Mentions & Shoutouts Tables

### 🔍 Learning Goal
Create the `mentions` and `shoutouts` tables. Understand PostgreSQL trigram indexes for fast fuzzy search.

### Claude Code: Pre-Read

```bash
# Study how notifications table is structured (mentions follows similar patterns)
cat src/models/notification_models.py
```

### Step 3.1: Create Migration

**File:** `migrations/versions/xxx_add_mentions_shoutouts.py`

```python
"""add mentions and shoutouts tables

Revision ID: teams_002
Revises: teams_001
Create Date: 2026-02-09
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = 'teams_002'
down_revision = 'teams_001'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Enable pg_trgm extension for fuzzy search on mentions autocomplete
    op.execute('CREATE EXTENSION IF NOT EXISTS pg_trgm')

    # ─── mentions ────────────────────────────────────────────
    op.create_table(
        'mentions',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('mentioner_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('mentioned_user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('source_module', sa.String(50), nullable=False, comment='files, mapping, governance, shoutouts, etc.'),
        sa.Column('source_entity_type', sa.String(50), nullable=False, comment='project, wave, file, mapping, sign_off, etc.'),
        sa.Column('source_entity_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('source_field', sa.String(100), nullable=True, comment='comment, notes, status_update, etc.'),
        sa.Column('text_excerpt', sa.Text(), nullable=True, comment='Up to 200 chars surrounding the mention'),
        sa.Column('mention_offset', sa.Integer(), nullable=True),
        sa.Column('mention_length', sa.Integer(), nullable=True),
        sa.Column('deep_link_url', sa.String(500), nullable=True),
        sa.Column('notification_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('teams_message_id', sa.String(255), nullable=True),
        sa.Column('is_read', sa.Boolean(), server_default='false', nullable=False),
        sa.Column('read_at', sa.DateTime(), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), server_default='false', nullable=False),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['mentioner_id'], ['users.id'], name='fk_mentions_mentioner'),
        sa.ForeignKeyConstraint(['mentioned_user_id'], ['users.id'], name='fk_mentions_mentioned'),
        sa.ForeignKeyConstraint(['notification_id'], ['notifications.id'], name='fk_mentions_notification'),
    )
    op.create_index('idx_mentions_mentioned_user', 'mentions', ['mentioned_user_id'])
    op.create_index('idx_mentions_mentioner', 'mentions', ['mentioner_id'])
    op.create_index('idx_mentions_source_entity', 'mentions', ['source_module', 'source_entity_id'])
    op.create_index('idx_mentions_is_read', 'mentions', ['is_read'], postgresql_where=sa.text('is_read = false'))
    op.create_index('idx_mentions_created_at', 'mentions', ['created_at'])

    # ─── shoutouts ───────────────────────────────────────────
    op.create_table(
        'shoutouts',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('sender_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('recipient_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('message', sa.Text(), nullable=False),
        sa.Column('message_mentions', postgresql.JSONB(), nullable=True, comment='Parsed mention tokens'),
        sa.Column('category', sa.String(50), nullable=False, comment='teamwork, innovation, quality, delivery, mentorship'),
        sa.Column('project_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('wave_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('visibility', sa.String(20), server_default='public', nullable=False, comment='public, private, team'),
        sa.Column('source', sa.String(20), server_default='dataforge', nullable=False, comment='dataforge or teams'),
        sa.Column('teams_message_id', sa.String(255), nullable=True),
        sa.Column('reaction_count', sa.Integer(), server_default='0', nullable=False),
        sa.Column('is_pinned', sa.Boolean(), server_default='false', nullable=False),
        sa.Column('is_deleted', sa.Boolean(), server_default='false', nullable=False),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['sender_id'], ['users.id'], name='fk_shoutouts_sender'),
        sa.ForeignKeyConstraint(['recipient_id'], ['users.id'], name='fk_shoutouts_recipient'),
        sa.ForeignKeyConstraint(['project_id'], ['projects.id'], name='fk_shoutouts_project'),
        sa.ForeignKeyConstraint(['wave_id'], ['waves.id'], name='fk_shoutouts_wave'),
    )
    op.create_index('idx_shoutouts_sender', 'shoutouts', ['sender_id'])
    op.create_index('idx_shoutouts_recipient', 'shoutouts', ['recipient_id'])
    op.create_index('idx_shoutouts_project', 'shoutouts', ['project_id'])
    op.create_index('idx_shoutouts_category', 'shoutouts', ['category'])
    op.create_index('idx_shoutouts_created_at', 'shoutouts', ['created_at'])

    # ─── shoutout_reactions ──────────────────────────────────
    op.create_table(
        'shoutout_reactions',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('shoutout_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('reaction_type', sa.String(20), server_default='like', nullable=False),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['shoutout_id'], ['shoutouts.id'], name='fk_reactions_shoutout'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], name='fk_reactions_user'),
        sa.UniqueConstraint('shoutout_id', 'user_id', name='uq_shoutout_user_reaction'),
    )


def downgrade() -> None:
    op.drop_table('shoutout_reactions')
    op.drop_table('shoutouts')
    op.drop_table('mentions')
    op.execute('DROP EXTENSION IF EXISTS pg_trgm')
```

### ✅ Verification Checkpoint

```bash
docker exec -it df-dasm-api alembic upgrade head

docker exec -it df-dasm-api python -c "
from sqlalchemy import create_engine, inspect
import os
engine = create_engine(os.getenv('PLATFORM_DATABASE_URL'))
inspector = inspect(engine)
for t in ['mentions', 'shoutouts', 'shoutout_reactions']:
    cols = [c['name'] for c in inspector.get_columns(t)]
    print(f'{t}: {len(cols)} columns')
"
```

---

## Phase 4: Database Migrations — User Table Extensions

### 🔍 Learning Goal
Add Microsoft identity columns to the existing `users` table and Teams-specific columns to `notification_preferences`. Understand ALTER TABLE with nullable columns for backward compatibility.

### Claude Code: Pre-Read

```bash
# Examine current users table structure
docker exec -it df-dasm-api python -c "
from sqlalchemy import create_engine, inspect
import os
engine = create_engine(os.getenv('PLATFORM_DATABASE_URL'))
cols = [c['name'] for c in inspect(engine).get_columns('users')]
print('Current users columns:', cols)
"

# Examine current notification_preferences
docker exec -it df-dasm-api python -c "
from sqlalchemy import create_engine, inspect
import os
engine = create_engine(os.getenv('PLATFORM_DATABASE_URL'))
cols = [c['name'] for c in inspect(engine).get_columns('notification_preferences')]
print('Current notification_preferences columns:', cols)
"
```

### Step 4.1: Create Migration

**File:** `migrations/versions/xxx_extend_users_for_teams.py`

```python
"""extend users and notification_preferences for teams

Revision ID: teams_003
Revises: teams_002
Create Date: 2026-02-09
"""
from alembic import op
import sqlalchemy as sa

revision = 'teams_003'
down_revision = 'teams_002'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ─── Extend users table ──────────────────────────────────
    op.add_column('users', sa.Column('ms_entra_oid', sa.String(36), nullable=True, comment='Entra ID Object ID'))
    op.add_column('users', sa.Column('ms_teams_user_id', sa.String(255), nullable=True, comment='Teams user ID for bot messaging'))
    op.add_column('users', sa.Column('ms_tenant_id', sa.String(36), nullable=True))
    op.add_column('users', sa.Column('ms_display_name', sa.String(200), nullable=True))
    op.add_column('users', sa.Column('ms_job_title', sa.String(200), nullable=True))
    op.add_column('users', sa.Column('ms_department', sa.String(200), nullable=True))
    op.add_column('users', sa.Column('ms_office_location', sa.String(200), nullable=True))
    op.add_column('users', sa.Column('ms_presence_status', sa.String(20), nullable=True))
    op.add_column('users', sa.Column('ms_last_synced_at', sa.DateTime(), nullable=True))
    op.add_column('users', sa.Column('auth_provider', sa.String(20), server_default='local', nullable=False))
    op.add_column('users', sa.Column('ms_refresh_token_enc', sa.Text(), nullable=True))
    op.add_column('users', sa.Column('mention_handle', sa.String(100), nullable=True, comment='Preferred @mention handle'))

    # Indexes for user lookup during sync and @mention autocomplete
    op.create_index('idx_users_ms_entra_oid', 'users', ['ms_entra_oid'], unique=True, postgresql_where=sa.text('ms_entra_oid IS NOT NULL'))
    op.create_index('idx_users_ms_teams_user_id', 'users', ['ms_teams_user_id'])
    op.create_index('idx_users_auth_provider', 'users', ['auth_provider'])
    op.create_index('idx_users_mention_handle', 'users', ['mention_handle'])
    
    # Trigram indexes for fuzzy @mention autocomplete search
    op.execute("CREATE INDEX idx_users_username_trgm ON users USING gin (username gin_trgm_ops)")
    op.execute("CREATE INDEX idx_users_full_name_trgm ON users USING gin (full_name gin_trgm_ops)")
    op.execute("CREATE INDEX idx_users_mention_handle_trgm ON users USING gin (mention_handle gin_trgm_ops) WHERE mention_handle IS NOT NULL")

    # ─── Extend notification_preferences ─────────────────────
    op.add_column('notification_preferences', sa.Column('teams_enabled', sa.Boolean(), server_default='false', nullable=False))
    op.add_column('notification_preferences', sa.Column('teams_personal_chat', sa.Boolean(), server_default='true', nullable=False))
    op.add_column('notification_preferences', sa.Column('teams_activity_feed', sa.Boolean(), server_default='true', nullable=False))
    op.add_column('notification_preferences', sa.Column('teams_mention_notify', sa.Boolean(), server_default='true', nullable=False))
    op.add_column('notification_preferences', sa.Column('teams_quiet_hours_override', sa.Boolean(), server_default='false', nullable=False))


def downgrade() -> None:
    # notification_preferences
    op.drop_column('notification_preferences', 'teams_quiet_hours_override')
    op.drop_column('notification_preferences', 'teams_mention_notify')
    op.drop_column('notification_preferences', 'teams_activity_feed')
    op.drop_column('notification_preferences', 'teams_personal_chat')
    op.drop_column('notification_preferences', 'teams_enabled')
    
    # users indexes
    op.execute("DROP INDEX IF EXISTS idx_users_mention_handle_trgm")
    op.execute("DROP INDEX IF EXISTS idx_users_full_name_trgm")
    op.execute("DROP INDEX IF EXISTS idx_users_username_trgm")
    op.drop_index('idx_users_mention_handle')
    op.drop_index('idx_users_auth_provider')
    op.drop_index('idx_users_ms_teams_user_id')
    op.drop_index('idx_users_ms_entra_oid')
    
    # users columns
    for col in ['mention_handle', 'ms_refresh_token_enc', 'auth_provider', 'ms_last_synced_at',
                'ms_presence_status', 'ms_office_location', 'ms_department', 'ms_job_title',
                'ms_display_name', 'ms_tenant_id', 'ms_teams_user_id', 'ms_entra_oid']:
        op.drop_column('users', col)
```

### ✅ Verification Checkpoint

```bash
docker exec -it df-dasm-api alembic upgrade head

# Verify new columns on users
docker exec -it df-dasm-api python -c "
from sqlalchemy import create_engine, inspect
import os
engine = create_engine(os.getenv('PLATFORM_DATABASE_URL'))
cols = [c['name'] for c in inspect(engine).get_columns('users')]
ms_cols = [c for c in cols if c.startswith('ms_') or c in ('auth_provider', 'mention_handle')]
print(f'New Microsoft columns on users: {ms_cols}')
"

# Verify trigram extension
docker exec -it df-dasm-api python -c "
from sqlalchemy import create_engine, text
import os
engine = create_engine(os.getenv('PLATFORM_DATABASE_URL'))
with engine.connect() as conn:
    result = conn.execute(text(\"SELECT extname FROM pg_extension WHERE extname = 'pg_trgm'\"))
    print(f'pg_trgm installed: {result.fetchone() is not None}')
"
```

---

## Phase 5: SQLAlchemy Models

### 🔍 Learning Goal
Create SQLAlchemy ORM models for the new tables. Follow the exact patterns from existing models (Base class, UUID primary keys, relationship definitions).

### Claude Code: Pre-Read

```bash
# Study existing model patterns — copy these conventions exactly
cat src/models/user_models.py
cat src/models/notification_models.py
cat src/models/project_models.py | head -60
```

### Step 5.1: Teams Models

**File:** `src/models/teams_models.py`

Create SQLAlchemy models for: `TeamsConfig`, `TeamsRoleMapping`, `TeamsChannelMapping`

**Key patterns to follow:**
- Import `Base` from `src.core.database`
- Use `Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)`
- Define `relationship()` with `back_populates`
- Add `__tablename__` matching the migration table names
- Include `created_at`, `updated_at` columns with `server_default=func.now()`

### Step 5.2: Mention Models

**File:** `src/models/mention_models.py`

Create SQLAlchemy model for: `Mention`

**Key relationships:**
- `mentioner` → `User` (foreign key on mentioner_id)
- `mentioned_user` → `User` (foreign key on mentioned_user_id)
- `notification` → `Notification` (optional foreign key)

### Step 5.3: Shoutout Models

**File:** `src/models/shoutout_models.py`

Create SQLAlchemy models for: `Shoutout`, `ShoutoutReaction`

**Key relationships:**
- `sender` → `User`, `recipient` → `User`
- `project` → `Project` (optional), `wave` → `Wave` (optional)
- `reactions` → `ShoutoutReaction` (one-to-many)

### Step 5.4: Extend User Model

**File:** `src/models/user_models.py`  
**Action:** ADD these columns to the existing User model class (do not replace the file)

```python
    # Microsoft Teams / Entra ID integration
    ms_entra_oid = Column(String(36), nullable=True, unique=True, index=True)
    ms_teams_user_id = Column(String(255), nullable=True, index=True)
    ms_tenant_id = Column(String(36), nullable=True)
    ms_display_name = Column(String(200), nullable=True)
    ms_job_title = Column(String(200), nullable=True)
    ms_department = Column(String(200), nullable=True)
    ms_office_location = Column(String(200), nullable=True)
    ms_presence_status = Column(String(20), nullable=True)
    ms_last_synced_at = Column(DateTime, nullable=True)
    auth_provider = Column(String(20), server_default='local', nullable=False)
    ms_refresh_token_enc = Column(Text, nullable=True)
    mention_handle = Column(String(100), nullable=True, index=True)
```

### ✅ Verification Checkpoint

```bash
# Verify models import correctly
docker exec -it df-dasm-api python -c "
from src.models.teams_models import TeamsConfig, TeamsRoleMapping, TeamsChannelMapping
from src.models.mention_models import Mention
from src.models.shoutout_models import Shoutout, ShoutoutReaction
print('All models imported successfully')
print(f'TeamsConfig table: {TeamsConfig.__tablename__}')
print(f'Mention table: {Mention.__tablename__}')
print(f'Shoutout table: {Shoutout.__tablename__}')
"
```

---

## Phase 6: Pydantic Schemas

### 🔍 Learning Goal
Create request/response schemas for all three API domains (Teams, Mentions, Shoutouts). Follow existing Pydantic patterns for pagination, UUID fields, and datetime serialization.

### Claude Code: Pre-Read

```bash
cat schemas/notification_schemas.py  # Follow this pattern exactly
cat schemas/user_schemas.py          # For user-related response patterns
cat schemas/role_schemas.py          # For role mapping response patterns
```

### Step 6.1: Teams Schemas

**File:** `schemas/teams_schemas.py`

**Create these schemas:**

| Schema | Purpose |
|--------|---------|
| `TeamsConfigCreate` | Request body for setting up Teams connection |
| `TeamsConfigUpdate` | Partial update for Teams config |
| `TeamsConfigResponse` | Response with config details (exclude secrets) |
| `TeamsConnectionTestResponse` | Result of testing Graph API connectivity |
| `TeamsRoleMappingCreate` | Create a new Entra group → DataForge role mapping |
| `TeamsRoleMappingUpdate` | Update mapping (priority, auto_revoke, active) |
| `TeamsRoleMappingResponse` | Response with mapping details + role name |
| `TeamsRoleMappingListResponse` | Paginated list of mappings |
| `TeamsChannelMappingCreate` | Link a project to a Teams channel |
| `TeamsChannelMappingResponse` | Response with channel details |
| `TeamsSyncStatusResponse` | Current sync state: last run, next run, counts, errors |
| `TeamsSyncTriggerResponse` | Response when manually triggering sync |
| `MicrosoftSSOCallbackRequest` | OAuth authorization code from Microsoft redirect |
| `MicrosoftSSOTokenResponse` | DataForge JWT issued after successful SSO |

### Step 6.2: Mention Schemas

**File:** `schemas/mention_schemas.py`

| Schema | Purpose |
|--------|---------|
| `MentionAutocompleteQuery` | Query params: q (search string), project_id (optional), limit |
| `MentionAutocompleteResult` | Single user suggestion: id, username, full_name, avatar, role, presence |
| `MentionAutocompleteResponse` | List of suggestions |
| `MentionParseRequest` | Raw text + context metadata for server-side parsing |
| `MentionParseResult` | Parsed mention: user_id, username, offset, length |
| `MentionParseResponse` | List of parsed mentions from text |
| `MentionResponse` | Single mention record with mentioner details and deep link |
| `MentionListResponse` | Paginated list of received/sent mentions with unread_count |
| `MentionReadRequest` | Mark mention(s) as read |
| `MentionUnreadCountResponse` | Count of unread mentions for badge |
| `MentionStatsResponse` | Analytics: top mentioned users, top mentioners, by module breakdown |

### Step 6.3: Shoutout Schemas

**File:** `schemas/shoutout_schemas.py`

| Schema | Purpose |
|--------|---------|
| `ShoutoutCreate` | Create shoutout: recipient_id, message, category, project_id, visibility |
| `ShoutoutResponse` | Full shoutout with sender/recipient details, reactions, mentions |
| `ShoutoutListResponse` | Paginated shoutouts with total count |
| `ShoutoutReactionCreate` | Add reaction: reaction_type (like, celebrate, etc.) |
| `ShoutoutLeaderboardEntry` | User + shoutout_count + top_category |
| `ShoutoutLeaderboardResponse` | Ranked leaderboard list |
| `TeamsWebhookShoutoutRequest` | Incoming shoutout from Teams bot command |

### ✅ Verification Checkpoint

```bash
docker exec -it df-dasm-api python -c "
from schemas.teams_schemas import TeamsConfigCreate, TeamsConfigResponse, TeamsRoleMappingCreate
from schemas.mention_schemas import MentionAutocompleteResult, MentionResponse, MentionListResponse
from schemas.shoutout_schemas import ShoutoutCreate, ShoutoutResponse, ShoutoutLeaderboardResponse
print('All schemas imported successfully')
"
```

---

## Phase 7: Microsoft Graph API Client Service

### 🔍 Learning Goal
Build the core Graph API client using MSAL for authentication. This is the foundation that all other services (notifications, sync, role mapping) depend on.

**File:** `services/teams_service.py`

### Key Responsibilities

| Method | Purpose |
|--------|---------|
| `__init__(config)` | Initialize MSAL ConfidentialClientApplication with tenant, client_id, client_secret |
| `get_app_token()` | Acquire token using client_credentials grant (for application-level operations). Cache in Redis with TTL. |
| `get_user_token(authorization_code)` | Exchange OAuth auth code for user-level access_token + refresh_token (for SSO) |
| `refresh_user_token(refresh_token)` | Refresh an expired user-level token |
| `graph_get(endpoint, token)` | Generic GET request to Graph API with error handling and retry |
| `graph_post(endpoint, token, body)` | Generic POST request to Graph API |
| `graph_patch(endpoint, token, body)` | Generic PATCH request |
| `test_connection()` | Verify Graph API connectivity by calling GET /me or GET /organization |
| `list_users(token, select, filter, delta_link)` | Call GET /users or GET /users/delta with pagination |
| `list_groups(token)` | Call GET /groups for role mapping UI |
| `get_user_groups(token, user_id)` | Call GET /users/{id}/memberOf |
| `get_user_presence(token, user_id)` | Call GET /users/{id}/presence for @mention hints |
| `send_channel_message(token, team_id, channel_id, adaptive_card)` | POST message to Teams channel |
| `send_personal_message(token, user_id, adaptive_card)` | Create chat + send 1:1 message |
| `send_activity_notification(token, user_id, activity_data)` | Push to Teams activity feed |

### Error Handling Pattern

```python
class GraphAPIError(Exception):
    """Raised when Microsoft Graph API returns an error."""
    def __init__(self, status_code: int, error_code: str, message: str):
        self.status_code = status_code
        self.error_code = error_code
        self.message = message

class GraphAPIRateLimitError(GraphAPIError):
    """Raised when Graph API returns 429 Too Many Requests."""
    def __init__(self, retry_after: int, message: str):
        super().__init__(429, "TooManyRequests", message)
        self.retry_after = retry_after
```

### ✅ Verification Checkpoint

```bash
docker exec -it df-dasm-api python -c "
from services.teams_service import TeamsService
from src.core.teams_config import get_teams_config
svc = TeamsService(get_teams_config())
print(f'TeamsService initialized. Configured: {svc.config.is_configured}')
# Note: test_connection() will fail without real Azure credentials — that's expected
"
```

---

## Phase 8: Teams Notification Service

### 🔍 Learning Goal
Build Adaptive Card templates and Teams-specific notification delivery logic. This service is called by the Celery worker when a notification has delivery_channel=teams.

**File:** `services/teams_notification_service.py`

### Key Responsibilities

| Method | Purpose |
|--------|---------|
| `build_adaptive_card(notification)` | Route to event-type-specific card builder |
| `_card_governance_approval(notification)` | Adaptive Card for governance approval requests |
| `_card_file_processing(notification)` | Adaptive Card for file processing status |
| `_card_mapping_execution(notification)` | Adaptive Card for mapping execution results |
| `_card_sign_off_request(notification)` | Adaptive Card for sign-off requests |
| `_card_load_job_status(notification)` | Adaptive Card for Oracle load job status |
| `_card_project_cancellation(notification)` | Adaptive Card for project cancellation with cooling-off |
| `_card_mention(mention_data)` | Adaptive Card for @mention notification |
| `_card_shoutout(shoutout_data)` | Adaptive Card for shoutout received |
| `deliver_to_teams(notification, user)` | Resolve channel, build card, call Graph API, update delivered_at |
| `resolve_delivery_target(notification, user)` | Determine: personal chat vs project channel vs alert channel |

### Adaptive Card JSON Structure (Template)

```python
MENTION_CARD_TEMPLATE = {
    "type": "AdaptiveCard",
    "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
    "version": "1.5",
    "body": [
        {
            "type": "ColumnSet",
            "columns": [
                {"type": "Column", "width": "auto", "items": [
                    {"type": "Image", "url": "{mentioner_avatar}", "size": "Small", "style": "Person"}
                ]},
                {"type": "Column", "width": "stretch", "items": [
                    {"type": "TextBlock", "text": "{mentioner_name} mentioned you", "weight": "Bolder"},
                    {"type": "TextBlock", "text": "{timestamp}", "isSubtle": True, "size": "Small"}
                ]}
            ]
        },
        {"type": "FactSet", "facts": [
            {"title": "Module", "value": "{source_module}"},
            {"title": "Context", "value": "{source_description}"},
            {"title": "Project", "value": "{project_name}"}
        ]},
        {"type": "TextBlock", "text": "{text_excerpt}", "wrap": True}
    ],
    "actions": [
        {"type": "Action.OpenUrl", "title": "View in DataForge", "url": "{deep_link_url}"},
        {"type": "Action.OpenUrl", "title": "Reply", "url": "{reply_url}"}
    ]
}
```

---

## Phase 9: User Sync Service (Entra ID)

### 🔍 Learning Goal
Implement full sync and delta sync from Microsoft Entra ID. Understand Graph API pagination (`@odata.nextLink`), delta queries (`/users/delta`), and user provisioning logic.

**File:** `services/teams_user_sync_service.py`

### Key Methods

| Method | Purpose |
|--------|---------|
| `full_sync(teams_config_id, db)` | Fetch ALL users from Entra ID, create/update in DataForge. Store delta_link. |
| `delta_sync(teams_config_id, db)` | Fetch only changes since last sync using stored delta_link |
| `_process_user_batch(users, db, config)` | Create or update DataForge users from a batch of Entra users |
| `_provision_user(entra_user, db, config)` | Create new DataForge user from Entra data, assign default role |
| `_update_user(existing_user, entra_user, db)` | Update profile fields from Entra (display_name, job_title, department, etc.) |
| `_deactivate_user(user, db, config)` | Handle user removed from Entra scope (auto-deactivate or flag) |
| `_generate_mention_handle(entra_user, strategy)` | Generate @mention handle based on configured strategy (upn_prefix, display_name) |
| `_generate_username(entra_user)` | Generate unique DataForge username from Entra UPN |
| `get_sync_status(teams_config_id, db)` | Return current sync state for admin dashboard |

### Sync Flow (Full)

```
1. Load TeamsConfig from database
2. Get app-level token via MSAL client_credentials
3. Call GET /users?$select=id,userPrincipalName,displayName,mail,jobTitle,department,officeLocation
4. For each page (follow @odata.nextLink):
   a. Process batch of users (create or update)
   b. Update progress counter
5. Store @odata.deltaLink for future delta syncs
6. Update teams_config.last_full_sync_at and last_sync_user_count
```

---

## Phase 10: Role Mapping Service

### 🔍 Learning Goal
Map Entra ID security groups to DataForge AI roles. Handle conflict resolution (priority-based), auto-revocation, and scoped assignments.

**File:** `services/teams_role_mapping_service.py`

### Key Methods

| Method | Purpose |
|--------|---------|
| `sync_user_roles(user_id, db)` | Fetch user's Entra groups, apply all active mappings, handle conflicts |
| `sync_all_roles(teams_config_id, db)` | Bulk role sync for all Entra-synced users |
| `apply_mapping(user, mapping, db)` | Create user_roles record with project/wave scope from mapping |
| `revoke_mapping(user, mapping, db)` | Deactivate user_roles record (soft revoke with audit) |
| `resolve_conflicts(mappings)` | Sort by priority, handle same-role/different-scope conflicts |
| `get_mappings(teams_config_id, db)` | List all role mappings for admin UI |
| `create_mapping(data, db)` | Create new Entra group → role mapping |
| `update_mapping(mapping_id, data, db)` | Update mapping properties |
| `delete_mapping(mapping_id, db)` | Soft-delete mapping (is_active=false) |

---

## Phase 11: Mention Parser & Resolver Service

### 🔍 Learning Goal
Build the core @mention parsing engine. This is the most cross-cutting service — it touches every module in DataForge AI.

**File:** `services/mention_service.py`

### Key Methods

| Method | Purpose |
|--------|---------|
| `parse_mentions(text, context, current_user_id, db)` | Main entry: extract tokens → resolve users → create records → dispatch notifications |
| `_extract_tokens(text)` | Regex: `/@([a-zA-Z0-9._-]+)/` — return list of (token, offset, length) |
| `_resolve_tokens(tokens, db)` | Batch SQL lookup on mention_handle + username, expand group tokens |
| `_expand_group_token(token, context, db)` | @all → project members, @team → wave members, @admins → super_users, @signers → sign-off users |
| `_deduplicate(mentions, current_user_id)` | Remove duplicates and self-mentions |
| `_generate_excerpt(text, offset, length)` | Extract ±100 chars around mention for context |
| `_create_mention_records(mentions, db)` | Bulk insert into mentions table |
| `_dispatch_notifications(mentions, db)` | Create notification records + queue Celery tasks for each channel |
| `autocomplete(query, project_id, limit, db)` | Fuzzy search using trigram similarity, boost project members |
| `get_received_mentions(user_id, filters, db)` | Paginated list of mentions received |
| `get_unread_count(user_id, db)` | Count for badge display |
| `mark_as_read(mention_id, user_id, db)` | Set is_read=true, read_at=now() |
| `mark_all_read(user_id, db)` | Bulk mark all unread as read |

### Parser Regex

```python
import re

MENTION_PATTERN = re.compile(r'@([a-zA-Z0-9][a-zA-Z0-9._-]{1,98}[a-zA-Z0-9])')

GROUP_TOKENS = {'all', 'team', 'admins', 'signers'}
```

### Autocomplete SQL (Trigram)

```sql
SELECT id, username, full_name, mention_handle, avatar_url,
       GREATEST(
           similarity(username, :query),
           similarity(full_name, :query),
           similarity(COALESCE(mention_handle, ''), :query)
       ) AS score
FROM users
WHERE is_active = true
  AND (
      username % :query
      OR full_name % :query
      OR mention_handle % :query
  )
ORDER BY
    CASE WHEN id IN (SELECT user_id FROM user_roles WHERE project_id = :project_id) THEN 0 ELSE 1 END,
    score DESC
LIMIT :limit
```

---

## Phase 12: Mention Deep Link Service

### 🔍 Learning Goal
Generate frontend URLs that navigate directly to the exact location of an @mention. Covers all 18 module/entity combinations.

**File:** `services/mention_deeplink_service.py`

### Routing Table (implement as dict)

```python
DEEP_LINK_ROUTES = {
    ("files", "file"): "/projects/{project_id}/files/{entity_id}?highlight=comment_{field_id}",
    ("files", "profiling"): "/projects/{project_id}/files/{entity_id}/profiling",
    ("cleansing", "rule"): "/projects/{project_id}/cleansing/rules/{entity_id}",
    ("cleansing", "job"): "/projects/{project_id}/cleansing/jobs/{entity_id}",
    ("mapping", "mapping"): "/projects/{project_id}/mapping/{entity_id}",
    ("mapping", "execution"): "/projects/{project_id}/mapping/{parent_id}/executions/{entity_id}",
    ("oracle", "config"): "/settings/oracle/{entity_id}",
    ("oracle", "load_job"): "/projects/{project_id}/loads/{entity_id}",
    ("oracle", "reconciliation"): "/projects/{project_id}/loads/{parent_id}/reconciliation",
    ("governance", "decision"): "/projects/{project_id}/governance/decisions/{entity_id}",
    ("governance", "issue"): "/projects/{project_id}/governance/issues/{entity_id}",
    ("governance", "sign_off"): "/projects/{project_id}/governance/sign-offs/{entity_id}",
    ("project", "project"): "/projects/{entity_id}?tab=comments",
    ("project", "wave"): "/projects/{project_id}/waves/{entity_id}",
    ("shoutouts", "shoutout"): "/shoutouts/{entity_id}",
    ("users", "user"): "/admin/users/{entity_id}",
    ("reports", "report"): "/projects/{project_id}/reports/{entity_id}",
    ("dashboard", "widget"): "/dashboard?project={project_id}&widget={entity_id}",
}
```

---

## Phase 13: Shoutout Service

### 🔍 Learning Goal
Implement the shoutout/recognition feature with bidirectional Teams sync and leaderboard calculation.

**File:** `services/shoutout_service.py`

### Key Methods

| Method | Purpose |
|--------|---------|
| `create_shoutout(data, current_user_id, db)` | Validate, create record, parse @mentions in message, dispatch notifications, queue Teams cross-post |
| `list_shoutouts(filters, db)` | Paginated list with project, sender, recipient, category, date filters |
| `get_shoutout(shoutout_id, db)` | Single shoutout with reactions and resolved mentions |
| `add_reaction(shoutout_id, user_id, reaction_type, db)` | Upsert reaction, increment counter |
| `toggle_pin(shoutout_id, user_id, db)` | Pin/unpin shoutout (PM/admin only) |
| `delete_shoutout(shoutout_id, user_id, db)` | Soft-delete (sender or admin) |
| `get_leaderboard(project_id, period, limit, db)` | Aggregate shoutout counts by recipient, ranked |
| `handle_teams_webhook(payload, db)` | Process incoming shoutout from Teams bot /shoutout command |

---

## Phase 14: Celery Worker Tasks

### 🔍 Learning Goal
Create async Celery tasks for all Teams operations. Follow existing task patterns (task registration, error handling, retry logic, progress reporting).

### Claude Code: Pre-Read

```bash
cat src/workers/celery_app.py
ls src/workers/tasks/
# Study an existing task file for patterns:
cat src/workers/tasks/notification_tasks.py  # if exists
# or
cat src/workers/tasks/materialization_tasks.py  # any existing task
```

### Step 14.1: Teams Tasks

**File:** `src/workers/tasks/teams_tasks.py`

| Task | Trigger | Purpose |
|------|---------|---------|
| `deliver_teams_notification` | NotificationService creates notification with channel=teams | Build Adaptive Card, deliver via Graph API, update delivered_at |
| `full_user_sync` | Admin clicks "Full Sync" button | Run TeamsUserSyncService.full_sync() |
| `delta_user_sync` | Celery Beat schedule (every 15 min) | Run TeamsUserSyncService.delta_sync() |
| `sync_user_roles` | After delta_user_sync completes | Run TeamsRoleMappingService.sync_all_roles() |
| `crosspost_shoutout_to_teams` | ShoutoutService creates a new shoutout | Build shoutout Adaptive Card, post to project channel |

### Step 14.2: Mention Tasks

**File:** `src/workers/tasks/mention_tasks.py`

| Task | Trigger | Purpose |
|------|---------|---------|
| `process_mentions` | Any API endpoint that accepts text with @mentions | Run MentionService.parse_mentions(), fan out to delivery tasks |
| `deliver_mention_teams` | process_mentions resolves Teams-enabled users | Build @mention Adaptive Card, deliver to personal chat + optional channel |
| `deliver_mention_inapp` | process_mentions for all users | Create in-app notification record with event_type=mention |
| `deliver_mention_email` | process_mentions for email-enabled users | Add to email digest queue or send immediately |
| `expand_group_mention` | process_mentions encounters @all, @team, @admins | Expand to individual users, fan out individual process_mentions |
| `sync_mention_read_status` | User reads mention in DataForge or acts on Teams card | Bidirectional sync of read state |

### Step 14.3: Register Tasks in Celery App

**File:** `src/workers/celery_app.py`  
**Action:** Add to the existing `include` list:

```python
app.conf.include = [
    # ... existing task modules ...
    'src.workers.tasks.teams_tasks',
    'src.workers.tasks.mention_tasks',
]
```

### Step 14.4: Add Celery Beat Schedule (for delta sync)

**File:** `celeryconfig.py` or `src/workers/celery_app.py`  
**Action:** Add periodic task

```python
from celery.schedules import crontab

app.conf.beat_schedule = {
    # ... existing schedules ...
    'teams-delta-user-sync': {
        'task': 'src.workers.tasks.teams_tasks.delta_user_sync',
        'schedule': crontab(minute='*/15'),  # Every 15 minutes
        'args': [],
    },
}
```

### ✅ Verification Checkpoint

```bash
docker-compose restart worker

# Verify tasks are registered
docker exec -it df-dasm-worker celery -A src.workers.celery_app inspect registered | grep -E "teams|mention"
```

---

## Phase 15: API Endpoints — Teams

**File:** `api/v1/endpoints/teams_endpoints.py`

### Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/teams/config` | Create/update Teams configuration |
| GET | `/api/v1/teams/config` | Get current Teams configuration |
| POST | `/api/v1/teams/config/test` | Test Microsoft Graph API connectivity |
| POST | `/api/v1/teams/sync/full` | Trigger full Entra ID user sync |
| POST | `/api/v1/teams/sync/delta` | Trigger manual delta sync |
| GET | `/api/v1/teams/sync/status` | Get sync status dashboard data |
| GET | `/api/v1/teams/role-mappings` | List all Entra group → role mappings |
| POST | `/api/v1/teams/role-mappings` | Create new role mapping |
| PUT | `/api/v1/teams/role-mappings/{id}` | Update role mapping |
| DELETE | `/api/v1/teams/role-mappings/{id}` | Delete role mapping (soft) |
| GET | `/api/v1/teams/channels` | List available Teams channels (proxied from Graph API) |
| POST | `/api/v1/teams/channel-mappings` | Link project to Teams channel |
| GET | `/api/v1/teams/channel-mappings` | List project-channel mappings |
| DELETE | `/api/v1/teams/channel-mappings/{id}` | Unlink project from channel |
| POST | `/api/v1/teams/webhook` | Incoming Bot Framework webhook |
| POST | `/api/v1/auth/microsoft/callback` | SSO OAuth callback |

---

## Phase 16: API Endpoints — Mentions

**File:** `api/v1/endpoints/mention_endpoints.py`

### Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/mentions/autocomplete` | Fuzzy user search for @mention dropdown |
| POST | `/api/v1/mentions/parse` | Parse raw text, return resolved mention objects |
| GET | `/api/v1/mentions/received` | List mentions received by current user |
| GET | `/api/v1/mentions/sent` | List mentions sent by current user |
| PUT | `/api/v1/mentions/{id}/read` | Mark a specific mention as read |
| PUT | `/api/v1/mentions/read-all` | Mark all unread mentions as read |
| GET | `/api/v1/mentions/unread-count` | Unread count for badge |
| GET | `/api/v1/mentions/stats` | Mention analytics |
| DELETE | `/api/v1/mentions/{id}` | Soft-delete (admin moderation) |

---

## Phase 17: API Endpoints — Shoutouts

**File:** `api/v1/endpoints/shoutout_endpoints.py`

### Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/shoutouts` | Create new shoutout (auto-parses @mentions) |
| GET | `/api/v1/shoutouts` | List shoutouts with filters |
| GET | `/api/v1/shoutouts/{id}` | Get shoutout with reactions and mentions |
| POST | `/api/v1/shoutouts/{id}/react` | Add reaction |
| PUT | `/api/v1/shoutouts/{id}/pin` | Pin/unpin |
| DELETE | `/api/v1/shoutouts/{id}` | Soft-delete |
| GET | `/api/v1/shoutouts/leaderboard` | Recognition leaderboard |
| POST | `/api/v1/teams/webhook/shoutout` | Incoming Teams bot shoutout |

---

## Phase 18: Router Registration & Integration Wiring

### Claude Code: Pre-Read

```bash
cat api/v1/router.py
```

### Step 18.1: Register New Routers

**File:** `api/v1/router.py`  
**Action:** Add these imports and router.include_router() calls alongside the existing ones

```python
from api.v1.endpoints import teams_endpoints, mention_endpoints, shoutout_endpoints

# Teams Integration
router.include_router(teams_endpoints.router, prefix="/teams", tags=["Teams Integration"])

# @Mentions
router.include_router(mention_endpoints.router, prefix="/mentions", tags=["Mentions"])

# Shoutouts
router.include_router(shoutout_endpoints.router, prefix="/shoutouts", tags=["Shoutouts"])
```

### Step 18.2: Extend NotificationTypeEnum

**File:** Wherever `NotificationTypeEnum` is defined (likely `schemas/notification_schemas.py` or `src/models/notification_models.py`)  
**Action:** Add `teams` to the enum

```python
class NotificationTypeEnum(str, Enum):
    in_app = "in_app"
    email = "email"
    slack = "slack"
    webhook = "webhook"
    teams = "teams"  # NEW
```

### ✅ Verification Checkpoint

```bash
docker-compose restart api

# Verify all new endpoints appear in OpenAPI
curl -s http://localhost:8000/openapi.json | python -m json.tool | grep -E "/teams|/mentions|/shoutouts" | head -30

# Count new endpoints
curl -s http://localhost:8000/openapi.json | python -m json.tool | grep -c '"\/api\/v1\/(teams|mentions|shoutouts)'
```

---

## Phase 19: Unit Tests — Teams Services

**File:** `tests/unit/test_teams_service.py`

### Test Cases

| Test | What It Validates |
|------|-------------------|
| `test_teams_config_initialization` | TeamsConfig loads from env vars correctly |
| `test_teams_config_is_configured` | Returns false when missing tenant/client |
| `test_graph_api_error_handling` | GraphAPIError raised with correct status/code |
| `test_graph_rate_limit_detection` | 429 response creates GraphAPIRateLimitError with retry_after |
| `test_adaptive_card_governance_approval` | Card template renders with all fields |
| `test_adaptive_card_mention` | Mention card includes mentioner, context, deep link |
| `test_adaptive_card_shoutout` | Shoutout card includes sender, message, category badge |
| `test_delivery_target_personal_chat` | Personal notifications route to 1:1 bot chat |
| `test_delivery_target_project_channel` | Project-scoped notifications route to mapped channel |
| `test_delivery_target_fallback` | Unmapped notifications route to default channel |
| `test_user_sync_provision_new_user` | Entra user without DataForge match creates new user |
| `test_user_sync_update_existing` | Entra user with matching email updates profile fields |
| `test_user_sync_deactivate` | Removed Entra user gets deactivated per policy |
| `test_mention_handle_generation_upn` | UPN prefix strategy: john.smith@company.com → john.smith |
| `test_mention_handle_generation_display` | Display name strategy: John Smith → john.smith |
| `test_role_mapping_apply` | Entra group membership creates user_roles record |
| `test_role_mapping_revoke` | Leaving group with auto_revoke deactivates role |
| `test_role_mapping_conflict_resolution` | Higher priority mapping wins |

---

## Phase 20: Unit Tests — Mention Services

**File:** `tests/unit/test_mention_service.py`

### Test Cases

| Test | What It Validates |
|------|-------------------|
| `test_extract_single_mention` | `@john.smith` extracted with correct offset/length |
| `test_extract_multiple_mentions` | `@alice and @bob` returns two tokens |
| `test_extract_dotted_handle` | `@john.smith.jr` parsed correctly |
| `test_extract_hyphenated_handle` | `@data-steward-1` parsed correctly |
| `test_extract_no_mentions` | Text without @ returns empty list |
| `test_extract_email_not_mention` | `user@company.com` is NOT treated as a mention |
| `test_extract_mention_at_start` | `@admin please help` captures correctly |
| `test_extract_mention_at_end` | `see @admin` captures correctly |
| `test_resolve_by_mention_handle` | Token resolves via mention_handle column |
| `test_resolve_by_username` | Token resolves via username column |
| `test_resolve_unknown_token` | Unresolvable token returns warning, no notification |
| `test_resolve_inactive_user` | Inactive user mention stores record but no notification |
| `test_deduplicate_same_user` | Same user mentioned twice → one notification |
| `test_self_mention_filtered` | User mentioning themselves → no notification |
| `test_group_token_all` | @all expands to all project members |
| `test_group_token_team` | @team expands to current wave members |
| `test_group_token_admins` | @admins expands to all super_users |
| `test_group_token_signers` | @signers expands to users with sign-off authority |
| `test_excerpt_generation` | ±100 chars extracted around mention |
| `test_deep_link_files` | files/file generates correct URL |
| `test_deep_link_mapping` | mapping/mapping generates correct URL |
| `test_deep_link_governance` | governance/decision generates correct URL |
| `test_deep_link_sign_off` | governance/sign_off generates correct URL |
| `test_deep_link_unknown_module` | Unknown module returns fallback URL |
| `test_autocomplete_exact_match` | Exact username match ranked first |
| `test_autocomplete_fuzzy_match` | Partial/fuzzy match returns results |
| `test_autocomplete_project_boost` | Project members ranked above non-members |
| `test_autocomplete_limit` | Results capped at specified limit |
| `test_rate_limit_exceeded` | >50 mentions/minute raises rate limit error |

---

## Phase 21: Unit Tests — Shoutout Service

**File:** `tests/unit/test_shoutout_service.py`

### Test Cases

| Test | What It Validates |
|------|-------------------|
| `test_create_shoutout_valid` | Creates record with all fields |
| `test_create_shoutout_parses_mentions` | Mentions in message body are auto-parsed |
| `test_create_shoutout_invalid_category` | Rejects unknown category |
| `test_create_shoutout_self` | Cannot shoutout yourself |
| `test_list_shoutouts_by_project` | Project filter returns correct shoutouts |
| `test_list_shoutouts_by_category` | Category filter works |
| `test_add_reaction` | Creates reaction, increments counter |
| `test_add_duplicate_reaction` | Unique constraint prevents double-react |
| `test_toggle_pin_authorized` | PM/admin can pin |
| `test_toggle_pin_unauthorized` | Regular user cannot pin |
| `test_leaderboard_calculation` | Correct ranking by shoutout count |
| `test_delete_shoutout_by_sender` | Sender can soft-delete |
| `test_delete_shoutout_by_admin` | Admin can soft-delete |
| `test_delete_shoutout_unauthorized` | Random user cannot delete |
| `test_teams_webhook_shoutout` | Incoming bot command creates shoutout |

---

## Phase 22: Integration Tests

**File:** `tests/integration/test_teams_integration.py`

### Test Cases (use mock Graph API responses)

| Test | What It Validates |
|------|-------------------|
| `test_create_teams_config_api` | POST /teams/config creates record |
| `test_get_teams_config_api` | GET /teams/config returns config (no secrets) |
| `test_test_connection_api` | POST /teams/config/test with mocked Graph returns success |
| `test_create_role_mapping_api` | POST /teams/role-mappings creates mapping |
| `test_list_role_mappings_api` | GET /teams/role-mappings returns paginated list |
| `test_mention_autocomplete_api` | GET /mentions/autocomplete returns fuzzy results |
| `test_mention_parse_api` | POST /mentions/parse returns resolved mentions |
| `test_mention_received_api` | GET /mentions/received returns user's mentions |
| `test_mark_mention_read_api` | PUT /mentions/{id}/read updates is_read |
| `test_create_shoutout_api` | POST /shoutouts creates shoutout + notifications |
| `test_shoutout_leaderboard_api` | GET /shoutouts/leaderboard returns ranked list |
| `test_notification_preferences_teams` | PUT /notifications/preferences with teams_enabled updates correctly |
| `test_full_mention_flow` | Create text with @mention → verify mention record + notification created |

---

## Phase 23: End-to-End Tests

### 🔍 Learning Goal
Test the complete integration flows that span multiple services, Celery tasks, and database operations.

**File:** `tests/e2e/test_teams_e2e.py`

### E2E Test Scenarios

| Scenario | Steps |
|----------|-------|
| **Teams Config Setup** | Create config → test connection (mocked) → verify config stored → verify env vars propagated |
| **Full User Sync Flow** | Create config → mock Entra users → trigger full sync → verify users created → verify mention_handles → verify sync status updated |
| **Delta Sync Flow** | After full sync → mock delta response (1 new, 1 updated, 1 removed) → trigger delta → verify changes applied |
| **Role Mapping Flow** | Create mappings → mock group memberships → trigger role sync → verify user_roles created with correct scope |
| **Auto-Revoke Flow** | User has mapped role → remove from Entra group (mock) → trigger sync → verify role deactivated |

**File:** `tests/e2e/test_mentions_e2e.py`

| Scenario | Steps |
|----------|-------|
| **@mention in File Comment** | Create project + file → POST comment with "@john.smith please review" → verify mention record → verify notification with deep link to file |
| **@mention in Governance Decision** | Create decision → add note with "@pm.lead approved" → verify mention → verify deep link to decision |
| **@mention in Shoutout** | Create shoutout with "Great work @data.steward and @qa.reviewer" → verify 2 mention records → verify both users notified |
| **Group @all Mention** | Create project with 5 members → post "@all please review" → verify 4 mention records (excluding sender) → verify 4 notifications |
| **Mention Autocomplete** | Create 10 users with varied names → query autocomplete with partial string → verify fuzzy matching + project member boosting |
| **Mention Read Flow** | Create mention → verify unread_count=1 → mark as read → verify unread_count=0 |
| **Rate Limiting** | Generate 60 mentions in 1 minute from same user → verify rate limit error after 50 |

---

## Appendix A: Fixture Data & Mock Responses

### Mock Entra ID Users (for sync tests)

```json
{
  "value": [
    {"id": "entra-001", "userPrincipalName": "john.smith@company.com", "displayName": "John Smith", "mail": "john.smith@company.com", "jobTitle": "Project Manager", "department": "ERP Migration", "officeLocation": "London"},
    {"id": "entra-002", "userPrincipalName": "sarah.lead@company.com", "displayName": "Sarah Lead", "mail": "sarah.lead@company.com", "jobTitle": "Data Conversion Lead", "department": "ERP Migration", "officeLocation": "London"},
    {"id": "entra-003", "userPrincipalName": "data.steward@company.com", "displayName": "Data Steward", "mail": "data.steward@company.com", "jobTitle": "Data Steward", "department": "Data Governance", "officeLocation": "New York"}
  ],
  "@odata.deltaLink": "https://graph.microsoft.com/v1.0/users/delta?$deltatoken=abc123"
}
```

### Mock Group Membership Response

```json
{
  "value": [
    {"@odata.type": "#microsoft.graph.group", "id": "group-001", "displayName": "ERP-Migration-PMs"},
    {"@odata.type": "#microsoft.graph.group", "id": "group-002", "displayName": "ERP-Data-Leads"}
  ]
}
```

### Mock Adaptive Card Delivery Response

```json
{"id": "msg-123456", "createdDateTime": "2026-02-09T10:30:00Z"}
```

---

## Appendix B: Docker & Deployment Notes

### Rebuild After Implementation

```bash
# Full rebuild
docker-compose down
docker-compose build api worker
docker-compose up -d

# Run all migrations
docker exec -it df-dasm-api alembic upgrade head

# Verify worker has Teams and Mention tasks
docker exec -it df-dasm-worker celery -A src.workers.celery_app inspect registered | grep -E "teams|mention"

# Verify API has all new endpoints
curl -s http://localhost:8000/openapi.json | python -m json.tool | grep -c "/api/v1/teams\|/api/v1/mentions\|/api/v1/shoutouts"

# Run full test suite
docker exec -it df-dasm-api pytest tests/ -k "teams or mention or shoutout" -v --tb=short

# Check Celery Beat schedule
docker exec -it df-dasm-worker celery -A src.workers.celery_app inspect scheduled
```

### Worker Volume Mounts (verify in docker-compose.yml)

```yaml
worker:
  volumes:
    - ./services:/app/services:ro     # ← Teams and mention services
    - ./src:/app/src:ro               # ← Models, workers, config
    - ./schemas:/app/schemas:ro       # ← Pydantic schemas
    - ./api:/app/api:ro               # ← Needed for shared imports
```

---

## Appendix C: Frontend Components Checklist

> Frontend is built after all backend phases are complete. Use the same pattern as the E2E Frontend Build Plan.

| Component | Dependencies | Priority |
|-----------|-------------|----------|
| `MentionInput` | `useMentionAutocomplete()` hook | **P0** — Cross-cutting, needed in 28+ surfaces |
| `MentionAutocomplete` | GET /mentions/autocomplete | **P0** — Dropdown for MentionInput |
| `MentionPill` | None (pure UI) | **P0** — Styled chip for resolved @mentions |
| `MentionsBadge` | GET /mentions/unread-count | **P1** — Header bar badge |
| `MentionsPanel` | GET /mentions/received | **P1** — Slide-out panel |
| `MicrosoftLoginButton` | POST /auth/microsoft/callback | **P1** — SSO on login page |
| `TeamsSettingsPage` | Teams config APIs | **P2** — Admin only |
| `TeamsRoleMappingPage` | Role mapping APIs | **P2** — Admin only |
| `TeamsSyncStatusPanel` | GET /teams/sync/status | **P2** — Admin dashboard |
| `ShoutoutPage` | Shoutout APIs | **P2** — All users |
| `ShoutoutCard` | None (pure UI) | **P2** |
| `ShoutoutCreateDialog` | POST /shoutouts + MentionInput | **P2** |
| `TeamsChannelPicker` | GET /teams/channels | **P3** |

---

## Implementation Summary

| Phase | Files Created/Modified | Tests | Est. Time |
|-------|----------------------|-------|-----------|
| 1. Environment Setup | 3 modified + 1 new | Container verification | 30 min |
| 2. Migration: Teams Tables | 1 migration file | SQL verification | 30 min |
| 3. Migration: Mentions/Shoutouts | 1 migration file | SQL verification | 30 min |
| 4. Migration: User Extensions | 1 migration file | SQL verification | 30 min |
| 5. SQLAlchemy Models | 3 new + 1 modified | Import check | 1 hr |
| 6. Pydantic Schemas | 3 new files | Import check | 1.5 hrs |
| 7. Graph API Client Service | 1 new file | Via unit tests | 3 hrs |
| 8. Teams Notification Service | 1 new file | Via unit tests | 2 hrs |
| 9. User Sync Service | 1 new file | Via unit tests | 3 hrs |
| 10. Role Mapping Service | 1 new file | Via unit tests | 2 hrs |
| 11. Mention Parser Service | 1 new file | Via unit tests | 3 hrs |
| 12. Deep Link Service | 1 new file | Via unit tests | 1 hr |
| 13. Shoutout Service | 1 new file | Via unit tests | 2 hrs |
| 14. Celery Tasks | 2 new + 2 modified | Task registration | 2 hrs |
| 15. API: Teams | 1 new file | Via integration tests | 2 hrs |
| 16. API: Mentions | 1 new file | Via integration tests | 1.5 hrs |
| 17. API: Shoutouts | 1 new file | Via integration tests | 1.5 hrs |
| 18. Router Wiring | 1 modified | Endpoint verification | 15 min |
| 19. Unit Tests: Teams | 1 new file (~18 tests) | All pass | 3 hrs |
| 20. Unit Tests: Mentions | 1 new file (~30 tests) | All pass | 4 hrs |
| 21. Unit Tests: Shoutouts | 1 new file (~15 tests) | All pass | 2 hrs |
| 22. Integration Tests | 1 new file (~13 tests) | All pass | 3 hrs |
| 23. E2E Tests | 2 new files (~14 scenarios) | All pass | 4 hrs |
| **TOTAL** | **~30 new files, ~5 modified** | **~90+ test cases** | **~43 hrs** |
