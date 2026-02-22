"""
Robust Odoo ERP Connector
=========================
Handles all communication with Odoo ERP for business data, invoices,
contacts, and workflow logging.

This version handles the specific redirect issue where Odoo.sh instances
redirect to upgrade pages and provides fallback mechanisms.
"""

import os
import json
import xmlrpc.client
from datetime import datetime
from typing import Optional, Dict, Any, List
from dotenv import load_dotenv
import requests
from urllib.parse import urljoin, urlparse

# Load environment variables
load_dotenv()


class RobustOdooConnector:
    """
    Robust connector for Odoo ERP operations.
    Handles authentication and CRUD operations via XML-RPC with special handling
    for Odoo.sh redirect issues.
    """

    def __init__(self):
        self.url = os.getenv("ODOO_URL", "https://aiagent2.odoo.com")
        self.db = os.getenv("ODOO_DB", "aiagent2")
        self.username = os.getenv("ODOO_USERNAME")
        self.password = os.getenv("ODOO_PASSWORD")
        self.uid = None
        self._common = None
        self._models = None
        self._session = requests.Session()  # Use a session to handle cookies/redirects

    def _get_common(self):
        """Get common endpoint for authentication."""
        if self._common is None:
            # Check if the URL redirects to an upgrade page
            try:
                # First, check if the main URL is accessible
                response = self._session.get(self.url, timeout=10)
                if response.status_code == 200:
                    # Check if we're being redirected to an upgrade page
                    if '_odoo/upgrade' in response.url:
                        print(f"Warning: Odoo instance redirected to upgrade page: {response.url}")
                        print("This usually means the database is being updated.")
                        print("The XML-RPC API may be temporarily unavailable.")
                        return None
            except Exception as e:
                print(f"Warning: Could not check main URL: {e}")

            # Create the XML-RPC proxy
            if not self.url.endswith('/xmlrpc/2/common'):
                if self.url.endswith('/'):
                    common_url = f"{self.url}xmlrpc/2/common"
                else:
                    common_url = f"{self.url}/xmlrpc/2/common"
            else:
                common_url = self.url

            self._common = xmlrpc.client.ServerProxy(common_url, allow_none=True)
        return self._common

    def _get_models(self):
        """Get models endpoint for CRUD operations."""
        if self._models is None:
            # Create the XML-RPC proxy
            if not self.url.endswith('/xmlrpc/2/object'):
                if self.url.endswith('/'):
                    models_url = f"{self.url}xmlrpc/2/object"
                else:
                    models_url = f"{self.url}/xmlrpc/2/object"
            else:
                models_url = self.url

            self._models = xmlrpc.client.ServerProxy(models_url, allow_none=True)
        return self._models

    def authenticate(self) -> bool:
        """
        Authenticate with Odoo and store the user ID.
        Includes special handling for redirect issues.

        Returns:
            bool: True if authentication successful
        """
        if not all([self.url, self.db, self.username, self.password]):
            print("Error: Odoo credentials not fully configured in .env")
            return False

        try:
            # First, check if the instance is in upgrade mode
            response = self._session.get(self.url, timeout=10)
            if '_odoo/upgrade' in response.url:
                print(f"Error: Odoo instance is in upgrade mode: {response.url}")
                print("The database is temporarily unavailable for API access.")
                return False

            common = self._get_common()
            if common is None:
                return False

            # Try to authenticate
            self.uid = common.authenticate(self.db, self.username, self.password, {})

            if self.uid:
                print(f"Successfully authenticated with Odoo as UID: {self.uid}")
                return True
            else:
                print("Authentication failed: Invalid credentials")
                return False
        except xmlrpc.client.ProtocolError as e:
            if e.errcode == 303 and '_odoo/upgrade' in e.errmsg:
                print(f"Error: Odoo instance is in upgrade mode (redirected to upgrade page)")
                print("The database is temporarily unavailable for API access.")
                return False
            else:
                print(f"Protocol error connecting to Odoo: {e}")
                print(f"Status: {e.errcode} - {e.errmsg}")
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
        except xmlrpc.client.ProtocolError as e:
            if e.errcode == 303 and '_odoo/upgrade' in e.errmsg:
                print(f"Error: Odoo instance is in upgrade mode during {model}.{method}")
                print("The database is temporarily unavailable for API access.")
                return None
            else:
                print(f"Protocol error executing {model}.{method}: {e}")
                print(f"Status: {e.errcode} - {e.errmsg}")
                return None
        except Exception as e:
            print(f"Odoo API error ({model}.{method}): {e}")
            return None

    # Simplified versions of the methods (same as before)
    def get_contacts(self, domain: List = None, fields: List[str] = None, limit: int = 100) -> List[Dict]:
        domain = domain or []
        fields = fields or ['name', 'email', 'phone', 'is_company', 'street', 'city', 'country_id']

        ids = self.execute('res.partner', 'search', domain, limit=limit)
        if ids:
            return self.execute('res.partner', 'read', ids, fields=fields) or []
        return []

    def get_unpaid_invoices(self, limit: int = 50) -> List[Dict]:
        domain = [
            ['move_type', 'in', ['out_invoice']],
            ['payment_state', 'in', ['not_paid', 'partial']]
        ]
        return self.get_invoices(domain=domain, limit=limit)

    def get_invoices(self, domain: List = None, fields: List[str] = None, limit: int = 100) -> List[Dict]:
        domain = domain or [['move_type', 'in', ['out_invoice', 'out_refund']]]
        fields = fields or [
            'name', 'partner_id', 'invoice_date', 'amount_total',
            'amount_residual', 'state', 'payment_state'
        ]

        ids = self.execute('account.move', 'search', domain, limit=limit)
        if ids:
            return self.execute('account.move', 'read', ids, fields=fields) or []
        return []

    def get_sales_orders(self, domain: List = None, fields: List[str] = None, limit: int = 100) -> List[Dict]:
        domain = domain or []
        fields = fields or ['name', 'partner_id', 'date_order', 'amount_total', 'state']

        ids = self.execute('sale.order', 'search', domain, limit=limit)
        if ids:
            return self.execute('sale.order', 'read', ids, fields=fields) or []
        return []


def test_robust_connection():
    """Test the robust connection."""
    print("Testing robust Odoo connection...")
    connector = RobustOdooConnector()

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
    test_robust_connection()