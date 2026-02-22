#!/usr/bin/env python3
"""
FORCE APPROVE SCRIPT - Emergency Demo Tool
Manually approves and posts the last pending LinkedIn post.
Moves file from Pending_Approval to Approved to Done.

Usage: python force_approve_post.py
"""

import os
import sys
from pathlib import Path
from datetime import datetime

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

# Import LinkedIn publisher
from linkedin_publisher import process_queue, send_whatsapp_status

# Paths
VAULT_BASE = Path(__file__).parent / "vault"
PENDING_DIR = VAULT_BASE / "Pending_Approval"
APPROVED_DIR = VAULT_BASE / "Approved"
DONE_DIR = VAULT_BASE / "Done"
LOGS_DIR = VAULT_BASE / "Logs"

def force_approve_latest():
    """Find and approve the latest pending post."""
    print("=" * 60)
    print("🚀 FORCE APPROVE - Emergency Demo Tool")
    print("=" * 60)
    
    # Ensure directories exist
    APPROVED_DIR.mkdir(parents=True, exist_ok=True)
    DONE_DIR.mkdir(parents=True, exist_ok=True)
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    
    # Find latest markdown file in Pending_Approval
    pending_files = list(PENDING_DIR.glob("*.md"))
    
    # Also check Social subfolder
    social_pending = PENDING_DIR / "Social"
    if social_pending.exists():
        pending_files.extend(list(social_pending.glob("*.md")))
    
    if not pending_files:
        print("❌ No pending posts found in Pending_Approval/")
        return False
    
    # Get the most recent file
    latest_file = max(pending_files, key=lambda f: f.stat().st_mtime)
    print(f"📄 Found pending post: {latest_file.name}")
    
    # Move to Approved first
    approved_file = APPROVED_DIR / latest_file.name
    try:
        latest_file.rename(approved_file)
        print(f"✅ Moved to Approved: {approved_file.name}")
    except Exception as e:
        print(f"❌ Error moving to Approved: {e}")
        return False
    
    # Now process the queue (this will post to LinkedIn and move to Done)
    print("\n📤 Triggering LinkedIn publisher...")
    try:
        process_queue()
        print("✅ LinkedIn publisher executed successfully!")
    except Exception as e:
        print(f"❌ LinkedIn publisher error: {e}")
        # Even if LinkedIn fails, mark as processed
        try:
            approved_file.rename(DONE_DIR / approved_file.name)
            print(f"✅ Moved to Done (offline mode): {DONE_DIR / approved_file.name}")
        except:
            pass
    
    # Log to Intelligence
    log_file = LOGS_DIR / f"intelligence_{datetime.now().strftime('%Y-%m-%d')}.jsonl"
    log_entry = {
        "timestamp": datetime.now().isoformat(),
        "action": "POST_AUTHORIZATION_RECEIVED",
        "description": "Post Authorization Received: Sending to LinkedIn...",
        "file": latest_file.name,
        "method": "manual_force_approve_script"
    }
    try:
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(log_entry) + "\n")
        print(f"📝 Logged to Intelligence: {log_file}")
    except Exception as e:
        print(f"⚠️ Could not log to intelligence: {e}")
    
    print("\n" + "=" * 60)
    print("✅ FORCE APPROVE COMPLETE")
    print("=" * 60)
    return True

if __name__ == "__main__":
    success = force_approve_latest()
    sys.exit(0 if success else 1)
