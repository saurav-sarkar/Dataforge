"""
API Documentation Generator - DataForge AI
Enhanced with automatic route discovery
Scans entire project to find all FastAPI routes
"""
import os
import sys
import re
from pathlib import Path
from datetime import datetime
from typing import List, Dict

def find_project_root():
    """Find the project root directory"""
    current = Path.cwd()
    
    # Look for indicators of project root
    indicators = ['app', 'alembic', 'docker-compose.yml', 'pyproject.toml', 'requirements.txt']
    
    # Check current directory
    if any((current / indicator).exists() for indicator in indicators):
        return current
    
    # Check parent directories
    for parent in current.parents:
        if any((parent / indicator).exists() for indicator in indicators):
            return parent
    
    return current


def discover_route_files(project_root: Path) -> List[Path]:
    """
    Discover all Python files containing FastAPI routes
    Scans the entire project intelligently
    """
    print("\n🔍 Discovering route files...\n")
    
    route_files = []
    patterns_to_find = ['@router.', '@app.']
    
    # Search in common locations first
    priority_dirs = [
        project_root / 'app' / 'api' / 'routes',
        project_root / 'app' / 'routes',
        project_root / 'routes',
        project_root / 'app' / 'api',
        project_root / 'app',
    ]
    
    # Scan priority directories
    for priority_dir in priority_dirs:
        if priority_dir.exists():
            for filepath in priority_dir.rglob('*.py'):
                if filepath.name.startswith('__'):
                    continue
                
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        content = f.read()
                        if any(pattern in content for pattern in patterns_to_find):
                            route_files.append(filepath)
                            print(f"  ✓ Found: {filepath.relative_to(project_root)}")
                except Exception as e:
                    pass
    
    # If no routes found in priority dirs, scan entire project
    if not route_files:
        print("  No routes in priority directories, scanning entire project...")
        
        # Directories to skip
        skip_dirs = {
            '__pycache__', '.git', '.venv', 'venv', 'env', 
            'node_modules', '.pytest_cache', 'dist', 'build',
            'alembic', 'migrations'
        }
        
        for filepath in project_root.rglob('*.py'):
            # Skip if in excluded directory
            if any(skip_dir in filepath.parts for skip_dir in skip_dirs):
                continue
            
            if filepath.name.startswith('__'):
                continue
            
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    content = f.read()
                    if any(pattern in content for pattern in patterns_to_find):
                        route_files.append(filepath)
                        print(f"  ✓ Found: {filepath.relative_to(project_root)}")
            except Exception as e:
                pass
    
    return list(set(route_files))  # Remove duplicates


def extract_routes_from_file(filepath: Path, project_root: Path) -> List[Dict]:
    """Extract route information from Python file"""
    routes = []
    
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
            lines = content.split('\n')
        
        # Extract module name and tags
        module_tags = []
        module_name = filepath.stem
        
        # Look for tags in router definition
        for line in lines[:100]:  # Check first 100 lines
            # Extract from router definition: router = APIRouter(tags=["Something"])
            if 'tags=' in line or 'tags =' in line:
                match = re.search(r'tags=\["([^"]+)"\]', line)
                if not match:
                    match = re.search(r"tags=\['([^']+)'\]", line)
                if match:
                    module_tags.append(match.group(1))
        
        # If no tags found, use file name as tag
        if not module_tags:
            # Convert file name to readable tag
            tag = module_name.replace('_', ' ').title()
            if tag and tag != 'Main' and tag != 'App':
                module_tags = [tag]
        
        # Extract routes
        for i, line in enumerate(lines):
            # Look for route decorators
            if '@router.' in line or '@app.' in line:
                methods = []
                path = '/'
                
                # Extract HTTP method
                for method in ['get', 'post', 'put', 'delete', 'patch']:
                    if f'.{method}(' in line.lower():
                        methods.append(method.upper())
                        break
                
                # Extract path
                if '"' in line:
                    path_match = re.search(r'"([^"]+)"', line)
                    if path_match:
                        path = path_match.group(1)
                elif "'" in line:
                    path_match = re.search(r"'([^']+)'", line)
                    if path_match:
                        path = path_match.group(1)
                
                if methods:
                    route = {
                        'path': path,
                        'methods': methods,
                        'file': str(filepath.relative_to(project_root)),
                        'line': i + 1,
                        'summary': '',
                        'description': '',
                        'tags': module_tags if module_tags else ['API']
                    }
                    
                    # Extract function name
                    func_line_idx = i + 1
                    if func_line_idx < len(lines):
                        func_match = re.search(r'def\s+(\w+)', lines[func_line_idx])
                        if func_match:
                            route['function_name'] = func_match.group(1)
                    
                    # Look for docstring
                    for j in range(i + 1, min(i + 15, len(lines))):
                        if '"""' in lines[j] or "'''" in lines[j]:
                            docstring_lines = []
                            
                            # Get text on same line as opening quotes
                            first_line = re.sub(r'["\']{{3}}', '', lines[j]).strip()
                            if first_line:
                                docstring_lines.append(first_line)
                            
                            # Get remaining docstring lines
                            for k in range(j + 1, min(j + 30, len(lines))):
                                if '"""' in lines[k] or "'''" in lines[k]:
                                    break
                                clean_line = lines[k].strip()
                                if clean_line:
                                    docstring_lines.append(clean_line)
                            
                            route['description'] = '\n'.join(docstring_lines).strip()
                            if docstring_lines:
                                route['summary'] = docstring_lines[0]
                            break
                    
                    routes.append(route)
    
    except Exception as e:
        print(f"  ⚠ Warning: Could not parse {filepath.name}: {e}")
    
    return routes


def generate_markdown_docs(routes: List[Dict], output_file: str):
    """Generate comprehensive markdown API documentation"""
    md = []
    
    # Header
    md.append("# DataForge AI - API Documentation")
    md.append(f"\n**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    md.append(f"\n**Total Endpoints:** {len(routes)}")
    md.append(f"\n**Base URL:** `http://localhost:8000`")
    md.append("\n---\n")
    
    # Group by tags
    grouped = {}
    for route in routes:
        tags = route.get('tags', ['Untagged'])
        for tag in tags:
            if tag not in grouped:
                grouped[tag] = []
            grouped[tag].append(route)
    
    # Table of Contents
    md.append("## Table of Contents\n")
    for i, tag in enumerate(sorted(grouped.keys()), 1):
        anchor = tag.lower().replace(' ', '-').replace('&', 'and')
        md.append(f"{i}. [{tag}](#{anchor}) ({len(grouped[tag])} endpoints)")
    
    md.append("\n---\n")
    
    # Endpoints by tag
    for tag in sorted(grouped.keys()):
        md.append(f"\n## {tag}\n")
        
        tag_routes = sorted(grouped[tag], key=lambda x: (x['path'], x['methods'][0]))
        
        for route in tag_routes:
            methods_str = ', '.join(sorted(route['methods']))
            md.append(f"\n### {methods_str} {route['path']}\n")
            
            # Function name
            if route.get('function_name'):
                md.append(f"**Function:** `{route['function_name']}`\n")
            
            # Summary
            if route['summary']:
                md.append(f"**Summary:** {route['summary']}\n")
            
            # Description
            if route['description'] and route['description'] != route['summary']:
                md.append(f"\n**Description:**\n")
                md.append(f"```")
                md.append(route['description'])
                md.append(f"```\n")
            
            # Source file
            md.append(f"**Source:** `{route['file']}:{route['line']}`\n")
            
            # Request example
            method = route['methods'][0]
            md.append("\n**Request Example:**\n")
            md.append("```bash")
            
            if method in ['POST', 'PUT', 'PATCH']:
                md.append(f'curl -X {method} "http://localhost:8000{route["path"]}" \\')
                md.append('  -H "Content-Type: application/json" \\')
                md.append('  -d \'{')
                md.append('    "key": "value"')
                md.append('  }\'')
            else:
                md.append(f'curl "http://localhost:8000{route["path"]}"')
            
            md.append("```\n")
            
            # Response placeholder
            md.append("**Response:**\n")
            md.append("```json")
            md.append("{")
            md.append('  "status": "success"')
            md.append("}")
            md.append("```\n")
            
            md.append("---\n")
    
    # Write to file
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write('\n'.join(md))
    
    print(f"\n✓ API documentation generated: {output_file}")


def generate_routes_summary(routes: List[Dict], output_file: str):
    """Generate concise route summary"""
    summary = []
    
    summary.append("# API Routes Summary\n")
    summary.append(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    summary.append(f"\n**Total Endpoints:** {len(routes)}\n")
    summary.append("---\n")
    
    # Group by method
    by_method = {}
    for route in routes:
        for method in route['methods']:
            if method not in by_method:
                by_method[method] = []
            by_method[method].append(route)
    
    summary.append("## By HTTP Method\n")
    for method in ['GET', 'POST', 'PUT', 'PATCH', 'DELETE']:
        if method in by_method:
            summary.append(f"\n### {method} ({len(by_method[method])} endpoints)\n")
            for route in sorted(by_method[method], key=lambda x: x['path']):
                summary.append(f"- `{route['path']}`")
                if route.get('summary'):
                    summary.append(f"  - {route['summary']}")
            summary.append("")
    
    # Group by tag
    by_tag = {}
    for route in routes:
        for tag in route.get('tags', ['Untagged']):
            if tag not in by_tag:
                by_tag[tag] = []
            by_tag[tag].append(route)
    
    summary.append("\n---\n")
    summary.append("## By Category\n")
    for tag in sorted(by_tag.keys()):
        summary.append(f"\n### {tag} ({len(by_tag[tag])} endpoints)\n")
        for route in sorted(by_tag[tag], key=lambda x: x['path']):
            methods_str = ', '.join(route['methods'])
            summary.append(f"- `{methods_str:10} {route['path']}`")
        summary.append("")
    
    # Paths list
    summary.append("\n---\n")
    summary.append("## All Paths (Alphabetical)\n")
    for route in sorted(routes, key=lambda x: x['path']):
        methods_str = ', '.join(route['methods'])
        summary.append(f"- `{methods_str:10} {route['path']}`")
    
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write('\n'.join(summary))
    
    print(f"✓ Route summary generated: {output_file}")


def generate_openapi_skeleton(routes: List[Dict], output_file: str):
    """Generate basic OpenAPI spec skeleton"""
    import json
    
    spec = {
        "openapi": "3.0.0",
        "info": {
            "title": "DataForge AI API",
            "description": "Intelligent Data Conversion & Governance Workbench",
            "version": "1.0.0"
        },
        "servers": [
            {
                "url": "http://localhost:8000",
                "description": "Development server"
            }
        ],
        "paths": {}
    }
    
    for route in routes:
        path = route['path']
        if path not in spec['paths']:
            spec['paths'][path] = {}
        
        for method in route['methods']:
            spec['paths'][path][method.lower()] = {
                "summary": route.get('summary', ''),
                "description": route.get('description', ''),
                "tags": route.get('tags', []),
                "responses": {
                    "200": {
                        "description": "Successful response"
                    }
                }
            }
    
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(spec, f, indent=2)
    
    print(f"✓ OpenAPI spec generated: {output_file}")


def main():
    """Main execution"""
    print("\n" + "="*70)
    print("DataForge AI - Enhanced API Documentation Generator")
    print("With Automatic Route Discovery")
    print("="*70)
    
    # Find project root
    project_root = find_project_root()
    print(f"\n📁 Project root: {project_root}")
    
    # Discover route files
    route_files = discover_route_files(project_root)
    
    if not route_files:
        print("\n❌ No route files found!")
        print("\nPlease ensure:")
        print("  • FastAPI routes use @router. or @app. decorators")
        print("  • Route files are .py files")
        print("  • Routes are in accessible directories")
        return
    
    print(f"\n✓ Found {len(route_files)} route file(s)")
    
    # Extract routes from all files
    print("\n📋 Extracting routes...\n")
    all_routes = []
    
    for route_file in route_files:
        print(f"  Processing: {route_file.name}...", end=' ')
        routes = extract_routes_from_file(route_file, project_root)
        all_routes.extend(routes)
        print(f"✓ ({len(routes)} routes)")
    
    if not all_routes:
        print("\n⚠ No routes found in files!")
        return
    
    print(f"\n✅ Total routes extracted: {len(all_routes)}")
    
    # Create output directory
    output_dir = project_root / 'docs' / 'generated'
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Generate documentation
    print("\n📝 Generating documentation...\n")
    
    generate_markdown_docs(all_routes, str(output_dir / 'api_documentation.md'))
    generate_routes_summary(all_routes, str(output_dir / 'api_routes_summary.md'))
    generate_openapi_skeleton(all_routes, str(output_dir / 'openapi_spec.json'))
    
    print("\n" + "="*70)
    print("✅ API documentation generation complete!")
    print("="*70)
    print(f"\n📂 Generated files in: {output_dir.relative_to(project_root)}/")
    print("  • api_documentation.md (Full API documentation)")
    print("  • api_routes_summary.md (Quick reference)")
    print("  • openapi_spec.json (OpenAPI 3.0 spec)")
    
    # Statistics
    print("\n📊 Statistics:")
    print(f"  • Total Endpoints: {len(all_routes)}")
    print(f"  • Route Files: {len(route_files)}")
    
    # Count by method
    methods = {}
    for route in all_routes:
        for method in route['methods']:
            methods[method] = methods.get(method, 0) + 1
    
    print("\n  • By Method:")
    for method in sorted(methods.keys()):
        print(f"    - {method}: {methods[method]}")
    
    print("\n" + "="*70)


if __name__ == "__main__":
    main()
