# 🚀 DEPLOYMENT WORKFLOW - DataForge AI DASM Database Setup

## 📍 Staging & Deployment Strategy

### Staging Location (Download Here)
```
C:\MyWorkspace\DataForgeAI\dataforgeAI-staging\2\
```

### Final Destination (Copy Here)
```
C:\MyWorkspace\DataForgeAI\dataforgeAI-repos\df-DASM\
```

---

## 📦 STEP 1: Download Files

Download **18 files** (listed in FILE_MANIFEST.md) to your staging folder:

```
C:\MyWorkspace\DataForgeAI\dataforgeAI-staging\2\
├── QUICK_START.md
├── README_DATABASE_SETUP.md
├── FILE_MANIFEST.md
├── DEPLOY.ps1                          ← Automated deployment script
├── requirements.txt
├── alembic.ini
├── src\
│   ├── models\
│   │   ├── __init__.py
│   │   ├── base.py
│   │   ├── platform_models.py
│   │   ├── dataset_models.py
│   │   ├── transform_models.py
│   │   ├── client_data_models.py
│   │   └── governance_models.py
│   └── core\
│       └── database.py
├── migrations\
│   ├── env.py
│   ├── README.md
│   └── versions\
│       └── 20251225_1230-*_initial_schema.py
└── scripts\
    └── migrate.sh
```

---

## ⚙️ STEP 2: Deploy Files (2 Options)

### **Option A: Automated Deployment (Recommended)**

1. Open PowerShell as Administrator
2. Navigate to staging:
   ```powershell
   cd C:\MyWorkspace\DataForgeAI\dataforgeAI-staging\2
   ```
3. Run deployment script:
   ```powershell
   .\DEPLOY.ps1
   ```
4. The script will:
   - ✅ Create all required directories
   - ✅ Copy all 17 files to destination
   - ✅ Report success/failures
   - ✅ Show next steps

### **Option B: Manual Copy**

Use the PowerShell commands in FILE_MANIFEST.md:

```powershell
$STAGING = "C:\MyWorkspace\DataForgeAI\dataforgeAI-staging\2"
$DEST = "C:\MyWorkspace\DataForgeAI\dataforgeAI-repos\df-DASM"

# Create directories
New-Item -ItemType Directory -Force -Path "$DEST\src\models"
New-Item -ItemType Directory -Force -Path "$DEST\src\core"
New-Item -ItemType Directory -Force -Path "$DEST\migrations\versions"
New-Item -ItemType Directory -Force -Path "$DEST\scripts"

# Copy files
Copy-Item "$STAGING\*.md" "$DEST\"
Copy-Item "$STAGING\*.txt" "$DEST\"
Copy-Item "$STAGING\*.ini" "$DEST\"
Copy-Item "$STAGING\src\models\*" "$DEST\src\models\"
Copy-Item "$STAGING\src\core\*" "$DEST\src\core\"
Copy-Item "$STAGING\migrations\*" "$DEST\migrations\" -Recurse
Copy-Item "$STAGING\scripts\*" "$DEST\scripts\"
```

---

## 🔧 STEP 3: Configure Database Connection

Navigate to your project:
```powershell
cd C:\MyWorkspace\DataForgeAI\dataforgeAI-repos\df-DASM
```

### Edit `alembic.ini` (Lines 15-19)

**Before:**
```ini
sqlalchemy.url = postgresql://postgres:postgres@localhost:5432/dataforge_platform
client_data_sqlalchemy.url = postgresql://postgres:postgres@localhost:5432/dataforge_client_data
```

**After (with your password):**
```ini
sqlalchemy.url = postgresql://postgres:YOUR_PASSWORD@localhost:5432/dataforge_platform
client_data_sqlalchemy.url = postgresql://postgres:YOUR_PASSWORD@localhost:5432/dataforge_client_data
```

---

## 📊 STEP 4: Create PostgreSQL Databases

Open PostgreSQL command line (psql):

```sql
-- Connect to PostgreSQL
psql -U postgres

-- Create both databases
CREATE DATABASE dataforge_platform;
CREATE DATABASE dataforge_client_data;

-- Verify
\l

-- Exit
\q
```

You should see both databases listed.

---

## 📦 STEP 5: Install Python Dependencies

Activate your Python environment:
```powershell
cd C:\MyWorkspace\DataForgeAI\dataforgeAI-repos\df-DASM
.\_python-env\Scripts\activate
```

Install dependencies:
```powershell
pip install -r requirements.txt
```

This installs:
- ✅ FastAPI, Uvicorn
- ✅ SQLAlchemy, Alembic
- ✅ PostgreSQL driver (psycopg2)
- ✅ Celery, Redis
- ✅ Pandas, OpenPyXL
- ✅ Testing tools (pytest)
- ✅ And more... (see requirements.txt)

---

## ✅ STEP 6: Verify Installation

Test that models import correctly:

```powershell
python -c "from src.models import Project, Dataset, VersionRow; print('✅ Models loaded successfully!')"
```

Expected output:
```
✅ Models loaded successfully!
```

Test database configuration:
```powershell
python -c "from src.models import Base; print(f'Found {len(Base.metadata.tables)} tables')"
```

Expected output:
```
Found 23 tables
```

---

## 🗄️ STEP 7: Run Database Migrations

Run migrations on **both databases**:

```powershell
# Platform database (metadata)
alembic -x db=platform upgrade head

# Client data database (customer data)
alembic -x db=client_data upgrade head
```

Expected output for each:
```
INFO  [alembic.runtime.migration] Context impl PostgresqlImpl.
INFO  [alembic.runtime.migration] Will assume transactional DDL.
INFO  [alembic.runtime.migration] Running upgrade  -> 4863f74ae4fd, Initial schema for DASM module
```

Verify migrations:
```powershell
# Check current version
alembic -x db=platform current
alembic -x db=client_data current
```

---

## 🎯 STEP 8: Test Database Connection

Create a test script `test_db.py`:

```python
from src.models import Project, Dataset, DatasetVersion
from src.core.database import get_platform_db

# Test platform database
with next(get_platform_db()) as db:
    # Create a test project
    project = Project(
        project_code="PROJ-2025-TEST",
        project_name="Test Project",
        client_name="Test Client"
    )
    db.add(project)
    db.commit()
    
    print(f"✅ Created project: {project.id}")
    
    # Query it back
    projects = db.query(Project).all()
    print(f"✅ Found {len(projects)} project(s)")
    
    # Clean up
    db.delete(project)
    db.commit()
    print("✅ Test completed successfully!")
```

Run it:
```powershell
python test_db.py
```

---

## 📋 STEP 9: Verify Complete Setup

Run this comprehensive check:

```python
# check_setup.py
from src.models import Base
from src.core.database import db_config

print("=" * 60)
print("DataForge AI DASM - Setup Verification")
print("=" * 60)

# Check models
print(f"\n✅ SQLAlchemy Models: {len(Base.metadata.tables)} tables")

# Check platform database
try:
    with db_config.platform_engine.connect() as conn:
        result = conn.execute("SELECT version()")
        print(f"✅ Platform DB: Connected")
except Exception as e:
    print(f"❌ Platform DB: {str(e)}")

# Check client data database
try:
    with db_config.client_data_engine.connect() as conn:
        result = conn.execute("SELECT version()")
        print(f"✅ Client Data DB: Connected")
except Exception as e:
    print(f"❌ Client Data DB: {str(e)}")

# List all tables
print(f"\n📊 Platform DB Tables ({len([t for t in Base.metadata.tables if t not in ['version_rows', 'cell_overrides', 'row_anomalies', 'column_profiles']])}):")
for table_name in sorted(Base.metadata.tables):
    if table_name not in ['version_rows', 'cell_overrides', 'row_anomalies', 'column_profiles']:
        print(f"  - {table_name}")

print(f"\n📊 Client Data DB Tables (4):")
for table_name in ['version_rows', 'cell_overrides', 'row_anomalies', 'column_profiles']:
    print(f"  - {table_name}")

print("\n" + "=" * 60)
print("✅ Setup verification complete!")
print("=" * 60)
```

---

## 🎉 SUCCESS! What's Next?

Your database foundation is now **complete and operational**! 

### Immediate Next Steps:

1. **Read Documentation**
   - `QUICK_START.md` - Quick reference
   - `README_DATABASE_SETUP.md` - Complete documentation
   - `migrations/README.md` - Migration guide

2. **Start Building APIs**
   Create `src/api/projects.py`:
   ```python
   from fastapi import APIRouter, Depends
   from src.core.database import get_platform_db
   from src.models import Project
   
   router = APIRouter(prefix="/projects", tags=["projects"])
   
   @router.get("/")
   def list_projects(db = Depends(get_platform_db)):
       return db.query(Project).all()
   ```

3. **Create Celery Workers**
   Implement transform workers in `src/workers/`

4. **Write Tests**
   Add tests in `tests/` using pytest

---

## 🔍 Troubleshooting

### Database Connection Issues

**Error:** "connection refused"
```powershell
# Check PostgreSQL service
Get-Service postgresql*

# If stopped, start it
Start-Service postgresql-x64-17
```

**Error:** "database does not exist"
```sql
-- Recreate databases
psql -U postgres
CREATE DATABASE dataforge_platform;
CREATE DATABASE dataforge_client_data;
```

### Import Errors

**Error:** "ModuleNotFoundError: No module named 'src'"
```powershell
# Make sure you're in project root
cd C:\MyWorkspace\DataForgeAI\dataforgeAI-repos\df-DASM

# Verify directory structure
ls src\models
```

### Migration Issues

**Error:** "Target database is not up to date"
```powershell
# Check current version
alembic -x db=platform current

# Stamp current state
alembic -x db=platform stamp head
alembic -x db=client_data stamp head
```

---

## 📞 Support & Resources

- **FILE_MANIFEST.md** - Complete file list with paths
- **DEPLOY.ps1** - Automated deployment script
- **QUICK_START.md** - 5-minute setup guide
- **README_DATABASE_SETUP.md** - Full documentation

---

## ✅ Deployment Checklist

Use this to track your progress:

- [ ] Step 1: Downloaded all 18 files to staging folder
- [ ] Step 2: Ran DEPLOY.ps1 (or manual copy)
- [ ] Step 3: Updated database URLs in alembic.ini
- [ ] Step 4: Created PostgreSQL databases
- [ ] Step 5: Installed Python dependencies
- [ ] Step 6: Verified model imports
- [ ] Step 7: Ran database migrations (both DBs)
- [ ] Step 8: Tested database connection
- [ ] Step 9: Ran setup verification script

---

**Ready to proceed?** Follow the steps above in order. Each step builds on the previous one.

**Questions?** Refer to the documentation files or raise an issue.

**Happy coding!** 🚀
