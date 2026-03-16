"""
Diagnostic Script - Find Duplicate Class Definitions
Helps identify where Issue and Decision classes are defined.
"""

import os
from pathlib import Path

print("DataForge AI - Duplicate Class Finder")
print("=" * 80)

# Files to check
model_files = [
    "src/models/platform_models.py",
    "src/models/governance_models.py",
    "src/models/dataset_models.py",
    "src/models/organization_models.py",
    "src/models/rules_models.py",
]

classes_to_find = ["Issue", "Decision"]

print("\nSearching for class definitions...\n")

findings = {}

for file_path in model_files:
    if not Path(file_path).exists():
        continue
    
    with open(file_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    for line_num, line in enumerate(lines, 1):
        for class_name in classes_to_find:
            if f"class {class_name}(" in line or f"class {class_name}:" in line:
                if class_name not in findings:
                    findings[class_name] = []
                findings[class_name].append((file_path, line_num, line.strip()))

# Report findings
print("FOUND DEFINITIONS:")
print("-" * 80)

has_duplicates = False

for class_name in classes_to_find:
    if class_name in findings:
        print(f"\n{class_name} class found in {len(findings[class_name])} location(s):")
        for file_path, line_num, line in findings[class_name]:
            print(f"  📄 {file_path}:{line_num}")
            print(f"     {line}")
        
        if len(findings[class_name]) > 1:
            has_duplicates = True
            print(f"  ⚠️  DUPLICATE DETECTED! {class_name} is defined in multiple files!")
    else:
        print(f"\n{class_name} class: NOT FOUND")

print("\n" + "=" * 80)

if has_duplicates:
    print("✗ DUPLICATES FOUND!")
    print("\nSOLUTION:")
    print("  1. Keep the class in governance_models.py")
    print("  2. Remove the class from other files (usually platform_models.py)")
    print("  3. Update src/models/__init__.py to import from governance_models only")
else:
    print("✓ No duplicates found!")
    print("\nIf you're still seeing duplicate errors:")
    print("  1. Check src/models/__init__.py for duplicate import statements")
    print("  2. Make sure you're not importing the same class from two modules")

# Check __init__.py imports
print("\n" + "=" * 80)
print("Checking src/models/__init__.py imports...")
print("-" * 80)

init_file = "src/models/__init__.py"
if Path(init_file).exists():
    with open(init_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    for class_name in classes_to_find:
        # Find all import lines with this class name
        lines = content.split('\n')
        import_lines = [line for line in lines if class_name in line and 'import' in line and not line.strip().startswith('#')]
        
        if len(import_lines) > 1:
            print(f"\n⚠️  {class_name} imported {len(import_lines)} times:")
            for line in import_lines:
                print(f"     {line.strip()}")
            print(f"  SOLUTION: Keep only ONE import for {class_name}")
        elif len(import_lines) == 1:
            print(f"\n✓ {class_name} imported once:")
            print(f"     {import_lines[0].strip()}")
        else:
            print(f"\n? {class_name} not found in imports")
else:
    print(f"❌ {init_file} not found!")
