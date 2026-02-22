#!/usr/bin/env python3
"""
Temporary script to test Odoo API Key authentication
"""
import xmlrpc.client
from dotenv import load_dotenv
import os

# Load environment variables
load_dotenv()

# Get Odoo connection details from environment
ODOO_URL = os.getenv('ODOO_URL', 'https://aiagent2.odoo.com')
ODOO_DB = os.getenv('ODOO_DB', 'aiagent2')
ODOO_USERNAME = os.getenv('ODOO_USERNAME', 'techexav@gmail.com')
ODOO_API_KEY = os.getenv('ODOO_API_KEY', os.getenv('ODOO_PASSWORD'))

def test_odoo_auth():
    try:
        # Create the connection to Odoo
        common = xmlrpc.client.ServerProxy(f'{ODOO_URL}/xmlrpc/2/common')
        
        # Attempt to authenticate
        uid = common.authenticate(ODOO_DB, ODOO_USERNAME, ODOO_API_KEY, {})
        
        if uid:
            print(f"SUCCESS: Successfully authenticated to Odoo!")
            print(f"   Database: {ODOO_DB}")
            print(f"   Username: {ODOO_USERNAME}")
            print(f"   User ID: {uid}")
            
            # Try to get user info as additional verification
            models = xmlrpc.client.ServerProxy(f'{ODOO_URL}/xmlrpc/2/object')
            user_info = models.execute_kw(
                ODOO_DB, 
                uid, 
                ODOO_API_KEY, 
                'res.users', 
                'read', 
                [uid], 
                {'fields': ['name', 'login']}
            )
            print(f"   User Info: {user_info[0]['name']} ({user_info[0]['login']})")
        else:
            print("ERROR: Failed to authenticate to Odoo")
            print(f"   Database: {ODOO_DB}")
            print(f"   Username: {ODOO_USERNAME}")
            print(f"   Attempted API Key: {ODOO_API_KEY[:10]}...")
    
    except xmlrpc.client.Fault as fault:
        print(f"ERROR: XML-RPC Fault Error: {fault.faultString}")
        print(f"   This indicates an authentication or permission issue.")
    except Exception as e:
        print(f"ERROR: General Error: {str(e)}")
        print(f"   Type: {type(e).__name__}")

if __name__ == "__main__":
    print("Testing Odoo API Key Authentication...")
    test_odoo_auth()