# Teams Integration — Implementation Context

## Overview
Microsoft Teams integration for DataForge AI across 5 pillars:
1. **Teams Notifications** — Adaptive Cards to channels/personal chats
2. **Shoutouts & Recognition** — Cross-platform recognition system
3. **User Sync & SSO** — Entra ID provisioning + Microsoft login
4. **Role Mapping & RBAC** — Entra groups → DataForge roles
5. **@Mention System** — Platform-wide mentions with Teams delivery

## Existing Codebase Patterns (MUST follow)

### Models (`src/models/`)
- Inherit from `Base`, UUID PKs via `uuid.uuid4`, `created_at`/`updated_at`
- File naming: `snake_case_models.py`
- 29 existing model files

### Schemas (`schemas/`)
- Pydantic v2 with `model_config = ConfigDict(from_attributes=True)`
- Naming: `{Entity}Create`, `{Entity}Update`, `{Entity}Response`, `{Entity}ListResponse`
- 41 existing schema files

### Services (`services/`)
- Instance-based: `ServiceClass(db).method(args)`
- `Session` (sync) as first param
- Raise `HTTPException` on errors
- `logger = logging.getLogger(__name__)`
- 75 existing service files

### Endpoints (`api/v1/endpoints/`)
- `router = APIRouter(prefix="/...", tags=["..."])`
- Registered in `api/v1/router.py` — NO double prefix
- `Depends(get_db)` for platform DB session
- 51 existing endpoint files

### Celery Workers (`src/workers/`)
- `celery_app.autodiscover_tasks([...])` for registration
- Queue routing via `task_routes`
- Celery Beat for scheduled tasks

### Database
- Platform DB: `localhost:5432` (host) / `postgres:5432` (docker)
- Client Data DB: `localhost:5433` (host) / `postgres-clientdata:5432` (docker)
- Latest migration: `20260209_0033` (chain: _0028 → ... → _0033)

### Docker Services
- postgres, postgres-clientdata, redis, minio, nginx, api, worker, flower
- API port: 8000, Frontend port: 3001

## New Dependencies Required
```
msal>=1.28.0
msgraph-sdk>=1.2.0
botbuilder-core>=4.16.0
botbuilder-schema>=4.16.0
cryptography>=42.0.0
```

## Environment Variables (15 new)
```
MS_TENANT_ID, MS_CLIENT_ID, MS_CLIENT_SECRET
MS_BOT_ID, MS_BOT_SECRET
MS_GRAPH_BASE_URL (default: https://graph.microsoft.com/v1.0)
MS_REDIRECT_URI
TEAMS_SYNC_ENABLED, TEAMS_SYNC_SCHEDULE (cron)
TEAMS_NOTIFICATION_ENABLED
TEAMS_DEFAULT_CHANNEL_ID
MENTION_RATE_LIMIT (default: 50)
MENTION_AUTOCOMPLETE_CACHE_TTL (default: 300)
```

## Database Tables to Create

### Phase 2: Teams Core Tables
- `teams_config` — Azure AD credentials, sync settings, last sync state
- `teams_role_mappings` — Entra group → DataForge role mapping
- `teams_channel_mappings` — Project → Teams channel links

### Phase 3: Mentions & Shoutouts Tables
- `mentions` — @mention events with source tracking
- `shoutouts` — Recognition messages
- `shoutout_reactions` — Reaction tracking

### Phase 4: User Extensions
- 12 new columns on `users` table (ms_entra_oid, ms_teams_user_id, etc.)
- 5 new columns on `notification_preferences` (teams_enabled, etc.)
- Trigram indexes for fuzzy @mention autocomplete

## API Endpoints Summary

### Teams (13 endpoints)
- Config: POST/GET /teams/config, POST /teams/config/test
- Sync: POST /teams/sync/full, POST /teams/sync/delta, GET /teams/sync/status
- Role Mappings: GET/POST /teams/role-mappings, PUT/DELETE /teams/role-mappings/{id}
- Channels: GET /teams/channels, POST/GET/DELETE /teams/channel-mappings
- Webhook: POST /teams/webhook, POST /auth/microsoft/callback

### Mentions (9 endpoints)
- GET /mentions/autocomplete, POST /mentions/parse
- GET /mentions/received, GET /mentions/sent
- PUT /mentions/{id}/read, PUT /mentions/read-all
- GET /mentions/unread-count, GET /mentions/stats, DELETE /mentions/{id}

### Shoutouts (8 endpoints)
- POST/GET /shoutouts, GET /shoutouts/{id}, DELETE /shoutouts/{id}
- POST /shoutouts/{id}/react, PUT /shoutouts/{id}/pin
- GET /shoutouts/leaderboard, POST /teams/webhook/shoutout

## Implementation Phases

| Phase | Scope | Key Deliverables |
|-------|-------|-----------------|
| 1 | Foundation | Dependencies, env config, Teams config module, Docker updates |
| 2 | Database - Teams Tables | Migration _0034: teams_config, teams_role_mappings, teams_channel_mappings |
| 3 | Database - Mentions/Shoutouts | Migration _0035: mentions, shoutouts, shoutout_reactions, pg_trgm |
| 4 | Database - User Extensions | Migration _0036: 12 user cols + 5 notification_preferences cols + indexes |
| 5 | Models | SQLAlchemy models for all new tables + user model extensions |
| 6 | Schemas | Pydantic schemas: teams, mentions, shoutouts |
| 7 | Teams Core Service | Graph API client, token management, connection testing |
| 8 | Teams Notification Service | Adaptive Card builder, delivery routing |
| 9 | User Sync Service | Full/delta Entra ID sync, mention_handle generation |
| 10 | Role Mapping Service | Group→role mapping, conflict resolution, auto-revoke |
| 11 | Mention Service | Parser, resolver, autocomplete, deep links |
| 12 | Shoutout Service | CRUD, reactions, leaderboard, Teams webhook |
| 13 | Celery Tasks | teams_tasks.py, mention_tasks.py, Beat schedule |
| 14 | API Endpoints - Teams | 13 Teams endpoints + router registration |
| 15 | API Endpoints - Mentions | 9 Mention endpoints |
| 16 | API Endpoints - Shoutouts | 8 Shoutout endpoints |
| 17 | Frontend - Teams Settings | TeamsSettingsPage, TeamsRoleMappingPage, TeamsSyncStatusPanel |
| 18 | Frontend - Mentions | MentionInput, MentionAutocomplete, MentionPill, MentionsBadge, MentionsPanel |
| 19 | Frontend - Shoutouts | ShoutoutPage, ShoutoutCard, ShoutoutCreateDialog |
| 20 | Testing | Unit tests, integration tests, E2E tests |
