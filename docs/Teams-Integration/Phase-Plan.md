# Teams Integration — Phased Build Plan

## Build Phases (Grouped for Deploy & Test)

### BUILD 1: Foundation + Database + Models + Schemas
**Goal**: All infrastructure, tables, models, and schemas ready — zero runtime code yet.

| Step | Task | Files |
|------|------|-------|
| 1.1 | Add Python dependencies | `requirements.txt` |
| 1.2 | Create `src/core/teams_config.py` | New file |
| 1.3 | Add env vars to `.env.example` + `docker-compose.yml` | Modified |
| 1.4 | Migration _0034: teams_config, teams_role_mappings, teams_channel_mappings | New migration |
| 1.5 | Migration _0035: mentions, shoutouts, shoutout_reactions, pg_trgm | New migration |
| 1.6 | Migration _0036: user extensions (12 cols) + notification_preferences (5 cols) + indexes | New migration |
| 1.7 | SQLAlchemy models: TeamsConfig, TeamsRoleMapping, TeamsChannelMapping | `src/models/teams_models.py` |
| 1.8 | SQLAlchemy models: Mention | `src/models/mention_models.py` |
| 1.9 | SQLAlchemy models: Shoutout, ShoutoutReaction | `src/models/shoutout_models.py` |
| 1.10 | Extend User model with MS columns | `src/models/user_models.py` (modify) |
| 1.11 | Extend NotificationPreferences with teams columns | `src/models/notification.py` (modify) |
| 1.12 | Pydantic schemas: teams | `schemas/teams_schemas.py` |
| 1.13 | Pydantic schemas: mentions | `schemas/mention_schemas.py` |
| 1.14 | Pydantic schemas: shoutouts | `schemas/shoutout_schemas.py` |
| 1.15 | Register models in `__init__.py` | Modified |

**Deploy & Test**: Docker rebuild, run migrations, verify tables exist, import models.

---

### BUILD 2: Teams Core Service + Notifications Service + Celery Tasks
**Goal**: Graph API integration working, Adaptive Cards building, Celery tasks registered.

| Step | Task | Files |
|------|------|-------|
| 2.1 | Teams Graph API service (token mgmt, API calls, connection test) | `services/teams_service.py` |
| 2.2 | Teams Notification service (Adaptive Card builder, delivery routing) | `services/teams_notification_service.py` |
| 2.3 | Celery tasks: deliver_teams_notification, crosspost_shoutout_to_teams | `src/workers/tasks/teams_tasks.py` |
| 2.4 | Register tasks in celery_app.py | Modified |

**Deploy & Test**: Docker rebuild, test connection with mock/real tenant, verify card JSON output.

---

### BUILD 3: User Sync + Role Mapping Services
**Goal**: Entra ID user provisioning and role mapping engine working.

| Step | Task | Files |
|------|------|-------|
| 3.1 | User sync service (full/delta sync, provision/deactivate) | `services/teams_user_sync_service.py` |
| 3.2 | Role mapping service (apply/revoke, conflict resolution) | `services/teams_role_mapping_service.py` |
| 3.3 | Celery tasks: full_user_sync, delta_user_sync, sync_user_roles | Add to `teams_tasks.py` |
| 3.4 | Celery Beat schedule: delta sync every 15 min | `celeryconfig.py` or `celery_app.py` |

**Deploy & Test**: Docker rebuild, test sync with mock data, verify user creation/update.

---

### BUILD 4: Mention + Shoutout Services
**Goal**: @Mention parsing/resolution and Shoutout CRUD fully functional.

| Step | Task | Files |
|------|------|-------|
| 4.1 | Mention service (parser, resolver, autocomplete, read tracking) | `services/mention_service.py` |
| 4.2 | Mention deep link service (18 module routing combos) | `services/mention_deeplink_service.py` |
| 4.3 | Shoutout service (CRUD, reactions, leaderboard, Teams webhook) | `services/shoutout_service.py` |
| 4.4 | Celery tasks: mention processing & delivery | `src/workers/tasks/mention_tasks.py` |
| 4.5 | Register mention tasks in celery_app.py | Modified |

**Deploy & Test**: Test mention parsing, autocomplete queries, shoutout creation.

---

### BUILD 5: All API Endpoints + Router
**Goal**: All 30 REST endpoints live and testable via Swagger.

| Step | Task | Files |
|------|------|-------|
| 5.1 | Teams endpoints (13 endpoints) | `api/v1/endpoints/teams_endpoints.py` |
| 5.2 | Mention endpoints (9 endpoints) | `api/v1/endpoints/mention_endpoints.py` |
| 5.3 | Shoutout endpoints (8 endpoints) | `api/v1/endpoints/shoutout_endpoints.py` |
| 5.4 | Register all routers in `api/v1/router.py` | Modified |
| 5.5 | Extend NotificationTypeEnum with `teams` | Modified |

**Deploy & Test**: Docker rebuild, Swagger UI testing of all endpoints, curl verification.

---

### BUILD 6: Frontend — Teams Settings + Microsoft Login
**Goal**: Admin can configure Teams connection, sync users, map roles.

| Step | Task | Files |
|------|------|-------|
| 6.1 | Teams API client (frontend) | `frontend/src/api/teams-api.ts` |
| 6.2 | TeamsSettingsPage (Connection, Sync, Role Mapping, Notifications tabs) | New page |
| 6.3 | TeamsSyncStatusPanel (real-time sync progress) | New component |
| 6.4 | TeamsRoleMappingPage (drag-drop group→role) | New component |
| 6.5 | TeamsChannelPicker (channel selection) | New component |
| 6.6 | MicrosoftLoginButton (MSAL auth code flow) | New component |
| 6.7 | Hooks: useTeamsConfig, useTeamsSyncStatus | New hooks |
| 6.8 | Navigation integration (Settings section) | Modified |

**Deploy & Test**: Frontend build, navigate to Teams settings, test config flow.

---

### BUILD 7: Frontend — Mentions System
**Goal**: @Mention autocomplete working across all text surfaces.

| Step | Task | Files |
|------|------|-------|
| 7.1 | Mentions API client | `frontend/src/api/mentions-api.ts` |
| 7.2 | MentionInput component (textarea with @trigger) | New component |
| 7.3 | MentionAutocomplete (dropdown with fuzzy search) | New component |
| 7.4 | MentionPill (non-editable @user chip) | New component |
| 7.5 | MentionsBadge (unread count in header) | New component |
| 7.6 | MentionsPanel (received mentions list) | New component |
| 7.7 | Hooks: useMentionAutocomplete, useMentions | New hooks |
| 7.8 | Integrate MentionInput into existing text areas | Modified files |

**Deploy & Test**: Type @ in comment fields, verify autocomplete, mention creation.

---

### BUILD 8: Frontend — Shoutouts + Polish
**Goal**: Shoutout wall, leaderboard, Teams notifications preferences.

| Step | Task | Files |
|------|------|-------|
| 8.1 | Shoutouts API client | `frontend/src/api/shoutouts-api.ts` |
| 8.2 | ShoutoutPage (recognition wall) | New page |
| 8.3 | ShoutoutCard (individual shoutout display) | New component |
| 8.4 | ShoutoutCreateDialog (with MentionInput) | New component |
| 8.5 | Hooks: useShoutouts | New hook |
| 8.6 | Notification preferences — Teams toggles | Modified |
| 8.7 | Navigation integration (Collaboration section) | Modified |

**Deploy & Test**: Create shoutout, view wall, react, check leaderboard.

---

### BUILD 9: Testing
**Goal**: Comprehensive test coverage.

| Step | Task | Files |
|------|------|-------|
| 9.1 | Unit tests — Teams service (18 tests) | `tests/unit/test_teams_service.py` |
| 9.2 | Unit tests — Mentions (30 tests) | `tests/unit/test_mention_service.py` |
| 9.3 | Unit tests — Shoutouts (15 tests) | `tests/unit/test_shoutout_service.py` |
| 9.4 | Integration tests (13 tests) | `tests/integration/test_teams_integration.py` |
| 9.5 | E2E tests (14 scenarios) | `tests/e2e/` |

**Deploy & Test**: Run full test suite, verify coverage.

---

## Status Tracking

| Build | Status | Started | Completed | Notes |
|-------|--------|---------|-----------|-------|
| 1 | DONE | 2026-02-09 | 2026-02-09 | Foundation — all tables, models, schemas verified |
| 2 | DONE | 2026-02-09 | 2026-02-09 | Teams Core — Graph API service, Adaptive Cards, 5 Celery tasks |
| 3 | DONE | 2026-02-09 | 2026-02-09 | User Sync + Role Mapping — full/delta sync, provisioning, priority conflict resolution, auto-revoke |
| 4 | DONE | 2026-02-09 | 2026-02-09 | Mentions + Shoutouts — parser, autocomplete, deep links (18 routes), leaderboard, 5 Celery tasks |
| 5 | DONE | 2026-02-09 | 2026-02-09 | API Endpoints — 30 endpoints (13 Teams, 9 Mentions, 8 Shoutouts) + router registration + NotificationTypeEnum.TEAMS |
| 6 | DONE | 2026-02-09 | 2026-02-09 | Frontend Teams — types, API client, hooks, TeamsConfigSection (4 tabs), Settings integration |
| 7 | DONE | 2026-02-09 | 2026-02-09 | Frontend Mentions — types, API client, hooks, MentionInput, MentionAutocomplete, MentionPill, MentionsBadge, Header integration |
| 8 | DONE | 2026-02-09 | 2026-02-09 | Frontend Shoutouts — types, API client, hooks, ShoutoutCard, ShoutoutCreateDialog (with MentionInput), ShoutoutsPage (wall + leaderboard), Sidebar + AppShell navigation |
| 9 | DONE | 2026-02-09 | 2026-02-09 | Testing — 69 unit tests (3 files), 12 integration tests, 14 E2E scenarios; all 81 unit+integration passing |
