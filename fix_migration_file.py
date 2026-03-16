"""
Automatically Fix Migration File - Add ENUM Creation
This script edits the migration file to add ENUM type creation.
"""

import re
from pathlib import Path

# Find the migration file
migration_dir = Path("migrations/versions")
migration_files = list(migration_dir.glob("*_add_enhanced_governance*.py"))

if not migration_files:
    print("❌ Migration file not found!")
    print(f"   Looking in: {migration_dir}")
    exit(1)

migration_file = migration_files[0]
print(f"Found migration file: {migration_file}")

# Read the file
with open(migration_file, 'r', encoding='utf-8') as f:
    content = f.read()

# Check if already fixed
if 'postgresql.ENUM' in content and 'issuetype' in content:
    print("✅ Migration file already contains ENUM creation!")
    print("   No changes needed.")
    exit(0)

print("\n🔧 Fixing migration file...")

# 1. Add postgresql import if not present
if 'from sqlalchemy.dialects import postgresql' not in content:
    content = content.replace(
        'from alembic import op\nimport sqlalchemy as sa',
        'from alembic import op\nimport sqlalchemy as sa\nfrom sqlalchemy.dialects import postgresql'
    )
    print("   ✓ Added postgresql import")

# 2. Add ENUM creation to upgrade() function
enum_creation = '''
    # ========================================================================
    # CREATE NEW ENUM TYPES FIRST
    # ========================================================================
    
    # Issue Type ENUM
    issuetype = postgresql.ENUM(
        'DATA_QUALITY', 'VALIDATION', 'TRANSFORMATION',
        'BUSINESS_RULE', 'TECHNICAL', 'MAPPING',
        'RECONCILIATION', 'PERFORMANCE', 'SECURITY', 'OTHER',
        name='issuetype'
    )
    issuetype.create(op.get_bind(), checkfirst=True)
    
    # Issue Source ENUM
    issuesource = postgresql.ENUM(
        'MANUAL', 'VALIDATION_RULE', 'SYSTEM_CHECK',
        'DATA_PROFILING', 'RECONCILIATION', 'USER_REPORT', 'AUTOMATED_SCAN',
        name='issuesource'
    )
    issuesource.create(op.get_bind(), checkfirst=True)
    
    # Decision Type ENUM
    decisiontype = postgresql.ENUM(
        'DATA_MAPPING', 'BUSINESS_RULE', 'VALIDATION_RULE',
        'TRANSFORMATION_LOGIC', 'DATA_QUALITY', 'ENRICHMENT',
        'DEDUPLICATION', 'EXCEPTION_HANDLING', 'TECHNICAL', 'OTHER',
        name='decisiontype'
    )
    decisiontype.create(op.get_bind(), checkfirst=True)
    
    # Decision Impact ENUM
    decisionimpact = postgresql.ENUM(
        'CRITICAL', 'HIGH', 'MEDIUM', 'LOW',
        name='decisionimpact'
    )
    decisionimpact.create(op.get_bind(), checkfirst=True)
    
    # ========================================================================
    # Continue with existing migration operations
    # ========================================================================
'''

# Find def upgrade() and add enum creation after it
upgrade_pattern = r'(def upgrade\(\) -> None:\s*\n)'
if re.search(upgrade_pattern, content):
    content = re.sub(upgrade_pattern, r'\1' + enum_creation, content)
    print("   ✓ Added ENUM creation to upgrade()")
else:
    print("   ⚠️ Could not find upgrade() function!")

# 3. Add ENUM cleanup to downgrade() function
enum_cleanup = '''
    
    # ========================================================================
    # DROP ENUM TYPES LAST
    # ========================================================================
    op.execute('DROP TYPE IF EXISTS decisionimpact CASCADE')
    op.execute('DROP TYPE IF EXISTS decisiontype CASCADE')
    op.execute('DROP TYPE IF EXISTS issuesource CASCADE')
    op.execute('DROP TYPE IF EXISTS issuetype CASCADE')
'''

# Find def downgrade() and add cleanup at the end
# We need to find the last line before the next function or end of file
downgrade_pattern = r'(def downgrade\(\) -> None:.*?)(\n\ndef |\Z)'
match = re.search(downgrade_pattern, content, re.DOTALL)
if match:
    # Insert before the next function or end of file
    content = content[:match.end(1)] + enum_cleanup + content[match.end(1):]
    print("   ✓ Added ENUM cleanup to downgrade()")
else:
    print("   ⚠️ Could not find downgrade() function!")

# Backup original file
backup_file = migration_file.with_suffix('.py.backup')

# Read original content for backup
with open(migration_file, 'r', encoding='utf-8') as f:
    original_content = f.read()

# Create backup
with open(backup_file, 'w', encoding='utf-8') as f:
    f.write(original_content)
print(f"\n📦 Backup created: {backup_file}")

# Write fixed content
with open(migration_file, 'w', encoding='utf-8') as f:
    f.write(content)
print(f"✅ Migration file fixed: {migration_file}")

print("\n" + "=" * 80)
print("✅ MIGRATION FILE UPDATED!")
print("\nNext steps:")
print("  1. Review the changes in the migration file")
print("  2. Run: alembic upgrade head")
print("  3. Future fresh installs will work automatically!")
