"""
Test script to verify Odoo connection with new credentials.
"""
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Import the Odoo connector after loading env vars
from odoo_connector import OdooConnector

def test_odoo_connection():
    """Test the Odoo connection with the new credentials."""
    print("Testing Odoo connection with new credentials...")
    
    # Create connector instance
    connector = OdooConnector()
    
    # Print the credentials being used (without showing the password)
    print(f"URL: {connector.url}")
    print(f"DB: {connector.db}")
    print(f"Username: {connector.username}")
    print(f"Password: {'*' * len(connector.password) if connector.password else 'Not set'}")
    
    # Attempt to authenticate
    if connector.authenticate():
        print("\nSUCCESS: Authentication successful!")
        print(f"UID: {connector.uid}")
        
        # Test a simple operation
        try:
            user_info = connector.execute('res.users', 'read', [connector.uid], ['name', 'login'])
            if user_info:
                print(f"Authenticated as: {user_info[0]['name']} ({user_info[0]['login']})")
            else:
                print("User info not retrieved, but connection successful")
        except Exception as e:
            print(f"Connection successful but error retrieving user info: {e}")
        
        # Test fetching some data
        try:
            # Try to get count of partners
            partner_ids = connector.execute('res.partner', 'search', [], limit=1)
            print(f"Found {len(partner_ids) if partner_ids else 0} partners (test query successful)")
            
            # Try to get count of invoices
            invoice_ids = connector.execute('account.move', 'search', [['move_type', '=', 'out_invoice']], limit=5)
            print(f"Found {len(invoice_ids) if invoice_ids else 0} customer invoices")
            
        except Exception as e:
            print(f"Error during data fetch test: {e}")
        
        return True
    else:
        print("\nFAILED: Authentication failed!")
        print("Please check your credentials in the .env file.")
        return False

if __name__ == "__main__":
    test_odoo_connection()