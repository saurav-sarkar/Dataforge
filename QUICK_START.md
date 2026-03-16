# 🚀 DataForge AI DASM - QUICK START GUIDE

## ✅ What You Just Got

A complete, production-ready database foundation for your DASM module:

- **23 database tables** with full SQLAlchemy models
- **Dual database architecture** (Platform + Client Data)
- **Alembic migrations** ready to deploy
- **Comprehensive documentation**
- **Migration helper scripts**

---

## 📦 Installation (5 Minutes)

### Step 1: Copy Files to Your Project

Extract the downloaded `df-DASM` folder to:
```
C:\MyWorkspace\DataForgeAI\dataforgeAI-repos\df-DASM\
```

### Step 2: Install Dependencies

```bash
cd C:\MyWorkspace\DataForgeAI\dataforgeAI-repos\df-DASM
source _python-env/Scripts/activate  # Windows
# or: source _python-env/bin/activate  # Linux/Mac

pip install -r requirements.txt
```

### Step 3: Create Databases (PostgreSQL)

```sql
-- Connect to PostgreSQL
psql -U postgres

-- Create both databases
CREATE DATABASE dataforge_platform;
CREATE DATABASE dataforge_client_data;

-- Exit
\q
```

### Step 4: Configure Database URLs

Option A: Edit `alembic.ini`:
```ini
sqlalchemy.url = postgresql://postgres:postgres@localhost:5432/dataforge_platform
client_data_sqlalchemy.url = postgresql://postgres:postgres@localhost:5432/dataforge_client_data
```

Option B: Set environment variables:
```bash
export PLATFORM_DATABASE_URL="postgresql://postgres:yourpassword@localhost:5432/dataforge_platform"
export CLIENT_DATA_DATABASE_URL="postgresql://postgres:yourpassword@localhost:5432/dataforge_client_data"
```

### Step 5: Run Migrations

```bash
# Make script executable (Linux/Mac)
chmod +x scripts/migrate.sh

# Run migrations on both databases
./scripts/migrate.sh upgrade head

# Or on Windows PowerShell:
alembic -x db=platform upgrade head
alembic -x db=client_data upgrade head
```

### Step 6: Verify Setup

```python
# Test in Python
python -c "from src.models import Project, Dataset, VersionRow; print('✅ Success!')"
```

---

## 🎯 Next Steps

### 1. Explore the Models

```python
from src.models import (
    # Core hierarchy
    Project, Wave, Batch, File,
    
    # Dataset management
    Dataset, DatasetVersion, VersionColumn,
    
    # Transforms
    TransformSet, TransformOperation,
    
    # Customer data
    VersionRow, CellOverride,
    
    # Governance
    Issue, Decision, Ruleset
)
```

### 2. Start Building API Endpoints

Create `src/api/projects.py`:
```python
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from src.core.database import get_platform_db
from src.models import Project

router = APIRouter(prefix="/projects", tags=["projects"])

@router.get("/")
def list_projects(db: Session = Depends(get_platform_db)):
    return db.query(Project).all()

@router.post("/")
def create_project(project_data: dict, db: Session = Depends(get_platform_db)):
    project = Project(**project_data)
    db.add(project)
    db.commit()
    return project
```

### 3. Create Your First Project

```python
from src.models import Project
from src.core.database import get_platform_db

with next(get_platform_db()) as db:
    project = Project(
        project_code="PROJ-2025-001",
        project_name="ERP Migration 2025",
        client_name="Acme Corp",
        target_system="Oracle Fusion"
    )
    db.add(project)
    db.commit()
    print(f"✅ Created project: {project.id}")
```

---

## 📁 File Structure

```
df-DASM/
├── src/
│   ├── models/                     # ✅ Complete SQLAlchemy models
│   │   ├── base.py                 # Base classes and mixins
│   │   ├── platform_models.py      # Projects, Waves, Batches
│   │   ├── dataset_models.py       # Datasets, Versions, Columns
│   │   ├── transform_models.py     # Transforms, Operations
│   │   ├── client_data_models.py   # Rows, Overrides, Anomalies
│   │   └── governance_models.py    # Issues, Decisions, Rules
│   │
│   ├── core/
│   │   └── database.py             # ✅ Dual database configuration
│   │
│   ├── api/                        # 🔜 Your FastAPI routes go here
│   └── workers/                    # 🔜 Your Celery workers go here
│
├── migrations/                     # ✅ Alembic migrations
│   ├── env.py                      # Dual-database migration environment
│   ├── README.md                   # Migration documentation
│   └── versions/
│       └── *_initial_schema.py     # Initial migration
│
├── scripts/
│   └── migrate.sh                  # ✅ Migration helper script
│
├── alembic.ini                     # ✅ Alembic configuration
├── requirements.txt                # ✅ Python dependencies
├── README_DATABASE_SETUP.md        # 📖 Full documentation
└── QUICK_START.md                  # 📖 This file
```

---

## 🔑 Key Commands

### Migration Management

```bash
# Upgrade both databases
./scripts/migrate.sh upgrade head

# Check current version
./scripts/migrate.sh current

# View migration history
./scripts/migrate.sh history

# Platform database only
alembic -x db=platform upgrade head

# Client data database only
alembic -x db=client_data upgrade head

# Create new migration (after model changes)
alembic revision --autogenerate -m "add new field"
```

### Testing Models

```python
# Quick test script
python -c "
from src.models import Project, Dataset, VersionRow
from src.core.database import db_config

print('Platform DB tables:', len([t for t in db_config.platform_engine.table_names()]))
print('Client DB tables:', len([t for t in db_config.client_data_engine.table_names()]))
"
```

---

## 💡 Common Tasks

### Create a Complete Dataset Workflow

```python
from src.models import Project, Wave, Batch, Dataset, DatasetVersion
from src.core.database import get_platform_db

with next(get_platform_db()) as db:
    # 1. Create project
    project = Project(
        project_code="PROJ-2025-001",
        project_name="ERP Migration"
    )
    db.add(project)
    db.flush()
    
    # 2. Create wave
    wave = Wave(
        project_id=project.id,
        wave_code="WAVE-01",
        wave_name="Initial Load",
        wave_number=1
    )
    db.add(wave)
    db.flush()
    
    # 3. Create batch
    batch = Batch(
        project_id=project.id,
        wave_id=wave.id,
        batch_name="Vendor Data Extract"
    )
    db.add(batch)
    db.flush()
    
    # 4. Create dataset
    dataset = Dataset(
        project_id=project.id,
        dataset_code="VENDORS",
        dataset_name="Vendor Master Data"
    )
    db.add(dataset)
    
    db.commit()
    print(f"✅ Created complete hierarchy!")
```

### Add Rows to a Dataset Version

```python
from src.models import VersionRow
from src.core.database import get_client_data_db

with next(get_client_data_db()) as db:
    row = VersionRow(
        version_id=version_id,
        row_number=1,
        row_data={
            "vendor_name": "Acme Corp",
            "vendor_id": "V001",
            "address": "123 Main St",
            "city": "San Francisco",
            "state": "CA"
        }
    )
    db.add(row)
    db.commit()
    print(f"✅ Added row {row.id}")
```

---

## 🆘 Troubleshooting

### "Module not found" errors
```bash
# Make sure you're in the project root
cd C:\MyWorkspace\DataForgeAI\dataforgeAI-repos\df-DASM

# Activate virtual environment
source _python-env/Scripts/activate
```

### Database connection errors
```bash
# Check PostgreSQL is running
# Windows: Check Services
# Linux: sudo systemctl status postgresql

# Verify databases exist
psql -U postgres -l | grep dataforge
```

### Migration fails
```bash
# Check current state
alembic -x db=platform current
alembic -x db=client_data current

# If needed, stamp as current without running
alembic -x db=platform stamp head
alembic -x db=client_data stamp head
```

---

## 📖 Documentation Files

- **QUICK_START.md** (this file) - Get started in 5 minutes
- **README_DATABASE_SETUP.md** - Complete documentation
- **migrations/README.md** - Migration guide
- **requirements.txt** - Python dependencies

---

## ✨ What's Included

### ✅ Complete Schema (23 Tables)

**Platform DB (19 tables):**
- Projects, Waves, Batches, Files
- Datasets, Versions, Columns, Tags
- TransformSets, Operations, Templates
- ReadinessChecks
- Issues, Decisions, Rulesets, Rules
- SignOffs, AuditLogs

**Client Data DB (4 tables):**
- VersionRows (JSONB data)
- CellOverrides
- RowAnomalies
- ColumnProfiles

### ✅ Features

- Dual database architecture for data isolation
- Version immutability with lineage tracking
- JSONB storage for flexible schema
- Comprehensive indexing for performance
- Governance and audit built-in
- Type-safe SQLAlchemy models
- FastAPI-ready dependency injection

---

## 🚀 You're Ready to Build!

Database foundation: ✅ **Complete**  
Models: ✅ **Complete**  
Migrations: ✅ **Complete**  
Documentation: ✅ **Complete**

**Next phase:** Build your FastAPI endpoints and Celery workers!

---

**Need help?** Check `README_DATABASE_SETUP.md` for detailed documentation.

**Happy coding!** 🎉
