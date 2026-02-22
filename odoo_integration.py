"""
Odoo Integration Script
=======================
Connects to Odoo, fetches sales data, updates dashboard, and creates pending invoices file.
"""

import sys
import os
from datetime import datetime

# Add the project root to the path so we can import modules
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from skills.odoo_manager import update_dashboard_with_odoo_data, OdooManager


def main():
    """
    Main function to run the Odoo integration task.
    """
    print("Starting Odoo Integration Task...")
    print("="*50)
    
    # Create Odoo manager instance
    manager = OdooManager()
    
    # Test the connection
    print("1. Testing connection to Odoo...")
    connection_status = manager.connect()
    
    if connection_status:
        print("   [SUCCESS] Connection successful!")
        print(f"   - Connected as UID: {manager.connector.uid}")
        print(f"   - URL: {manager.connector.url}")
        print(f"   - Database: {manager.connector.db}")
    else:
        print("   [ERROR] Connection failed!")
        print("   Please check your Odoo credentials in the .env file.")
        return
    
    print("\n2. Fetching current month's sales data...")
    try:
        sales_data = manager.get_current_month_sales()
        print(f"   [SUCCESS] Retrieved sales data:")
        print(f"     - Period: {sales_data['start_date']} to {sales_data['end_date']}")
        print(f"     - Total Sales: ${sales_data['total_sales']:,.2f}")
        print(f"     - Number of Orders: {sales_data['order_count']}")
        print(f"     - Number of Customers: {sales_data['customer_count']}")
    except Exception as e:
        print(f"   [ERROR] Error fetching sales data: {e}")
        return
    
    print("\n3. Fetching customer list...")
    try:
        customers = manager.get_customers(limit=10)
        print(f"   [SUCCESS] Retrieved {len(customers)} customers")
    except Exception as e:
        print(f"   [ERROR] Error fetching customers: {e}")
        return
    
    print("\n4. Checking for pending invoices...")
    try:
        pending_invoices = manager.get_pending_invoices()
        print(f"   [SUCCESS] Found {len(pending_invoices)} pending invoices")
        
        if pending_invoices:
            print("   - Creating pending invoices file in vault/Needs_Action/")
    except Exception as e:
        print(f"   [ERROR] Error checking pending invoices: {e}")
        return
    
    print("\n5. Updating Dashboard.md with Odoo data...")
    try:
        result = update_dashboard_with_odoo_data()
        print(f"   [SUCCESS] Dashboard updated: {result['dashboard_updated']}")
        print(f"   [SUCCESS] Invoices file created: {result['invoices_file_created']}")
    except Exception as e:
        print(f"   [ERROR] Error updating dashboard: {e}")
        return
    
    print("\n" + "="*50)
    print("Odoo Integration Task Completed Successfully!")
    print(f"- Connection Status: {'Success' if connection_status else 'Failed'}")
    print(f"- Sales Data Retrieved: ${sales_data['total_sales']:,.2f}")
    print(f"- Customers Retrieved: {len(customers)}")
    print(f"- Pending Invoices: {len(pending_invoices)}")
    print(f"- Dashboard Updated: {result['dashboard_updated']}")
    print(f"- Invoices File Created: {result['invoices_file_created']}")
    print("="*50)


if __name__ == "__main__":
    main()