#!/usr/bin/env python3
"""
Create Customer Invoice in Odoo
===============================

This script creates a customer invoice in Odoo with the following details:
- Customer: 'Test Hackathon Client'
- Product: 'Standard delivery'
- Quantity: 1
- Unit Price: 500
- Invoice Date: '2025-11-15'
- Due Date: '2025-11-20'

After creating the draft, it confirms/validates the invoice so it moves from 'Draft' to 'Posted' status.
"""

import os
import sys
from datetime import datetime

# Add the current directory to the path to import odoo_connector
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from odoo_connector import OdooConnector


def create_customer_invoice():
    """Create a customer invoice in Odoo with specified details."""
    
    print("Connecting to Odoo...")
    connector = OdooConnector()
    
    if not connector.authenticate():
        print("Failed to authenticate with Odoo. Please check your credentials in the .env file.")
        return False
    
    print("Successfully connected to Odoo!")
    
    # Step 1: Search for or create the customer "Test Hackathon Client"
    print("\nStep 1: Searching for customer 'Test Hackathon Client'...")
    customer_domain = [['name', '=', 'Test Hackathon Client']]
    customers = connector.get_contacts(domain=customer_domain)
    
    if customers:
        customer_id = customers[0]['id']
        print(f"Customer found with ID: {customer_id}")
    else:
        print("Customer not found. Creating new customer...")
        customer_id = connector.create_contact(
            name='Test Hackathon Client',
            is_company=True
        )
        
        if not customer_id:
            print("Failed to create customer.")
            return False
        
        print(f"Customer created with ID: {customer_id}")
    
    # Step 2: Search for or create the product "Standard delivery"
    print("\nStep 2: Searching for product 'Standard delivery'...")
    product_domain = [['name', '=', 'Standard delivery']]
    products = connector.get_products(domain=product_domain)
    
    if products:
        product_id = products[0]['id']
        print(f"Product found with ID: {product_id}")
        
        # Update the product price if needed
        connector.execute('product.product', 'write', [product_id], {
            'list_price': 500.0
        })
    else:
        print("Product not found. Creating new product...")
        product_id = connector.execute('product.product', 'create', {
            'name': 'Standard delivery',
            'list_price': 500.0,
            'type': 'service',  # Service type is appropriate for delivery
            'taxes_id': [],  # No taxes for this example
        })
        
        if not product_id:
            print("Failed to create product.")
            return False
        
        print(f"Product created with ID: {product_id}")
    
    # Step 3: Create the invoice with specified details
    print("\nStep 3: Creating customer invoice...")
    
    invoice_vals = {
        'partner_id': customer_id,
        'move_type': 'out_invoice',  # Customer invoice
        'invoice_date': '2025-11-15',
        'invoice_payment_term_id': False,  # No payment terms
        'date': '2025-11-20',  # Due date
        'invoice_line_ids': [(0, 0, {
            'product_id': product_id,
            'name': 'Standard delivery',
            'quantity': 1,
            'price_unit': 500.0,
            'account_id': 1,  # Default account, will be auto-set by Odoo if not provided
        })]
    }
    
    invoice_id = connector.execute('account.move', 'create', invoice_vals)
    
    if not invoice_id:
        print("Failed to create invoice.")
        return False
    
    print(f"Invoice created with ID: {invoice_id}")
    
    # Step 4: Validate/Post the invoice to move from Draft to Posted status
    print("\nStep 4: Validating/Posting the invoice...")
    
    try:
        # Call the action_post method to validate and post the invoice
        result = connector.execute('account.move', 'action_post', [invoice_id])
        print(f"Invoice {invoice_id} validated and posted successfully!")
        
        # Verify the invoice status
        invoice = connector.execute('account.move', 'read', [invoice_id], 
                                  fields=['state', 'name', 'amount_total'])
        if invoice:
            invoice_info = invoice[0]
            print(f"Invoice details:")
            print(f"  - Number: {invoice_info['name']}")
            print(f"  - Amount: {invoice_info['amount_total']}")
            print(f"  - Status: {invoice_info['state']}")
            
            if invoice_info['state'] == 'posted':
                print("[SUCCESS] Invoice successfully moved to 'Posted' status!")
                return True
            else:
                print(f"[WARNING] Invoice status is {invoice_info['state']}, not 'Posted'")
                return False
        else:
            print("Could not retrieve invoice details after posting.")
            return False
            
    except Exception as e:
        print(f"Error validating/posting invoice: {e}")
        return False


if __name__ == "__main__":
    print("Creating customer invoice in Odoo...")
    success = create_customer_invoice()
    
    if success:
        print("\nCustomer invoice created and validated successfully!")
        print("The invoice is now in 'Posted' status and can be used for testing overdue payment notifications.")
    else:
        print("\nFailed to create or validate the customer invoice.")
        sys.exit(1)