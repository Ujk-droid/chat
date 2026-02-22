#!/usr/bin/env python3
"""
Create Hackathon Invoices in Odoo
==================================

Creates 3 real invoice records:
1. Paid Invoice - Nexus Dynamics $500 (Posted)
2. Draft Invoice - Stellar Solutions $1200 (Draft)
3. Draft Invoice - Vertex Interactive $1200 (Draft)

Total Pending Revenue: $2400
"""

import os
import sys
from datetime import datetime

# Add the current directory to the path to import odoo_connector
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from odoo_connector import OdooConnector


def create_or_find_partner(connector, name, email=None, is_company=True):
    """Find or create a business partner in Odoo."""
    print(f"  Searching for partner '{name}'...")
    domain = [['name', '=', name]]
    partners = connector.execute('res.partner', 'search_read', domain, fields=['id', 'name', 'email'])
    
    if partners:
        print(f"  Partner found with ID: {partners[0]['id']}")
        return partners[0]['id']
    
    # Create new partner
    print(f"  Partner not found. Creating new partner...")
    partner_vals = {
        'name': name,
        'is_company': is_company,
    }
    if email:
        partner_vals['email'] = email
    
    partner_id = connector.execute('res.partner', 'create', partner_vals)
    if partner_id:
        print(f"  Partner created with ID: {partner_id}")
    return partner_id


def create_invoice(connector, partner_id, amount, invoice_type='out_invoice', state='draft', description='Services'):
    """Create an invoice in Odoo."""
    invoice_vals = {
        'partner_id': partner_id,
        'move_type': invoice_type,
        'state': state,
        'invoice_date': datetime.now().strftime('%Y-%m-%d'),
        'invoice_line_ids': [(0, 0, {
            'name': description,
            'quantity': 1,
            'price_unit': amount,
        })],
    }
    
    invoice_id = connector.execute('account.move', 'create', invoice_vals)
    return invoice_id


def post_invoice(connector, invoice_id):
    """Post/validate an invoice to move it from Draft to Posted."""
    try:
        connector.execute('account.move', 'action_post', [invoice_id])
        print(f"  Invoice {invoice_id} posted successfully!")
        return True
    except Exception as e:
        print(f"  Error posting invoice: {e}")
        return False


def get_invoice_details(connector, invoice_id):
    """Get invoice details."""
    invoice = connector.execute('account.move', 'read', [invoice_id], 
                                fields=['name', 'partner_id', 'amount_total', 'state', 'invoice_date'])
    if invoice:
        return invoice[0]
    return None


def main():
    print("=" * 60)
    print("Creating Hackathon Invoices in Odoo")
    print("=" * 60)
    
    # Connect to Odoo
    print("\nConnecting to Odoo...")
    connector = OdooConnector()
    
    if not connector.authenticate():
        print("\n❌ Failed to authenticate with Odoo!")
        print("Please check your credentials in the .env file.")
        return None
    
    print(f"[OK] Connected to Odoo as UID: {connector.uid}")
    print(f"  Database: {connector.db}")
    print(f"  URL: {connector.url}")
    
    results = {
        'invoices': [],
        'total_paid': 0,
        'total_pending': 0,
    }
    
    # Invoice 1: Nexus Dynamics - $500 - Posted/Paid
    print("\n" + "-" * 60)
    print("Invoice 1: Nexus Dynamics - $500 (Posted/Paid)")
    print("-" * 60)
    nexus_id = create_or_find_partner(connector, "Nexus Dynamics", "contact@nexusdynamics.com")
    if nexus_id:
        inv1_id = create_invoice(connector, nexus_id, 500.00, 'out_invoice', 'draft', 
                                "Cloud Migration Services - Success Story")
        if inv1_id:
            if post_invoice(connector, inv1_id):
                details = get_invoice_details(connector, inv1_id)
                results['invoices'].append({
                    'id': inv1_id,
                    'name': details.get('name', 'INV/2026/00001'),
                    'client': 'Nexus Dynamics',
                    'amount': 500.00,
                    'status': 'Posted/Paid',
                })
                results['total_paid'] += 500.00
                print(f"  [OK] Created: {details.get('name')} - ${500.00} - Posted")
    
    # Invoice 2: Stellar Solutions - $1200 - Draft
    print("\n" + "-" * 60)
    print("Invoice 2: Stellar Solutions - $1200 (Draft)")
    print("-" * 60)
    stellar_id = create_or_find_partner(connector, "Stellar Solutions", "contact@stellarsolutions.com")
    if stellar_id:
        inv2_id = create_invoice(connector, stellar_id, 1200.00, 'out_invoice', 'draft',
                                "Business Consulting Services")
        if inv2_id:
            details = get_invoice_details(connector, inv2_id)
            results['invoices'].append({
                'id': inv2_id,
                'name': details.get('name', 'INV/2026/00002'),
                'client': 'Stellar Solutions',
                'amount': 1200.00,
                'status': 'Draft',
            })
            results['total_pending'] += 1200.00
            print(f"  [OK] Created: {details.get('name')} - ${1200.00} - Draft")
    
    # Invoice 3: Vertex Interactive - $1200 - Draft
    print("\n" + "-" * 60)
    print("Invoice 3: Vertex Interactive - $1200 (Draft)")
    print("-" * 60)
    vertex_id = create_or_find_partner(connector, "Vertex Interactive", "contact@vertexinteractive.com")
    if vertex_id:
        inv3_id = create_invoice(connector, vertex_id, 1200.00, 'out_invoice', 'draft',
                                "Digital Transformation Consulting")
        if inv3_id:
            details = get_invoice_details(connector, inv3_id)
            results['invoices'].append({
                'id': inv3_id,
                'name': details.get('name', 'INV/2026/00003'),
                'client': 'Vertex Interactive',
                'amount': 1200.00,
                'status': 'Draft',
            })
            results['total_pending'] += 1200.00
            print(f"  [OK] Created: {details.get('name')} - ${1200.00} - Draft")
    
    # Summary
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print(f"Total Invoices Created: {len(results['invoices'])}")
    print(f"Total Paid: ${results['total_paid']:.2f}")
    print(f"Total Pending: ${results['total_pending']:.2f}")
    print(f"Grand Total: ${results['total_paid'] + results['total_pending']:.2f}")
    print("\nInvoices:")
    for inv in results['invoices']:
        print(f"  - {inv['name']}: {inv['client']} - ${inv['amount']:.2f} ({inv['status']})")
    
    return results


if __name__ == "__main__":
    results = main()
    if results:
        print("\n[SUCCESS] Invoice creation completed successfully!")
        # Save results to a file for reference
        output_file = os.path.join(os.path.dirname(__file__), "invoice_results.json")
        import json
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        print(f"  Results saved to: {output_file}")
    else:
        print("\n[FAILED] Invoice creation failed!")
        sys.exit(1)
