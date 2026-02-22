"""
Odoo Data Sync Skill
====================
This skill connects to Odoo ERP, fetches business data, and updates the dashboard.
Can be called by the orchestrator to sync data periodically.
"""

import sys
import os

# Add the parent directory to the path so we can import from the root
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from skills.odoo_manager import update_dashboard_with_odoo_data, OdooManager


def sync_odoo_data():
    """
    Synchronize data from Odoo ERP to the dashboard and create pending invoice alerts.
    
    Returns:
        dict: Result of the synchronization
    """
    try:
        # Create Odoo manager instance
        manager = OdooManager()
        
        # Connect to Odoo
        if not manager.connect():
            return {
                'success': False,
                'error': 'Failed to connect to Odoo',
                'connection_status': False,
                'data_fetched': False,
                'dashboard_updated': False,
                'invoices_file_created': False
            }
        
        # Update dashboard with Odoo data
        result = update_dashboard_with_odoo_data()
        
        return {
            'success': True,
            'error': None,
            'connection_status': True,
            'data_fetched': True,
            'dashboard_updated': result['dashboard_updated'],
            'invoices_file_created': result['invoices_file_created'],
            'pending_invoices_count': result['pending_invoices_count'],
            'customer_count': result['customer_count']
        }
        
    except Exception as e:
        return {
            'success': False,
            'error': str(e),
            'connection_status': False,
            'data_fetched': False,
            'dashboard_updated': False,
            'invoices_file_created': False
        }


def get_odoo_sales_data():
    """
    Get current month's sales data from Odoo.
    
    Returns:
        dict: Sales data for current month
    """
    try:
        manager = OdooManager()
        
        if not manager.connect():
            raise Exception("Failed to connect to Odoo")
        
        sales_data = manager.get_current_month_sales()
        return {
            'success': True,
            'data': sales_data,
            'error': None
        }
    except Exception as e:
        return {
            'success': False,
            'data': None,
            'error': str(e)
        }


def get_odoo_pending_invoices():
    """
    Get pending invoices from Odoo.
    
    Returns:
        dict: Pending invoices data
    """
    try:
        manager = OdooManager()
        
        if not manager.connect():
            raise Exception("Failed to connect to Odoo")
        
        pending_invoices = manager.get_pending_invoices()
        return {
            'success': True,
            'data': pending_invoices,
            'error': None
        }
    except Exception as e:
        return {
            'success': False,
            'data': None,
            'error': str(e)
        }


def get_odoo_customers():
    """
    Get customer list from Odoo.
    
    Returns:
        dict: Customer data
    """
    try:
        manager = OdooManager()
        
        if not manager.connect():
            raise Exception("Failed to connect to Odoo")
        
        customers = manager.get_customers(limit=100)
        return {
            'success': True,
            'data': customers,
            'error': None
        }
    except Exception as e:
        return {
            'success': False,
            'data': None,
            'error': str(e)
        }


# For backward compatibility
def run_odoo_sync():
    """
    Legacy function name for orchestrator compatibility.
    """
    return sync_odoo_data()


if __name__ == "__main__":
    # Test the functions
    print("Testing Odoo Data Sync Skill...")
    
    # Test full sync
    result = sync_odoo_data()
    print(f"Sync result: {result}")
    
    # Test individual functions
    sales_result = get_odoo_sales_data()
    print(f"Sales data: {sales_result['data'] if sales_result['success'] else sales_result['error']}")
    
    invoices_result = get_odoo_pending_invoices()
    print(f"Pending invoices: {len(invoices_result['data']) if invoices_result['success'] else invoices_result['error']}")
    
    customers_result = get_odoo_customers()
    print(f"Customers: {len(customers_result['data']) if customers_result['success'] else customers_result['error']}")