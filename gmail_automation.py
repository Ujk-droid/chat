"""
Unified Gmail Automation Script for Autonomous AI Employee (Digital FTE)

This script consolidates functionality from both gmail_connector.py and gmail_watcher.py,
using Google Gmail API (OAuth2) exclusively for stable email automation.

Features:
- OAuth2 authentication with token refresh
- Email monitoring and processing
- Database integration for storing email data
- Logging and error handling
- Configurable polling intervals
"""

import os
import sys
import time
import logging
import argparse
import pickle
import base64
import re
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any
from email.utils import parsedate_to_datetime
import json
import hashlib
from psycopg2 import pool

import psycopg2
from dotenv import load_dotenv
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# Load environment variables
load_dotenv()

# Configuration
# Scopes for Digital FTE - includes read, modify, and send permissions
SCOPES = [
    'https://www.googleapis.com/auth/gmail.readonly',      # Read emails
    'https://www.googleapis.com/auth/gmail.modify',       # Modify labels, mark as read
    'https://www.googleapis.com/auth/gmail.compose',      # Send emails
    'https://www.googleapis.com/auth/gmail.send'          # Send emails
]
CREDENTIALS_FILE = Path(__file__).parent / "credentials.json"
TOKEN_FILE = Path(__file__).parent / "token.pickle"
DEFAULT_POLL_INTERVAL = 30  # seconds
PROCESSED_IDS_FILE = Path(__file__).parent / ".processed_email_ids"
LOG_DIR = Path(__file__).parent / "logs"
VAULT_DIR = Path(__file__).parent / "vault" / "Needs_Action"

# Database configuration
DATABASE_URL = os.getenv("DATABASE_URL")
GMAIL_USER = os.getenv("GMAIL_USER")

# Initialize connection pool
connection_pool = None
if DATABASE_URL:
    try:
        connection_pool = psycopg2.pool.SimpleConnectionPool(1, 20, DATABASE_URL)
        logger = logging.getLogger("gmail_automation")
        logger.info("Connection pool created successfully")
    except Exception as e:
        logger = logging.getLogger("gmail_automation")
        logger.error(f"Error creating connection pool: {e}")


def setup_logging() -> logging.Logger:
    """Configure logging for long-running operations."""
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger("gmail_automation")
    logger.setLevel(logging.DEBUG)

    # File handler
    log_file = LOG_DIR / f"gmail_automation_{datetime.now().strftime('%Y-%m-%d')}.log"
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)
    file_formatter = logging.Formatter(
        '%(asctime)s | %(levelname)-8s | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    file_handler.setFormatter(file_formatter)

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_formatter = logging.Formatter('%(asctime)s | %(levelname)s | %(message)s')
    console_handler.setFormatter(console_formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger


logger = setup_logging()


def get_ai_summary_and_priority(content: str) -> tuple[str, str]:
    """
    Generate AI summary and priority using OpenAI or Claude.
    Returns a tuple of (summary, priority).
    """
    try:
        # Try OpenAI first
        import openai
        openai.api_key = os.getenv("OPENAI_API_KEY")
        
        if openai.api_key:
            client = openai.OpenAI(api_key=openai.api_key)
            
            response = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {
                        "role": "system", 
                        "content": "You are an email classification assistant. Analyze the email content and provide: 1) A concise 2-line summary, 2) Priority level (High/Medium/Low). Respond in JSON format with 'summary' and 'priority' fields."
                    },
                    {
                        "role": "user",
                        "content": content[:4000]  # Limit content to avoid token limits
                    }
                ],
                temperature=0.3,
                max_tokens=200
            )
            
            # Parse the response
            response_text = response.choices[0].message.content
            # Extract JSON from response
            import json as json_lib
            import re
            
            # Look for JSON in the response
            json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
            if json_match:
                json_str = json_match.group()
                data = json_lib.loads(json_str)
                summary = data.get('summary', 'Summary not available')
                priority = data.get('priority', 'Medium')
            else:
                # If no JSON found, create a basic summary
                lines = response_text.split('\n')
                summary = ' '.join(lines[:2]) if len(lines) >= 2 else response_text[:100]
                priority = 'Medium'  # Default priority
            
            # Validate priority
            if priority.lower() not in ['high', 'medium', 'low']:
                priority = 'Medium'
                
            return summary.strip(), priority.capitalize()
    except ImportError:
        logger.warning("OpenAI library not installed, skipping AI summary")
    except Exception as e:
        logger.warning(f"OpenAI API error: {e}, falling back to Claude or manual processing")
    
    try:
        # Try Anthropic Claude
        import anthropic
        claude_api_key = os.getenv("CLAUDE_API_KEY")
        
        if claude_api_key:
            client = anthropic.Anthropic(api_key=claude_api_key)
            
            response = client.messages.create(
                model="claude-3-haiku-20240307",
                max_tokens=200,
                temperature=0.3,
                system="You are an email classification assistant. Analyze the email content and provide: 1) A concise 2-line summary, 2) Priority level (High/Medium/Low). Respond in JSON format with 'summary' and 'priority' fields.",
                messages=[
                    {
                        "role": "user",
                        "content": content[:4000]  # Limit content to avoid token limits
                    }
                ]
            )
            
            response_text = response.content[0].text
            # Extract JSON from response
            import json as json_lib
            import re
            
            # Look for JSON in the response
            json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
            if json_match:
                json_str = json_match.group()
                data = json_lib.loads(json_str)
                summary = data.get('summary', 'Summary not available')
                priority = data.get('priority', 'Medium')
            else:
                # If no JSON found, create a basic summary
                lines = response_text.split('\n')
                summary = ' '.join(lines[:2]) if len(lines) >= 2 else response_text[:100]
                priority = 'Medium'  # Default priority
                
            # Validate priority
            if priority.lower() not in ['high', 'medium', 'low']:
                priority = 'Medium'
                
            return summary.strip(), priority.capitalize()
    except ImportError:
        logger.warning("Anthropic library not installed, skipping AI summary")
    except Exception as e:
        logger.warning(f"Claude API error: {e}, using fallback processing")
    
    # Fallback: basic priority determination based on keywords
    content_lower = content.lower()
    high_priority_keywords = ['urgent', 'asap', 'immediately', 'critical', 'emergency', 'important']
    medium_priority_keywords = ['meeting', 'follow', 'review', 'discuss', 'proposal']
    
    if any(keyword in content_lower for keyword in high_priority_keywords):
        priority = 'High'
    elif any(keyword in content_lower for keyword in medium_priority_keywords):
        priority = 'Medium'
    else:
        priority = 'Low'
    
    # Create a basic summary
    lines = content.split('\n')
    summary = ' '.join([line.strip() for line in lines if line.strip()][:2])
    if len(summary) > 100:
        summary = summary[:100] + "..."
    
    return summary or "No summary available", priority


def create_obsidian_note(email_data: Dict[str, Any], summary: str, priority: str) -> Optional[Path]:
    """Create a markdown note in Obsidian vault for human review."""
    try:
        VAULT_DIR.mkdir(parents=True, exist_ok=True)
        
        # Create a safe filename
        subject = email_data.get('subject', 'No Subject')
        safe_subject = re.sub(r'[<>:"/\\|?*]', '', subject)[:50]
        safe_subject = re.sub(r'\s+', '_', safe_subject)
        
        # Create unique filename with timestamp
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        email_id_hash = hashlib.md5(email_data.get('id', '').encode()).hexdigest()[:8]
        filename = f"{timestamp}_{safe_subject}_{email_id_hash}.md"
        filepath = VAULT_DIR / filename
        
        # Format the markdown content
        sender = email_data.get('sender', 'Unknown Sender')
        date = email_data.get('date', 'Unknown Date')
        body = email_data.get('body', 'No body content')
        
        markdown_content = f"""# Email: {subject}

## Metadata
- **From**: {sender}
- **Date**: {date}
- **Priority**: {priority}
- **AI Summary**: {summary}

## Original Content
{body}

## Action Items
- [ ] Review content
- [ ] Determine next steps
- [ ] Respond if necessary

## Tags
#email #needs-attention #{priority.lower()}
"""
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(markdown_content)
        
        logger.info(f"Created Obsidian note: {filename}")
        return filepath
        
    except Exception as e:
        logger.error(f"Error creating Obsidian note: {e}")
        return None


class GmailAuthenticator:
    """Handle Gmail API authentication."""

    def __init__(self, credentials_file: Path, token_file: Path):
        self.credentials_file = credentials_file
        self.token_file = token_file
        self.creds: Optional[Credentials] = None

    def authenticate(self) -> Credentials:
        """Authenticate with Gmail API using OAuth2."""
        # Load existing token
        if self.token_file.exists():
            logger.debug("Loading existing token...")
            with open(self.token_file, 'rb') as f:
                self.creds = pickle.load(f)

        # Refresh or create new credentials
        if not self.creds or not self.creds.valid:
            if self.creds and self.creds.expired and self.creds.refresh_token:
                logger.info("Refreshing expired token...")
                try:
                    self.creds.refresh(Request())
                except Exception as e:
                    logger.warning(f"Token refresh failed: {e}")
                    self.creds = None

            if not self.creds:
                if not self.credentials_file.exists():
                    logger.error(f"Credentials file not found: {self.credentials_file}")
                    logger.error("Download OAuth credentials from Google Cloud Console")
                    raise FileNotFoundError(f"Missing {self.credentials_file}")

                logger.info("Starting OAuth flow - browser will open...")
                flow = InstalledAppFlow.from_client_secrets_file(
                    str(self.credentials_file), SCOPES
                )
                self.creds = flow.run_local_server(port=0)

            # Save token for future use
            with open(self.token_file, 'wb') as f:
                pickle.dump(self.creds, f)
            logger.info("Token saved successfully")

        return self.creds


class ProcessedEmailTracker:
    """Track which emails have already been processed."""

    def __init__(self, storage_file: Path):
        self.storage_file = storage_file
        self.processed_ids: set = self._load()

    def _load(self) -> set:
        """Load processed IDs from file."""
        if self.storage_file.exists():
            try:
                with open(self.storage_file, 'r') as f:
                    return set(line.strip() for line in f if line.strip())
            except Exception as e:
                logger.warning(f"Error loading processed IDs: {e}")
        return set()

    def _save(self):
        """Save processed IDs to file."""
        try:
            with open(self.storage_file, 'w') as f:
                f.write('\n'.join(self.processed_ids))
        except Exception as e:
            logger.error(f"Error saving processed IDs: {e}")

    def is_processed(self, email_id: str) -> bool:
        """Check if email has been processed."""
        return email_id in self.processed_ids

    def mark_processed(self, email_id: str):
        """Mark email as processed."""
        self.processed_ids.add(email_id)
        self._save()

    def cleanup_old(self, max_entries: int = 10000):
        """Keep only the most recent entries."""
        if len(self.processed_ids) > max_entries:
            # Convert to list, keep last max_entries
            id_list = list(self.processed_ids)
            self.processed_ids = set(id_list[-max_entries:])
            self._save()
            logger.info(f"Cleaned up processed IDs: kept {max_entries} entries")


class GmailAutomation:
    """Unified Gmail automation for Digital FTE."""

    def __init__(self, poll_interval: int = DEFAULT_POLL_INTERVAL):
        self.poll_interval = poll_interval
        self.authenticator = GmailAuthenticator(CREDENTIALS_FILE, TOKEN_FILE)
        self.tracker = ProcessedEmailTracker(PROCESSED_IDS_FILE)
        self.service = None

    def connect(self):
        """Establish connection to Gmail API."""
        logger.info("Connecting to Gmail API...")
        creds = self.authenticator.authenticate()
        self.service = build('gmail', 'v1', credentials=creds)
        logger.info("Connected to Gmail API successfully")

    def _get_header(self, headers: List[Dict], name: str) -> str:
        """Extract header value by name."""
        for header in headers:
            if header.get('name', '').lower() == name.lower():
                return header.get('value', '')
        return ''

    def _clean_html(self, text: str) -> str:
        """Remove HTML tags from text."""
        clean = re.sub(r'<[^>]+>', '', text)
        clean = re.sub(r'\s+', ' ', clean)
        return clean.strip()

    def _get_email_body(self, payload: Dict) -> str:
        """Extract email body from payload with improved encoding handling."""
        body = ""

        # Handle non-multipart emails
        if 'body' in payload and payload['body'].get('data'):
            try:
                # Try UTF-8 first
                body = base64.urlsafe_b64decode(payload['body']['data']).decode('utf-8', errors='ignore')
            except UnicodeDecodeError:
                try:
                    # Fallback to latin-1 (ISO-8859-1)
                    body = base64.urlsafe_b64decode(payload['body']['data']).decode('latin-1', errors='ignore')
                except Exception as e:
                    logger.error(f"Error decoding email body with multiple encodings: {e}")
                    body = ""

        # Handle multipart emails
        if 'parts' in payload:
            for part in payload['parts']:
                mime_type = part.get('mimeType', '')
                if mime_type == 'text/plain' and part.get('body', {}).get('data'):
                    try:
                        # Try UTF-8 first
                        decoded_part = base64.urlsafe_b64decode(part['body']['data']).decode('utf-8', errors='ignore')
                        body = decoded_part
                        break
                    except UnicodeDecodeError:
                        try:
                            # Fallback to latin-1 (ISO-8859-1)
                            decoded_part = base64.urlsafe_b64decode(part['body']['data']).decode('latin-1', errors='ignore')
                            body = decoded_part
                            break
                        except Exception as e:
                            logger.error(f"Error decoding text/plain part with multiple encodings: {e}")
                elif mime_type == 'text/html' and part.get('body', {}).get('data') and not body:
                    try:
                        # Try UTF-8 first
                        html = base64.urlsafe_b64decode(part['body']['data']).decode('utf-8', errors='ignore')
                        body = self._clean_html(html)
                    except UnicodeDecodeError:
                        try:
                            # Fallback to latin-1 (ISO-8859-1)
                            html = base64.urlsafe_b64decode(part['body']['data']).decode('latin-1', errors='ignore')
                            body = self._clean_html(html)
                        except Exception as e:
                            logger.error(f"Error decoding text/html part with multiple encodings: {e}")

        return body

    def process_email(self, email_data: Dict[str, Any]) -> bool:
        """Process an email and save it to the database with AI analysis."""
        subject = email_data.get('subject', '(No Subject)')
        sender = email_data.get('sender', 'Unknown Sender')
        body = email_data.get('body', '')

        # Combine subject and body for the db content
        full_content = f"Subject: {subject}\n\n{body}"

        try:
            # Get AI summary and priority
            summary, priority = get_ai_summary_and_priority(full_content)
            
            # Get connection from pool
            if not connection_pool:
                logger.error("No database connection pool available")
                return False
                
            conn = connection_pool.getconn()
            if conn is None:
                logger.error("Failed to get connection from pool")
                return False
                
            try:
                cur = conn.cursor()

                insert_query = """
                INSERT INTO ai_tasks (source, sender, content, ai_summary, priority, status)
                VALUES (%s, %s, %s, %s, %s, 'inbox')
                ON CONFLICT (source, sender, content) DO NOTHING
                """

                cur.execute(insert_query, ('gmail', sender, full_content, summary, priority))
                conn.commit()

                cur.close()
                
                logger.info(f"LIVE: New Email Captured and saved to database! Subject: {subject[:50]}..., Priority: {priority}")
                
                # Create Obsidian note
                obsidian_path = create_obsidian_note(email_data, summary, priority)
                if obsidian_path:
                    logger.info(f"Created Obsidian note: {obsidian_path}")
                
                return True

            finally:
                # Return connection to pool
                connection_pool.putconn(conn)

        except Exception as e:
            logger.error(f"Error processing email: {e}")
            # Even if DB fails, we still want to mark as processed to avoid infinite retries
            return True  # Return True to continue processing other emails

    def fetch_new_emails(self, max_results: int = 20) -> List[Dict[str, Any]]:
        """Fetch new/unread emails."""
        try:
            # Query for unread emails
            query = 'is:unread'

            results = self.service.users().messages().list(
                userId='me',
                q=query,
                maxResults=max_results
            ).execute()

            messages = results.get('messages', [])
            logger.info(f"Found {len(messages)} unread emails")

            emails = []
            for msg in messages:
                if self.tracker.is_processed(msg['id']):
                    logger.debug(f"Skipping already processed email: {msg['id']}")
                    continue

                try:
                    # Fetch full message details
                    full_msg = self.service.users().messages().get(
                        userId='me',
                        id=msg['id'],
                        format='full'
                    ).execute()

                    headers = full_msg.get('payload', {}).get('headers', [])

                    email_data = {
                        'id': msg['id'],
                        'thread_id': full_msg.get('threadId', ''),
                        'subject': self._get_header(headers, 'Subject') or '(No Subject)',
                        'sender': self._get_header(headers, 'From'),
                        'date': self._get_header(headers, 'Date'),
                        'snippet': full_msg.get('snippet', ''),
                        'labels': full_msg.get('labelIds', []),
                        'body': self._get_email_body(full_msg.get('payload', {}))
                    }

                    emails.append(email_data)
                    logger.debug(f"Fetched email: {email_data['subject'][:50]}")

                except HttpError as e:
                    logger.error(f"Error fetching message {msg['id']}: {e}")
                    continue

            return emails

        except HttpError as e:
            logger.error(f"Error fetching email list: {e}")
            return []

    def mark_email_as_read(self, email_id: str) -> bool:
        """Mark an email as read."""
        try:
            # Modify the email labels to remove 'UNREAD'
            self.service.users().messages().modify(
                userId='me',
                id=email_id,
                body={'removeLabelIds': ['UNREAD']}
            ).execute()
            logger.debug(f"Marked email {email_id} as read")
            return True
        except Exception as e:
            logger.error(f"Error marking email as read: {e}")
            return False

    def check_and_process_emails(self) -> int:
        """Check for new emails and process them. Returns count of processed emails."""
        emails = self.fetch_new_emails()

        processed_count = 0
        for email in emails:
            if self.process_email(email):
                # Mark as processed in our tracker
                self.tracker.mark_processed(email['id'])
                
                # Optionally mark as read in Gmail
                self.mark_email_as_read(email['id'])
                
                processed_count += 1

        return processed_count

    def run(self):
        """Run the email automation in a loop."""
        logger.info("=" * 60)
        logger.info("Gmail Automation Starting - Digital FTE")
        logger.info("=" * 60)
        logger.info(f"Poll interval: {self.poll_interval} seconds")
        logger.info("=" * 60)

        self.connect()

        logger.info("Starting email automation loop. Press Ctrl+C to stop.")

        try:
            while True:
                try:
                    logger.info("Checking for new emails...")
                    count = self.check_and_process_emails()

                    if count > 0:
                        logger.info(f"Processed {count} new email(s)")
                    else:
                        logger.info("No new emails to process")

                    # Periodic cleanup
                    self.tracker.cleanup_old()

                except HttpError as e:
                    if e.resp.status == 401:
                        logger.warning("Auth token expired, reconnecting...")
                        self.connect()
                    else:
                        logger.error(f"API error: {e}")
                except Exception as e:
                    logger.error(f"Error during check: {e}")

                logger.debug(f"Sleeping for {self.poll_interval} seconds...")
                time.sleep(self.poll_interval)

        except KeyboardInterrupt:
            logger.info("Shutdown requested...")

        logger.info("Gmail automation stopped.")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Unified Gmail automation for Digital FTE using OAuth2"
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=DEFAULT_POLL_INTERVAL,
        help=f"Poll interval in seconds (default: {DEFAULT_POLL_INTERVAL})"
    )
    parser.add_argument(
        "--credentials",
        type=Path,
        default=CREDENTIALS_FILE,
        help=f"Google OAuth credentials file (default: {CREDENTIALS_FILE})"
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Run once and exit (don't loop)"
    )

    args = parser.parse_args()

    automation = GmailAutomation(poll_interval=args.interval)

    if args.once:
        automation.connect()
        count = automation.check_and_process_emails()
        logger.info(f"Single run complete. Processed {count} email(s).")
    else:
        automation.run()


if __name__ == "__main__":
    main()