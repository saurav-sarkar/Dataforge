# Plan: Session Timeout Configuration

## Current State

| Area | Status | Detail |
|------|--------|--------|
| **JWT expiry** | Hardcoded env var | `ACCESS_TOKEN_EXPIRE_MINUTES` (default 60 min), no UI to change |
| **Refresh token** | Stub only | `df_refresh_token` localStorage key exists, `JWT_REFRESH_TOKEN_EXPIRE_HOURS=24` in `.env.example` — zero implementation |
| **Idle timeout** | None | Session lives until JWT expires AND next API call triggers 401 |
| **Session warning** | None | User gets silently kicked to login on next API call after expiry |
| **Token revocation** | None | No blacklist — tokens valid until `exp` claim |
| **DFMiner** | Shares JWT | Validates DASM tokens, has no session logic of its own |
| **Settings UI** | Exists | `authentication` category in Settings page — already has Auth0 fields, can add timeout fields |

**Key problem**: A user can be idle for hours, then lose unsaved work (e.g., a DFMiner SQL query) when the next API call returns 401 with no warning.

---

## Scope Decision

| Feature | Verdict | Rationale |
|---------|---------|-----------|
| **Configurable session timeout** | **YES (MVP)** | Core — admin sets access token TTL via Settings UI |
| **Idle timeout detection** | **YES (MVP)** | Client-side activity tracker — warn + auto-logout after idle period |
| **Session warning dialog** | **YES (MVP)** | "Your session expires in 2 minutes" with Extend/Logout buttons |
| **Token refresh endpoint** | **YES (MVP)** | `POST /users/refresh` — issues new access token if current one is still valid |
| **Configurable idle timeout** | **YES (MVP)** | Separate from token TTL — "log out after X minutes of inactivity" |
| **Remember Me** | Phase 2 | Extended token TTL (7d) with checkbox on login — adds complexity |
| **Concurrent session limit** | Phase 2 | "Max 1 active session per user" — requires server-side session tracking |
| **Token blacklist/revocation** | Phase 2 | Redis-based revocation list — needed for "log out all devices" |
| **Per-role timeout policies** | Phase 2 | Different timeout for admin vs. team member |

**MVP = Settings-configurable token TTL + idle timeout + session warning + token refresh**

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│  Frontend (React)                                        │
│                                                          │
│  useSessionTimeout() hook                                │
│    ├── Tracks last activity (mousemove, keydown, click)  │
│    ├── Idle timer: warns at (idleTimeout - warningBuffer)│
│    ├── Auto-logout at idleTimeout                        │
│    └── Token refresh: at (tokenTTL - refreshBuffer)      │
│                                                          │
│  SessionWarningDialog component                          │
│    ├── "Session expires in X:XX" countdown               │
│    ├── [Extend Session] → calls POST /users/refresh      │
│    └── [Log Out] → calls logout()                        │
│                                                          │
│  GET /api/v1/auth/session-config (public)                │
│    → { token_ttl_minutes, idle_timeout_minutes,          │
│         warning_buffer_minutes }                         │
└───────────────────┬─────────────────────────────────────┘
                    │
┌───────────────────▼─────────────────────────────────────┐
│  Backend (FastAPI)                                        │
│                                                          │
│  system_settings (authentication category)               │
│    ├── SESSION_TOKEN_TTL_MINUTES (default: 60)           │
│    ├── SESSION_IDLE_TIMEOUT_MINUTES (default: 30)        │
│    └── SESSION_WARNING_BUFFER_MINUTES (default: 2)       │
│                                                          │
│  POST /api/v1/users/refresh                              │
│    ├── Validates current (non-expired) token             │
│    ├── Issues new token with fresh exp                   │
│    └── Resets idle timer on frontend                     │
│                                                          │
│  GET /api/v1/auth/session-config                         │
│    └── Returns timeout values from system_settings       │
│                                                          │
│  Login endpoint (existing)                               │
│    └── Reads SESSION_TOKEN_TTL_MINUTES for token exp     │
└─────────────────────────────────────────────────────────┘
```

---

## System Settings — New Fields

Add to `authentication` category in seed data:

| Setting Key | Value Type | Default | Display Name | Description |
|-------------|-----------|---------|--------------|-------------|
| `SESSION_TOKEN_TTL_MINUTES` | number | 60 | Access Token Lifetime (min) | How long a JWT access token stays valid. Range: 5–1440 (1 day). |
| `SESSION_IDLE_TIMEOUT_MINUTES` | number | 30 | Idle Timeout (min) | Log out user after this many minutes of inactivity. 0 = disabled. Range: 0–480. |
| `SESSION_WARNING_BUFFER_MINUTES` | number | 2 | Session Warning Lead Time (min) | Show warning dialog this many minutes before idle timeout. Range: 1–10. |

**Token TTL vs Idle Timeout**: Token TTL is the hard ceiling (server-enforced). Idle timeout is the soft ceiling (client-enforced, can be shorter than TTL). If idle timeout < token TTL, the user gets logged out by the frontend before the token actually expires. If idle timeout = 0, only the token TTL matters (current behavior).

---

## Files Summary

| # | File | Action | Purpose |
|---|------|--------|---------|
| 1 | `services/system_settings_service.py` | MODIFY | Add `ensure_session_timeout_settings()` to seed the 3 new settings |
| 2 | `services/user_service.py` | MODIFY | Read `SESSION_TOKEN_TTL_MINUTES` from system_settings when creating tokens |
| 3 | `api/v1/endpoints/users.py` | MODIFY | Add `POST /users/refresh` endpoint |
| 4 | `api/v1/endpoints/auth_config.py` | MODIFY | Add `GET /auth/session-config` endpoint |
| 5 | `schemas/user_schemas.py` | MODIFY | Add `RefreshTokenResponse` and `SessionConfigResponse` schemas |
| 6 | `frontend/src/hooks/useSessionTimeout.ts` | CREATE | Idle detection + token refresh + warning trigger |
| 7 | `frontend/src/components/SessionWarningDialog.tsx` | CREATE | Countdown dialog with Extend/Logout buttons |
| 8 | `frontend/src/contexts/AuthContext.tsx` | MODIFY | Wire `useSessionTimeout`, expose `refreshToken()` |
| 9 | `frontend/src/lib/api.ts` | MODIFY | Add `authApi.refresh()` and `authApi.sessionConfig()` |
| 10 | `frontend/src/lib/types.ts` | MODIFY | Add `SessionConfig` interface |
| 11 | `frontend/src/App.tsx` | MODIFY | Mount `SessionWarningDialog` inside `AuthProvider` |

---

## Implementation Details

### 1. Seed Session Timeout Settings

**`services/system_settings_service.py`** — add `ensure_session_timeout_settings()`:

```python
def ensure_session_timeout_settings(db):
    """Add session timeout settings to authentication category."""
    settings = [
        {
            "category": "authentication",
            "setting_key": "SESSION_TOKEN_TTL_MINUTES",
            "setting_value": "60",
            "value_type": "number",
            "display_name": "Access Token Lifetime (minutes)",
            "description": "JWT access token validity period. Range: 5-1440.",
            "is_secret": False,
            "is_readonly": False,
            "display_order": 20,
        },
        {
            "category": "authentication",
            "setting_key": "SESSION_IDLE_TIMEOUT_MINUTES",
            "setting_value": "30",
            "value_type": "number",
            "display_name": "Idle Timeout (minutes)",
            "description": "Auto-logout after inactivity. 0 = disabled (only token TTL applies). Range: 0-480.",
            "is_secret": False,
            "is_readonly": False,
            "display_order": 21,
        },
        {
            "category": "authentication",
            "setting_key": "SESSION_WARNING_BUFFER_MINUTES",
            "setting_value": "2",
            "value_type": "number",
            "display_name": "Session Warning Lead Time (minutes)",
            "description": "Show 'session expiring' dialog this many minutes before idle timeout.",
            "is_secret": False,
            "is_readonly": False,
            "display_order": 22,
        },
    ]
    # Upsert pattern: only insert if setting_key doesn't exist
```

Call from `seed_settings()` alongside existing `ensure_auth0_settings()`.

### 2. Dynamic Token TTL in Login

**`services/user_service.py`** — modify `login()` / token creation:

Currently `ACCESS_TOKEN_EXPIRE_MINUTES` is read from env var at import time. Change to read from `system_settings` table at login time, with env var as fallback:

```python
def get_token_ttl(db: Session) -> int:
    """Read token TTL from system_settings, fallback to env var."""
    from services.system_settings_service import get_setting_value
    val = get_setting_value(db, "authentication", "SESSION_TOKEN_TTL_MINUTES", "")
    if val and val.isdigit():
        ttl = int(val)
        return max(5, min(ttl, 1440))  # Clamp to 5min–24hr
    return int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))
```

**`api/v1/endpoints/users.py`** — login endpoint uses `get_token_ttl(db)` instead of the static `ACCESS_TOKEN_EXPIRE_MINUTES`.

### 3. Token Refresh Endpoint

**`api/v1/endpoints/users.py`** — add:

```python
@router.post("/users/refresh", response_model=RefreshTokenResponse)
def refresh_token(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Issue a new access token if the current one is still valid.
    Called by the frontend when the session warning dialog appears.
    Does NOT extend beyond max token TTL — issues a fresh token.
    """
    ttl = get_token_ttl(db)
    new_token = UserService.create_access_token(
        data={"sub": current_user.username, "user_id": str(current_user.id)},
        expires_delta=timedelta(minutes=ttl),
    )
    return RefreshTokenResponse(
        access_token=new_token,
        token_type="bearer",
        expires_in=ttl * 60,
    )
```

**Security**: The refresh endpoint requires a valid (non-expired) token. It simply issues a new one — this is safe because:
- If the token is expired, `get_current_active_user` will 401
- No refresh token chain to manage
- No token revocation needed (new token has fresh `exp`)

### 4. Session Config Endpoint

**`api/v1/endpoints/auth_config.py`** — add:

```python
@router.get("/auth/session-config", response_model=SessionConfigResponse)
def get_session_config(db: Session = Depends(get_db)):
    """
    Public endpoint — returns session timeout configuration.
    Called by frontend on app init to configure idle detection.
    """
    token_ttl = int(get_setting_value(db, "authentication", "SESSION_TOKEN_TTL_MINUTES", "60"))
    idle_timeout = int(get_setting_value(db, "authentication", "SESSION_IDLE_TIMEOUT_MINUTES", "30"))
    warning_buffer = int(get_setting_value(db, "authentication", "SESSION_WARNING_BUFFER_MINUTES", "2"))

    return SessionConfigResponse(
        token_ttl_minutes=token_ttl,
        idle_timeout_minutes=idle_timeout,
        warning_buffer_minutes=warning_buffer,
    )
```

### 5. Schemas

**`schemas/user_schemas.py`** — add:

```python
class RefreshTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds

class SessionConfigResponse(BaseModel):
    token_ttl_minutes: int
    idle_timeout_minutes: int
    warning_buffer_minutes: int
```

### 6. Frontend: `useSessionTimeout` Hook

**`frontend/src/hooks/useSessionTimeout.ts`** — core idle detection logic:

```typescript
interface SessionConfig {
  token_ttl_minutes: number
  idle_timeout_minutes: number
  warning_buffer_minutes: number
}

interface UseSessionTimeoutReturn {
  showWarning: boolean       // true when warning dialog should display
  remainingSeconds: number   // countdown for the dialog
  extendSession: () => void  // calls POST /users/refresh
  isExtending: boolean       // loading state for extend button
}
```

**Logic**:
1. On mount, fetch `GET /auth/session-config`
2. Track last activity time (mousemove, keydown, click, scroll — throttled to 1 update per 30s)
3. Set two timers:
   - **Warning timer**: fires at `idleTimeout - warningBuffer` minutes of inactivity → sets `showWarning=true`
   - **Logout timer**: fires at `idleTimeout` minutes of inactivity → calls `logout()`
4. When `showWarning=true`, start a 1-second countdown interval for the dialog
5. `extendSession()`:
   - Calls `POST /users/refresh`
   - Stores new token via `setStoredToken()`
   - Resets last activity time → resets both timers
   - Sets `showWarning=false`
6. Any user activity (mouse/keyboard) while NOT in warning state resets the idle timer
7. If `idle_timeout_minutes === 0`, skip all idle tracking (disabled)

**Activity events** (throttled, passive listeners):
- `mousemove`, `mousedown`, `keydown`, `scroll`, `touchstart`

### 7. Frontend: `SessionWarningDialog`

**`frontend/src/components/SessionWarningDialog.tsx`**:

```
┌──────────────────────────────────────────────┐
│  ⚠  Session Expiring                         │
│                                               │
│  Your session will expire in 1:45 due to      │
│  inactivity. Any unsaved work will be lost.   │
│                                               │
│  [ Extend Session ]          [ Log Out ]      │
└──────────────────────────────────────────────┘
```

- **Countdown**: `MM:SS` format from `remainingSeconds`
- **Extend Session**: Calls `extendSession()`, closes dialog
- **Log Out**: Calls `logout()`
- **Auto-dismiss**: If user returns and interacts before timeout, dialog stays visible until explicitly dismissed or timeout fires
- **Rendered at App level** (inside AuthProvider, outside page router) so it works on any page including DFMiner

### 8. Frontend: `AuthContext` Changes

- Add `refreshToken()` to context API
- Wire `useSessionTimeout()` inside `AuthProvider`
- Expose `sessionWarning` state for the dialog

### 9. Frontend: `api.ts` Changes

```typescript
// Add to authApi object
refresh: () =>
  apiFetch<{ access_token: string; token_type: string; expires_in: number }>(
    '/api/v1/users/refresh',
    { method: 'POST' }
  ),

sessionConfig: () =>
  apiFetch<SessionConfig>('/api/v1/auth/session-config', { noAuth: true }),
```

### 10. Frontend: `App.tsx` Changes

Mount `SessionWarningDialog` inside the authenticated shell:

```tsx
function AppRouter() {
  const { isAuthenticated, isLoading } = useAuth()

  if (isLoading) return <SplashScreen />
  if (!isAuthenticated) return <LoginPage />

  return (
    <>
      <AppShell />
      <SessionWarningDialog />  {/* ← new */}
    </>
  )
}
```

### 11. Frontend Types

**`frontend/src/lib/types.ts`** — add:

```typescript
export interface SessionConfig {
  token_ttl_minutes: number
  idle_timeout_minutes: number
  warning_buffer_minutes: number
}
```

---

## Settings UI (Already Handled)

The 3 new settings are in the `authentication` category → they automatically appear in the existing Settings page under "Security & Access > Authentication" with number inputs. No additional frontend settings work needed.

Admin changes take effect on next login (token TTL) or next session-config fetch (idle timeout — can add a refetch interval or SSE event for live updates in Phase 2).

---

## DFMiner Considerations

- DFMiner **shares the same JWT** — token TTL applies automatically
- DFMiner's frontend is **embedded in the main React app** (DFMinerPage.tsx) — the session timeout hook runs at App level, so DFMiner is covered
- DFMiner's backend validates tokens the same way — no changes needed
- DFMiner's `dfminer-api.ts` uses its own `request()` that reads `df_access_token` — token refresh updates this same key

---

## Edge Cases

| Scenario | Behavior |
|----------|----------|
| User active but no API calls for 59 min | Idle timer fires at 30 min (configurable), shows warning at 28 min |
| User clicks "Extend" on warning | New token issued, idle timer reset, warning dismissed |
| User ignores warning | Auto-logout at idle timeout, redirects to login |
| Multiple browser tabs | localStorage is shared — token refresh in one tab updates all tabs. Activity tracking per-tab (each tab has its own timer). Use `storage` event listener to sync logout across tabs. |
| Token expires during warning | The `POST /users/refresh` will 401 → logout (expected) |
| Admin sets idle timeout = 0 | Idle tracking disabled, only hard token TTL matters |
| Admin changes TTL while users are logged in | Existing tokens keep their original `exp`. New value applies on next login or refresh. |
| Network offline during refresh | Refresh fails → warning stays visible → logout at timeout |

---

## Build Sequence

1. Schemas (RefreshTokenResponse, SessionConfigResponse)
2. Seed settings (3 new authentication settings)
3. Dynamic token TTL in login
4. Refresh endpoint (`POST /users/refresh`)
5. Session config endpoint (`GET /auth/session-config`)
6. Frontend types + API client additions
7. `useSessionTimeout` hook
8. `SessionWarningDialog` component
9. `AuthContext` + `App.tsx` wiring

---

## Testing

1. Set `SESSION_TOKEN_TTL_MINUTES=5` and `SESSION_IDLE_TIMEOUT_MINUTES=2` in Settings
2. Login → verify token `expires_in` = 300 seconds
3. Stay idle for 1:58 → warning dialog appears with ~2s countdown
4. Click "Extend Session" → dialog closes, new token stored, idle timer resets
5. Stay idle for 2:00 → auto-logout, redirected to login
6. Open two tabs → logout in one → other tab also redirects to login (storage event)
7. Set `SESSION_IDLE_TIMEOUT_MINUTES=0` → no idle timeout, only token TTL matters
8. Token expires naturally → next API call 401 → auto-logout with "Session expired" message
9. `GET /auth/session-config` returns correct values from system_settings
10. Settings page shows the 3 new fields under Authentication, values save correctly

---

## Phase 2 (Future)

- **Remember Me**: Login checkbox → extended token TTL (7 days), persists as `df_remember_me`
- **Concurrent session limit**: Server-side session table, max N per user, FIFO eviction
- **Token revocation**: Redis-backed blacklist, `POST /users/revoke-all` for "log out all devices"
- **Per-role timeout**: Role → timeout mapping in system_settings
- **Live config reload**: SSE event when admin changes timeout settings → frontends refetch config
- **Session activity audit**: Track last activity timestamp per user in DB for admin visibility
