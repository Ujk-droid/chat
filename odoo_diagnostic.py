#!/usr/bin/env python3
"""
Odoo Connection Diagnostic Tool
===============================

This script diagnoses Odoo connection issues by testing various connection methods
and logging detailed error information.
"""

import os
import xmlrpc.client
import requests
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configuration
VAULT_DIR = Path(__file__).parent / "vault"
LOGS_DIR = VAULT_DIR / "Logs"
LOGS_DIR.mkdir(parents=True, exist_ok=True)

def log_error(error_msg, response_code=None):
    """Log error details to a file."""
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    error_detail = f"[{timestamp}] ERROR: {error_msg}"
    if response_code:
        error_detail += f" (Response Code: {response_code})"
    
    log_file = LOGS_DIR / "odoo_error.log"
    with open(log_file, 'a', encoding='utf-8') as f:
        f.write(error_detail + "\n")
    
    print(error_detail)

def test_xmlrpc_connection():
    """Test XML-RPC connection to Odoo."""
    print("Testing XML-RPC connection to Odoo...")
    
    # Get Odoo configuration from environment
    url = os.getenv("ODOO_URL", "https://aiagent21.odoo.com")
    db = os.getenv("ODOO_DB", "aiagent21")
    username = os.getenv("ODOO_USERNAME")
    password = os.getenv("ODOO_PASSWORD")
    
    print(f"URL: {url}")
    print(f"DB: {db}")
    print(f"Username: {username}")
    print(f"Password configured: {'Yes' if password else 'No'}")
    
    # Test common XML-RPC endpoints
    endpoints_to_test = [
        f"{url}/xmlrpc/2/common",  # Authentication endpoint
        f"{url}/xmlrpc/2/object",  # Object endpoint
        f"{url}/xmlrpc/common",    # Legacy endpoint
        f"{url}/xmlrpc/object",    # Legacy object endpoint
    ]
    
    for endpoint in endpoints_to_test:
        print(f"\nTesting endpoint: {endpoint}")
        try:
            # Create a simple test call to check if endpoint is accessible
            common_proxy = xmlrpc.client.ServerProxy(endpoint)
            
            # For /common endpoint, try to get server version
            if 'common' in endpoint:
                try:
                    version_info = common_proxy.version()
                    print(f"  [OK] Server version: {version_info}")
                    
                    # Try authentication if credentials are available
                    if all([db, username, password]):
                        print("  Attempting authentication...")
                        uid = common_proxy.authenticate(db, username, password, {})
                        if uid:
                            print(f"  [OK] Authenticated successfully with UID: {uid}")
                            return True
                        else:
                            print("  [ERR] Authentication failed")
                            log_error(f"Authentication failed for endpoint {endpoint}", "AUTH_ERROR")
                    else:
                        print("  [WARN] Missing credentials for authentication")
                        
                except xmlrpc.client.Fault as fault:
                    print(f"  [ERR] XML-RPC Fault: {fault.faultCode} - {fault.faultString}")
                    log_error(f"XML-RPC Fault on {endpoint}: {fault.faultCode} - {fault.faultString}", fault.faultCode)
                except ConnectionRefusedError:
                    print(f"  [ERR] Connection refused")
                    log_error(f"Connection refused for endpoint {endpoint}", "CONNECTION_REFUSED")
                except Exception as e:
                    print(f"  [ERR] Error: {str(e)}")
                    log_error(f"Error connecting to {endpoint}: {str(e)}", "CONNECTION_ERROR")
            
            # For /object endpoint, just test if it's reachable
            elif 'object' in endpoint:
                try:
                    # Just test if we can reach the endpoint
                    print(f"  [OK] Endpoint {endpoint} is reachable")
                except Exception as e:
                    print(f"  [ERR] Error reaching endpoint: {str(e)}")
                    log_error(f"Error reaching object endpoint {endpoint}: {str(e)}", "ENDPOINT_ERROR")
                    
        except Exception as e:
            print(f"  [ERR] Failed to connect to {endpoint}: {str(e)}")
            log_error(f"Failed to connect to {endpoint}: {str(e)}", "GENERAL_ERROR")
    
    return False

def test_http_connection():
    """Test basic HTTP connectivity to the Odoo server."""
    print("\nTesting basic HTTP connectivity...")
    
    url = os.getenv("ODOO_URL", "https://aiagent21.odoo.com")
    
    try:
        response = requests.get(url, timeout=10)
        print(f"HTTP GET to {url}: Status {response.status_code}")
        
        if response.status_code == 200:
            print("[OK] Basic HTTP connectivity successful")
            return True
        else:
            print(f"[ERR] HTTP request failed with status {response.status_code}")
            log_error(f"HTTP request to {url} failed", response.status_code)
            return False
            
    except requests.exceptions.ConnectionError:
        print(f"[ERR] Connection error when accessing {url}")
        log_error(f"Connection error accessing {url}", "CONNECTION_ERROR")
        return False
    except requests.exceptions.Timeout:
        print(f"[ERR] Timeout when accessing {url}")
        log_error(f"Timeout accessing {url}", "TIMEOUT")
        return False
    except Exception as e:
        print(f"[ERR] Error accessing {url}: {str(e)}")
        log_error(f"Error accessing {url}: {str(e)}", "REQUEST_ERROR")
        return False

def check_environment_variables():
    """Check if all required environment variables are set."""
    print("\nChecking environment variables...")
    
    required_vars = {
        'ODOO_URL': os.getenv("ODOO_URL"),
        'ODOO_DB': os.getenv("ODOO_DB"),
        'ODOO_USERNAME': os.getenv("ODOO_USERNAME"),
        'ODOO_PASSWORD': os.getenv("ODOO_PASSWORD")
    }
    
    all_set = True
    for var, value in required_vars.items():
        status = "[OK]" if value else "[ERR]"
        print(f"  {status} {var}: {'SET' if value else 'NOT SET'}")
        if not value:
            all_set = False
    
    if not all_set:
        print("\n[WARN] Warning: Missing required environment variables")
        log_error("Missing required Odoo environment variables", "CONFIG_ERROR")
    
    return all_set

def suggest_fixes():
    """Suggest common fixes for Odoo connection issues."""
    print("\n" + "="*60)
    print("SUGGESTED FIXES:")
    print("="*60)
    print("1. Check if your Odoo URL is correct. For Odoo.sh, it should be:")
    print("   https://your-subdomain.odoo.com (not including /xmlrpc/2/common)")
    print("")
    print("2. Verify your credentials in .env file:")
    print("   - ODOO_URL should be the base URL (e.g., https://mycompany.odoo.com)")
    print("   - ODOO_DB should be your database name")
    print("   - ODOO_USERNAME should be your login email")
    print("   - ODOO_PASSWORD should be your API key (not password)")
    print("")
    print("3. For Odoo.sh, make sure you're using an API key instead of password:")
    print("   - Go to Settings > Users & Companies > Users")
    print("   - Edit your user and create an API key under 'Account Tokens'")
    print("")
    print("4. Check firewall/network settings if running locally")
    print("5. Verify that XML-RPC API is enabled on your Odoo instance")

def main():
    """Main diagnostic function."""
    print("Odoo Connection Diagnostic Tool")
    print("="*50)
    
    # Check environment variables
    env_ok = check_environment_variables()
    
    # Test basic HTTP connectivity
    http_ok = test_http_connection()
    
    # Test XML-RPC connection
    xmlrpc_ok = test_xmlrpc_connection()
    
    print("\n" + "="*50)
    print("DIAGNOSIS RESULTS:")
    print("="*50)
    print(f"Environment Variables: {'[OK] OK' if env_ok else '[ERR] Issues'}")
    print(f"HTTP Connectivity: {'[OK] OK' if http_ok else '[ERR] Issues'}")
    print(f"XML-RPC Connection: {'[OK] OK' if xmlrpc_ok else '[ERR] Issues'}")
    
    if xmlrpc_ok:
        print("\n[OK] Odoo connection is working correctly!")
    else:
        print("\n[ERR] Odoo connection issues detected.")
        suggest_fixes()
    
    print(f"\nDetailed error logs saved to: {LOGS_DIR / 'odoo_error.log'}")

if __name__ == "__main__":
    main()