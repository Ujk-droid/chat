"""
Gmail Manager Skill
Fetches unread emails and uses AI to draft professional replies based on Odoo project status
"""
import os
import json
from typing import List, Dict, Optional
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from pathlib import Path
import base64
from bs4 import BeautifulSoup
import re
import requests
from datetime import datetime, timedelta


# If modifying these scopes, delete the file token.json.
SCOPES = ['https://www.googleapis.com/auth/gmail.readonly', 'https://www.googleapis.com/auth/gmail.send']

# Get the base directory for credential files (same directory as this script)
BASE_DIR = Path(__file__).parent.parent
CREDENTIALS_FILE = BASE_DIR / "crediantial.json"
TOKEN_FILE = BASE_DIR / "token.json"


def get_client_id_from_credentials() -> Optional[str]:
    """Extract client_id from the credentials file."""
    try:
        with open(CREDENTIALS_FILE, 'r', encoding='utf-8') as f:
            creds_data = json.load(f)
            return creds_data.get('installed', {}).get('client_id')
    except Exception as e:
        print(f"Error reading credentials file: {e}")
        return None


def get_client_id_from_token() -> Optional[str]:
    """Extract client_id from the existing token file."""
    try:
        with open(TOKEN_FILE, 'r', encoding='utf-8') as f:
            token_data = json.load(f)
            return token_data.get('client_id')
    except Exception as e:
        print(f"Error reading token file: {e}")
        return None


def wipe_old_session_if_needed() -> bool:
    """
    Check if token.json exists and if its client_id matches the credentials file.
    Delete token.json if they don't match to avoid 'disabled_client' errors.
    Returns True if token was deleted or didn't exist, False if token is valid.
    """
    if not TOKEN_FILE.exists():
        print("No existing token file found. Fresh authentication required.")
        return True
    
    expected_client_id = get_client_id_from_credentials()
    current_client_id = get_client_id_from_token()
    
    if not expected_client_id:
        print("Warning: Could not read client_id from credentials file.")
        return True
    
    if not current_client_id:
        print("Warning: Could not read client_id from token file. Will re-authenticate.")
        try:
            TOKEN_FILE.unlink()
            print("Deleted invalid token file.")
        except Exception as e:
            print(f"Error deleting token file: {e}")
        return True
    
    if expected_client_id != current_client_id:
        print(f"Client ID mismatch detected!")
        print(f"  Expected: {expected_client_id}")
        print(f"  Current:  {current_client_id}")
        print("Deleting old token.json to force fresh authentication...")
        try:
            TOKEN_FILE.unlink()
            print("Old token.json deleted successfully.")
            return True
        except Exception as e:
            print(f"Error deleting token file: {e}")
            return True
    
    print("Token client_id matches credentials. Using existing session.")
    return False


class GmailManager:
    def __init__(self, force_auth: bool = False):
        self.service = None
        self.credentials_path = str(CREDENTIALS_FILE)
        self.token_path = str(TOKEN_FILE)
        
        # Wipe old session if needed before authenticating
        if force_auth or wipe_old_session_if_needed():
            print("Fresh authentication required...")
        
        self._authenticate()

    def _authenticate(self):
        """Authenticate with Gmail API"""
        creds = None
        # The file token.json stores the user's access and refresh tokens.
        if os.path.exists(self.token_path):
            try:
                creds = Credentials.from_authorized_user_file(self.token_path, SCOPES)
            except Exception as e:
                print(f"Error loading token file: {e}")
                creds = None
        
        # If there are no (valid) credentials available, let the user log in.
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                try:
                    creds.refresh(Request())
                except Exception as e:
                    print(f"Token refresh failed: {e}")
                    creds = None
            
            if not creds:
                # Verify credentials file exists
                if not os.path.exists(self.credentials_path):
                    raise FileNotFoundError(
                        f"Credentials file not found: {self.credentials_path}\n"
                        f"Please ensure 'crediantial.json' exists in the zerohakathon directory."
                    )
                
                print("\n" + "="*60)
                print("GMAIL OAUTH2 AUTHENTICATION REQUIRED")
                print("="*60)
                print("Opening browser for authentication...")
                print("Please complete the OAuth2 flow in your browser.")
                print("="*60 + "\n")
                
                flow = InstalledAppFlow.from_client_secrets_file(
                    self.credentials_path, SCOPES)
                creds = flow.run_local_server(port=0, open_browser=True)
                
                print("\n" + "="*60)
                print("Authentication successful!")
                print("="*60 + "\n")
            
            # Save the credentials for the next run
            with open(self.token_path, 'w', encoding='utf-8') as token:
                token.write(creds.to_json())
            print(f"Token saved to: {self.token_path}")

        self.service = build('gmail', 'v1', credentials=creds)
        print("Gmail API service initialized successfully.")

    def get_unread_emails(self, max_results: int = 10) -> List[Dict]:
        """
        Fetch the last N unread emails
        """
        if self.service is None:
            print("Gmail service not initialized. Authentication required.")
            return []
        
        try:
            # Call the Gmail API to get unread emails
            results = self.service.users().messages().list(
                userId='me',
                q='is:unread',
                maxResults=max_results
            ).execute()

            messages = results.get('messages', [])

            emails = []
            for message in messages:
                email_data = self.get_email_by_id(message['id'])
                if email_data:
                    emails.append(email_data)

            return emails
        except Exception as e:
            error_msg = str(e)
            print(f"An error occurred while fetching emails: {e}")
            
            # Check for authentication errors
            if 'invalid_grant' in error_msg.lower() or 'unauthorized_client' in error_msg.lower():
                print("Authentication error: Token may be invalid or expired.")
                print("Delete token.json and re-authenticate.")
            elif 'disabled_client' in error_msg.lower():
                print("Client ID mismatch: Delete token.json and re-authenticate with new credentials.")
            
            return []

    def get_email_by_id(self, email_id: str) -> Optional[Dict]:
        """
        Get email details by ID
        """
        try:
            message = self.service.users().messages().get(
                userId='me',
                id=email_id
            ).execute()
            
            # Extract email details
            headers = message['payload']['headers']
            subject = ''
            sender = ''
            date = ''
            
            for header in headers:
                if header['name'].lower() == 'subject':
                    subject = header['value']
                elif header['name'].lower() == 'from':
                    sender = header['value']
                elif header['name'].lower() == 'date':
                    date = header['value']
            
            # Extract email body
            body = self._extract_body(message)
            
            return {
                'id': email_id,
                'subject': subject,
                'sender': sender,
                'date': date,
                'body': body,
                'snippet': message.get('snippet', '')[:200] + '...' if message.get('snippet') else ''
            }
        except Exception as e:
            print(f"An error occurred while getting email by ID: {e}")
            return None

    def _extract_body(self, message):
        """
        Extract the body of the email
        """
        body = ""
        if 'parts' in message['payload']:
            for part in message['payload']['parts']:
                if part['mimeType'] == 'text/plain':
                    data = part['body']['data']
                    body = base64.urlsafe_b64decode(data.encode('ASCII')).decode('utf-8')
                    break
                elif part['mimeType'] == 'text/html':
                    data = part['body']['data']
                    html_body = base64.urlsafe_b64decode(data.encode('ASCII')).decode('utf-8')
                    soup = BeautifulSoup(html_body, 'html.parser')
                    body = soup.get_text()
                    break
        else:
            if 'body' in message['payload'] and 'data' in message['payload']['body']:
                data = message['payload']['body']['data']
                body = base64.urlsafe_b64decode(data.encode('ASCII')).decode('utf-8')
        
        return body

    def mark_as_read(self, email_id: str) -> bool:
        """
        Mark an email as read
        """
        try:
            # Modify the email labels to remove 'UNREAD'
            self.service.users().messages().modify(
                userId='me',
                id=email_id,
                body={'removeLabelIds': ['UNREAD']}
            ).execute()
            return True
        except Exception as e:
            print(f"Error marking email as read: {e}")
            return False

    def send_reply(self, email_id: str, reply_body: str) -> bool:
        """
        Send a reply to an email
        """
        try:
            # Get the original message to get sender and subject
            original_message = self.service.users().messages().get(
                userId='me',
                id=email_id
            ).execute()
            
            headers = original_message['payload']['headers']
            subject = ''
            sender = ''
            
            for header in headers:
                if header['name'].lower() == 'subject':
                    subject = header['value']
                elif header['name'].lower() == 'from':
                    sender = header['value']
            
            # Format the reply subject
            if not subject.lower().startswith('re:'):
                subject = f"Re: {subject}"
            
            # Create the reply message
            reply_message = self._create_reply_message(sender, subject, reply_body, original_message)
            
            # Send the reply
            self.service.users().messages().send(
                userId='me',
                body=reply_message
            ).execute()
            
            return True
        except Exception as e:
            print(f"Error sending reply: {e}")
            return False

    def _create_reply_message(self, to: str, subject: str, body: str, original_message):
        """
        Create a reply message
        """
        import email.mime.text
        import email.mime.multipart
        import base64
        
        # Create a MIME message
        mime_message = email.mime.text.MIMEText(body)
        mime_message['to'] = to
        mime_message['subject'] = subject
        
        # Encode the message
        raw_message = mime_message.as_string()
        encoded_message = base64.urlsafe_b64encode(raw_message.encode()).decode()
        
        return {
            'raw': encoded_message
        }

    def get_odoo_project_status(self) -> Dict:
        """
        Get project status from Odoo
        This is a placeholder - in a real implementation, you would connect to Odoo
        """
        # In a real implementation, this would connect to Odoo and fetch project status
        # For now, we'll return mock data
        return {
            "projects": [
                {
                    "name": "Website Redesign",
                    "client": "Acme Corp",
                    "status": "In Progress",
                    "progress": "65%",
                    "deadline": "2026-03-15",
                    "next_milestone": "Design Approval"
                },
                {
                    "name": "Mobile App Development",
                    "client": "Globex Inc",
                    "status": "Planning",
                    "progress": "10%",
                    "deadline": "2026-05-20",
                    "next_milestone": "Requirements Finalized"
                }
            ]
        }

    def draft_reply(self, email_subject: str, email_body: str, sender: str) -> str:
        """
        Draft a professional reply based on email content and Odoo project status
        """
        # Get current project status from Odoo
        project_status = self.get_odoo_project_status()
        
        # Determine if this is a client email about a project
        is_client_email = self._is_client_email(sender, email_subject, email_body)
        
        if is_client_email:
            # Draft a reply based on project status
            reply = self._draft_client_reply(email_subject, email_body, project_status)
        else:
            # Draft a general reply
            reply = self._draft_general_reply(email_subject, email_body)
        
        return reply

    def _is_client_email(self, sender: str, subject: str, body: str) -> bool:
        """
        Determine if this is a client email about a project
        """
        # Check if sender is in known clients (would come from Odoo)
        # For now, we'll use a simple heuristic
        client_indicators = [
            'project', 'status', 'update', 'progress', 'deadline', 
            'timeline', 'deliverable', 'milestone', 'client', 'customer'
        ]
        
        text_to_check = f"{subject} {body}".lower()
        return any(indicator in text_to_check for indicator in client_indicators)

    def _draft_client_reply(self, subject: str, body: str, project_status: Dict) -> str:
        """
        Draft a reply for a client email based on project status
        """
        # This would typically call an LLM to generate a professional response
        # For now, we'll create a template-based response
        
        # Find relevant projects in the status
        relevant_projects = []
        for project in project_status['projects']:
            if project['name'].lower() in body.lower() or project['client'].lower() in body.lower():
                relevant_projects.append(project)
        
        if relevant_projects:
            # Create a response based on the relevant project
            project = relevant_projects[0]  # Use the first relevant project
            reply = f"""Dear Client,

Thank you for reaching out regarding the {project['name']} project.

I wanted to provide you with an update on the current status:
- Project: {project['name']}
- Status: {project['status']}
- Progress: {project['progress']}
- Next Milestone: {project['next_milestone']}
- Expected Deadline: {project['deadline']}

We are working diligently to meet the agreed timeline. If you have any specific questions or concerns, please don't hesitate to reach out.

Best regards,
AI Employee Assistant"""
        else:
            # Generic client response
            reply = f"""Dear Client,

Thank you for your email regarding "{subject}".

I have reviewed your inquiry and will coordinate with the relevant teams to provide you with a detailed response shortly. 

In the meantime, please know that we value your business and are committed to providing excellent service.

Best regards,
AI Employee Assistant"""
        
        return reply

    def _draft_general_reply(self, subject: str, body: str) -> str:
        """
        Draft a general reply for non-client emails
        """
        return f"""Thank you for your email regarding "{subject}".

I have received your message and will review it shortly. If this requires immediate attention, I will respond accordingly.

Best regards,
AI Employee Assistant"""


def get_unread_emails(max_results: int = 10) -> List[Dict]:
    """
    Public function to get unread emails
    """
    manager = GmailManager()
    return manager.get_unread_emails(max_results)


def draft_reply_to_email(email_subject: str, email_body: str, sender: str) -> str:
    """
    Public function to draft a reply to an email
    """
    manager = GmailManager()
    return manager.draft_reply(email_subject, email_body, sender)


def send_reply_to_email(email_id: str, reply_body: str) -> bool:
    """
    Public function to send a reply to an email
    """
    manager = GmailManager()
    return manager.send_reply(email_id, reply_body)


def mark_email_as_read(email_id: str) -> bool:
    """
    Public function to mark an email as read
    """
    manager = GmailManager()
    return manager.mark_as_read(email_id)


# Example usage
if __name__ == "__main__":
    # Get unread emails
    emails = get_unread_emails(5)
    print(f"Found {len(emails)} unread emails")
    
    for email in emails:
        print(f"\nSubject: {email['subject']}")
        print(f"From: {email['sender']}")
        print(f"Snippet: {email['snippet']}")
        
        # Draft a reply
        reply = draft_reply_to_email(email['subject'], email['body'], email['sender'])
        print(f"Drafted reply: {reply[:100]}...")