"""
DataForge AI - Enhanced Governance Installation Verification Script
Checks syntax, imports, and configuration for all updated files.
"""

import sys
import importlib
from pathlib import Path

# Color codes for output
GREEN = '\033[92m'
RED = '\033[91m'
YELLOW = '\033[93m'
BLUE = '\033[94m'
RESET = '\033[0m'

def print_header(text):
    print(f"\n{BLUE}{'=' * 80}{RESET}")
    print(f"{BLUE}{text}{RESET}")
    print(f"{BLUE}{'=' * 80}{RESET}\n")

def print_success(text):
    print(f"{GREEN}✓ {text}{RESET}")

def print_error(text):
    print(f"{RED}✗ {text}{RESET}")

def print_warning(text):
    print(f"{YELLOW}⚠ {text}{RESET}")

def test_syntax(file_path):
    """Test if a Python file has valid syntax."""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            compile(f.read(), file_path, 'exec')
        return True, None
    except SyntaxError as e:
        return False, f"Line {e.lineno}: {e.msg}"
    except Exception as e:
        return False, str(e)

def test_import(module_name, items=None):
    """Test if a module and its items can be imported."""
    try:
        module = importlib.import_module(module_name)
        
        if items:
            for item in items:
                if not hasattr(module, item):
                    return False, f"Module '{module_name}' has no attribute '{item}'"
        
        return True, None
    except ImportError as e:
        return False, str(e)
    except Exception as e:
        return False, str(e)

def main():
    print_header("DataForge AI - Enhanced Governance Verification")
    
    errors = []
    warnings = []
    
    # ========================================================================
    # Phase 1: Syntax Check
    # ========================================================================
    print_header("[1/5] Checking Python Syntax")
    
    files_to_check = [
        "schemas/__init__.py",
        "services/__init__.py",
        "api/v1/endpoints/__init__.py",
        "api/v1/router.py",
        "api/v1/__init__.py",
        "api/__init__.py",
        "src/core/__init__.py",
        "src/workers/__init__.py",
        "src/models/governance_models.py",
        "src/models/__init__.py",
    ]
    
    for file_path in files_to_check:
        if not Path(file_path).exists():
            print_error(f"{file_path} - FILE NOT FOUND")
            errors.append(f"Missing file: {file_path}")
            continue
            
        success, error = test_syntax(file_path)
        if success:
            print_success(f"{file_path}")
        else:
            print_error(f"{file_path} - {error}")
            errors.append(f"Syntax error in {file_path}: {error}")
    
    # ========================================================================
    # Phase 2: Model Imports
    # ========================================================================
    print_header("[2/5] Checking Model Imports")
    
    model_tests = [
        ("src.models", ["Issue", "IssueComment", "IssueHistory"]),
        ("src.models", ["Decision", "DecisionComment", "DecisionHistory"]),
        ("src.models", ["Ruleset", "RulesetRule", "SignOff", "AuditLog"]),
        ("src.models", ["IssueType", "IssueSource", "IssueStatus", "IssueSeverity"]),
        ("src.models", ["DecisionType", "DecisionStatus", "DecisionImpact"]),
        ("src.models", ["CommentType"]),
    ]
    
    for module, items in model_tests:
        success, error = test_import(module, items)
        if success:
            print_success(f"{module}: {', '.join(items)}")
        else:
            print_error(f"{module}: {error}")
            errors.append(f"Model import error: {error}")
    
    # ========================================================================
    # Phase 3: Schema Imports
    # ========================================================================
    print_header("[3/5] Checking Schema Imports")
    
    schema_tests = [
        ("schemas", ["IssueCreate", "IssueUpdate", "IssueResponse"]),
        ("schemas", ["DecisionCreate", "DecisionUpdate", "DecisionResponse"]),
        ("schemas", ["CommentCreate", "CommentResponse"]),
        ("schemas", ["HistoryResponse"]),
        ("schemas", ["AffectedData", "AffectedRow", "AffectedCell"]),
        ("schemas", ["BulkStatusUpdate", "BulkAssignment"]),
    ]
    
    for module, items in schema_tests:
        success, error = test_import(module, items)
        if success:
            print_success(f"{module}: {', '.join(items)}")
        else:
            print_error(f"{module}: {error}")
            errors.append(f"Schema import error: {error}")
    
    # ========================================================================
    # Phase 4: Service Imports
    # ========================================================================
    print_header("[4/5] Checking Service Imports")
    
    service_tests = [
        ("services", ["IssueService", "DecisionService"]),
        ("services", ["ProjectService", "WaveService", "BatchService"]),
        ("services", ["DatasetService", "FileService"]),
        ("services", ["RuleService", "RuleExecutionService"]),
    ]
    
    for module, items in service_tests:
        success, error = test_import(module, items)
        if success:
            print_success(f"{module}: {', '.join(items)}")
        else:
            print_error(f"{module}: {error}")
            errors.append(f"Service import error: {error}")
    
    # ========================================================================
    # Phase 5: API Imports
    # ========================================================================
    print_header("[5/5] Checking API Imports")
    
    api_tests = [
        ("api.v1.endpoints", ["issues", "decisions", "rule_executions", "project_rules"]),
        ("api.v1", ["api_router"]),
        ("api", ["api_router", "get_db", "get_current_user"]),
        ("src.core", ["get_platform_db", "get_client_data_db", "db_config"]),
        ("src.workers", ["celery_app"]),
    ]
    
    for module, items in api_tests:
        success, error = test_import(module, items)
        if success:
            print_success(f"{module}: {', '.join(items)}")
        else:
            print_error(f"{module}: {error}")
            errors.append(f"API import error: {error}")
    
    # ========================================================================
    # Summary
    # ========================================================================
    print_header("Verification Summary")
    
    if not errors and not warnings:
        print_success("ALL CHECKS PASSED! ✓")
        print(f"\n{GREEN}Your installation is complete and ready to use!{RESET}\n")
        print("Next steps:")
        print("  1. Run database migration: alembic revision --autogenerate -m 'add_enhanced_governance'")
        print("  2. Apply migration: alembic upgrade head")
        print("  3. Start server: uvicorn main:app --reload")
        print("  4. Visit Swagger UI: http://localhost:8000/docs")
        return 0
    
    if warnings:
        print(f"\n{YELLOW}Warnings ({len(warnings)}):${RESET}")
        for warning in warnings:
            print_warning(warning)
    
    if errors:
        print(f"\n{RED}Errors ({len(errors)}):${RESET}")
        for error in errors:
            print_error(error)
        
        print(f"\n{RED}VERIFICATION FAILED!{RESET}")
        print("\nPlease fix the errors above and run this script again.")
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
