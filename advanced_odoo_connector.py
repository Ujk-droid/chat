"""
Advanced Odoo ERP Connector
===========================
Handles all communication with Odoo ERP for business data, invoices,
contacts, and workflow logging.

This version fixes the connection issues by properly handling redirects
using a custom XML-RPC transport that follows redirects.
"""

import os
import json
import xmlrpc.client
from datetime import datetime
from typing import Optional, Dict, Any, List
from dotenv import load_dotenv
import requests
from urllib.parse import urljoin, urlparse
from xmlrpc.client import Transport


class RedirectTransport(Transport):
    """
    Custom XML-RPC transport that handles redirects properly.
    """
    def request(self, host, handler, request_body, verbose=False):
        # Construct the full URL
        url = f'https://{host}{handler}'
        
        # Make the request with redirect handling
        response = requests.post(
            url,
            data=request_body,
            headers={'Content-Type': 'text/xml'},
            allow_redirects=True,
            timeout=30
        )
        
        # Raise an exception if the request failed
        response.raise_for_status()
        
        # Return the response content
        return self.parse_response(response.content)


class AdvancedOdooConnector:
    """
    Advanced connector for Odoo ERP operations.
    Handles authentication and CRUD operations via XML-RPC with proper redirect handling.
    """

    def __init__(self):
        self.url = os.getenv("ODOO_URL", "https://aiagent2.odoo.com")
        self.db = os.getenv("ODOO_DB", "aiagent2")
        self.username = os.getenv("ODOO_USERNAME")
        self.password = os.getenv("ODOO_PASSWORD")
        self.uid = None
        self._common = None
        self._models = None

    def _get_common(self):
        """Get common endpoint for authentication with redirect handling."""
        if self._common is None:
            # Extract hostname from the URL
            parsed_url = urlparse(self.url)
            hostname = parsed_url.netloc
            
            # Use the custom transport that handles redirects
            transport = RedirectTransport()
            self._common = xmlrpc.client.ServerProxy(
                f'https://{hostname}/xmlrpc/2/common',
                transport=transport,
                allow_none=True
            )
        return self._common

    def _get_models(self):
        """Get models endpoint for CRUD operations with redirect handling."""
        if self._models is None:
            # Extract hostname from the URL
            parsed_url = urlparse(self.url)
            hostname = parsed_url.netloc
            
            # Use the custom transport that handles redirects
            transport = RedirectTransport()
            self._models = xmlrpc.client.ServerProxy(
                f'https://{hostname}/xmlrpc/2/object',
                transport=transport,
                allow_none=True
            )
        return self._models

    def authenticate(self) -> bool:
        """
        Authenticate with Odoo and store the user ID.
        Includes proper error handling for redirects and connection issues.

        Returns:
            bool: True if authentication successful
        """
        if not all([self.url, self.db, self.username, self.password]):
            print("Error: Odoo credentials not fully configured in .env")
            return False

        try:
            common = self._get_common()
            
            # Try to authenticate
            self.uid = common.authenticate(self.db, self.username, self.password, {})
            
            if self.uid:
                print(f"Successfully authenticated with Odoo as UID: {self.uid}")
                return True
            else:
                print("Authentication failed: Invalid credentials")
                return False
        except requests.exceptions.RequestException as e:
            print(f"HTTP error connecting to Odoo: {e}")
            return False
        except Exception as e:
            print(f"Odoo authentication error: {e}")
            return False

    def _ensure_authenticated(self) -> bool:
        """Ensure we have a valid authentication."""
        if self.uid is None:
            return self.authenticate()
        return True

    def execute(self, model: str, method: str, *args, **kwargs) -> Any:
        """
        Execute an Odoo model method with proper error handling.

        Args:
            model: Odoo model name (e.g., 'res.partner', 'account.move')
            method: Method to call (e.g., 'search', 'read', 'create')
            *args: Positional arguments for the method
            **kwargs: Keyword arguments for the method

        Returns:
            Result from Odoo API
        """
        if not self._ensure_authenticated():
            return None

        try:
            models = self._get_models()
            return models.execute_kw(
                self.db, self.uid, self.password,
                model, method, list(args), kwargs
            )
        except requests.exceptions.RequestException as e:
            print(f"HTTP error executing {model}.{method}: {e}")
            return None
        except Exception as e:
            print(f"Odoo API error ({model}.{method}): {e}")
            return None

    # =========================================================================
    # Contact Operations (res.partner)
    # =========================================================================

    def get_contacts(self, domain: List = None, fields: List[str] = None, limit: int = 100) -> List[Dict]:
        """
        Fetch contacts from Odoo.

        Args:
            domain: Odoo search domain (e.g., [['is_company', '=', True]])
            fields: Fields to retrieve
            limit: Maximum number of records

        Returns:
            List of contact dictionaries
        """
        domain = domain or []
        fields = fields or ['name', 'email', 'phone', 'is_company', 'street', 'city', 'country_id']

        ids = self.execute('res.partner', 'search', domain, limit=limit)
        if ids:
            return self.execute('res.partner', 'read', ids, fields=fields) or []
        return []

    def create_contact(self, name: str, email: str = None, phone: str = None,
                       is_company: bool = False, **kwargs) -> Optional[int]:
        """
        Create a new contact in Odoo.

        Returns:
            Contact ID if successful
        """
        vals = {
            'name': name,
            'email': email,
            'phone': phone,
            'is_company': is_company,
            **kwargs
        }
        # Remove None values
        vals = {k: v for k, v in vals.items() if v is not None}

        return self.execute('res.partner', 'create', vals)

    def search_contacts(self, search_term: str, limit: int = 10) -> List[Dict]:
        """Search contacts by name or email."""
        domain = [
            '|',
            ['name', 'ilike', search_term],
            ['email', 'ilike', search_term]
        ]
        return self.get_contacts(domain=domain, limit=limit)

    # =========================================================================
    # Invoice Operations (account.move)
    # =========================================================================

    def get_invoices(self, domain: List = None, fields: List[str] = None, limit: int = 100) -> List[Dict]:
        """
        Fetch invoices from Odoo.

        Args:
            domain: Odoo search domain
            fields: Fields to retrieve
            limit: Maximum number of records

        Returns:
            List of invoice dictionaries
        """
        domain = domain or [['move_type', 'in', ['out_invoice', 'out_refund']]]
        fields = fields or [
            'name', 'partner_id', 'invoice_date', 'amount_total',
            'amount_residual', 'state', 'payment_state'
        ]

        ids = self.execute('account.move', 'search', domain, limit=limit)
        if ids:
            return self.execute('account.move', 'read', ids, fields=fields) or []
        return []

    def get_unpaid_invoices(self, limit: int = 50) -> List[Dict]:
        """Get all unpaid invoices."""
        domain = [
            ['move_type', 'in', ['out_invoice']],
            ['payment_state', 'in', ['not_paid', 'partial']]
        ]
        return self.get_invoices(domain=domain, limit=limit)

    # =========================================================================
    # Product Operations (product.product)
    # =========================================================================

    def get_products(self, domain: List = None, fields: List[str] = None, limit: int = 100) -> List[Dict]:
        """Fetch products from Odoo."""
        domain = domain or []
        fields = fields or ['name', 'default_code', 'list_price', 'qty_available', 'type']

        ids = self.execute('product.product', 'search', domain, limit=limit)
        if ids:
            return self.execute('product.product', 'read', ids, fields=fields) or []
        return []

    # =========================================================================
    # Sale Order Operations (sale.order)
    # =========================================================================

    def get_sales_orders(self, domain: List = None, fields: List[str] = None, limit: int = 100) -> List[Dict]:
        """Fetch sales orders from Odoo."""
        domain = domain or []
        fields = fields or ['name', 'partner_id', 'date_order', 'amount_total', 'state']

        ids = self.execute('sale.order', 'search', domain, limit=limit)
        if ids:
            return self.execute('sale.order', 'read', ids, fields=fields) or []
        return []

    # =========================================================================
    # Custom Model for AI Tasks (if available) or Note Operations
    # =========================================================================

    def _ensure_ai_tasks_model(self) -> bool:
        """
        Check if x_ai_tasks custom model exists, if not use mail.activity or note.note.
        For simplicity, we'll use a workaround with notes or activities.
        """
        # Try to check if custom model exists
        try:
            result = self.execute('ir.model', 'search', [['model', '=', 'x_ai_tasks']])
            return bool(result)
        except Exception:
            return False

    def create_ai_task(self, source: str, sender: str, content: str,
                       status: str = 'inbox') -> Optional[int]:
        """
        Create an AI task record in Odoo.
        Uses note.note model as a fallback for storing tasks.
        """
        vals = {
            'name': f"[{source}] Task from {sender}",
            'memo': f"""Source: {source}
Sender: {sender}
Status: {status}
Created: {datetime.now().isoformat()}

Content:
{content}""",
        }

        # Try to create in note.note (available in many Odoo instances)
        result = self.execute('note.note', 'create', vals)
        if result:
            print(f"Created AI task in Odoo note: {result}")
            return result
        return None

    def get_ai_tasks(self, status: str = None, limit: int = 50) -> List[Dict]:
        """
        Get AI tasks from Odoo notes.
        """
        domain = []
        if status:
            domain.append(['memo', 'ilike', f'Status: {status}'])

        ids = self.execute('note.note', 'search', domain, limit=limit)
        if ids:
            return self.execute('note.note', 'read', ids, fields=['name', 'memo', 'create_date']) or []
        return []

    def update_ai_task(self, task_id: int, status: str = None, ai_draft: str = None) -> bool:
        """Update an AI task in Odoo."""
        # Read current memo
        tasks = self.execute('note.note', 'read', [task_id], fields=['memo'])
        if not tasks:
            return False

        memo = tasks[0].get('memo', '')

        # Update status in memo
        if status:
            import re
            memo = re.sub(r'Status: \w+', f'Status: {status}', memo)

        # Add AI draft
        if ai_draft:
            memo += f"\n\n--- AI Draft ---\n{ai_draft}"

        vals = {'memo': memo}
        result = self.execute('note.note', 'write', [task_id], vals)
        return bool(result)


def test_advanced_connection():
    """Test the advanced connection."""
    print("Testing advanced Odoo connection...")
    connector = AdvancedOdooConnector()

    if connector.authenticate():
        print("\n--- Testing Connection ---")
        print("[OK] Successfully connected to Odoo!")
        
        # Test a simple operation
        try:
            user_info = connector.execute('res.users', 'read', [connector.uid], ['name', 'login'])
            if user_info:
                print(f"[OK] Authenticated as: {user_info[0]['name']} ({user_info[0]['login']})")
            else:
                print("? User info not retrieved, but connection successful")
        except Exception as e:
            print(f"? Connection successful but error retrieving user info: {e}")
        
        return True
    else:
        print("[ERR] Failed to connect to Odoo")
        return False


if __name__ == "__main__":
    test_advanced_connection()