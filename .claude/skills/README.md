# DataForge AI — Claude Code Skills

## 7 Custom Skills for Your Project

| # | Skill | What It Does | Auto-Triggers On |
|---|-------|-------------|-----------------|
| 1 | **fastapi-crud** | Generates full Model → Schema → Service → Endpoint stack | "create endpoint", "add API", "new resource", "build CRUD" |
| 2 | **alembic-migration** | Creates database migrations with proper patterns | "create migration", "add column", "new table", "schema update" |
| 3 | **docker-ops** | Docker Compose operations, debugging, service management | "docker", "container", "start services", "check logs" |
| 4 | **react-page** | Creates React/TypeScript pages with hooks and API wiring | "create page", "build UI", "frontend component", "React" |
| 5 | **pytest-testing** | Writes unit/integration/e2e tests with proper fixtures | "write test", "add test", "unit test" |
| 6 | **debug-logs** | Systematic debugging: logs, common errors, resolution | "error", "not working", "debug", "fix", "500 error" |
| 7 | **dataforge-hierarchy** | Entity hierarchy knowledge: Project→Wave→OpCo→Entity→Batch | "wave", "opco", "entity assignment", "hierarchy", "batch" |

## Installation

### Option A: Project-Level Skills (shared with team via git)
```powershell
# From your project root: C:\MyWorkspace\DataForgeAI\dataforgeAI-repos\df-DASM\
mkdir -p .claude\skills

# Copy each skill folder into .claude\skills\
# After downloading from Claude, copy the claude-code-skills contents:
Copy-Item -Recurse claude-code-skills\* .claude\skills\

# Your structure should look like:
# df-DASM\.claude\skills\fastapi-crud\SKILL.md
# df-DASM\.claude\skills\alembic-migration\SKILL.md
# df-DASM\.claude\skills\docker-ops\SKILL.md
# ... etc

# Commit to git so your team gets them too
git add .claude/skills/
git commit -m "Add Claude Code skills for DataForge AI development"
```

### Option B: Personal Skills (available across all your projects)
```powershell
# Copy to your home directory
mkdir -p $HOME\.claude\skills
Copy-Item -Recurse claude-code-skills\* $HOME\.claude\skills\
```

## Verify Installation
After installing, start Claude Code and ask:
```
What Skills are available?
```
Claude should list all 7 skills.

## How Skills Work
- **You don't need to invoke them manually** — Claude auto-detects when they're relevant
- Each skill uses ~100 tokens for metadata scanning (very lightweight)
- Full skill content only loads when Claude decides it's relevant (~4-7K tokens each)
- Skills compose together: asking "create a new wave assignment endpoint with tests" would trigger fastapi-crud + pytest-testing + dataforge-hierarchy

## Usage Examples

### "Create the wave_opco_assignments endpoint"
→ Triggers: `fastapi-crud` + `dataforge-hierarchy`
→ Claude creates model, schema, service, endpoint following your patterns

### "The API is returning 500 on /projects/"
→ Triggers: `debug-logs` + `docker-ops`
→ Claude checks logs, identifies the error, suggests fix

### "Add entity_type_id column to the batches table"
→ Triggers: `alembic-migration` + `dataforge-hierarchy`
→ Claude creates proper migration with FK, index, nullable for backward compat

### "Build the FilesPage with drag-and-drop upload"
→ Triggers: `react-page`
→ Claude creates the page component with API wiring and upload handler

### "Write tests for the wave entity assignment service"
→ Triggers: `pytest-testing` + `dataforge-hierarchy`
→ Claude creates async tests with proper fixtures and assertions
