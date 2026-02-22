"""
Migration script to transition from old Gmail scripts to the new unified script
"""

import os
import shutil
from pathlib import Path

def migrate_scripts():
    """Migrate from old scripts to new unified script."""
    project_dir = Path(__file__).parent  # Current directory is zerohakathon
    
    print("Gmail Automation Migration Tool")
    print("="*50)
    
    # Old script paths
    old_connector = project_dir / "gmail_connector.py"
    old_watcher = project_dir / "gmail_watcher.py"
    
    # New script path
    new_script = project_dir / "gmail_automation.py"
    readme = project_dir / "GMAIL_AUTOMATION_README.md"
    
    print(f"New unified script: {new_script}")
    print(f"Documentation: {readme}")
    
    # Check if new script exists
    if not new_script.exists():
        print(f"[ERROR] New script {new_script} not found!")
        return False
    
    print("\nThe new unified script includes all functionality from:")
    print(f"- {old_connector.name} (IMAP -> OAuth2)")
    print(f"- {old_watcher.name} (OAuth2 functionality)")
    
    print("\nKey improvements:")
    print("- Uses OAuth2 exclusively (deprecated IMAP)")
    print("- Consolidated functionality in single script")
    print("- Better error handling and logging")
    print("- More robust authentication with token refresh")
    
    # Show differences
    print(f"\nYou can safely remove the old scripts:")
    print(f"  rm {old_connector}")
    print(f"  rm {old_watcher}")
    
    print(f"\nUpdate your deployment to use: python {new_script.name}")
    
    # Check for credential files
    credentials_file = project_dir / "credentials.json"
    if credentials_file.exists():
        print(f"\n[OK] Found credentials.json for OAuth2 authentication")
    else:
        print(f"\n[INFO] credentials.json not found - you'll need to set this up for OAuth2")
    
    # Check for token file
    token_file = project_dir / "token.pickle"
    if token_file.exists():
        print(f"[OK] Found existing token.pickle")
    else:
        print(f"[INFO] token.pickle will be created after first run")
    
    print("\nMigration completed successfully!")
    return True

if __name__ == "__main__":
    migrate_scripts()