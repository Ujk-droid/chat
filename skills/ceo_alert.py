"""
CEO Alert Skill
===============
Checks for invoices overdue by more than 30 days and sends WhatsApp alerts via Twilio.
"""

import os
import sys
from datetime import datetime, timedelta
from dotenv import load_dotenv
from twilio.rest import Client

# Load environment variables
load_dotenv()

# Add the project root to the path so we can import modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from odoo_connector import OdooConnector


def check_overdue_invoices_and_alert():
    """
    Checks for invoices overdue by more than 30 days and sends WhatsApp alerts via Twilio.
    """
    # Connect to Odoo
    connector = OdooConnector()
    if not connector.authenticate():
        print("Error: Could not authenticate with Odoo.")
        return False
    
    # Fetch unpaid invoices
    unpaid_invoices = connector.get_unpaid_invoices(limit=100)
    
    if not unpaid_invoices:
        print("No unpaid invoices found in Odoo.")
        return True  # Not an error, just no overdue invoices
    
    print(f"Fetched {len(unpaid_invoices)} unpaid invoices from Odoo.")
    
    # Identify invoices overdue by more than 30 days
    current_date = datetime.now().date()
    overdue_invoices = []
    
    for invoice in unpaid_invoices:
        invoice_date_str = invoice.get('invoice_date')
        if invoice_date_str:
            try:
                invoice_date = datetime.strptime(invoice_date_str, '%Y-%m-%d').date()
                days_overdue = (current_date - invoice_date).days
                
                if days_overdue > 30:
                    invoice['days_overdue'] = days_overdue
                    overdue_invoices.append(invoice)
                    
            except ValueError:
                # Skip invoices with invalid date format
                continue
    
    if not overdue_invoices:
        print("No invoices are overdue by more than 30 days.")
        return True
    
    print(f"Found {len(overdue_invoices)} invoices overdue by more than 30 days.")
    
    # Send WhatsApp alerts for each overdue invoice
    twilio_sid = os.getenv("TWILIO_ACCOUNT_SID")
    twilio_token = os.getenv("TWILIO_AUTH_TOKEN")
    whatsapp_number = os.getenv("TWILIO_WHATSAPP_NUMBER")
    ceo_phone = os.getenv("CEO_PHONE_NUMBER")
    
    if not all([twilio_sid, twilio_token, whatsapp_number, ceo_phone]):
        print("Error: Missing Twilio credentials in environment variables.")
        print("Please check TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_WHATSAPP_NUMBER, and CEO_PHONE_NUMBER.")
        return False
    
    # Initialize Twilio client
    client = Client(twilio_sid, twilio_token)
    
    # Send alerts for each overdue invoice
    for invoice in overdue_invoices:
        partner_info = invoice.get('partner_id', [])
        customer_name = partner_info[1] if partner_info else "Unknown Customer"
        invoice_number = invoice.get('name', 'N/A')
        amount = invoice.get('amount_residual', 0)
        days_overdue = invoice.get('days_overdue', 0)
        invoice_date = invoice.get('invoice_date', 'N/A')
        
        # Create the alert message
        message_body = f"""🚨 OVERDUE INVOICE ALERT 🚨

Invoice: {invoice_number}
Customer: {customer_name}
Amount: ${amount:,.2f}
Date: {invoice_date}
Days Overdue: {days_overdue}

Action Required: Follow up on this overdue payment immediately.

Sent on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""
        
        try:
            # Send WhatsApp message
            message = client.messages.create(
                body=message_body,
                from_=whatsapp_number,
                to=ceo_phone
            )
            
            print(f"WhatsApp alert sent for invoice {invoice_number}. Message SID: {message.sid}")
            
        except Exception as e:
            print(f"Error sending WhatsApp alert for invoice {invoice_number}: {e}")
            continue
    
    return True


if __name__ == "__main__":
    print("Checking for overdue invoices and sending CEO alerts...")
    success = check_overdue_invoices_and_alert()
    if success:
        print("CEO alert process completed successfully!")
    else:
        print("CEO alert process encountered issues.")