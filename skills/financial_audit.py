"""
Financial Audit Skill
=====================
Scans unpaid invoices from Odoo and generates a risk client summary using OpenAI.
Updates the Dashboard.md with the summary.
"""

import os
import sys
from datetime import datetime, timedelta
from dotenv import load_dotenv
from openai import OpenAI

# Load environment variables
load_dotenv()

# Add the project root to the path so we can import modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from odoo_connector import OdooConnector


def generate_risk_client_summary():
    """
    Scans unpaid invoices from Odoo and generates a risk client summary using OpenAI.
    Updates the Dashboard.md with the summary.
    """
    # Initialize OpenAI client
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("Error: OPENAI_API_KEY not found in environment variables.")
        return False
    
    client = OpenAI(api_key=api_key)
    
    # Connect to Odoo
    connector = OdooConnector()
    if not connector.authenticate():
        print("Error: Could not authenticate with Odoo.")
        return False
    
    # Fetch unpaid invoices
    unpaid_invoices = connector.get_unpaid_invoices(limit=100)
    
    if not unpaid_invoices:
        print("No unpaid invoices found in Odoo.")
        
        # Update dashboard with this info
        update_dashboard_with_financial_info([], [], [])
        return True
    
    print(f"Fetched {len(unpaid_invoices)} unpaid invoices from Odoo.")
    
    # Categorize invoices by age
    current_date = datetime.now().date()
    overdue_invoices = []
    risk_clients = []
    
    for invoice in unpaid_invoices:
        invoice_date_str = invoice.get('invoice_date')
        if invoice_date_str:
            try:
                invoice_date = datetime.strptime(invoice_date_str, '%Y-%m-%d').date()
                days_overdue = (current_date - invoice_date).days
                
                # Add days overdue to the invoice data
                invoice['days_overdue'] = days_overdue
                
                if days_overdue > 0:
                    overdue_invoices.append(invoice)
                    
                    # Identify risk clients (overdue by more than 30 days)
                    if days_overdue > 30:
                        risk_clients.append({
                            'invoice': invoice,
                            'days_overdue': days_overdue
                        })
                        
            except ValueError:
                # Skip invoices with invalid date format
                continue
    
    # Generate risk client summary using OpenAI
    if risk_clients:
        # Prepare data for OpenAI
        risk_data = []
        for risk_client in risk_clients:
            invoice = risk_client['invoice']
            partner_info = invoice.get('partner_id', [])
            customer_name = partner_info[1] if partner_info else "Unknown"
            
            risk_data.append({
                'customer': customer_name,
                'invoice_number': invoice.get('name', 'N/A'),
                'amount': invoice.get('amount_residual', 0),
                'days_overdue': risk_client['days_overdue'],
                'invoice_date': invoice.get('invoice_date', 'N/A')
            })
        
        # Prepare prompt for OpenAI
        prompt = f"""
Based on the following overdue invoices, write a professional risk client summary:

{risk_data}

The summary should include:
1. An overview of the risk situation
2. The most concerning clients/invoices
3. Recommended actions to address the risks
4. Potential impact on cash flow

Keep the summary concise but informative, suitable for executive review.
"""
        
        try:
            response = client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": "You are a financial analyst providing risk assessment reports."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.5,
                max_tokens=1000
            )
            
            risk_summary = response.choices[0].message.content
            
        except Exception as e:
            print(f"Error generating risk client summary with OpenAI: {e}")
            risk_summary = "Error generating summary with AI."
    else:
        risk_summary = "No high-risk clients identified (no invoices overdue by more than 30 days)."
    
    # Update dashboard with financial information
    update_dashboard_with_financial_info(unpaid_invoices, overdue_invoices, risk_clients, risk_summary)
    
    return True


def update_dashboard_with_financial_info(unpaid_invoices, overdue_invoices, risk_clients, risk_summary=None):
    """
    Updates the Dashboard.md with financial information.
    """
    dashboard_path = os.path.join(os.path.dirname(__file__), '..', 'Dashboard.md')
    
    with open(dashboard_path, 'r', encoding='utf-8') as f:
        dashboard_content = f.read()
    
    # Remove any existing Financial Audit sections
    start_marker = "## Financial Audit"
    end_marker = "## Core Files"
    
    # Find the start of any existing Financial Audit section
    start_pos = dashboard_content.find(start_marker)
    if start_pos != -1:
        # Find the next section marker after the Financial Audit section
        end_pos = dashboard_content.find(end_marker, start_pos)
        if end_pos != -1:
            # Remove the existing Financial Audit section
            dashboard_content = dashboard_content[:start_pos] + dashboard_content[end_pos:]
    
    # Find the position to insert Financial Audit data (before the Core Files section)
    insertion_point = dashboard_content.find('\n## Core Files')
    if insertion_point == -1:
        insertion_point = len(dashboard_content)
    
    # Prepare Financial Audit section
    financial_audit_section = f"""
## Financial Audit
Last Updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

### Unpaid Invoices Summary
- Total Unpaid Invoices: {len(unpaid_invoices)}
- Overdue Invoices: {len(overdue_invoices)}
- High-Risk Clients (Over 30 days): {len(risk_clients)}

### Risk Client Summary
{risk_summary or 'No risk summary available.'}

### Recent Unpaid Invoices
"""
    
    # Add details of recent unpaid invoices
    for invoice in unpaid_invoices[:5]:  # Show first 5 unpaid invoices
        partner_info = invoice.get('partner_id', [])
        customer_name = partner_info[1] if partner_info else "Unknown"
        invoice_number = invoice.get('name', 'N/A')
        amount = invoice.get('amount_residual', 0)
        date = invoice.get('invoice_date', 'N/A')
        
        financial_audit_section += f"- **{invoice_number}** for **{customer_name}** - ${amount:,.2f} (Date: {date})\n"
    
    # Insert the Financial Audit section
    updated_content = (
        dashboard_content[:insertion_point] + 
        financial_audit_section + 
        dashboard_content[insertion_point:]
    )
    
    # Write back to dashboard
    with open(dashboard_path, 'w', encoding='utf-8') as f:
        f.write(updated_content)
    
    print(f"Dashboard updated with financial audit information. Last updated: {datetime.now()}")


if __name__ == "__main__":
    print("Generating financial audit summary...")
    success = generate_risk_client_summary()
    if success:
        print("Financial audit summary generation completed successfully!")
    else:
        print("Financial audit summary generation failed.")