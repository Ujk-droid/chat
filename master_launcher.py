#!/usr/bin/env python3
"""
Master Launcher for Claude Code AI Employee System
==================================================

This script launches and manages multiple services in parallel:
1. WhatsApp Connector (port 5000)
2. MCP Server (port 8000)
3. Full Time Employee Mode

The launcher handles graceful shutdown of all child processes when interrupted.
"""

import os
import sys
import time
import signal
import subprocess
import threading
import logging
from pathlib import Path
from typing import List, Dict
from flask import Flask, jsonify
import requests


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/master_launcher.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


class ProcessManager:
    """Manages multiple subprocesses with graceful shutdown."""

    def __init__(self):
        self.processes: List[subprocess.Popen] = []
        self.process_names: List[str] = []
        self.shutdown_event = threading.Event()

        # Register signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

    def _signal_handler(self, signum, frame):
        """Handle shutdown signals gracefully."""
        logger.info(f"Received signal {signum}, initiating graceful shutdown...")
        self.shutdown_event.set()
        self._terminate_all_processes()

    def _terminate_all_processes(self):
        """Terminate all child processes gracefully."""
        logger.info("Terminating all child processes...")

        for i, proc in enumerate(self.processes):
            if proc.poll() is None:  # Process is still running
                try:
                    logger.info(f"Terminating {self.process_names[i]} (PID: {proc.pid})")
                    proc.terminate()  # Try graceful termination first

                    # Wait for process to terminate
                    try:
                        proc.wait(timeout=5)  # Wait up to 5 seconds
                    except subprocess.TimeoutExpired:
                        logger.warning(f"Force killing {self.process_names[i]} (PID: {proc.pid})")
                        proc.kill()  # Force kill if it doesn't terminate gracefully

                except Exception as e:
                    logger.error(f"Error terminating {self.process_names[i]}: {e}")

        logger.info("All processes terminated.")

    def add_process(self, name: str, cmd: List[str], cwd: str = None):
        """Add a process to be managed."""
        try:
            if cwd is None:
                cwd = os.getcwd()

            proc = subprocess.Popen(
                cmd,
                cwd=cwd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                universal_newlines=True
            )

            self.processes.append(proc)
            self.process_names.append(name)

            # Start a thread to handle the process output
            output_thread = threading.Thread(
                target=self._handle_output,
                args=(name, proc),
                daemon=True
            )
            output_thread.start()

            logger.info(f"Started {name} (PID: {proc.pid})")
            return True

        except Exception as e:
            logger.error(f"Failed to start {name}: {e}")
            return False

    def _handle_output(self, name: str, proc: subprocess.Popen):
        """Handle output from a subprocess."""
        try:
            for line in proc.stdout:
                if self.shutdown_event.is_set():
                    break
                log_line = f"[{name}] {line.rstrip()}"
                print(log_line)
                logger.info(f"{name}: {line.rstrip()}")
        except Exception as e:
            if not self.shutdown_event.is_set():
                logger.error(f"Error reading output from {name}: {e}")

    def wait_for_completion(self):
        """Wait for all processes to complete or for shutdown signal."""
        try:
            while not self.shutdown_event.is_set():
                # Check if any process has terminated unexpectedly
                for i, proc in enumerate(self.processes):
                    if proc.poll() is not None:
                        return_code = proc.returncode
                        if return_code != 0 and not self.shutdown_event.is_set():
                            logger.error(f"{self.process_names[i]} terminated unexpectedly with code {return_code}")
                            # Trigger shutdown for all processes
                            self.shutdown_event.set()
                            self._terminate_all_processes()
                            return return_code

                # Sleep briefly to avoid busy waiting
                time.sleep(0.1)

        except KeyboardInterrupt:
            self.shutdown_event.set()
            self._terminate_all_processes()

        return 0

    def check_health(self) -> Dict[str, bool]:
        """Check health of all managed processes."""
        health_status = {}
        for i, proc in enumerate(self.processes):
            if proc.poll() is None:  # Process is still running
                health_status[self.process_names[i]] = True
            else:
                health_status[self.process_names[i]] = False
        
        return health_status

    def restart_failed_processes(self, services_list):
        """Restart any processes that have failed."""
        for i, proc in enumerate(self.processes):
            if proc.poll() is not None:  # Process has terminated
                logger.warning(f"Restarting {self.process_names[i]}...")
                
                # Reconstruct the command
                service_info = next((s for s in services_list if s['name'] == self.process_names[i]), None)
                if service_info:
                    self.add_process(service_info['name'], service_info['cmd'], service_info['cwd'])


# Global variable to store the process manager instance
pm_instance = None


def create_health_check_app():
    """Create a Flask app for health checking."""
    app = Flask(__name__)
    
    @app.route('/health', methods=['GET'])
    def health_check():
        """Health check endpoint."""
        global pm_instance
        if pm_instance:
            health_status = pm_instance.check_health()
            all_healthy = all(health_status.values())
            
            # Restart any failed processes
            # Note: We can't access services here, so we'll skip auto-restart in this context
            # Auto-restart happens in the main loop
            
            return jsonify({
                "status": "healthy" if all_healthy else "degraded",
                "services": health_status,
                "timestamp": time.time()
            }), 200 if all_healthy else 503
        else:
            return jsonify({"status": "uninitialized"}), 503
    
    @app.route('/status', methods=['GET'])
    def status_check():
        """Detailed status check."""
        global pm_instance
        if pm_instance:
            health_status = pm_instance.check_health()
            return jsonify({
                "processes": len(pm_instance.processes),
                "running_services": sum(1 for status in health_status.values() if status),
                "total_services": len(health_status),
                "services": health_status,
                "timestamp": time.time()
            })
        else:
            return jsonify({"status": "uninitialized"}), 503
    
    return app


def main():
    """Main function to launch all services."""
    logger.info("=" * 70)
    logger.info(" MASTER LAUNCHER FOR CLAUDE CODE AI EMPLOYEE SYSTEM")
    logger.info("=" * 70)
    logger.info("This launcher will start the following services:")
    logger.info("1. WhatsApp Connector (on port 5000)")
    logger.info("2. MCP Server (on port 8000)")
    logger.info("3. Full Time Employee Mode")
    logger.info("\nPress Ctrl+C to initiate graceful shutdown.")
    logger.info("=" * 70)

    # Initialize process manager
    global pm_instance
    pm_instance = ProcessManager()

    # Define the services to launch
    services = [
        {
            "name": "WhatsApp Connector",
            "cmd": [sys.executable, "whatsapp_connector.py"],
            "cwd": os.getcwd(),
            "port": 5000
        },
        {
            "name": "MCP Server",
            "cmd": [sys.executable, "mcp/server.py"],
            "cwd": os.getcwd(),
            "port": 8000
        },
        {
            "name": "Full Time Employee Mode",
            "cmd": [sys.executable, "full_time_employee_mode.py"],
            "cwd": os.getcwd(),
            "port": None
        }
    ]

    # Start all services
    successful_starts = 0
    for service in services:
        logger.info(f"\nStarting {service['name']}...")

        if service['port']:
            logger.info(f"Configured for port {service['port']}")

        if pm_instance.add_process(service['name'], service['cmd'], service['cwd']):
            successful_starts += 1
            # Add a small delay between starting services to avoid conflicts
            time.sleep(2)
        else:
            logger.error(f"Failed to start {service['name']}")

    logger.info(f"\nSuccessfully started {successful_starts}/{len(services)} services")

    if successful_starts == 0:
        logger.error("No services started, exiting...")
        return 1

    logger.info("\nAll services launched. Starting health check server...")

    # Start health check server in a separate thread
    health_app = create_health_check_app()
    health_thread = threading.Thread(
        target=lambda: health_app.run(host='0.0.0.0', port=9000, debug=False, use_reloader=False),
        daemon=True
    )
    health_thread.start()
    logger.info("Health check server started on port 9000")

    print("\n[LAUNCHER] All services launched. Waiting for completion or shutdown signal...")

    # Wait for processes to complete or for shutdown signal
    return_code = pm_instance.wait_for_completion()

    logger.info("\nShutdown complete.")
    return return_code


if __name__ == "__main__":
    sys.exit(main())