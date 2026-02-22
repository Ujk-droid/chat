#!/usr/bin/env python3
"""
Start script for the Senior Executive Assistant Agent (Digital FTE) - The Watcher Loop
"""

import subprocess
import sys
import os
from pathlib import Path

def main():
    """Run the watcher loop script."""
    print("Starting Senior Executive Assistant Agent - The Watcher Loop...")
    print("Monitoring Needs_Action folder for high priority files every 2 minutes...")
    print("Press Ctrl+C to stop the watcher loop.")
    
    # Get the directory where this script is located
    script_dir = Path(__file__).parent
    watcher_script = script_dir / "watcher_loop.py"
    
    if not watcher_script.exists():
        print(f"Error: {watcher_script} not found!")
        sys.exit(1)
    
    # Run the watcher loop script
    try:
        # Change to the script directory to ensure proper relative paths
        os.chdir(script_dir)
        subprocess.run([sys.executable, str(watcher_script)], check=True)
    except subprocess.CalledProcessError as e:
        print(f"Error running watcher loop: {e}")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\nWatcher loop stopped by user.")
        sys.exit(0)

if __name__ == "__main__":
    main()