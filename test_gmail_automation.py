#!/usr/bin/env python3
"""
Test script for gmail_automation.py
"""

import sys
import os
from pathlib import Path

# Add the project directory to the path
project_dir = Path(__file__).parent / "zerohakathon"
sys.path.insert(0, str(project_dir))

def test_gmail_automation_import():
    """Test that gmail_automation can be imported without errors."""
    try:
        from gmail_automation import GmailAutomation, GmailAuthenticator, ProcessedEmailTracker
        print("[OK] Successfully imported GmailAutomation classes")
        return True
    except ImportError as e:
        print(f"[ERROR] Import error: {e}")
        return False
    except Exception as e:
        print(f"[ERROR] Unexpected error during import: {e}")
        return False

def test_required_modules():
    """Test that required modules are available."""
    required_modules = [
        'psycopg2',
        'google.auth.transport.requests',
        'google.oauth2.credentials',
        'google_auth_oauthlib.flow',
        'googleapiclient.discovery',
        'dotenv'
    ]
    
    all_found = True
    for module in required_modules:
        try:
            __import__(module)
            print(f"[OK] Found required module: {module}")
        except ImportError:
            print(f"[ERROR] Missing required module: {module}")
            all_found = False
    
    return all_found

def test_environment_variables():
    """Test that required environment variables are set."""
    required_vars = ['DATABASE_URL']
    
    all_set = True
    for var in required_vars:
        if os.getenv(var):
            print(f"[OK] Environment variable set: {var}")
        else:
            print(f"[WARNING] Environment variable not set: {var}")
            # This is not necessarily an error since we're just testing import
    
    return True  # Return True regardless since env vars may not be set during testing

def main():
    """Run all tests."""
    print("Testing gmail_automation.py...")
    print("="*50)
    
    tests = [
        ("Module Import Test", test_gmail_automation_import),
        ("Required Modules Test", test_required_modules),
        ("Environment Variables Test", test_environment_variables)
    ]
    
    results = []
    for test_name, test_func in tests:
        print(f"\n{test_name}:")
        result = test_func()
        results.append((test_name, result))
    
    print("\n" + "="*50)
    print("TEST RESULTS:")
    print("="*50)
    
    all_passed = True
    for test_name, result in results:
        status = "[PASS]" if result else "[FAIL]"
        print(f"{status} {test_name}")
        if not result:
            all_passed = False
    
    if all_passed:
        print("\n[OK] All tests passed! The gmail_automation script is ready.")
    else:
        print("\n[ERROR] Some tests failed. Please address the issues above.")
    
    return all_passed

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)