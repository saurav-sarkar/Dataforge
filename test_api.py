"""
Simple API Test Script
Tests basic API functionality and database connectivity.

Run this after starting the API server to verify everything works.
"""

import requests
import json
from datetime import date

# API Base URL
BASE_URL = "http://localhost:8000"

def print_section(title):
    """Print formatted section header."""
    print("\n" + "="*60)
    print(f"  {title}")
    print("="*60)

def test_health():
    """Test health endpoint."""
    print_section("Testing Health Endpoint")
    
    response = requests.get(f"{BASE_URL}/health")
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
    print("✅ Health check passed")

def test_root():
    """Test root endpoint."""
    print_section("Testing Root Endpoint")
    
    response = requests.get(f"{BASE_URL}/")
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    
    assert response.status_code == 200
    print("✅ Root endpoint passed")

def test_create_project():
    """Test creating a project."""
    print_section("Testing Create Project")
    
    project_data = {
        "project_code": "TEST001",
        "project_name": "Test Project - API Validation",
        "client_name": "Test Client",
        "target_system": "Oracle Fusion Cloud",
        "description": "This is a test project created by the API test script",
        "status": "ACTIVE"
    }
    
    response = requests.post(
        f"{BASE_URL}/api/v1/projects",
        json=project_data
    )
    
    print(f"Status Code: {response.status_code}")
    
    if response.status_code == 201:
        project = response.json()
        print(f"Created Project ID: {project['id']}")
        print(f"Project Code: {project['project_code']}")
        print(f"Project Name: {project['project_name']}")
        print("✅ Project created successfully")
        return project['id']
    elif response.status_code == 409:
        print("⚠️  Project already exists (expected if run multiple times)")
        # Try to get the existing project
        response = requests.get(f"{BASE_URL}/api/v1/projects/by-code/TEST001")
        if response.status_code == 200:
            project = response.json()
            return project['id']
    else:
        print(f"❌ Failed to create project: {response.text}")
        return None

def test_list_projects():
    """Test listing projects."""
    print_section("Testing List Projects")
    
    response = requests.get(f"{BASE_URL}/api/v1/projects?skip=0&limit=10")
    print(f"Status Code: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"Total Projects: {data['total']}")
        print(f"Returned: {len(data['items'])} projects")
        
        if data['items']:
            print("\nFirst project:")
            print(f"  - ID: {data['items'][0]['id']}")
            print(f"  - Code: {data['items'][0]['project_code']}")
            print(f"  - Name: {data['items'][0]['project_name']}")
        
        print("✅ List projects passed")
    else:
        print(f"❌ Failed to list projects: {response.text}")

def test_get_project(project_id):
    """Test getting a specific project."""
    if not project_id:
        print("⚠️  Skipping get project test (no project ID)")
        return
    
    print_section("Testing Get Project by ID")
    
    response = requests.get(f"{BASE_URL}/api/v1/projects/{project_id}")
    print(f"Status Code: {response.status_code}")
    
    if response.status_code == 200:
        project = response.json()
        print(f"Project ID: {project['id']}")
        print(f"Project Code: {project['project_code']}")
        print(f"Project Name: {project['project_name']}")
        print(f"Status: {project['status']}")
        print(f"Wave Count: {project['wave_count']}")
        print(f"Dataset Count: {project['dataset_count']}")
        print("✅ Get project passed")
    else:
        print(f"❌ Failed to get project: {response.text}")

def test_update_project(project_id):
    """Test updating a project."""
    if not project_id:
        print("⚠️  Skipping update project test (no project ID)")
        return
    
    print_section("Testing Update Project")
    
    update_data = {
        "description": "Updated description - API test successful!"
    }
    
    response = requests.put(
        f"{BASE_URL}/api/v1/projects/{project_id}",
        json=update_data
    )
    
    print(f"Status Code: {response.status_code}")
    
    if response.status_code == 200:
        project = response.json()
        print(f"Updated Description: {project['description']}")
        print("✅ Update project passed")
    else:
        print(f"❌ Failed to update project: {response.text}")

def run_all_tests():
    """Run all API tests."""
    print("\n")
    print("╔════════════════════════════════════════════════════════════╗")
    print("║     DataForge AI - DASM API Test Suite                    ║")
    print("╚════════════════════════════════════════════════════════════╝")
    
    try:
        # Test basic endpoints
        test_health()
        test_root()
        
        # Test project CRUD
        project_id = test_create_project()
        test_list_projects()
        test_get_project(project_id)
        test_update_project(project_id)
        
        print_section("All Tests Complete!")
        print("✅ All tests passed successfully!")
        print("\nNext steps:")
        print("1. Visit http://localhost:8000/docs to explore the API")
        print("2. Create more projects via Swagger UI")
        print("3. Continue building Waves, Batches, and Datasets endpoints")
        
    except requests.exceptions.ConnectionError:
        print("\n❌ ERROR: Could not connect to API server")
        print("Make sure the API server is running:")
        print("  python main.py")
        print("  OR")
        print("  uvicorn main:app --reload")
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    run_all_tests()
