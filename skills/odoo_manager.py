"""
Odoo Manager Skill
==================
Handles Odoo ERP connections and data retrieval operations.
"""

import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Import the Odoo connector
from odoo_connector import OdooConnector


class OdooManager:
    """
    Manages Odoo ERP connections and data operations.
    """

    def __init__(self):
        self.connector = OdooConnector()
        self.authenticated = False

    def connect(self) -> bool:
        """
        Establish connection to Odoo ERP.
        
        Returns:
            bool: True if connection successful
        """
        self.authenticated = self.connector.authenticate()
        return self.authenticated

    def get_current_month_sales(self) -> Dict:
        """
        Fetch current month's total sales.
        
        Returns:
            Dict: Sales data for current month
        """
        if not self.authenticated:
            raise Exception("Not connected to Odoo. Call connect() first.")

        # Calculate current month's date range
        today = datetime.today()
        start_of_month = today.replace(day=1)
        
        # Format dates for Odoo
        start_date = start_of_month.strftime('%Y-%m-%d')
        end_date = today.strftime('%Y-%m-%d')

        # Search for sales orders in the current month
        domain = [
            ['date_order', '>=', start_date],
            ['date_order', '<=', end_date],
            ['state', 'in', ['sale', 'done']]  # Confirmed and delivered orders
        ]

        sales_orders = self.connector.get_sales_orders(
            domain=domain,
            fields=['name', 'date_order', 'amount_total', 'partner_id', 'state'],
            limit=1000
        )

        # Calculate total sales
        total_sales = sum(order.get('amount_total', 0) for order in sales_orders)
        
        # Get unique customers
        customer_ids = set()
        for order in sales_orders:
            partner_info = order.get('partner_id', [])
            if partner_info and len(partner_info) > 0:
                customer_ids.add(partner_info[0])  # partner_id is a tuple (id, name)

        return {
            'total_sales': total_sales,
            'order_count': len(sales_orders),
            'customer_count': len(customer_ids),
            'start_date': start_date,
            'end_date': end_date,
            'sales_orders': sales_orders
        }

    def get_customers(self, limit: int = 100) -> List[Dict]:
        """
        Fetch customer list from Odoo.
        
        Args:
            limit: Maximum number of customers to return
            
        Returns:
            List[Dict]: Customer data
        """
        if not self.authenticated:
            raise Exception("Not connected to Odoo. Call connect() first.")

        # Domain to get only customers (not suppliers)
        domain = [
            ['customer_rank', '>', 0],  # Only customers
            ['is_company', '=', True]   # Only companies (optional filter)
        ]

        customers = self.connector.get_contacts(
            domain=domain,
            fields=['name', 'email', 'phone', 'street', 'city', 'country_id', 'customer_rank'],
            limit=limit
        )

        return customers

    def get_pending_invoices(self) -> List[Dict]:
        """
        Fetch pending invoices from Odoo.
        
        Returns:
            List[Dict]: Pending invoice data
        """
        if not self.authenticated:
            raise Exception("Not connected to Odoo. Call connect() first.")

        # Get unpaid/pending invoices
        pending_invoices = self.connector.get_unpaid_invoices(limit=100)

        return pending_invoices

    def format_sales_report(self, sales_data: Dict) -> str:
        """
        Format sales data into a readable report.
        
        Args:
            sales_data: Sales data dictionary
            
        Returns:
            str: Formatted sales report
        """
        report = f"""# Current Month Sales Report
**Period:** {sales_data['start_date']} to {sales_data['end_date']}
**Total Sales:** ${sales_data['total_sales']:,.2f}
**Number of Orders:** {sales_data['order_count']}
**Number of Customers:** {sales_data['customer_count']}

## Top Orders:
"""
        # Sort orders by amount and show top 10
        sorted_orders = sorted(
            sales_data['sales_orders'], 
            key=lambda x: x.get('amount_total', 0), 
            reverse=True
        )[:10]

        for i, order in enumerate(sorted_orders, 1):
            partner_info = order.get('partner_id', [])
            customer_name = partner_info[1] if partner_info else "Unknown"
            report += f"{i}. **{order['name']}** - ${order['amount_total']:,.2f} - {customer_name}\n"

        return report

    def format_customer_list(self, customers: List[Dict]) -> str:
        """
        Format customer list into a readable report.
        
        Args:
            customers: List of customer dictionaries
            
        Returns:
            str: Formatted customer list
        """
        report = "# Customer List\n"
        report += "| Name | Email | Phone | City |\n"
        report += "|------|-------|-------|------|\n"

        for customer in customers:
            name = customer.get('name', 'N/A')
            email = customer.get('email', 'N/A')
            phone = customer.get('phone', 'N/A')
            city = customer.get('city', 'N/A')
            
            report += f"| {name} | {email} | {phone} | {city} |\n"

        return report

    def format_pending_invoices(self, invoices: List[Dict]) -> str:
        """
        Format pending invoices into a readable report.
        
        Args:
            invoices: List of invoice dictionaries
            
        Returns:
            str: Formatted pending invoices report
        """
        if not invoices:
            return "# Pending Invoices\n\nNo pending invoices found.\n"

        report = "# Pending Invoices\n"
        report += "| Invoice Number | Customer | Date | Total | Due |\n"
        report += "|--------------|----------|------|-------|-----|\n"

        for invoice in invoices:
            name = invoice.get('name', 'N/A')
            partner_info = invoice.get('partner_id', [])
            customer_name = partner_info[1] if partner_info else "Unknown"
            date = invoice.get('invoice_date', 'N/A')
            total = invoice.get('amount_total', 0)
            residual = invoice.get('amount_residual', 0)
            
            report += f"| {name} | {customer_name} | {date} | ${total:,.2f} | ${residual:,.2f} |\n"

        return report


def get_current_month_sales() -> Dict:
    """
    Public function to get current month's sales from Odoo.
    
    Returns:
        Dict: Sales data for current month
    """
    manager = OdooManager()
    if manager.connect():
        return manager.get_current_month_sales()
    else:
        raise Exception("Failed to connect to Odoo")


def get_customers(limit: int = 100) -> List[Dict]:
    """
    Public function to get customer list from Odoo.
    
    Args:
        limit: Maximum number of customers to return
        
    Returns:
        List[Dict]: Customer data
    """
    manager = OdooManager()
    if manager.connect():
        return manager.get_customers(limit)
    else:
        raise Exception("Failed to connect to Odoo")


def get_pending_invoices() -> List[Dict]:
    """
    Public function to get pending invoices from Odoo.
    
    Returns:
        List[Dict]: Pending invoice data
    """
    manager = OdooManager()
    if manager.connect():
        return manager.get_pending_invoices()
    else:
        raise Exception("Failed to connect to Odoo")


def update_dashboard_with_odoo_data():
    """
    Fetch Odoo data and update the dashboard.
    """
    manager = OdooManager()

    if not manager.connect():
        raise Exception("Failed to connect to Odoo")

    # Get sales data
    sales_data = manager.get_current_month_sales()
    sales_report = manager.format_sales_report(sales_data)

    # Get customer data
    customers = manager.get_customers(limit=10)
    customer_report = manager.format_customer_list(customers)

    # Update Dashboard.md
    dashboard_path = os.path.join(os.path.dirname(__file__), '..', 'Dashboard.md')

    with open(dashboard_path, 'r', encoding='utf-8') as f:
        dashboard_content = f.read()

    # Remove any existing Odoo ERP Data sections
    start_marker = "## Odoo ERP Data"
    end_marker = "## Core Files"
    
    # Find the start of any existing Odoo section
    start_pos = dashboard_content.find(start_marker)
    if start_pos != -1:
        # Find the next section marker after the Odoo section
        end_pos = dashboard_content.find(end_marker, start_pos)
        if end_pos != -1:
            # Remove the existing Odoo section
            dashboard_content = dashboard_content[:start_pos] + dashboard_content[end_pos:]

    # Find the position to insert Odoo data (before the Core Files section)
    insertion_point = dashboard_content.find('\n## Core Files')
    if insertion_point == -1:
        insertion_point = len(dashboard_content)

    # Prepare Odoo data section
    odoo_section = f"""
## Odoo ERP Data
Last Updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

{sales_report}

{customer_report}
"""

    # Insert the Odoo section
    updated_content = (
        dashboard_content[:insertion_point] +
        odoo_section +
        dashboard_content[insertion_point:]
    )

    # Write back to dashboard
    with open(dashboard_path, 'w', encoding='utf-8') as f:
        f.write(updated_content)

    print(f"Dashboard updated with Odoo data. Last updated: {datetime.now()}")

    # Check for pending invoices and create file if any exist
    pending_invoices = manager.get_pending_invoices()
    if pending_invoices:
        invoice_report = manager.format_pending_invoices(pending_invoices)

        # Create markdown file in Needs_Action folder
        needs_action_dir = os.path.join(os.path.dirname(__file__), '..', 'vault', 'Needs_Action')
        invoice_file_path = os.path.join(needs_action_dir, f'pending_invoices_{datetime.now().strftime("%Y%m%d_%H%M%S")}.md')

        with open(invoice_file_path, 'w', encoding='utf-8') as f:
            f.write(f"""---
created: {datetime.now().strftime('%Y-%m-%d')}
priority: high
status: pending
source: odoo
---

{invoice_report}

## Action Required
Review and process these pending invoices in Odoo.
""")
        
        print(f"Created pending invoices file: {invoice_file_path}")
    
    return {
        'sales_data': sales_data,
        'customer_count': len(customers),
        'pending_invoices_count': len(pending_invoices),
        'dashboard_updated': True,
        'invoices_file_created': bool(pending_invoices)
    }


if __name__ == "__main__":
    # Test the Odoo manager
    print("Testing Odoo Manager...")
    
    manager = OdooManager()
    
    if manager.connect():
        print("✓ Successfully connected to Odoo")
        
        # Test getting current month sales
        print("\n--- Current Month Sales ---")
        try:
            sales_data = manager.get_current_month_sales()
            print(f"Total Sales: ${sales_data['total_sales']:,.2f}")
            print(f"Order Count: {sales_data['order_count']}")
            print(f"Customer Count: {sales_data['customer_count']}")
        except Exception as e:
            print(f"Error getting sales data: {e}")
        
        # Test getting customers
        print("\n--- Customers ---")
        try:
            customers = manager.get_customers(limit=5)
            print(f"Retrieved {len(customers)} customers")
            for customer in customers[:3]:  # Show first 3
                print(f"  - {customer.get('name', 'N/A')}")
        except Exception as e:
            print(f"Error getting customers: {e}")
        
        # Test getting pending invoices
        print("\n--- Pending Invoices ---")
        try:
            pending_invoices = manager.get_pending_invoices()
            print(f"Found {len(pending_invoices)} pending invoices")
            for invoice in pending_invoices[:3]:  # Show first 3
                print(f"  - {invoice.get('name', 'N/A')}: ${invoice.get('amount_residual', 0):,.2f}")
        except Exception as e:
            print(f"Error getting pending invoices: {e}")
        
        # Test updating dashboard
        print("\n--- Updating Dashboard ---")
        try:
            result = update_dashboard_with_odoo_data()
            print(f"Dashboard updated: {result['dashboard_updated']}")
            print(f"Invoices file created: {result['invoices_file_created']}")
        except Exception as e:
            print(f"Error updating dashboard: {e}")
    else:
        print("✗ Failed to connect to Odoo")