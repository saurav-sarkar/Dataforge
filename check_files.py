"""
File Existence Check - Verify all files were copied correctly
Run this from the df-DASM directory: python check_files.py
"""

import os
from pathlib import Path

print("DataForge AI - File Existence Check")
print("=" * 80)

files_to_check = [
    ("schemas/__init__.py", "Updated schemas configuration"),
    ("services/__init__.py", "Updated services configuration"),
    ("api/v1/endpoints/__init__.py", "Updated endpoints configuration"),
    ("api/v1/router.py", "Updated router with new endpoints"),
    ("api/v1/__init__.py", "API v1 package initialization"),
    ("api/__init__.py", "API package initialization"),
    ("src/core/__init__.py", "Core package initialization"),
    ("src/workers/__init__.py", "Workers package initialization"),
    ("src/models/governance_models.py", "Merged governance models"),
]

print("\nChecking file existence...\n")

all_exist = True
for file_path, description in files_to_check:
    exists = Path(file_path).exists()
    status = "✓" if exists else "✗"
    
    if exists:
        size = Path(file_path).stat().st_size
        print(f"{status} {file_path:45} ({size:,} bytes)")
    else:
        print(f"{status} {file_path:45} MISSING!")
        all_exist = False

print("\n" + "=" * 80)

if all_exist:
    print("✓ All files present!")
    print("\nNow run: python quick_check.py")
else:
    print("✗ Some files are missing!")
    print("\nPlease copy all files from /mnt/user-data/outputs/")
