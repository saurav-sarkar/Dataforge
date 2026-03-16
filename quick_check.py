"""
Quick Import Check - Tests all critical imports
Run this from the df-DASM directory: python quick_check.py
"""

print("DataForge AI - Quick Import Check")
print("=" * 80)

errors = []

# Test 1: Models
print("\n[1/7] Testing Models...")
try:
    from src.models import (
        Issue, IssueComment, IssueHistory,
        Decision, DecisionComment, DecisionHistory,
        Ruleset, RulesetRule, SignOff, AuditLog,
        IssueType, IssueSource, DecisionType, CommentType
    )
    print("✓ All models imported successfully")
except Exception as e:
    print(f"✗ Model import failed: {e}")
    errors.append(("Models", str(e)))

# Test 2: Schemas
print("\n[2/7] Testing Schemas...")
try:
    from schemas import (
        IssueCreate, IssueResponse, IssueStatistics,
        DecisionCreate, DecisionResponse,
        CommentCreate, HistoryResponse,
        AffectedData, BulkStatusUpdate
    )
    print("✓ All schemas imported successfully")
except Exception as e:
    print(f"✗ Schema import failed: {e}")
    errors.append(("Schemas", str(e)))

# Test 3: Services
print("\n[3/7] Testing Services...")
try:
    from services import (
        IssueService, DecisionService,
        ProjectService, WaveService,
        RuleService, DatasetService
    )
    print("✓ All services imported successfully")
except Exception as e:
    print(f"✗ Service import failed: {e}")
    errors.append(("Services", str(e)))

# Test 4: Endpoints
print("\n[4/7] Testing Endpoints...")
try:
    from api.v1.endpoints import (
        issues, decisions,
        rule_executions, project_rules,
        projects, waves
    )
    print("✓ All endpoints imported successfully")
except Exception as e:
    print(f"✗ Endpoint import failed: {e}")
    errors.append(("Endpoints", str(e)))

# Test 5: API Router
print("\n[5/7] Testing API Router...")
try:
    from api.v1 import api_router
    print("✓ API router imported successfully")
except Exception as e:
    print(f"✗ API router import failed: {e}")
    errors.append(("API Router", str(e)))

# Test 6: API Package
print("\n[6/7] Testing API Package...")
try:
    from api import api_router, get_db, get_current_user
    print("✓ API package imported successfully")
except Exception as e:
    print(f"✗ API package import failed: {e}")
    errors.append(("API Package", str(e)))

# Test 7: Core & Workers
print("\n[7/7] Testing Core & Workers...")
try:
    from src.core import get_platform_db, db_config
    from src.workers import celery_app
    print("✓ Core & Workers imported successfully")
except Exception as e:
    print(f"✗ Core/Workers import failed: {e}")
    errors.append(("Core/Workers", str(e)))

# Summary
print("\n" + "=" * 80)
if not errors:
    print("✓✓✓ ALL IMPORTS SUCCESSFUL! ✓✓✓")
    print("\nYour installation is ready!")
    print("\nNext steps:")
    print("  1. alembic revision --autogenerate -m 'add_enhanced_governance'")
    print("  2. alembic upgrade head")
    print("  3. uvicorn main:app --reload")
else:
    print(f"✗✗✗ FOUND {len(errors)} ERROR(S) ✗✗✗")
    print("\nErrors:")
    for component, error in errors:
        print(f"\n  {component}:")
        print(f"    {error}")
    print("\nPlease fix the errors and run again.")
