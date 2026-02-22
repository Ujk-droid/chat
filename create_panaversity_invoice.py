#!/usr/bin/env python3
"""
Create Panaversity Partner and Draft Invoice in Odoo
"""
import xmlrpc.client
import os
from dotenv import load_dotenv

load_dotenv()

# Odoo Configuration
ODOO_URL = os.getenv("ODOO_URL", "https://aiagent2.odoo.com")
ODOO_DB = os.getenv("ODOO_DB", "aiagent2")
ODOO_USERNAME = os.getenv("ODOO_USERNAME")
ODOO_PASSWORD = os.getenv("ODOO_PASSWORD")

print(f"Connecting to Odoo: {ODOO_URL}")
print(f"Database: {ODOO_DB}")

# Connect to Odoo
common = xmlrpc.client.ServerProxy(f'{ODOO_URL}/xmlrpc/2/common')
uid = common.authenticate(ODOO_DB, ODOO_USERNAME, ODOO_PASSWORD, {})

if not uid:
    print("Authentication failed! Check credentials.")
    exit(1)

print(f"Authenticated as UID: {uid}")

# Get models endpoint
models = xmlrpc.client.ServerProxy(f'{ODOO_URL}/xmlrpc/2/object')

# ============================================
# STEP 1: Check if Panaversity partner exists
# ============================================
print("\nSearching for partner 'Panaversity'...")

partner_domain = [['name', 'ilike', 'Panaversity']]
partner_ids = models.execute_kw(
    ODOO_DB, uid, ODOO_PASSWORD,
    'res.partner', 'search', [partner_domain]
)

if partner_ids:
    print(f"Partner 'Panaversity' already exists with ID: {partner_ids[0]}")
    partner_id = partner_ids[0]
    
    # Get partner details (without company_type field)
    partner_data = models.execute_kw(
        ODOO_DB, uid, ODOO_PASSWORD,
        'res.partner', 'read', [partner_ids],
        {'fields': ['name', 'email', 'phone']}
    )
    print(f"   Name: {partner_data[0].get('name')}")
    print(f"   Email: {partner_data[0].get('email', 'N/A')}")
    print(f"   Phone: {partner_data[0].get('phone', 'N/A')}")
else:
    print("Partner 'Panaversity' not found. Creating new partner...")
    
    # Create Panaversity as a company (minimal fields to avoid errors)
    partner_vals = {
        'name': 'Panaversity',
    }
    
    partner_id = models.execute_kw(
        ODOO_DB, uid, ODOO_PASSWORD,
        'res.partner', 'create', [partner_vals]
    )
    print(f"Partner 'Panaversity' created with ID: {partner_id}")

# ============================================
# STEP 2: Create Draft Invoice
# ============================================
print("\nCreating draft invoice for 15,000 PKR...")

# First, check if account.move model exists
model_check = models.execute_kw(
    ODOO_DB, uid, ODOO_PASSWORD,
    'account.move', 'search', [[]],
    {'limit': 1}
)

if model_check is None:
    print("account.move model not available. Invoicing module may not be installed.")
    exit(1)

# Check for existing invoices to get sequence
invoice_domain = [['move_type', '=', 'out_invoice']]
existing_invoices = models.execute_kw(
    ODOO_DB, uid, ODOO_PASSWORD,
    'account.move', 'search', [invoice_domain],
    {'limit': 5, 'order': 'id desc'}
)

if existing_invoices:
    print(f"   Found {len(existing_invoices)} existing invoices")

# Create the draft invoice
invoice_vals = {
    'move_type': 'out_invoice',
    'partner_id': partner_id,
    'invoice_line_ids': [(0, 0, {
        'name': 'AI Hackathon Consultation',
        'quantity': 1,
        'price_unit': 15000.00,
    })],
    'narration': 'Invoice for AI Hackathon Consultation services',
    'state': 'draft',  # Explicitly set as draft
}

try:
    invoice_id = models.execute_kw(
        ODOO_DB, uid, ODOO_PASSWORD,
        'account.move', 'create', [invoice_vals]
    )
    
    print(f"Draft invoice created with ID: {invoice_id}")
    
    # Read back the invoice to confirm
    invoice_data = models.execute_kw(
        ODOO_DB, uid, ODOO_PASSWORD,
        'account.move', 'read', [[invoice_id]],
        {'fields': ['name', 'partner_id', 'amount_total', 'state', 'invoice_date']}
    )
    
    if invoice_data:
        inv = invoice_data[0]
        partner_name = inv.get('partner_id', [None, 'Unknown'])[1] if isinstance(inv.get('partner_id'), list) else 'Unknown'
        
        print("\n" + "="*60)
        print("INVOICE CREATED SUCCESSFULLY")
        print("="*60)
        print(f"   Invoice ID: {invoice_id}")
        print(f"   Invoice Number: {inv.get('name', 'Draft')}")
        print(f"   Customer: {partner_name}")
        print(f"   Amount: {inv.get('amount_total', 15000.00):,.2f} PKR")
        print(f"   Status: {inv.get('state', 'draft').upper()}")
        print(f"   Description: AI Hackathon Consultation")
        print("="*60)
        print("\nInvoice is in DRAFT state. You can review and validate it in Odoo.")
        
except Exception as e:
    print(f"Error creating invoice: {e}")
    import traceback
    traceback.print_exc()

print("\nDone!")
