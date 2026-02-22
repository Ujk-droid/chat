#!/usr/bin/env python3
"""
Senior Executive Assistant Agent (Digital FTE) - The Watcher Loop
Monitors Needs_Action/ folder for high priority files and processes them accordingly.
"""

import os
import time
import json
import subprocess
from datetime import datetime
from pathlib import Path
import re
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Define directory paths
BASE_DIR = Path(__file__).parent
VAULT_TEMPLATE_DIR = BASE_DIR / "Vault_Template"
NEEDS_ACTION_DIR = VAULT_TEMPLATE_DIR / "Needs_Action"
PENDING_APPROVAL_DIR = VAULT_TEMPLATE_DIR / "Pending_Approval"
LOGS_DIR = BASE_DIR / "logs"
COMPANY_HANDBOOK_PATH = BASE_DIR / "Company_Handbook.md"

# Ensure directories exist
NEEDS_ACTION_DIR.mkdir(parents=True, exist_ok=True)
PENDING_APPROVAL_DIR.mkdir(parents=True, exist_ok=True)
LOGS_DIR.mkdir(parents=True, exist_ok=True)

def load_company_handbook():
    """Load the company handbook content for reference."""
    try:
        with open(COMPANY_HANDDBOOK_PATH, 'r', encoding='utf-8') as f:
            return f.read()
    except FileNotFoundError:
        logger.error(f"Company handbook not found at {COMPANY_HANDBOOK_PATH}")
        return ""

def log_action(email_id, action_taken, reasoning_summary, status):
    """Append a JSON entry to Logs/actions.json with action details."""
    log_entry = {
        "timestamp": datetime.now().isoformat(),
        "email_id": email_id,
        "action_taken": action_taken,
        "reasoning_summary": reasoning_summary,
        "status": status
    }
    
    log_file = LOGS_DIR / "actions.json"
    logs = []
    
    # Load existing logs if file exists
    if log_file.exists():
        try:
            with open(log_file, 'r', encoding='utf-8') as f:
                logs = json.load(f)
        except json.JSONDecodeError:
            logs = []
    
    # Append new log entry
    logs.append(log_entry)
    
    # Write back to file
    with open(log_file, 'w', encoding='utf-8') as f:
        json.dump(logs, f, indent=2)

def play_system_beep():
    """Execute a terminal command to play a system beep or print an alert banner."""
    try:
        # Print a large ASCII '!! ALERT !!' banner
        alert_banner = """
╔══════════════════════════════════════════════════════════════════════════════╗
║                                                                              ║
║                              !! ALERT !!                                     ║
║                                                                              ║
║                    URGENT ACTION REQUIRED - CHECK NOW                        ║
║                                                                              ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
        print(alert_banner)
        
        # Also try to play a system beep if possible
        try:
            import winsound
            # Play a system sound (Windows)
            winsound.Beep(1000, 500)  # Frequency: 1000Hz, Duration: 500ms
        except ImportError:
            # On non-Windows systems, try other methods
            print("\a")  # Terminal bell character
            
    except Exception as e:
        logger.error(f"Failed to execute system alert: {e}")

def is_routine_query(content, handbook_content):
    """Check if the email content is a routine query based on the company handbook."""
    content_lower = content.lower()
    
    # Common routine queries to check for
    routine_queries = [
        "who are you",
        "office hours",
        "working hours",
        "business hours",
        "contact information",
        "what are you",
        "introduce yourself",
        "what do you do",
        "tell me about yourself"
    ]
    
    # Check if any routine query is in the content
    for query in routine_queries:
        if query in content_lower:
            return True
    
    # Additional checks could be added based on Company_Handbook.md content
    return False

def send_gmail_reply(email_id, subject, content):
    """Send a reply via gmail-mcp using the Gmail API."""
    try:
        # Import the necessary modules for Gmail API
        import pickle
        import base64
        from googleapiclient.discovery import build
        from google_auth_oauthlib.flow import InstalledAppFlow
        from google.auth.transport.requests import Request
        from email.mime.text import MIMEText
        import os
        
        SCOPES = ['https://www.googleapis.com/auth/gmail.send']

        def get_service():
            creds = None
            # The file token.pickle stores the user's access and refresh tokens
            if os.path.exists('token.pickle'):
                with open('token.pickle', 'rb') as token:
                    creds = pickle.load(token)

            # If there are no (valid) credentials available, let the user log in.
            if not creds or not creds.valid:
                if creds and creds.expired and creds.refresh_token:
                    creds.refresh(Request())
                else:
                    flow = InstalledAppFlow.from_client_secrets_file(
                        'credentials.json', SCOPES)
                    creds = flow.run_local_server(port=0, open_browser=False)

                # Save the credentials for the next run
                with open('token.pickle', 'wb') as token:
                    pickle.dump(creds, token)

            service = build('gmail', 'v1', credentials=creds)
            return service

        def create_message(sender, to, subject, message_text):
            message = MIMEText(message_text)
            message['to'] = to
            message['from'] = sender
            message['subject'] = subject
            raw_message = base64.urlsafe_b64encode(message.as_string().encode("utf-8"))
            return {
                'raw': raw_message.decode("utf-8")
            }

        def send_message(service, user_id, message):
            try:
                message = service.users().messages().send(userId=user_id, body=message).execute()
                logger.info(f'Message Id: {message["id"]}')
                return message
            except Exception as e:
                logger.error(f'An error occurred while sending email: {e}')
                return None

        # Extract the sender's email from the original content
        # Look for the From field in the email metadata
        from_match = re.search(r'\|\s*\*\*From\*\*\s*\|.*?<(.+?)>', content)
        if not from_match:
            from_match = re.search(r'\|\s*\*\*From\*\*\s*\|.*?`(.+?)`', content)
        if not from_match:
            # If we can't extract the sender from the metadata, skip sending
            logger.warning(f"Could not extract sender from email content for ID: {email_id}")
            return False

        sender_email = "me"  # Use the authenticated user
        recipient_email = from_match.group(1).strip()
        
        # Extract the response draft from the content if available
        response_match = re.search(r'## Response Draft.*?```.*?\[Your response\].*?```', content, re.DOTALL)
        if not response_match:
            response_match = re.search(r'## Response Draft.*?```(.*?)```', content, re.DOTALL)
        
        response_text = "Thank you for your message. This is an automated response confirming receipt."
        if response_match and response_match.group(1).strip() and "[Your response]" not in response_match.group(1).strip():
            response_text = response_match.group(1).strip()
        
        # Create and send the message
        service = get_service()
        message = create_message(sender_email, recipient_email, f"Re: {subject}", response_text)
        result = send_message(service, sender_email, message)
        
        if result:
            logger.info(f"Reply sent successfully for email ID: {email_id} to {recipient_email}")
            return True
        else:
            logger.error(f"Failed to send reply for email ID: {email_id}")
            return False
            
    except Exception as e:
        logger.error(f"Error sending reply for email ID {email_id}: {e}")
        return False

def create_payment_meeting_draft(file_path, content):
    """Create a detailed draft in Pending_Approval/ for payments or meetings."""
    try:
        # Extract relevant information from the email content
        title_match = re.search(r'# Email: (.*)', content)
        title = title_match.group(1) if title_match else "Untitled Request"
        
        # Create a draft filename based on the original file
        original_filename = file_path.stem
        draft_filename = f"draft_{original_filename}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
        draft_path = PENDING_APPROVAL_DIR / draft_filename
        
        # Create detailed draft content
        draft_content = f"""---
created: {datetime.now().isoformat()}
source: digital_fte_auto_draft
type: payment_or_meeting_request
status: pending_approval
original_file: {file_path.name}
---

# Payment/Meeting Request Draft: {title}

## Original Request Summary
{content[:1000]}  # First 1000 chars of original content

## Proposed Action Items
- [ ] Review financial implications
- [ ] Verify meeting details or payment requirements
- [ ] Check budget allocation
- [ ] Get manager approval
- [ ] Process payment or schedule meeting

## Next Steps
1. Review this draft carefully
2. Make any necessary adjustments
3. Move to Approved/ folder when ready for execution

---
*Auto-generated draft by Digital FTE*
*Created: {datetime.now().isoformat()}*
"""
        
        # Write the draft to the Pending_Approval directory
        with open(draft_path, 'w', encoding='utf-8') as f:
            f.write(draft_content)
        
        logger.info(f"Payment/Meeting draft created: {draft_path}")
        return str(draft_path)
        
    except Exception as e:
        logger.error(f"Error creating payment/meeting draft: {e}")
        return None

def process_high_priority_file(file_path):
    """Process a high priority file according to the workflow."""
    try:
        # Read the file content
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Extract email ID from the frontmatter
        email_id_match = re.search(r'email_id: "(.*)"', content)
        email_id = email_id_match.group(1) if email_id_match else "unknown"
        
        # Extract subject
        title_match = re.search(r'# Email: (.*)', content)
        subject = title_match.group(1) if title_match else "No Subject"
        
        # Load company handbook
        handbook_content = load_company_handbook()
        
        # Determine if it's a routine query
        if is_routine_query(content, handbook_content):
            # Handle routine query by sending a reply
            success = send_gmail_reply(email_id, subject, content)
            if success:
                action_taken = "Sent routine reply via gmail-mcp"
                reasoning = "Identified as routine query (e.g., 'Who are you?', 'Office hours?')"
                status = "completed"
                logger.info(f"Processed routine query: {file_path.name}")
            else:
                action_taken = "Failed to send routine reply"
                reasoning = "Identified as routine query but failed to send reply"
                status = "error"
        elif "payment" in content.lower() or "meeting" in content.lower():
            # Handle payments or meetings by creating a draft
            draft_path = create_payment_meeting_draft(file_path, content)
            if draft_path:
                action_taken = f"Created draft in Pending_Approval/: {draft_path}"
                reasoning = "Identified as payment or meeting request"
                status = "draft_created"
                
                # Execute system alert
                play_system_beep()
                logger.info(f"Created payment/meeting draft and alerted user: {file_path.name}")
            else:
                action_taken = "Failed to create payment/meeting draft"
                reasoning = "Identified as payment or meeting request but failed to create draft"
                status = "error"
        else:
            # For other high priority items, create a draft in Pending_Approval
            draft_path = create_payment_meeting_draft(file_path, content)
            if draft_path:
                action_taken = f"Created general draft in Pending_Approval/: {draft_path}"
                reasoning = "High priority item requiring approval"
                status = "draft_created"
                
                # Execute system alert for high priority items
                play_system_beep()
                logger.info(f"Created general draft and alerted user: {file_path.name}")
            else:
                action_taken = "Failed to create general draft"
                reasoning = "High priority item but failed to create draft"
                status = "error"
        
        # Log the action
        log_action(email_id, action_taken, reasoning, status)
        
        # Optionally, move the processed file to Done folder
        done_dir = VAULT_TEMPLATE_DIR / "Done"
        done_dir.mkdir(exist_ok=True)
        done_path = done_dir / file_path.name
        file_path.rename(done_path)
        logger.info(f"Moved processed file to Done: {done_path}")
        
    except Exception as e:
        logger.error(f"Error processing high priority file {file_path}: {e}")
        
        # Extract email ID if possible for logging
        email_id = "unknown"
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            email_id_match = re.search(r'email_id: "(.*)"', content)
            email_id = email_id_match.group(1) if email_id_match else "unknown"
        except:
            pass
        
        # Log the error
        log_action(email_id, "Processing failed", f"Error processing high priority file: {e}", "error")
        
        # Create an error report
        error_report_path = VAULT_TEMPLATE_DIR / "ERROR_REPORT.md"
        with open(error_report_path, 'w', encoding='utf-8') as f:
            f.write(f"""---
created: {datetime.now().isoformat()}
type: error_report
status: pending_attention
---

# Error Report

## Error Details
- **Timestamp**: {datetime.now().isoformat()}
- **File**: {file_path.name}
- **Error**: {str(e)}
- **Traceback**: {repr(e)}

## Action Required
Immediate attention required for error in processing high priority file.

---
*Auto-generated error report*
""")
        
        # Alert about the error
        play_system_beep()

def scan_needs_action_folder():
    """Scan the Needs_Action folder for high priority files and process them."""
    logger.info("Scanning Needs_Action folder for high priority files...")
    
    # Find all .md files in the Needs_Action directory
    for file_path in NEEDS_ACTION_DIR.glob("*.md"):
        try:
            # Read the file to check its priority
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Check if the file has high priority
            if 'priority: high' in content:
                logger.info(f"Found high priority file: {file_path.name}")
                process_high_priority_file(file_path)
            else:
                logger.debug(f"Skipping non-high priority file: {file_path.name}")
                
        except Exception as e:
            logger.error(f"Error reading file {file_path}: {e}")

def main():
    """Main loop that runs continuously, checking every 2 minutes."""
    logger.info("Starting Senior Executive Assistant Agent - The Watcher Loop")
    logger.info(f"Monitoring: {NEEDS_ACTION_DIR}")
    logger.info("Checking for high priority files every 2 minutes...")
    
    while True:
        try:
            scan_needs_action_folder()
            logger.info("Sleeping for 2 minutes before next scan...")
            time.sleep(120)  # Sleep for 2 minutes (120 seconds)
        except KeyboardInterrupt:
            logger.info("Watcher loop interrupted by user. Exiting...")
            break
        except Exception as e:
            logger.error(f"Unexpected error in main loop: {e}")
            
            # Create an error report
            error_report_path = VAULT_TEMPLATE_DIR / "ERROR_REPORT.md"
            with open(error_report_path, 'w', encoding='utf-8') as f:
                f.write(f"""---
created: {datetime.now().isoformat()}
type: error_report
status: pending_attention
---

# System Error Report

## Error Details
- **Timestamp**: {datetime.now().isoformat()}
- **Error**: {str(e)}
- **Traceback**: {repr(e)}

## Action Required
System error in the watcher loop. Immediate attention required.

---
*Auto-generated system error report*
""")
            
            play_system_beep()
            time.sleep(120)  # Still wait 2 minutes before trying again

if __name__ == "__main__":
    main()