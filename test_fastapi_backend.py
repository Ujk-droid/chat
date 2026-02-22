"""
Test script for FastAPI backend endpoints
"""
import requests
import json

BASE_URL = "http://127.0.0.1:8000"

def test_endpoints():
    print("Testing FastAPI Backend Endpoints...\n")
    
    # Test root endpoint
    print("1. Testing root endpoint...")
    response = requests.get(f"{BASE_URL}/")
    print(f"   Status: {response.status_code}")
    print(f"   Response: {response.json()}\n")
    
    # Test vault list endpoint
    print("2. Testing vault list endpoint...")
    response = requests.get(f"{BASE_URL}/api/vault/list")
    print(f"   Status: {response.status_code}")
    data = response.json()
    print(f"   Number of files: {len(data['files'])}\n")
    
    # Test system health endpoint
    print("3. Testing system health endpoint...")
    response = requests.get(f"{BASE_URL}/api/system/health")
    print(f"   Status: {response.status_code}")
    health_data = response.json()
    print(f"   CPU Usage: {health_data['cpu_usage_percent']}%")
    print(f"   RAM Usage: {health_data['ram_usage_percent']}%\n")
    
    # Test Odoo summary endpoint
    print("4. Testing Odoo summary endpoint...")
    response = requests.get(f"{BASE_URL}/api/odoo/summary")
    print(f"   Status: {response.status_code}")
    odoo_data = response.json()
    print(f"   Unpaid Invoices: {odoo_data['total_unpaid_invoices']}\n")
    
    # Test move endpoint (try to move a test file if one exists)
    print("5. Testing vault move endpoint...")
    # First, let's see if there are any files in Needs_Action to move
    files = data['files']
    test_file = None
    for file in files:
        if file['category'] == 'Needs_Action':
            test_file = file['filename']
            break
    
    if test_file:
        print(f"   Found file to test move: {test_file}")
        response = requests.post(f"{BASE_URL}/api/vault/move", 
                                params={"filename": test_file, "target_folder": "In_Progress"})
        print(f"   Status: {response.status_code}")
        print(f"   Response: {response.json()}")
        
        # Move it back to original location
        response = requests.post(f"{BASE_URL}/api/vault/move", 
                                params={"filename": test_file, "target_folder": "Needs_Action"})
        print(f"   Moved file back to Needs_Action")
    else:
        print("   No files found in Needs_Action to test move endpoint")
    
    print("\nAll tests completed!")

if __name__ == "__main__":
    test_endpoints()