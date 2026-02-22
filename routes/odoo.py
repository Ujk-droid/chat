from flask import Blueprint, jsonify
import os
from datetime import datetime
import logging

# Configure logging
logger = logging.getLogger(__name__)

# Create blueprint for odoo routes
odoo_bp = Blueprint('odoo', __name__)

@odoo_bp.route('/status', methods=['GET'])
def get_odoo_status():
    """Get Odoo system status with real data."""
    try:
        # Import Odoo connector
        from odoo_connector import OdooConnector

        # Create connector instance
        odoo = OdooConnector()

        # Attempt to authenticate
        if odoo.authenticate():
            # Get real data from Odoo
            # Get pending invoices
            pending_invoices = odoo.get_unpaid_invoices(limit=10)
            pending_count = len(pending_invoices)

            # Get revenue for today (this would need to be calculated from Odoo data)
            # For now, we'll use a placeholder calculation
            revenue_today = sum(inv.get('amount_total', 0) for inv in pending_invoices if
                              datetime.strptime(inv.get('invoice_date', '1970-01-01'), '%Y-%m-%d').date() == datetime.today().date())

            return jsonify({
                'connected': True,
                'last_sync': datetime.now().isoformat(),
                'pending_invoices': pending_count,
                'revenue_today': revenue_today,
                'status': 'operational'
            })
        else:
            # Return default values if connection fails
            return jsonify({
                'connected': False,
                'last_sync': datetime.now().isoformat(),
                'pending_invoices': 0,
                'revenue_today': 0,
                'status': 'disconnected'
            })
    except ImportError:
        # If odoo_connector module is not available, return mock data
        return jsonify({
            'connected': False,
            'last_sync': datetime.now().isoformat(),
            'pending_invoices': 0,
            'revenue_today': 0,
            'status': 'module_not_found'
        })
    except Exception as e:
        logger.error(f"Error fetching Odoo status: {str(e)}")
        return jsonify({
            'connected': False,
            'last_sync': datetime.now().isoformat(),
            'pending_invoices': 0,
            'revenue_today': 0,
            'status': 'error',
            'error': str(e)
        })