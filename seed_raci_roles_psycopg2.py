"""
Pure PostgreSQL RACI Roles Seeder
Uses psycopg2 directly - no SQLAlchemy dependencies

Run from project root:
python seed_raci_roles_psycopg2.py
"""
import psycopg2
from psycopg2.extras import Json
from uuid import uuid4
import os

# Database connection from your .env
DB_CONFIG = {
    'host': 'localhost',
    'port': 5432,
    'database': 'dataforge_platform',  # Your database name
    'user': 'dataforge',
    'password': 'dataforge_secure_password_change_me'
}


def seed_roles():
    """Seed 15 RACI roles using direct PostgreSQL connection"""
    
    # All 15 RACI roles
    ROLES = [
        {
            "role_code": "PM",
            "role_name": "Project Manager",
            "description": "Overall program delivery governance and integrated planning for Data Conversion",
            "permissions": {
                "projects": ["read", "create", "update", "delete"],
                "waves": ["read", "create", "update", "delete"],
                "batches": ["read", "create", "update"],
                "datasets": ["read"],
                "sign_offs": ["read", "create", "approve"],
                "reports": ["read", "export", "generate"],
                "issues": ["read", "create", "update"],
                "decisions": ["read", "create"],
                "users": ["read"],
                "user_roles": ["read"],
            },
            "can_sign_off": True,
            "sign_off_scope": "project_governance",
            "raci_responsibilities": {
                "DCV-01": "A", "DCV-11": "A", "DCV-12": "A", "DCV-16": "A",
                "DCV-17": "I", "DCV-18": "I",
            },
        },
        {
            "role_code": "DC_LEAD",
            "role_name": "Data Conversion Lead",
            "description": "End-to-end accountable owner of conversion strategy, cycles and data readiness",
            "permissions": {
                "projects": ["read", "update"],
                "waves": ["read", "create", "update"],
                "batches": ["read", "create", "update"],
                "datasets": ["read", "create", "update", "upload"],
                "oracle_configs": ["read", "create", "update"],
                "oracle_templates": ["read", "create", "update"],
                "oracle_payloads": ["read", "create", "validate"],
                "oracle_loads": ["read", "create", "submit", "cancel", "retry"],
                "reconciliations": ["read", "trigger", "approve"],
                "sign_offs": ["read", "create", "approve"],
                "reports": ["read", "export", "generate"],
                "issues": ["read", "create", "update", "assign"],
                "decisions": ["read", "create", "update"],
            },
            "can_sign_off": True,
            "sign_off_scope": "dcv_cycles",
            "raci_responsibilities": {
                "DCV-01": "R", "DCV-02": "A", "DCV-03": "A", "DCV-04": "A",
                "DCV-05": "A", "DCV-06": "A", "DCV-12": "R", "DCV-13": "A", "DCV-17": "A",
            },
        },
        {
            "role_code": "FUNC_OWNER",
            "role_name": "Functional Data Owner",
            "description": "Business owners for each domain (GL/AP/AR/FA/CM/Projects)",
            "permissions": {
                "projects": ["read"],
                "waves": ["read"],
                "datasets": ["read", "approve"],
                "oracle_loads": ["read"],
                "reconciliations": ["read", "approve"],
                "reconciliation_discrepancies": ["read", "resolve"],
                "sign_offs": ["read", "approve"],
                "reports": ["read", "export"],
                "issues": ["read", "create"],
                "decisions": ["read", "approve"],
            },
            "can_sign_off": True,
            "sign_off_scope": "domain",
            "raci_responsibilities": {
                "DCV-01": "C", "DCV-02": "S", "DCV-03": "R", "DCV-04": "S",
                "DCV-14": "S", "DCV-15": "C", "DCV-21": "S",
            },
        },
        {
            "role_code": "DATA_GOV",
            "role_name": "Data Governance Lead",
            "description": "Owner of data quality standards, profiling and cleansing governance",
            "permissions": {
                "projects": ["read"],
                "datasets": ["read", "profile", "quality_check"],
                "oracle_loads": ["read"],
                "reconciliations": ["read"],
                "issues": ["read", "create", "update", "assign"],
                "decisions": ["read", "create"],
                "reports": ["read", "quality_metrics"],
            },
            "can_sign_off": False,
            "raci_responsibilities": {
                "DCV-02": "R", "DCV-03": "C", "DCV-04": "C",
                "DCV-07": "C", "DCV-08": "C", "DCV-14": "C",
            },
        },
        {
            "role_code": "TECH_LEAD",
            "role_name": "Technical Migration Lead",
            "description": "Technical architecture and execution owner for ETL/load runs",
            "permissions": {
                "projects": ["read"],
                "waves": ["read"],
                "datasets": ["read", "create"],
                "oracle_configs": ["read", "create", "update"],
                "oracle_templates": ["read", "create", "update", "validate"],
                "oracle_payloads": ["read", "create", "validate"],
                "oracle_loads": ["read", "create", "submit", "cancel", "retry"],
                "reconciliations": ["read", "trigger"],
                "sign_offs": ["read", "approve"],
                "reports": ["read", "performance_analytics"],
                "issues": ["read", "create", "update"],
            },
            "can_sign_off": True,
            "sign_off_scope": "technical",
            "raci_responsibilities": {
                "DCV-05": "R", "DCV-06": "R", "DCV-07": "A", "DCV-08": "A",
                "DCV-09": "A", "DCV-10": "A", "DCV-13": "R", "DCV-17": "C", "DCV-18": "A",
            },
        },
        {
            "role_code": "DATA_ENG",
            "role_name": "Data Engineer",
            "description": "Build and operate ETL pipeline and validations",
            "permissions": {
                "datasets": ["read", "create", "update", "upload"],
                "oracle_payloads": ["read", "create", "validate"],
                "oracle_loads": ["read", "submit"],
                "reports": ["read"],
                "issues": ["read", "create"],
            },
            "can_sign_off": False,
            "raci_responsibilities": {
                "DCV-04": "C", "DCV-07": "R", "DCV-08": "R",
                "DCV-10": "C", "DCV-13": "R",
            },
        },
        {
            "role_code": "CONV_DEV",
            "role_name": "Conversion Developer",
            "description": "Fusion loader specialist (FBDI/ADFdi/REST etc.)",
            "permissions": {
                "oracle_configs": ["read"],
                "oracle_templates": ["read", "create", "update", "validate"],
                "oracle_payloads": ["read", "create"],
                "oracle_loads": ["read", "submit"],
                "issues": ["read", "create", "update"],
            },
            "can_sign_off": False,
            "raci_responsibilities": {
                "DCV-04": "C", "DCV-05": "C", "DCV-09": "R",
                "DCV-11": "C", "DCV-13": "R",
            },
        },
        {
            "role_code": "INTEGRATION",
            "role_name": "Integration/Middleware Specialist",
            "description": "Orchestrates file movement and interface scheduling/monitoring",
            "permissions": {
                "oracle_configs": ["read", "update"],
                "oracle_loads": ["read", "monitor"],
                "reports": ["read"],
            },
            "can_sign_off": False,
            "raci_responsibilities": {
                "DCV-06": "C", "DCV-10": "R", "DCV-11": "C", "DCV-13": "C",
            },
        },
        {
            "role_code": "ENV_ADMIN",
            "role_name": "Environment Admin",
            "description": "Manages environments, access, refreshes, and operational readiness",
            "permissions": {
                "users": ["read", "create", "update"],
                "user_roles": ["read", "create", "update", "revoke"],
                "oracle_configs": ["read"],
                "oracle_loads": ["read"],
                "sign_offs": ["read", "approve"],
            },
            "can_sign_off": True,
            "sign_off_scope": "environment",
            "raci_responsibilities": {
                "DCV-06": "C", "DCV-09": "C", "DCV-10": "C",
                "DCV-11": "S", "DCV-13": "C",
            },
        },
        {
            "role_code": "DATA_VAL",
            "role_name": "Data Validation Analyst",
            "description": "Execute reconciliations and evidence creation",
            "permissions": {
                "datasets": ["read"],
                "oracle_loads": ["read"],
                "reconciliations": ["read", "execute"],
                "reconciliation_discrepancies": ["read", "create", "update", "resolve"],
                "reports": ["read", "export"],
                "issues": ["read", "create"],
            },
            "can_sign_off": False,
            "raci_responsibilities": {
                "DCV-08": "C", "DCV-14": "R", "DCV-15": "R",
            },
        },
        {
            "role_code": "TEST_LEAD",
            "role_name": "Test Lead/Defect Manager",
            "description": "Owns SIT/UAT readiness and defect governance",
            "permissions": {
                "projects": ["read"],
                "datasets": ["read"],
                "oracle_loads": ["read"],
                "issues": ["read", "create", "update", "assign", "close"],
                "decisions": ["read", "create"],
                "sign_offs": ["read", "approve"],
                "reports": ["read", "export"],
            },
            "can_sign_off": True,
            "sign_off_scope": "test_readiness",
            "raci_responsibilities": {
                "DCV-02": "I", "DCV-12": "C", "DCV-16": "S", "DCV-17": "R",
            },
        },
        {
            "role_code": "PERF_SPEC",
            "role_name": "Performance/Volume Specialist",
            "description": "Ensures conversion completes within cutover windows",
            "permissions": {
                "oracle_loads": ["read", "monitor"],
                "reports": ["read", "performance_analytics", "export"],
                "sign_offs": ["read", "approve"],
            },
            "can_sign_off": True,
            "sign_off_scope": "volume_acceptance",
            "raci_responsibilities": {
                "DCV-18": "S",
            },
        },
        {
            "role_code": "CUTOVER_MGR",
            "role_name": "Cutover Manager",
            "description": "Owns end-to-end cutover runbook and command center execution",
            "permissions": {
                "projects": ["read"],
                "waves": ["read"],
                "oracle_loads": ["read", "monitor"],
                "reconciliations": ["read"],
                "sign_offs": ["read", "approve"],
                "reports": ["read", "export", "dashboard"],
            },
            "can_sign_off": True,
            "sign_off_scope": "cutover",
            "raci_responsibilities": {
                "DCV-05": "C", "DCV-11": "C", "DCV-12": "C",
                "DCV-18": "C", "DCV-19": "S", "DCV-21": "A",
            },
        },
        {
            "role_code": "FIN_OWNER",
            "role_name": "Finance Sign-off Owner",
            "description": "Approvers for financial correctness and business acceptance",
            "permissions": {
                "projects": ["read"],
                "datasets": ["read"],
                "oracle_loads": ["read"],
                "reconciliations": ["read", "approve"],
                "reconciliation_discrepancies": ["read"],
                "sign_offs": ["read", "approve"],
                "reports": ["read", "export", "financial"],
            },
            "can_sign_off": True,
            "sign_off_scope": "financial",
            "raci_responsibilities": {
                "DCV-01": "S", "DCV-03": "S", "DCV-14": "C",
                "DCV-15": "S", "DCV-21": "S",
            },
        },
        {
            "role_code": "HYPERCARE",
            "role_name": "Hypercare Support Lead",
            "description": "Owns post go-live stabilization and data issue resolution",
            "permissions": {
                "projects": ["read"],
                "datasets": ["read"],
                "oracle_loads": ["read"],
                "reconciliations": ["read"],
                "issues": ["read", "create", "update", "assign", "close"],
                "sign_offs": ["read", "approve"],
                "reports": ["read", "export"],
            },
            "can_sign_off": True,
            "sign_off_scope": "hypercare_exit",
            "raci_responsibilities": {
                "DCV-23": "R", "DCV-24": "A",
            },
        },
    ]
    
    print("🚀 Starting RACI roles seeding (Direct PostgreSQL)...")
    print(f"📊 Total roles to seed: {len(ROLES)}")
    print("=" * 80)
    
    # Connect to database
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor()
        print("✅ Connected to PostgreSQL database")
        
        created = 0
        skipped = 0
        
        for role_data in ROLES:
            # Check if exists
            cur.execute("SELECT id FROM roles WHERE role_code = %s", (role_data["role_code"],))
            existing = cur.fetchone()
            
            if existing:
                print(f"⏭️  SKIPPED: {role_data['role_code']:12} - {role_data['role_name']} (already exists)")
                skipped += 1
                continue
            
            # Generate UUID
            role_id = str(uuid4())
            
            # Insert role
            cur.execute("""
                INSERT INTO roles (
                    id, role_code, role_name, description, permissions,
                    can_sign_off, sign_off_scope, raci_responsibilities,
                    is_active, is_system_role, created_by, created_at, updated_at
                ) VALUES (
                    %s, %s, %s, %s, %s,
                    %s, %s, %s,
                    %s, %s, %s, NOW(), NOW()
                )
            """, (
                role_id,
                role_data["role_code"],
                role_data["role_name"],
                role_data["description"],
                Json(role_data["permissions"]),
                role_data["can_sign_off"],
                role_data.get("sign_off_scope"),
                Json(role_data["raci_responsibilities"]),
                True,
                True,
                "system"
            ))
            
            created += 1
            
            sign_off_info = f"✅ {role_data['sign_off_scope']}" if role_data["can_sign_off"] else "❌ No"
            print(f"✅ CREATED: {role_data['role_code']:12} - {role_data['role_name']}")
            print(f"   Sign-off: {sign_off_info}")
            print(f"   Activities: {len(role_data['raci_responsibilities'])}, Permissions: {len(role_data['permissions'])}")
            print()
        
        conn.commit()
        
        print("=" * 80)
        print("✅ Seeding complete!")
        print(f"   Created: {created} roles")
        print(f"   Skipped: {skipped} roles")
        print(f"   Total: {created + skipped} roles in database")
        
    except psycopg2.Error as e:
        print(f"❌ Database Error: {e}")
        conn.rollback()
        raise
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()
        print("✅ Database connection closed")


if __name__ == "__main__":
    print("=" * 80)
    print("RACI Roles Seeder - Direct PostgreSQL Connection")
    print("=" * 80)
    print(f"Database: {DB_CONFIG['database']}")
    print(f"Host: {DB_CONFIG['host']}:{DB_CONFIG['port']}")
    print(f"User: {DB_CONFIG['user']}")
    print("=" * 80)
    print()
    
    seed_roles()
