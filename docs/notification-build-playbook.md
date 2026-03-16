# DataForge AI — Notification Feature Build Playbook
# Using Claude Code: Learn by Doing

## Overview
This playbook gives you exact prompts to type into Claude Code, session by session.
Each session teaches a Claude Code skill while building the Notification feature.

---

## SESSION 1: Discovery — Find What Exists
**Claude Code Skills You'll Learn:** File exploration, codebase search, subagents

### Step 1: Start Claude Code in your project
```powershell
cd C:\MyWorkspace\DataForgeAI\dataforgeAI-repos\df-DASM
claude
```

### Step 2: Ask Claude to explore existing notification code
Type this prompt into Claude Code:

```
Search my entire codebase for any existing notification-related code. 
Look for:
- Files with "notification" in the name
- Any models, schemas, services, or endpoints related to notifications
- Any references to notifications in router.py
- Any notification-related database tables or migrations
- Any Slack webhook or email alert code
- Check the .env file for notification-related config vars

Give me a complete inventory of what exists, what's wired up, and what's broken or incomplete.
```

> **What you're learning:** Claude Code will use its Glob, Grep, and Read tools
> to search your codebase. Watch the tool calls in the output — you'll see it
> searching file names, then reading contents. This is how Claude explores.

### Step 3: Save the findings
After Claude reports back, type:

```
Write a summary of your findings to docs/notifications-discovery.md including:
- Files found and their status (complete/partial/broken)
- Database tables that exist vs missing
- API endpoints that exist vs missing  
- What's wired in router.py vs what's not
- Any errors or issues you spotted in the existing code
```

> **What you're learning:** Claude Code can create files directly. The output
> goes to your filesystem. Check it in VS Code after.

### Step 4: Check context usage
Type:
```
/context
```

> **What you're learning:** The /context command shows how much of your 200K
> token context window is used. After a big search, it might be 30-40% full.
> If it's over 60%, consider clearing before the next session.

### Step 5: Clear context for next session
```
/clear
```

---

## SESSION 2: Architecture — Design the Feature
**Claude Code Skills You'll Learn:** Planning mode, reading design docs, creating specs

### Step 1: Ask Claude to read your existing design and propose architecture
```
Read these files for context:
- docs/notifications-discovery.md (what exists today)
- CLAUDE.md (project patterns)

Now design a complete Notification system for DataForge AI with these requirements:

1. IN-APP NOTIFICATIONS (Phase 1 — build now):
   - Bell icon with unread count badge in the header
   - Notification dropdown panel showing recent notifications
   - Mark as read / mark all as read
   - Notification types: info, warning, error, success
   - Auto-generate notifications on key events:
     * Project created/updated/cancelled
     * File uploaded / processing complete / processing failed
     * Data cleaning completed/failed
     * OSM validation completed/failed
     * Batch status changes
     * Wave assignment changes
     * Sign-off requests and approvals

2. PERSISTENT STORAGE:
   - notifications table in Platform DB
   - notification_preferences table for user settings

3. FUTURE (design for but don't build):
   - Slack webhook notifications
   - Email notifications
   - Real-time WebSocket push

Write the complete design to docs/notifications-architecture.md with:
- Database schema (tables, columns, types)
- API endpoints (method, path, request/response)
- Service layer design
- Frontend components needed
- Integration points (where in existing code to trigger notifications)
- Implementation sequence (what to build in what order)

Do NOT start coding yet. Just the design document.
```

> **What you're learning:** The "Do NOT start coding yet" instruction is critical.
> Claude Code tends to jump into implementation. Forcing it to plan first gives
> you a document to review before committing to code. This is the
> "Plan → Review → Execute" pattern that power users swear by.

### Step 2: Review the design
Open `docs/notifications-architecture.md` in VS Code and review it.
If you want changes, go back to Claude Code and say:

```
Read docs/notifications-architecture.md. I want these changes:
- [your specific feedback here, e.g., "Add a severity field", "Use enum for notification_type instead of string"]
Update the document with these changes.
```

### Step 3: Clear for implementation
```
/clear
```

---

## SESSION 3: Database — Migration & Model
**Claude Code Skills You'll Learn:** Targeted implementation, skill auto-invocation, testing migrations

### Step 1: Build the migration
```
Read docs/notifications-architecture.md for the database schema design.

Create the Alembic migration to add the notifications and notification_preferences tables.
Follow the exact patterns from our existing migrations in migrations/versions/.
Remember: UUID PKs, timezone-aware timestamps, proper indexes and FKs.

After creating the migration file, show me the SQL it would generate but do NOT run it yet.
```

> **What you're learning:** The `alembic-migration` skill will auto-activate here.
> Claude sees "Alembic migration" in your prompt, matches it to the skill description,
> and loads the skill's patterns. Watch for it in the thinking/tool output.

### Step 2: Review and run
After reviewing the migration file:
```
Run the migration against the Docker database:
docker exec -it df-dasm-api alembic upgrade head

Then verify the tables were created:
docker exec -it df-dasm-postgres psql -U dataforge -d dataforge_platform -c "\dt *notification*"
docker exec -it df-dasm-postgres psql -U dataforge -d dataforge_platform -c "\d notifications"
```

> **What you're learning:** Claude Code executes bash commands directly.
> You'll see it run the commands and show you the output. If the migration
> fails, Claude sees the error immediately and can fix it.

### Step 3: Create the SQLAlchemy model
```
Now create the SQLAlchemy model for notifications.
File: src/models/notification.py

Follow our existing model patterns (check src/models/project.py for reference).
Also add the import to src/models/__init__.py.
```

### Step 4: Clear
```
/clear
```

---

## SESSION 4: Schema + Service + Endpoints
**Claude Code Skills You'll Learn:** Multi-file generation, following project patterns

### Step 1: Create schemas
```
Read docs/notifications-architecture.md and src/models/notification.py.

Create the Pydantic schemas for notifications.
File: schemas/notification.py

Include: NotificationCreate, NotificationUpdate, NotificationResponse, 
NotificationListResponse, NotificationMarkRead, NotificationPreferenceResponse.
Follow patterns from our existing schemas/ directory.
```

### Step 2: Create service layer
```
Read schemas/notification.py and src/models/notification.py.

Create the notification service with business logic.
File: services/notification_service.py

Functions needed:
- create_notification(db, data) — create a new notification
- get_user_notifications(db, user_id, unread_only, skip, limit) — list with filters
- get_unread_count(db, user_id) — just the count for the badge
- mark_as_read(db, notification_id, user_id) — mark single as read
- mark_all_as_read(db, user_id) — mark all as read
- delete_notification(db, notification_id, user_id) — soft or hard delete
- create_bulk_notifications(db, user_ids, notification_data) — notify multiple users
- cleanup_old_notifications(db, days_old) — housekeeping

Follow async patterns from our existing services like services/project_service.py.
Use get_platform_db — notifications are platform data.
```

### Step 3: Create API endpoints
```
Read services/notification_service.py and schemas/notification.py.

Create the API endpoints for notifications.
File: api/v1/endpoints/notifications.py

Endpoints:
GET    /api/v1/notifications/              — List current user's notifications (with filters)
GET    /api/v1/notifications/unread-count  — Get unread count (for bell badge)
POST   /api/v1/notifications/              — Create notification (admin/system use)
PUT    /api/v1/notifications/{id}/read     — Mark one as read
PUT    /api/v1/notifications/read-all      — Mark all as read
DELETE /api/v1/notifications/{id}          — Delete one notification
GET    /api/v1/notifications/preferences   — Get user's notification preferences
PUT    /api/v1/notifications/preferences   — Update preferences

Then wire it into api/v1/router.py.

Follow patterns from our existing endpoints.
```

### Step 4: Verify it compiles
```
Check if the API starts successfully with the new endpoints:
docker compose up -d --build api
sleep 10
docker compose logs --tail=30 api
curl -s http://localhost:8000/health
curl -s http://localhost:8000/docs | head -20
```

> **What you're learning:** Claude Code runs the build, checks logs, and
> verifies the health check — all in sequence. If there's an import error
> or syntax issue, it sees it immediately and can fix it.

### Step 5: Clear
```
/clear
```

---

## SESSION 5: Integration — Trigger Notifications from Existing Code
**Claude Code Skills You'll Learn:** Modifying existing code, subagents for research

### Step 1: Research where to add triggers
```
Use a subagent to investigate these files and tell me exactly where 
notification triggers should be added:
- services/project_service.py (project create/update/cancel)
- services/file_service.py or wherever file upload completion is handled
- services/batch_service.py (batch status changes)
- The data cleaning task completion handler
- The OSM validation task completion handler
- Any sign-off or approval service

For each file, identify the exact function and the line after which 
we should add a notification call. Don't modify any files yet.
```

> **What you're learning:** Subagents! When you say "use a subagent to investigate",
> Claude spawns a separate agent with its own context window to explore your code.
> The subagent reads all those files, analyzes them, and reports back a summary
> to your main session — without filling up YOUR context window.

### Step 2: Create a notification helper
```
Create a helper utility that makes it easy to trigger notifications from anywhere
in the codebase. Something like:

File: services/notification_helpers.py

Functions like:
- notify_project_created(db, project, created_by_user_id)
- notify_file_uploaded(db, file_record, uploaded_by_user_id)  
- notify_task_completed(db, task_type, task_id, result_summary, user_id)
- notify_task_failed(db, task_type, task_id, error_message, user_id)
- notify_approval_requested(db, approval_type, item_id, requester_id, approver_ids)

Each function should:
1. Create the notification record
2. Include a link/reference to the related entity (project_id, file_id, etc.)
3. Handle errors gracefully (notification failure should never break the main operation)

Use try/except around all notification calls — notifications are secondary to 
the main operation and must never cause the primary action to fail.
```

### Step 3: Add triggers to existing services
```
Now add notification triggers to the existing service files. 
For each change, show me the diff before applying it.

Start with services/project_service.py — add notification on project creation.
Show me the specific lines you'll add and where.
```

> **What you're learning:** Asking Claude to "show me the diff before applying"
> gives you a review step. Claude will show you the changes, and you can say
> "looks good, apply it" or "no, change X instead".

After reviewing:
```
Apply those changes. Then do the same for file upload completion.
```

Continue for each integration point, one at a time.

### Step 4: Clear
```
/clear
```

---

## SESSION 6: Testing
**Claude Code Skills You'll Learn:** Test generation, running tests, debugging failures

### Step 1: Generate tests
```
Read src/models/notification.py, schemas/notification.py, 
services/notification_service.py, and api/v1/endpoints/notifications.py.

Create comprehensive tests:

1. Unit tests for the service layer:
   File: tests/unit/test_notification_service.py
   - test_create_notification
   - test_get_user_notifications_unread_only
   - test_get_unread_count
   - test_mark_as_read
   - test_mark_all_as_read
   - test_notification_not_found
   - test_user_cant_read_others_notifications

2. Integration tests for the API:
   File: tests/integration/test_notification_api.py
   - test_list_notifications_endpoint
   - test_unread_count_endpoint
   - test_mark_read_endpoint
   - test_mark_all_read_endpoint
   - test_unauthorized_access

Follow our existing test patterns.
```

### Step 2: Run tests and fix failures
```
Run the notification tests:
docker exec -it df-dasm-api python -m pytest tests/unit/test_notification_service.py -v
```

> **What you're learning:** When tests fail, Claude Code sees the traceback
> immediately and can fix the issue. This is the tight feedback loop that
> makes Claude Code faster than browser-based Claude — no copy-pasting errors.

If tests fail:
```
Fix the failing tests. Show me what went wrong and what you changed.
```

### Step 3: E2E test script
```
Create a PowerShell E2E test script that tests the full notification flow:
File: tests/e2e/test-notifications-e2e.ps1

Steps:
1. Login as Admin
2. Create a project (should trigger notification)
3. Check GET /notifications/ returns the project-created notification
4. Check GET /notifications/unread-count returns 1
5. Mark it as read
6. Verify unread count is now 0
7. Upload a file to the project
8. Check notification for file upload appears

Follow the pattern from test-address-validation-complete-workflow.ps1
```

### Step 4: Clear
```
/clear
```

---

## SESSION 7: Frontend — Bell Icon & Notification Panel
**Claude Code Skills You'll Learn:** Frontend component creation, connecting to API

### Step 1: Create the notification hook
```
Create a React hook for notifications:
File: frontend/src/hooks/useNotifications.ts

It should:
- Fetch notifications from GET /api/v1/notifications/
- Fetch unread count from GET /api/v1/notifications/unread-count
- Poll unread count every 30 seconds
- Provide markAsRead, markAllAsRead functions
- Return { notifications, unreadCount, loading, markAsRead, markAllAsRead, refresh }

Follow the hook patterns from our existing hooks.
```

### Step 2: Create the notification components
```
Create these frontend components:

1. frontend/src/components/notifications/NotificationBell.tsx
   - Bell icon (use a simple SVG or unicode 🔔)
   - Red badge with unread count (hidden when 0)
   - Click toggles the dropdown panel
   - Uses useNotifications hook

2. frontend/src/components/notifications/NotificationPanel.tsx
   - Dropdown panel that appears below the bell
   - Shows list of recent notifications
   - Each notification shows: icon (by type), title, message, time ago
   - Click "Mark all as read" button at top
   - Click individual notification marks it as read
   - Unread notifications have a blue dot or highlighted background

3. frontend/src/components/notifications/NotificationItem.tsx
   - Single notification row
   - Icon based on type (info/warning/error/success)
   - Title, message truncated, relative timestamp
   - Unread indicator

Use our existing styling patterns. Keep it clean and simple.
```

### Step 3: Wire into the header
```
Find where our app header/navbar is defined and add the NotificationBell component to it,
positioned near the user profile area. Show me the change before applying.
```

### Step 4: Test in browser
```
Build and start the frontend:
cd frontend && npm run dev

Then tell me the URL to open in the browser to test.
```

---

## SESSION 8: Polish & Verify
**Claude Code Skills You'll Learn:** Resuming sessions, comprehensive verification

### Step 1: Full stack verification
```
Do a complete verification of the notification feature:

1. Check all notification files exist and have no syntax errors
2. Verify the migration is applied: check the notifications table in DB
3. Verify the API endpoints are registered: curl the /docs endpoint
4. Run the unit tests
5. Run the E2E test script
6. Check for any TODO or placeholder code that needs to be completed

Give me a status report: what works, what's broken, what's missing.
```

### Step 2: Fix any issues
Based on the report, ask Claude to fix specific issues:
```
Fix [specific issue Claude reported]. Show me the change before applying.
```

### Step 3: Generate a summary
```
Create a summary document at docs/notifications-implementation-summary.md with:
- All files created/modified
- API endpoints available with example curl commands
- Database tables and their schemas
- How to trigger a test notification
- Known limitations and future improvements
```

---

## CLAUDE CODE CHEAT SHEET

### Essential Commands
| Command | When to Use |
|---------|------------|
| `/clear` | Between sessions to free context |
| `/context` | Check context window usage |
| `/compact` | Manually compress (keeps working, less detail) |
| `Esc` | STOP Claude immediately if it's going wrong |
| `claude --resume` | Resume a previous session |
| `claude --continue` | Continue the last session |

### Prompting Patterns That Work Well

**"Show me before applying"**
```
Show me the diff before making changes to project_service.py
```
→ Gives you review control

**"Use a subagent to investigate"**
```
Use a subagent to investigate how our auth system works
```
→ Researches without filling your context

**"Do NOT code yet, just plan"**
```
Design the architecture but do not write any code yet
```
→ Forces planning before implementation

**"Fix and show me what changed"**
```
The tests are failing. Fix them and explain what went wrong.
```
→ Tight debug loop

**"Follow patterns from [existing file]"**
```
Create the service following patterns from services/project_service.py
```
→ Ensures consistency with your codebase

**"One thing at a time"**
```
Just create the model file. We'll do schemas next.
```
→ Keeps changes reviewable

### Anti-Patterns to Avoid
| ❌ Don't | ✅ Do Instead |
|----------|--------------|
| "Build the entire notification system" | Break into model → schema → service → endpoint sessions |
| Let context fill up past 70% | /clear between sessions |
| Accept all changes blindly | "Show me the diff first" |
| Ask Claude to modify 10 files at once | One file at a time for important changes |
| Skip testing | Run tests after each session |
| Forget to verify | Always end with a health check / test run |
