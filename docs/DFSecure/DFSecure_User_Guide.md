# DFSecure — User Guide

**Version:** 2.0 | **Date:** March 2026 | **Audience:** Data Conversion Consultants, Security Administrators, Project Managers, End Users

---

## 1. Overview

DFSecure is the Oracle Fusion Security Manager within DataForgeAI. It provides full lifecycle security governance — from implementation-phase role provisioning through post-go-live continuous monitoring — for Oracle Fusion Cloud projects.

**Key Capabilities:**
- Verify, assign, and manage Oracle Fusion roles and data access
- Pre-provisioning SoD conflict prevention
- Time-bound access with automatic expiration
- Continuous monitoring for unauthorized changes
- Self-service access request portal
- Compliance framework tagging (SOX, GDPR, ISO 27001)
- AI-powered risk scoring
- ITSM integration (ServiceNow, Jira, Azure DevOps)
- Oracle EBS legacy user/role import

**Access:** Click **DFSecure** in the sidebar under **Tools**.

---

## 2. Dashboard

The Dashboard tab shows a high-level summary:

| Card | Description |
|------|-------------|
| **Service Status** | Online/Degraded/Offline indicator with version |
| **Connections** | Number of configured Oracle Fusion connections (active/total) |
| **Compliance Rate** | Percentage of users fully compliant from the latest scan |
| **Pending Approvals** | Number of approval requests awaiting action |
| **SoD Violations** | Active SoD violations requiring remediation |
| **Expiring Roles** | Role assignments expiring within the warning period |

---

## 3. Connections

Before any security operations, you must configure at least one Oracle Fusion connection.

### Creating a Connection
1. Go to **Settings** tab > **Connections** section
2. Click **Add Connection**
3. Fill in:
   - **Name**: Descriptive label (e.g., "PROD - Acme Corp")
   - **Pod URL**: Oracle Fusion base URL (e.g., `https://xxxx-fa-ext.oraclecloud.com`)
   - **Environment**: DEV / TEST / PROD
   - **Auth Type**: BASIC (username/password) or OAUTH2 (client credentials)
4. Click **Test Connection** to verify
5. Click **Save**

### Authentication Types
- **BASIC**: Username + password (encrypted at rest)
- **OAUTH2**: Client ID + Client Secret + Token URL (RFC 6749 Section 4.4)

### Importing from DFMiner
If DFMiner connections are already configured, click **Import from DFMiner** to reuse existing Oracle Fusion connection credentials without re-entering them.

---

## 4. Users

### Discovering Users
1. Go to **Users** tab
2. Select a connection from the dropdown
3. Click **Discover Users** — DFSecure queries Oracle Fusion REST API for user accounts
4. Discovered users appear in the grid with username, display name, email, and status

### User Details
Click any user row to see:
- Assigned roles (with expiry dates if time-bound)
- Data access (Business Units, Ledgers, Orgs)
- SoD violations (if any)
- Lifecycle status (ACTIVE / LEAVER_DETECTED / ROLES_REVOKED / ARCHIVED)
- Risk score (if AI risk analysis has been run)
- Dormant role assignments (flagged if unused for 90+ days)

### Lifecycle Status
DFSecure automatically monitors Oracle Fusion for user status changes:

| Status | Description |
|--------|-------------|
| **ACTIVE** | Normal active user |
| **LEAVER_DETECTED** | Oracle account suspended — DFSecure detected this automatically |
| **ROLES_REVOKED** | All roles have been revoked (manually or automatically) |
| **ARCHIVED** | User has been archived post-revocation |

---

## 5. Role Matrix

The Role Matrix tab has four sub-sections:

### 5.1 Requirements
Entity-role requirements define which Oracle roles are needed for each FBDI entity (e.g., Suppliers, Invoices). These drive compliance scanning.

- **Seed**: Click **Seed Requirements** to load 41 built-in requirements for common FBDI entities
- **Add**: Click **Add Requirement** to create custom entity-role mappings
- Each requirement specifies: Entity Code, Module, Role Code, Is Mandatory

### 5.2 Role Profiles
Named collections of roles + data access policies for quick provisioning.

- **Seed**: Click **Seed Profiles** to load 13 built-in profiles (AP Specialist, GL Accountant, etc.)
- **Create**: Click **Create Profile** to define custom role bundles
- **Apply**: Select a user in the Assignments tab, click **Apply Profile** to assign all roles in a profile at once

### 5.3 SoD Rules
Segregation of Duties rules define conflicting role pairs. During compliance scans and role assignments, DFSecure checks for violations.

- **Seed**: Click **Seed SoD Rules** to load 10 built-in rules
- **Create**: Add custom SoD rules with severity (HIGH / MEDIUM / LOW)
- Role codes are normalized alphabetically to prevent A/B vs B/A duplicates
- **Enforcement modes**: Configure per Railguard policy:
  - **OFF**: SoD not enforced (detection only)
  - **WARN**: SoD conflicts flagged but assignment allowed with justification
  - **BLOCK**: SoD conflicts block the assignment entirely

### 5.4 Role Hierarchy
Visualize Oracle Fusion's role hierarchy (Abstract > Job > Duty > Privilege) as an interactive tree.

1. Select a connection
2. Click **Discover Hierarchy** to fetch the role structure from Oracle REST API
3. Expand/collapse nodes to explore inherited permissions
4. Cached for 10 minutes per connection (auto-refreshes)

---

## 6. Assignments

### 6.1 Individual Assignment
Assign or remove roles for individual users:

1. Select a connection and user
2. Click **Assign Role** > select role from catalog > provide justification
3. **SoD Pre-Check**: DFSecure automatically checks for SoD conflicts before proceeding:
   - If no conflicts: proceeds to Railguard policy evaluation
   - If conflicts found (WARN mode): shows warning dialog with conflict details — you can override with justification
   - If conflicts found (BLOCK mode): assignment is rejected
4. **Time-Bound Access**: Optionally set an **Expires At** date — the role will be automatically revoked on expiry
5. The request goes through **Railguard** policy evaluation:
   - **AUTO_APPROVE**: Executed immediately
   - **REQUIRE_APPROVAL**: Queued for approver action
   - **REQUIRE_DUAL_APPROVAL**: Requires two approvers
   - **BLOCKED**: Rejected (e.g., production environments)

### 6.2 Bulk Operations
Process large-scale role assignments via XLSX upload:

1. Click **Template** to download the XLSX template
2. Fill in rows: `username`, `role_code`, `action` (ASSIGN/REMOVE), `expires_at` (optional)
3. Click **Upload XLSX** > preview shows valid/invalid rows with SoD conflict warnings
4. Click **Confirm & Process** > Celery background task processes each row through Railguard
5. Progress bar shows real-time status (SSE streaming)

### 6.3 Expiring Role Assignments
- Roles with `expires_at` show a countdown badge in the Assignments tab
- 7 days before expiry, an **EXPIRY_WARNING** notification is sent (email + in-app)
- On expiry, the role is automatically revoked and an **ASSIGNMENT_EXPIRED** notification is sent
- To extend: click the **Extend** button on the assignment row and set a new expiry date

---

## 7. Self-Service Access Requests

End users can request access through the self-service portal:

1. Go to the **Request Access** tab
2. Select a connection and browse the approved role catalog
3. Select one or more roles to request
4. Provide a **justification** (required)
5. Optionally set a **requested duration** (auto-populates expires_at)
6. Click **Submit Request**

The request flows through:
1. SoD pre-check (conflicts shown immediately)
2. Railguard policy evaluation
3. Multi-stage approval routing (if configured)
4. Oracle Fusion REST API provisioning (on final approval)

Request status is visible in the **My Requests** section.

---

## 8. Data Access

### 8.1 Assignments
Configure data security (Business Unit, Ledger, Organization access) for users.

### 8.2 Policy Templates
Reference templates for common Oracle Fusion data security policies:
- AP BU Access, AR BU Access, GL Ledger Access, INV Org Access, etc.
- Templates show required parameters, applicable roles, and Oracle policy names

---

## 9. Scans

### 9.1 Compliance Scans
Run security audits against the entity-role requirements matrix:

1. Select a connection
2. Click **Run Scan**
3. DFSecure evaluates each user's roles against requirements
4. Results show: compliant users, missing roles, extra roles
5. SoD violations are checked automatically
6. Compliance tags are applied (SOX, GDPR, ISO 27001 if configured)
7. Export results as **PDF** or **XLSX**

### 9.2 Environment Comparison
Compare role assignments between two environments (e.g., DEV vs PROD):

1. Select source and target connections
2. Optionally filter by username
3. Results show per-user differences: only_in_source, only_in_target, common_roles

### 9.3 Access Reviews (Recertification)
Periodic access review campaigns:

1. Click **Create Review** — specify connection, name, scope
2. **Export Worksheet** — downloads XLSX with user-role data and CERTIFY/REVOKE dropdown
3. Reviewer fills in decisions offline
4. **Import Sign-off** — uploads completed worksheet, applies revocation decisions

### 9.4 SoD Simulation (What-If Analysis)
Preview SoD impact before assigning roles:

1. Select a user
2. Click **Simulate** > select one or more roles to test
3. DFSecure shows which SoD rules would be triggered against the user's existing roles
4. Review conflicts before proceeding with the actual assignment

---

## 10. Continuous Monitoring

DFSecure continuously monitors Oracle Fusion for unauthorized changes:

### How It Works
- A Celery Beat task runs every 30 minutes (configurable) per connection
- Compares current Oracle Fusion state against a Redis hash of the previous state
- Detects 6 event types: ROLE_ADDED, ROLE_REMOVED, USER_CREATED, USER_SUSPENDED, USER_REACTIVATED, DATA_ACCESS_CHANGED

### Authorized vs Unauthorized
- Changes made through DFSecure are classified as **authorized**
- Changes made outside DFSecure (directly in Oracle, by other tools) are classified as **unauthorized**
- Unauthorized changes trigger monitoring alert notifications

### Viewing Events
- Go to the **Monitoring** section in the Scans tab
- Filter by connection, event type, classification (authorized/unauthorized), date range
- Each event shows: user, change details, timestamp, classification, source

### Configuration
- Enable/disable per connection via **Settings** > connection toggle
- Set monitoring interval in environment variables (`MONITORING_INTERVAL_MINUTES`)

---

## 11. ESS Jobs

Submit and monitor Oracle Fusion Enterprise Scheduler Service (ESS) jobs:

- **Import User and Role Application Security Data**
- **Send Pending LDAP Requests**
- **Retrieve Latest LDAP Changes**

Each job shows status (SUBMITTED > RUNNING > COMPLETED/FAILED), with auto-polling.

---

## 12. Approvals

### Pending Approvals
View and act on pending approval requests created by Railguard:

- **Pending**: Requests awaiting your action
- **Approve/Reject**: Click to approve or reject with comments
- **SoD Conflicts**: If the request has SoD conflicts, they are shown with details and override justification

### Multi-Stage Approvals
For connections with multi-stage approval routing configured:

1. Requests flow through ordered approver stages (e.g., Manager > Security Admin > CISO)
2. Each stage approver sees the request with previous stage decisions
3. Approval advances to the next stage; rejection stops the flow
4. Current stage and total stages are shown on each request

### Approval History
All past approval decisions are visible in the **History** section.

---

## 13. SoD Remediation

When SoD violations are detected, DFSecure provides a structured remediation workflow:

### Remediation Actions
| Action | Description |
|--------|-------------|
| **REMOVE_ROLE_A** | Remove the first conflicting role |
| **REMOVE_ROLE_B** | Remove the second conflicting role |
| **REASSIGN** | Reassign one of the conflicting roles to a different user |
| **ADD_CONTROL** | Apply a mitigating control and accept the risk |
| **ACCEPT_RISK** | Accept the risk with justification and approver sign-off |
| **DEFER** | Defer remediation with a deadline |

### Mitigating Controls
10 built-in mitigating controls are seeded (e.g., "Periodic management review of AP transactions"):

- Each control has a SOX control ID, description, owner, and review date
- Select a control when choosing the ADD_CONTROL remediation action
- Controls suppress the violation alert while active
- Custom controls can be created

### Remediation Dialog
1. Click a SoD violation in the scan results
2. Select a remediation action
3. For ADD_CONTROL: select a mitigating control from the register
4. For ACCEPT_RISK: provide justification (mandatory)
5. Set a deadline and assign-to person
6. Submit — the remediation is tracked and audited

---

## 14. Notifications

DFSecure delivers notifications through two channels:

### Email Notifications
- Sent via SMTP (configurable in Settings)
- HTML-formatted templates
- Async delivery via Celery (batched every 60 seconds)

### In-App Notifications
- Real-time via Server-Sent Events (SSE)
- Bell icon with unread count badge in the sidebar
- Toast notifications (auto-dismiss after 5 seconds)
- Click to navigate to the relevant item

### Notification Types

| Type | Trigger |
|------|---------|
| **APPROVAL_PENDING** | New approval request assigned to you |
| **APPROVAL_DECIDED** | Your request was approved or rejected |
| **EXPIRY_WARNING** | A role assignment is expiring within 7 days |
| **SOD_VIOLATION** | New SoD violation detected |
| **SCAN_COMPLETE** | Compliance scan finished |
| **MONITORING_ALERT** | Unauthorized change detected |
| **ASSIGNMENT_EXPIRED** | A role assignment has been auto-revoked |
| **LEAVER_DETECTED** | An Oracle account was suspended (leaver) |

### Notification Preferences
Each user can configure preferences per notification type:
- Toggle email on/off
- Toggle in-app on/off
- Access via the notification settings panel (bell icon > gear icon)

---

## 15. Compliance & Governance

### 15.1 Compliance Tags
Tag resources against regulatory frameworks:

- **SOX ITGCs**: Map SoD rules and scan results to SOX control objectives
- **GDPR**: Tag data access policies for GDPR compliance
- **ISO 27001**: Tag security controls for ISO certification evidence

Tags are polymorphic — they can be attached to SoD rules, scan results, role assignments, or any DFSecure resource.

To manage tags: **Settings** > **Compliance Tags** section.

### 15.2 Dormant Role Detection
DFSecure automatically detects unused role assignments:

- Daily Celery task (04:00 UTC) flags assignments unused for 90+ days (configurable)
- Dormant assignments show a **Dormant** badge in the Assignments tab
- Use last-login correlation as a dormancy proxy
- Review dormant roles during access review campaigns
- Auto-deprovision dormant roles if policy is configured

### 15.3 DFNexus Governance Bridge
Security events automatically create issues in DFNexus (DataForgeAI's Issues & Decisions module):

| Security Event | DFNexus Issue Type |
|---|---|
| Approval request created | Security issue (source: integration) |
| SoD violation detected | Security issue (source: auto_validation) |
| Monitoring alert (unauthorized) | Security issue (source: monitoring) |
| Leaver detected | Critical security issue |

Toggle per connection: **Settings** > connection > **Create Governance Issues** (enabled by default).

---

## 16. Analytics Dashboard

The Analytics tab provides 5 trend charts powered by Recharts:

| Chart | Description |
|-------|-------------|
| **Compliance Rate Trend** | Compliance percentage over time across scans |
| **SoD Violation Trends** | New vs resolved violations over time |
| **User Behavior Analysis** | Login frequency, role usage patterns, anomalies |
| **Role Usage Distribution** | Most/least assigned roles, over-provisioning indicators |
| **Dormancy Analysis** | Dormant assignment counts over time, cleanup velocity |

- Filter by connection, date range, and user group
- Export charts as PDF

---

## 17. AI Risk Scoring

DFSecure integrates with the DataForgeAI AI Gateway for intelligent risk assessment:

### How It Works
1. Go to **AI Risk** panel
2. Select a connection
3. Click **Run Risk Analysis** — a Celery background task analyzes users
4. Each user receives a risk score (0–100) based on:
   - Number and severity of SoD violations
   - Role assignment count and sensitivity
   - Dormant role assignments
   - Recent role changes
   - Compliance scan history
5. AI provides text recommendations for high-risk users

### Batch Analysis
- Run risk analysis across all users on a connection
- Results are cached and can be re-run periodically
- Use risk scores to prioritize access reviews

---

## 18. Elevated / Firefighter Access

For cutover teams and emergency scenarios, DFSecure supports time-limited superuser roles:

### Creating an Elevated Access Session
1. Go to the **Elevated Access** panel
2. Select a user and connection
3. Choose the elevated role(s) to grant
4. Set the **duration** (default: 4 hours, maximum configurable)
5. Provide **justification** (mandatory)
6. Submit — goes through Railguard approval

### Session Lifecycle
- **Active**: User has elevated access, timer is running
- **Expired**: Duration exceeded, roles automatically revoked
- **Terminated**: Manually ended by admin before expiry

### Audit
- Full audit trail of elevated access sessions
- Start time, end time, duration, actions taken (logged)
- Reported separately in compliance scans

---

## 19. ITSM Integration

DFSecure integrates with IT Service Management platforms:

### Supported Platforms
| Platform | Features |
|----------|----------|
| **ServiceNow** | Create incidents/requests on approval creation; sync decisions back |
| **Jira** | Create tickets for approvals, scan failures, bulk operations |
| **Azure DevOps** | Create work items for security events |

### Configuration
1. Go to **Settings** > **ITSM Configuration**
2. Select platform type
3. Enter connection details (URL, credentials, project/queue)
4. Map DFSecure events to ITSM ticket types
5. Test connection

### Automatic Ticket Creation
When enabled, ITSM tickets are automatically created for:
- New approval requests
- SoD violations
- Monitoring alerts (unauthorized changes)
- Leaver detection events

Ticket links are displayed on the corresponding DFSecure item.

---

## 20. Webhooks

DFSecure can send event notifications to external systems via webhooks:

### Configuration
1. Go to **Settings** > **Webhooks**
2. Click **Add Webhook**
3. Enter the target URL and select event types
4. DFSecure signs payloads with HMAC-SHA256 (secret provided on creation)

### Supported Events (10 types)
- `approval.pending`, `approval.decided`
- `sod.violation.detected`, `sod.violation.remediated`
- `monitoring.alert`
- `scan.completed`
- `assignment.created`, `assignment.expired`
- `leaver.detected`
- `elevated_access.started`

### Payload Format
JSON payload with event type, timestamp, resource details, and HMAC signature in the `X-DFSecure-Signature` header.

---

## 21. Oracle EBS Import

For organizations migrating from Oracle EBS to Fusion, DFSecure imports legacy user and role data:

### Import Process
1. Go to the **EBS Import** panel
2. Upload EBS user/role extract (CSV or connect to EBS database)
3. DFSecure maps EBS tables: `PER_ALL_PEOPLE_F`, `FND_USER`, `WF_LOCAL_ROLES`
4. 30 seeded EBS-to-Fusion role mappings are applied automatically
5. Review suggested Fusion role assignments

### AI-Suggested Mappings
- For unmapped EBS roles, click **AI Suggest** to get Claude-powered role mapping recommendations
- AI considers role name similarity, responsibility overlap, and module context
- Review and accept/reject suggestions before applying

### Baseline Report
After import, generate a **Migration Baseline Report** showing:
- All EBS users and their current responsibilities
- Suggested Fusion role mappings (auto + AI-suggested)
- Unmapped roles requiring manual review

---

## 22. Audit Trail

Read-only, immutable log of all DFSecure operations:

- Filter by action, user, connection, date range
- Every role assignment, scan, bulk operation, approval decision, remediation action, and configuration change is logged
- IP addresses are captured for compliance
- Export audit trail as CSV or XLSX

---

## 23. Settings

### 23.1 Railguard Policies
Configure per-connection, per-operation-type policies:

| Policy | Behavior |
|--------|----------|
| AUTO_APPROVE | Execute immediately (with optional rate limit) |
| REQUIRE_APPROVAL | Queue for single approver |
| REQUIRE_DUAL_APPROVAL | Require two approvers |
| BLOCKED | Reject all requests |

Additional Railguard settings:
- **SoD Enforcement Mode**: OFF / WARN / BLOCK (per policy)
- **Multi-Stage Routing**: Configure ordered approver chains (e.g., Manager > Security Admin > CISO)
- **Create Governance Issues**: Toggle auto-creation of DFNexus issues

### 23.2 Connections
Manage Oracle Fusion connection configurations (see Section 3).

### 23.3 Notification Preferences
Configure SMTP settings and per-user notification preferences (see Section 14).

### 23.4 Compliance Tags
Manage regulatory framework tags (SOX, GDPR, ISO 27001) for tagging resources.

### 23.5 Monitoring Settings
- Enable/disable continuous monitoring per connection
- Set monitoring interval (default: 30 minutes)
- Configure dormant detection threshold (default: 90 days)

### 23.6 ITSM Configuration
Configure ServiceNow, Jira, or Azure DevOps integration (see Section 19).

### 23.7 Webhooks
Manage webhook endpoints and event subscriptions (see Section 20).

### 23.8 Elevated Access
Configure default elevated access duration and maximum allowed duration.

---

## Appendix A: Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| `Ctrl+K` | Open command palette |
| `Ctrl+S` | Run compliance scan (on Scans tab) |
| `Ctrl+R` | Refresh current data |

## Appendix B: Role Profile Reference

| Profile | Modules | Roles Included |
|---------|---------|----------------|
| AP Specialist | Payables | AP Invoice Entry, AP Payment Processing |
| AR Specialist | Receivables | AR Invoice Entry, AR Receipt Processing |
| GL Accountant | General Ledger | GL Journal Entry, GL Period Close |
| PO Buyer | Procurement | PO Creation, PO Approval |
| INV Manager | Inventory | INV Transactions, INV Count |
| FA Accountant | Fixed Assets | FA Addition, FA Depreciation |
| CM Specialist | Cash Management | CM Bank Statements, CM Reconciliation |
| HCM Admin | Human Capital | HCM Employee Maintenance |
| Project Accountant | Projects | Project Expenditures, Project Billing |
| Tax Specialist | Tax | Tax Configuration, Tax Reporting |
| Conversion Lead | All | Full conversion access profile |
| Test Lead | All | Test environment access profile |
| Support Analyst | All | Read-only support access |

## Appendix C: Seeded SoD Rules

| Rule | Role A | Role B | Severity | Rationale |
|------|--------|--------|----------|-----------|
| 1 | AP Invoice Entry | AP Payment Processing | HIGH | Prevents fraud: same person creating and paying invoices |
| 2 | PO Creation | PO Approval | HIGH | Prevents unauthorized procurement |
| 3 | AR Invoice Entry | AR Receipt Processing | MEDIUM | Separates billing from cash collection |
| 4 | GL Journal Entry | GL Period Close | MEDIUM | Prevents manipulation of period-end financials |
| 5 | AP Invoice Entry | Supplier Maintenance | HIGH | Prevents fictitious supplier/invoice schemes |
| 6 | PO Creation | Supplier Maintenance | HIGH | Prevents vendor setup for self-dealing |
| 7 | FA Addition | FA Depreciation | MEDIUM | Separates asset creation from valuation |
| 8 | INV Transactions | INV Count | MEDIUM | Separates physical count from adjustments |
| 9 | AP Payment Processing | Bank Reconciliation | HIGH | Prevents concealment of unauthorized payments |
| 10 | GL Journal Entry | AR Receipt Processing | MEDIUM | Separates revenue recognition from cash handling |
