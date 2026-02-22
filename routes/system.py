from flask import Blueprint, jsonify
from datetime import datetime
import os
import logging
import psutil

# Configure logging
logger = logging.getLogger(__name__)

# Create blueprint for system routes
system_bp = Blueprint('system', __name__)

@system_bp.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    return jsonify({
        "status": "healthy",
        "service": "chatkit_ui",
        "timestamp": datetime.now().isoformat()
    }), 200

@system_bp.route('/system/health', methods=['GET'])
def system_health():
    """Monitor if master_launcher.py processes are alive."""
    try:
        # Get system stats
        cpu_percent = psutil.cpu_percent(interval=1)
        memory_percent = psutil.virtual_memory().percent
        disk_usage = psutil.disk_usage('/').percent if hasattr(psutil, 'disk_usage') else 0
        
        # Look for master_launcher.py processes
        master_launcher_running = False
        running_processes = []
        
        for proc in psutil.process_iter(['pid', 'name', 'cmdline', 'status']):
            try:
                cmdline = proc.info['cmdline']
                if cmdline and 'master_launcher.py' in ' '.join(cmdline):
                    master_launcher_running = True
                    running_processes.append({
                        'pid': proc.info['pid'],
                        'name': proc.info['name'],
                        'status': proc.info['status']
                    })
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        
        return jsonify({
            'cpu_percent': cpu_percent,
            'memory_percent': memory_percent,
            'disk_usage': disk_usage,
            'master_launcher_running': master_launcher_running,
            'running_processes': running_processes,
            'timestamp': datetime.now().isoformat(),
            'status': 'operational'
        })
    except Exception as e:
        logger.error(f"Error checking system health: {str(e)}")
        return jsonify({
            'error': str(e),
            'status': 'error'
        }), 500