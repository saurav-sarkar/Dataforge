"""
Route Discovery Script - Find where your FastAPI routes are located
"""
import os
from pathlib import Path
import re

def find_files_with_pattern(directory: Path, pattern: str):
    """Find all Python files containing a pattern"""
    matches = []
    
    for filepath in directory.rglob('*.py'):
        if filepath.name.startswith('__'):
            continue
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
                if pattern in content:
                    # Count occurrences
                    count = content.count(pattern)
                    matches.append((filepath, count))
        except:
            pass
    
    return matches

def analyze_route_file(filepath: Path):
    """Analyze a file that might contain routes"""
    with open(filepath, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    info = {
        'router_import': False,
        'router_creation': False,
        'route_decorators': [],
        'router_type': None
    }
    
    for i, line in enumerate(lines):
        # Check for router import
        if 'from fastapi import' in line and 'APIRouter' in line:
            info['router_import'] = True
        if 'from fastapi import' in line and 'FastAPI' in line:
            info['router_import'] = True
        
        # Check for router creation
        if 'APIRouter()' in line or 'router = APIRouter' in line:
            info['router_creation'] = True
            info['router_type'] = 'APIRouter'
        if 'FastAPI()' in line or 'app = FastAPI' in line:
            info['router_creation'] = True
            info['router_type'] = 'FastAPI'
        
        # Check for route decorators
        if '@router.' in line or '@app.' in line:
            method = None
            for m in ['get', 'post', 'put', 'delete', 'patch']:
                if f'.{m}(' in line:
                    method = m.upper()
                    break
            
            # Try to extract path
            path = '/'
            if '"' in line:
                path_match = re.search(r'"([^"]+)"', line)
                if path_match:
                    path = path_match.group(1)
            elif "'" in line:
                path_match = re.search(r"'([^']+)'", line)
                if path_match:
                    path = path_match.group(1)
            
            if method:
                info['route_decorators'].append({
                    'line': i + 1,
                    'method': method,
                    'path': path
                })
    
    return info

def main():
    print("\n" + "="*70)
    print("DataForge AI - Route Discovery Tool")
    print("="*70)
    
    project_root = Path.cwd()
    print(f"\n📁 Project Root: {project_root}")
    
    # Look for common route patterns
    patterns = [
        '@router.',
        '@app.',
        'APIRouter()',
        'from fastapi import'
    ]
    
    print("\n🔍 Searching for FastAPI patterns...\n")
    
    all_matches = {}
    for pattern in patterns:
        matches = find_files_with_pattern(project_root, pattern)
        if matches:
            all_matches[pattern] = matches
            print(f"Pattern: '{pattern}'")
            print(f"  Found in {len(matches)} files:")
            for filepath, count in sorted(matches, key=lambda x: x[1], reverse=True):
                rel_path = filepath.relative_to(project_root)
                print(f"    • {rel_path} ({count} occurrences)")
            print()
    
    # Find files with actual route definitions
    print("\n📋 Files with Route Definitions:\n")
    
    route_files = []
    if '@router.' in all_matches:
        for filepath, _ in all_matches['@router.']:
            route_files.append(filepath)
    if '@app.' in all_matches:
        for filepath, _ in all_matches['@app.']:
            route_files.append(filepath)
    
    route_files = list(set(route_files))  # Remove duplicates
    
    if route_files:
        total_routes = 0
        for filepath in sorted(route_files):
            rel_path = filepath.relative_to(project_root)
            info = analyze_route_file(filepath)
            
            if info['route_decorators']:
                print(f"\n📄 {rel_path}")
                print(f"   Router Type: {info['router_type']}")
                print(f"   Total Routes: {len(info['route_decorators'])}")
                print(f"   Routes:")
                
                for route in info['route_decorators'][:10]:  # Show first 10
                    print(f"     - Line {route['line']}: {route['method']} {route['path']}")
                
                if len(info['route_decorators']) > 10:
                    print(f"     ... and {len(info['route_decorators']) - 10} more")
                
                total_routes += len(info['route_decorators'])
        
        print(f"\n✅ Total Routes Found: {total_routes}")
        print(f"✅ Total Route Files: {len(route_files)}")
    else:
        print("❌ No route files found!")
    
    # Look for main.py or app.py
    print("\n\n🔍 Looking for application entry points...\n")
    
    entry_points = []
    for name in ['main.py', 'app.py', '__init__.py']:
        found = list(project_root.rglob(name))
        if found:
            for filepath in found:
                rel_path = filepath.relative_to(project_root)
                entry_points.append(rel_path)
                print(f"  • {rel_path}")
    
    # Provide recommendations
    print("\n" + "="*70)
    print("📌 Recommendations:")
    print("="*70)
    
    if route_files:
        print("\n✅ Routes found! Update generate_api_docs_fixed.py:")
        print("\nChange lines 29-33 to:")
        print("```python")
        print("route_dirs = [")
        for rf in route_files[:3]:  # Show first 3
            rel_path = rf.relative_to(project_root).parent
            print(f"    directory / '{rel_path}',")
        print("]")
        print("```")
    else:
        print("\n⚠ No routes found. Please provide:")
        print("  1. Path to your route files")
        print("  2. Example of a route file")
    
    print("\n" + "="*70)

if __name__ == "__main__":
    main()
