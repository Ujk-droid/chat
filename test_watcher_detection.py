#!/usr/bin/env python3
"""
Test script to verify the Digital FTE system can detect high priority files
"""

import re
from pathlib import Path

def test_high_priority_detection():
    """Test that the system can detect high priority files."""
    base_dir = Path(__file__).parent
    needs_action_dir = base_dir / "Vault_Template" / "Needs_Action"
    
    print("Testing high priority file detection...")
    print(f"Checking directory: {needs_action_dir}")
    
    high_priority_files = []
    
    # Find all .md files in the Needs_Action directory
    for file_path in needs_action_dir.glob("*.md"):
        try:
            # Read the file to check its priority
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Check if the file has high priority
            if 'priority: high' in content:
                # Extract email ID and subject
                email_id_match = re.search(r'email_id: "(.*)"', content)
                email_id = email_id_match.group(1) if email_id_match else "unknown"
                
                title_match = re.search(r'# Email: (.*)', content)
                subject = title_match.group(1) if title_match else "No Subject"
                
                high_priority_files.append({
                    'path': file_path,
                    'email_id': email_id,
                    'subject': subject
                })
                
                print(f"[OK] Found high priority file: {file_path.name}")
                print(f"  - Email ID: {email_id}")
                print(f"  - Subject: {subject}")
            else:
                print(f"[SKIP] Skipping non-high priority file: {file_path.name}")
                
        except Exception as e:
            print(f"[ERR] Error reading file {file_path}: {e}")
    
    print(f"\nSummary: Found {len(high_priority_files)} high priority files")
    
    if high_priority_files:
        print("\nThe Watcher Loop will process these files according to the workflow:")
        print("- Routine queries (like 'Who are you?' or 'Office hours?') will get automatic replies")
        print("- Payment or meeting requests will create drafts in Pending_Approval/ and alert you")
        print("- Other high priority items will create drafts in Pending_Approval/ and alert you")
    else:
        print("\nNo high priority files found. The system will continue monitoring for new files.")
    
    return len(high_priority_files)

if __name__ == "__main__":
    count = test_high_priority_detection()
    print(f"\nTest completed. Detected {count} high priority files.")